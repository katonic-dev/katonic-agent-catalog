"""The workflow of Air Cargo Quote Draft: its code steps, held to this company at company date 2026-11-30, with the model
step played by the answers below.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which copies from the
enquiry's sentences what the forwarder asks for. These tests give it the right answer for each enquiry, and wrong
answers that code must refuse.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "air-cargo-quote-draft"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Air Cargo Quote Draft is not next to this copy of the company", allow_module_level=True)

CASES = ("CQE-5301", "CQE-5302", "CQE-5303")


def said(value: str, sentence: str) -> dict:
    return {"value": value, "sentence": sentence}


S1 = "It is 6 pieces, 840 kg in total, each piece 120 x 100 x 80 cm."
R1 = "Please quote from Marlow Reach to Ostravale for 1 Dec 2026."
S2A = "Please quote for 4 pieces of lithium ion batteries packed alone, UN3480, class 9."
S2B = "The total weight is 96 kg and each piece is 50 x 40 x 30 cm."
R2 = "Route: Marlow Reach Airport to Ostravale Airport, on 1 Dec 2026."
S3A = "Hello, we need space for paint in tins, UN1263, class 3."
S3B = "There are 2 pieces, 60 kg in total, each 40 x 30 x 30 cm."
R3 = "From Marlow Reach to Port Ilvane, flying 1 Dec 2026."
ANSWERS = {
    "CQE-5301": {"enquiry_id": "CQE-5301", "pieces": said("6", S1), "total_weight_kg": said("840", S1),
                 "piece_size_cm": {"length": "120", "width": "100", "height": "80", "sentence": S1},
                 "from": said("Marlow Reach", R1), "to": said("Ostravale", R1), "days": [said("1 Dec 2026", R1)],
                 "dangerous_goods": []},
    "CQE-5302": {"enquiry_id": "CQE-5302", "pieces": said("4", S2A), "total_weight_kg": said("96", S2B),
                 "piece_size_cm": {"length": "50", "width": "40", "height": "30", "sentence": S2B},
                 "from": said("Marlow Reach Airport", R2), "to": said("Ostravale Airport", R2),
                 "days": [said("1 Dec 2026", R2)], "dangerous_goods": [{"un_number": "UN3480", "sentence": S2A}]},
    "CQE-5303": {"enquiry_id": "CQE-5303", "pieces": said("2", S3B), "total_weight_kg": said("60", S3B),
                 "piece_size_cm": {"length": "40", "width": "30", "height": "30", "sentence": S3B},
                 "from": said("Marlow Reach", R3), "to": said("Port Ilvane", R3), "days": [said("1 Dec 2026", R3)],
                 "dangerous_goods": [{"un_number": "UN1263", "sentence": S3A}]},
}


def message(value: str) -> str:
    return "Draft a quote for cargo enquiry %s." % value


def case_path(value: str) -> str:
    return "/operations/cargo-enquiries/%s/quote-inputs" % value


def drafts_path(value: str) -> str:
    return "/operations/cargo-enquiries/%s/quote-drafts" % value


def quote_run(client, sent: str, answer=None):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md, the model step played by answer."""
    s = step(AGENT)
    asked = s.find_enquiry(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    s.question(case)
    answer = ANSWERS[asked] if answer is None else answer
    args = json.loads(json.dumps(s.save_body(case, answer)))
    saved = save(client, drafts_path(args["enquiry_id"]), args, "enquiry_id")
    return case, args, saved, s.render_reply(case, answer, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


def _changed(change, value="CQE-5301"):
    answer = json.loads(json.dumps(ANSWERS[value]))
    change(answer)
    return answer


@pytest.mark.parametrize("value", CASES)
def test_quote_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = quote_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["enquiry_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_quote_the_reply_has_its_shape_and_prints_the_enquirys_sentences_whole(client, value):
    case, args, saved, reply = quote_run(client, message(value))
    table = rows_of(reply)
    assert len(table) == len(args["rows"]) and all(len(r) == 5 and not r[1].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(table) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]
    answer = ANSWERS[value]
    for part in [answer[k] for k in ("pieces", "total_weight_kg", "piece_size_cm", "from", "to")] + answer["days"] + answer["dangerous_goods"]:
        assert '"%s"' % part["sentence"] in reply


def test_quote_the_chargeable_weight_is_the_higher_and_every_figure_is_codes(client):
    case, args, saved, reply = quote_run(client, message("CQE-5301"))
    assert ("840 kg actual, 960 kg by volume (120 x 100 x 80 cm, divisor 6000), 960 kg chargeable; freight 960 kg at "
            "USD 3.10 a kg = USD 2,976.00; fuel USD 0.85 a kg = USD 816.00; security USD 0.15 a kg = USD 144.00; total "
            "USD 3,936.00.") in reply
    assert [r["mark"] for r in args["rows"]] == ["no space", "no space", "space", "space"]
    assert args["rows"][2]["what_the_records_show"] == "840 kg free of 3,400 kg for 840 kg: exactly enough."


def test_quote_the_rate_is_the_highest_weight_break_reached_and_the_minimum_charge_holds(client):
    s = step(AGENT)
    case = read(client, case_path("CQE-5301"))
    assert "960 kg at USD 3.10 a kg" in s.save_body(case, ANSWERS["CQE-5301"])["summary"]
    lower = json.loads(json.dumps(case))
    lower["added_by_the_system"]["tariff"][0]["breaks"][2]["from_kg"] = 961
    assert "960 kg at USD 3.60 a kg" in s.save_body(lower, ANSWERS["CQE-5301"])["summary"]
    tiny = json.loads(json.dumps(case))
    tiny["added_by_the_system"]["tariff"][0]["minimum_charge"] = "5000.00"
    assert "raised to the minimum of USD 5,000.00" in s.save_body(tiny, ANSWERS["CQE-5301"])["summary"]


def test_quote_an_enquiry_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("CQE-5399"))
    assert step(AGENT).find_enquiry(message("CQE-5399")) == "CQE-5399"
    answer = client.get(case_path("CQE-5399"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ["CQE-5301", message("CQE-5301"), "enquiry_id: CQE-5301", "enquiry_id CQE-5301",
                                  '{"enquiry_id": "CQE-5301"}', "Draft a quote for cargo enquiry cqe-5301.",
                                  "Draft a quote for cargo enquiry CQE-5301.\nenquiry_id: CQE-5301"])
def test_quote_the_enquiry_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_enquiry(sent) == "CQE-5301"


@pytest.mark.parametrize("sent, fault", [("Draft a quote.", "names no cargo enquiry"),
                                         ("Draft quotes for CQE-5301 and CQE-5302.", "must name one cargo enquiry")])
def test_quote_a_message_without_one_enquiry_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_enquiry, sent)


def test_quote_another_enquiry_than_the_one_asked_for_stops(client):
    said_ = stopped(step(AGENT).checked_read, read(client, case_path("CQE-5301")), "CQE-5302")
    assert "The message names CQE-5302 and the read is of CQE-5301." in said_


def test_quote_the_question_holds_the_sentences_and_a_text_too_long_stops(client):
    s = step(AGENT)
    case = read(client, case_path("CQE-5301"))
    asked = s.question(case)
    assert asked["enquiry_id"] == "CQE-5301" and S1 in asked["sentences"] and R1 in asked["sentences"]
    assert "tariff" not in json.dumps(asked) and "LEG-" not in json.dumps(asked)
    long = json.loads(json.dumps(case))
    long["added_by_the_system"]["sentences"].append("Word " * 7000 + ".")
    assert "more than the 30000 one model step reads" in stopped(s.question, long)


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(enquiry_id="CQE-5302"), "it is about CQE-5302, not CQE-5301"),
    (lambda a: a["pieces"].update(sentence="It is 6 crates."), "is not one of the enquiry's"),
    (lambda a: a["total_weight_kg"].update(value="940"), "the total weight kg 940 is not written in sentence 3"),
    (lambda a: a["piece_size_cm"].update(height="90"), "the piece size cm 120 x 100 x 90 is not written in sentence 3"),
    (lambda a: a["total_weight_kg"].update(value="840 kg"), "the total weight kg 840 kg is not a whole number"),
    (lambda a: a["to"].update(value="Ostravale Machine Works", sentence="We have a consignment of machine parts for Ostravale Machine Works."),
     'the place "Ostravale Machine Works" is not one station the system holds'),
    (lambda a: a["to"].update(value="Marlow Reach"), "the route starts and ends at STN-11"),
    (lambda a: a.update(days=[]), "it gives no day"),
    (lambda a: a["days"][0].update(value="1 Dec", sentence=R1), 'the day "1 Dec" is not a date'),
])
def test_quote_a_wrong_answer_of_the_model_is_refused_and_nothing_is_saved(client, change, fault):
    s = step(AGENT)
    case = read(client, case_path("CQE-5301"))
    said_ = stopped(s.save_body, case, _changed(change))
    assert "The model's answer was not accepted" in said_ and fault in said_ and "Nothing was saved." in said_


def test_quote_an_answer_that_leaves_out_a_un_number_is_refused(client):
    s = step(AGENT)
    said_ = stopped(s.save_body, read(client, case_path("CQE-5302")), _changed(lambda a: a.update(dangerous_goods=[]), "CQE-5302"))
    assert "sentence 1 names UN3480, and it is not given as dangerous goods" in said_


def test_quote_a_un_number_not_on_the_list_cannot_be_told_and_one_over_the_limit_is_not_carried(client):
    s = step(AGENT)
    case = read(client, case_path("CQE-5303"))
    unknown = json.loads(json.dumps(case))
    unknown["added_by_the_system"]["dangerous_goods"] = []
    body = s.save_body(unknown, ANSWERS["CQE-5303"])
    assert {r["mark"] for r in body["rows"]} == {"cannot tell"}
    assert "UN1263 is not on the airline's dangerous goods list" in body["rows"][0]["what_the_records_show"]
    over = json.loads(json.dumps(case))
    over["added_by_the_system"]["dangerous_goods"][1]["passenger_aircraft_limit_kg"] = 59
    body = s.save_body(over, ANSWERS["CQE-5303"])
    assert {r["mark"] for r in body["rows"]} == {"not carried"} and body["proposal"].endswith("to decline")


@pytest.mark.parametrize("shape", ["text", "text in a field", "end marks dropped"])
def test_quote_a_right_answer_is_taken_in_each_shape_the_model_step_gives(client, shape):
    s = step(AGENT)
    case = read(client, case_path("CQE-5301"))
    right = s.save_body(case, ANSWERS["CQE-5301"])
    if shape == "text":
        answer = json.dumps(ANSWERS["CQE-5301"])
    elif shape == "text in a field":
        answer = {"text": json.dumps(ANSWERS["CQE-5301"])}
    else:
        def drop(a):
            for k in ("pieces", "total_weight_kg", "piece_size_cm", "from", "to"):
                a[k]["sentence"] = a[k]["sentence"].rstrip(".")
            for d in a["days"]:
                d["sentence"] = d["sentence"].rstrip(".")
        answer = _changed(drop)
    assert s.save_body(case, answer) == right


def test_quote_an_answer_that_is_not_json_is_refused(client):
    said_ = stopped(step(AGENT).save_body, read(client, case_path("CQE-5301")), "Six pieces to Ostravale.")
    assert "it is not one JSON object" in said_


def test_quote_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = quote_run(client, message("CQE-5301"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the cargo sales agent, no flight with space to offer"
    assert "does not hold the quote that was built" in stopped(s.render_reply, case, ANSWERS["CQE-5301"], changed)
    assert "did not say that the cargo quote of CQE-5301 was saved" in stopped(
        s.render_reply, case, ANSWERS["CQE-5301"], {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("CQE-5301"), '{"enquiry_id": "CQE-5303"} CQE-5303'])
def test_quote_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_enquiry(sent)
    case = read(client, case_path(found))
    asked = json.loads(run(pasted(files["2"], sent, {"get_cargo_quote_inputs": case, "find_the_enquiry": found}, as_json)))
    assert asked == s.question(s.checked_read(case, found))
    values = {"get_cargo_quote_inputs": case, "find_the_enquiry": found, "read_the_enquiry": ANSWERS[found]}
    args = json.loads(run(pasted(files["3"], sent, values, as_json)))
    assert args == s.save_body(s.checked_read(case, found), ANSWERS[found])
    saved = save(client, drafts_path(args["enquiry_id"]), args, "enquiry_id")
    reply = run(pasted(files["4"], sent, dict(values, save_cargo_quote_draft=saved), as_json))
    assert reply == s.render_reply(case, ANSWERS[found], saved)
