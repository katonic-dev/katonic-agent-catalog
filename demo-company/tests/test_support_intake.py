"""The support system's intake for Contact Triage: an email or a new ticket as it arrived, the routing, the senders, the
route of each matter a reader found, and the draft triage. The right answers are the ones kept with the seed."""
import re
from datetime import date

import pytest

from company_demo.seed_support_intake import intake_answers
from conftest import H, TODAY

P = "/support"
ANSWERS = intake_answers(date.fromisoformat(TODAY))


def question(a: dict) -> dict:
    return {"matters": [{"category": m["category"] or None, "impact": m["impact"], "order_id": m["order"] or None,
                         "ticket_id": m["ticket"] or None, "given": m["given"]} for m in a["matters"]],
            "cited_ids": a["sender"][1]}


def test_an_email_is_served_as_it_arrived_with_the_card_number_masked_and_no_customer(client):
    item = client.get(P + "/intake/EML-4203", headers=H).json()
    assert item["channel"] == "email" and "customer_id" not in item
    assert "0004" in item["text"] and not re.search(r"\d(?:[ -]?\d){11}", item["text"])
    ticket = client.get(P + "/intake/TKT-4102", headers=H).json()
    assert ticket["customer_id"] == "CUS-620" and ticket["category_chosen"] == "damaged or faulty goods"


def test_an_item_not_held_or_of_another_kind_answers_404(client):
    for ident in ("EML-4299", "TKT-4199", "CALL-4301"):
        answer = client.get(P + "/intake/%s" % ident, headers=H)
        assert answer.status_code == 404 and ident in answer.json()["detail"]


def test_the_routing_holds_no_word_list_and_names_what_each_category_needs(client):
    routing = client.get(P + "/contact-routing", headers=H).json()
    assert len(routing["teams"]) == 5 and len(routing["categories"]) == 6
    assert set(routing["impacts"]) == {"a safety risk", "a site stopped", "one order", "a question"}
    assert "words" not in str(routing["teams"]).lower().split("deals_with")[0]
    damaged = next(c for c in routing["categories"] if c["category"] == "damaged or faulty goods")
    assert damaged["information_needed"] == ["the order", "a photo"]


def test_the_sender_is_found_by_address_and_by_name(client):
    by_address = client.get(P + "/senders", headers=H, params={"address": "pieter.brandt@nantwell-eng.example"}).json()
    assert [c["contact_id"] for c in by_address["contacts"]] == ["CNT-2619"]
    assert by_address["contacts"][0]["acts_for"][0] == {"customer_id": "CUS-613", "customer_name": "Nantwell Engineering",
                                                        "authorised": False}
    nobody = client.get(P + "/senders", headers=H, params={"address": "someone@nowhere.example"}).json()
    assert nobody["contacts"] == [] and "holds no contact" in nobody["sentence"]
    profile = client.get(P + "/customers/CUS-613/service-profile", headers=H).json()
    assert "CNT-2619" in [c["contact_id"] for c in profile["contacts_not_authorised"]]
    assert client.get(P + "/customers/CUS-699/service-profile", headers=H).status_code == 404


@pytest.mark.parametrize("iid", sorted(ANSWERS))
def test_the_right_answer_of_each_item_gives_routes_with_every_id_held(client, iid):
    routes = client.post(P + "/intake/%s/routes" % iid, headers=H, json=question(ANSWERS[iid])).json()
    assert routes["ids_not_held"] == [] and len(routes["matters"]) == len(ANSWERS[iid]["matters"])
    for m in routes["matters"]:
        assert m["information_not_borne_out"] == [] and m["information_not_of_the_category"] == []


def test_two_matters_give_two_routes_and_a_key_account_is_raised(client):
    routes = client.post(P + "/intake/EML-4205/routes", headers=H, json=question(ANSWERS["EML-4205"])).json()
    first, second = routes["matters"]
    assert (first["team"], first["priority"], first["first_response_due_written_out"]) == \
        ("Installation and maintenance", "high", "30 Nov 2026 at 16:55")
    assert (second["team"], second["priority"]) == ("Orders and deliveries", "normal")
    assert "raised to high for a key account" in first["priority_sentence"]


def test_an_order_of_another_customer_shares_nothing_and_a_photo_needs_an_image(client):
    routes = client.post(P + "/intake/EML-4233/routes", headers=H, json=question(ANSWERS["EML-4233"])).json()
    order = routes["matters"][0]["order"]
    assert order["of_the_customer"] is False and "no detail of it is shared" in order["sentence"]
    assert "lines" not in order and "Quenby" not in str(routes)
    asked = {"matters": [{"category": "damaged or faulty goods", "impact": "one order", "order_id": "ORD-4503",
                          "given": ["the order", "a photo"]}]}
    routes = client.post(P + "/intake/TKT-4102/routes", headers=H, json=asked).json()
    assert routes["matters"][0]["information_not_borne_out"] == ["a photo"]


def test_the_routes_name_ids_not_held_and_a_category_not_held_is_not_placed(client):
    asked = {"matters": [{"category": "breakages", "impact": "one order", "order_id": "ORD-4999"}], "cited_ids": ["CNT-2999"]}
    routes = client.post(P + "/intake/EML-4231/routes", headers=H, json=asked).json()
    assert routes["ids_not_held"] == ["ORD-4999", "CNT-2999"] and routes["matters"][0]["outcome"] == "not placed"


def test_a_save_is_a_draft_and_refuses_a_quote_not_in_the_item_or_an_id_not_held(client):
    body = {"rows": [{"matter": 1, "mark": "matter", "finding": "Cracked valves.", "quote": "4 of the valves had cracked bodies",
                      "source": "ORD-4517"}], "proposal": "for the triage lead: route as proposed", "drafted_by": "test"}
    saved = client.post(P + "/intake/EML-4231/triages", headers=H, json=body).json()
    assert saved["applied"] is True and saved["kind"] == "draft" and saved["draft"]["version"] == 1
    listed = client.get(P + "/intake/EML-4231/triages", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["proposal"] == "for the triage lead: route as proposed"
    assert client.get(P + "/intake/EML-4231", headers=H).json()["drafts_on_file"] == {"contact_triages": 1}
    bad = dict(body, rows=[dict(body["rows"][0], quote="all 24 valves were cracked")])
    answer = client.post(P + "/intake/EML-4231/triages", headers=H, json=bad)
    assert answer.status_code == 422 and "not in EML-4231" in answer.text
    bad = dict(body, rows=[dict(body["rows"][0], source="ORD-4999")])
    assert client.post(P + "/intake/EML-4231/triages", headers=H, json=bad).status_code == 422
    bad = dict(body, proposal="open the ticket")
    assert client.post(P + "/intake/EML-4231/triages", headers=H, json=bad).status_code == 422
    assert client.get(P + "/intake/EML-4231/triages", headers=H).json()["count"] == 1
