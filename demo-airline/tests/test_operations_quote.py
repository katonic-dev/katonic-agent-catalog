"""The operations system, the part of Air Cargo Quote Draft: one read of a cargo enquiry with its text in sentences and
what a quote is worked out from, and the drafts of the quote."""
from conftest import H


def inputs(client, eid: str):
    return client.get("/operations/cargo-enquiries/%s/quote-inputs" % eid, headers=H)


def test_the_read_gives_the_enquiry_its_sentences_and_the_tariff(client):
    answer = inputs(client, "cqe-5301")
    assert answer.status_code == 200
    case = answer.json()
    worked = case["added_by_the_system"]
    assert case["id"] == "CQE-5301" and case["drafts_on_file"] == {"cargo_quote_drafts": 0}
    assert worked["headline"] == "CQE-5301, a cargo enquiry from Orrinwell Freight Forwarding, received 30 Nov 2026."
    assert worked["sentences"][2] == "It is 6 pieces, 840 kg in total, each piece 120 x 100 x 80 cm."
    assert " ".join(worked["sentences"]) == case["text"]
    assert worked["volume_divisor"] == 6000 and worked["currency"] == "USD"
    assert [t["id"] for t in worked["tariff"]] == ["TRF-1114", "TRF-1112"]
    assert worked["surcharges"]["fuel_per_kg"] == "0.85"


def test_the_space_free_is_the_capacity_less_the_bookings_and_untold_where_a_weight_is_missing(client):
    flights = {f["id"]: f for f in inputs(client, "CQE-5301").json()["added_by_the_system"]["flights"]}
    assert flights["LEG-4141"]["kg_free"] == 0            # booked exactly to the capacity
    assert flights["LEG-4142"]["kg_free"] == 0            # booked over the capacity: never below nothing
    assert flights["LEG-4162"]["kg_free"] == 840          # CGB-4221, 2,560 kg of 3,400 kg
    assert flights["LEG-4164"]["kg_free"] == 3400
    assert flights["LEG-4144"]["kg_free"] == 340
    assert flights["LEG-4145"]["kg_free"] is None and flights["LEG-4145"]["booked_kg"] is None
    assert "LEG-4151" not in flights                     # cancelled
    assert all(f["carries_passengers"] for f in flights.values())


def test_an_enquiry_not_held_answers_404(client):
    answer = inputs(client, "CQE-5399")
    assert answer.status_code == 404
    assert answer.json()["detail"] == ("No cargo enquiry with id CQE-5399. The operations system holds no cargo enquiry "
                                       "with that id. Nothing else was looked up and nothing was saved.")


def test_the_lists_read_only(client):
    assert len(client.get("/operations/cargo-enquiries", headers=H).json()["items"]) == 3
    assert len(client.get("/operations/cargo-tariff", headers=H).json()["items"]) == 2


def test_a_draft_is_saved_with_its_version_and_changes_nothing_else(client):
    before = inputs(client, "CQE-5301").json()
    body = {"rows": [{"item": "LEG-4162 Wrenmoor 311, 1 Dec 2026 at 15:00",
                      "what_the_records_show": "840 kg free of 3,400 kg for 840 kg: exactly enough.",
                      "source": "LEG-4162; TRF-1114", "mark": "space"}],
            "proposal": "for the cargo sales agent, a quote to check and send", "summary": "One line.", "drafted_by": "a test"}
    saved = client.post("/operations/cargo-enquiries/CQE-5301/quote-drafts", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = inputs(client, "CQE-5301").json()
    assert after["drafts_on_file"] == {"cargo_quote_drafts": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_draft_with_a_mark_or_a_proposal_not_in_the_lists_is_refused(client):
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "mark": "booked"}],
            "proposal": "for the cargo sales agent, a quote to check and send"}
    assert client.post("/operations/cargo-enquiries/CQE-5301/quote-drafts", json=body, headers=H).status_code == 422
    body["rows"][0]["mark"] = "space"
    body["proposal"] = "send the quote"
    assert client.post("/operations/cargo-enquiries/CQE-5301/quote-drafts", json=body, headers=H).status_code == 422
