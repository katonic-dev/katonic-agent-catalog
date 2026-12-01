"""Forecast Preparation, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the forecast: the quota, closed won, commit,
the stages of the committed deals, best case and pipeline, the forecast and the gap, and the owner's call, each with the
rule, the standing in the words of the marks and the system's sentence with every amount and percentage; then the
proposal its rules give. The chat form's instructions tell the model to judge no row again, to give each sentence as
the system gives it and to give the system's proposal. So nothing is left for a model to judge. The code here does the
rest:

find_forecast(message)        the forecast's id from the owner and the quarter in the message
checked_rows(read, asked_for) holds the system's rows to the seven figures and checks in their order, or stops
save_body(read, asked_for)    the body of save_forecast_preparation
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_forecast_preparation returns and saved what save_forecast_preparation returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OWNER_ID = r"\bEMP-\d{4}\b"
QUARTER = r"\b\d{4}-Q[1-4]\b"
RUNNING = r"\s*(?:for\s*)?(?:today|-)?\s*\.?\s*"   # after the owner: nothing, today or a hyphen is the quarter running
AUTHOR = "Forecast Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("given", "met", "not met", "stands", "differs", "control point", "disagree", "rules silent")
FIGURES = ("Quota", "Closed won", "Commit", "Commit stages", "Best case and pipeline", "Forecast and gap", "Call")
ORDER = ((("rules silent",), "for the sales director, the rules do not cover it"),
         (("disagree",), "for the sales director, the records disagree"),
         (("control point",), "for the sales director, a control point first"),
         (("not met", "differs"), "back to the owner, the call differs from the records"))
OTHERWISE = "for the sales director, the call stands on the records"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft forecast. For the sales director. Not issued."
COLUMNS = "| # | Figure or check | What the records show | Rule | Mark |"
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


def find_forecast(message):
    """The forecast's id: FCS-, the one owner id the message names and the one quarter, for example 2026-Q4. Where the
    message gives nothing after the owner but today or a hyphen, the id is the owner's alone, and the system reads the
    quarter running. No owner, two owners, two quarters or anything else in the quarter's place stops the run."""
    text = message or ""
    owners = sorted(set(re.findall(OWNER_ID, text)))
    quarters = sorted(set(q.upper() for q in re.findall(QUARTER, text, re.I)))
    if len(owners) == 1 and len(quarters) == 1:
        return "FCS-%s-%s" % (owners[0], quarters[0])
    if len(owners) == 1 and not quarters and re.fullmatch(RUNNING, re.split(OWNER_ID, text)[-1], re.I):
        return "FCS-%s" % owners[0]
    raise SystemExit("The message must name one account owner by the employee id and one quarter, for example EMP-0000 "
                     "for 2026-Q4, or today for the quarter running. It names %s. %s"
                     % (", ".join(owners + quarters) or "neither", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the forecast that was read. Returns the rows: the seven figures and checks, each once,
    in their order. Any fault stops the run before anything is saved. No amount, total, gap or percentage is worked out
    here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The forecast was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and read["id"] != asked_for and not read["id"].startswith(asked_for + "-"):
        raise SystemExit("The message asks for the forecast %s and the forecast that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("standings_sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    got = [_plain(r.get("item")) if isinstance(r, dict) else None for r in rows]
    if tuple(got) != FIGURES:
        faults.append("the rows are not the seven figures and checks, each once, in their order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if standing == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's forecast %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the forecast, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Forecast %s of %s for %s, %s to %s." % (read["id"], _plain(read.get("owner")), _plain(read.get("quarter")),
                                                    _plain(read.get("quarter_from")), _plain(read.get("quarter_to"))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_plain(r["item"]) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("The sales director decides the team's forecast%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_forecast_preparation: the forecast, one row for each row the system gives, with its figure or
    check, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"forecast_id": read["id"],
            "rows": [{"figure_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    fid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the forecasts saved before relying on any of them." % (fid, draft["version"]))
        return "Saved: version %s of the forecast %s is saved as a draft. No call was submitted or changed." % (draft["version"], fid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The sales system did not say that the forecast %s was saved. No reply was written." % fid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every amount, percentage and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                     prints the body of the save
    # python step.py "a message that names EMP-0000 for 2026-Q4"   prints the forecast's id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_forecast(" ".join(sys.argv[1:])))
