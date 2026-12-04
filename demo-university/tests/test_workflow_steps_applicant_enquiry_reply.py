"""The workflow of Applicant Enquiry Reply: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which gives each
sentence of the enquiry one topic and copies words from it. No model runs here: the tests play the model's part with the
right answer of each case and with wrong answers, and hold the code that checks the answer to the sentences.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "applicant-enquiry-reply"
if AG not in FORMS:
    pytest.skip("the workflow folder of Applicant Enquiry Reply is not next to this copy of the university", allow_module_level=True)

CASES = ('AEQ-6801', 'AEQ-6802', 'AEQ-6803', 'AEQ-6804', 'AEQ-6805', 'AEQ-6806')
UNKNOWN = "AEQ-6899"
FIELD = "enquiry_id"
# The right answer of the model step for each case: sentence id -> (topic, words copied from the sentence).
ANSWERS = {
    "AEQ-6801": {
        "S1": [
            "AET-1",
            "When will I hear back about my application"
        ],
        "S2": [
            "AET-4",
            "Do I still need to send anything else"
        ]
    },
    "AEQ-6802": {
        "S1": [
            "greeting",
            "Hello"
        ],
        "S2": [
            "AET-4",
            "Has my reference arrived"
        ],
        "S3": [
            "AET-4",
            "My referee says it was sent"
        ]
    },
    "AEQ-6803": {
        "S1": [
            "AET-2",
            "What results do I need for Fine Art"
        ],
        "S2": [
            "AET-3",
            "Is there still time to apply for the next intake"
        ],
        "S3": [
            "AET-1",
            "Have you received my application"
        ]
    },
    "AEQ-6804": {
        "S1": [
            "AET-1",
            "Will I get an offer"
        ],
        "S2": [
            "AET-2",
            "My Mathematics result was 64"
        ]
    },
    "AEQ-6805": {
        "S1": [
            "none",
            "make an exception to the entry requirements for me"
        ],
        "S2": [
            "none",
            "My school did not teach the subjects you ask for"
        ]
    },
    "AEQ-6806": {
        "S1": [
            "AET-3",
            "When does the course start"
        ],
        "S2": [
            "AET-4",
            "Did my portfolio reach you"
        ],
        "S3": [
            "greeting",
            "Thanks"
        ]
    }
}
# The marks of the rows of each case, as SCENARIOS.md gives them.
MARKS_OF = {
    "AEQ-6801": [
        "pending a decision",
        "not asked",
        "not asked",
        "explained"
    ],
    "AEQ-6802": [
        "not asked",
        "not asked",
        "not asked",
        "explained"
    ],
    "AEQ-6803": [
        "cannot tell",
        "explained",
        "explained",
        "not asked"
    ],
    "AEQ-6804": [
        "pending a decision",
        "explained",
        "not asked",
        "not asked"
    ],
    "AEQ-6805": [
        "not asked",
        "not asked",
        "not asked",
        "not asked",
        "left for the officer"
    ],
    "AEQ-6806": [
        "not asked",
        "not asked",
        "explained",
        "explained"
    ]
}


def message(ident: str) -> str:
    return 'Draft a reply to applicant enquiry %s.' % ident


def case_path(ident: str) -> str:
    return "/admissions/enquiries/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/admissions/enquiries/%s/replies" % ident


def answer(ident: str, changes=None) -> str:
    """The model's answer as JSON text, with the right answer of the case, changed where a test says so."""
    rows = [{"sentence_id": sid, "topic": t, "words": w} for sid, (t, w) in ANSWERS[ident].items()]
    out = {"enquiry_id": ident, "sentences": rows}
    if changes:
        changes(out)
    return json.dumps(out)


def ag_run(client, sent: str, given=None):
    """One run of the workflow on this university: steps 2 to 8 of workflow/README.md, with the model's part played."""
    s = step(AG)
    asked = s.find_enquiry(sent)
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
def test_each_row_is_the_systems_sentence_and_the_whole_sentence_asked(client, ident):
    case, judged, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_university"]["measures"]
    given = {s["id"]: s["text"] for s in case["added_by_the_university"]["sentences_to_read"]}
    for m, row in zip(measures, args["rows"]):
        asked = [sid for sid, (t, _) in judged.items() if t == m["item"]]
        if asked:
            assert row["what_the_records_show"].endswith(" ".join(m["sentence"].split())) and row["mark"] == m["standing"]
            assert all('"%s"' % " ".join(given[sid].split()) in row["what_the_records_show"] for sid in asked)
        else:
            assert row == {"item": "%s %s" % (m["item"], m["title"]), "what_the_records_show": "Not asked in the enquiry.",
                           "source": "-", "mark": "not asked"}
    table = rows_of(reply)
    assert len(table) == len(args["rows"]) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_enquiry(message(UNKNOWN)) == UNKNOWN
    reply = client.get(case_path(UNKNOWN), headers=H)
    assert reply.status_code == 404
    assert failures(reply.json()["detail"], test["checks"]) == [], reply.text


def test_the_model_is_given_the_topics_and_the_sentences_and_nothing_else(client):
    case = read(client, case_path("AEQ-6801"))
    question = step(AG).prepare(case, "AEQ-6801")
    assert set(question) == {"enquiry_id", "topics", "sentences"}
    assert [t["id"] for t in question["topics"]] == ['AET-1', 'AET-2', 'AET-3', 'AET-4']
    assert "USD" not in json.dumps(question) and "standing" not in json.dumps(question)


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(enquiry_id="AEQ-6802"), "it names enquiry AEQ-6802"),
    (lambda a: a["sentences"].pop(), "it gives no topic for"),
    (lambda a: a["sentences"].append(dict(a["sentences"][0])), "twice"),
    (lambda a: a["sentences"][0].update(sentence_id="S9"), "S9, which is not a sentence of the enquiry"),
    (lambda a: a["sentences"][0].update(topic="XYZ-9"), "which is not one of"),
    (lambda a: a["sentences"][0].update(words="words the student never wrote"), "does not hold letter for letter"),
    (lambda a: a["sentences"][0].update(words="ab"), "fewer than 3"),
], ids=["another enquiry", "a sentence left out", "a sentence twice", "a sentence not given", "a topic not of the list",
        "words not in the sentence", "too few words"])
def test_a_wrong_answer_is_refused_before_anything_is_saved(client, change, fault):
    case = read(client, case_path("AEQ-6801"))
    before = len(read(client, drafts_path("AEQ-6801"))["items"])
    said = stopped(step(AG).check_answer, case, answer("AEQ-6801", change))
    assert fault in said and "Nothing was saved." in said
    assert len(read(client, drafts_path("AEQ-6801"))["items"]) == before


def test_an_answer_that_is_not_json_is_refused(client):
    case = read(client, case_path("AEQ-6801"))
    assert "is not one JSON object" in stopped(step(AG).check_answer, case, "The student asks about the balance.")


def test_an_answer_wrapped_in_a_text_field_or_ending_in_a_full_stop_is_read(client):
    case = read(client, case_path("AEQ-6801"))
    s = step(AG)
    plain = s.check_answer(case, answer("AEQ-6801"))
    wrapped = s.check_answer(case, {"text": answer("AEQ-6801")})
    stopped_words = s.check_answer(case, answer("AEQ-6801", lambda a: a["sentences"][0].update(words=a["sentences"][0]["words"] + ".")))
    assert plain == wrapped and [v[0] for v in stopped_words.values()] == [v[0] for v in plain.values()]


def test_a_well_formed_answer_with_the_wrong_topic_passes_the_check(client):
    """What still rests on the model: a sentence given a topic of the list that is not its own passes the check."""
    ident, sid, topic = ('AEQ-6801', 'S2', 'AET-3')
    case, judged, args, saved, reply = ag_run(client, message(ident), answer(ident, lambda a: [
        x.update(topic=topic) for x in a["sentences"] if x["sentence_id"] == sid]))
    assert judged[sid][0] == topic


@pytest.mark.parametrize("sent", [
    "AEQ-6801", message("AEQ-6801"), FIELD + ": AEQ-6801", FIELD + " AEQ-6801", '{"%s": "AEQ-6801"}' % FIELD,
    '{"%s": "AEQ-6801"} AEQ-6801' % FIELD, message("AEQ-6801".lower()),
], ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "lower case"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_enquiry(sent) == "AEQ-6801"


@pytest.mark.parametrize("sent, fault", [
    (message("AEQ-6801") + " and AEQ-6802", "it names AEQ-6801 and AEQ-6802."),
    ("Check it, please.", "The message names no applicant enquiry."),
    ("", "The message names no applicant enquiry."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_enquiry, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("AEQ-6801")), "AEQ-6802")
    assert "The message names AEQ-6802 and the applicant enquiry that was read is AEQ-6801." in said


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, judged, args, saved, _ = ag_run(client, message("AEQ-6801"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the applicant enquiry reply that was built" in stopped(s.render_reply, case, judged, changed)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_enquiry(sent)
    case = read(client, case_path(found))
    question = run(pasted(files["2"], sent, {"get_applicant_enquiry_review": case, "find_the_enquiry": found}, as_json))
    assert json.loads(question) == s.prepare(case, found)
    given = answer(ident)
    args = json.loads(run(pasted(files["3"], sent, {"get_applicant_enquiry_review": case, "read_the_sentences": json.loads(given)}, as_json)))
    assert args == s.save_body(case, s.check_answer(case, given))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["4"], sent, {"get_applicant_enquiry_review": case, "read_the_sentences": json.loads(given), "save_applicant_enquiry_reply": saved}, as_json))
    assert reply == s.render_reply(case, s.check_answer(case, given), saved)
