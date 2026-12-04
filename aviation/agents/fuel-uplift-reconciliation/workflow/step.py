"""Fuel Uplift Reconciliation, the code steps of the workflow. Plain Python, standard library only.

One day's fuel uplifts, each reconciled across the litres planned, uplifted and invoiced, for the fuel manager. The
operations system's read gives one row for each uplift, with a standing and a sentence with the three figures and each
difference. The code checks the read and writes the reconciliation out of those fields: no model reads or writes
anything.

find_day(message)              the one day the message names, such as 2026-11-28
checked_read(case, asked)      holds the read to the day asked for and to the parts the fuel uplift reconciliation is written from, or stops
table_rows(case)               the rows of the table: one for each fuel uplift of the day, in the order the system gives them
save_body(case)                the body of save_fuel_uplift_reconciliation: the id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_fuel_uplift_reconciliation returns and saved what save_fuel_uplift_reconciliation returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"\b(20\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b"
WORDS = r"(?i)\b(0?[1-9]|[12]\d|3[01]) +(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? +(20\d\d)\b"
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
DEFAULT = "last"
AUTHOR = "Fuel Uplift Reconciliation (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("reconciled", "invoice differs", "differs from plan", "cannot tell")
RULES = ((("invoice differs",), (), "for the fuel manager, invoices to query"), (("cannot tell",), (), "for the fuel manager, fuel records to complete"), (("differs from plan",), (), "for the fuel manager, uplifts against plan to review"))
OTHERWISE = "for the fuel manager, every uplift reconciled"
OPEN_MARKS = ("invoice differs", "differs from plan", "cannot tell")
SETTLE_MARKS = ("cannot tell",)
READ_KEYS = ("day",)
WORKED_KEYS = ("day_of_the_review", "headline", "detail", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
INVOICE_PCT = 1
PLAN_PCT = 5
EVERY_ONE = "Every uplift is reconciled."
DECIDES = "The fuel manager decides which invoice is queried, and no invoice is paid or queried on the strength of this reconciliation."
SETTLE = "Fuel records to complete"
HEADING = "Draft fuel uplift reconciliation. For the fuel manager. Not an invoice query or a payment approval."
COLUMNS = "| # | Uplift | What the records show | Source | Mark |"
SAVED = "as a draft fuel uplift reconciliation. No invoice was queried and no record was changed."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_day(message):
    """The one day the message names, as YYYY-MM-DD, wherever it stands: alone (2026-11-28), in words (28 Nov 2026 or 28 November 2026),
    in a sentence, after the form's field id (day: 2026-11-28 or day 2026-11-28), in the form as JSON
    ({"day": "2026-11-28"}), or with the field again after it. A day given twice counts once. With no day, as when
    the clock starts the run with the field empty, it gives "last": the system reads that as the day before the company date, and
    the read names the day it read. Two different days stop the run before any read."""
    text = str(message or "")
    found = []
    for year, month, day in re.findall(PATTERN, text):
        if "%s-%s-%s" % (year, month, day) not in found:
            found.append("%s-%s-%s" % (year, month, day))
    for day, name, year in re.findall(WORDS, text):
        when = "%s-%02d-%02d" % (year, MONTHS.index(name.lower()[:3]) + 1, int(day))
        if when not in found:
            found.append(when)
    if not found:
        return DEFAULT
    if len(found) > 1:
        raise SystemExit("The message must name one day, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _rows(case):
    return case["added_by_the_system"]["rows"]


def _agrees(case):
    """A row missing a figure cannot be told; a row whose invoice is further than 1% from the receipt has the invoice
    differing; a row whose uplift is further than 5% from the plan differs from plan; any other row is reconciled."""
    faults = []
    for r in _rows(case):
        f = r["facts"] if isinstance(r.get("facts"), dict) else {}
        p, u, i = f.get("planned_litres"), f.get("uplifted_litres"), f.get("invoiced_litres")
        if not all(isinstance(v, int) and v > 0 for v in (p, u, i)):
            want = "cannot tell"
        elif abs(i - u) * 100 > INVOICE_PCT * u:
            want = "invoice differs"
        elif abs(u - p) * 100 > PLAN_PCT * p:
            want = "differs from plan"
        else:
            want = "reconciled"
        if r["standing"] != want:
            faults.append("the mark of %s does not agree with its litres" % r["item"])
    return faults


def checked_read(case, asked=""):
    """The read, held to the day asked for and to the parts the fuel uplift reconciliation is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one day's fuel uplifts reconciled. %s" % NOTHING)
    if asked and asked != DEFAULT and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the fuel uplift reconciliation is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    if not isinstance(_rows(case), list) or not _rows(case):
        faults.append("it holds no row")
    else:
        for r in _rows(case):
            lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
            if lacks:
                faults.append("a row lacks %s" % ", ".join(lacks))
            elif r["standing"] not in MARKS:
                faults.append('%s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
            elif not _plain(r["sentence"]) or not _plain(r["item"]):
                faults.append("a row has no item or no sentence")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [r["item"] for r in _rows(case)]
    if len(items) != len(set(items)):
        faults.append("an item is given twice")
    if worked["standing_by_item"] != {r["item"]: r["standing"] for r in _rows(case)}:
        faults.append("the standings by item are not the standings of the rows")
    faults += _agrees(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """The first rule of the instructions that holds, from the marks. Otherwise the last."""
    for marks, items, proposal in RULES:
        if any(r["standing"] in marks and (not items or r["item"].split(" ")[0] in items) for r in _rows(case)):
            return proposal
    return OTHERWISE


def table_rows(case):
    """One row for each fuel uplift, in the order the system gives them. The item is the system's, what the records show is
    the system's sentence whole, the source is the system's and the mark is the system's standing."""
    return [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most four lines; the Saved line comes after them and is written once the system has said the draft was saved."""
    worked = case["added_by_the_system"]
    lines = [worked["headline"], worked["detail"]]
    said = ["%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in _rows(case) if r["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else EVERY_ONE)
    settle = [r["item"] for r in _rows(case) if r["standing"] in SETTLE_MARKS]
    lines.append(DECIDES + (" %s: %s." % (SETTLE, "; ".join(settle)) if settle else ""))
    return [_plain(line) for line in lines if _plain(line)]


def save_body(case):
    """The fields of save_fuel_uplift_reconciliation, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"day": case["id"], "rows": table_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the fuel uplift reconciliation of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved fuel uplift reconciliation of %s, version %s, does not hold the fuel uplift reconciliation that was built. No reply was written. "
                         "Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "", COLUMNS,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                 prints the body of the save
    # python step.py "Reconcile the fuel uplifts of 2026-11-28."   prints the day
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_day(" ".join(sys.argv[1:])))
