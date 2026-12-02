"""Offer Letter Check, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of an offer gives every row of the check: OF-1 to OF-8 with the
item, the rule, the standing in the words of the marks, the system's sentence and its source, then a control point
row when the approver drafted the offer, and the proposal its rules give. It also gives every figure of the covering
note: the candidate's name, the position, the entity, the start date, the yearly salary and the accept by date, each
written out. The covering note is a fixed pattern over those figures. Nothing is left for a model to judge or to
write. The code here does the rest:

find_offer_id(message)         the one offer id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the offer and to the rules' order, or stops
covering_note(read)            the letter to the candidate, from the system's figures for it
save_body(read, asked_for)     the body of save_offer_check
render_reply(read, saved)      the reply, in the shape ../instructions.md sets
send_arguments(read, saved)    the arguments of send_offer_letter, for the step after the HR business partner's approval

read is what get_offer_check returns and saved what save_offer_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OFFER_ID = r"\bOFR-\d{4}\b"
AUTHOR = "Offer Letter Check (workflow form)"
NOTHING = "Nothing was checked, drafted or saved."
SENT_BY = "Dorian Elsdon"   # the HR business partner who approves the offer: put the name of your own in its place
MARKS = ("met", "not met", "disagree", "rules silent", "control point")
RULES = ("OF-1", "OF-2", "OF-3", "OF-4", "OF-5", "OF-6", "OF-7", "OF-8")   # one row each, in this order, before any other row
CORE = ("OF-1", "OF-2", "OF-3", "OF-4", "OF-8")                            # a rule not met here is for the HR business partner
PROPOSALS = ("for the HR business partner to approve, the offer agrees with the rules", "back to the recruiter to correct the offer",
             "for the HR business partner, a rule not met", "for the HR business partner, the records disagree",
             "for the HR business partner, the rules do not cover it")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft offer letter check. For the HR business partner. Not issued."
COLUMNS = "| # | Rule | What the offer shows | Source | Mark |"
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


def written_date(value):
    """2026-10-16 as 16 Oct 2026, and 2026-10-16T10:00 as 16 Oct 2026 at 10:00. Any other text is given as it is."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}:\d{2}).*)?", str(value or ""))
    if not found:
        return _plain(value)
    day = "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))
    return day + (" at " + found.group(4) if found.group(4) else "")


def whole(amount):
    """A yearly figure as the system's sentences write it: 41500.0 as 41,500."""
    return "{:,.0f}".format(float(amount))


def find_offer_id(message):
    """The one offer id the message names. It is taken by one pattern from anywhere in the message, so the bare id, a
    sentence that holds it, "offer_id: OFR-5301" and the form as JSON all give it. No id, or two different ids, stops
    the run."""
    found = sorted(set(re.findall(OFFER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one offer by its id, for example OFR-5301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the offer rules give for these rows: rules silent, then disagree, then a rule of OF-1 to OF-4 or OF-8
    not met, then OF-5, OF-6 or OF-7 not met, otherwise the offer agrees with the rules."""
    marks = [r.get("standing") for r in rows]
    not_met = [r.get("rule") for r in rows if r.get("standing") == "not met"]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if any(rule in CORE for rule in not_met):
        return PROPOSALS[2]
    if not_met:
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the offer that was read. Returns the rows: OF-1 to OF-8 in order, then the control
    point. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again:
    the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The offer was not read. %s" % NOTHING)
    oid, added = read["id"], read["added_by_the_company"]
    if asked_for and oid != asked_for:
        raise SystemExit("The message names %s and the offer that was read is %s. %s" % (asked_for, oid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for offer %s. %s" % (oid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = rows[len(RULES):]
    if [r.get("standing") for r in after] not in ([], ["control point"]):
        faults.append("after OF-8 there is a row that is not the one control point")
    if bool(after) != (read.get("approver_id") == read.get("drafted_by")):
        faults.append("the control point row does not match the drafter and the approver the offer names")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "control point" and "The record only" not in str(row.get("sentence")):
            faults.append("the control point row does not say that it names the record only")
    letter = added.get("letter")
    if not isinstance(letter, dict) or not all(_plain(letter.get(k)) for k in ("candidate_name", "position", "entity",
                                                                             "start_date_written_out", "accept_by_written_out")) \
            or not isinstance(letter.get("salary_paid"), (int, float)):
        faults.append("the figures of the covering note are not all given")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of offer %s does not hang together: %s. %s" % (oid, "; ".join(faults), NOTHING))
    return rows


def covering_note(read):
    """The covering note to the candidate, from the figures the system gives for it, in the words the instructions set.
    It holds no id, no band, no score, no rule and no name of a member of staff."""
    letter = read["added_by_the_company"]["letter"]
    if letter.get("days_a_week"):
        pay = ("Your yearly salary is USD %s for %s days a week, worked out from a full-time yearly salary of USD %s."
               % (whole(letter["salary_paid"]), letter["days_a_week"], whole(letter["yearly_salary"])))
    else:
        pay = "Your yearly salary is USD %s." % whole(letter["salary_paid"])
    return "\n".join(["Dear %s," % _plain(letter["candidate_name"]),
                      "We are pleased to offer you the position of %s at %s." % (_plain(letter["position"]), _plain(letter["entity"])),
                      "Your start date is %s. %s" % (_plain(letter["start_date_written_out"]), pay),
                      "The offer letter and the contract are attached. Please accept the offer by %s." % _plain(letter["accept_by_written_out"]),
                      "The HR team, %s" % _plain(letter["entity"])])


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the offer, what the records show, the control point, and who
    decides."""
    letter = read["added_by_the_company"]["letter"]
    if read.get("days_a_week"):
        pay = "yearly salary %s full time, %s paid for %s days a week" % (whole(read["salary_full_time"]), whole(read["salary_paid"]),
                                                                          read["days_a_week"])
    else:
        pay = "yearly salary %s" % whole(read["salary_paid"])
    out = ["Offer %s for candidate %s on requisition %s: %s %s, %s, grade %s, %s, %s, start %s, planned send %s, state %s."
           % (read["id"], read.get("candidate_id"), read.get("requisition_id"), read.get("position_id"), _plain(letter.get("position")),
              read.get("entity_id"), read.get("grade"), _plain(read.get("contract_type")), pay, written_date(read.get("start_date")),
              written_date(read.get("planned_send_date")), _plain(read.get("state")))]
    found = []
    for mark in ("not met", "disagree", "rules silent"):
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every rule is met"))
    control = ["Control point: %s, as %s shows it" % (_plain(r["item"]).lower(), _plain(r.get("source")) or "the record")
               for r in rows if r["standing"] == "control point"]
    if control:
        out.append("%s. It names the record only, and no person is accused." % "; ".join(control))
    first = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] in ("not met", "disagree", "rules silent")]
    out.append("The HR business partner approves the offer before the letter is sent%s."
               % ((", after these are corrected or settled: " + "; ".join(first)) if first else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_offer_check: one row for each row the system gives, with its rule, sentence, source and mark as
    given, the covering note, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"rule": _plain(r["item"]), "what_the_offer_shows": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "letter": covering_note(read),
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows, the covering note and the proposal that were sent, or no reply is written."""
    oid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("letter") != body["letter"]:
            raise SystemExit("The saved draft for offer %s, version %s, does not hold the rows, the covering note and the proposal that "
                             "were checked. No reply was written. Read the checks saved on the offer before relying on any of them."
                             % (oid, draft["version"]))
        return "Saved: version %s of the offer check is saved as a draft with its covering note. Nothing was sent." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of offer %s was saved. No reply was written." % oid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["rule"], row["what_the_offer_shows"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "The letter", body["letter"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def send_arguments(read, saved):
    """The arguments of send_offer_letter, for the Tool step after the HR business partner approves: the offer, the
    version this run saved and the name of the HR business partner. A run whose draft was not saved as checked, or
    whose save waits for an administrator, stops here: there is nothing to approve and nothing is sent."""
    read, saved = _loaded(read), _loaded(saved)
    line = saved_line(read, saved, save_body(read))
    if not line.startswith("Saved: version"):
        raise SystemExit("The offer check of %s is not saved yet, so there is nothing to approve. Nothing was sent." % read["id"])
    return {"offer_id": read["id"], "draft_version": saved["draft"]["version"], "sent_by": SENT_BY}


if __name__ == "__main__":
    # py step.py read.json                         prints the body of the save
    # py step.py "a message that names OFR-5301"   prints the offer id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_offer_id(" ".join(sys.argv[1:])))
