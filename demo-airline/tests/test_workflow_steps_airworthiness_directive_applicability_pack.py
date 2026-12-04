"""The workflow of Airworthiness Directive Applicability Pack: its code steps, held to this company at company date
2026-11-30, with the model step played by the answers below.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which copies from the
directive's sentences the part numbers, the serial ranges and the modifications it names. These tests give it the right
answer for each directive, and wrong answers that code must refuse.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "airworthiness-directive-applicability-pack"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Airworthiness Directive Applicability Pack is not next to this copy of the company",
                allow_module_level=True)

CASES = ("DIR-0603", "DIR-0604")
S0603 = ("This directive applies to main landing gear side brace actuators with part number 32-3110 and serial numbers "
         "2100 through 2199 inclusive, installed on any aircraft.")
X0603 = "It does not apply to an actuator on which modification MOD-32-77 has been embodied."
S0604 = "This directive applies to air cycle machines with part number 21-3140 and serial numbers 500 to 549, both included."
ANSWERS = {
    "DIR-0603": {"directive_id": "DIR-0603",
                 "applicability": [{"sentence": S0603, "part_number": "32-3110", "first_serial": "2100", "last_serial": "2199"}],
                 "exclusions": [{"sentence": X0603, "modification": "MOD-32-77"}]},
    "DIR-0604": {"directive_id": "DIR-0604",
                 "applicability": [{"sentence": S0604, "part_number": "21-3140", "first_serial": "500", "last_serial": "549"}],
                 "exclusions": []},
}


def message(value: str) -> str:
    return "Prepare the applicability pack for %s." % value


def case_path(value: str) -> str:
    return "/engineering/directives/%s/applicability-inputs" % value


def drafts_path(value: str) -> str:
    return "/engineering/directives/%s/applicability-packs" % value


def ad_run(client, sent: str, answer=None):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md, the model step played by answer."""
    s = step(AGENT)
    asked = s.find_directive(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    s.question(case)
    answer = ANSWERS[asked] if answer is None else answer
    args = json.loads(json.dumps(s.save_body(case, answer)))
    saved = save(client, drafts_path(args["directive_id"]), args, "directive_id")
    return case, args, saved, s.render_reply(case, answer, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_ad_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = ad_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["directive_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_ad_the_reply_has_its_shape_and_prints_the_directives_sentences_whole(client, value):
    case, args, saved, reply = ad_run(client, message(value))
    table = rows_of(reply)
    assert len(table) == len(args["rows"]) and all(len(r) == 5 and not r[1].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(table) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]
    for a in ANSWERS[value]["applicability"] + ANSWERS[value]["exclusions"]:
        assert '"%s"' % a["sentence"] in reply


def test_ad_each_installed_part_is_marked_from_its_serial_and_modifications(client):
    case, args, saved, reply = ad_run(client, message("DIR-0603"))
    marks = {r["item"].split(" main")[0]: r["mark"] for r in args["rows"]}
    assert marks == {"ACF-301 left": "does not apply", "ACF-301 right": "applies", "ACF-302 left": "applies",
                     "ACF-302 right": "does not apply", "ACF-303 left": "applies", "ACF-303 right": "cannot tell",
                     "ACF-304 left": "does not apply", "ACF-304 right": "cannot tell"}
    assert "Draft engineering order: carry out DIR-0603 on ACF-301 right (s/n 2100); ACF-302 left (s/n 2150); ACF-303 left (s/n 2199), by 18 Feb 2027." in reply
    assert all(not r["item"].startswith("ACF-305") for r in args["rows"])


def test_ad_a_directive_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("DIR-0699"))
    assert step(AGENT).find_directive(message("DIR-0699")) == "DIR-0699"
    answer = client.get(case_path("DIR-0699"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()
    assert client.get(case_path("DIR-0601"), headers=H).status_code == 404


@pytest.mark.parametrize("sent", ["DIR-0603", message("DIR-0603"), "directive_id: DIR-0603", "directive_id DIR-0603",
                                  '{"directive_id": "DIR-0603"}', "Prepare the applicability pack for dir-0603.",
                                  "Prepare the applicability pack for DIR-0603.\ndirective_id: DIR-0603"])
def test_ad_the_directive_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_directive(sent) == "DIR-0603"


@pytest.mark.parametrize("sent, fault", [("Prepare the applicability pack.", "names no directive"),
                                         ("Prepare the packs for DIR-0603 and DIR-0604.", "must name one directive")])
def test_ad_a_message_without_one_directive_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_directive, sent)


def test_ad_another_directive_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("DIR-0603")), "DIR-0604")
    assert "The message names DIR-0604 and the read is of DIR-0603." in said


def test_ad_the_question_holds_the_sentences_and_a_text_too_long_stops(client):
    s = step(AGENT)
    case = read(client, case_path("DIR-0603"))
    asked = s.question(case)
    assert asked["directive_id"] == "DIR-0603" and S0603 in asked["sentences"] and X0603 in asked["sentences"]
    assert "installed_parts" not in json.dumps(asked)
    long = json.loads(json.dumps(case))
    long["added_by_the_system"]["sentences"].append("Word " * 7000 + ".")
    assert "more than the 30000 one model step reads" in stopped(s.question, long)


def _changed(change, value="DIR-0603"):
    answer = json.loads(json.dumps(ANSWERS[value]))
    change(answer)
    return answer


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(directive_id="DIR-0604"), "it is about DIR-0604, not DIR-0603"),
    (lambda a: a["applicability"][0].update(sentence="This directive applies to every actuator."), "is not one of the directive's"),
    (lambda a: a["applicability"][0].update(part_number="32-3111"), 'the part number "32-3111" is not one written in sentence 3'),
    (lambda a: a["applicability"][0].update(last_serial="2299"), "are not both written in sentence 3"),
    (lambda a: a["applicability"][0].update(first_serial="2199", last_serial="2100"), "the first serial 2199 is higher than the last 2100"),
    (lambda a: a["applicability"][0].update(first_serial="", last_serial="2199"), "are not both written in sentence 3"),
    (lambda a: a.update(exclusions=[]), "sentence 4 names MOD-32-77, and no exclusion is given from it"),
    (lambda a: a["exclusions"][0].update(modification="MOD-32-12"), 'the modification "MOD-32-12" is not one written in sentence 4'),
    (lambda a: a.update(applicability=[]), "it gives no applicability statement"),
])
def test_ad_a_wrong_answer_of_the_model_is_refused_and_nothing_is_saved(client, change, fault):
    s = step(AGENT)
    case = read(client, case_path("DIR-0603"))
    said = stopped(s.save_body, case, _changed(change))
    assert "The model's answer was not accepted" in said and fault in said and "Nothing was saved." in said


def test_ad_an_answer_that_misses_a_sentence_naming_a_fleet_part_is_refused(client):
    s = step(AGENT)
    case = read(client, case_path("DIR-0604"))
    other = _changed(lambda a: a.update(applicability=[{"sentence": "Wear of the turbine bearing has been found on several units.",
                                                        "part_number": "21-3140", "first_serial": "", "last_serial": ""}]),
                     "DIR-0604")
    said = stopped(s.save_body, case, other)
    assert "sentence 3 names part 21-3140, which the fleet carries" in said


@pytest.mark.parametrize("shape", ["text", "text in a field", "end marks dropped"])
def test_ad_a_right_answer_is_taken_in_each_shape_the_model_step_gives(client, shape):
    s = step(AGENT)
    case = read(client, case_path("DIR-0603"))
    right = s.save_body(case, ANSWERS["DIR-0603"])
    if shape == "text":
        answer = json.dumps(ANSWERS["DIR-0603"])
    elif shape == "text in a field":
        answer = {"text": json.dumps(ANSWERS["DIR-0603"])}
    else:
        answer = _changed(lambda a: [x.update(sentence=x["sentence"].rstrip(".")) for x in a["applicability"] + a["exclusions"]])
    assert s.save_body(case, answer) == right


def test_ad_an_answer_that_is_not_json_is_refused(client):
    s = step(AGENT)
    said = stopped(s.save_body, read(client, case_path("DIR-0603")), "The directive applies to four actuators.")
    assert "it is not one JSON object" in said


def test_ad_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = ad_run(client, message("DIR-0603"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the engineer, an engineering order to raise"
    assert "does not hold the pack that was built" in stopped(s.render_reply, case, ANSWERS["DIR-0603"], changed)
    assert "did not say that the applicability pack of DIR-0603 was saved" in stopped(
        s.render_reply, case, ANSWERS["DIR-0603"], {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("DIR-0603"), '{"directive_id": "DIR-0604"} DIR-0604'])
def test_ad_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_directive(sent)
    case = read(client, case_path(found))
    asked = json.loads(run(pasted(files["2"], sent, {"get_directive_applicability_inputs": case, "find_the_directive": found}, as_json)))
    assert asked == s.question(s.checked_read(case, found))
    values = {"get_directive_applicability_inputs": case, "find_the_directive": found, "read_the_applicability": ANSWERS[found]}
    args = json.loads(run(pasted(files["3"], sent, values, as_json)))
    assert args == s.save_body(s.checked_read(case, found), ANSWERS[found])
    saved = save(client, drafts_path(args["directive_id"]), args, "directive_id")
    reply = run(pasted(files["4"], sent, dict(values, save_directive_applicability_pack=saved), as_json))
    assert reply == s.render_reply(case, ANSWERS[found], saved)
