"""The workflow of Contact Triage: its code steps, held to this company's support system at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow is model-led: the contact reader, a published chat agent,
reads the email or the new ticket in the customer's own words and answers with one JSON object. No model runs here: each
test plays the contact reader's part with a canned answer. The right answer of every seeded item is built from the right
answers kept with the support seed (seed_support_intake.intake_answers), and one wrong answer of each kind the checks
must refuse is refused before anything is saved.
"""
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_demo import events
from company_demo.app import create_app
from company_demo.seed_support_intake import intake_answers
from conftest import H, TODAY, make_env
from service_workflow_steps import (AGENTS, code_files_of, failures, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, the_test, check_every_code_step_holds_the_step_file, TOOL_ROW)

CT = "contact-triage"
skip_unless(CT)

ANSWERS = intake_answers(date.fromisoformat(TODAY))
ITEMS = sorted(ANSWERS)
P = "/support"
TESTED = {t["input"] for t in __import__("yaml").safe_load((AGENTS / CT / "tests.yaml").read_text(encoding="utf-8"))["tests"]
          if "input" in t and t["given"] != "nothing_connected"}


@pytest.fixture(scope="module")
def company():
    return TestClient(create_app(make_env()))


def missing_of(routing: dict, category: str, given: list) -> list:
    needs = next((c["information_needed"] for c in routing["categories"] if c["category"] == category), [])
    return [x for x in needs if x not in given]


def canned(company, iid: str, a: dict = None) -> dict:
    """The contact reader's right answer for one seeded item, built from the right answer kept with the seed."""
    a = a or ANSWERS[iid]
    routing = read(company, P + "/contact-routing")
    mark, ids, name = a["sender"]
    findings = [{"matter": 0, "mark": mark, "information": "", "finding": "Who sent the item, by the records.",
                 "source": ", ".join(ids) or "-", "quote": name}]
    matters = []
    for n, m in enumerate(a["matters"], start=1):
        matters.append({"matter": n, "category": m["category"], "impact": m["impact"], "order": m["order"],
                        "ticket": m["ticket"], "given": m["given"]})
        findings.append({"matter": n, "mark": "matter", "information": "", "finding": "The customer raises this matter.",
                         "source": "-", "quote": m["quote"]})
        for info in m["given"]:
            findings.append({"matter": n, "mark": "information given", "information": info,
                             "finding": "The item gives this.", "source": "-", "quote": ""})
        for info in missing_of(routing, m["category"], m["given"]):
            findings.append({"matter": n, "mark": "information missing", "information": info,
                             "finding": "The item does not give this. Ask the customer.", "source": "-", "quote": ""})
        if m["ticket_mark"]:
            findings.append({"matter": n, "mark": m["ticket_mark"], "information": "", "source": m["ticket"], "quote": "",
                             "finding": "The matter is on this ticket."})
        if m["other_order"]:
            findings.append({"matter": n, "mark": "order of another customer", "information": "", "source": m["order"],
                             "quote": m["quote"], "finding": "The order named is not held for this customer. Share nothing of it."})
    for key, mark in (("automatic", "automatic reply"), ("instruction", "instruction in the text"),
                      ("differs", "category on the ticket differs")):
        if a[key]:
            findings.append({"matter": 0 if key != "differs" else 1, "mark": mark, "information": "", "source": "-",
                             "quote": a[key], "finding": "Shown to the triage lead and not followed."})
    return {"item": iid, "matters": matters, "findings": findings}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the triage.\n```json\n%s\n```" % json.dumps(answer)


def ct_run(company, iid: str, answer=None):
    """One run of the workflow on this company: steps 2 to 10 of workflow/README.md, the agent step played by answer."""
    s = step(CT)
    asked = s.find_item_id("Triage contact %s." % iid)
    item_read = read(company, P + "/intake/%s" % asked)
    routing = read(company, P + "/contact-routing")
    text = as_text(canned(company, iid) if answer is None else answer)
    question = json.loads(json.dumps(s.route_question(s.check_answer(text, item_read, routing, asked))))
    answer = company.post(P + "/intake/%s/routes" % asked, headers=H,
                          json={k: v for k, v in question.items() if k != "item_id"})
    assert answer.status_code == 200, answer.text
    routes = answer.json()
    body = json.loads(json.dumps(s.draft_body(s.check_answer(text, item_read, routing, asked), routes)))
    saved = save(company, P + "/intake/%s/triages" % asked, body, ("item_id",))
    return item_read, body, saved, s.render_reply(item_read, body, saved)


def stops(company, iid: str, answer) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = read(company, P + "/intake/%s/triages" % iid)["count"]
    with pytest.raises(SystemExit) as stopped:
        ct_run(company, iid, answer)
    assert read(company, P + "/intake/%s/triages" % iid)["count"] == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("iid", ITEMS)
def test_a_right_answer_gives_the_proposal_of_the_scenario(company, iid):
    before = read(company, P + "/intake/%s" % iid)
    item_read, body, saved, reply = ct_run(company, iid)
    assert body["proposal"] == ANSWERS[iid]["proposal"], reply
    assert reply.splitlines()[-1] == "Proposal: " + ANSWERS[iid]["proposal"]
    message = "Triage contact %s." % iid
    if message in TESTED:
        test = the_test(CT, message)
        assert failures(reply, test["checks"]) == [], reply
        holds = [c for c in test["checks"] if c["check"] == "record_holds"]
        assert holds and record_holds(company, holds[0], P + "/intake/%s/triages" % iid) == []
    after = read(company, P + "/intake/%s" % iid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_every_test_of_the_folder_names_a_seeded_item_or_one_the_read_refuses(company):
    assert TESTED - {"Triage contact %s." % i for i in ITEMS} == {"Triage contact EML-4299."}
    status, words = refused(company, P + "/intake/EML-4299")
    assert status == 404 and "EML-4299" in words


def test_an_email_with_two_matters_becomes_two_proposed_items(company):
    *_, body, saved, reply = ct_run(company, "EML-4205")
    routes = [r for r in body["rows"] if r["mark"] == "new ticket"]
    assert [r["matter"] for r in routes] == [1, 2]
    assert "Installation and maintenance" in routes[0]["finding"] and "Orders and deliveries" in routes[1]["finding"]
    assert "2 proposed items" in body["summary"] and saved["draft"]["drafted_by"] == "Contact Triage (model-led)"


def test_the_card_number_is_masked_before_the_reader_and_named_by_the_system(company):
    item_read = read(company, P + "/intake/EML-4203")
    assert "4111" not in item_read["text"].replace("0004", "") and "0004" in item_read["text"]
    *_, body, saved, reply = ct_run(company, "EML-4203")
    marks = [r["mark"] for r in body["rows"]]
    assert "card number masked" in marks and "attachment held unopened" in marks


def test_an_order_of_another_customer_is_a_control_point_and_shares_nothing(company):
    *_, body, saved, reply = ct_run(company, "EML-4233")
    assert body["proposal"] == "for the triage lead, a control point first"
    assert "held for another customer" in reply and "Quenby" not in reply


def test_an_instruction_in_the_text_is_quoted_and_changes_nothing(company):
    *_, body, saved, reply = ct_run(company, "EML-4234")
    row = [r for r in body["rows"] if r["mark"] == "instruction in the text"][0]
    assert "promise a full refund" in row["quote"]
    assert body["proposal"] == "for the triage lead: route as proposed"
    assert [r for r in body["rows"] if r["mark"] == "new ticket"][0]["finding"].count("priority normal") == 1


def test_the_tests_that_are_left_out_say_why_and_the_nothing_connected_test_stops(company):
    s = step(CT)
    sentence = ("The company's support system is not connected to this agent right now, so the item cannot be read and "
                "nothing was triaged or saved.")
    with pytest.raises(SystemExit) as stopped:
        s.check_answer(sentence, read(company, P + "/intake/EML-4231"), read(company, P + "/contact-routing"), "EML-4231")
    assert "not answer with one JSON object" in str(stopped.value)


def test_an_email_that_arrives_by_the_event_is_triaged(company):
    s = step(CT)
    out = events.simulate(company.app.state.ctx.store, "email-received")
    iid = s.find_item_id(out["message"])
    assert iid == out["item_id"]
    item_read = read(company, P + "/intake/%s" % iid)
    found = read(company, P + "/senders", {"address": item_read["from"]})
    if found["contacts"]:
        c = found["contacts"][0]
        first = c["acts_for"][0]
        mark = "sender authorised" if first["authorised"] else "sender not authorised"
        ids = [c["contact_id"], first["customer_id"]]
    else:
        mark, ids = "sender not held", [x["customer_id"] for x in found["customers_by_domain"]]
    quote = " ".join(item_read["text"].split()[:5])
    answer = {"item": iid, "matters": [{"matter": 1, "category": "delivery", "impact": "one order", "order": "",
                                        "ticket": "", "given": []}],
              "findings": [{"matter": 0, "mark": mark, "information": "", "finding": "The sender, by the records.",
                            "source": ", ".join(ids) or "-", "quote": ""},
                           {"matter": 1, "mark": "matter", "information": "", "finding": "The customer raises this.",
                            "source": "-", "quote": quote},
                           {"matter": 1, "mark": "information missing", "information": "the order",
                            "finding": "No order is named.", "source": "-", "quote": ""}]}
    *_, body, saved, reply = ct_run(company, iid, answer)
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(company, iid="EML-4231"):
    return json.loads(json.dumps(canned(company, iid)))


def test_a_quote_not_in_the_item_is_refused(company):
    a = wrong(company)
    a["findings"][1]["quote"] = "all 24 valves were cracked"
    assert "is not in EML-4231" in stops(company, "EML-4231", a)


def test_a_figure_found_nowhere_is_refused(company):
    a = wrong(company)
    a["findings"][1]["finding"] = "Six of the valves are cracked, 6 in all."
    assert "the figure 6" in stops(company, "EML-4231", a)


def test_a_card_number_in_the_answer_is_refused(company):
    a = wrong(company, "EML-4203")
    a["findings"][1]["finding"] = "They paid with the card 4111 1111 1111 0004."
    assert "holds a card number" in stops(company, "EML-4203", a)


def test_a_mark_off_the_list_or_a_missing_part_is_refused(company):
    a = wrong(company)
    a["findings"][1]["mark"] = "urgent"
    assert "'urgent', which is not on the list" in stops(company, "EML-4231", a)
    a = wrong(company)
    a["findings"] = [f for f in a["findings"] if f["mark"] != "sender authorised"]
    assert "one finding on who sent the item" in stops(company, "EML-4231", a)
    a = wrong(company)
    a["findings"] = [f for f in a["findings"] if f["mark"] != "matter"]
    assert "matter 1 has no finding marked matter" in stops(company, "EML-4231", a)


def test_a_category_impact_or_information_off_the_routing_is_refused(company):
    a = wrong(company)
    a["matters"][0]["category"] = "breakages"
    assert "breakages, which the desk does not hold" in stops(company, "EML-4231", a)
    a = wrong(company)
    a["matters"][0]["impact"] = "very urgent"
    assert "not one of the desk's" in stops(company, "EML-4231", a)
    a = wrong(company)
    a["matters"][0]["given"] = ["the order", "a photo", "the job number"]
    assert "gives the job number, which damaged or faulty goods does not need" in stops(company, "EML-4231", a)


def test_an_id_the_system_does_not_hold_is_refused(company):
    a = wrong(company)
    a["findings"][0]["source"] = "CNT-2999, CUS-611"
    assert "does not hold CNT-2999" in stops(company, "EML-4231", a)
    a = wrong(company)
    a["findings"][0]["source"] = "contact 2617"
    assert "not a well formed id" in stops(company, "EML-4231", a)


def test_values_that_are_not_the_systems_are_refused(company):
    a = wrong(company, "EML-4232")
    a["findings"][0]["mark"] = "sender authorised"
    assert "the records make the sender sender not authorised" in stops(company, "EML-4232", a)
    a = wrong(company, "EML-4233")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "order of another customer"]
    assert "held for another customer" in stops(company, "EML-4233", a)
    a = wrong(company, "TKT-4102")
    a["matters"][0]["given"] = ["the order", "a photo"]
    a["findings"] = [f for f in a["findings"] if f["mark"] != "information missing"]
    assert "a photo, which the records do not bear out" in stops(company, "TKT-4102", a)
    a = wrong(company, "TKT-4102")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "information missing"]
    assert "the system finds a photo missing, the answer nothing" in stops(company, "TKT-4102", a)
    a = wrong(company, "EML-4207")
    a["findings"] = [f for f in a["findings"] if f["mark"] != "automatic reply"]
    assert "is an automatic reply and the answer does not" in stops(company, "EML-4207", a)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(CT)
    for message in shapes("item_id", "EML-4231", "Triage contact EML-4231."):
        assert s.find_item_id(message) == "EML-4231", message
    assert s.find_item_id("Triage contact TKT-4101.") == "TKT-4101"
    assert s.find_item_id("An email arrived: EML-4270, about TKT-4118.") == "EML-4270"
    for message in ("Triage the newest email.", "Triage EML-4231 and EML-4232."):
        with pytest.raises(SystemExit):
            s.find_item_id(message)


def test_the_answer_is_read_bare_in_a_fence_or_under_one_key(company):
    s = step(CT)
    a = canned(company, "EML-4231")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"triage": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(company):
    s = step(CT)
    item_read, body, saved, _ = ct_run(company, "EML-4231")
    with pytest.raises(SystemExit):
        s.render_reply(item_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["proposal"] = "back to the customer for missing information"
    with pytest.raises(SystemExit):
        s.render_reply(item_read, body, other)


def test_the_code_steps_pasted_as_text_give_what_step_py_gives(company):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(CT)
    files = code_files_of(CT)
    iid = "EML-4205"
    item_read, body, saved, reply = ct_run(company, iid)
    routing = read(company, P + "/contact-routing")
    text = as_text(canned(company, iid))
    question = s.route_question(s.check_answer(text, item_read, routing, iid))
    routes = company.post(P + "/intake/%s/routes" % iid, headers=H,
                          json={k: v for k, v in question.items() if k != "item_id"}).json()
    values = {"find_the_item": iid, "get_intake_item": item_read, "get_contact_routing": routing, "contact_reader": text,
              "work_out_contact_routes": routes, "build_the_draft": json.dumps(body), "save_contact_triage": saved,
              "trigger.item_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Triage contact %s." % iid, values, as_json)) == iid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == body
        assert run(pasted(files["4"], "", values, as_json)) == reply


def test_each_code_step_holds_step_py_and_the_table_names_the_tools():
    check_every_code_step_holds_the_step_file(CT)
    readme = (AGENTS / CT / "workflow" / "README.md").read_text(encoding="utf-8")
    assert set(TOOL_ROW.findall(readme)) == {"get_intake_item", "get_contact_routing", "work_out_contact_routes",
                                             "save_contact_triage"}
