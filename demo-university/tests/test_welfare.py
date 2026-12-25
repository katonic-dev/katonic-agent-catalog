"""The student support system: safeguarding concerns and the student handbook, held to SCENARIOS.md."""
from conftest import H


def review(client, ident):
    return client.get(f"/welfare/safeguarding/concerns/{ident}/review", headers=H).json()


def test_the_procedure(client):
    assert client.get("/welfare/safeguarding/procedure", headers=H).json()["count"] == 6


def test_sgc_6101_every_step_recorded_and_the_read_holds_no_account(client):
    body = review(client, "SGC-6101")
    assert set(body["added_by_the_university"]["standing_by_item"].values()) == {"recorded"}
    assert "account" not in body and "exactly the 24 hours" in body["added_by_the_university"]["measures"][0]["sentence"]


def test_sgc_6102_to_6104_one_exception_each(client):
    assert review(client, "SGC-6102")["added_by_the_university"]["standing_by_item"]["SP-1"] == "late"
    w = review(client, "SGC-6103")["added_by_the_university"]["standing_by_item"]
    assert w["SP-2"] == "not recorded" and w["SP-3"] == "not recorded"
    assert review(client, "SGC-6104")["added_by_the_university"]["standing_by_item"]["SP-6"] == "rules silent"


def test_no_sentence_judges_a_risk(client):
    for ident in ("SGC-6101", "SGC-6102", "SGC-6103", "SGC-6104"):
        text = str(review(client, ident)).lower()
        assert "risk" not in text.replace("judges no risk", "").replace("assesses no risk", "")


def test_a_concern_not_held_is_a_404(client):
    r = client.get("/welfare/safeguarding/concerns/SGC-6199/review", headers=H)
    assert r.status_code == 404 and "No safeguarding concern with id SGC-6199." in r.json()["detail"]


def test_the_handbook_search_matches_any_word_and_returns_sections_whole(client):
    body = client.get("/welfare/handbook/search", params={"q": "parking permits"}, headers=H).json()
    assert body["items"][0]["id"] == "HB-15" and "text" in body["items"][0]
    assert client.get("/welfare/handbook/search", headers=H).json()["count"] == 20
    assert client.get("/welfare/handbook/search", params={"q": "pets"}, headers=H).json()["count"] == 0


def test_the_handbook_search_counts_in_words_and_says_when_no_word_can_be_searched(client):
    def search(q):
        return client.get("/welfare/handbook/search", params={"q": q}, headers=H).json()
    assert search("parking")["sentence"] == "1 section matches."
    assert search("parking library")["sentence"].endswith("sections match.")
    for q in ("it", "how can", "?"):
        body = search(q)
        assert body["count"] == 0 and body["sentence"].startswith("No word of the search can be looked for"), q
    assert search(" ")["count"] == 20


def test_the_appeal_periods_disagree_on_purpose(client):
    nine = client.get("/welfare/handbook/sections/HB-9", headers=H).json()["text"]
    ten = client.get("/welfare/handbook/sections/HB-10", headers=H).json()["text"]
    assert "10 working days" in nine and "15 working days" in ten


def test_a_section_not_held_is_a_404(client):
    r = client.get("/welfare/handbook/sections/HB-21", headers=H)
    assert r.status_code == 404 and "HB-1 to HB-20" in r.json()["detail"]
