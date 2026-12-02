"""Shipment Document Discrepancy Review, the code steps of the workflow. Plain Python, standard library only.

The operator's customs system already does the whole of this job but the writing. One read of a document set's review
gives the invoice, the packing list and each transport document as printed, and every field compared: the six fields
of the rules, each container with its check digit, the gross weight against the packing list, a note for each
difference on a transport document that is not issued, and each field the rules do not compare that two documents print
differently, each with a rule, a standing in the words of the marks, a sentence and the values as printed. So code
writes every row of the review and every line of the summary from those fields and sentences, and the workflow has no
model step.

find_set_id(message)            the one document set id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the set asked for and to the parts the review is written from
review_rows(case)               the rows of the table, one for each row the system measures, in its order
save_body(case)                 the fields of save_document_review: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_document_set_review returns and saved what save_document_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SET_ID = r"\bDOC-\d{4}\b"
AUTHOR = "Shipment Document Discrepancy Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
HEADING = "Draft document discrepancy review. For the documentation officer. Not issued."
MARKS = ("agree", "discrepancy", "check digit fails", "blank", "note", "rules silent")
BACK = "back to the shipper, discrepancies to correct"
WAIT = "for the documentation officer, wait for the issued transport document"
NOT_COVERED = "for the documentation officer, a field the rules do not cover"
AGREES = "for the documentation officer, the set agrees"
READ_KEYS = ("id", "consignee_id", "consignor_id", "transport_documents", "added_by_the_operator")
WORKED_KEYS = ("consignee", "consignor", "transport_documents", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("discrepancy", "check digit fails", "blank", "note", "rules silent")
TO_SETTLE = ("rules silent",)
ALL_AGREE = "Every field agrees."
DECIDES = ("The documentation officer accepts the review, asks the shipper for corrected documents, or waits for the issued "
           "transport document.")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def find_set_id(message):
    """The one document set id the message names. The id is taken by one pattern from anywhere in the message, so a bare
    id, a sentence, "set_id: DOC-6201", "set_id DOC-6201" and the form as JSON all give it. The same id given twice is one
    id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(SET_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one document set by its id, for example DOC-6201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def _issued(case):
    """The transport documents the system compared: the issued ones."""
    return [t for t in case["added_by_the_operator"]["transport_documents"] if t.get("status") == "issued" and t.get("compared")]


def proposal_of(case):
    """The first that holds: a discrepancy, a check digit that fails or a blank; no issued transport document held; a
    field the rules do not compare; otherwise the set agrees. A note on its own changes nothing."""
    marks = [m["standing"] for m in _measures(case)]
    if [m for m in marks if m in ("discrepancy", "check digit fails", "blank")]:
        return BACK
    if not _issued(case):
        return WAIT
    if "rules silent" in marks:
        return NOT_COVERED
    return AGREES


def checked_read(case, asked_for=""):
    """The read of the set, held to the set asked for and to the parts the review is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the document set did not come back as one set. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the set that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no field compared. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the review cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def values_as_printed(m):
    """The values as the system prints them, each after its document, then the system's sentence; the sentence alone
    where the system gives no values."""
    values = _plain((m.get("facts") or {}).get("values_as_printed"))
    return "%s; %s" % (values, _plain(m["sentence"])) if values else _plain(m["sentence"])


def review_rows(case):
    """One row for each row the system measures, in its order: the field, the values and sentence, the rule, the mark."""
    return [{"field": _cell(m["item"]), "values_as_printed": _cell(values_as_printed(m)), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def _document(case, reference):
    """A transport document's kind as words, from the set as held: a bill of lading is a bill."""
    held = [t for t in case["transport_documents"] if t.get("reference") == reference]
    kind = (held[0].get("kind") if held else "") or "transport document"
    return "bill" if kind == "bill of lading" else kind


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    consignee, consignor = worked["consignee"], worked["consignor"]
    issued = _issued(case)
    if issued:
        documents = "; ".join("the issued %s %s of %s" % (_document(case, t["reference"]), t["reference"], t["carrier"])
                              for t in issued)
    else:
        held = worked["transport_documents"]
        documents = "no issued transport document is held" + (
            "; held: " + ", ".join("the %s %s %s of %s" % (t.get("status"), _document(case, t["reference"]), t["reference"],
                                                           t["carrier"]) for t in held) if held else "")
    lines = ["%s: consignee %s %s; consignor %s %s; %s." % (case["id"], consignee["id"], consignee["name"], consignor["id"],
                                                         consignor["name"], documents)]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s (%s), %s: %s" % (m["item"][:1].upper() + m["item"][1:], m["rule"], m["standing"], m["sentence"])
                          for m in shown) if shown else ALL_AGREE)
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_document_review, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"set_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The customs system did not say that the review of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("set_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the set before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the document review is saved as a draft. No document was changed and nothing was sent to the "
        "shipper." % draft["version"], "", HEADING, "", "| # | Field | Values as printed | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["field"], r["values_as_printed"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names DOC-6201"    prints the set id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_set_id(" ".join(sys.argv[1:])))
