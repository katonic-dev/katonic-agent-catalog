"""Capital Project Status Report, the code steps of the workflow. Plain Python, standard library only.

The utility's assets system already does the whole of this job but the writing. One read of a capital project gives the
project as reported and what the system worked out: one measure for each milestone against its baseline, with the days
done or forecast after it, and one for the forecast at completion against the approved budget, each with its rule, a
standing and a sentence; then a sentence that lists the items by standing, a sentence on the slippage, a sentence on the
spend and a sentence on the milestones with no forecast. So code writes every row of the report and every line of the
summary from those fields and sentences, and the workflow has no model step.

find_project_id(message)      the one capital project id in the message
checked_read(case, asked_for) holds the read to the project asked for, or stops
report_rows(case)             the rows of the report: each milestone in order, then the forecast at completion
proposal(case)                the proposal, from the standings of the items
save_body(case)               the body of save_project_status_report: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_capital_project returns and saved what save_project_status_report returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PROJECT_ID = r"\bCPX-\d{4}\b"
AUTHOR = "Capital Project Status Report (workflow form)"
NOTHING = "Nothing was reported or saved."
ON_TRACK = "for the project sponsor, on track"
REVIEW = "for the project sponsor, slippage or overspend to review"
SETTLE = "for the project sponsor, a record to settle first"
MARKS = ("on track", "slipped", "over budget", "cannot be told")
READ_KEYS = ("id", "title", "region", "project_manager", "sponsor", "status", "milestones", "added_by_the_utility")
WORKED_KEYS = ("as_at_written_out", "item_measures", "standings_sentence", "slippage_sentence", "spend_sentence",
               "milestones_not_told", "records_to_settle_sentence")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
DECIDES = "The project sponsor decides what is done about slippage or spend; this report changes no plan, budget or order."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_project_id(message):
    """The one capital project the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PROJECT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one capital project by its id, for example CPX-1101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the project, held to the project asked for, one measure for each milestone in order, then the spend."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the capital project did not come back as one project. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the project that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the report is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_utility"]["item_measures"]
    wanted = [m["milestone_id"] for m in case["milestones"]] + [None]
    if [m.get("milestone_id") for m in measures] != wanted or measures[-1].get("rule") != "CP-4":
        raise SystemExit("The read of %s does not give one measure for each milestone in order and then the forecast at "
                         "completion. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS or not re.fullmatch(r"CP-\d", m["rule"]):
            raise SystemExit("The read gives %s of %s no measure the report can use. %s" % (m.get("item"), case["id"], NOTHING))
    return case


def report_rows(case):
    return [{"item": _plain(m["item"]), "what_the_records_show": _plain(m["sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]), "mark": m["standing"]} for m in case["added_by_the_utility"]["item_measures"]]


def proposal(case):
    standings = [m["standing"] for m in case["added_by_the_utility"]["item_measures"]]
    if "cannot be told" in standings:
        return SETTLE
    if "slipped" in standings or "over budget" in standings:
        return REVIEW
    return ON_TRACK


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    unknown = worked["milestones_not_told"]
    lines = ["%s, %s, %s, project manager %s, for %s, as at %s. Status: %s." % (
        case["id"], case["title"], case["region"], case["project_manager"], case["sponsor"], worked["as_at_written_out"],
        str(case["status"]).replace("_", " ")),
        worked["standings_sentence"],
        worked["slippage_sentence"],
        worked["spend_sentence"] + " " + worked["records_to_settle_sentence"]]
    lines.append(DECIDES + (" The record to settle first: a forecast date for %s." % _join(unknown) if unknown else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_project_status_report, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"project_id": case["id"], "rows": report_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the report that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assets system did not say that the status report of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved status report of %s, version %s, does not hold the report that was built. No reply was "
                         "written. Read the status reports on the project before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the status report is saved as a draft. Nothing was issued." % draft["version"],
        "", "Draft status report. For the project sponsor. Not issued.", "",
        "| # | Item | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names CPX-1101"    prints the project id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_project_id(" ".join(sys.argv[1:])))
