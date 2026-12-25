"""Legacy: an old core banking system, read only. Tables, stored procedures and batch programs to explain and convert.

Besides the reads and the two drafts, the system checks what a reader says about its source and runs a converted program
in a restricted way. Both only read: neither changes a table, a procedure, a program or a job run.

- run_legacy_quote_check holds a list of quoted lines (a program, procedure or copybook, a line number and the words)
  to the source letter for letter, runs of spaces counted as one, and says which fail and where the words do stand.
- run_conversion_tests runs converted Python code against test cases and against the recorded job runs of the program,
  in the restricted runner of legacy_runner.py, and says for each case whether it passed. The runner and its limits are
  described there.
- The two saves keep what they stored before. Given the new optional fields, they refuse a quoted line that is not in
  the source, and the save of a conversion runs the code itself and refuses a stage that claims the tests pass when the
  system's own run says they do not.
"""

from __future__ import annotations

import copy
import re
from decimal import Decimal, InvalidOperation
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import BaseModel, Field

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..fields import FieldValues, NameOrAgent
from ..seed_legacy import copy_names
from .legacy_runner import defined_functions, run_in_a_process

KEY = "legacy"
TITLE = "Legacy core system"
LINE = "An old core banking system, read only: tables with cryptic names, stored procedures and batch programs, to explain and convert."
END_MARKS = " .,;:!?\"'"
MAX_TESTS = 60
LIMITS = ("The code was run by the legacy system's restricted runner: a separate process, an allowed set of Python with no "
          "import, no file and no attribute outside a short list, a budget of steps for each case and a time limit for "
          "the run. It is a check of behaviour, not a place to run code for use.")


class ColumnMeaning(BaseModel):
    column: str = Field(..., min_length=1, description="The column name, for example AC_BAL.")
    meaning: str = Field("", description="What the column holds, in plain words. May be empty when the confidence is cannot_determine.")
    confidence: Literal["high", "medium", "low", "cannot_determine"] = Field(
        ..., description="How sure you are. Use cannot_determine when nothing in the tables, procedures and programs shows the meaning.")
    evidence: str = Field("", description="Where the meaning comes from: the procedure or program and line, or the sample rows.")


class QuotedLine(BaseModel):
    source: str = Field(..., min_length=1, description="The program, stored procedure or copybook the line is in, for example INTACCR.")
    line: int = Field(..., ge=1, description="The line number, counted from 1 at the first line of the source as returned.")
    words: str = Field(..., min_length=1, description="The words of that line, copied letter for letter. Part of the line will "
                                                     "do, at least four letters. Runs of spaces count as one.")


class QuoteCheck(BaseModel):
    quotes: list[QuotedLine] = Field(..., min_length=1, max_length=100, description="The quoted lines to check, one item each.")


class Documentation(BaseModel):
    object_type: Literal["table", "procedure", "program"] = Field(..., description="What is being explained.")
    object_name: str = Field(..., min_length=1, description="The table, procedure or program name, for example ACMAST.")
    explanation: str = Field(..., min_length=1, description="What the object does or holds, in plain language that a new engineer can follow.")
    columns: list[ColumnMeaning] = Field(default_factory=list, description="For a table: what each column means, with confidence and evidence.")
    assumptions: list[str] = Field(default_factory=list, description="Every assumption made, each in one plain sentence.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")
    quoted_lines: list[QuotedLine] = Field(default_factory=list, description=(
        "Optional. Every line the explanation quotes, each with its source, its line number and its words. Given, each "
        "is held to the source letter for letter, and a line that is not there refuses the save with 422."))


class TestCase(BaseModel):
    test: str = Field(..., min_length=1, description="The test's id, for example T1.")
    inputs: FieldValues = Field(..., description="One record, with every input field the program's job runs give "
                                                    "(get_legacy_job_runs), in the old system's own forms.")
    expected: FieldValues = Field(..., description="What the program gives for that record: one or more of its output fields.")


class ConversionRun(BaseModel):
    code: str = Field(..., min_length=1, description="The converted program as Python source. It defines run_record(record), "
                                                     "which takes one record as a dict of the input fields and gives a dict "
                                                     "of the output fields.")
    tests: list[TestCase] = Field(default_factory=list, max_length=MAX_TESTS, description="The test cases to run, one item each.")
    with_job_runs: bool = Field(True, description="Also run every record of the program's recorded job runs and compare "
                                                  "with what the old program wrote. True unless set false.")


class RuleOfProgram(BaseModel):
    rule: str = Field(..., min_length=1, description="The rule's id, for example R1.")
    text: str = Field(..., min_length=1, description="The rule in one plain sentence.")
    basis: Literal["code", "comment"] = Field(..., description="Whether the rule is read from the code or from a comment.")
    lines: list[QuotedLine] = Field(..., min_length=1, description="The lines the rule rests on, each quoted.")


class FlagOfProgram(BaseModel):
    kind: str = Field(..., min_length=1, description="What the flag is, for example differs, known, missing or instruction.")
    note: str = Field(..., min_length=1, description="What the engineer must look at, in plain sentences.")
    lines: list[QuotedLine] = Field(default_factory=list, description="The lines the flag rests on, each quoted.")


class FunctionOfConversion(BaseModel):
    name: str = Field(..., min_length=1, description="A function the converted code defines.")
    rules: list[str] = Field(..., min_length=1, description="The ids of the rules the function carries.")


class Conversion(BaseModel):
    target_language: str = Field(..., min_length=1, description="The modern language of the conversion, for example Python or Java.")
    converted_source: str = Field(..., min_length=1, description="The converted program, as source text.")
    stage: Literal["draft_translation", "tests_written", "tests_passing", "ready_for_engineer_review"] = Field(
        ..., description="How far the conversion has got.")
    points_to_check: list[str] = Field(..., min_length=1, description="What an engineer must check before this is used, each in one plain sentence.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")
    rules: list[RuleOfProgram] = Field(default_factory=list, description=(
        "Optional. The program's rules, each with its quoted lines. Given, every quoted line is held to the source."))
    flags: list[FlagOfProgram] = Field(default_factory=list, description=(
        "Optional. What is kept and flagged for the engineer, each with its quoted lines, held to the source."))
    tests: list[TestCase] = Field(default_factory=list, max_length=MAX_TESTS, description=(
        "Optional. The test cases of the conversion. Given, the system runs the converted code against them and against "
        "the program's recorded job runs, stores its own run with the draft, and refuses a stage that says the tests pass "
        "when they do not."))
    functions: list[FunctionOfConversion] = Field(default_factory=list, description=(
        "Optional. Each function of the converted code with the rules it carries. Given, each must be defined in the code."))


def _plain(text) -> str:
    return " ".join(str(text if text is not None else "").split())


def _bare(text) -> str:
    return _plain(text).strip(END_MARKS)


def quote_fault(texts: dict, source: str, line: int, words: str) -> str:
    """Why a quoted line does not hold, in one sentence, or "" when the words stand on that line of that source."""
    name = _plain(source).upper()
    if name not in texts:
        return "%s is not a program, stored procedure or copybook of the old system." % (_plain(source) or "A quote with no source")
    lines = texts[name].splitlines()
    bare = _bare(words)
    if len(bare.replace(" ", "")) < 4:
        return "The words given for line %s of %s are too short to check: give at least four letters of the line." % (line, name)
    if not isinstance(line, int) or isinstance(line, bool) or not 1 <= line <= len(lines):
        return "%s has no line %s: it has %d lines." % (name, line, len(lines))
    if bare in _plain(lines[line - 1]):
        return ""
    found = [str(n) for n, text in enumerate(lines, start=1) if bare in _plain(text)]
    if found:
        return 'The words "%s" are not on line %d of %s; they stand on line %s.' % (bare, line, name, ", ".join(found[:5]))
    return 'The words "%s" stand on no line of %s, letter for letter.' % (bare, name)


def missing_paragraphs(source: str) -> list:
    """The paragraphs a program performs that its source does not hold, in the order first performed."""
    defined = set(re.findall(r"^\s{7}([0-9A-Z][0-9A-Z-]*)\.\s*$", source, re.M))
    performed = re.findall(r"\bPERFORM ([0-9A-Z][0-9A-Z-]*)", source)
    return list(dict.fromkeys(p for p in performed if p not in defined))


def _number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        try:
            return Decimal(str(value))
        except InvalidOperation:
            return None
    if isinstance(value, str) and re.fullmatch(r"\s*[+-]?\d+(?:\.\d+)?\s*", value):
        return Decimal(value.strip())
    return None


def same(expected, got) -> bool:
    """True when what the code gave is what was expected: numbers by value (32.98 is 32.980), text letter for letter,
    lists item by item, dicts key by key. True and False are not numbers."""
    if isinstance(expected, bool) or isinstance(got, bool):
        return type(expected) is type(got) and expected == got
    a, b = _number(expected), _number(got)
    if a is not None and b is not None:
        return a == b
    if isinstance(expected, dict) and isinstance(got, dict):
        return set(expected) == set(got) and all(same(expected[k], got[k]) for k in expected)
    if isinstance(expected, list) and isinstance(got, list):
        return len(expected) == len(got) and all(same(x, y) for x, y in zip(expected, got))
    return expected == got


def _test_fault(t: dict, name: str, inputs: set, outputs: set) -> str:
    lacks, extra = sorted(inputs - set(t["inputs"])), sorted(set(t["inputs"]) - inputs)
    if lacks or extra:
        parts = (["it lacks " + ", ".join(lacks)] if lacks else []) + (["it has " + ", ".join(extra) + ", which is not one"] if extra else [])
        return "The inputs of %s must be exactly the input fields of %s: %s." % (t["test"], name, "; ".join(parts))
    off = sorted(set(t["expected"]) - outputs)
    if not t["expected"] or off:
        return "The expected outputs of %s must be one or more of the output fields of %s%s." % (
            t["test"], name, (": %s is not one" % ", ".join(off)) if off else "")
    return ""


def conversion_run(program: dict, job_runs: dict, code: str, tests: list, with_job_runs: bool = True) -> dict:
    """Run converted code against test cases and the program's recorded job runs, and compare. tests are dicts with
    test, inputs and expected."""
    name, inputs, outputs = program["program_name"], set(job_runs["inputs"]), set(job_runs["outputs"])
    missing = missing_paragraphs(program["source"])
    items = [{"kind": "test", "id": t["test"], "inputs": t["inputs"], "expected": t["expected"],
              "why": _test_fault(t, name, inputs, outputs)} for t in tests]
    if with_job_runs:
        items += [{"kind": "record", "id": rec["record"], "inputs": rec["input"], "expected": rec["output"], "why": ""}
                  for run in job_runs["runs"] for rec in run["records"]]
    cases = [{"id": n, "inputs": x["inputs"]} for n, x in enumerate(items) if not x["why"]]
    ran = run_in_a_process(code, job_runs["entry"], cases) if cases else {"refused": "There is no case to run."}
    out = {"program_name": name, "ran": not ran["refused"], "refused": ran["refused"],
           "functions": ran.get("functions") or defined_functions(code), "tests": [], "records": []}
    got_by = {c["id"]: c for c in ran.get("cases") or []}
    counts = {"passed": 0, "failed": 0, "error": 0, "waiting": 0, "not_run": 0}
    for n, x in enumerate(items):
        row = {x["kind"]: x["id"], "expected": x["expected"]}
        c = got_by.get(n)
        if x["why"]:
            row.update(status="not_run", why=x["why"])
        elif c is None:
            row.update(status="not_run", why="The code was not run: %s" % (ran["refused"] or "no answer came back for this case."))
        elif c["error"]:
            waits = [p for p in missing if p in c["error"]]
            if waits:
                row.update(status="waiting", error=c["error"],
                           why="It waits for %s, which %s performs and its source does not hold." % (waits[0], name))
            else:
                row.update(status="error", error=c["error"], why="The code stopped: %s." % c["error"].rstrip("."))
        elif not isinstance(c["got"], dict):
            row.update(status="failed", got=c["got"], why="run_record gave something that is not a dict of the output fields.")
        else:
            differs = [k for k in x["expected"] if k not in c["got"] or not same(x["expected"][k], c["got"][k])]
            row.update(status="failed" if differs else "passed", got={k: c["got"].get(k) for k in x["expected"]})
            if differs:
                row.update(differs=differs, why="It differs in %s." % ", ".join(differs))
        counts[row["status"]] += 1
        out["tests" if x["kind"] == "test" else "records"].append(row)
    out["counts"] = counts
    if ran["refused"]:
        out["sentence"] = "Nothing was run: %s" % ran["refused"]
    else:
        out["sentence"] = ("Ran %d tests and %d records of the recorded job runs: %d passed, %d failed, %d stopped with an "
                           "error, %d wait for a paragraph the source does not hold, %d not run."
                           % (len(out["tests"]), len(out["records"]), counts["passed"], counts["failed"], counts["error"],
                              counts["waiting"], counts["not_run"]))
    out["all_passed"] = not ran["refused"] and bool(items) and counts["passed"] == len(items)
    out["limits"] = LIMITS
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system is an old core banking system that nobody can change. It is read only. Its tables, stored procedures and batch "
                                  "programs are here to be explained and converted. Its customers are its own and are not the records of the current core system.")
    st = ctx.store
    d = lambda: st.data

    def texts() -> dict:
        """The source text of every program, stored procedure and copybook, by name."""
        out = {n: p["source"] for n, p in d()["legacy_programs"].items()}
        out.update({n: p["source"] for n, p in d()["legacy_procedures"].items()})
        out.update({n: c["source"] for n, c in d()["legacy_copybooks"].items()})
        return out

    def held_lines(quotes, what: str) -> None:
        all_texts = texts()
        for q in quotes:
            fault = quote_fault(all_texts, q.source, q.line, q.words)
            if fault:
                raise HTTPException(422, "%s: %s Nothing was saved." % (what, fault))

    def program_of(program_name: str) -> dict:
        p = d()["legacy_programs"].get(program_name.upper())
        if not p:
            raise not_found("program", program_name, "Use list_legacy_programs to find names.")
        return p

    @reg(app, "get", "/tables", "list_legacy_tables", "List the legacy tables",
         "List the tables of the old core system: table_name, row count and column count. The names are the old system's own and say little. "
         "Read one with get_legacy_table.")
    def list_legacy_tables():
        return listing([{"table_name": t["table_name"], "row_count": t["row_count"], "column_count": len(t["columns"])} for t in d()["legacy_tables"].values()])

    @reg(app, "get", "/tables/{table_name}", "get_legacy_table", "Get one legacy table",
         "Read one table: each column with its name, type, whether it may be empty and the catalogue comment (most are empty), the primary key, the "
         "foreign keys, the indexes, the row count and some sample rows. Amounts, dates and codes are stored in the old system's own forms. "
         "What a column means is not always written down: work it out from the stored procedures, the programs and the sample rows, and say so "
         "when it cannot be worked out. Also any saved documentation drafts.")
    def get_legacy_table(table_name: str = Path(..., description="Table name, for example ACMAST.")):
        t = d()["legacy_tables"].get(table_name.upper())
        if not t:
            raise not_found("table", table_name, "Use list_legacy_tables to find names.")
        return t

    @reg(app, "get", "/procedures", "list_stored_procedures", "List the stored procedures",
         "List the stored procedures of the old core system: procedure_name, the number of parameters, the number of source lines and the date last changed. "
         "Read the source of one with get_stored_procedure.")
    def list_stored_procedures():
        return listing([{"procedure_name": p["procedure_name"], "parameter_count": len(p["parameters"]), "line_count": p["line_count"],
                         "last_changed": p["last_changed"]} for p in d()["legacy_procedures"].values()])

    @reg(app, "get", "/procedures/{procedure_name}", "get_stored_procedure", "Get one stored procedure",
         "Read one stored procedure: its parameters and its source text, with the comments the authors left. The procedures show how the tables are "
         "used: which codes mean what and in which unit an amount is held.")
    def get_stored_procedure(procedure_name: str = Path(..., description="Procedure name, for example SP_POST_TXN.")):
        p = d()["legacy_procedures"].get(procedure_name.upper())
        if not p:
            raise not_found("procedure", procedure_name, "Use list_stored_procedures to find names.")
        return p

    @reg(app, "get", "/programs", "list_legacy_programs", "List the legacy batch programs",
         "List the batch programs of the old core system: program_name, language, when it runs, the number of source lines and the date last changed. "
         "Read the source of one with get_legacy_program.")
    def list_legacy_programs():
        return listing([{k: p[k] for k in ("program_name", "language", "schedule", "line_count", "last_changed")} for p in d()["legacy_programs"].values()])

    @reg(app, "get", "/programs/{program_name}", "get_legacy_program", "Get one legacy program",
         "Read one batch program as source text in an old business language, with its comments. Also any saved documentation drafts and conversions. "
         "Read the comments with care: a rule in a comment may be the reason for a line of code that looks wrong.")
    def get_legacy_program(program_name: str = Path(..., description="Program name, for example INTACCR.")):
        return program_of(program_name)

    @reg(app, "get", "/programs/{program_name}/as-written", "read_legacy_program", "Read one legacy program as written",
         "Read one batch program as the old system holds it: its source text with its comments, and the source of every "
         "copybook its COPY statements take in. Nothing else: no documentation draft, no conversion and no explanation. "
         "Line 1 is the first line of the source. Read the comments with care: a rule in a comment may be the reason for "
         "a line of code that looks wrong, and a comment may also be wrong.")
    def read_legacy_program(program_name: str = Path(..., description="Program name, for example INTACCR.")):
        p = program_of(program_name)
        books = d()["legacy_copybooks"]
        names = copy_names(p["source"])
        return {"program_name": p["program_name"], "language": p["language"], "schedule": p["schedule"],
                "line_count": p["line_count"], "last_changed": p["last_changed"], "source": p["source"],
                "copybooks": [copy.deepcopy(books[n]) for n in names if n in books],
                "copybooks_not_held": [n for n in names if n not in books]}

    @reg(app, "get", "/copybooks/{copybook_name}", "get_legacy_copybook", "Get one legacy copybook",
         "Read one copybook: a record layout that programs take in with a COPY statement. Its source text, with line 1 "
         "the first line. Each field's picture says how the value is held: its digits, its decimals that are not "
         "written, and where its sign is.")
    def get_legacy_copybook(copybook_name: str = Path(..., description="Copybook name, for example LNREC.")):
        c = d()["legacy_copybooks"].get(copybook_name.upper())
        if not c:
            raise not_found("copybook", copybook_name, "A program names the copybooks it takes in with its COPY statements.")
        return copy.deepcopy(c)

    @reg(app, "get", "/programs/{program_name}/job-runs", "get_legacy_job_runs", "Get the recorded job runs of a program",
         "Read the recorded runs of one batch program: for some records of some runs the old system kept the record the "
         "program read and what it wrote. Each run has its id and the date it ran; each record its id, its input and its "
         "output, in the old system's own forms. Also how one record goes into a converted program: the converted code "
         "defines the entry function named here, run_record(record), which takes a dict of the input fields and gives a "
         "dict of the output fields, each field described. These are the old program's outputs, the reference a "
         "conversion is held to.")
    def get_legacy_job_runs(program_name: str = Path(..., description="Program name, for example LATEFEE.")):
        p = program_of(program_name)
        return copy.deepcopy(d()["legacy_job_runs"][p["program_name"]])

    @reg(app, "post", "/quotes/check", "run_legacy_quote_check", "Check quoted lines against the source (reads only)",
         "Check a list of quoted lines against the source of the old system's programs, stored procedures and copybooks. "
         "Each item gives the source, the line number counted from 1 at the first line of the source as returned, and "
         "the words. A line passes when its words stand on that line letter for letter, runs of spaces counted as one "
         "and the end marks at either end left out. For a line that fails it says why, and where the words do stand. "
         "Checks only: it changes nothing.")
    def run_legacy_quote_check(body: QuoteCheck):
        all_texts = texts()
        items = []
        for q in body.quotes:
            fault = quote_fault(all_texts, q.source, q.line, q.words)
            items.append({"source": _plain(q.source).upper(), "line": q.line, "words": q.words, "passed": not fault, "fault": fault})
        failed = sum(1 for x in items if not x["passed"])
        sentence = ("All %d quoted lines stand in the source as quoted." % len(items) if not failed else
                    "%d of %d quoted lines do not stand in the source as quoted: quote only the lines that pass." % (failed, len(items)))
        return {"count": len(items), "failed": failed, "items": items, "sentence": sentence}

    @reg(app, "post", "/programs/{program_name}/conversion-tests", "run_conversion_tests",
         "Run a converted program against tests and the job runs (reads only)",
         "Run converted Python code of one batch program, in the legacy system's restricted runner, against the test "
         "cases given and, unless with_job_runs is false, against every record of the program's recorded job runs. The "
         "code defines run_record(record). Each test gives every input field and one or more output fields expected. "
         "For each case: passed, failed (with the fields that differ and what the code gave), error (the code stopped), "
         "waiting (the code stopped at a paragraph the program performs and its source does not hold) or not_run. Code "
         "outside the runner's allowed set of Python is not run, and the answer says why. Checks only: it changes no "
         "program, saves nothing and deploys nothing. A program the system does not hold answers 404.")
    def run_conversion_tests(body: ConversionRun, program_name: str = Path(..., description="Program name, for example LATEFEE.")):
        p = program_of(program_name)
        return conversion_run(p, d()["legacy_job_runs"][p["program_name"]], body.code, [t.model_dump() for t in body.tests],
                              body.with_job_runs)

    @reg(app, "post", "/documentation", "save_legacy_documentation", "Save legacy documentation (draft)",
         "Save your explanation of one table, procedure or program in plain language, with what each column means (for a table), your confidence in each "
         "and the evidence, and every assumption. This is a draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. "
         "Use cannot_determine for a column whose meaning the system does not show. Refused with 404 if the object does not exist and 422 if a column "
         "is not in the table. Optional quoted_lines: every line the explanation quotes; a line that is not in the source letter for letter "
         "refuses the save with 422 and a sentence that names it.")
    def save_legacy_documentation(body: Documentation):
        coll = {"table": "legacy_tables", "procedure": "legacy_procedures", "program": "legacy_programs"}[body.object_type]
        obj = d()[coll].get(body.object_name.upper())
        if not obj:
            raise not_found(body.object_type, body.object_name, "Use the list operations to find names.")
        if body.object_type == "table":
            known = {c["name"] for c in obj["columns"]}
            bad = [c.column for c in body.columns if c.column not in known]
            if bad:
                raise HTTPException(422, f"Column {bad[0]} is not in table {obj['table_name']}. Use get_legacy_table to read the columns.")
        elif body.columns:
            raise HTTPException(422, "Column meanings are only for a table. Leave columns empty for a procedure or a program.")
        held_lines(body.quoted_lines, "A quoted line is not in the source")
        payload = {k: val for k, val in body.model_dump().items() if k not in ("drafted_by", "quoted_lines")}
        if body.quoted_lines:
            payload["quoted_lines"] = [q.model_dump() for q in body.quoted_lines]
        v = st.add_draft(obj, "documentation_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "object": f"{body.object_type} {body.object_name.upper()}", "draft": v}

    @reg(app, "post", "/programs/{program_name}/conversion", "save_converted_program", "Save a converted program (draft)",
         "Save your conversion of a legacy batch program to a modern language: the converted source, the stage it has reached and the points an engineer "
         "must check before it is used. At least one point to check is required. This is a draft: stored with who wrote it, a timestamp and a version "
         "number, earlier versions kept. Nothing is installed. Optional: the rules and the flags with their quoted lines, "
         "each held to the source; the functions of the code with the rules each carries, each held to the code; and the "
         "tests, which the system runs itself against the code and the recorded job runs, storing its own run with the "
         "draft. A quoted line not in the source, a function the code does not define, or a stage of tests_passing or "
         "ready_for_engineer_review when the system's run does not pass every case refuses the save with 422 and a sentence.")
    def save_converted_program(body: Conversion, program_name: str = Path(..., description="Program name, for example INTACCR.")):
        p = program_of(program_name)
        held_lines([q for r in body.rules for q in r.lines], "A line a rule quotes is not in the source")
        held_lines([q for f in body.flags for q in f.lines], "A line a flag quotes is not in the source")
        defined = defined_functions(body.converted_source)
        ids = {r.rule for r in body.rules}
        for f in body.functions:
            if f.name not in defined:
                raise HTTPException(422, "The converted code defines no function %s. Nothing was saved." % f.name)
            unknown = [r for r in f.rules if ids and r not in ids]
            if unknown:
                raise HTTPException(422, "The function %s carries %s, which is not a rule of the draft. Nothing was saved."
                                    % (f.name, ", ".join(unknown)))
        payload = {k: val for k, val in body.model_dump().items() if k not in ("drafted_by", "rules", "flags", "tests", "functions")}
        for k in ("rules", "flags", "tests", "functions"):
            if getattr(body, k):
                payload[k] = [x.model_dump() for x in getattr(body, k)]
        if body.tests:
            ran = conversion_run(p, d()["legacy_job_runs"][p["program_name"]], body.converted_source,
                                 [t.model_dump() for t in body.tests])
            if body.stage in ("tests_passing", "ready_for_engineer_review") and not ran["all_passed"]:
                raise HTTPException(422, "The stage %s says the tests pass, and the system's own run says otherwise: %s "
                                         "Nothing was saved." % (body.stage, ran["sentence"]))
            payload["test_run"] = {"sentence": ran["sentence"], "counts": ran["counts"], "all_passed": ran["all_passed"],
                                   "refused": ran["refused"], "functions": ran["functions"],
                                   "cases": [{"id": x.get("test") or x.get("record"), "status": x["status"]}
                                             for x in ran["tests"] + ran["records"]]}
        v = st.add_draft(p, "conversions", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "program": p["program_name"], "draft": v}

    return app
