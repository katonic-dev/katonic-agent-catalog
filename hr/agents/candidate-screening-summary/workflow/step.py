"""Candidate Screening Summary, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a candidate's application gives every row of the summary: one
row for each criterion of the requisition with the item, the rule, the standing in the words of the marks, the
system's sentence and its source, then a fairness point row for an expected rating recorded after the interview
started and a personal data point row for a withheld panel note, and the proposal its rules give. The system keeps the
candidate's name, every protected field and the panel's notes out of the read. Nothing is left for a model to judge.
The code here does the rest:

find_the_case(message)         the one candidate id in the message, and the requisition id where it names one
checked_rows(read, asked_for)  holds the system's rows to the application and to the rules' order, or stops
save_body(read, asked_for)     the body of save_screening_summary
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_screening_summary returns and saved what save_screening_summary returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CANDIDATE_ID = r"\bCAN-\d{4}\b"
REQUISITION_ID = r"\bREQ-\d{4}\b"
AUTHOR = "Candidate Screening Summary (workflow form)"
NOTHING = "Nothing was summarised or saved."
MARKS = ("met", "not met", "not shown", "disagree", "rules silent", "fairness point", "personal data point")
CRITERION_MARKS = ("met", "not met", "not shown", "disagree", "rules silent")   # the marks a criterion's own row takes
PROPOSALS = ("for the hiring manager, every criterion met", "back to the recruiter for what is not shown",
             "for the hiring manager, a criterion not met", "for the hiring manager, the records disagree",
             "for the hiring manager, the rules do not cover it")
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft screening summary. For the hiring manager. Not issued."
COLUMNS = "| # | Criterion | What the records show | Source | Mark |"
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


def find_the_case(message):
    """The one candidate id the message names, and the one requisition id where it names one, as JSON text. Each is
    taken by one pattern from anywhere in the message, so a sentence, the bare ids, "candidate_id: CAN-5201" and the
    form as JSON all give them. A message that leaves the requisition empty, as the arrival's does, gives an empty
    requisition: the system then reads the requisition the candidate applied to. No candidate id, two different
    candidate ids or two different requisition ids stop the run."""
    candidates = sorted(set(re.findall(CANDIDATE_ID, message or "")))
    requisitions = sorted(set(re.findall(REQUISITION_ID, message or "")))
    if len(candidates) != 1:
        raise SystemExit("The message must name one candidate by its id, for example CAN-5201. It names %s. %s"
                         % (", ".join(candidates) if candidates else "none", NOTHING))
    if len(requisitions) > 1:
        raise SystemExit("The message must name at most one requisition, and it names %s. %s" % (", ".join(requisitions), NOTHING))
    return json.dumps({"candidate_id": candidates[0], "requisition_id": requisitions[0] if requisitions else ""})


def proposal_of(rows):
    """The proposal the screening rules give for these rows: rules silent, then disagree, then a criterion not met,
    then a criterion not shown, otherwise every criterion met."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("rules silent", PROPOSALS[4]), ("disagree", PROPOSALS[3]), ("not met", PROPOSALS[2]),
                           ("not shown", PROPOSALS[1])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the application that was read. Returns the rows: one for each criterion in its order,
    then the fairness points, then the withheld note. asked_for is the JSON text of find_the_case, or empty. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The candidate's application was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    asked = _loaded(asked_for) if asked_for else {}
    if asked.get("candidate_id") and cid != asked["candidate_id"]:
        raise SystemExit("The message names %s and the candidate that was read is %s. %s" % (asked["candidate_id"], cid, NOTHING))
    if asked.get("requisition_id") and read.get("requisition_id") != asked["requisition_id"]:
        raise SystemExit("The message names %s and the requisition that was read is %s. %s"
                         % (asked["requisition_id"], read.get("requisition_id"), NOTHING))
    rows, criteria = added.get("rule_measures"), read.get("criteria")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) or not isinstance(criteria, list) or not criteria:
        raise SystemExit("The system gave no rows or no criteria for candidate %s. %s" % (cid, NOTHING))
    faults = []
    own = ["Criterion %s" % c.get("number") for c in criteria]
    if [r.get("item") for r in rows[:len(own)]] != own or not all(r.get("standing") in CRITERION_MARKS for r in rows[:len(own)]):
        faults.append("the rows do not start with one row for each criterion in its order")
    after = rows[len(own):]
    kinds = [r.get("standing") for r in after]
    if kinds != sorted(kinds, key=lambda k: k != "fairness point") or not set(kinds) <= {"fairness point", "personal data point"} \
            or kinds.count("personal data point") > 1:
        faults.append("after the criteria there is a row that is not a fairness point or the one withheld note")
    if ("personal data point" in kinds) != bool(added.get("panel_notes_withheld")):
        faults.append("the withheld note row does not match the count of panel notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "fairness point" and "no motive" not in str(row.get("sentence")):
            faults.append("the fairness point row %s does not say that it names no motive" % name)
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's summary of candidate %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, what the records show, the fairness point and the
    withheld note, and who decides."""
    criteria = rows[:len(read["criteria"])]
    out = ["Candidate %s for requisition %s, compared only with the requisition's numbered criteria." % (read["id"], read["requisition_id"])]
    found = []
    for mark in ("not met", "not shown", "disagree", "rules silent"):
        items = [_plain(r["item"]) for r in criteria if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every criterion is met"))
    points = ["Fairness point: %s" % _plain(r["item"]).lower() for r in rows if r["standing"] == "fairness point"]
    points += ["Personal data point: %s withheld by the system and not used" % _plain(r["item"]).lower()
               for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("%s. The record only, and no person is accused." % "; ".join(points))
    settle = [_plain(r["item"]) for r in criteria if r["standing"] in SETTLE]
    out.append("The hiring manager decides whether the candidate goes forward%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_screening_summary: the requisition that was read, one row for each row the system gives, with
    its criterion, sentence, source and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"requisition_id": read["requisition_id"],
            "rows": [{"criterion": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("requisition_id") != body["requisition_id"]:
            raise SystemExit("The saved draft for candidate %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the summaries saved on the candidate before relying on any of them."
                             % (cid, draft["version"]))
        return "Saved: version %s of the screening summary is saved as a draft. No one was shortlisted or rejected." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the summary of candidate %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["criterion"], row["what_the_records_show"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                                        prints the body of the save
    # py step.py "a message that names CAN-5201 and REQ-5101"     prints the candidate and the requisition
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_the_case(" ".join(sys.argv[1:])))
