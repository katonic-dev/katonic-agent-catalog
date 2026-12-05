"""Councillor Interest Agenda Check, the code steps of the workflow. Plain Python, standard library only.

The authority's council system already does the whole of this job but the writing. One read of an agenda gives the
meeting, then for each item every register entry of a member who sits on the committee that names a business or a
premises the item concerns, or a district the item covers, or that none does, and each member with no register entry,
with the system's sentence and standing. So code writes every row and every line of the summary from those fields and
sentences, and the workflow has no model step. Nothing in it makes a finding about a member.

find_id(message)                    the one agenda id in the message
checked_read(case, asked_for)       holds the read to the agenda asked for, or stops
file_rows(case)                     the rows of the table, one for each part of the read, in its order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_agenda_interest_check
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_agenda_interest_check returns and saved what save_agenda_interest_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID = r"\bAGD-\d{4}\b"
AUTHOR = "Councillor Interest Agenda Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft interest check. For the monitoring officer. No finding is made about any member."
PART_HEADER = "Meeting, item or member"
SETTLE = {"not on the register": "members not on the register", "possible interest": "possible interests", "in the area": "interests in the area"}
PROPOSALS = ((("not on the register",), "for the monitoring officer, members sit on the committee with no register entry: obtain them before the meeting"), (("possible interest",), "for the monitoring officer, possible interests are listed: check each with the member before the meeting"), (("in the area",), "for the monitoring officer, interests in the area are listed: check whether any is close enough to matter"))
DEFAULT = "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting"
DECIDES = {"for the monitoring officer, members sit on the committee with no register entry: obtain them before the meeting": "The monitoring officer obtains the missing register entries and checks each listed interest with the member before the meeting.", "for the monitoring officer, possible interests are listed: check each with the member before the meeting": "The monitoring officer checks each possible interest with the member before the meeting.", "for the monitoring officer, interests in the area are listed: check whether any is close enough to matter": "The monitoring officer decides whether any interest in the area is close enough to raise with the member.", "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting": "The monitoring officer confirms there is nothing to raise before the meeting."}
ALL_CLEAR = "Nothing to check before the meeting."
SAVED = "Saved: version %s of the check draft is saved as a draft. No finding is made about any member and the agenda is unchanged."
READ_KEYS = ("id", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "parts", "sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_id(message):
    """The one agenda id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one agenda by its id, for example AGD-4701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the agenda, held to the agenda asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the agenda did not come back as one agenda. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the agenda that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["parts"]:
        raise SystemExit("The read of %s gives no part to write a row for. %s" % (case["id"], NOTHING))
    return case


def file_rows(case):
    """One row for each part the system gives, in its order, each with the system's sentence whole."""
    return [{"part": _cell(p["part"]), "what_the_records_show": _cell(_sentence(p["sentence"])), "source": _cell(p["source"]),
             "standing": _plain(p["standing"])} for p in case["added_by_the_authority"]["parts"]]


def proposal(case):
    """The first proposal whose standings any part has; otherwise the default."""
    standings = {p["standing"] for p in case["added_by_the_authority"]["parts"]}
    for wanted, words in PROPOSALS:
        if standings & set(wanted):
            return words
    return DEFAULT


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    settle = [p for p in worked["parts"] if p["standing"] in SETTLE]
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]),
             "To settle first: %s." % "; ".join("%s, %s" % (_plain(p["part"]), SETTLE[p["standing"]]) for p in settle)
             if settle else ALL_CLEAR, DECIDES[proposal(case)]]
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_agenda_interest_check: the agenda's id, which the tool puts in the path, then each field of the body by
    itself."""
    case = _loaded(case)
    return {"agenda_id": case["id"], "rows": file_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the check draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("agenda_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check draft of %s, version %s, does not hold the check draft that was built. No reply was "
                         "written. Read the drafts on the agenda before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                          prints the arguments of the save
    # py step.py "a message that names AGD-4701"   prints the agenda's id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_id(" ".join(sys.argv[1:])))
