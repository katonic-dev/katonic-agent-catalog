"""Smart Meter Rollout Exception Review, the code steps of the workflow. Plain Python, standard library only.

The utility's meter data system already does the whole of this job but the writing. One read of a rollout batch gives
the batch as closed and what the system worked out: a sentence on the installations completed and failed, one measure
for each failed installation grouped by cause in the order of the rollout rules, each with its rule, its standing,
what a revisit needs and a sentence, a sentence that groups them by cause, a sentence on the revisits needed and a
sentence on the causes not recorded. So code writes every row of the review and every line of the summary from those
fields and sentences, and the workflow has no model step.

find_batch_id(message)        the one rollout batch id in the message
checked_read(case, asked_for) holds the read to the batch asked for, or stops
review_rows(case)             the rows: one for each failed installation by cause, or one for the batch where none failed
proposal(case)                the proposal, from the standings of the installations
save_body(case)               the body of save_rollout_exception_review: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_rollout_batch returns and saved what save_rollout_exception_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

BATCH_ID = r"\bSMB-\d{4}\b"
AUTHOR = "Smart Meter Rollout Exception Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
NONE_NEEDED = "for the rollout manager, no revisit needed"
TO_BOOK = "for the rollout manager, revisits to book"
SETTLE = "for the rollout manager, a record to settle first"
MARKS = ("revisit", "no revisit", "cannot be told")
READ_KEYS = ("id", "area", "region", "installer", "status", "planned", "installed", "failed_installations", "added_by_the_utility")
WORKED_KEYS = ("week_written_out", "counts_sentence", "installation_measures", "groups_sentence", "revisits_sentence",
               "causes_not_recorded", "records_to_settle_sentence")
MEASURE_KEYS = ("job_id", "rule", "standing", "sentence", "rule_sentence", "source")
DECIDES = "The rollout manager decides which revisits are booked and when."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_batch_id(message):
    """The one rollout batch the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BATCH_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one rollout batch by its id, for example SMB-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the batch, held to the batch asked for and to one measure for each failed installation."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the rollout batch did not come back as one batch. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the batch that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_utility"]["installation_measures"]
    if sorted(m.get("job_id") for m in measures) != sorted(j["job_id"] for j in case["failed_installations"]):
        raise SystemExit("The read of %s does not give one measure for each failed installation. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS or not re.fullmatch(r"SM-\d", m["rule"]):
            raise SystemExit("The read gives %s no measure the review can use. %s" % (m.get("job_id"), NOTHING))
    return case


def review_rows(case):
    """One row for each failed installation, in the system's order by cause; one row for the batch where none failed."""
    worked = case["added_by_the_utility"]
    if not worked["installation_measures"]:
        return [{"job_id": case["id"], "what_the_records_show": _plain(worked["counts_sentence"]), "rule": "-",
                 "source": case["id"], "mark": "no revisit"}]
    return [{"job_id": m["job_id"], "what_the_records_show": _plain(m["sentence"] + " " + m["rule_sentence"]), "rule": m["rule"],
             "source": _plain(m["source"]), "mark": m["standing"]} for m in worked["installation_measures"]]


def proposal(case):
    standings = [m["standing"] for m in case["added_by_the_utility"]["installation_measures"]]
    if "cannot be told" in standings:
        return SETTLE
    if "revisit" in standings:
        return TO_BOOK
    return NONE_NEEDED


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    unknown = worked["causes_not_recorded"]
    lines = ["%s, the smart meter rollout of %s, %s, by %s, %s. Status: %s." % (
        case["id"], case["area"], case["region"], case["installer"], worked["week_written_out"], str(case["status"]).replace("_", " ")),
        worked["counts_sentence"] + " " + worked["groups_sentence"],
        worked["revisits_sentence"],
        worked["records_to_settle_sentence"]]
    lines.append(DECIDES + (" The record to settle first: the cause of %s." % _join(unknown) if unknown else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_rollout_exception_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"batch_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The meter data system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the batch before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. No revisit was booked." % draft["version"],
        "", "Draft rollout exception review. For the rollout manager. Not issued.", "",
        "| # | Installation | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["job_id"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names SMB-7101"    prints the batch id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_batch_id(" ".join(sys.argv[1:])))
