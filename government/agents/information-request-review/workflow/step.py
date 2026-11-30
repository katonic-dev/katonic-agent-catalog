"""Information Request Review, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of the information request
for review gives the request as received and the records the search found, and what the system worked out: the day
the request counts as received, the due date and the working days left with a deadline sentence, an extended due date
with its sentence where a qualified exemption may apply, the hours per record and in total against the limit with a
sentence and the standing of the cost limit, for each record its title and date written out, each exemption the
records point to with its standing and the fact it turns on, and the record's mark worked out, the sentence that the
request is not held, and each resident named with the registry's vulnerability flag. So code writes every row and
every line of the summary from those fields and sentences, and the workflow has no model step.

find_request_id(message)       the one information request id in the message
checked_read(case, asked_for)  holds the read to the request asked for, or stops
review_rows(case)              the rows of the table, in the order the instructions set
proposal(case)                 the one proposal, the first of the instructions' list that holds
save_body(case)                the fields of save_information_request_review: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_information_request_review returns and saved what save_information_request_review returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bFOI-\d{4}\b"
AUTHOR = "Information Request Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
RECORD_MARKS = ("release", "may be exempt", "disagree", "rules silent")
EXEMPTION_STANDINGS = ("may be exempt", "does not apply", "disagree", "rules silent")
COST_MARKS = ("does not apply", "may be exempt")
SILENT = "for the information governance manager, the exemptions do not cover it"
DISAGREE = "for the information officer, the records disagree"
NOT_HELD = "for the information officer, not held"
REFUSE = "for the information officer, refuse"
PARTIAL = "for the information officer, partial release"
RELEASE = "for the information officer, release"
READ_KEYS = ("id", "requester", "channel", "status", "records_found", "added_by_the_authority")
WORKED_KEYS = ("received_written_out", "deadline_sentence", "due_written_out", "working_days_left", "overdue",
               "extended_due_written_out", "extension_sentence", "hours_sentence", "cost_limit", "records_measured",
               "not_held_sentence", "vulnerable_residents")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_request_id(message):
    """The one information request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one information request by its id, for example FOI-6301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the request for review, held to the request asked for, to the parts the review is written from, and
    to the marks and standings the instructions allow."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the information request did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_authority"]
    if worked["cost_limit"] not in COST_MARKS:
        raise SystemExit("The read of %s gives the cost limit as %s, which is not one of the marks. %s" % (case["id"], worked["cost_limit"], NOTHING))
    for record in worked["records_measured"]:
        odd = [e.get("exemption") for e in record.get("exemptions_pointed_to") or [] if e.get("standing") not in EXEMPTION_STANDINGS]
        if record.get("mark_worked_out") not in RECORD_MARKS or odd or not record.get("exemptions_pointed_to"):
            raise SystemExit("The read of %s gives %s no mark of the four, or an exemption with no standing of the four. %s"
                             % (case["id"], record.get("record_id"), NOTHING))
    if not worked["records_measured"] and not worked["not_held_sentence"]:
        raise SystemExit("The read of %s gives no record and no sentence that the request is not held. %s" % (case["id"], NOTHING))
    return case


def _records(case):
    return case["added_by_the_authority"]["records_measured"]


def _row(point, shows, rule, source, mark):
    return {"record_or_point": _plain(point), "what_the_records_show": _plain(shows) or "-", "exemption_or_rule": _plain(rule) or "-",
            "source": _plain(source) or "-", "mark": mark}


def _vulnerable_sentence(resident):
    return "The registry flags %s %s as vulnerable: %s." % (resident["resident_id"], resident["name"], resident["reason"])


def proposal(case):
    """The first of the instructions' list that holds. A vulnerable resident's row and the deadline row change nothing."""
    marks = [r["mark_worked_out"] for r in _records(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if not marks:
        return NOT_HELD
    if all(m == "may be exempt" for m in marks) or case["added_by_the_authority"]["cost_limit"] == "may be exempt":
        return REFUSE
    if "may be exempt" in marks:
        return PARTIAL
    return RELEASE


def review_rows(case):
    """Every row of the table, from the system's fields and sentences: the deadline, the hours, each vulnerable
    resident, then each record held in the system's order or the one row that says the request is not held."""
    worked = case["added_by_the_authority"]
    extended = bool(worked["extended_due_written_out"])
    rows = [_row("Deadline", worked["deadline_sentence"] + (" " + worked["extension_sentence"] if extended else ""),
                 "IR-1 to IR-3" + ("; IR-2" if extended else ""), case["id"], "recorded"),
            _row("Hours", worked["hours_sentence"], "EX-6", case["id"], worked["cost_limit"])]
    for resident in worked["vulnerable_residents"]:
        rows.append(_row("Vulnerable resident", _vulnerable_sentence(resident), "-", resident["resident_id"], "vulnerable resident"))
    for record in _records(case):
        pointed = record["exemptions_pointed_to"]
        rows.append(_row("%s, %s" % (record["title"], record["dated_written_out"]),
                         "; ".join("%s %s: %s" % (e["exemption"], e["standing"], e["fact"].rstrip(".")) for e in pointed) + ".",
                         "; ".join(e["exemption"] for e in pointed), record["record_id"], record["mark_worked_out"]))
    if not _records(case):
        rows.append(_row("Records held", worked["not_held_sentence"], "IR-4", case["id"], "not held"))
    return rows


def _requester(case):
    """The requester by resident id where the system gives one, or else by the system's description. Never a name."""
    requester = case["requester"] or {}
    return requester.get("resident_id") or requester.get("description") or "a requester the system does not describe"


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    channel = case["channel"] if case["channel"] == "online" else "by " + case["channel"]
    lines = ["%s from %s, %s, received %s; %s." % (case["id"], _requester(case), channel, worked["received_written_out"],
                                                   case["status"])]
    due = "Due %s, %s working day%s left, %s." % (worked["due_written_out"], worked["working_days_left"],
                                                 "" if worked["working_days_left"] == 1 else "s",
                                                 "overdue" if worked["overdue"] else "not overdue")
    if worked["extended_due_written_out"]:
        due += " Under IR-2 the due date may be extended once, to %s, if the information officer chooses." % worked["extended_due_written_out"]
    lines.append(due)
    records = _records(case)
    if records:
        found = []
        for r in records:
            turns = [e["exemption"] for e in r["exemptions_pointed_to"] if e["standing"] != "does not apply"]
            found.append("%s (%s): %s%s" % (r["title"], r["record_id"], r["mark_worked_out"],
                                            " under " + " and ".join(turns) if turns else ""))
        lines.append("; ".join(found) + ".")
    else:
        lines.append(worked["not_held_sentence"])
    residents = worked["vulnerable_residents"]
    if residents:
        lines.append(" ".join(_vulnerable_sentence(r) for r in residents))
    lines.append({SILENT: "The information governance manager decides, as the exemptions do not cover the records.",
                  DISAGREE: "The information officer settles which record holds and decides what is released.",
                  NOT_HELD: "The information officer decides the answer that the information is not held.",
                  REFUSE: "The information officer decides what is released, and whether to extend the deadline.",
                  PARTIAL: "The information officer decides what is released, and whether to extend the deadline.",
                  RELEASE: "The information officer decides what is released."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_information_request_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"information_request_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "information_request_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The request is unchanged and nothing was released or refused."
        % draft["version"], "", "Draft information request review. For the information officer. Not issued.", "",
        "| # | Record or point | What the records show | Exemption or rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["record_or_point"], r["what_the_records_show"], r["exemption_or_rule"],
                                                r["source"], r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names FOI-6301"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
