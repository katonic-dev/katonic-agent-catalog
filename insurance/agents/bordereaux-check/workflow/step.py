"""Bordereaux Check, the code steps of the workflow form. Plain Python, standard library only.

The model's one judgement is whether the words of a row's description plainly put the risk in a group the
excluded risks term names. The reinsurance system measures every figure and every date, adds the totals again and
counts the rows. The code here does the rest:

find_bordereau_id(message)       the one bordereau id in the message
prepare(read, asked_for)         checks what was read and builds the question the model answers
check_answer(read, answer)       holds the model's answer to what was read, or stops
save_body(read, judged)          the body of save_bordereau_differences
render_reply(read, judged, saved)   the reply, in the shape the chat form's instructions set

read is what get_bordereau returns and saved what save_bordereau_differences returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

BORDEREAU_ID = r"\bBDX-\d{4}\b"
MARKS = ("not in an excluded group", "in an excluded group")   # the closed list the model chooses from, one for each row
EXCLUDED = "in an excluded group"
# what is wrong, as save_bordereau_differences names it, for each check the system measures
KINDS = {"class": "class_not_allowed", "territory": "outside_territory", "maximum_line": "over_maximum_line",
         "period": "outside_period", "commission": "wrong_commission", "share": "wrong_share",
         "claims_authority": "over_claims_authority", "row_total": "total_does_not_add_up",
         "declared_once": "duplicate_row", "machinery_age": "excluded_risk"}
ON_A_LIMIT = ("maximum_line", "claims_authority", "machinery_age")   # checks where a figure on the limit is within
BOUND = r"\b(more than|above) (\d+) (day|knot|year|metre)s?\b"      # a figure a group of the term asks for
FIGURE = r"\b(\d+) (day|knot|year|metre)s?\b"                       # a figure a description states
QUOTE_WORDS = 2
AUTHOR = "Bordereaux Check (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(value):
    """Text with every run of spaces and line breaks as one space, for comparing a quote with its source."""
    return " ".join(str(value if value is not None else "").split())


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_bordereau_id(message):
    """The one bordereau id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BORDEREAU_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bordereau by its id, for example BDX-8701. It names %s. Nothing was checked or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def checked_read(read, asked_for=""):
    """Stop unless the read is the bordereau asked for and holds together: the rows, the terms and the system's measure
    of the same rows."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("bordereau_id"):
        raise SystemExit("The bordereau was not read. %s" % NOTHING)
    bordereau_id = read["bordereau_id"]
    if asked_for and bordereau_id != asked_for:
        raise SystemExit("The message names %s and the bordereau that was read is %s. %s" % (asked_for, bordereau_id, NOTHING))
    rows, contract, m = read.get("rows"), read.get("contract"), read.get("measured")
    whole = isinstance(rows, list) and bool(rows) and all(isinstance(r, dict) and isinstance(r.get("row_number"), int) for r in rows) \
        and isinstance(contract, dict) and bool(contract.get("contract_id")) and isinstance(contract.get("terms"), list) \
        and all(isinstance(t, dict) and t.get("term") and t.get("heading") for t in contract["terms"]) \
        and isinstance(read.get("sent_by"), dict) and isinstance(m, dict)
    if whole:
        numbers = [r["row_number"] for r in rows]
        terms = [str(t["term"]) for t in contract["terms"]]
        measured, found, totals, due = m.get("rows"), m.get("differences_measured"), m.get("totals"), m.get("premium_due")
        counted, reading = m.get("counted"), m.get("excluded_risks_for_reading")
        whole = len(set(numbers)) == len(numbers) and m.get("bordereau_id") == bordereau_id and m.get("contract_id") == contract["contract_id"] \
            and isinstance(measured, list) and [r.get("row_number") for r in measured if isinstance(r, dict)] == numbers \
            and all(r.get("reference") and r.get("result") in ("within", "outside") and isinstance(r.get("checks"), list) for r in measured) \
            and isinstance(found, list) and all(isinstance(x, dict) and x.get("row_number") in numbers and str(x.get("term")) in terms
                                                and x.get("check") in KINDS and x.get("sentence") for x in found) \
            and isinstance(totals, dict) and isinstance(totals.get("adds_up"), bool) and bool(totals.get("sentence")) \
            and (totals["adds_up"] or str(totals.get("term")) in terms) \
            and (due is None or (isinstance(due, dict) and bool(due.get("sentence")) and isinstance(due.get("late"), bool)
                                 and (not due["late"] or str(due.get("term")) in terms))) \
            and isinstance(counted, dict) and isinstance(counted.get("rows"), int) and isinstance(counted.get("rows_within_every_measured_term"), int) \
            and (reading is None or (isinstance(reading, dict) and str(reading.get("term")) in terms and bool(reading.get("text"))))
    if whole:
        outside = {r["row_number"] for r in measured if r["result"] == "outside"}
        whole = outside == {x["row_number"] for x in found}
    if not whole:
        raise SystemExit("Bordereau %s cannot be read whole: the rows, the terms of the binder or treaty or the system's measure "
                         "is missing or does not hold together. %s" % (bordereau_id, NOTHING))
    return read


def groups_for_reading(read):
    """The groups of the excluded risks term that a description is read against, each in the term's own words. Empty
    where the system gives no such term for this bordereau. Where the system measures the age of machinery, the group
    for it is left out: that result is the system's."""
    reading = read["measured"].get("excluded_risks_for_reading")
    if not reading:
        return []
    text = _words(reading["text"])
    listed = text.split(": ", 1)[1].rstrip(".") if ": " in text else ""
    groups = [g.strip() for g in listed.split("; ") if g.strip()]
    if len(groups) < 2 or len(set(groups)) != len(groups):
        raise SystemExit("Term %s of %s cannot be read as a list of excluded groups, so no description was read. %s"
                         % (reading["term"], read["contract"]["contract_id"], NOTHING))
    limits = {c.get("limit") for r in read["measured"]["rows"] for c in r["checks"] if c.get("check") == "machinery_age"}
    if limits:
        by_age = [g for g in groups if len(limits) == 1 and "%s years" % list(limits)[0] in g]
        if len(by_age) != 1:
            raise SystemExit("The system measures the age of machinery, and the group of term %s it measures cannot be told from the "
                             "others, so no description was read. %s" % (reading["term"], NOTHING))
        groups.remove(by_age[0])
    return groups


def prepare(read, asked_for=""):
    """Check the read, then build what the model is given: the description of every row and the excluded groups. Where
    the system gives no term with excluded risks, the model is given nothing to read and its answer is not used."""
    read = checked_read(read, asked_for)
    groups = groups_for_reading(read)
    reference = {r["row_number"]: r["reference"] for r in read["measured"]["rows"]}
    question = {"bordereau_id": read["bordereau_id"], "kind": read.get("kind_label", ""),
                "term": str(read["measured"]["excluded_risks_for_reading"]["term"]) if groups else "",
                "excluded_groups": groups,
                "rows": [{"row_number": r["row_number"], "reference": reference[r["row_number"]], "description": r.get("description", "")}
                         for r in read["rows"]] if groups else []}
    if not groups:
        question["note"] = "The system gives no term with excluded risks for this bordereau. There is nothing to read: answer with an empty list of rows."
    return question


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "rows" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("rows"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named rows. %s" % NOTHING)
    return answer


def quoted_from(quote, text):
    """True where the quote stands in the text word for word and starts and ends on whole words."""
    at = text.find(quote) if quote else -1
    while at >= 0:
        before, after = text[at - 1:at], text[at + len(quote):at + len(quote) + 1]
        if not (before.isalnum() and quote[0].isalnum()) and not (after.isalnum() and quote[-1].isalnum()):
            return True
        at = text.find(quote, at + 1)
    return False


def figure_fault(group, words):
    """Where a group asks for one figure (more than a number of days, above a number of knots) the words quoted from the
    description must state a figure in that unit, and it must be above the figure of the term. Returns the fault."""
    bounds = re.findall(BOUND, group)
    if len(bounds) != 1:
        return ""
    how, asked, unit = bounds[0][0], int(bounds[0][1]), bounds[0][2]
    same = [int(n) for n, u in re.findall(FIGURE, words) if u == unit]
    if not same:
        return "the group asks for %s %d %ss and the words quoted state no figure in %ss" % (how, asked, unit, unit)
    if max(same) <= asked:
        return "the group asks for %s %d %ss and the words quoted state %d" % (how, asked, unit, max(same))
    return ""


def check_answer(read, answer):
    """Hold the model's answer to the bordereau that was read. Returns one judged row for each row of the bordereau, in
    the bordereau's order: row_number, mark, group, words. Where the system gives no term with excluded risks the answer
    is not used and no row is returned. Any fault stops the run before anything is saved."""
    read = checked_read(read)
    groups = groups_for_reading(read)
    if not groups:
        return []
    answer = parse_answer(answer)
    by_number = {r["row_number"]: r for r in read["rows"]}
    reference = {r["row_number"]: r["reference"] for r in read["measured"]["rows"]}
    faults = []
    if answer.get("bordereau_id") != read["bordereau_id"]:
        faults.append("it names bordereau %s and the bordereau read is %s" % (answer.get("bordereau_id"), read["bordereau_id"]))
    rows = [row for row in answer["rows"] if isinstance(row, dict)]
    if len(rows) != len(answer["rows"]):
        faults.append("an entry of rows is not an object")
    given = [row.get("row_number") for row in rows]
    for number in by_number:
        if given.count(number) == 0:
            faults.append("row %s is missing" % number)
        elif given.count(number) > 1:
            faults.append("row %s is given %d times" % (number, given.count(number)))
    for number in sorted({str(x) for x in given if isinstance(x, bool) or x not in by_number}):
        faults.append("%s is not a row of the bordereau" % number)
    judged = {}
    for row in rows:
        number = row.get("row_number")
        if isinstance(number, bool) or number not in by_number:
            continue
        name, mark, group, words = "row %s" % number, row.get("mark"), _words(row.get("group")), _words(row.get("words"))
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (name, mark, ", ".join(MARKS)))
            continue
        if row.get("reference") != reference[number]:
            faults.append("%s is given the reference %s and the bordereau says %s" % (name, row.get("reference"), reference[number]))
        if mark != EXCLUDED:
            if group or words:
                faults.append("%s is marked as not in an excluded group and still names a group or quotes words" % name)
            group, words = "", ""
        else:
            if group not in groups:
                faults.append("%s names a group that is not one of the excluded groups given, word for word" % name)
            if len(words.split()) < QUOTE_WORDS or not quoted_from(words, _words(by_number[number].get("description"))):
                faults.append("%s does not quote its description word for word, in at least %d whole words" % (name, QUOTE_WORDS))
            elif group in groups and figure_fault(group, words):
                faults.append("for %s %s" % (name, figure_fault(group, words)))
        judged[number] = {"row_number": number, "mark": mark, "group": group, "words": words}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return [judged[number] for number in by_number]


def differences(read, judged):
    """Every table row above the closing row, in the table's order: the system's measured differences, the totals where
    they do not add up, the premium where it is late, then the rows read from a description."""
    m, contract = read["measured"], read["contract"]
    heading = {str(t["term"]): t["heading"] for t in contract["terms"]}
    rows = {r["row_number"]: r for r in m["rows"]}
    sent = {r["row_number"]: r for r in read["rows"]}

    def entry(number, kind, term, mark, finding, what=""):
        term = str(term)
        if number:
            cell, name = "Row %s: %s, %s" % (number, rows[number]["reference"], rows[number].get("insured", "")), "row %s" % number
        else:
            cell, name = what.capitalize(), what
        return {"row_number": number, "kind": kind, "term": term, "term_cell": "%s: %s" % (term, heading[term]), "mark": mark,
                "finding": finding, "row_cell": cell, "name": name,
                "says": "row %s (%s) differs from term %s, %s" % (number, rows[number]["reference"], term, heading[term]) if number else ""}

    out = []
    for x in m["differences_measured"]:
        out.append(entry(x["row_number"], KINDS[x["check"]], x["term"], "measured", x["sentence"]))
    if not m["totals"]["adds_up"]:
        out.append(entry(0, "total_does_not_add_up", m["totals"]["term"], "measured", m["totals"]["sentence"], "totals"))
        out[-1]["says"] = "the totals do not add up, term %s, %s" % (out[-1]["term"], heading[out[-1]["term"]])
    if m.get("premium_due") and m["premium_due"]["late"]:
        out.append(entry(0, "other", m["premium_due"]["term"], "measured", m["premium_due"]["sentence"], "premium"))
        out[-1]["says"] = "the net premium is late, term %s, %s" % (out[-1]["term"], heading[out[-1]["term"]])
    reading = m.get("excluded_risks_for_reading")
    for j in judged:
        if j["mark"] == EXCLUDED:
            said = _words(sent[j["row_number"]].get("description"))
            out.append(entry(j["row_number"], "excluded_risk", reading["term"], "read from the description",
                             '"%s" which the term excludes: %s' % (said, j["group"])))
            out[-1]["says"] = "row %s (%s) is read from its description as a risk that term %s, %s, excludes" % (
                j["row_number"], rows[j["row_number"]]["reference"], reading["term"], heading[str(reading["term"])])
            out[-1]["note"] = 'The description says "%s". Term %s excludes: %s.' % (said, reading["term"], j["group"])
    return out


def save_body(read, judged):
    """The body of save_bordereau_differences. Every note of a measured difference is the system's sentence. The system
    stores its own measured differences beside the draft."""
    read = checked_read(read)
    found = differences(read, judged)
    counted, totals = read["measured"]["counted"], read["measured"]["totals"]
    if found:
        shows = "; ".join(e["says"] for e in found)
        shows = shows[0].upper() + shows[1:] + "."
    else:
        shows = "Every row is within every measured term."
    if judged and not [e for e in found if e["mark"] == "read from the description"]:
        shows += " No description puts a risk in an excluded group."
    return {"overall": "differences_found" if found else "no_differences",
            "differences": [{"row_number": e["row_number"], "kind": e["kind"], "term": e["term"], "note": e.get("note") or e["finding"]}
                            for e in found],
            "suggested_step": "a_person_queries_it_with_the_sender" if found else "no_action",
            "summary": "%d rows are on the bordereau, as the system counts them. %s %s" % (counted["rows"], shows, totals["sentence"]),
            "drafted_by": AUTHOR}


def within_and_not_listed(read):
    """One sentence for each row the system says is exactly on a limit, or over the claims authority with an agreement
    reference: within, and not a difference. Found from the system's own check: within, with the measured figure not
    under the limit."""
    out = []
    for r in read["measured"]["rows"]:
        for c in r["checks"]:
            measured, limit = c.get("measured"), c.get("limit")
            numbers = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (measured, limit))
            if c.get("check") in ON_A_LIMIT and c.get("result") == "within" and numbers and measured >= limit:
                out.append("Row %s (%s) is within and is not listed: %s" % (r["row_number"], r["reference"], c["sentence"]))
    return out


def render_reply(read, judged, saved):
    """The reply in the chat form's shape. Every figure stands inside a sentence of the system, as the system wrote it."""
    read, saved = checked_read(read), _loaded(saved)
    bordereau_id, m, contract = read["bordereau_id"], read["measured"], read["contract"]
    body, found = save_body(read, judged), differences(read, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance system did not say that the draft for bordereau %s was saved. No reply was written." % bordereau_id)
    kept = [(x.get("row_number"), x.get("kind"), x.get("term")) for x in draft.get("differences") or [] if isinstance(x, dict)]
    stored = draft.get("measured_by_the_system") or {}
    if draft.get("overall") != body["overall"] or kept != [(x["row_number"], x["kind"], x["term"]) for x in body["differences"]] \
            or stored.get("differences_measured") != m["differences_measured"] or stored.get("totals_add_up") is not m["totals"]["adds_up"]:
        raise SystemExit("The saved draft for bordereau %s, version %s, does not hold the differences that were checked. No reply "
                         "was written. Read the drafts on the bordereau before relying on any of them." % (bordereau_id, draft["version"]))

    sender, role = read["sent_by"].get("name", ""), read["sent_by"].get("role", "")
    counted, totals = m["counted"], m["totals"]
    was_read = bool(judged)
    read_rows = [e for e in found if e["mark"] == "read from the description"]
    result = {r["row_number"]: r["result"] for r in m["rows"]}

    if found:
        shows = "The check shows: %s." % "; ".join(e["says"] for e in found)
    else:
        shows = "Every row is within the terms." + (" No description puts a risk in an excluded group." if was_read else "")
    total_line = totals["sentence"]
    commission = totals.get("commission_at_the_rate_of_the_term")
    if commission and commission.get("difference") != 0:
        total_line += " " + commission["sentence"]
    if totals.get("without_the_rows_declared_twice"):
        total_line += " " + totals["without_the_rows_declared_twice"]["sentence"]
    summary = ["Summary",
               "Bordereau %s: %s, under %s (%s), sent by %s, %s, for %s to %s, received on %s."
               % (bordereau_id, read.get("kind_label", ""), contract["contract_id"], contract.get("title", ""), sender, role,
                  long_date(read["period_start"]), long_date(read["period_end"]), long_date(read["received_on"])),
               shows, total_line]
    if m.get("premium_due"):
        summary.append(m["premium_due"]["sentence"])
    summary.append("To decide: the reinsurance accountant decides what is queried with the sender, %s." % sender if found
                   else "To decide: there is nothing for the reinsurance accountant to decide.")
    summary.append("Saved: the draft list of differences was saved as version %s." % draft["version"])

    closing = ["%d of %d rows are within every measured term, as the system counts them."
               % (counted["rows_within_every_measured_term"], counted["rows"])]
    for e in read_rows:
        if result[e["row_number"]] == "within":
            closing.append("The count is of the measured terms only: row %s is in it and is listed above from its description." % e["row_number"])
    closing += within_and_not_listed(read)
    if was_read:
        closing.append("No other description puts a risk in an excluded group." if read_rows
                       else "No description puts a risk in an excluded group.")
    table = [(e["row_cell"], e["term_cell"], e["mark"], e["finding"]) for e in found]
    table.append(("Rows within terms", "-", "within terms", " ".join(closing)))

    if found:
        named = []
        for e in found:
            at = next((x for x in named if e["row_number"] and x[0] == e["name"]), None)
            if at:
                at[1].append(e["term"])
            else:
                named.append((e["name"], [e["term"]]))
        proposal = "query with the sender: %s, for the reinsurance accountant to decide" % "; ".join(
            "%s (%s)" % (name, ", ".join("term %s" % t for t in terms)) for name, terms in named)
    else:
        proposal = "no differences: %s is within the terms of %s" % (bordereau_id, contract["contract_id"])

    out = summary + ["", "Draft bordereau differences. For the reinsurance accountant. Not issued.", "",
                     "| # | Row | Term | Mark | Finding |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(table, start=1)]
    out += ["", "Proposal: " + _plain(proposal)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json answer.json             prints the body of the save
    # python step.py "a message that names BDX-8701"   prints the bordereau id
    if len(sys.argv) == 3:
        got, said = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        prepare(got)
        print(json.dumps(save_body(got, check_answer(got, said)), indent=1))
    else:
        print(find_bordereau_id(" ".join(sys.argv[1:])))
