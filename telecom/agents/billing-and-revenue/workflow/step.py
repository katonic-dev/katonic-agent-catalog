"""Billing & Revenue, the fixed steps as plain Python: the logic of the three Code steps of workflow/README.md.

Standard library only. Each Code step of the workflow holds the functions it needs from this file, unchanged, and a test next to
the simulated operator (demo-operator/tests/test_workflow_steps_billing_and_revenue.py) holds each code-step text to this file.

The billing system already does almost all of this job. One read of a revenue assurance run gives every row with its rated amount,
its billed amount, its difference, whether it is within tolerance, and what its records say, each fact as a field or a yes or no:
whether the rule of a usage record was in force on the usage date, whether the record was loaded by the close, whether the billed
amount equals the working for part of a period, the billed lines and the discounts one by one. Why a row differs follows from those
facts by a fixed order of questions, so there is no model step: code reads every row, groups the rows, and writes every cell, the
summary, the body of the save and the reply. The count and the total of each group are the billing system's: the save adds them
to each group, and the reply takes them from the save's answer. Code adds up nothing.

find_run_id(message)              the one run id the message gives
checked_run(run, asked_for)       the read of the run, or a stop
save_body(run, asked_for)         the body of the save: the groups, the proposal, the summary, the author
render_reply(run, saved, asked)   the reply, in the shape the agent's instructions set

run is what the read of the run returns and saved what the save returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re

RUN_ID = r"\bRA-\d{4}\b"
NOTHING = "Nothing was grouped and nothing was saved."
AUTHOR = "Billing & Revenue (workflow form)"
TEXT_KEYS = ("text", "result", "output", "content", "response")
RUN_KEYS = ("id", "cycle", "bills_compared_in_words", "complete", "complete_in_words", "usage_files_not_loaded", "rows_over_tolerance",
            "rows_within_tolerance", "net_in_words", "rows")
ROW_KEYS = ("row", "account_id", "kind", "tolerance", "difference_in_words", "what_the_records_say")
RECORD_KEYS = ("plan_changes", "usage_records", "billed_lines", "discounts_on_record", "discounts_applied_on_the_bill",
               "working_for_part_of_a_period", "in_words")
WITHIN, OVER = "within tolerance", "over tolerance"
SHOWN, NO_CAUSE_SHOWN, EXPLAINED, INCOMPLETE = "likely cause shown", "no cause shown", "explained", "incomplete"
CAUSE_WITHIN = "Within tolerance"
CAUSE_EXPLAINED = "A change of plan, billed as the working for part of a period gives"
CAUSE_BOTH_PLANS = "A plan changed in the period and both plans billed in full"
CAUSE_NOT_THE_WORKING = "A plan changed in the period and the billed amount is not the working"
CAUSE_ENDED = "A rating rule applied after its end date"
CAUSE_NOT_STARTED = "A rating rule applied before it came into force"
CAUSE_LATE = "Usage rated and not billed: the record was loaded after the close"
CAUSE_NO_USAGE = "Billed with no usage record"
CAUSE_TWICE = "A discount applied twice"
CAUSE_NOT_APPLIED = "A discount on record and not applied"
CAUSE_DISCOUNTS = "The discounts applied on the bill and the discounts on record are not the same in number"
CAUSE_NONE = "The records show no cause"
ENDED = r"\b([A-Z]{2}-\d+) ended on (\d{1,2} [A-Z][a-z]{2} \d{4}): it was not in force on the usage date"
STARTED = r"\b([A-Z]{2}-\d+) came into force on (\d{1,2} [A-Z][a-z]{2} \d{4}): it was not in force on the usage date"
MONTHLY = r"(USD [\d,]+\.\d{2}) for \d+ of \d+ days"
PROPOSAL_LOAD = "load the %s of %s and run the comparison again before deciding on any row"
PROPOSAL_NO_CAUSE = "look into %s first, the records show no cause"
PROPOSAL_LIKELY = "check %s first, the largest group with a likely cause: %s"
PROPOSAL_EXPLAINED = "nothing to act on, the records explain every difference over the tolerance"
PROPOSAL_NOTHING_OVER = "nothing to act on, no difference is over the tolerance"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft revenue assurance findings. For the revenue assurance team. Not issued."
DECIDES = "The revenue assurance team decides what is an error and corrects it. No bill was corrected."
NOTHING_OVER = "No difference is over the tolerance. Nothing is raised as a finding."


# ---------------------------------------------------------------- step 1: the one run id in the message

def find_run_id(message):
    """The one revenue assurance run id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RUN_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one revenue assurance run by its id, for example RA-4301. It names %s. %s"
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


def _rows_word(numbers):
    return "%s %s" % ("row" if len(numbers) == 1 else "rows", _listed(numbers))


def _capital(text):
    return text[:1].upper() + text[1:]


def _sentence(text):
    """A phrase the system gives in place of a list, such as "no discount on record", as a sentence."""
    text = _plain(text)
    return _capital(text) + ("" if text.endswith(".") else ".")


def _list(value):
    """A part of a row's records that the system gives as a list, or as a phrase when there is none."""
    return value if isinstance(value, list) else []


def money(amount):
    """An amount the system gave, written as the system's sentences write it: USD 24.00, USD -10.00."""
    return "USD {:,.2f}".format(amount)


# ---------------------------------------------------------------- step 2: check the read, group the rows, build the save

def checked_run(run, asked_for=""):
    """The read of the run as a Python value, or a stop: it must be the run asked for, and hold every part the findings are
    written from. A run the system does not hold stops with the two sentences the instructions set."""
    run = _loaded(run)
    if not isinstance(run, dict) or not run.get("id"):
        said = (run.get("detail") or run.get("message") or "") if isinstance(run, dict) else str(run or "")
        if asked_for and "holds no revenue assurance run" in str(said):
            raise SystemExit("The billing system holds no revenue assurance run with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The revenue assurance run was not read. %s" % NOTHING)
    if asked_for and run["id"] != asked_for:
        raise SystemExit("The message names %s and the run that was read is %s. %s" % (asked_for, run["id"], NOTHING))
    missing = [key for key in RUN_KEYS if key not in run]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the findings cannot be written from it. %s"
                         % (run["id"], ", ".join(missing), NOTHING))
    rows = run["rows"]
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The read of %s holds no row, so there is nothing to group. %s" % (run["id"], NOTHING))
    numbers = [r.get("row") for r in rows]
    if len(set(numbers)) != len(numbers):
        raise SystemExit("The read of %s gives a row number twice: %s. %s" % (run["id"], _listed(numbers), NOTHING))
    for r in rows:
        lacking = [key for key in ROW_KEYS if key not in r]
        lacking += [key for key in RECORD_KEYS if key not in (r.get("what_the_records_say") or {})]
        if lacking:
            raise SystemExit("The read of row %s of %s does not hold %s. %s" % (r.get("row"), run["id"], ", ".join(lacking), NOTHING))
        if r["tolerance"] not in (WITHIN, OVER):
            raise SystemExit('Row %s of %s is "%s", which is neither %s nor %s. %s'
                             % (r["row"], run["id"], r["tolerance"], WITHIN, OVER, NOTHING))
    over = [r["row"] for r in rows if r["tolerance"] == OVER]
    within = [r["row"] for r in rows if r["tolerance"] == WITHIN]
    if over != list(run["rows_over_tolerance"]) or within != list(run["rows_within_tolerance"]):
        raise SystemExit("The rows of %s and its lists of rows over and within tolerance do not agree. %s" % (run["id"], NOTHING))
    if run["complete"] not in ("yes", "no"):
        raise SystemExit("The read of %s does not say whether its comparison is complete. %s" % (run["id"], NOTHING))
    return run


def _not_in_force(records):
    return [u for u in _list(records["usage_records"]) if u.get("rule_in_force_on_the_usage_date") == "no"]


def _late(records):
    return [u for u in _list(records["usage_records"]) if u.get("loaded_by_the_close") == "no"]


def _billed_lines(records):
    """The billed lines in a sentence, from the system's fields: each description, amount and the rule the bill names."""
    lines = _list(records["billed_lines"])
    if not lines:
        return _sentence(records["billed_lines"])
    parts = ["%s, %s, %s" % (x["description"], money(x["amount"]),
                             "under " + x["rating_rule_on_the_bill"] if x.get("rating_rule_on_the_bill", "no rating rule") != "no rating rule"
                             else "with no rating rule on the bill") for x in lines]
    return "%s on the bill: %s." % ("Billed line" if len(parts) == 1 else "Billed lines", "; ".join(parts))


def row_cause(r):
    """The likely cause of one row, from the system's facts alone, by the order of questions of the instructions. Returns the
    cause cell and the kind of the row: within, explained, shown or none."""
    records = r["what_the_records_say"]
    changes = _list(records["plan_changes"])
    working = records["working_for_part_of_a_period"]
    if r["tolerance"] == WITHIN:
        return CAUSE_WITHIN, "within"
    if changes and isinstance(working, dict):
        if working.get("billed_amount_equals_the_working") == "yes":
            return CAUSE_EXPLAINED, "explained"
        charges = sorted(re.findall(MONTHLY, working.get("sentence", "")))
        billed = sorted(money(x["amount"]) for x in _list(records["billed_lines"]))
        return (CAUSE_BOTH_PLANS if charges and billed == charges else CAUSE_NOT_THE_WORKING), "shown"
    off = _not_in_force(records)
    if off:
        sentence = off[0].get("sentence", "")
        ended, started = re.search(ENDED, sentence), re.search(STARTED, sentence)
        if ended:
            return "%s (%s, ended on %s)" % (CAUSE_ENDED, ended.group(1), ended.group(2)), "shown"
        if started:
            return "%s (%s, in force from %s)" % (CAUSE_NOT_STARTED, started.group(1), started.group(2)), "shown"
        raise SystemExit("Row %s says a rating rule was not in force on the usage date, and its record does not say when the rule "
                         "ended or came into force. %s" % (r["row"], NOTHING))
    if _late(records) and not _list(records["billed_lines"]):
        return CAUSE_LATE, "shown"
    if r["kind"] == "usage" and _list(records["billed_lines"]) and not _list(records["usage_records"]):
        return CAUSE_NO_USAGE, "shown"
    on_record, applied = _list(records["discounts_on_record"]), _list(records["discounts_applied_on_the_bill"])
    if len(on_record) != len(applied):
        if len(on_record) == 1 and len(applied) == 2 and all(x.get("discount_id") == on_record[0].get("id") for x in applied):
            return CAUSE_TWICE, "shown"
        if on_record and not applied:
            return CAUSE_NOT_APPLIED, "shown"
        return CAUSE_DISCOUNTS, "shown"
    return CAUSE_NONE, "none"


def what_the_records_show(r):
    """The system's own sentences that bear on the row's cause, word for word, with the record ids they name."""
    records = r["what_the_records_say"]
    cause, kind = row_cause(r)
    parts = [r["difference_in_words"]]
    changes = _list(records["plan_changes"])
    working = records["working_for_part_of_a_period"]
    if kind == "within":
        pass
    elif kind == "explained" or cause in (CAUSE_BOTH_PLANS, CAUSE_NOT_THE_WORKING):
        parts += [c["sentence"] for c in changes] + [working["sentence"]]
        if kind != "explained":
            parts.append(_billed_lines(records))
    elif cause.startswith(CAUSE_ENDED) or cause.startswith(CAUSE_NOT_STARTED):
        parts += [u["sentence"] for u in _not_in_force(records)] + [_billed_lines(records)]
    elif cause == CAUSE_LATE:
        parts += [u["sentence"] for u in _late(records)] + [records["in_words"]]
    elif cause == CAUSE_NO_USAGE:
        parts.append(records["in_words"])
    elif kind == "shown":
        parts += [x["sentence"] for x in _list(records["discounts_on_record"])] + [records["in_words"]]
    else:
        parts += [u["sentence"] for u in _list(records["usage_records"])] or [_sentence(records["usage_records"])]
        parts += ([c["sentence"] for c in changes] + [working["sentence"]]) if changes and isinstance(working, dict) else [_sentence(records["plan_changes"])]
        parts += [x["sentence"] for x in _list(records["discounts_on_record"])] or [_sentence(records["discounts_on_record"])]
        parts.append(records["in_words"])
    return _plain(" ".join(_plain(p) for p in parts))


def group_rows(run):
    """Every row of the run in one group: the rows that share a cause cell are one group. The groups with a likely cause come first,
    in the order of their lowest row, then the group whose records show no cause, then the explained group, then the group within
    tolerance. In a run whose comparison is not complete, every group is marked incomplete."""
    found = {}
    for r in sorted(run["rows"], key=lambda r: r["row"]):
        cause, kind = row_cause(r)
        group = found.setdefault(cause, {"likely_cause": cause, "kind": kind, "rows": [], "shows": []})
        group["rows"].append(r["row"])
        group["shows"].append(what_the_records_show(r))
    order = {"shown": 0, "none": 1, "explained": 2, "within": 3}
    groups = sorted(found.values(), key=lambda g: (order[g["kind"]], g["rows"][0]))
    marks = {"shown": SHOWN, "none": NO_CAUSE_SHOWN, "explained": EXPLAINED, "within": WITHIN}
    return [{"likely_cause": g["likely_cause"], "rows": g["rows"], "what_the_records_show": _plain(" ".join(g["shows"])),
             "mark": marks[g["kind"]] if run["complete"] == "yes" else INCOMPLETE, "kind": g["kind"]} for g in groups]


def _day(iso):
    """2026-11-24 as 24 Nov 2026."""
    year, month, day = (int(x) for x in str(iso)[:10].split("-"))
    return "%d %s %d" % (day, MONTHS[month - 1], year)


def proposal_of(run, groups):
    """The next step for the revenue assurance team, the first of five that fits: a comparison that is not complete, the usage
    files the run names as not loaded; no row over the tolerance; the first group whose records show no cause; the largest group
    with a likely cause, the first of them where two are as large; every difference over the tolerance explained. Each row number,
    date and cause is the read's or the group's. None of them says a row is an error or decides anything."""
    if run["complete"] != "yes":
        files = run["usage_files_not_loaded"] or []
        return PROPOSAL_LOAD % ("usage file" if len(files) == 1 else "usage files", _listed([_day(x) for x in files]) or "the period")
    if not run["rows_over_tolerance"]:
        return PROPOSAL_NOTHING_OVER
    none = [g for g in groups if g["kind"] == "none"]
    if none:
        return PROPOSAL_NO_CAUSE % _rows_word(none[0]["rows"])
    shown = [g for g in groups if g["kind"] == "shown"]
    if shown:
        largest = max(shown, key=lambda g: (len(g["rows"]), -g["rows"][0]))
        return PROPOSAL_LIKELY % (_rows_word(largest["rows"]), largest["likely_cause"][:1].lower() + largest["likely_cause"][1:])
    return PROPOSAL_EXPLAINED


def records_line(run, groups):
    """The summary's line on what the records show: the groups with a likely cause, the rows with no cause, and the rows that are
    no finding."""
    if not run["rows_over_tolerance"]:
        return NOTHING_OVER
    parts = []
    shown = ["%s, %s" % (_rows_word(g["rows"]), g["likely_cause"][:1].lower() + g["likely_cause"][1:]) for g in groups if g["kind"] == "shown"]
    if shown:
        parts.append("Likely cause from the records: %s." % "; ".join(shown))
    for g in groups:
        if g["kind"] == "none":
            parts.append("The records show no cause for %s." % _rows_word(g["rows"]))
    quiet = [("%s, explained by the working" if g["kind"] == "explained" else "%s, within tolerance") % _rows_word(g["rows"])
             for g in groups if g["kind"] in ("explained", "within")]
    if quiet:
        parts.append("No finding: %s." % "; ".join(quiet))
    if run["complete"] != "yes":
        parts.append("The comparison is not complete, so every group is marked incomplete.")
    return " ".join(parts)


def summary_lines(run, groups):
    return ["%s: %s %s" % (run["id"], _plain(run["cycle"]["in_words"]), _plain(run["bills_compared_in_words"])),
            _plain(run["complete_in_words"]), _plain(run["net_in_words"]), records_line(run, groups), DECIDES]


def save_body(run, asked_for=""):
    """Check the read, then build the body of the save: one group for each likely cause, the proposal, the summary and the author.
    The system adds the count and the total of each group itself."""
    run = checked_run(run, asked_for)
    groups = group_rows(run)
    return {"groups": [{k: g[k] for k in ("likely_cause", "rows", "what_the_records_show", "mark")} for g in groups],
            "proposal": proposal_of(run, groups), "summary": "\n".join(summary_lines(run, groups)), "drafted_by": AUTHOR}


# ---------------------------------------------------------------- step 3: write the reply once the system says it saved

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


def render_reply(run, saved, asked_for=""):
    """The reply in the shape the instructions set, written only when the system says the findings were saved and the saved
    draft holds what was checked. The count and the total of each group are the ones the system added when it saved."""
    run = checked_run(run, asked_for)
    saved = _saved(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(saved.get("draft"), dict):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The billing system did not say that the findings on %s were saved: %s. Nothing else was done."
                         % (run["id"], _plain(said)))
    body = save_body(run, asked_for)
    draft = saved["draft"]
    held = [{k: g.get(k) for k in ("likely_cause", "rows", "what_the_records_show", "mark")} for g in draft.get("groups", [])]
    totals = [g.get("count_and_total") for g in draft.get("groups", [])]
    if (held != body["groups"] or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]
            or draft.get("drafted_by") != body["drafted_by"] or draft.get("rows_in_no_group")
            or [g.get("count") for g in draft["groups"]] != [len(g["rows"]) for g in body["groups"]]
            or not all(isinstance(t, str) and t for t in totals)):
        raise SystemExit("The saved findings on %s, version %s, are not the findings that were checked. No reply was written. Read the "
                         "findings saved on the run before relying on any of them." % (run["id"], draft.get("version")))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the findings, as a draft." % draft.get("version"))
    lines += ["", HEADING, "", "| # | Likely cause | Rows | Count and total | What the records show | Mark |", "|---|---|---|---|---|---|"]
    for n, (g, total) in enumerate(zip(body["groups"], totals), start=1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, _plain(g["likely_cause"]), "; ".join(str(x) for x in g["rows"]),
                                                       _plain(total), g["what_the_records_show"], g["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
