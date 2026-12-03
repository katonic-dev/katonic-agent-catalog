"""Free Zone Stock Reconciliation, the code steps of the workflow. Plain Python, standard library only.

The operator's customs system already does the whole of this job but the writing. One read of a month of the free zone
stock gives the month as the count calendar holds it, whether its count is taken, where the opening balances come from,
and for each stock line the opening balance, every movement with its declaration, proof of export or loss approval, the
expected closing balance, the counted balance and the difference, with one measure for each line: a rule, a standing in
the words of the marks, a sentence and the difference written out. So code writes every row of the reconciliation and
every line of the summary from those fields and sentences, and the workflow has no model step.

find_month(message)             the one month in the message, in any shape the platform sends it, as 2026-11
checked_read(case, asked_for)   holds the read to the month asked for and to the parts the reconciliation is written from
stock_rows(case)                the rows of the table, one for each stock line, in the system's order
save_body(case)                 the fields of save_stock_reconciliation: the month, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_stock_reconciliation returns and saved what save_stock_reconciliation returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

AUTHOR = "Free Zone Stock Reconciliation (workflow form)"
NOTHING = "Nothing was reconciled or saved."
HEADING = "Draft free zone stock reconciliation. For the free zone compliance officer. Not issued."
MARKS = ("rules silent", "not supported", "not proved", "difference", "within tolerance", "reconciles")
SILENT = "for the free zone compliance officer, the rules do not cover a movement"
EXPLAIN = "for the free zone compliance officer, differences to explain"
RECONCILES = "for the free zone compliance officer, the stock reconciles"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
ISO_MONTH = r"\b(\d{4})-(\d{1,2})\b(?!-\d)"
WORDS_MONTH = r"\b([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
MOVEMENT_ID = r"\bFZM-\d{4}\b"
READ_KEYS = ("id", "month", "added_by_the_operator")
WORKED_KEYS = ("warehouse", "month_written_out", "starts_on_written_out", "count_date_written_out", "count_taken",
               "opening_balances_from", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("rules silent", "not supported", "not proved", "difference", "within tolerance")
TO_SETTLE = ("rules silent", "not supported", "not proved", "difference")
ALL_RECONCILE = "Every line reconciles."
DECIDES = "The free zone compliance officer explains or reports the differences."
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


def find_month(message):
    """The one month the message names, as 2026-11. A month is read from anywhere in the message, written as November
    2026, Nov 2026 or 2026-11, so a bare month, a sentence, "month: November 2026", "month November 2026" and the form as
    JSON all give it, and the same month given twice is one. No month, two different months, or a month that is not one
    of the twelve stops the run. A message that names a stock movement and no month is not this workflow's job."""
    text = " ".join(str(message or "").replace('\\"', '"').split())
    found, rest = [], text
    for match in re.finditer(ISO_MONTH, text):
        number = int(match.group(2))
        found.append("%s-%02d" % (match.group(1), number) if 1 <= number <= 12 else None)
        rest = rest.replace(match.group(0), " ")
    for match in re.finditer(WORDS_MONTH, rest):
        name = [m for m in MONTHS if m.lower().startswith(match.group(1).lower()) and len(match.group(1)) >= 3]
        if name and match.group(1).lower() in (name[0].lower(), name[0][:3].lower()):
            found.append("%s-%02d" % (match.group(2), MONTHS.index(name[0]) + 1))
    months = []
    for month in found:
        if month not in months:
            months.append(month)
    if None in months:
        raise SystemExit("The message names a month that is not one of the twelve. Name the month by its name and year, for "
                         "example November 2026. %s" % NOTHING)
    if len(months) > 1:
        raise SystemExit("The message must name one month, and it names %s. %s" % (" and ".join(months), NOTHING))
    if not months:
        movements = sorted(set(m.upper() for m in re.findall(MOVEMENT_ID, text, re.I)))
        if movements:
            raise SystemExit("The message names the stock movement %s and no month. This workflow reconciles one month of the "
                             "free zone stock; a question on one movement is not its job. %s" % (", ".join(movements), NOTHING))
        raise SystemExit("The message must name the month to reconcile by its name and year, for example November 2026. %s"
                         % NOTHING)
    return months[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: rules silent; not supported, not proved or a difference; otherwise the stock reconciles. A
    line within tolerance changes nothing here."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if [m for m in marks if m in ("not supported", "not proved", "difference")]:
        return EXPLAIN
    return RECONCILES


def checked_read(case, asked_for=""):
    """The read of the month, held to the month asked for and to the parts the reconciliation is written from. A month
    the count calendar does not hold, and a month whose count is not taken, stop with the system's own sentence."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit("%s %s" % (_plain(case["detail"]), NOTHING))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the month did not come back as one month of the count calendar. %s" % NOTHING)
    if asked_for and case.get("month") != asked_for:
        raise SystemExit("The message names %s and the month that was read is %s. %s" % (asked_for, case.get("month"), NOTHING))
    worked = case.get("added_by_the_operator") or {}
    if worked.get("count_taken") is False:
        raise SystemExit("%s %s" % (_plain(worked.get("count_not_taken_sentence")), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reconciliation is written from. %s"
                         % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no stock line worked out. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS or not (m.get("facts") or {}).get("difference"):
            raise SystemExit("The read of %s gives a measure the reconciliation cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def stock_rows(case):
    """One row for each stock line, in the system's order: the line, the system's sentence with its rule in brackets, the
    difference as the system writes it out, the mark."""
    return [{"stock_line": _cell(m["item"]), "movements_and_balances": _cell("%s (%s)" % (_plain(m["sentence"]), m["rule"])),
             "difference": _cell(m["facts"]["difference"]), "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    lines = ["%s: %s; %s to the count on %s; the openings from %s." % (
        worked["month_written_out"], worked["warehouse"], worked["starts_on_written_out"], worked["count_date_written_out"],
        worked["opening_balances_from"])]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s (%s), %s: %s" % (m["item"], m["rule"], m["standing"], m["sentence"]) for m in shown)
                 if shown else ALL_RECONCILE)
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_stock_reconciliation, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"month": case["month"], "rows": stock_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The customs system did not say that the reconciliation of %s was saved: %s. No reply was written."
                         % (case["month"], _plain(said)))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved reconciliation of %s, version %s, does not hold the reconciliation that was built. No reply "
                         "was written. Read the reconciliations saved for the month before relying on any of them."
                         % (case["month"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the stock reconciliation is saved as a draft. No stock was changed and no loss approved."
        % draft["version"], "", HEADING, "", "| # | Stock line | Movements and balances | Difference | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["stock_line"], r["movements_and_balances"], r["difference"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py month.json                                      prints the body of the save
    # python step.py "Reconcile free zone stock for November 2026."  prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))
