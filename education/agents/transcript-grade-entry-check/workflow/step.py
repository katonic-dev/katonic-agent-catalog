"""Transcript Grade Entry Check, the code steps of the workflow. Plain Python, standard library only.

The university's admissions system holds most of what this job needs. One read of a transcript upload gives the upload
as held and what the system worked out: the facts the reply opens with, one measure for each grade keyed on the
application (F1 for the overall result, then each subject result) with its title and a sentence with the keyed value,
the fields with what each is, and the transcript's text split into lines, L1, L2 and so on. So code writes every line of
the Summary and every keyed value in the rows.

What only a reader can give is one thing: which line of the transcript gives which field, and the value that line
shows. The model step gives each line one field of the list or "none", and copies the value from that line letter for
letter. It is never given the keyed values. Code holds the answer to the lines, compares each value with the keyed
grade and writes every row.

find_upload(message)                  the one upload id the message names, such as TGE-6901
checked_read(case, asked)             holds the read to the upload asked for and to the parts the reply is written from, or stops
prepare(case)                         builds the question the model answers: the fields and the lines to read
check_answer(case, answer)            holds the model's answer to the lines, or stops
table_rows(case, judged)              the row of each keyed grade, in the system's order
save_body(case, judged)               the body of save_transcript_grade_check: the id, rows, proposal, summary, author
render_reply(case, judged, saved)     the reply, in the shape the agent's instructions set

case is what get_transcript_grade_review returns, answer what the model step returns and saved what
save_transcript_grade_check returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bTGE-\\d+\\b'
AUTHOR = 'Transcript Grade Entry Check (workflow form)'
NOTHING = 'Nothing was saved.'
RECORD = 'transcript upload'
SYSTEM = 'admissions system'
DRAFT = 'transcript grade check'
SYSTEM_STANDING = 'keyed'
NO_FIELD = 'none'
VALUE_LIMIT = 40
WHOLE_NUMBER = '\\d{1,3}'
OPEN_MARKS = ('differs', 'cannot be read', 'not on the transcript')
SETTLE = {'cannot be read': 'where the transcript must be read by a person'}
PROPOSALS = (('differs', 'for the admissions officer, keyed grades to correct'), ('cannot be read', 'for the admissions officer, a transcript line to read'), ('not on the transcript', 'for the admissions officer, a grade the transcript does not show'))
OTHERWISE = 'for the admissions officer, every keyed grade matches the transcript'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item', 'fields', 'lines_to_read')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source', 'facts')
TEXT_KEYS = ('text', 'result', 'output', 'content', 'response')
ALL_CLEAR = 'Every keyed grade matches the transcript.'
DECIDES = 'The admissions officer decides any correction to the application. This check corrects no grade and judges no applicant.'
UNCHANGED = 'The application is unchanged; no grade is corrected and no applicant is judged.'
HEADING = 'Draft transcript grade check. For the admissions officer. Not issued.'
COLUMNS = ('Keyed grade', 'What the transcript shows')


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_upload(message):
    """The one upload id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (upload_id: TGE-6901 or upload_id TGE-6901), in the form as JSON ({"upload_id": "TGE-6901"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no %s. Give the %s's id, for example TGE-6901. %s" % (RECORD, RECORD, NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one %s, and it names %s. %s" % (RECORD, _and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_university"]["measures"]


def _lines(case):
    return {x["id"]: x["text"] for x in case["added_by_the_university"]["lines_to_read"]}


def checked_read(case, asked=""):
    """The read of the case, held to the upload asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_university"), dict):
        raise SystemExit("The read did not come back as one %s with its measures. %s" % (RECORD, NOTHING))
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the %s that was read is %s. %s" % (asked, RECORD, case["id"], NOTHING))
    worked = case["added_by_the_university"]
    missing = [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] != SYSTEM_STANDING or not isinstance(m["facts"].get("keyed"), int):
            faults.append("%s is not a keyed grade with a whole number" % m["item"])
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [m["item"] for m in _measures(case)]
    if not items or len(set(items)) != len(items) or items != [f.get("id") for f in worked["fields"]]:
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the fields are %s, each once, "
                         "in order. %s" % (case["id"], "; ".join(items) or "none",
                                           ", ".join(str(f.get("id")) for f in worked["fields"]) or "none", NOTHING))
    if worked["standing_by_item"] != {m["item"]: m["standing"] for m in _measures(case)}:
        raise SystemExit("The read of %s does not agree with itself: the standings by item are not the standings of the "
                         "measures. %s" % (case["id"], NOTHING))
    if not worked["lines_to_read"]:
        raise SystemExit("The read of %s gives no line to read. %s" % (case["id"], NOTHING))
    return case


def prepare(case, asked=""):
    """Check the read, then build what the model is given: the upload's id, the fields with their ids, titles and
    words, and the lines with their ids and text. It is given nothing else: no keyed value and no standing."""
    case = checked_read(case, asked)
    worked = case["added_by_the_university"]
    return {"upload_id": case["id"],
            "fields": [{"id": f["id"], "title": f["title"], "words": f.get("words", "")} for f in worked["fields"]],
            "lines": [{"id": x["id"], "text": x["text"]} for x in worked["lines_to_read"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "lines" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("lines"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of lines. %s" % NOTHING)
    return answer


def check_answer(case, answer):
    """Hold the model's answer to the lines that were given: the upload is the one read, every line is given once and
    no other, each field is one of the list or none, and a line given a field has a value held in the line, letter for
    letter. Any fault stops the run. Gives {line id: (field, value)}."""
    case = checked_read(case)
    answer = parse_answer(answer)
    given = _lines(case)
    fields = tuple(m["item"] for m in _measures(case))
    faults, judged = [], {}
    if answer.get("upload_id") != case["id"]:
        faults.append("it names upload %s and the upload read is %s" % (answer.get("upload_id"), case["id"]))
    for item in answer["lines"]:
        lid = item.get("line_id") if isinstance(item, dict) else None
        field, value = (item.get("field"), _plain(item.get("value"))) if isinstance(item, dict) else (None, "")
        if lid not in given:
            faults.append("it gives %s, which is not a line of the transcript" % lid)
        elif lid in judged:
            faults.append("it gives %s twice" % lid)
        elif field not in fields + (NO_FIELD,):
            faults.append('it gives %s the field "%s", which is not one of: %s' % (lid, field, ", ".join(fields + (NO_FIELD,))))
        elif field != NO_FIELD and not value:
            faults.append("it gives no value for %s" % lid)
        elif len(value) > VALUE_LIMIT:
            faults.append("it copies more than %d characters for %s" % (VALUE_LIMIT, lid))
        elif value not in _plain(given[lid]):
            faults.append("it copies a value for %s that the line does not hold letter for letter" % lid)
        else:
            judged[lid] = (field, value)
    left = [lid for lid in given if lid not in judged and not any(f for f in faults if lid in f)]
    if left:
        faults.append("it gives no field for %s" % _and(left))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {lid: judged[lid] for lid in given}


def _row(case, m, judged):
    """The row of one keyed grade: the lines that give it, each whole, and how the value they show stands to the
    keyed one."""
    given = _lines(case)
    keyed = m["facts"]["keyed"]
    lids = [lid for lid, (field, _) in judged.items() if field == m["item"]]
    item = _plain("%s %s" % (m["item"], m["title"]))
    if not lids:
        return {"item": item, "what_the_transcript_shows": _plain("%s No line of the transcript gives it." % m["sentence"]),
                "source": m["source"], "mark": "not on the transcript"}
    quoted = "; ".join('%s "%s"' % (lid, _plain(given[lid])) for lid in lids)
    values = [judged[lid][1] for lid in lids]
    source = _plain("%s; %s" % (", ".join(lids), m["source"]))
    odd = [v for v in values if not re.fullmatch(WHOLE_NUMBER, v)]
    if odd:
        said = "%s Read from %s: the value \"%s\" is not a whole number, so it cannot be read." % (m["sentence"], quoted, odd[0])
        return {"item": item, "what_the_transcript_shows": _plain(said), "source": source, "mark": "cannot be read"}
    numbers = sorted({int(v) for v in values})
    if len(numbers) > 1:
        said = "%s Read from %s: the lines give %s, so it cannot be read." % (m["sentence"], quoted, _and([str(n) for n in numbers]))
        return {"item": item, "what_the_transcript_shows": _plain(said), "source": source, "mark": "cannot be read"}
    if numbers[0] == keyed:
        said = "%s Read from %s: the transcript gives %d, the same." % (m["sentence"], quoted, numbers[0])
        return {"item": item, "what_the_transcript_shows": _plain(said), "source": source, "mark": "matches"}
    said = "%s Read from %s: the transcript gives %d, which differs from the keyed %d." % (m["sentence"], quoted, numbers[0], keyed)
    return {"item": item, "what_the_transcript_shows": _plain(said), "source": source, "mark": "differs"}


def table_rows(case, judged):
    """One row for each keyed grade, in the system's order. A line given none has no row."""
    return [_row(case, m, judged) for m in _measures(case)]


def proposal(rows):
    """The proposal: the first of the instructions' list whose mark a row holds, else the last."""
    marks = [r["mark"] for r in rows]
    for mark, words in PROPOSALS:
        if mark in marks:
            return words
    return OTHERWISE


def summary_lines(case, judged):
    """At most five lines; the Saved line is written once the system has said the draft was saved."""
    worked = case["added_by_the_university"]
    rows = table_rows(case, judged)
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    lines.append("Keyed grades checked: %s." % "; ".join(r["item"] for r in rows))
    said = ["%s %s" % (r["item"], r["mark"]) for r in rows if r["mark"] in OPEN_MARKS]
    lines.append("To look at: %s." % "; ".join(said) if said else ALL_CLEAR)
    settle = ["%s, %s" % (r["item"], SETTLE[r["mark"]]) for r in rows if r["mark"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case, judged):
    """The fields of save_transcript_grade_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    rows = [{"item": r["item"], "what_the_records_show": r["what_the_transcript_shows"], "source": r["source"],
             "mark": r["mark"]} for r in table_rows(case, judged)]
    return {"upload_id": case["id"], "rows": rows, "proposal": proposal(rows),
            "summary": "\n".join(summary_lines(case, judged)), "drafted_by": AUTHOR}


def render_reply(case, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The %s did not say that the %s of %s was saved. No reply was written. %s"
                         % (SYSTEM, DRAFT, case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved %s of %s, version %s, does not hold the %s that was built. No reply was written. Read "
                         "the drafts saved on the %s before relying on any of them." % (DRAFT, case["id"], draft["version"], DRAFT, RECORD))
    out = ["Summary"] + summary_lines(case, judged) + [
        "Saved: version %s of the %s is saved as a draft. %s" % (draft["version"], DRAFT, UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json answer.json          prints the body of the save
    # python step.py "Check transcript upload TGE-6901."   prints the upload id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = json.load(open(sys.argv[1], encoding="utf-8"))
        answer = open(sys.argv[2], encoding="utf-8").read()
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_upload(" ".join(sys.argv[1:])))
