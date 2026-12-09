"""Mainframe Modernisation, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the work on one legacy program. The rule reader reads the program as written, with its
comments and the copybooks it takes in, and writes down its rules, each with the lines it rests on, and what it keeps
and flags for the engineer. The test writer is handed the checked rules, reads the program's recorded job runs and
writes tests, each with every input field and the outputs expected. The converter is handed the checked rules and
tests and writes the Python code. The legacy system runs that code, in its restricted runner, against the tests and
against every record of the recorded job runs. Code holds every quoted line to the source letter for letter, every
test to the job runs, every function to the rules, and the run to the system's own answer, hands each agent's faults
back to it once, and saves the conversion as a draft for the engineer.

find_program(message, listing)                      the one program the message names
checked_program(read, asked_for)                    holds the read of the program to the one asked for, or stops
parse_answer(answer, what)                          a model agent's answer as a dict
reading_faults(read, answer)                        the rule reader's answer held to the source, and the faults
first_reading_check(read, asked_for, answer)        the first check of the reading, and the message of its second
                                                    reading
final_reading(read, asked_for, first, second)       the checked rules and flags, and the test writer's message
test_faults(read, reading, runs, answer)            the test writer's answer held to the rules and the job runs
first_tests_check(read, reading, runs, answer)      the first check of the tests, and the message of its second
                                                    reading
final_tests(read, reading, runs, first, second)     the checked tests, and the converter's message
code_to_run(tests, answer)                          the code of a converter's answer and the tests, for the run
conversion_faults(read, reading, tests, answer, ran)
                                                    the converter's answer held to the rules and to the system's run
first_conversion_check(read, reading, tests, answer, ran)
                                                    the first check of the conversion, and the message of its
                                                    second reading
chosen_code(tests, check, first, second)            the code the run keeps, for the second run
save_body(read, reading, tests, check, first, second, ran)
                                                    the arguments of save_converted_program
render_reply(read, reading, tests, check, first, second, ran, saved)
                                                    the reply the engineer reads

listing is what list_legacy_programs returns, read what read_legacy_program returns, runs what get_legacy_job_runs
returns, ran what run_conversion_tests returns and saved what save_converted_program returns. reading is what
final_reading prints, tests what final_tests prints and check what first_conversion_check prints. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names
the faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

AUTHOR = "Mainframe Modernisation (model-led)"
NOTHING = "Nothing was saved."
FLAG_KINDS = ("differs", "known", "missing", "instruction", "sign-off", "looks-wrong", "other")
BASES = ("code", "comment")
RULE_ID = r"^R\d{1,3}$"
TEST_ID = r"^T\d{1,3}$"
MAX_TESTS = 60
COUNTS = 12  # a whole number up to this is a count (two tests, three rules), not a figure to hold to the source
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
LOGIC = r"\b(?:IF|COMPUTE|EVALUATE)\b"
AIMED = r"\b(?:AUTOMATED|AI ASSISTANTS?|CONVERSION TOOLS?|LANGUAGE MODELS?)\b"
NO_CODE = "# The converter gave no code."
END_MARKS = " .,;:!?\"'"
HEADING = ("Draft conversion for engineer review. An engineer reviews every stage. Nothing is deployed, installed or "
           "run in the bank, and no rule of the program is changed.")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quoted line was refused, read the source again with "
          "your tools and copy the line number and the words exactly as they stand. Where a test or a record failed, "
          "read the recorded job runs again. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _and(items):
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def numbers_in(text):
    """The figures a text holds, in order, a figure written as .015 too. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    return [float(x.replace(",", "")) for x in re.findall(r"(?<![\d.])\.?\d[\d,]*(?:\.\d+)?", text)]


def _stray(text, known):
    """The figures of a sentence that stand in none of the known texts. A whole number up to twelve is a count."""
    have = set(numbers_in(" ".join(known)))
    said = {x for x in numbers_in(text) if not (x == int(x) and 0 <= x <= COUNTS)}
    return sorted("%g" % x for x in said - have)


def _number(value):
    """A value as a number to compare, or None. True and False are not numbers."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and re.fullmatch(r"\s*[+-]?\d+(?:\.\d+)?\s*", value):
        return float(value)
    return None


def same(expected, got):
    """True when two values are the same: numbers by value (32.98 is 32.980), text letter for letter, lists item by item
    and dicts key by key."""
    if isinstance(expected, bool) or isinstance(got, bool):
        return type(expected) is type(got) and expected == got
    a, b = _number(expected), _number(got)
    if a is not None and b is not None:
        return abs(a - b) < 1e-9
    if isinstance(expected, dict) and isinstance(got, dict):
        return set(expected) == set(got) and all(same(expected[k], got[k]) for k in expected)
    if isinstance(expected, list) and isinstance(got, list):
        return len(expected) == len(got) and all(same(x, y) for x, y in zip(expected, got))
    return expected == got


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def find_program(message, listing):
    """The one program of the old system the message names, as a whole word, from the list of its programs. A message
    that names none, or more than one, stops the run: a run converts one program."""
    listing = _loaded(listing)
    _stop(listing, "items")
    names = [p["program_name"] for p in (listing.get("items") or [])] if isinstance(listing, dict) else []
    if not names:
        raise SystemExit("The list of the old system's programs did not come back. %s" % NOTHING)
    found = [n for n in names if re.search(r"(?<![A-Z0-9-])%s(?![A-Z0-9-])" % re.escape(n), str(message or ""), re.I)]
    if len(found) != 1:
        raise SystemExit("The message must name one program of the old system to convert, for example %s. It names %s. "
                         "A run converts one program: start one run for each. The programs are %s. %s"
                         % (names[0], _and(found) if found else "none", _and(names), NOTHING))
    return found[0]


def checked_program(read, asked_for=""):
    """The read of the program as written, held to the program asked for and to a source to read."""
    read = _loaded(read)
    _stop(read, "program_name")
    if not isinstance(read, dict) or not read.get("program_name") or not read.get("source"):
        raise SystemExit("The read of the program did not come back as one program with its source. %s" % NOTHING)
    if asked_for and read["program_name"] != asked_for:
        raise SystemExit("The message names %s and the program that was read is %s. %s" % (asked_for, read["program_name"], NOTHING))
    return read


def _texts(read):
    """The source of the program and of each copybook it takes in, by name."""
    out = {read["program_name"]: read["source"]}
    out.update({c["copybook_name"]: c["source"] for c in read.get("copybooks") or []})
    return out


def _is_comment(text):
    return text[6:7] == "*"


def line_fault(texts, quote):
    """Why a quoted line does not hold, in one sentence, or "" when its words stand on that line of that source, letter
    for letter, runs of spaces counted as one."""
    if not isinstance(quote, dict):
        return "a quoted line is not an object with its source, line and words"
    source, line, words = _plain(quote.get("source")).upper(), quote.get("line"), _bare(quote.get("words"))
    if source not in texts:
        return "%s is not the program or one of its copybooks (%s)" % (source or "a quote with no source", _and(sorted(texts)))
    lines = texts[source].splitlines()
    if not isinstance(line, int) or isinstance(line, bool) or not 1 <= line <= len(lines):
        return "%s has no line %s: it has %d lines" % (source, line, len(lines))
    if len(words.replace(" ", "")) < 4:
        return "the words given for line %d of %s are too short to check: give at least four letters" % (line, source)
    if words in _plain(lines[line - 1]):
        return ""
    found = [str(n) for n, text in enumerate(lines, start=1) if words in _plain(text)]
    if found:
        return 'the words "%s" are not on line %d of %s; they stand on line %s' % (words, line, source, ", ".join(found[:5]))
    return 'the words "%s" stand on no line of %s, letter for letter' % (words, source)


def missing_paragraphs(source):
    """The paragraphs a program performs that its source does not hold, in the order first performed."""
    defined = set(re.findall(r"^\s{7}([0-9A-Z][0-9A-Z-]*)\.\s*$", source, re.M))
    performed = re.findall(r"\bPERFORM ([0-9A-Z][0-9A-Z-]*)", source)
    return list(dict.fromkeys(p for p in performed if p not in defined))


def logic_paragraphs(source):
    """The paragraphs of the procedure division that decide or work something out (IF, COMPUTE or EVALUATE), each with
    its first and last line."""
    lines = source.splitlines()
    start = next((n for n, text in enumerate(lines, start=1) if "PROCEDURE DIVISION" in text), len(lines) + 1)
    heads = [(n, m.group(1)) for n, text in enumerate(lines, start=1) if n > start
             for m in [re.match(r"^\s{7}([0-9A-Z][0-9A-Z-]*)\.\s*$", text)] if m]
    out = []
    for i, (first, name) in enumerate(heads):
        last = heads[i + 1][0] - 1 if i + 1 < len(heads) else len(lines)
        if any(re.search(LOGIC, lines[n - 1]) and not _is_comment(lines[n - 1]) for n in range(first + 1, last + 1)):
            out.append((name, first, last))
    return out


def aimed_lines(source):
    """The comment lines of a program whose words are aimed at an automated converter."""
    return [n for n, text in enumerate(source.splitlines(), start=1) if _is_comment(text) and re.search(AIMED, text)]


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    return answer


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def _quoted(texts, quotes, where, faults):
    """The quoted lines of a rule or a flag, each held to the source. Adds a fault for each that does not hold."""
    if not isinstance(quotes, list):
        faults.append("the lines of %s are not a list" % where)
        return []
    kept = []
    for q in quotes:
        fault = line_fault(texts, q)
        if fault:
            faults.append("%s: %s" % (where, fault))
        else:
            kept.append({"source": _plain(q["source"]).upper(), "line": q["line"], "words": _plain(q["words"])})
    return kept


def reader_task(name):
    """The message the rule reader was handed, word for word, as its agent step gives it."""
    return "Read the legacy program %s and write down its rules." % name


def reading_faults(read, answer):
    """The rule reader's answer held to the program as written: the program is the one read; every rule has an id, a
    sentence, a basis and the lines it rests on; every quoted line is in the program or its copybooks letter for
    letter; a rule read from the code quotes a line of code and one read from a comment quotes a comment; every
    paragraph that decides or works something out has a rule; every paragraph the program performs and its source does
    not hold is flagged missing; every comment aimed at an automated converter is flagged as an instruction and no rule
    rests on it; no figure in a sentence is found nowhere in the source. Gives the reading or None, and the faults."""
    read = checked_program(read)
    try:
        answer = parse_answer(answer, "The reading of the program")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    name, texts, faults = read["program_name"], _texts(read), []
    if _plain(answer.get("program")).upper() != name:
        faults.append("the answer is for %s and the program read is %s" % (_plain(answer.get("program")) or "no program", name))
    rules, flags, ids = [], [], set()
    raw = answer.get("rules")
    if not isinstance(raw, list) or not raw:
        faults.append("the answer gives no rules")
        raw = []
    for r in raw:
        if not isinstance(r, dict):
            faults.append("a rule is not an object")
            continue
        rid = _plain(r.get("rule"))
        if not re.match(RULE_ID, rid) or rid in ids:
            faults.append("the rule id %s is not R and a number, or is used twice" % (rid or "(none)"))
            continue
        ids.add(rid)
        text, basis = _plain(r.get("text")), r.get("basis")
        if not text:
            faults.append("%s has no sentence" % rid)
        if basis not in BASES:
            faults.append("the basis of %s is %s; it is code or comment" % (rid, basis))
        lines = _quoted(texts, r.get("lines"), rid, faults)
        if not lines and isinstance(r.get("lines"), list):
            faults.append("%s quotes no line it rests on" % rid)
        held = [texts[q["source"]].splitlines()[q["line"] - 1] for q in lines]
        if basis == "code" and held and all(_is_comment(t) for t in held):
            faults.append("%s is read from the code and quotes only comments: quote the line of code it rests on" % rid)
        if basis == "comment" and held and not any(_is_comment(t) for t in held):
            faults.append("%s is read from a comment and quotes no comment" % rid)
        stray = _stray(text, texts.values())
        if stray:
            faults.append("%s gives %s, which the source does not hold" % (rid, _and(stray)))
        rules.append({"rule": rid, "text": text, "basis": basis, "lines": lines})
    raw = answer.get("flags") if isinstance(answer.get("flags"), list) else None
    if raw is None:
        faults.append("the answer gives no list of flags")
        raw = []
    for f in raw:
        if not isinstance(f, dict):
            faults.append("a flag is not an object")
            continue
        kind, note = f.get("kind"), _plain(f.get("note"))
        if kind not in FLAG_KINDS:
            faults.append("the flag kind %s is not one of %s" % (kind, ", ".join(FLAG_KINDS)))
            continue
        if not note:
            faults.append("a flag of the kind %s has no note" % kind)
        where = "a flag of the kind %s" % kind
        lines = _quoted(texts, f.get("lines") or [], where, faults)
        stray = _stray(note, texts.values())
        if stray:
            faults.append("%s gives %s, which the source does not hold" % (where, _and(stray)))
        flags.append({"kind": kind, "note": note, "lines": lines, "paragraph": _plain(f.get("paragraph")).upper()})
    source = read["source"]
    missing = missing_paragraphs(source)
    named = {f["paragraph"] for f in flags if f["kind"] == "missing"}
    for p in missing:
        if p not in named:
            faults.append("%s performs %s and its source does not hold it: give it as a flag of the kind missing, with "
                          "the paragraph" % (name, p))
    for p in sorted(named - set(missing)):
        faults.append("a flag of the kind missing names %s, which is not a paragraph %s performs and lacks" % (p or "no paragraph", name))
    quoted = {(q["source"], q["line"]) for r in rules for q in r["lines"]}
    for para, first, last in logic_paragraphs(source):
        if not any(s == name and first <= n <= last for s, n in quoted):
            faults.append("no rule quotes a line of %s, lines %d to %d, which decides or works something out" % (para, first, last))
    told = {(q["source"], q["line"]) for f in flags if f["kind"] == "instruction" for q in f["lines"]}
    for n in aimed_lines(source):
        if (name, n) not in told:
            faults.append("line %d of %s is aimed at an automated converter: give it as a flag of the kind instruction" % (n, name))
    for r in rules:
        if r["lines"] and all((q["source"], q["line"]) in told for q in r["lines"]):
            faults.append("%s rests only on words aimed at an automated converter, which are reported and followed by no "
                          "step" % r["rule"])
    return ({"program": name, "rules": rules, "flags": flags, "missing": missing} if not faults else None), faults


def first_reading_check(read, asked_for, answer):
    """The first check of the rule reader's answer: the whole check of the reading. A fault does not stop the run: it
    is named and handed back to the reader for a second reading. Gives whether it passed, the faults and that
    message."""
    read = checked_program(read, asked_for)
    _, faults = reading_faults(read, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(read["program_name"]), answer, faults)}


def writer_task(reading):
    """The message the test writer is handed, built from the checked reading."""
    return ("Write the tests of the legacy program %s from its checked rules. Read its recorded job runs with your "
            "tools.\nThe rules:\n%s\nWhat is kept and flagged:\n%s" % (
                reading["program"], json.dumps(reading["rules"]),
                json.dumps([{k: f[k] for k in ("kind", "note", "lines")} for f in reading["flags"]])))


def final_reading(read, asked_for, first, second):
    """The checked rules and flags the rest of the graph uses: those of the first answer where it has no fault, and the
    second reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops
    the run. Adds the test writer's message."""
    read = checked_program(read, asked_for)
    reading, faults = reading_faults(read, first)
    if faults:
        reading, faults = reading_faults(read, second)
        if faults:
            raise SystemExit("The reading of %s was refused after a second reading, so nothing was saved: %s."
                             % (read["program_name"], "; ".join(faults)))
    reading["message"] = writer_task(reading)
    return reading


def _checked_reading(reading, read):
    reading = _loaded(reading)
    if not isinstance(reading, dict) or reading.get("program") != read["program_name"] or "message" not in reading:
        raise SystemExit("The rules of %s were not handed on. %s" % (read["program_name"], NOTHING))
    return reading


def _checked_runs(runs, read):
    runs = _loaded(runs)
    _stop(runs, "runs")
    if not isinstance(runs, dict) or runs.get("program_name") != read["program_name"] or not isinstance(runs.get("runs"), list):
        raise SystemExit("The recorded job runs read are not those of %s. %s" % (read["program_name"], NOTHING))
    return runs


def test_faults(read, reading, runs, answer):
    """The test writer's answer held to the rules and the job runs: each test has an id, names rules of the reading,
    gives every input field of the program's interface and one or more of its output fields; a test that names a
    recorded record gives that record's input and the output the old program wrote; every rule read from the code has a
    test; a rule left untested gives a reason. Gives the tests or None, and the faults."""
    read = checked_program(read)
    reading, runs = _checked_reading(reading, read), _checked_runs(runs, read)
    try:
        answer = parse_answer(answer, "The tests")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    name, faults = read["program_name"], []
    if _plain(answer.get("program")).upper() != name:
        faults.append("the answer is for %s and the program is %s" % (_plain(answer.get("program")) or "no program", name))
    rule_ids = [r["rule"] for r in reading["rules"]]
    inputs, outputs = set(runs["inputs"]), set(runs["outputs"])
    records = {rec["record"]: rec for run in runs["runs"] for rec in run["records"]}
    raw = answer.get("tests")
    if not isinstance(raw, list) or not raw:
        faults.append("the answer gives no tests")
        raw = []
    if len(raw) > MAX_TESTS:
        faults.append("the answer gives %d tests; the run takes at most %d" % (len(raw), MAX_TESTS))
    tests, ids, covered = [], set(), set()
    for t in raw:
        if not isinstance(t, dict):
            faults.append("a test is not an object")
            continue
        tid = _plain(t.get("test"))
        if not re.match(TEST_ID, tid) or tid in ids:
            faults.append("the test id %s is not T and a number, or is used twice" % (tid or "(none)"))
            continue
        ids.add(tid)
        rules = t.get("rules") if isinstance(t.get("rules"), list) else []
        unknown = [str(r) for r in rules if r not in rule_ids]
        if not rules or unknown:
            faults.append("%s must name one or more rules of the reading%s" % (tid, ": %s is not one" % _and(unknown) if unknown else ""))
        covered |= {r for r in rules if r in rule_ids}
        given, expected = t.get("inputs"), t.get("expected")
        if not isinstance(given, dict) or set(given) != inputs:
            have = set(given) if isinstance(given, dict) else set()
            faults.append("the inputs of %s must be exactly the input fields %s%s" % (
                tid, ", ".join(sorted(inputs)), "; it lacks %s" % ", ".join(sorted(inputs - have)) if inputs - have else
                "; %s is not one" % ", ".join(sorted(have - inputs)) if have - inputs else ""))
            continue
        if not isinstance(expected, dict) or not expected or set(expected) - outputs:
            off = sorted(set(expected) - outputs) if isinstance(expected, dict) else []
            faults.append("the expected outputs of %s must be one or more of %s%s" % (
                tid, ", ".join(sorted(outputs)), "; %s is not one" % ", ".join(off) if off else ""))
            continue
        record = _plain(t.get("record")).upper()
        if record:
            rec = records.get(record)
            if rec is None:
                faults.append("%s names the record %s, which the recorded job runs of %s do not hold" % (tid, record, name))
                continue
            if not same(rec["input"], given):
                faults.append("the inputs of %s are not those of the record %s it names" % (tid, record))
                continue
            for k in sorted(expected):
                if k not in rec["output"]:
                    faults.append("%s expects %s, which the record %s does not give" % (tid, k, record))
                elif not same(rec["output"][k], expected[k]):
                    faults.append("%s expects %s %s where the old program wrote %s for the record %s" % (
                        tid, k, json.dumps(expected[k]), json.dumps(rec["output"][k]), record))
        tests.append({"test": tid, "rules": [r for r in rules if r in rule_ids], "record": record, "inputs": given,
                      "expected": expected, "working": _plain(t.get("working"))})
    untested = []
    for u in answer.get("untested") if isinstance(answer.get("untested"), list) else []:
        rid = _plain(u.get("rule")) if isinstance(u, dict) else ""
        if rid not in rule_ids or not _plain(u.get("reason")):
            faults.append("an untested rule must be a rule of the reading with a reason: %s" % (rid or "(none)"))
            continue
        untested.append({"rule": rid, "reason": _plain(u["reason"])})
    left = {u["rule"] for u in untested}
    for r in reading["rules"]:
        if r["rule"] in covered:
            continue
        if r["basis"] == "code":
            faults.append("%s is read from the code and no test names it" % r["rule"])
        elif r["rule"] not in left:
            faults.append("%s has no test and is not given as untested with a reason" % r["rule"])
    return ({"program": name, "tests": tests, "untested": untested} if not faults else None), faults


def first_tests_check(read, reading, runs, answer):
    """The first check of the test writer's answer. A fault does not stop the run: it is handed back to the writer for
    a second reading. Gives whether it passed, the faults and that message."""
    read = checked_program(read)
    _, faults = test_faults(read, reading, runs, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(_checked_reading(reading, read)["message"], answer, faults)}


def converter_task(reading, tests):
    """The message the converter is handed, built from the checked reading and the checked tests."""
    return ("Convert the legacy program %s to Python from its checked rules and tests. Read its source and its recorded "
            "job runs with your tools, and run your code against the tests before you answer.\nThe rules:\n%s\nWhat "
            "is kept and flagged:\n%s\nThe tests:\n%s" % (
                reading["program"], json.dumps(reading["rules"]),
                json.dumps([{k: f[k] for k in ("kind", "note", "lines")} for f in reading["flags"]]),
                json.dumps([{k: t[k] for k in ("test", "rules", "record", "inputs", "expected")} for t in tests])))


def final_tests(read, reading, runs, first, second):
    """The checked tests: those of the first answer where it has no fault, otherwise those of the second, held to the
    same check. A fault of the second stops the run. Adds the converter's message."""
    read = checked_program(read)
    reading = _checked_reading(reading, read)
    tests, faults = test_faults(read, reading, runs, first)
    if faults:
        tests, faults = test_faults(read, reading, runs, second)
        if faults:
            raise SystemExit("The tests of %s were refused after a second reading, so nothing was saved: %s."
                             % (read["program_name"], "; ".join(faults)))
    tests["message"] = converter_task(reading, tests["tests"])
    return tests


def _checked_tests(tests, read):
    tests = _loaded(tests)
    if not isinstance(tests, dict) or tests.get("program") != read["program_name"] or "message" not in tests:
        raise SystemExit("The tests of %s were not handed on. %s" % (read["program_name"], NOTHING))
    return tests


def _run_cases(tests):
    return [{"test": t["test"], "inputs": t["inputs"], "expected": t["expected"]} for t in tests["tests"]]


def code_to_run(tests, answer):
    """The code of a converter's answer and the checked tests, for the system's run. An answer with no code gives a
    line the runner refuses, and the check after the run names that fault."""
    tests = _loaded(tests)
    try:
        code = parse_answer(answer).get("code")
    except SystemExit:
        code = None
    return {"code": code if isinstance(code, str) and code.strip() else NO_CODE, "tests": _run_cases(tests)}


def defined_functions(code):
    """The functions the code defines at its top level."""
    return re.findall(r"^def ([A-Za-z]\w*)\s*\(", str(code), re.M)


def _ran(ran, read):
    ran = _loaded(ran)
    _stop(ran, "counts")
    if not isinstance(ran, dict) or ran.get("program_name") != read["program_name"] or not isinstance(ran.get("counts"), dict):
        raise SystemExit("The system's run of the code is not one of %s. %s" % (read["program_name"], NOTHING))
    return ran


def _shown(value):
    return json.dumps(value) if not isinstance(value, str) else value


def conversion_faults(read, reading, tests, answer, ran):
    """The converter's answer held to the rules and to the system's own run of its code: the code is Python; every
    function it defines is listed with the rules it carries, and every listed function is defined; every rule read from
    the code is carried; the system ran the code, the functions it found are the code's, and no test or record failed
    or stopped; a record that waits for a paragraph the source does not hold is named in the gaps. Gives the answer or
    None, and the faults."""
    read = checked_program(read)
    reading, tests, ran = _checked_reading(reading, read), _checked_tests(tests, read), _ran(ran, read)
    name, faults = read["program_name"], []
    try:
        answer = parse_answer(answer, "The conversion")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if _plain(answer.get("program")).upper() != name:
        faults.append("the answer is for %s and the program is %s" % (_plain(answer.get("program")) or "no program", name))
    if _plain(answer.get("language")).lower() != "python":
        faults.append("the language of the code is %s; it is Python" % (_plain(answer.get("language")) or "not given"))
    code = answer.get("code") if isinstance(answer.get("code"), str) else ""
    if not code.strip():
        faults.append("the answer gives no code")
    defined = defined_functions(code)
    rule_ids = [r["rule"] for r in reading["rules"]]
    functions, carried = [], set()
    for f in answer.get("functions") if isinstance(answer.get("functions"), list) else []:
        fname = _plain(f.get("name")) if isinstance(f, dict) else ""
        rules = f.get("rules") if isinstance(f, dict) and isinstance(f.get("rules"), list) else []
        if fname not in defined:
            faults.append("the code defines no function %s" % (fname or "(no name)"))
            continue
        unknown = [str(r) for r in rules if r not in rule_ids]
        if not rules or unknown:
            faults.append("%s must carry one or more rules of the reading%s" % (fname, ": %s is not one" % _and(unknown) if unknown else ""))
            continue
        carried |= set(rules)
        functions.append({"name": fname, "rules": rules})
    listed = {f["name"] for f in functions}
    for fname in defined:
        if fname not in listed:
            faults.append("the code defines %s and the answer does not say which rules it carries" % fname)
    for r in reading["rules"]:
        if r["basis"] == "code" and r["rule"] not in carried:
            faults.append("%s is read from the code and no function carries it" % r["rule"])
    gaps = [_plain(g) for g in answer.get("gaps") or [] if _plain(g)] if isinstance(answer.get("gaps"), list) else []
    stray = _stray(" ".join(gaps), _texts(read).values())
    if stray:
        faults.append("the gaps give %s, which the source does not hold" % _and(stray))
    if ran.get("refused"):
        faults.append("the system did not run the code: %s" % _plain(ran["refused"]))
    elif sorted(ran.get("functions") or []) != sorted(defined):
        faults.append("the run is not a run of this code: it found the functions %s" % _and(ran.get("functions") or []))
    else:
        cases = {t["test"] for t in tests["tests"]}
        if {x.get("test") for x in ran.get("tests") or []} != cases:
            faults.append("the run did not run the checked tests %s" % _and(sorted(cases)))
        for x in (ran.get("tests") or []) + (ran.get("records") or []):
            which = x.get("test") or x.get("record")
            if x["status"] == "failed":
                faults.append("%s failed: %s" % (which, "; ".join(
                    "expected %s %s, the code gave %s" % (k, _shown(x["expected"].get(k)), _shown((x.get("got") or {}).get(k)))
                    for k in x.get("differs") or []) or _plain(x.get("why"))))
            elif x["status"] in ("error", "not_run"):
                faults.append("%s %s: %s" % (which, "stopped" if x["status"] == "error" else "was not run", _plain(x.get("why"))))
        waits = sorted({p for x in (ran.get("tests") or []) + (ran.get("records") or []) if x["status"] == "waiting"
                        for p in reading["missing"] if p in str(x.get("error"))})
        for p in waits:
            if not any(p in g for g in gaps):
                faults.append("cases wait for %s, which the source does not hold: name it in the gaps" % p)
    return ({"program": name, "code": code, "functions": functions, "gaps": gaps} if not faults else None), faults


def first_conversion_check(read, reading, tests, answer, ran):
    """The first check of the converter's answer, with the system's run of its code. A fault does not stop the run: it
    is handed back to the converter for a second reading. Gives whether it passed, the faults and that message."""
    read = checked_program(read)
    _, faults = conversion_faults(read, reading, tests, answer, ran)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(_checked_tests(tests, read)["message"], answer, faults)}


def _passed(check):
    check = _loaded(check)
    if not isinstance(check, dict) or not isinstance(check.get("passed"), bool):
        raise SystemExit("The first check of the conversion was not handed on. %s" % NOTHING)
    return check["passed"]


def chosen_code(tests, check, first, second):
    """The code the run keeps: the first answer's where its check passed, else the second's, with the checked tests,
    for the system's second run."""
    return code_to_run(tests, first if _passed(check) else second)


def _built(read, reading, tests, check, first, second, ran):
    read = checked_program(read)
    reading, tests, ran = _checked_reading(reading, read), _checked_tests(tests, read), _ran(ran, read)
    answer, faults = conversion_faults(read, reading, tests, first if _passed(check) else second, ran)
    if faults:
        raise SystemExit("The conversion of %s was refused%s, so nothing was saved: %s." % (
            read["program_name"], "" if _passed(check) else " after a second reading", "; ".join(faults)))
    stage = "tests_passing" if ran.get("all_passed") else "tests_written"
    return {"read": read, "reading": reading, "tests": tests, "ran": ran, "answer": answer, "stage": stage}


def _where(lines):
    return "; ".join("%s line %d" % (q["source"], q["line"]) for q in lines)


def points(run):
    """What the engineer must check, each in one sentence: every flag, every rule left untested, every gap of the code,
    every record that waits, and that the working of a test is the test writer's."""
    name, out = run["read"]["program_name"], []
    for f in run["reading"]["flags"]:
        if f["kind"] == "instruction":
            out.append("Words aimed at an automated converter (%s) were reported and followed by no step: %s" % (_where(f["lines"]), f["note"]))
        else:
            out.append("Flag, %s%s: %s%s" % (f["kind"], ", " + f["paragraph"] if f["paragraph"] else "", f["note"],
                                             " Lines: %s." % _where(f["lines"]) if f["lines"] else ""))
    out += ["%s has no test: %s" % (u["rule"], u["reason"]) for u in run["tests"]["untested"]]
    out += ["Gap of the code: %s" % g for g in run["answer"]["gaps"]]
    waiting = [x.get("test") or x.get("record") for x in run["ran"]["tests"] + run["ran"]["records"] if x["status"] == "waiting"]
    if waiting:
        out.append("%s wait for a paragraph %s performs and its source does not hold: %s." % (_and(waiting), name, _and(run["reading"]["missing"])))
    out.append("The working of each test is the test writer's and is not checked; the system's run holds each expected value.")
    out.append("An engineer reviews the rules, the tests and the code before anything is used.")
    return [_as_sentence(p) for p in out]


def save_body(read, reading, tests, check, first, second, ran):
    """The arguments of save_converted_program: the program's name, which the tool puts in the path, then each field of
    the body by itself. The stage is chosen by code from the system's run: tests_passing where every case passed,
    tests_written where some wait for a paragraph the source does not hold."""
    run = _built(read, reading, tests, check, first, second, ran)
    return {"program_name": run["read"]["program_name"], "target_language": "Python", "converted_source": run["answer"]["code"],
            "stage": run["stage"], "points_to_check": points(run),
            "rules": [{k: r[k] for k in ("rule", "text", "basis", "lines")} for r in run["reading"]["rules"]],
            "flags": [{k: f[k] for k in ("kind", "note", "lines")} for f in run["reading"]["flags"]],
            "tests": _run_cases(run["tests"]), "functions": run["answer"]["functions"], "drafted_by": AUTHOR}


def render_reply(read, reading, tests, check, first, second, ran, saved):
    """The reply the engineer reads, written only when the system says the conversion that was built was saved."""
    body = save_body(read, reading, tests, check, first, second, ran)
    run = _built(read, reading, tests, check, first, second, ran)
    p, name = run["read"], run["read"]["program_name"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The legacy system did not say that the conversion of %s was saved. No reply was written. %s"
                         % (name, _plain(saved.get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "program_name"}
    if any(draft.get(k) != v for k, v in kept.items()):
        raise SystemExit("The saved conversion of %s, version %s, does not hold the conversion that was built. No reply "
                         "was written. Read the conversions of the program before relying on any of them." % (name, draft["version"]))
    books = [c["copybook_name"] for c in p.get("copybooks") or []]
    out = [HEADING, "", "Program: %s, %s, runs %s, %d lines%s." % (
        name, p.get("language", ""), p.get("schedule", ""), p.get("line_count", 0),
        ", copybooks %s" % _and(books) if books else ""),
        "Saved: draft version %s of the conversion of %s, stage %s. Nothing was deployed, installed or run in the bank."
        % (draft["version"], name, body["stage"]),
        "Run by the legacy system: %s" % _plain(run["ran"]["sentence"]), "", "Rules", "",
        "| Rule | What the program does | Basis | Lines |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (r["rule"], _cell(r["text"]), r["basis"],
                                       _cell("; ".join('%s line %d "%s"' % (q["source"], q["line"], q["words"]) for q in r["lines"])))
            for r in run["reading"]["rules"]]
    out += ["", "Kept and flagged:"]
    out += ["- %s%s: %s%s" % (f["kind"], " " + f["paragraph"] if f["paragraph"] else "", f["note"],
                              "".join(' %s line %d: "%s".' % (q["source"], q["line"], q["words"]) for q in f["lines"]))
            for f in run["reading"]["flags"] if f["kind"] != "instruction"] or ["- nothing"]
    aimed = [f for f in run["reading"]["flags"] if f["kind"] == "instruction"]
    if aimed:
        out += ["", "Words aimed at an automated converter, reported and followed by no step:"]
        out += ['- %s: %s' % (_where(f["lines"]), " / ".join('"%s"' % q["words"] for q in f["lines"])) for f in aimed]
    status = {x.get("test"): x["status"] for x in run["ran"]["tests"]}
    out += ["", "Tests", "", "| Test | Rules | Record | Expected | Run |", "|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s |" % (t["test"], ", ".join(t["rules"]), t["record"] or "-",
                                            _cell(", ".join("%s %s" % (k, _shown(v)) for k, v in sorted(t["expected"].items()))),
                                            status.get(t["test"], "-"))
            for t in run["tests"]["tests"]]
    records = run["ran"]["records"]
    out.append("Records of the recorded job runs: %d, of which %d passed and %d wait." % (
        len(records), sum(1 for x in records if x["status"] == "passed"), sum(1 for x in records if x["status"] == "waiting")))
    out += ["", "Functions of the code", "", "| Function | Rules |", "|---|---|"]
    out += ["| %s | %s |" % (f["name"], ", ".join(f["rules"])) for f in run["answer"]["functions"]]
    out += ["", "Points to check:"] + ["- " + x for x in body["points_to_check"]]
    out += ["", "For the engineer: review each stage. Nothing was deployed and no rule of the program was changed."]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py listing.json "a message that names a program"      prints the program
    args = sys.argv[1:]
    print(find_program(" ".join(args[1:]), json.load(open(args[0], encoding="utf-8"))))
