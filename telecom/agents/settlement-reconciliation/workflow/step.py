"""Settlement Reconciliation, the fixed steps as plain Python: the logic of the four Code steps of workflow/README.md.

Standard library only. Each Code step of the workflow holds the functions it needs from this file, unchanged, and a test next to
the simulated operator (demo-operator/tests/test_workflow_steps_settlement_reconciliation.py) holds each code-step text to this
file and plays the model's part with right and wrong answers.

The wholesale system does every sum and every match: the read of the statement, and the measure of each row against the
operator's own records. Code takes the mark of each row from the system's measure, and the likely cause from the facts the
measure gives. The one thing left to a model is the partner's cover note: whether it says the amounts were converted from
another currency. A row within tolerance is put down to a currency rounding only when the note says so.
"""
import json
import re

STATEMENT_ID = r"\bSTM-\d{4}\b"
NOTHING = "Nothing was reconciled or saved."
AUTHOR = "Settlement Reconciliation (workflow form)"
QUOTE_LIMIT = 300
CONVERTED, NOT_CONVERTED = "says the amounts were converted from another currency", "says nothing of a currency conversion"
NOTE_MARKS = (CONVERTED, NOT_CONVERTED)
CURRENCY_WORDS = ("convert", "currency")
EARLIER_RATE = "the earlier rate used after the rate changed"
DAY_TWICE = "a day counted in both periods"
ROUNDING = "a currency rounding"
TWICE = "declared twice"
NO_ROUTE = "the operator holds no record of the route"
NO_CAUSE = "the records show no cause"
OPEN_MARKS = ("differs", "declared twice", "no own record")
NOTHING_TO_ACT = "nothing to act on, every row agrees or is within tolerance and the totals agree"
HEADING = "Draft settlement differences. For the settlement analyst. Not issued."
DECIDES = ("The settlement analyst decides what is disputed. No dispute was raised, nothing was paid and nothing was sent to the "
           "partner.")
TEXT_KEYS = ("text", "result", "output", "content", "response")
STATEMENT_KEYS = ("id", "partner_name", "agreement_id", "period", "status", "cover_note", "rows", "stated_total", "sentence")
MEASURE_KEYS = ("statement_id", "rows", "totals", "standing")
ROW_KEYS = ("row", "route", "statement", "own_records", "difference", "same_on_both_sides", "within_tolerance", "tolerance_sentence",
            "rates_sentence", "statement_rate_is_an_earlier_rate_of_the_period", "days_at_the_edges", "edge_sentence",
            "declared_twice_with", "declared_twice_sentence", "counted_under_row", "operator_holds_records_of_the_route")


# ---------------------------------------------------------------- step 1: the one statement id in the message

def find_statement_id(message):
    """The one settlement statement id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(STATEMENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one settlement statement by its id, for example STM-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- helpers

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _capital(text):
    return text[:1].upper() + text[1:]


def money(amount):
    """An amount the system gave, written as the system's sentences write it: USD 1,530.00."""
    return "USD {:,.2f}".format(amount)


def _rows_word(numbers):
    return "%s %s" % ("Row" if len(numbers) == 1 else "Rows", _listed(numbers))


# ---------------------------------------------------------------- step 2: check the reads and build the question

def checked_reads(statement, measure, asked_for=""):
    """The two reads as Python values, or a stop: the statement must be the one asked for, the measure must be of that
    statement, and each must hold every part the reply is written from."""
    statement, measure = _loaded(statement), _loaded(measure)
    if not isinstance(statement, dict) or not statement.get("id"):
        raise SystemExit("The settlement statement was not read. %s" % NOTHING)
    if asked_for and statement["id"] != asked_for:
        raise SystemExit("The message names %s and the statement that was read is %s. %s" % (asked_for, statement["id"], NOTHING))
    missing = [key for key in STATEMENT_KEYS if key not in statement]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the differences cannot be written from it. %s"
                         % (statement["id"], ", ".join(missing), NOTHING))
    if not isinstance(measure, dict) or measure.get("statement_id") != statement["id"]:
        raise SystemExit("The measure that was read is not the measure of %s. %s" % (statement["id"], NOTHING))
    missing = [key for key in MEASURE_KEYS if key not in measure]
    if missing:
        raise SystemExit("The measure of %s does not hold %s. %s" % (statement["id"], ", ".join(missing), NOTHING))
    rows = [r.get("row") for r in statement["rows"]]
    measured = [r.get("row") for r in measure["rows"]]
    if rows != measured:
        raise SystemExit("The measure of %s gives rows %s and the statement has rows %s. %s"
                         % (statement["id"], _listed(measured), _listed(rows), NOTHING))
    for r in measure["rows"]:
        lacking = [key for key in ROW_KEYS if key not in r]
        if lacking:
            raise SystemExit("The measure of row %s of %s does not hold %s. %s" % (r.get("row"), statement["id"], ", ".join(lacking), NOTHING))
    return statement, measure


def prepare(statement, measure, asked_for=""):
    """Check the reads, then build what the model is given: the statement's id and the partner's cover note. Nothing else:
    every row is marked and written by code from the system's measure."""
    statement, measure = checked_reads(statement, measure, asked_for)
    return {"statement_id": statement["id"], "partner": statement["partner_name"], "cover_note": _plain(statement["cover_note"])}


# ---------------------------------------------------------------- step 3: check the model's answer and build the save

def _answer_object(answer):
    """The model's answer as a dict. A reply that wraps the JSON in a code fence or in an envelope is read as well."""
    if isinstance(answer, dict):
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str) and "cover_note" not in answer:
                return _answer_object(answer[key])
        return answer
    text = str(answer or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    return value


def check_answer(statement, measure, answer):
    """Hold the model's answer to the cover note that was read. Any fault stops the run before anything is saved. Returns
    whether the note says the amounts were converted, and the words it says so in."""
    statement, measure = checked_reads(statement, measure)
    value = _answer_object(answer)
    faults = []
    if value.get("statement_id") != statement["id"]:
        faults.append("the answer names statement %s and the statement read is %s" % (value.get("statement_id"), statement["id"]))
    note = value.get("cover_note")
    if not isinstance(note, dict):
        faults.append("the answer gives no judgement of the cover note")
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    mark, says = note.get("mark"), note.get("says")
    says = says if isinstance(says, str) else ""
    text = _plain(statement["cover_note"])
    if mark not in NOTE_MARKS:
        faults.append('the cover note has the mark "%s", which is not one of: %s' % (mark, "; ".join(NOTE_MARKS)))
    elif mark == CONVERTED:
        if not says.strip():
            faults.append("the cover note is said to say the amounts were converted and no words of it are quoted")
        elif len(says) > QUOTE_LIMIT:
            faults.append("the quote of the cover note is longer than %d characters" % QUOTE_LIMIT)
        elif _plain(says) not in text:
            faults.append("the quote of the cover note is not in the note word for word")
        elif not any(word in says.lower() for word in CURRENCY_WORDS):
            faults.append("the words quoted from the cover note say nothing of a currency or a conversion")
    elif says.strip():
        faults.append("the cover note is said to say nothing of a currency conversion and still quotes words")
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"statement_id": statement["id"], "converted": mark == CONVERTED, "says": _plain(says) if mark == CONVERTED else ""}


def row_mark(m):
    """The mark of one row, from the system's measure alone."""
    if m.get("counted_under_row"):
        return "declared twice"
    if m.get("operator_holds_records_of_the_route") == "no":
        return "no own record"
    if m.get("same_on_both_sides") == "yes":
        return "agrees"
    if m.get("within_tolerance") == "yes":
        return "within tolerance"
    return "differs"


def row_cause(m, judged):
    """The likely cause of one row, from the facts of the system's measure and the checked reading of the cover note. A
    hyphen for a row that agrees, and for a row within tolerance that nothing points to a cause for."""
    mark = row_mark(m)
    if mark == "agrees":
        return "-"
    if mark == "within tolerance":
        return ROUNDING if judged["converted"] else "-"
    if mark == "declared twice":
        return TWICE
    if mark == "no own record":
        return NO_ROUTE
    edges = m.get("days_at_the_edges")
    if isinstance(edges, dict) and edges.get("day_equal_to_the_difference"):
        return DAY_TWICE
    if m.get("statement_rate_is_an_earlier_rate_of_the_period") == "yes":
        return EARLIER_RATE
    return NO_CAUSE


def what_the_records_show(m, judged):
    """The system's own sentences that bear on the row's mark and cause, word for word."""
    cause = row_cause(m, judged)
    if cause == EARLIER_RATE:
        return _plain(m["rates_sentence"])
    if cause == DAY_TWICE:
        return _plain(m["edge_sentence"])
    if cause == TWICE:
        return _plain(m["declared_twice_sentence"])
    if cause == NO_ROUTE:
        return _plain(m["rates_sentence"])
    if cause == NO_CAUSE:
        return _plain("%s %s %s" % (m["rates_sentence"], m["declared_twice_sentence"], m["edge_sentence"]))
    if cause == ROUNDING:
        return _plain('The cover note says: "%s"' % judged["says"])
    return _plain(m["tolerance_sentence"])


def totals_mark(measure):
    return "agrees" if measure["totals"]["rows_and_stated_total_agree"] == "yes" else "disagree"


def _rows(numbers):
    """Row numbers in a sentence, in lower case: row 5, rows 2 and 4."""
    return "%s %s" % ("row" if len(numbers) == 1 else "rows", _listed(numbers))


def proposal_of(measure, judged):
    """The next step for the settlement analyst, the first of five that fits, from the system's measure alone. Each names a
    step and leaves the decision with the analyst. Every row number and every figure is the measure's."""
    rows, totals = measure["rows"], measure["totals"]
    if totals_mark(measure) == "disagree":
        return "settle the stated total first, the rows add up to %s and the statement states %s" % (
            money(totals["rows_re_added"]), money(totals["stated_total"]))
    no_record = [m["row"] for m in rows if row_mark(m) == "no own record"]
    if no_record:
        one = len(no_record) == 1
        return "ask the partner for the records behind %s before deciding %s, the operator holds none for %s" % (
            _rows(no_record), "it" if one else "them", "its route" if one else "their routes")
    no_cause = [m["row"] for m in rows if row_mark(m) == "differs" and row_cause(m, judged) == NO_CAUSE]
    if no_cause:
        return "look into %s first, the records show no cause for %s" % (
            _rows(no_cause), "its difference" if len(no_cause) == 1 else "their differences")
    open_rows = [m["row"] for m in rows if row_mark(m) in OPEN_MARKS]
    if open_rows:
        if len(open_rows) == 1:
            return "read %s with its likely cause and decide whether to dispute it" % _rows(open_rows)
        return "read %s with their likely causes and decide what is disputed" % _rows(open_rows)
    return NOTHING_TO_ACT


def cause_line(measure, judged):
    """The summary's line on the rows that carry a difference to decide, each with its likely cause."""
    parts = []
    for m in measure["rows"]:
        if row_mark(m) in OPEN_MARKS:
            cause = row_cause(m, judged)
            extra = ", with row %s" % m["declared_twice_with"] if cause == TWICE and m.get("declared_twice_with") else ""
            parts.append("row %s, %s%s" % (m["row"], cause, extra))
    if not parts:
        return "No row carries a difference to decide."
    return "Likely cause from the records, for the rows with a difference to decide: %s. A cause is likely, never found." % "; ".join(parts)


def quiet_line(measure, judged):
    """The summary's line on the rows that are no difference to decide."""
    agree = [m["row"] for m in measure["rows"] if row_mark(m) == "agrees"]
    within = [m["row"] for m in measure["rows"] if row_mark(m) == "within tolerance"]
    parts = []
    if agree:
        parts.append("%s %s." % (_rows_word(agree), "agrees" if len(agree) == 1 else "agree"))
    if within:
        one = len(within) == 1
        rounding = ", a currency rounding by the cover note," if judged["converted"] else ""
        parts.append("%s %s within tolerance%s and %s." % (_rows_word(within), "is" if one else "are", rounding,
                                                          "is not a difference to decide" if one else "are not differences to decide"))
    return " ".join(parts) if parts else "Every row carries a difference to decide."


def summary_lines(statement, measure, judged):
    return [_plain(statement["sentence"]), _plain(measure["totals"]["in_words"]), cause_line(measure, judged),
            quiet_line(measure, judged), DECIDES]


def save_body(statement, measure, judged):
    """The body of the save: one entry for each row of the statement, the totals mark, the proposal, the summary and the author."""
    statement, measure = checked_reads(statement, measure)
    rows = [{"row": m["row"], "likely_cause": row_cause(m, judged), "mark": row_mark(m),
             "what_the_records_show": what_the_records_show(m, judged)} for m in measure["rows"]]
    return {"rows": rows, "totals_mark": totals_mark(measure), "proposal": proposal_of(measure, judged),
            "summary": "\n".join(summary_lines(statement, measure, judged)), "drafted_by": AUTHOR}


# ---------------------------------------------------------------- step 4: write the reply once the system says it saved

def _saved(answer):
    """The save's answer as a dict, also when a step hands it on wrapped in an envelope."""
    answer = _loaded(answer)
    if isinstance(answer, dict) and "applied" not in answer:
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str):
                try:
                    return _saved(answer[key])
                except ValueError:
                    continue
    return answer


def cause_cell(m, judged):
    cause = row_cause(m, judged)
    if cause == "-":
        return "-"
    return _plain("%s. %s" % (_capital(cause), what_the_records_show(m, judged)))


def table_rows(statement, measure, judged):
    out = []
    for m in measure["rows"]:
        difference = m["difference"]["in_words"] + " " + m["tolerance_sentence"]
        out.append([str(m["row"]), "Row %s, %s" % (m["row"], m["route"]), _plain(m["statement"]["in_words"]),
                    _plain(m["own_records"]["in_words"]), _plain(difference), cause_cell(m, judged), row_mark(m)])
    t = measure["totals"]
    out.append([str(len(measure["rows"]) + 1), "Totals",
                "The rows add up to %s; %s states %s" % (money(t["rows_re_added"]), statement["partner_name"], money(t["stated_total"])),
                money(t["own_total"]), _plain(t["in_words"]), "-", totals_mark(measure)])
    return out


def render_reply(statement, measure, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the differences were saved and the
    saved draft holds what was checked."""
    statement, measure = checked_reads(statement, measure)
    saved = _saved(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(saved.get("draft"), dict):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The wholesale system did not say that the differences on %s were saved: %s. Nothing else was done."
                         % (statement["id"], _plain(said)))
    body = save_body(statement, measure, judged)
    draft = saved["draft"]
    held = [{k: r.get(k) for k in ("row", "likely_cause", "mark", "what_the_records_show")} for r in draft.get("rows", [])]
    if (held != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("totals_mark") != body["totals_mark"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != body["drafted_by"]):
        raise SystemExit("The saved draft on %s does not hold the differences that were checked. Read the differences saved on "
                         "the statement before anything else is done." % statement["id"])
    lines = ["Summary"] + summary_lines(statement, measure, judged)
    lines.append("Saved: version %s of the differences, as a draft." % draft.get("version"))
    lines += ["", HEADING, "", "| # | Row and route | Statement | Own records | Difference | Likely cause from the records | Mark |",
              "|---|---|---|---|---|---|---|"]
    for cells in table_rows(statement, measure, judged):
        lines.append("| " + " | ".join(cell if cell else "-" for cell in cells) + " |")
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
