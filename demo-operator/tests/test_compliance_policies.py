"""The compliance system, its policy part: the staff policies as numbered sections, and the cases of Policy and Procedure Q&A
in scenarios/compliance-policies.md proved against the service."""
from conftest import H

C = "/compliance"


def get(client, path, status=200):
    r = client.get(f"{C}{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def section(client, pid, number):
    return get(client, f"/policies/{pid}?section={number}")["section"]["text"]


def test_five_policies_each_names_who_decides_in_section_1(client):
    body = get(client, "/policies")
    assert [p["id"] for p in body["items"]] == [f"POL-1{n}" for n in range(1, 6)] and body["count"] == 5
    teams = {p["id"]: p["deciding_team"] for p in body["items"]}
    assert teams == {"POL-11": "the IT security team", "POL-12": "the finance team", "POL-13": "the health and safety team",
                     "POL-14": "the privacy office", "POL-15": "the compliance team"}
    for p in body["items"]:
        assert p["sections"][0]["number"] == "1.1" and teams[p["id"]] in p["sections"][0]["text"]
        assert p["sections"][1]["number"] == "1.2" and "the compliance team settles which one is followed" in p["sections"][1]["text"]


def test_one_section_answers_the_meal_without_a_receipt(client):
    assert section(client, "POL-12", "3.2") == ("A meal may be claimed without a receipt up to USD 25.00. A meal that costs more is "
                                                "claimed with its receipt.")
    found = get(client, "/policies?text=meal without a receipt")
    assert found["items"][0]["id"] == "POL-12" and "3.2" in found["items"][0]["sections_matched"]


def test_two_documents_disagree_on_a_gift_from_a_supplier(client):
    assert section(client, "POL-15", "2.1") == ("A gift from a supplier worth up to USD 50.00 may be accepted if it is recorded in the "
                                                "gifts register within 5 working days of being received.")
    assert section(client, "POL-12", "5.3").startswith("No gift from a supplier is accepted, whatever its worth.")
    found = {p["id"]: p["sections_matched"] for p in get(client, "/policies?text=gift from a supplier")["items"]}
    assert "2.1" in found["POL-15"] and "5.3" in found["POL-12"]


def test_the_policies_are_silent_on_photographs_and_on_leave(client, store):
    every = " ".join(s["heading"] + " " + s["text"] for p in store.data["cp_policies"].values() for s in p["sections"]).lower()
    for word in ("photograph", "photo", "camera", "picture", "leave", "holiday"):
        assert word not in every, word
    found = get(client, "/policies?text=photograph a customer's premises with a personal phone")
    assert "photograph" in found["words_not_found"] and {"POL-11", "POL-13", "POL-14"} <= {p["id"] for p in found["items"]}
    assert "No policy holds: photograph" in found["sentence"]
    leave = get(client, "/policies?text=how many days of paid leave do I get a year")
    assert "leave" in leave["words_not_found"] and leave["items"], "a word is shared, and no policy is about leave"


def test_a_search_that_finds_nothing_is_an_answer(client):
    none = get(client, "/policies?text=zebra")
    assert none["count"] == 0 and none["items"] == [] and "zebra" in none["sentence"]
    small = get(client, "/policies?text=the of a")
    assert small["count"] == 0 and "small words" in small["sentence"]


def test_a_policy_or_a_section_the_system_does_not_hold_is_a_404(client):
    assert "POL-19" in get(client, "/policies/POL-19", 404)["detail"]
    missing = get(client, "/policies/POL-12?section=9.9", 404)["detail"]
    assert "9.9 in POL-12" in missing and "3.2" in missing
    assert get(client, "/policies/pol-12?section=section 3.2")["cite_as"] == "POL-12 section 3.2"
    assert get(client, "/policies/POL-14")["section_count"] == 9


def test_the_case_questions_name_a_team_from_section_1(client):
    assert "the compliance team" in section(client, "POL-15", "1.1")
    assert "the privacy office" in section(client, "POL-14", "1.1")
    assert section(client, "POL-14", "2.2").startswith("A customer's data is given only to the account holder")
