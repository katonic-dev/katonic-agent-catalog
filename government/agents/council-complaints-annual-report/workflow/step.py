"""Council Complaints Annual Report, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of a year of the complaints
register gives each part of the yearly report with the system's sentence and standing: the complaints received and taken
to stage 2, the share answered in time against the target, the outcomes, the complaints by service with a count under 5
not shown, the ombudsman's decisions, the changes services recorded, and any complaint whose dates disagree. Counts
only: no resident and no officer is named. So code writes every row and every line of the summary from those fields and
sentences, and the workflow has no model step. Nothing in it publishes the report.

find_year(message)                  the one year in the message
checked_read(case, asked_for)       holds the read to the year of the complaints register asked for, or stops
file_rows(case)                     the rows of the table, one for each part of the read, in its order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_complaints_report_draft
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_complaints_year_report returns and saved what save_complaints_report_draft returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID = r"\b20\d\d\b(?!-\d)"
AUTHOR = "Council Complaints Annual Report (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft complaints report. For the complaints manager. Counts only. Not published."
PART_HEADER = "Part of the report"
SETTLE = {"records disagree": "the records disagree", "not final": "the year has not ended", "to check": "complaints with no outcome recorded"}
PROPOSALS = ((("records disagree",), "for the complaints manager, the records disagree: settle them before the report goes to the committee"), (("not final",), "for the complaints manager, the year has not ended: the counts are not final"), (("to check",), "for the complaints manager, complaints have no outcome recorded: record them before the report is final"))
DEFAULT = "for the complaints manager, the report is ready to check before it goes to the committee"
DECIDES = {"for the complaints manager, the records disagree: settle them before the report goes to the committee": "The complaints manager settles the dates that disagree with the service before the report goes to the committee.", "for the complaints manager, the year has not ended: the counts are not final": "The complaints manager runs the report again once the year has ended.", "for the complaints manager, complaints have no outcome recorded: record them before the report is final": "The complaints manager has the outcome of each complaint recorded before the report is final.", "for the complaints manager, the report is ready to check before it goes to the committee": "The complaints manager checks the report and takes it to the committee."}
ALL_CLEAR = "Nothing to settle before the report goes to the committee."
SAVED = "Saved: version %s of the report draft is saved as a draft. No complaint is changed and nothing is published."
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


def find_year(message):
    """The one calendar year the message names, by one pattern from anywhere in it: four digits starting 20 and not
    followed by a month, in a typed sentence, the bare year, the builder's test line of the form, or the published form
    as JSON. No year, or two different years, stops the run."""
    found = sorted(set(re.findall(ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one calendar year, for example 2025. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the year of the complaints register, held to the year of the complaints register asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the year of the complaints register did not come back as one year of the complaints register. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the year of the complaints register that was read is %s. %s" % (asked_for, case["id"], NOTHING))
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
    """The arguments of save_complaints_report_draft: the year of the complaints register's id, which the tool puts in the path, then each field of the body by
    itself."""
    case = _loaded(case)
    return {"year": case["id"], "rows": file_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the report draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("year", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved report draft of %s, version %s, does not hold the report draft that was built. No reply was "
                         "written. Read the drafts on the year of the complaints register before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                          prints the arguments of the save
    # py step.py "a message that names 2025"   prints the year of the complaints register's id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_year(" ".join(sys.argv[1:])))
