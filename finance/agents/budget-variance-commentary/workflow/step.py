"""Budget Variance Commentary, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The receivables system's read of a cost centre's closed month gives every row: the
account line, the rule, the standing in the words of the marks and the system's sentence, the figures and parts of each
line it names for comment, and then the proposal its rules give. The agent's instructions tell the model to judge no row
again, to quote each sentence in full, to give the system's proposal, and to write the commentary from those figures
only, adding no reason. So nothing is left for a model to judge, and code does the whole job:

find_cost_centre_and_month(message, ...)  the one cost centre and the month the message or the form names
checked_rows(read, asked_for)             holds the system's rows to the budget line and to account order, or stops
commentary(read)                          the commentary, from the system's figures of each commented line
save_body(read, asked_for)                the body of save_variance_commentary
render_reply(read, saved)                 the reply, in the shape the agent's instructions set

read is what get_variance_commentary returns and saved what save_variance_commentary returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

COST_CENTRE_ID = r"\bCC-\d{3}\b"
MONTH = r"^(?:|today|-|[A-Za-z]{3,9},? \d{4}|\d{4}-\d{2})$"
AUTHOR = "Budget Variance Commentary (workflow)"
NOTHING = "Nothing was saved."
MARKS = ("within threshold", "explained", "unexplained part", "not checked", "control point", "disagree", "rules silent",
         "worked out")
SPLIT = ("within threshold", "explained", "unexplained part", "not checked", "control point")   # cells split at the first semicolon
COMMENTED = ("explained", "unexplained part", "control point")   # marks a commented line can carry
TOTAL = "Cost centre total"
ORDER = ((("rules silent",), "for the finance business partner, the rules do not cover it"),
         (("disagree",), "for the finance business partner, the records disagree"),
         (("control point",), "for the finance business partner, a control point first"),
         (("unexplained part",), "for the finance business partner, unexplained variance to follow up"))
OTHERWISE = "for the finance business partner, fully explained"
TO_SHOW = ("unexplained part", "disagree", "rules silent")   # rows the summary gives with their fact
SETTLE = ("disagree", "rules silent")
NONE_TO_COMMENT = "The system names no line to comment on for this month."
HEADING = "Draft variance commentary. For the finance business partner. Not issued."
COLUMNS = "| # | Account line | Budget, actual and variance | Explained and unexplained | Mark |"
RULE_LINE = "|---|---|---|---|---|"
COMMENTARY_HEADING = "The commentary"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def signed(amount):
    """A figure with its sign, as the system's sentences write a variance: +1,250.00, -1,250.00, 0.00."""
    return ("+" if amount > 0 else "-" if amount < 0 else "") + "{:,.2f}".format(abs(amount))


def find_cost_centre_and_month(message, cost_centre="", month=""):
    """The one cost centre the message or the form names, and the month as written: the form's month field, or the words
    after "for" at the end of the message. Nothing in the place of the month leaves it empty, and the system then reads
    the last month ended. No cost centre, two, or a month that is not a month stops the run."""
    text = "%s %s" % (message or "", cost_centre or "")
    found = sorted(set(re.findall(COST_CENTRE_ID, text)))
    if len(found) != 1:
        raise SystemExit("The message must name one cost centre by its id, for example CC-115. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    asked = _plain(month)
    if not asked:
        after = re.search(COST_CENTRE_ID + r"(.*)$", message or "", re.S)
        tail = re.match(r"\s*for\s*(.*?)\s*\.?\s*$", after.group(1), re.S) if after else None
        asked = _plain(tail.group(1)) if tail else ""
    if not re.match(MONTH, asked):
        raise SystemExit('The message must name the month by its name and year, for example October 2026, or leave it empty. '
                         'It names "%s". %s' % (asked, NOTHING))
    return {"cost_centre_id": found[0], "month": asked}


def expected_items(read):
    """The rows the rules give for this budget line, in their order: each account line and each account with an actual
    and no budget line, by account number, then the cost centre total."""
    accounts = [str(x.get("account")) for x in (read.get("lines") or []) + (read.get("unbudgeted_actuals") or []) if isinstance(x, dict)]
    return [a + " " for a in sorted(accounts)] + [TOTAL]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER that is among the marks, otherwise fully explained."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the budget line that was read. Returns the rows, one for each measure in account order
    with the cost centre total last. A month not yet closed stops with the system's sentence. Any fault stops the run
    before anything is saved. No figure is worked out here and no row is judged again."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("month_closed") is False:
        raise SystemExit("%s %s" % (_plain(read.get("sentence")) or "The month is not yet closed.", NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The budget line was not read. %s" % NOTHING)
    bid, added = read["id"], read["added_by_the_company"]
    asked = _loaded(asked_for) if asked_for else {}
    if isinstance(asked, dict) and asked.get("cost_centre_id") and asked["cost_centre_id"] != read.get("cost_centre_id"):
        raise SystemExit("The message names %s and the budget line that was read is %s. %s" % (asked["cost_centre_id"], bid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not isinstance(read.get("cost_centre"), dict):
        raise SystemExit("The system gave no rows or no cost centre for budget line %s. %s" % (bid, NOTHING))
    faults = []
    want = expected_items(read)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(got) != len(want) or not all(isinstance(g, str) and (g == w or (w.endswith(" ") and g.startswith(w)))
                                        for g, w in zip(got, want)):
        faults.append("the rows are not %s, in that order" % "; ".join(w.strip() for w in want))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
    lines = added.get("commented_lines")
    marked = [str(r.get("item")).split(" ")[0] for r in rows if isinstance(r, dict) and r.get("standing") in COMMENTED]
    named = [str(x.get("account")) for x in lines or [] if isinstance(x, dict)]
    must = [str(r.get("item")).split(" ")[0] for r in rows if isinstance(r, dict) and r.get("standing") in ("explained", "unexplained part")]
    if not isinstance(lines, list) or [a for a in marked if a in named] != named or not set(must) <= set(named):
        faults.append("the lines given for the commentary are not the rows marked explained, unexplained part or control point, in their order")
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's variance of budget line %s does not hang together: %s. %s" % (bid, "; ".join(faults), NOTHING))
    return rows


def cells(row):
    """The two middle cells of a row, from the system's sentence: split at its first semicolon for the marks in SPLIT, the
    whole sentence and a hyphen for the others."""
    sentence = _plain(row["sentence"])
    if row["standing"] in SPLIT and ";" in sentence:
        head, _, rest = sentence.partition(";")
        return head.strip(), rest.strip()
    return sentence, "-"


def commentary(read):
    """The commentary: two sentences for each line the system gives as commented, in its order, from its figures only."""
    out = []
    for x in read["added_by_the_company"]["commented_lines"]:
        way = "over budget" if x["variance"] > 0 else "under budget"
        first = "%s %s: %s %s, %s%%." % (x["account"], x["name"], usd(abs(x["variance"])), way, "{:.1f}".format(x["percent"]))
        parts = ["%s %s, \"%s\" (%s)" % (p["kind"], signed(p["amount"]), _plain(p.get("what_it_says")), _plain(p.get("record")))
                 for p in x.get("parts") or []]
        left = ("%s is unexplained." % usd(abs(x["unexplained"]))) if x["unexplained"] else "nothing is unexplained."
        second = ("The parts on record are %s; %s" % ("; ".join(parts), left)) if parts else \
                 "No part is on record; %s" % left
        out.append(first + " " + second)
    return "\n".join(out) if out else NONE_TO_COMMENT


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the month, the total, what the records show, the control points,
    who decides."""
    cc = read["cost_centre"]
    out = ["Budget line %s, %s %s, %s, %s; budget holder %s."
           % (read["id"], cc.get("id"), cc.get("name"), cc.get("entity_id"), read.get("month_written_out"), read.get("budget_holder")),
           "Cost centre total: %s" % _plain(rows[-1]["sentence"])]
    show = ["%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in rows if r["standing"] in TO_SHOW]
    if show:
        out.append("What the records show: " + " ".join(show))
    elif read["added_by_the_company"]["commented_lines"]:
        out.append("What the records show: every commented line is explained.")
    else:
        out.append("What the records show: no line is commented.")
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: line %s of %s, over a stop line, as its row gives it. Each row names the record that holds it, "
                   "and no person is accused." % ("; ".join(control), read["id"]))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    follow = [r["item"] for r in rows if r["standing"] == "unexplained part"]
    first = (", after settling: " + "; ".join(settle)) if settle else ""
    first += (", after following up: " + "; ".join(follow)) if follow else ""
    out.append("The finance business partner decides what goes to the budget holder%s." % first)
    return out


def save_body(read, asked_for=""):
    """The body of save_variance_commentary: the cost centre and the month the system read (the save's query), one row for
    each row the system gives with its two cells and mark, the commentary, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"cost_centre_id": read["cost_centre_id"], "month": read["month_written_out"],
            "rows": [{"account_line": _plain(r["item"]), "budget_actual_and_variance": cells(r)[0],
                      "explained_and_unexplained": cells(r)[1], "mark": r["standing"]} for r in rows],
            "commentary": commentary(read), "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows, the commentary and the proposal that were sent, or no reply is written."""
    bid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "commentary", "proposal")] != [body[k] for k in ("rows", "commentary", "proposal")]:
            raise SystemExit("The saved draft for budget line %s, version %s, does not hold the rows, the commentary and the proposal "
                             "that were checked. No reply was written. Read the commentaries saved on the budget line before relying "
                             "on any of them." % (bid, draft["version"]))
        return "Saved: version %s of the variance commentary is saved as a draft. No budget was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The receivables system did not say that the commentary of budget line %s was saved. No reply was written." % bid)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    out = ["Summary"] + body["summary"].split("\n") + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["account_line"], r["budget_actual_and_variance"], r["explained_and_unexplained"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", COMMENTARY_HEADING] + body["commentary"].split("\n") + ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                                    prints the body of the save
    # python step.py "Write the variance commentary for cost centre CC-115 for October 2026."   prints what is read
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(json.dumps(find_cost_centre_and_month(" ".join(sys.argv[1:]))))
