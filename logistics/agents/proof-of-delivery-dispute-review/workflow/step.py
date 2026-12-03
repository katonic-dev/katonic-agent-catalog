"""Proof of Delivery Dispute Review, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a proof of delivery
dispute's review gives the dispute as raised, with the customer's account in its own words, the shipment with its
delivery records, the customer's contract and authorised receivers, and every disputed fact answered from the records,
each with a rule, a standing in the words of the marks and a sentence, and the customer's statement about the signature
recorded as the customer's account. The system has already placed the customer's words, so code writes every row of
the review and every line of the summary from those fields and sentences, and the workflow has no model step.

find_dispute_id(message)        the one dispute id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the dispute asked for and to the parts the review is written from
review_rows(case)               the rows of the table, one for each measure, in the system's order
save_body(case)                 the fields of save_delivery_dispute_review: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_delivery_dispute_review returns and saved what save_delivery_dispute_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

DISPUTE_ID = r"\bPOD-\d{4}\b"
AUTHOR = "Proof of Delivery Dispute Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
HEADING = "Draft proof of delivery review. For the customer service team leader. Not issued."
MARKS = ("yes", "no", "unknown", "disagree", "rules silent", "recorded")
SILENT = "for the customer service team leader, the rules do not cover it"
DISAGREE = "for the customer service team leader, the records disagree"
A_NO = "for the customer service team leader, a disputed fact no"
AN_UNKNOWN = "for the customer service team leader, a disputed fact unknown"
ALL_YES = "for the customer service team leader, every disputed fact yes"
READ_KEYS = ("id", "customer_id", "shipment_id", "raised_at", "account", "disputed_facts", "statement_on_the_signature",
             "state", "added_by_the_operator")
WORKED_KEYS = ("customer", "shipment", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TO_SETTLE = ("disagree", "rules silent")
SIGNATURE = ("The customer's statement about the signature is recorded as the customer's account; no signature is judged.")
DECIDES = "The customer service team leader settles the dispute."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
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


def when(iso):
    """2026-11-29T10:00 as 29 Nov 2026 10:00, the way the freight system's sentences write a time."""
    iso = str(iso or "")
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" " + iso[11:16] if len(iso) >= 16 else "")


def _listed(items):
    """a, b and c."""
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_dispute_id(message):
    """The one proof of delivery dispute id the message names. The id is taken by one pattern from anywhere in the
    message, so a bare id, a sentence, "dispute_id: POD-7301", "dispute_id POD-7301" and the form as JSON all give it.
    The same id given twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(DISPUTE_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one proof of delivery dispute by its id, for example POD-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: rules silent; disagree; a disputed fact no; a disputed fact unknown; otherwise every
    disputed fact yes. A row marked recorded changes nothing here."""
    marks = [m["standing"] for m in _measures(case)]
    for mark, proposal in (("rules silent", SILENT), ("disagree", DISAGREE), ("no", A_NO), ("unknown", AN_UNKNOWN)):
        if mark in marks:
            return proposal
    return ALL_YES


def checked_read(case, asked_for=""):
    """The read of the dispute, held to the dispute asked for and to the parts the review is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the proof of delivery dispute did not come back as one dispute. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the dispute that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the review cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    facts = [m["item"] for m in measures if m["standing"] != "recorded"]
    if not facts or facts != list(case["disputed_facts"]):
        raise SystemExit("The read of %s does not answer each fact the customer disputes, and no other, in its order. %s"
                         % (case["id"], NOTHING))
    if bool(case["statement_on_the_signature"]) != bool([m for m in measures if m["standing"] == "recorded"]):
        raise SystemExit("The read of %s does not record the customer's statement about the signature in a row of its own. %s"
                         % (case["id"], NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def review_rows(case):
    """One row for each measure the system gives, in its order: the fact, the system's sentence, the rule, the mark."""
    return [{"disputed_fact": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    customer, shipment = worked["customer"], worked["shipment"]
    lines = ["%s: customer %s %s; %s by %s; raised %s; the account \"%s\"; disputing %s; %s." % (
        case["id"], customer["id"], customer["name"], case["shipment_id"], shipment.get("carrier"),
        case.get("raised_at_written_out") or when(case["raised_at"]), case["account"], _listed(case["disputed_facts"]),
        case["state"])]
    facts = [m for m in _measures(case) if m["standing"] != "recorded"]
    told = ["%s: %s." % (m["item"][:1].upper() + m["item"][1:], m["standing"]) for m in facts]
    told += ["%s (%s): %s" % (m["item"][:1].upper() + m["item"][1:], m["rule"], m["sentence"]) for m in facts
             if m["standing"] in TO_SETTLE]
    lines.append(" ".join(told))
    if case["statement_on_the_signature"]:
        lines.append(SIGNATURE)
    settle = [m for m in facts if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_delivery_dispute_review, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"dispute_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The freight system did not say that the review of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("dispute_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the dispute before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. Nothing was settled or credited." % draft["version"],
        "", HEADING, "", "| # | Disputed fact | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["disputed_fact"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names POD-7301"    prints the dispute id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_dispute_id(" ".join(sys.argv[1:])))
