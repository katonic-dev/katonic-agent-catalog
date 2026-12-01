"""IP Renewal Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the check, for one right or for the run for
today: one row for each right read, with the right, its owner and territory, the renewal date the system works out (and
the registry's, where the two differ) with its days, the standing in the words of the marks and the system's sentence,
and a control point row after a right held in a person's name; then the proposal its rules give. The chat form's
instructions tell the model to judge no row again, to give each sentence as the system gives it and to give the
system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_right(message)           the one right id in the message, or today
checked_rows(read, asked_for) holds the system's rows to the rights that were read and to the order of the run, or stops
save_body(read, asked_for)    the body of save_ip_renewal_check
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_ip_renewal_check returns and saved what save_ip_renewal_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RIGHT_ID = r"\bIPR-\d{4}\b"
TODAY = "today"
AUTHOR = "IP Renewal Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("renew due", "in grace", "lapsed", "nothing due", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for IP counsel, the rules do not cover it"),
         (("disagree",), "for IP counsel, the records disagree"),
         (("control point",), "for IP counsel, a control point first"),
         (("lapsed",), "for IP counsel, a right lapsed"),
         (("in grace",), "for IP counsel, a renewal in its grace period"),
         (("renew due",), "for IP counsel, renewals to instruct"))
OTHERWISE = "for IP counsel, nothing due"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL = "Control point, "             # the start of a control point row's name
NO_DATE = "9999-12-31"                  # a right with no date comes last in the run for today
SILENT_WORDS = ("hold nothing", "The rules give no")
HEADING = "Draft IP renewal check. For IP counsel. Not issued."
COLUMNS = "| # | Right | Owner and territory | Renewal date | Mark |"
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


def find_right(message):
    """The one right id the message names, or today where it names none and asks for today. Two different ids, or none
    and no today, stops the run."""
    found = sorted(set(re.findall(RIGHT_ID, message or "")))
    if len(found) == 1:
        return found[0]
    if not found and re.search(r"\btoday\b", message or "", re.I):
        return TODAY
    raise SystemExit("The message must name one right by its id, for example IPR-0000, or today. It names %s. %s"
                     % (", ".join(found) or "none", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _right_of(row):
    """The right a row is about: IPR-4901 from "IPR-4901, trade mark ..." or from "Control point, IPR-4901"."""
    name = _plain(row.get("item"))
    return name[len(CONTROL):] if name.startswith(CONTROL) else name.split(",")[0]


def _earliest(row):
    """The earliest date the system gives in a right's row, as the system stores it, or NO_DATE. Read, not worked out."""
    facts = row.get("facts") or {}
    dates = [facts.get("date")] + [w.get("date") for w in facts.get("ways") or [] if isinstance(w, dict)]
    dates = [d for d in dates if d]
    return min(dates) if dates else NO_DATE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the rights that were read. Returns the rows: for each right read, in the order read, its
    row, then a control point row where the right is held in a person's name. Any fault stops the run before anything is
    saved. No date, day or grace period is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("check_id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The IP renewal check was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    run_for = _plain(read.get("for"))
    is_today = run_for.startswith(TODAY)
    if (asked_for == TODAY and not is_today) or (asked_for not in ("", TODAY) and run_for != asked_for):
        raise SystemExit("The message asks for the IP renewal check of %s and the check that was read is for %s. %s"
                         % (asked_for, run_for, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (run_for or "the check", NOTHING))
    faults = []
    read_ids = list(read.get("rights_read") or [])
    rights = {r.get("id"): r for r in read.get("rights") or [] if isinstance(r, dict)}
    if not is_today and read_ids != [run_for]:
        faults.append("the rights read are not the one right asked for")
    want = []
    for rid in read_ids:
        want.append(rid)
        if (rights.get(rid) or {}).get("owner_person_id"):
            want.append(CONTROL + rid)
    got = [(_right_of(r) if not _plain(r.get("item")).startswith(CONTROL) else _plain(r.get("item"))) if isinstance(r, dict) else None
           for r in rows]
    if got != want or set(read_ids) != set(rights):
        faults.append("the rows are not one for each right read, in the order read, with a control point row after each "
                      "right held in a person's name")
    mains = [r for r in rows if isinstance(r, dict) and not _plain(r.get("item")).startswith(CONTROL)]
    if is_today and [_earliest(r) for r in mains] != sorted(_earliest(r) for r in mains):
        faults.append("the rights of the run for today are not in the order of their earliest date")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        if (standing == "control point") != name.startswith(CONTROL):
            faults.append("the row %s is marked %s, and only a control point row is marked control point" % (name, standing))
        if is_today and standing == "nothing due" and CONTROL + _right_of(row) not in got:
            faults.append("the run for today lists %s, which is nothing due and holds no control point" % name)
        if standing == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "disagree" and "Neither is chosen" not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not say that neither is chosen" % name)
        if standing == "rules silent" and not any(w in str(row.get("sentence")) for w in SILENT_WORDS):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's IP renewal check %s does not hang together: %s. %s"
                         % (read["check_id"], "; ".join(faults), NOTHING))
    return rows


def by_mark(rows):
    """The rows by mark, each right by its id, in the order the marks first appear: "In grace: IPR-0000; ..."."""
    groups = {}
    for row in rows:
        groups.setdefault(row["standing"], []).append(_right_of(row))
    return "; ".join("%s: %s" % (mark[:1].upper() + mark[1:], ", ".join(ids)) for mark, ids in groups.items()) + "."


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the check, the rows by mark, the control points, who decides."""
    run_for = _plain(read.get("for"))
    if run_for.startswith(TODAY):
        first = ("IP renewal check %s for %s: each right renew due, in grace or lapsed, and each right whose row is a control "
                 "point, disagree or rules silent, in the order of its earliest date." % (read["check_id"], run_for))
    else:
        first = ("IP renewal check %s for %s: its renewal date as the legal system works it out, against the registry's."
                 % (read["check_id"], run_for))
    out = [first, "The rows by mark: %s" % by_mark(rows)]
    control = [_right_of(r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s, held in a person's name. Each row names the records that hold it, and no person is "
                   "accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("IP counsel decides each renewal and instructs the registry's agent%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_ip_renewal_check: the right (or today), one row for each row the system gives, with the right,
    the owner and territory, the renewal date sentence and the mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    run_for = _plain(read.get("for"))
    return {"right": TODAY if run_for.startswith(TODAY) else run_for,
            "rows": [{"right": _plain(r["item"]), "owner_and_territory": _plain(r.get("source")) or "-",
                      "renewal_date": _plain(r["sentence"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["check_id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the IP renewal checks saved before relying on any of them."
                             % (cid, draft["version"]))
        return ("Saved: version %s of the IP renewal check %s is saved as a draft. Nothing was renewed or transferred."
                % (draft["version"], cid))
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the IP renewal check %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, count and sentence is the system's, from the read of the check."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, x["right"], x["owner_and_territory"], x["renewal_date"], x["mark"])
            for n, x in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                 prints the body of the save
    # python step.py "a message that names IPR-0000, or today" prints the right, or today
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_right(" ".join(sys.argv[1:])))
