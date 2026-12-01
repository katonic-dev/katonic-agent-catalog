"""Obligation Register, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the register: the obligation, its contract,
clause and owner, the rule, the standing in the words of the marks and the system's sentence with every due date and
count of days, and then the proposal its rules give. The chat form's instructions tell the model to judge no row again, to
quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge. The code here does
the rest:

find_contract(message)         the one contract id in the message, or today for the run for the company's date
checked_rows(read, asked_for)  holds the system's rows to the register that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_obligation_register
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_obligation_register returns and saved what save_obligation_register returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CONTRACT_ID = r"\b(?:AGR|CTR)-\d{4}\b"
TODAY = "today"
AUTHOR = "Obligation Register (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("due soon", "not due", "overdue", "done", "done late", "waiting", "control point", "disagree", "rules silent")
OBLIGATION = re.compile(r"^OBL-\d{4}$")
NO_EVIDENCE = "Done with no evidence, "
ORDER = ((("rules silent",), "for commercial counsel, the rules do not cover it"),
         (("disagree",), "for commercial counsel, the records disagree"),
         (("control point",), "for commercial counsel, a control point first"),
         (("overdue",), "for commercial counsel, an obligation overdue"),
         (("due soon",), "for the obligation owners, obligations due soon"))
OTHERWISE = "for the obligation owners, nothing due"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("The row names the record and no motive",)
DISAGREE_WORDS = ("neither is chosen",)
HEADING = "Draft obligation register. For commercial counsel. Not issued."
COLUMNS = "| # | Obligation | Contract, clause and owner | Due date | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_contract(message):
    """The one contract the message names: a customer agreement or a procurement contract by its id. A message that names
    no contract and says today asks for the run for the company's date. Two different ids, or neither an id nor today,
    stops the run."""
    found = sorted(set(re.findall(CONTRACT_ID, message or "")))
    if len(found) == 1:
        return found[0]
    if not found and re.search(r"\btoday\b", message or "", re.I):
        return TODAY
    raise SystemExit("The message must name one contract by its id, for example AGR-0000 or CTR-0000, or say today. It "
                     "names %s. %s" % (", ".join(found) if found else "none", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def due_of(row):
    """The due date a row is ordered by, as the system gives it in the row's facts: its due date, or the earliest of the
    due dates it gives each way; None for a row with no date."""
    facts = row.get("facts") if isinstance(row.get("facts"), dict) else {}
    if facts.get("due"):
        return str(facts["due"])
    ways = [str(w.get("due")) for w in facts.get("ways") or [] if isinstance(w, dict) and w.get("due")]
    return min(ways) if ways else None


def order_faults(rows, read):
    """One row for each obligation, in the order of its due date and those with no date last; a control point row right
    after its obligation's row; for one contract, a row for every obligation of it."""
    faults, seen, last = [], [], None
    held = [o.get("id") for o in read.get("obligations") or [] if isinstance(o, dict)]
    dates = []
    for row in rows:
        item = row.get("item") if isinstance(row, dict) else None
        if isinstance(item, str) and OBLIGATION.match(item):
            if item in seen:
                faults.append("the obligation %s has two rows" % item)
            if item not in held:
                faults.append("the row %s is for an obligation the read does not hold" % item)
            seen.append(item)
            last = item
            dates.append(due_of(row))
        elif isinstance(item, str) and item.startswith(NO_EVIDENCE):
            if item[len(NO_EVIDENCE):] != last:
                faults.append("the row %s does not come right after the row of its obligation" % item)
        else:
            faults.append("the row %s is not an obligation or a control point on one" % _plain(item))
    dated = [d for d in dates if d is not None]
    if dated != sorted(dated) or dates != dated + [None] * (len(dates) - len(dated)):
        faults.append("the rows are not in the order of their due dates, those with no date last")
    if not str(read.get("for", "")).startswith(TODAY) and sorted(seen) != sorted(held):
        faults.append("the rows are not one for each obligation of the contract")
    return faults


def fits(item, mark):
    """Whether a row of this kind can carry this mark."""
    if item.startswith(NO_EVIDENCE):
        return mark == "control point"
    return mark in MARKS and mark != "control point"


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the register that was read. Returns the rows in the rules' order. Any fault stops the run
    before anything is saved. No date is worked out here and no row is judged again: the code only checks that the read
    hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("register_id") or not read.get("for") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The obligation register was not read. %s" % NOTHING)
    rid, added = read["register_id"], read["added_by_the_company"]
    if asked_for and not (read["for"] == asked_for or (asked_for == TODAY and str(read["for"]).startswith(TODAY))):
        raise SystemExit("The message names %s and the register that was read is for %s. %s" % (asked_for, read["for"], NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list):
        raise SystemExit("The system gave no rows for %s. %s" % (rid, NOTHING))
    if not rows and not str(read["for"]).startswith(TODAY):
        raise SystemExit("The system gave no rows for %s. %s" % (rid, NOTHING))
    faults = order_faults(rows, read)
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif isinstance(row.get("item"), str) and not fits(row["item"], row["standing"]):
            faults.append('the row %s has the mark "%s", which that row cannot have' % (name, row["standing"]))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not _plain(row.get("source")):
            faults.append("the row %s has no sentence, no rule or no contract and owner" % name)
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the record and no motive" % name)
        if row.get("standing") == "disagree" and not any(w in str(row.get("sentence")).lower() for w in DISAGREE_WORDS):
            faults.append("the row %s marked disagree does not say that neither record is chosen" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's register %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def by_mark(rows):
    """The rows by mark, in the order each mark first comes: "Due soon: OBL-9000; Not due: OBL-9001." No count."""
    groups = {}
    for r in rows:
        groups.setdefault(r["standing"], []).append(_plain(r["item"]))
    return "; ".join("%s: %s" % (m[:1].upper() + m[1:], ", ".join(items)) for m, items in groups.items()) + "." if rows \
        else "No obligation is overdue, due soon, at a control point, disagreeing or silent."


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    contracts = [_plain(read.get("contracts", {}).get(c, c)) for c in read.get("contracts_read") or []]
    out = ["Obligation register for %s; the contracts read: %s." % (read["for"], "; ".join(contracts) if contracts else "none"),
           "The rows by mark: %s" % by_mark(rows)]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it and no motive." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("Each obligation's owner acts, and commercial counsel decides an obligation overdue%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_obligation_register: the contract (or today), one row for each row the system gives, with its
    obligation, its contract, clause and owner, its sentence with the due date, and its mark as given, the system's
    proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    contract = TODAY if str(read["for"]).startswith(TODAY) else read["for"]
    return {"contract": contract,
            "rows": [{"obligation": _plain(r["item"]), "contract_clause_and_owner": _plain(r["source"]),
                      "due_date": _plain(r["sentence"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, on the register that was read, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] \
                or saved.get("register_id") != read["register_id"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the registers saved before relying on any of them."
                             % (read["register_id"], draft["version"]))
        return ("Saved: version %s of the obligation register is saved as a draft. No obligation was marked done and "
                "nothing was sent." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the register %s was saved. No reply was written." % read["register_id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date and sentence is the system's, from the read of the register."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["source"]), _plain(r["sentence"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                       prints the body of the save
    # python step.py "Prepare the obligation register for today."    prints the contract, or today
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_contract(" ".join(sys.argv[1:])))
