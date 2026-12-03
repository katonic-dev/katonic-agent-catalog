"""Carrier Invoice Audit, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a carrier invoice's
audit gives the invoice as received, the carrier's contract with its rate cards, every line priced against the card in
force on its shipment date with the expected amount, the variance and the tolerance, the duplicates, the totals, and
one measure for each line, for the duplicates and for the total, each with a rule, a standing in the words of the marks
and a sentence. So code writes every row of the audit and every line of the summary from those fields and sentences,
and the workflow has no model step.

find_invoice_id(message)        the one carrier invoice id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the invoice asked for and to the parts the audit is written from
audit_rows(case)                the rows of the table, one for each measure, in the system's order
save_body(case)                 the fields of save_carrier_invoice_audit: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_carrier_invoice_audit returns and saved what save_carrier_invoice_audit returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

INVOICE_ID = r"\bCIN-\d{4}\b"
AUTHOR = "Carrier Invoice Audit (workflow form)"
NOTHING = "Nothing was audited or saved."
HEADING = "Draft carrier invoice audit. For the freight payables officer. Not issued."
MARKS = ("as expected", "within tolerance", "overcharged", "undercharged", "not in the contract", "duplicate",
         "not a duplicate", "shipment not held", "disagree", "rules silent", "total")
WITHIN = "for the freight payables officer, every line within the tolerance"
OUTSIDE = "for the freight payables officer, lines outside the tolerance"
DUPLICATE = "for the freight payables officer, a duplicate or a shipment not held"
DISAGREE = "for the freight payables officer, the records disagree"
SILENT = "for the freight payables officer, the rules do not cover it"
READ_KEYS = ("id", "carrier_id", "carrier_invoice_number", "received_on", "added_by_the_operator")
WORKED_KEYS = ("carrier", "totals", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("overcharged", "undercharged", "not in the contract", "duplicate", "shipment not held", "disagree", "rules silent")
TO_SETTLE = ("disagree", "rules silent")
ALL_WITHIN = "Every line is within the tolerance."
DECIDES = "The freight payables officer approves, disputes and pays the invoice."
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
    """2026-11-27 as 27 Nov 2026, the way the freight system's sentences write a date."""
    iso = str(iso or "")
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def find_invoice_id(message):
    """The one carrier invoice id the message names. The id is taken by one pattern from anywhere in the message, so a
    bare id, a sentence, "invoice_id: CIN-7201", "invoice_id CIN-7201" and the form as JSON all give it. The same id
    given twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(INVOICE_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one carrier invoice by its id, for example CIN-7201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: rules silent; disagree; a duplicate or a shipment not held; a line outside the tolerance;
    otherwise every line within the tolerance."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "duplicate" in marks or "shipment not held" in marks:
        return DUPLICATE
    if [m for m in marks if m in ("overcharged", "undercharged", "not in the contract")]:
        return OUTSIDE
    return WITHIN


def checked_read(case, asked_for=""):
    """The read of the invoice, held to the invoice asked for and to the parts the audit is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the carrier invoice did not come back as one invoice. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the audit is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures or measures[-1].get("standing") != "total" or not (worked["totals"] or {}).get("sentence"):
        raise SystemExit("The read of %s gives no line priced against the carrier's contract and no total. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the audit cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def audit_rows(case):
    """One row for each measure the system gives, in its order: the line, the system's sentence, the rule, the mark."""
    return [{"line": _cell(m["item"]), "what_the_invoice_and_the_card_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    carrier = worked["carrier"]
    lines = ["%s: carrier %s (%s); the carrier's invoice %s, received %s; the amounts are in USD." % (
        case["id"], carrier["name"], carrier["id"], case["carrier_invoice_number"],
        case.get("received_on_written_out") or when(case["received_on"]))]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s, %s (%s): %s" % (m["item"][:1].upper() + m["item"][1:], m["standing"], m["rule"], m["sentence"])
                          for m in shown) if shown else ALL_WITHIN)
    lines.append(worked["totals"]["sentence"])
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_carrier_invoice_audit, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"invoice_id": case["id"], "rows": audit_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The freight system did not say that the audit of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("invoice_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved audit of %s, version %s, does not hold the audit that was built. No reply was written. "
                         "Read the audits saved on the invoice before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the audit is saved as a draft. Nothing was approved, disputed or paid." % draft["version"],
        "", HEADING, "", "| # | Line | What the invoice and the card show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["line"], r["what_the_invoice_and_the_card_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names CIN-7201"    prints the invoice id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_invoice_id(" ".join(sys.argv[1:])))
