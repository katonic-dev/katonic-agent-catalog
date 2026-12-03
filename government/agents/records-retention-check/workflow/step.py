"""Records Retention Check, the code steps of the workflow. Plain Python, standard library only.

The authority's records system already does the whole of this job but the writing. One read of a file series gives the
series with its class of the retention schedule and, for each file, the day it falls due and what is due on the day of the
check (due for disposal, due for review, not yet due, on hold, cannot tell), each with the system's sentence. So code
writes every row and every line of the summary from those fields and sentences, and the workflow has no model step.

find_series_id(message)             the one file series id in the message
checked_read(case, asked_for)       holds the read to the series asked for, or stops
check_rows(case)                    the rows of the table: the series, then each file
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_retention_check
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_retention_check returns and saved what save_retention_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SERIES_ID = r"\bFSR-\d{4}\b"
AUTHOR = "Records Retention Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft retention check. For the records manager. Nothing destroyed."
NOTHING_DUE = "for the records manager, nothing in the series is due"
DISPOSAL = "for the records manager, files are due for disposal"
REVIEW = "for the records manager, files are due for review"
CANNOT = "for the records manager, the schedule cannot settle a file"
STANDINGS = ("due for disposal", "due for review", "not yet due", "on hold", "cannot tell")
READ_KEYS = ("id", "title", "kept_by", "files", "added_by_the_authority")
WORKED_KEYS = ("day_of_the_check", "series_sentence", "file_measures", "counts")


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


def find_series_id(message):
    """The one file series id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(SERIES_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one file series by its id, for example FSR-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the series for its check, held to the series asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the file series did not come back as one series. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the series that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [m.get("file") for m in worked["file_measures"] if m.get("standing") not in STANDINGS]
    if odd or [m.get("file") for m in worked["file_measures"]] != [f["id"] for f in case["files"]]:
        raise SystemExit("The read of %s does not give each file of the series with a standing the check knows: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "the files differ", NOTHING))
    return case


def _row(item, shows, source, mark):
    return {"file": _plain(item), "what_the_schedule_says": _cell(shows), "source": _cell(source), "mark": mark}


def check_rows(case):
    """Every row of the table: the series with its class, then each file in the order the series keeps them, with the
    system's sentence and its standing."""
    worked = case["added_by_the_authority"]
    rows = [_row("The series", _sentence(worked["series_sentence"]), case["id"], "recorded")]
    rows += [_row("%s %s" % (m["file"], m["title"]), _sentence(m["sentence"]), m.get("source"), m["standing"])
             for m in worked["file_measures"]]
    return rows


def proposal(case):
    """The first of the instructions' four proposals that holds. A file on hold or not yet due changes none."""
    marks = {m["standing"] for m in case["added_by_the_authority"]["file_measures"]}
    for mark, said in (("cannot tell", CANNOT), ("due for disposal", DISPOSAL), ("due for review", REVIEW)):
        if mark in marks:
            return said
    return NOTHING_DUE


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    counts = worked["counts"]
    lines = ["%s checked on %s. %s" % (case["id"], worked["day_of_the_check"], _sentence(worked["series_sentence"])),
             "Files: %s." % "; ".join("%s %d" % (k, counts.get(k, 0)) for k in STANDINGS if counts.get(k))]
    held = [m for m in worked["file_measures"] if m["standing"] == "on hold"]
    if held:
        lines.append(" ".join("%s on hold: %s" % (m["file"], _sentence(m["sentence"])) for m in held))
    decides = {NOTHING_DUE: "The records manager decides nothing for this series until a file falls due.",
               DISPOSAL: "The records manager decides whether each file due for disposal is destroyed.",
               REVIEW: "The records manager reviews each file due for review.",
               CANNOT: "The records manager settles what the schedule cannot, such as the class of the series."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_retention_check: the series' id, which the tool puts in the path, then each field of the body
    by itself."""
    case = _loaded(case)
    return {"series_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The records system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("series_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the series before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The series is unchanged and no record was destroyed."
        % draft["version"], "", HEADING, "", "| # | File | What the schedule says | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["file"], r["what_the_schedule_says"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names FSR-4601"        prints the series id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_series_id(" ".join(sys.argv[1:])))
