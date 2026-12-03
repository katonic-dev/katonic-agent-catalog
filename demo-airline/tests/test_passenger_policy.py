"""The passenger system, the part of Passenger Policy Q&A: the passenger policy PSP-1 to PSP-30, searched and read one
section at a time. The right answers of scenarios/passenger.md proved against the service."""
from conftest import H

from airline_demo.seed_passenger import BAGGAGE_RULES, COMPENSATION_RULES

IDS = [f"PSP-{n}" for n in range(1, 31)]


def search(client, q=None):
    r = client.get("/passenger/policy", params={"q": q} if q is not None else None, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def section(client, sid, status=200):
    r = client.get(f"/passenger/policy/{sid}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_with_no_words_every_section_is_listed_in_order(client):
    assert [s["id"] for s in search(client)["items"]] == IDS


def test_the_two_sections_that_disagree_on_a_cabin_bag_are_both_found(client):
    found = {s["id"] for s in search(client, "cabin bag kg")["items"]}
    assert {"PSP-6", "PSP-26"} <= found
    assert "up to 8 kg" in section(client, "PSP-6")["text"] and "over 7 kg" in section(client, "PSP-26")["text"]


def test_no_section_speaks_of_an_animal(client):
    result = search(client, "pet pets dog dogs cat cats animal animals")
    assert result["items"] == [] and "No section of the passenger policy matches." in result["sentence"]


def test_the_charter_rules_are_copied_word_for_word(client):
    ce = {rid: text for rid, _, text in COMPENSATION_RULES}
    bg = {rid: text for rid, _, text in BAGGAGE_RULES}
    for rid in ("CE-2", "CE-3", "CE-4"):
        assert ce[rid] in section(client, "PSP-14")["text"], rid
    for rid in ("BG-3", "BG-4", "BG-5"):
        assert bg[rid] in section(client, "PSP-17")["text"], rid


def test_a_section_not_held_answers_404(client):
    assert section(client, "PSP-31", 404)["detail"] == (
        "No policy section with id PSP-31. The passenger policy holds sections PSP-1 to PSP-30 only.")
