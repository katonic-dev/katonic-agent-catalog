"""Reliability Return Preparation, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system already does the whole of this job but the writing. The list of the returns awaiting
preparation marks the return of the latest quarter. One read of a return gives the period and the due date written
out, the customers served, every electricity interruption of the quarter with its standing (counted, planned,
momentary, cannot be counted) and a sentence, the water and gas outages kept apart, the sums and the three indices,
and each of the 12 lines of the regulator's format with its figure, source, standing and sentence, and the records
missing. So code chooses the return, writes every row and every line of the summary from those fields and sentences,
and the workflow has no model step.

choose_return(message, returns) the return the message names, or, when it names none, the latest quarter's return
                                awaiting preparation from the list
checked_read(case, asked_for)   holds the read to the return asked for and its 12 lines, or stops
return_rows(case)               the rows of the table and of the save: one for each line of the format, in order
proposal(case)                  the proposal, from the records missing
save_body(case)                 the body of save_reliability_return: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

returns is what list_reliability_returns returns, case what get_reliability_return returns and saved what
save_reliability_return returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys

RETURN_ID = r"\bREL-\d{3}\b"
AUTHOR = "Reliability Return Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
NOT_AWAITING = "The return of the latest quarter is not awaiting preparation, and nothing was prepared or saved."
TO_FILE = "for the regulatory manager to check and file"
MISSING = "for the regulatory manager, records are missing"
MARKS = ("from the records", "excluded", "missing", "not stated")
LINES = 12
READ_KEYS = ("id", "title", "regulator", "status", "added_by_the_utility")
WORKED_KEYS = ("period_written_out", "due_sentence", "interruptions", "interruptions_sentence", "cannot_be_counted",
               "other_services_sentence", "indices_sentence", "lines", "records_missing", "records_missing_sentence")
LINE_KEYS = ("line", "title", "what_the_return_asks", "figure", "source", "standing", "sentence")
DECIDES = "The regulatory manager checks, signs and files the return, and settles any record that is missing."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def choose_return(message, returns):
    """The one return the message names. A message that names none asks for the latest quarter's return: the one the
    list of returns awaiting preparation marks as the latest quarter's. Two different ids stop the run, and so does a
    latest quarter's return that is not awaiting preparation."""
    found = sorted(set(re.findall(RETURN_ID, message or "")))
    if len(found) > 1:
        raise SystemExit("The message must name one reliability return by its id, for example REL-301, or none for the latest "
                         "quarter's return. It names %s. %s" % (", ".join(found), NOTHING))
    if found:
        return found[0]
    returns = _loaded(returns)
    items = returns.get("items") if isinstance(returns, dict) else None
    if not isinstance(items, list):
        raise SystemExit("The list of the reliability returns did not come back as a list. %s" % NOTHING)
    latest = [r for r in items if r.get("latest_quarter") is True and r.get("status") == "to prepare"]
    if len(latest) != 1:
        raise SystemExit(NOT_AWAITING)
    return latest[0]["id"]


def checked_read(case, asked_for=""):
    """The read of the return, held to the return asked for and to the 12 lines of the format."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the reliability return did not come back as one return. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the return that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the return is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    lines = case["added_by_the_utility"]["lines"]
    if [ln.get("line") for ln in lines] != list(range(1, LINES + 1)):
        raise SystemExit("The read of %s does not give the %d lines of the format, in order. %s" % (case["id"], LINES, NOTHING))
    for ln in lines:
        if [k for k in LINE_KEYS if k not in ln] or ln["standing"] not in MARKS:
            raise SystemExit("The read gives line %s of %s no figure and standing the return can use. %s" % (ln["line"], case["id"], NOTHING))
    return case


def return_rows(case):
    """One row for each line of the format, in order: what the format asks, then the system's sentence in full; the figure
    and the source as the system gives them, a hyphen where it gives none."""
    rows = []
    for ln in case["added_by_the_utility"]["lines"]:
        figure = "-" if ln["standing"] == "not stated" else (_plain(ln["figure"]) or "-")
        rows.append({"line": ln["line"], "what_the_return_asks": _plain("%s %s" % (ln["what_the_return_asks"], ln["sentence"])),
                     "figure": figure, "source": _plain(ln["source"]) or "-", "mark": ln["standing"]})
    return rows


def proposal(case):
    worked = case["added_by_the_utility"]
    missing = worked["records_missing"] or worked["cannot_be_counted"] or [ln for ln in worked["lines"] if ln["standing"] == "missing"]
    return MISSING if missing else TO_FILE


def on_a_limit(case):
    """The interruptions whose sentence says they sit exactly on a limit, such as a length of exactly 3 minutes."""
    return [i for i in case["added_by_the_utility"]["interruptions"] if "exactly" in str(i.get("sentence", "")).lower()]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    lines = ["%s, %s, to the %s, for %s. %s Status: %s." % (case["id"], case["title"], case["regulator"], worked["period_written_out"],
                                                         worked["due_sentence"], str(case["status"]).replace("_", " "))]
    limits = on_a_limit(case)
    lines.append(" ".join([worked["interruptions_sentence"]] + ["%s sits exactly on a limit: %s" % (i["id"], i["sentence"]) for i in limits]))
    lines.append(worked["other_services_sentence"])
    lines.append(worked["indices_sentence"])
    lines.append(worked["records_missing_sentence"] + " " + DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_reliability_return, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"return_id": case["id"], "rows": return_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the return that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    # The system adds each line's title to a saved row: the rest of the row must be the row that was built.
    rows = [{k: v for k, v in r.items() if k != "title"} for r in draft.get("rows") or []] if isinstance(draft.get("rows"), list) else None
    if rows != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft of %s, version %s, does not hold the return that was built. No reply was written. "
                         "Read the drafts of the return before relying on any of them." % (case["id"], draft["version"]))
    titles = {ln["line"]: ln["title"] for ln in case["added_by_the_utility"]["lines"]}
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the return is saved as a draft. The return is not filed." % draft["version"],
        "", "Draft reliability return. For the regulatory manager. Not issued.", "",
        "| # | Line | What the return asks | Figure | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (r["line"], _plain(titles[r["line"]]), r["what_the_return_asks"], r["figure"], r["source"], r["mark"])
            for r in body["rows"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names REL-301"     prints the return id (a message with none needs the list)
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(choose_return(" ".join(sys.argv[1:]), {"items": []}))
