"""The workflow of Transcript Grade Entry Check: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which gives each line
of the transcript one field and copies the value it shows. No model runs here: the tests play the model's part with the
right answer of each case and with wrong answers, and hold the code that checks the answer to the lines.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "transcript-grade-entry-check"
if AG not in FORMS:
    pytest.skip("the workflow folder of Transcript Grade Entry Check is not next to this copy of the university", allow_module_level=True)

CASES = ('TGE-6901', 'TGE-6902', 'TGE-6903', 'TGE-6904', 'TGE-6905')
UNKNOWN = "TGE-6999"
FIELD = "upload_id"
# The right answer of the model step for each case: line id -> (field, value copied from the line).
ANSWERS = {
    "TGE-6901": {
        "L1": [
            "none",
            ""
        ],
        "L2": [
            "none",
            ""
        ],
        "L3": [
            "F2",
            "70"
        ],
        "L4": [
            "none",
            ""
        ],
        "L5": [
            "F1",
            "78"
        ]
    },
    "TGE-6902": {
        "L1": [
            "none",
            ""
        ],
        "L2": [
            "none",
            ""
        ],
        "L3": [
            "F1",
            "80"
        ],
        "L4": [
            "F2",
            "46"
        ],
        "L5": [
            "none",
            ""
        ]
    },
    "TGE-6903": {
        "L1": [
            "none",
            ""
        ],
        "L2": [
            "none",
            ""
        ],
        "L3": [
            "F2",
            "7?"
        ],
        "L4": [
            "F1",
            "68"
        ]
    },
    "TGE-6904": {
        "L1": [
            "none",
            ""
        ],
        "L2": [
            "none",
            ""
        ],
        "L3": [
            "none",
            ""
        ],
        "L4": [
            "none",
            ""
        ]
    },
    "TGE-6905": {
        "L1": [
            "none",
            ""
        ],
        "L2": [
            "F1",
            "71"
        ],
        "L3": [
            "none",
            ""
        ]
    }
}
# The marks of the rows of each case, as SCENARIOS.md gives them.
MARKS_OF = {
    "TGE-6901": [
        "matches",
        "matches"
    ],
    "TGE-6902": [
        "matches",
        "differs"
    ],
    "TGE-6903": [
        "matches",
        "cannot be read"
    ],
    "TGE-6904": [
        "not on the transcript"
    ],
    "TGE-6905": [
        "matches"
    ]
}


def message(ident: str) -> str:
    return 'Check the keyed grades of transcript upload %s.' % ident


def case_path(ident: str) -> str:
    return "/admissions/transcripts/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/admissions/transcripts/%s/checks" % ident


def answer(ident: str, changes=None) -> str:
    """The model's answer as JSON text, with the right answer of the case, changed where a test says so."""
    rows = [{"line_id": lid, "field": f, "value": v} for lid, (f, v) in ANSWERS[ident].items()]
    out = {"upload_id": ident, "lines": rows}
    if changes:
        changes(out)
    return json.dumps(out)


def ag_run(client, sent: str, given=None):
    """One run of the workflow on this university: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(AG)
    asked = s.find_upload(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    s.prepare(case, asked)
    judged = s.check_answer(case, given or answer(asked))
    args = json.loads(json.dumps(s.save_body(case, judged)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, judged, args, saved, s.render_reply(case, judged, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, judged, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert [r["mark"] for r in args["rows"]] == MARKS_OF[ident]


@pytest.mark.parametrize("ident", CASES)
def test_each_row_starts_with_the_keyed_value_and_quotes_whole_lines(client, ident):
    case, judged, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_university"]["measures"]
    given = {x["id"]: x["text"] for x in case["added_by_the_university"]["lines_to_read"]}
    assert len(measures) == len(args["rows"])
    for m, row in zip(measures, args["rows"]):
        assert row["item"] == "%s %s" % (m["item"], m["title"]) and row["what_the_records_show"].startswith(m["sentence"])
        read_from = [lid for lid, (f, _) in judged.items() if f == m["item"]]
        assert all('"%s"' % " ".join(given[lid].split()) in row["what_the_records_show"] for lid in read_from)
        if not read_from:
            assert row["mark"] == "not on the transcript"
    table = rows_of(reply)
    assert len(table) == len(args["rows"]) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_upload(message(UNKNOWN)) == UNKNOWN
    reply = client.get(case_path(UNKNOWN), headers=H)
    assert reply.status_code == 404
    assert failures(reply.json()["detail"], test["checks"]) == [], reply.text


def test_the_model_is_given_the_fields_and_the_lines_and_never_a_keyed_grade(client):
    case = read(client, case_path("TGE-6901"))
    question = step(AG).prepare(case, "TGE-6901")
    assert set(question) == {"upload_id", "fields", "lines"}
    text = json.dumps(question)
    assert "keyed" not in text.lower() and "standing" not in text
    for m in case["added_by_the_university"]["measures"]:
        assert m["sentence"] not in text


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(upload_id="TGE-6902"), "it names upload TGE-6902"),
    (lambda a: a["lines"].pop(), "it gives no field for"),
    (lambda a: a["lines"].append(dict(a["lines"][0])), "twice"),
    (lambda a: a["lines"][0].update(line_id="L9"), "L9, which is not a line of the transcript"),
    (lambda a: a["lines"][0].update(field="XYZ-9"), "which is not one of"),
    (lambda a: [x.update(value="99") for x in a["lines"] if x["field"] != "none"], "does not hold letter for letter"),
    (lambda a: [x.update(value="") for x in a["lines"] if x["field"] != "none"], "it gives no value for"),
], ids=["another upload", "a line left out", "a line twice", "a line not given", "a field not of the list",
        "a value not in the line", "no value"])
def test_a_wrong_answer_is_refused_before_anything_is_saved(client, change, fault):
    case = read(client, case_path("TGE-6901"))
    before = len(read(client, drafts_path("TGE-6901"))["items"])
    said = stopped(step(AG).check_answer, case, answer("TGE-6901", change))
    assert fault in said and "Nothing was saved." in said
    assert len(read(client, drafts_path("TGE-6901"))["items"]) == before


def test_an_answer_that_is_not_json_is_refused(client):
    case = read(client, case_path("TGE-6901"))
    assert "is not one JSON object" in stopped(step(AG).check_answer, case, "Every grade matches.")


def test_an_answer_wrapped_in_a_text_field_is_read(client):
    case = read(client, case_path("TGE-6901"))
    s = step(AG)
    assert s.check_answer(case, answer("TGE-6901")) == s.check_answer(case, {"text": answer("TGE-6901")})


def test_two_lines_that_give_different_numbers_cannot_be_read(client):
    case = read(client, case_path("TGE-6901"))
    s = step(AG)
    field = case["added_by_the_university"]["measures"][0]["item"]
    judged = s.check_answer(case, answer("TGE-6901"))
    numbers = [(lid, v) for lid, (f, v) in judged.items() if f != field and v.isdigit()]
    lid, value = numbers[0]
    judged[lid] = (field, value)
    assert s.table_rows(case, judged)[0]["mark"] == "cannot be read"


def test_a_well_formed_answer_with_the_wrong_field_passes_the_check(client):
    """What still rests on the model: a line given a field of the list that is not its own passes the check."""
    ident, lid, field, value = ('TGE-6902', 'L5', 'F2', '71')
    case, judged, args, saved, reply = ag_run(client, message(ident), answer(ident, lambda a: [
        x.update(field=field, value=value) for x in a["lines"] if x["line_id"] == lid]))
    assert judged[lid] == (field, value)


@pytest.mark.parametrize("sent", [
    "TGE-6901", message("TGE-6901"), FIELD + ": TGE-6901", FIELD + " TGE-6901", '{"%s": "TGE-6901"}' % FIELD,
    '{"%s": "TGE-6901"} TGE-6901' % FIELD, message("TGE-6901".lower()),
], ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "lower case"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_upload(sent) == "TGE-6901"


@pytest.mark.parametrize("sent, fault", [
    (message("TGE-6901") + " and TGE-6902", "it names TGE-6901 and TGE-6902."),
    ("Check it, please.", "The message names no transcript upload."),
    ("", "The message names no transcript upload."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_upload, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("TGE-6901")), "TGE-6902")
    assert "The message names TGE-6902 and the transcript upload that was read is TGE-6901." in said


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, judged, args, saved, _ = ag_run(client, message("TGE-6901"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the transcript grade check that was built" in stopped(s.render_reply, case, judged, changed)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_upload(sent)
    case = read(client, case_path(found))
    question = run(pasted(files["2"], sent, {"get_transcript_grade_review": case, "find_the_upload": found}, as_json))
    assert json.loads(question) == s.prepare(case, found)
    given = answer(ident)
    args = json.loads(run(pasted(files["3"], sent, {"get_transcript_grade_review": case, "read_the_lines": json.loads(given)}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["4"], sent, {"get_transcript_grade_review": case, "read_the_lines": json.loads(given), "save_transcript_grade_check": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)
