"""Compliance Audit, the code steps of the workflow form. Plain Python, standard library only.

The conduct system measures every rule that turns on dates. Code reads the one rule that turns on a field of the
file. The model's one judgement is whether a letter that declines a claim names a clause by its number. The code
here does the rest:

find_sample_id(message, samples)       the one audit sample to check
prepare(sample, asked_for)             checks what was read and builds the question the model answers
check_answer(sample, answer)           holds the model's answer to the letters that were read, or stops
save_body(sample, rows)                the body of save_audit_record
render_reply(sample, rows, saved)      the reply, in the shape the chat form's instructions set

samples is what list_audit_samples returns, sample what get_audit_sample returns and saved what save_audit_record
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

SAMPLE_ID = r"\bAUD-\d{4}\b"
FILE_ID = r"\bAF-\d{4}\b"
CLAUSE_NUMBER = r"\d+(?:\.\d+)*"
MARKS = ("names a clause", "names no clause")     # the closed list the model chooses from, one for each letter
RESULTS = ("met", "not_met", "cannot_tell", "not_applicable")    # the results the save takes
LETTER_RULE = "CND-3"          # read against the text of the decline letter: the model's judgement
FIELD_RULE = "CND-4"           # read against the file's own field for a needs statement: code reads it
TO_BE_CHECKED = "to_be_checked"
QUOTE_SHORTEST, QUOTE_LONGEST = 10, 300
AUTHOR = "Compliance Audit (workflow form)"
NOTHING = "Nothing was checked or saved."
DECIDES = "The compliance officer decides what follows from each result."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(code):
    """A result of the system in plain words, with no underscore."""
    return str(code).replace("_", " ")


def _count(number, unit):
    """A number with its unit, for example 1 working day or 28 days before the period ends."""
    unit = str(unit or "")
    return "%s %s" % (number, unit.replace("days", "day", 1) if number == 1 else unit)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_sample_id(message, samples):
    """The one audit sample to check: the one the message names, or the only one the system lists as to be checked.
    A message that names a file, two samples, or a sample the system does not list stops the run."""
    samples = _loaded(samples)
    listed = samples.get("items") if isinstance(samples, dict) else None
    if not isinstance(listed, list):
        raise SystemExit("The list of audit samples was not read. %s" % NOTHING)
    files = sorted(set(re.findall(FILE_ID, message or "")))
    if files:
        raise SystemExit("The message names the file %s. This form checks a whole audit sample and saves one record for it. %s"
                         % (", ".join(files), NOTHING))
    named = sorted(set(re.findall(SAMPLE_ID, message or "")))
    if len(named) > 1:
        raise SystemExit("The message must name one audit sample by its id, or none. It names %s. %s" % (", ".join(named), NOTHING))
    known = [s.get("sample_id") for s in listed if isinstance(s, dict)]
    if named:
        if named[0] not in known:
            raise SystemExit("The conduct system holds no audit sample with the id %s. %s" % (named[0], NOTHING))
        return named[0]
    waiting = [s["sample_id"] for s in listed if isinstance(s, dict) and s.get("status") == TO_BE_CHECKED]
    if len(waiting) != 1:
        raise SystemExit("The message names no audit sample, and the conduct system lists %s that %s to be checked. %s"
                         % (", ".join(waiting) if waiting else "none", "are" if len(waiting) > 1 else "is", NOTHING))
    return waiting[0]


def measured_rows(sample):
    """Every rule of every file, in the sample's order: (file, the system's row for the rule)."""
    return [(f, r) for f in sample["files"] for r in f["measured"]["rules"]]


def letter_of(audit_file):
    """The text of the decline letter on a claims file, or nothing when the file holds none."""
    letter = (audit_file.get("facts") or {}).get("decline_letter") or {}
    return letter.get("text") or ""


def letters_to_read(sample):
    """The files whose decline letter the model must read: the letter rule is left for reading and a letter is on the file."""
    return [f for f, r in measured_rows(sample) if r["rule_id"] == LETTER_RULE and r["result"] == "for_reading" and letter_of(f)]


def prepare(sample, asked_for=""):
    """Check the read, then build what the model is given: the decline letters and nothing else."""
    sample = _loaded(sample)
    if not isinstance(sample, dict) or not sample.get("sample_id"):
        raise SystemExit("The conduct system holds no audit sample with the id %s. %s" % (asked_for, NOTHING) if asked_for
                         else "The audit sample was not read. %s" % NOTHING)
    sample_id = sample["sample_id"]
    if asked_for and sample_id != asked_for:
        raise SystemExit("The sample asked for is %s and the sample that was read is %s. %s" % (asked_for, sample_id, NOTHING))
    files = sample.get("files")
    fault = ""
    if not isinstance(files, list) or not files:
        fault = "it holds no file"
    elif [f.get("file_id") for f in files] != list(sample.get("file_ids") or []) or len({f.get("file_id") for f in files}) != len(files):
        fault = "its files are not the files it lists, each once"
    else:
        for f in files:
            measure = f.get("measured") or {}
            rows = measure.get("rules") or []
            if measure.get("file_id") != f["file_id"] or [r.get("rule_id") for r in rows] != list(f.get("conduct_rules_for_this_kind_of_file") or []) or not rows:
                fault = "the measure of file %s does not have one row for each conduct rule of the file" % f["file_id"]
            for r in rows:
                if r.get("result") == "for_reading" and r.get("rule_id") not in (LETTER_RULE, FIELD_RULE):
                    fault = fault or "rule %s of file %s is left for reading, and this form does not know how to read it" % (r.get("rule_id"), f["file_id"])
                elif r.get("result") != "for_reading" and (r.get("result") not in RESULTS or not _plain(r.get("sentence"))):
                    fault = fault or "rule %s of file %s has no result this form knows, or no sentence" % (r.get("rule_id"), f["file_id"])
        if not fault and sample.get("rows_an_audit_record_needs") != sum(len(f["measured"]["rules"]) for f in files):
            fault = "the count of rows a record needs is not the count of rules of its files"
    if fault:
        raise SystemExit("The read of audit sample %s does not hold together: %s. No letter was read. %s" % (sample_id, fault, NOTHING))
    return {"sample_id": sample_id,
            "letters": [{"file_id": f["file_id"], "text": letter_of(f)} for f in letters_to_read(sample)]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "letters" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("letters"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named letters. %s" % NOTHING)
    return answer


def read_the_field(audit_file):
    """The rule on a needs statement, read by code from the file's own field: (result, evidence, a few words)."""
    facts = audit_file.get("facts") or {}
    on_file = str(facts.get("needs_statement_on_file") or "").strip().lower()
    if on_file == "yes":
        dated = facts.get("needs_statement_dated")
        return ("met", "A needs statement is on the sales file%s." % (", dated %s" % long_date(dated) if dated else ""),
                "a needs statement is on the sales file")
    if on_file == "no":
        note = _plain(audit_file.get("note"))
        return ("not_met", "No needs statement is on the sales file.%s" % (" The note on the file: %s" % note if note else ""),
                "no needs statement is on the sales file")
    return ("cannot_tell", "The sales file does not say whether a needs statement is on it, so the rule cannot be read. A person looks at the file.",
            "the sales file does not say whether a needs statement is on it")


def read_the_letter(audit_file, judged):
    """The rule on a decline letter: (result, evidence, a few words), from the model's checked mark for the letter."""
    if not letter_of(audit_file):
        return ("cannot_tell", "The claim was declined and no decline letter is on the file, so the rule cannot be read. A person looks at the file.",
                "no decline letter is on the file")
    sent = (audit_file["facts"]["decline_letter"] or {}).get("sent_on")
    start = "The decline letter of %s" % long_date(sent) if sent else "The decline letter"
    if judged["mark"] == "names a clause":
        of = " of %s" % judged["wording"] if judged["wording"] else ""
        return ("met", '%s names clause %s%s. The letter says: "%s"' % (start, judged["clause"], of, judged["quote"]),
                "the decline letter names clause %s" % judged["clause"])
    return ("not_met", '%s names no clause by number. The reason it gives: "%s"' % (start, judged["quote"]),
            "the decline letter names no clause by number")


def check_answer(sample, answer):
    """Hold the model's answer to the letters that were read, then give one row for every rule of every file, in the
    sample's order: file_id, rule_id, result, evidence, and what the reply needs. Any fault stops the run before the save."""
    sample, answer = _loaded(sample), parse_answer(answer)
    letters = {f["file_id"]: _plain(letter_of(f)) for f in letters_to_read(sample)}
    faults = []
    if answer.get("sample_id") != sample["sample_id"]:
        faults.append("it names sample %s and the sample read is %s" % (answer.get("sample_id"), sample["sample_id"]))
    entries = [e for e in answer["letters"] if isinstance(e, dict)]
    if len(entries) != len(answer["letters"]):
        faults.append("an entry of letters is not an object")
    given = [e.get("file_id") for e in entries]
    for file_id in letters:
        if given.count(file_id) == 0:
            faults.append("the letter of file %s is missing" % file_id)
        elif given.count(file_id) > 1:
            faults.append("the letter of file %s is given %d times" % (file_id, given.count(file_id)))
    for file_id in sorted({str(x) for x in given if x not in letters}):
        faults.append("%s is not a file with a decline letter to read" % file_id)
    judged = {}
    for e in entries:
        file_id = e.get("file_id")
        if file_id not in letters:
            continue
        mark, clause, wording, quote = e.get("mark"), _plain(e.get("clause")), _plain(e.get("wording")), _plain(e.get("quote"))
        if mark not in MARKS:
            faults.append('the letter of file %s has the mark "%s", which is not one of: %s' % (file_id, mark, ", ".join(MARKS)))
            continue
        if not QUOTE_SHORTEST <= len(quote) <= QUOTE_LONGEST:
            faults.append("the quote from the letter of file %s is not between %d and %d characters long" % (file_id, QUOTE_SHORTEST, QUOTE_LONGEST))
        elif quote not in letters[file_id]:
            faults.append("the quote from the letter of file %s is not in it word for word" % file_id)
        if mark == "names a clause":
            if not re.fullmatch(CLAUSE_NUMBER, clause):
                faults.append("the letter of file %s is said to name a clause, and %s is not the number of a clause" % (file_id, clause or "(nothing)"))
            elif not re.search(r"\bclause\s+%s(?!\.?\d)" % re.escape(clause), quote, re.I):
                faults.append('the quote from the letter of file %s does not hold the words "clause %s"' % (file_id, clause))
            if wording and (" " in wording or wording not in letters[file_id]):
                faults.append("the letter of file %s does not name the wording %s" % (file_id, wording))
        else:
            if clause or wording:
                faults.append("the letter of file %s is said to name no clause, and a clause or a wording is still given" % file_id)
            if re.search(r"\bclause\s+\d", quote, re.I):
                faults.append("the letter of file %s is said to name no clause, and the quote from it names one by number" % file_id)
        judged[file_id] = {"mark": mark, "clause": clause, "wording": wording, "quote": quote}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    rows = []
    for f, r in measured_rows(sample):
        row = {"file_id": f["file_id"], "rule_id": r["rule_id"], "heading": r.get("heading", ""), "measured": r.get("measured"),
               "limit": r.get("limit"), "unit": r.get("unit"), "outside_by": r.get("over_or_short_by"), "read_by": "the system"}
        if r["result"] != "for_reading":
            sentence = _plain(r["sentence"])
            first = sentence.split(", so the rule")[0]        # for a date that is missing: what is not on the record
            row.update(result=r["result"], evidence=sentence, few_words=first[:1].lower() + first[1:])
            if r["result"] == "not_met" and r.get("measured") is not None:
                row["few_words"] = "%s, limit %s, outside the limit by %s" % (_count(r["measured"], r.get("unit")), r.get("limit"), r.get("over_or_short_by"))
        else:
            read = read_the_field(f) if r["rule_id"] == FIELD_RULE else read_the_letter(f, judged.get(f["file_id"]))
            row.update(result=read[0], evidence=read[1], few_words=read[2], read_by="the model" if f["file_id"] in judged and r["rule_id"] == LETTER_RULE else "code")
        rows.append(row)
    return rows


def findings(rows, result):
    """The rows with one result, grouped by file in the sample's order: [(file_id, [row, ...]), ...]."""
    grouped = {}
    for row in rows:
        if row["result"] == result:
            grouped.setdefault(row["file_id"], []).append(row)
    return list(grouped.items())


def summary_lines(rows):
    """The three lines of the summary that name files: not met, cannot tell, and every rule met."""
    def line(result):
        return "; ".join("%s %s (%s)" % (file_id, row["rule_id"], row["few_words"]) for file_id, found in findings(rows, result) for row in found) or "none"
    open_files = {row["file_id"] for row in rows if row["result"] in ("not_met", "cannot_tell")}
    clean = [file_id for file_id in dict.fromkeys(row["file_id"] for row in rows) if file_id not in open_files]
    return ["Not met: %s" % line("not_met"), "Cannot tell, needs a person: %s" % line("cannot_tell"),
            "Every rule met: %s" % ("; ".join(clean) or "none")]


def save_body(sample, rows):
    """The body of save_audit_record: every rule of every file, the files that need a person, a summary, the author."""
    sample = _loaded(sample)
    lines = summary_lines(rows)
    return {"rows": [{k: row[k] for k in ("file_id", "rule_id", "result", "evidence")} for row in rows],
            "files_that_need_a_person": [file_id for file_id, _ in findings(rows, "cannot_tell")],
            "summary": "Audit sample %s. %s. %s. Every other rule checked is met or not applicable. %s" % (sample["sample_id"], lines[0], lines[1], DECIDES),
            "drafted_by": AUTHOR}


def _other_rules(rows, row):
    """The other rules of the same file: id, result and, for a measured rule, the value and the limit with their unit."""
    out = []
    for other in rows:
        if other["file_id"] != row["file_id"] or other["rule_id"] == row["rule_id"]:
            continue
        text = "%s: %s" % (other["rule_id"], _words(other["result"]))
        if other["measured"] is not None:
            text += ", %s, limit %s" % (_count(other["measured"], other["unit"]), _count(other["limit"], other["unit"]))
        out.append(text)
    return "Other rules: %s" % ("; ".join(out) or "none")


def render_reply(sample, rows, saved):
    """The reply in the chat form's shape for a whole sample. Every result of a measured rule and every figure is the system's."""
    sample, saved = _loaded(sample), _loaded(saved)
    sample_id = sample["sample_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the audit record for sample %s was saved. No reply was written." % sample_id)
    sent = [[row[k] for k in ("file_id", "rule_id", "result", "evidence")] for row in rows]
    kept = [[r.get(k) for k in ("file_id", "rule_id", "result", "evidence")] for r in draft.get("rows") or [] if isinstance(r, dict)]
    system = draft.get("measured_by_the_system") or {}
    agrees = all((system.get(row["file_id"]) or {}).get(row["rule_id"]) == (row["result"] if row["read_by"] == "the system" else "for_reading") for row in rows)
    if sent != kept or not agrees or draft.get("drafted_by") != AUTHOR or draft.get("rows_in_the_record") != sample.get("rows_an_audit_record_needs") \
            or list(draft.get("files_that_need_a_person") or []) != [file_id for file_id, _ in findings(rows, "cannot_tell")]:
        raise SystemExit("The audit record saved on sample %s, version %s, is not the record that was checked, or does not agree with the "
                         "system's own measure. No reply was written. Read the records saved on the sample before relying on any of them."
                         % (sample_id, draft["version"]))

    drawn = "drawn on %s" % long_date(sample["drawn_on"])
    if ", " in str(sample.get("drawn_by") or ""):
        drawn += " by the %s" % sample["drawn_by"].rsplit(", ", 1)[1]      # the role alone, never the name
    files = {f["file_id"]: f for f in sample["files"]}
    table = []
    for file_id, f in files.items():
        mine = [row for row in rows if row["file_id"] == file_id]
        cell = "%s: %s, %s" % (file_id, str(f.get("kind_name") or "file").lower(), f.get("customer", ""))
        open_rows = [row for row in mine if row["result"] in ("not_met", "cannot_tell")]
        for row in open_rows:
            note = _other_rules(rows, row)
            if row["result"] == "cannot_tell":
                on_file = _plain(f.get("note"))
                note = "A person must look at the file. %s%s" % ("The note on the file: %s " % on_file if on_file else "", note)
            table.append((cell, "%s %s" % (row["rule_id"], row["heading"]), row["evidence"], _words(row["result"]), note))
        if not open_rows:
            shows = " ".join("%s: %s. %s" % (row["rule_id"], _words(row["result"]), row["evidence"]) for row in mine)
            every = "every rule checked is met or not applicable" if [r for r in mine if r["result"] == "not_applicable"] else "every rule checked is met"
            table.append((cell, "; ".join(row["rule_id"] for row in mine), shows, "met", every))

    def brackets(result):
        return "; ".join("%s (%s)" % (file_id, ", ".join(row["rule_id"] for row in found)) for file_id, found in findings(rows, result)) or "none"
    proposal = "Proposal: no action: every rule checked is met"
    if findings(rows, "not_met") or findings(rows, "cannot_tell"):
        proposal = "Proposal: for the compliance officer: not met: %s; cannot tell, needs a person: %s" % (brackets("not_met"), brackets("cannot_tell"))

    out = ["Summary",
           "Audit sample %s: files of the period %s to %s, %s. Files: %s." % (
               sample_id, long_date(sample["period_start"]), long_date(sample["period_end"]), drawn, ", ".join(files))]
    out += summary_lines(rows)
    out += [DECIDES, "Saved: the audit record was saved as version %s." % draft["version"],
            "", "Draft audit record. For compliance. Not issued.", "",
            "| # | File | Rule | What the file shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table, start=1)]
    out += ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py sample.json answer.json                  prints the body of the save
    # python step.py samples.json "Audit sample AUD-7200."    prints the sample id
    first = json.load(open(sys.argv[1], encoding="utf-8"))
    if sys.argv[2].endswith(".json"):
        prepare(first)
        print(json.dumps(save_body(first, check_answer(first, json.load(open(sys.argv[2], encoding="utf-8")))), indent=1))
    else:
        print(find_sample_id(" ".join(sys.argv[2:]), first))
