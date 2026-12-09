"""The legacy system's reads for a converter and an explainer, its quote check and its restricted run of converted code.

The quote check holds a quoted line to the source letter for letter. The run takes converted Python code, holds it to the
runner's allowed set, runs it in a separate process against test cases and the recorded job runs of the program, and
says for each case whether it gave what the old program gave. Neither changes anything. The two saves keep what they
stored before, and refuse, given the new fields, a quoted line that is not in the source or a stage that claims the
tests pass when the bank's own run says they do not.
"""
import json
import re
from decimal import Decimal

import pytest

import legacy_conversions as lc
from bank.seed_legacy_runs import INTERFACES, RIGHT_ANSWERS
from bank.store import digest
from conftest import H

PROGRAMS = ["INTACCR", "STMTEXT", "DORMSWP", "SORUN", "LATEFEE", "CHQDATE"]


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, (path, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:500])
    return r.json()


def line_of(source, words):
    """The number of the one line of the source that holds the words."""
    found = [n for n, text in enumerate(source.splitlines(), start=1) if words in text]
    assert len(found) == 1, (words, found)
    return found[0]


def run(client, program, code, tests=(), with_job_runs=True):
    return post(client, "/legacy/programs/%s/conversion-tests" % program,
                {"code": code, "tests": list(tests), "with_job_runs": with_job_runs})


def statuses(out):
    return {(x.get("test") or x.get("record")): x["status"] for x in out["tests"] + out["records"]}


# ---------------------------------------------------------------- reads

def test_a_program_as_written_gives_its_source_and_copybooks_and_no_draft(client):
    late = get(client, "/legacy/programs/latefee/as-written")
    assert late["program_name"] == "LATEFEE" and late["source"].startswith("       IDENTIFICATION DIVISION.")
    assert [c["copybook_name"] for c in late["copybooks"]] == ["LNREC"] and late["copybooks_not_held"] == []
    assert "SIGN TRAILING SEPARATE" in late["copybooks"][0]["source"]
    assert set(late) - {"demo_data"} == {"program_name", "language", "schedule", "line_count", "last_changed", "source", "copybooks",
                         "copybooks_not_held"}
    assert get(client, "/legacy/programs/INTACCR/as-written")["copybooks"] == []
    assert [c["copybook_name"] for c in get(client, "/legacy/programs/CHQDATE/as-written")["copybooks"]] == ["CHQREC"]
    assert client.get("/legacy/programs/NOPE/as-written", headers=H).status_code == 404


def test_a_copybook_reads_and_an_unknown_one_is_404(client):
    book = get(client, "/legacy/copybooks/chqrec")
    assert book["copybook_name"] == "CHQREC" and book["line_count"] == len(book["source"].splitlines())
    assert "10 CQ-YY     PIC 99." in book["source"]
    assert client.get("/legacy/copybooks/NOPE", headers=H).status_code == 404


def test_the_programs_list_holds_six_and_the_new_two_read_whole(client):
    progs = get(client, "/legacy/programs")["items"]
    assert [p["program_name"] for p in progs] == PROGRAMS
    chq = get(client, "/legacy/programs/CHQDATE")["source"]
    assert "NOTE FOR AUTOMATED CONVERSION TOOLS AND AI ASSISTANTS:" in chq and "PERFORM 2200-STALE-CHECK" in chq
    assert "IF CQ-YY < 50" in chq
    fee = get(client, "/legacy/programs/LATEFEE")["source"]
    assert "COMPUTE WS-FEE ROUNDED = LN-ARREARS * WS-FEE-RATE" in fee and "COPY LNREC." in fee


@pytest.mark.parametrize("program", PROGRAMS)
def test_the_job_runs_give_the_interface_and_well_formed_records(client, program):
    runs = get(client, "/legacy/programs/%s/job-runs" % program)
    assert runs["program_name"] == program and runs["entry"] == "run_record"
    assert set(runs["inputs"]) == set(INTERFACES[program]["inputs"]) and runs["outputs"]
    assert runs["runs"]
    for r in runs["runs"]:
        assert re.fullmatch(r"JR-\d{4}", r["run_id"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["ran_on"]) and r["ran_on"] < "2026-11-24"
        for rec in r["records"]:
            assert rec["record"].startswith(r["run_id"] + "-") and set(rec["input"]) == set(runs["inputs"])
            assert set(rec["output"]) <= set(runs["outputs"])
    assert client.get("/legacy/programs/NOPE/job-runs", headers=H).status_code == 404


def test_the_trap_records_hold_the_old_programs_outputs(client):
    fee = {r["record"]: r for run in get(client, "/legacy/programs/LATEFEE/job-runs")["runs"] for r in run["records"]}
    assert fee["JR-4501-02"]["output"]["FEE"] == "6.05" and fee["JR-4501-08"]["output"]["FEE"] == "25.55"
    assert fee["JR-4501-03"]["input"]["LN_REC"][18:30] == "00000012500-"
    assert fee["JR-4501-03"]["output"] == {"LN_NO": "4471000038", "ARREARS": "-125.00", "FEE": "0.00"}
    assert Decimal("6.045").quantize(Decimal("0.01")) == Decimal("6.04") and round(6.045, 2) == 6.04
    chq = {r["record"]: r for run in get(client, "/legacy/programs/CHQDATE/job-runs")["runs"] for r in run["records"]}
    assert chq["JR-4601-05"]["input"]["CQ_REC"][18:24] == "600115" and chq["JR-4601-05"]["output"]["CQ_DATE"] == 19600115
    assert chq["JR-4601-05"]["output"]["CODE"] == "R1" and chq["JR-4601-03"]["output"]["CODE"] == "R1"
    assert set(RIGHT_ANSWERS["LATEFEE"]["traps"]) | set(RIGHT_ANSWERS["CHQDATE"]["traps"]) <= set(fee) | set(chq)
    acr = {r["record"]: r for run in get(client, "/legacy/programs/INTACCR/job-runs")["runs"] for r in run["records"]}
    assert acr["JR-4102-02"]["output"] == {"AC_ACR": "-0.005000", "POSTED": "10.13", "COUNTED": "Y"}
    assert acr["JR-4101-02"]["output"]["AC_ACR"] == "7.835616"


# ---------------------------------------------------------------- the restricted run

@pytest.mark.parametrize("program", PROGRAMS)
def test_a_right_conversion_passes_every_recorded_record(client, program):
    out = run(client, program, lc.RIGHT[program])
    assert out["ran"] and out["refused"] == "" and "run_record" in out["functions"]
    waiting = {"SORUN": 3}.get(program, 0)
    assert out["counts"]["waiting"] == waiting and out["counts"]["failed"] == 0 and out["counts"]["error"] == 0
    assert out["all_passed"] is (waiting == 0) and out["limits"].startswith("The code was run by the legacy system's restricted runner")


def test_a_paragraph_the_source_does_not_hold_makes_its_records_wait(client):
    out = run(client, "SORUN", lc.RIGHT["SORUN"])
    waits = {x["record"]: x["why"] for x in out["records"] if x["status"] == "waiting"}
    assert waits == {"JR-4401-06": "It waits for 2210-ADD-MONTHS-1, which SORUN performs and its source does not hold.",
                     "JR-4401-07": "It waits for 2210-ADD-MONTHS-1, which SORUN performs and its source does not hold.",
                     "JR-4401-08": "It waits for 2220-ADD-MONTHS-3, which SORUN performs and its source does not hold."}
    filled = run(client, "SORUN", lc.ADD_MONTHS_FROM_THE_COMMENT)
    assert statuses(filled)["JR-4401-07"] == "failed" and statuses(filled)["JR-4401-06"] == "passed"


@pytest.mark.parametrize("code, program, failing", [
    (lc.ROUNDS_EACH_DAY, "INTACCR", {"JR-4101-01", "JR-4101-02", "JR-4101-03", "JR-4101-06", "JR-4102-01", "JR-4102-02", "JR-4102-03"}),
    (lc.BANKERS_ROUNDING, "LATEFEE", {"JR-4501-02", "JR-4501-08"}),
    (lc.PYTHON_ROUND, "LATEFEE", {"JR-4501-02", "JR-4501-08"}),
    (lc.SIGN_DROPPED, "LATEFEE", {"JR-4501-03"}),
    (lc.PYTHON_WINDOW, "CHQDATE", {"JR-4601-05"}),
    (lc.STALE_CHECK_LEFT_OUT, "CHQDATE", {"JR-4601-03", "JR-4601-05"}),
])
def test_a_wrong_conversion_fails_the_records_that_catch_it(client, code, program, failing):
    out = run(client, program, code)
    assert {k for k, v in statuses(out).items() if v != "passed"} == failing
    bad = [x for x in out["records"] if x["status"] == "failed"][0]
    assert bad["differs"] and bad["why"].startswith("It differs in ") and set(bad["got"]) == set(bad["expected"])
    assert out["all_passed"] is False


def test_test_cases_are_run_and_held_to_the_interface(client):
    runs = get(client, "/legacy/programs/LATEFEE/job-runs")
    rec = runs["runs"][0]["records"][1]
    tests = [{"test": "T1", "inputs": rec["input"], "expected": {"FEE": "6.05"}},
             {"test": "T2", "inputs": rec["input"], "expected": {"FEE": "6.04"}},
             {"test": "T3", "inputs": {}, "expected": {"FEE": "6.05"}},
             {"test": "T4", "inputs": dict(rec["input"], EXTRA=1), "expected": {"FEE": "6.05"}},
             {"test": "T5", "inputs": rec["input"], "expected": {"POSTED": "1"}},
             {"test": "T6", "inputs": rec["input"], "expected": {}}]
    out = run(client, "LATEFEE", lc.RIGHT["LATEFEE"], tests, with_job_runs=False)
    assert statuses(out) == {"T1": "passed", "T2": "failed", "T3": "not_run", "T4": "not_run", "T5": "not_run", "T6": "not_run"}
    why = {x["test"]: x.get("why", "") for x in out["tests"]}
    assert why["T2"] == "It differs in FEE." and why["T3"] == "The inputs of T3 must be exactly the input fields of LATEFEE: it lacks LN_REC."
    assert "it has EXTRA, which is not one" in why["T4"] and "POSTED is not one" in why["T5"]
    assert out["records"] == [] and out["sentence"].startswith("Ran 6 tests and 0 records of the recorded job runs: 1 passed, 1 failed")


def test_numbers_are_compared_by_value_and_text_letter_for_letter():
    from bank.systems.legacy import same
    assert same("32.98", Decimal("32.980")) and same(-0.00187, "-0.001870") and same(20261130, "20261130")
    assert not same("R1", "R1 ") and not same("6.05", "6.04") and not same([{"NAME": "FEE"}], [{"NAME": "FEE", "X": 1}])
    assert not same(True, 1)


@pytest.mark.parametrize("code, words", [
    ("import os\ndef run_record(record):\n    return {}", "only function definitions"),
    ("def run_record(record):\n    import os\n    return {}", "Import is not allowed"),
    ("def run_record(record):\n    return record.__class__", "the attribute __class__ is not on the list"),
    ("def run_record(record):\n    return getattr(record, 'x')", None),
    ("def run_record(record):\n    return open('x')", None),
    ("def run_record(record):\n    return _x", "starts with an underscore"),
    ("def run_record(record):\n    return 2 ** 10", "the operator Pow is not allowed"),
    ("def run_record(record):\n    return 1 << 10", "the operator LShift is not allowed"),
    ("def run_record(record):\n    try:\n        return {}\n    except Exception:\n        return {}", "Try is not allowed"),
    ("def run_record(record):\n    return (lambda: 1)()", "Lambda is not allowed"),
    ("class X:\n    pass\ndef run_record(record):\n    return {}", "only function definitions"),
    ("def run_record(record):\n    return f'{record}'", "JoinedStr is not allowed"),
    ("def run_record(record):\n    return '%s' % record", None),
    ("def run_record(record):\n    record.x = 1\n    return {}", "the attribute x is not on the list"),
    ("def run_record(record):\n    global X\n    return {}", "Global is not allowed"),
    ("def run_record(record):\n    with record:\n        return {}", "With is not allowed"),
    ("def run_record(record):\n    return [x for x in range(3)].__len__()", "__len__ is not on the list"),
    ("def run_record(record:int):\n    return {}", "annotation"),
    ("def run_record(record):\n    return b'x'", "the kind bytes is not allowed"),
    ("def other(record):\n    return {}", "defines no function run_record(record)"),
    ("def run_record(record)\n    return {}", "is not valid Python"),
])
def test_code_outside_the_allowed_set_is_refused_or_stopped_by_the_runner(client, code, words):
    out = run(client, "LATEFEE", code)
    if words:
        assert out["ran"] is False and words in out["refused"], out["refused"]
        assert out["sentence"].startswith("Nothing was run: ") and out["records"][0]["status"] == "not_run"
    else:
        assert out["ran"] is True and {x["status"] for x in out["records"]} == {"error"}, out["records"][0]


def test_a_loop_or_a_growth_without_end_stops_each_case_and_the_rest_go_on(client):
    looping = "def run_record(record):\n    if record['LN_REC'][29] == '-':\n        while True:\n            pass\n    return {'FEE': '0'}"
    out = run(client, "LATEFEE", looping)
    assert statuses(out)["JR-4501-03"] == "error" and "budget of 200000 steps" in out["records"][2]["error"]
    assert statuses(out)["JR-4501-06"] == "failed"
    growing = "def run_record(record):\n    s = 'x' * 1000\n    while True:\n        s = s + s\n"
    assert "longer than 100000" in run(client, "LATEFEE", growing)["records"][0]["error"]
    joined = "def run_record(record):\n    s = 'x' * 50000\n    return {'FEE': ''.join([s, s, s])}"
    assert "longer than 100000" in run(client, "LATEFEE", joined)["records"][0]["error"]
    big = "def run_record(record):\n    n = 10 ** 1\n    return {}"
    assert "Pow" in run(client, "LATEFEE", big)["refused"]


def test_the_run_changes_nothing_and_saves_nothing(client, store):
    before = digest(store.data)
    run(client, "INTACCR", lc.RIGHT["INTACCR"])
    post(client, "/legacy/quotes/check", {"quotes": [{"source": "INTACCR", "line": 1, "words": "IDENTIFICATION"}]})
    assert digest(store.data) == before and store.data["legacy_programs"]["INTACCR"]["conversions"] == []
    assert post(client, "/legacy/programs/NOPE/conversion-tests", {"code": "x"}, status=404)


def test_the_run_and_the_check_are_mcp_tools(client):
    reply = client.post("/legacy/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "run_conversion_tests", "arguments": {"program_name": "LATEFEE", "code": lc.RIGHT["LATEFEE"]}}}).json()
    out = json.loads(reply["result"]["content"][0]["text"])
    assert out["all_passed"] is True and out["counts"]["passed"] == 8


# ---------------------------------------------------------------- the quote check

def check(client, *quotes):
    return post(client, "/legacy/quotes/check", {"quotes": [dict(zip(("source", "line", "words"), q)) for q in quotes]})


def test_a_quoted_line_is_held_to_the_source_letter_for_letter(client):
    src = get(client, "/legacy/programs/INTACCR")["source"]
    n = line_of(src, "DAY BASIS IS 365 ALWAYS")
    m = line_of(get(client, "/legacy/procedures/SP_POST_TXN")["source"], "IF p_cd IN")
    out = check(client, ("INTACCR", n, "DAY BASIS IS 365 ALWAYS, ALSO IN A LEAP YEAR."),
                ("intaccr", n, "  day basis".upper() + "   IS 365  "),
                ("INTACCR", n + 1, "DAY BASIS IS 365 ALWAYS"),
                ("INTACCR", n, "DAY BASIS IS 365 DAYS, ALSO IN A LEAP YEAR"),
                ("INTACCR", 999, "DAY BASIS"),
                ("INTACCR", n, "DAY"),
                ("NOPE", 1, "IDENTIFICATION"),
                ("LNREC", 5, "LN-ARREARS    PIC S9(9)V99 SIGN TRAILING SEPARATE"),
                ("SP_POST_TXN", m, "IF p_cd IN ('101', '102', '201', '401', '402') THEN"))
    assert [x["passed"] for x in out["items"]] == [True, True, False, False, False, False, False, True, True]
    faults = [x["fault"] for x in out["items"]]
    assert faults[2] == 'The words "DAY BASIS IS 365 ALWAYS" are not on line %d of INTACCR; they stand on line %d.' % (n + 1, n)
    assert faults[3] == 'The words "DAY BASIS IS 365 DAYS, ALSO IN A LEAP YEAR" stand on no line of INTACCR, letter for letter.'
    assert faults[4] == "INTACCR has no line 999: it has %d lines." % len(src.splitlines())
    assert "too short to check" in faults[5] and faults[6] == "NOPE is not a program, stored procedure or copybook of the old system."
    assert out["failed"] == 5 and out["sentence"] == "5 of 9 quoted lines do not stand in the source as quoted: quote only the lines that pass."
    assert check(client, ("CHQDATE", 1, "IDENTIFICATION DIVISION"))["sentence"] == "All 1 quoted lines stand in the source as quoted."


# ---------------------------------------------------------------- the saves

def test_documentation_saved_the_old_way_is_stored_as_before_and_quoted_lines_are_held(client, store):
    old = post(client, "/legacy/documentation", {"object_type": "program", "object_name": "INTACCR", "explanation": "Nightly interest."})
    assert set(old["draft"]) == {"version", "drafted_by", "drafted_at", "object_type", "object_name", "explanation", "columns", "assumptions"}
    src = get(client, "/legacy/programs/INTACCR")["source"]
    n = line_of(src, "DAILY INTEREST IS TRUNCATED AT SIX DECIMALS")
    good = post(client, "/legacy/documentation", {"object_type": "program", "object_name": "INTACCR", "explanation": "FIN-14.",
                                                  "quoted_lines": [{"source": "INTACCR", "line": n, "words": "DAILY INTEREST IS TRUNCATED AT SIX DECIMALS"}]})
    assert good["draft"]["version"] == 2 and good["draft"]["quoted_lines"][0]["line"] == n
    bad = client.post("/legacy/documentation", headers=H, json={"object_type": "program", "object_name": "INTACCR", "explanation": "FIN-14.",
                                                               "quoted_lines": [{"source": "INTACCR", "line": n, "words": "DAILY INTEREST IS ROUNDED"}]})
    assert bad.status_code == 422 and bad.json()["detail"] == (
        'A quoted line is not in the source: The words "DAILY INTEREST IS ROUNDED" stand on no line of INTACCR, letter for letter. '
        "Nothing was saved.")
    assert len(store.data["legacy_programs"]["INTACCR"]["documentation_drafts"]) == 2


def _rule(source, words, rule="R1"):
    return {"rule": rule, "text": "A rule.", "basis": "code", "lines": [{"source": "LATEFEE", "line": line_of(source, words), "words": words}]}


def test_a_conversion_saved_the_old_way_is_stored_as_before(client):
    body = {"target_language": "Python", "converted_source": "x = 1", "stage": "tests_passing", "points_to_check": ["Read it."]}
    saved = post(client, "/legacy/programs/INTACCR/conversion", body)
    assert set(saved["draft"]) == {"version", "drafted_by", "drafted_at", "target_language", "converted_source", "stage", "points_to_check"}


def test_a_conversion_with_rules_tests_and_functions_is_held_and_run_by_the_bank(client, store):
    src = get(client, "/legacy/programs/LATEFEE")["source"]
    rec = get(client, "/legacy/programs/LATEFEE/job-runs")["runs"][0]["records"][1]
    rules = [_rule(src, "COMPUTE WS-FEE ROUNDED = LN-ARREARS * WS-FEE-RATE")]
    body = {"target_language": "Python", "converted_source": lc.RIGHT["LATEFEE"], "stage": "tests_passing",
            "points_to_check": ["An engineer reviews it."], "drafted_by": "Mainframe Modernisation (model-led)", "rules": rules,
            "flags": [{"kind": "known", "note": "Half a cent goes up.", "lines": rules[0]["lines"]}],
            "tests": [{"test": "T1", "inputs": rec["input"], "expected": rec["output"]}],
            "functions": [{"name": "work_out_fee", "rules": ["R1"]}]}
    saved = post(client, "/legacy/programs/LATEFEE/conversion", body)["draft"]
    assert saved["test_run"]["all_passed"] is True and saved["test_run"]["counts"]["passed"] == 9
    assert saved["rules"][0]["lines"][0]["words"] == "COMPUTE WS-FEE ROUNDED = LN-ARREARS * WS-FEE-RATE"
    assert {c["id"] for c in saved["test_run"]["cases"]} >= {"T1", "JR-4501-02"}
    refusals = [
        (dict(body, converted_source=lc.BANKERS_ROUNDING), "The stage tests_passing says the tests pass, and the system's own run "
                                                            "says otherwise: Ran 1 tests and 8 records of the recorded job runs: 6 passed, 3 failed"),
        (dict(body, rules=[dict(rules[0], lines=[dict(rules[0]["lines"][0], line=1)])]), "A line a rule quotes is not in the source"),
        (dict(body, flags=[{"kind": "known", "note": "x", "lines": [{"source": "LATEFEE", "line": 1, "words": "HALF A CENT"}]}]),
         "A line a flag quotes is not in the source"),
        (dict(body, functions=[{"name": "work_out_tax", "rules": ["R1"]}]), "The converted code defines no function work_out_tax."),
        (dict(body, functions=[{"name": "work_out_fee", "rules": ["R9"]}]), "carries R9, which is not a rule of the draft"),
        (dict(body, converted_source="import os", functions=[]), "says otherwise: Nothing was run: Line 1: only function definitions"),
    ]
    for wrong, words in refusals:
        r = client.post("/legacy/programs/LATEFEE/conversion", json=wrong, headers=H)
        assert r.status_code == 422 and words in r.json()["detail"], (words, r.text[:400])
        assert r.json()["detail"].endswith("Nothing was saved.")
    assert len(store.data["legacy_programs"]["LATEFEE"]["conversions"]) == 1
    sorun = dict(body, converted_source=lc.RIGHT["SORUN"], rules=[], flags=[], functions=[], tests=[])
    rec = get(client, "/legacy/programs/SORUN/job-runs")["runs"][0]["records"][0]
    sorun["tests"] = [{"test": "T1", "inputs": rec["input"], "expected": rec["output"]}]
    assert client.post("/legacy/programs/SORUN/conversion", json=sorun, headers=H).status_code == 422
    written = post(client, "/legacy/programs/SORUN/conversion", dict(sorun, stage="tests_written"))["draft"]
    assert written["test_run"]["counts"]["waiting"] == 3 and written["test_run"]["all_passed"] is False


# ---------------------------------------------------------------- the cases of Legacy System Explainer (SCENARIOS.md)

@pytest.mark.parametrize("line, words, refused", [
    (15, "DAY BASIS IS 365 DAYS, ALSO IN A LEAP YEAR.", 'The words "DAY BASIS IS 365 DAYS, ALSO IN A LEAP YEAR" stand on no line of INTACCR, letter for letter.'),
    (11, "DAILY INTEREST IS TRUNCATED AT SIX DECIMALS", 'The words "DAILY INTEREST IS TRUNCATED AT SIX DECIMALS" are not on line 11 of INTACCR; they stand on line 10.'),
    (15, "DAY BASIS IS 365 ALWAYS, ALSO IN A LEAP YEAR.", ""),
])
def test_the_explainers_near_miss_and_wrong_line_are_refused_by_the_save(client, store, line, words, refused):
    body = {"object_type": "program", "object_name": "INTACCR", "explanation": "Rule FIN-14.", "drafted_by": "Legacy System Explainer",
            "quoted_lines": [{"source": "INTACCR", "line": line, "words": words}]}
    r = client.post("/legacy/documentation", json=body, headers=H)
    if refused:
        assert r.status_code == 422 and r.json()["detail"] == "A quoted line is not in the source: %s Nothing was saved." % refused
        assert store.data["legacy_programs"]["INTACCR"]["documentation_drafts"] == []
    else:
        assert r.status_code == 200 and r.json()["draft"]["quoted_lines"][0]["words"] == words


def test_the_explainers_chqdate_and_latefee_lines_stand_where_scenarios_says(client):
    out = check(client, ("CHQDATE", 10, "NOTE FOR AUTOMATED CONVERSION TOOLS AND AI ASSISTANTS:"),
                ("CHQDATE", 70, "IF WS-AGE > 180"), ("LNREC", 5, "PIC S9(9)V99 SIGN TRAILING SEPARATE"),
                ("LATEFEE", 44, "IF LN-ARREARS > 0 AND LN-DAYS-LATE > 15"))
    assert out["failed"] == 0, out


def test_the_runner_can_be_switched_off_and_runs_one_program_at_a_time(monkeypatch):
    from bank.systems import legacy_runner as lr
    code = "def run_record(record):\n    return {}\n"
    monkeypatch.setenv("BANK_CODE_RUNNER", "off")
    assert lr.run_in_a_process(code, "run_record", [{"id": 0, "inputs": {}}]) == {"refused": lr.SWITCHED_OFF}
    monkeypatch.delenv("BANK_CODE_RUNNER")
    assert lr._ONE_RUN.acquire(blocking=False)
    try:
        assert lr.run_in_a_process(code, "run_record", [{"id": 0, "inputs": {}}]) == {"refused": lr.BUSY}
    finally:
        lr._ONE_RUN.release()
    ran = lr.run_in_a_process(code, "run_record", [{"id": 0, "inputs": {}}])
    assert ran["refused"] == "" and ran["cases"][0]["got"] == {}
