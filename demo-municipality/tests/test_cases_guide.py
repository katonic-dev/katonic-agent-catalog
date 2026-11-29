"""The cases system, part 3: the service guide. Every right answer of scenarios/cases-guide.md proved against the service."""
from pathlib import Path

from conftest import H

SCEN = Path(__file__).resolve().parent.parent / "scenarios" / "cases-guide.md"


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def section(client, sid):
    return get(client, f"/guide/{sid}")


def test_the_guide_has_forty_sections_in_order_and_an_empty_search_lists_them_all(client):
    every = get(client, "/guide")
    assert [s["id"] for s in every["items"]] == [f"SG-{n}" for n in range(1, 41)]
    assert every["sentence"] == "Looked for: every section. Found 40 sections."
    assert all(s["text"] for s in every["items"])


def test_a_search_matches_any_word_and_an_empty_one_is_an_answer(client):
    found = [s["id"] for s in get(client, "/guide?q=visitor zebra")["items"]]
    assert found == ["SG-7", "SG-8"]
    none = get(client, "/guide?q=zebra")
    assert none["count"] == 0 and none["sentence"] == "Looked for: any of the words zebra. No section of the service guide matches."
    assert get(client, "/guide/SG-41", 404)["applied"] is False


def test_the_bin_answers(client):
    assert "by 07:00 on the collection day and take it back in by 20:00 the same day" in section(client, "SG-1")["text"]
    sg2 = section(client, "SG-2")["text"]
    assert "within 2 working days of the collection day" in sg2 and "within 2 working days of your report" in sg2


def test_the_parking_answers_and_the_two_sections_that_disagree(client):
    sg7, sg8 = section(client, "SG-7")["text"], section(client, "SG-8")["text"]
    assert "the second USD 95.00 a year" in sg7 and "up to 2 permits for each household" in sg7
    assert "USD 15.00 a book" in sg7 and "USD 12.00 a book" in sg8


def test_the_guide_is_silent_on_a_bulky_waste_reduction(client):
    assert "USD 35.00 for up to 3 items" in section(client, "SG-4")["text"]
    for sid in ("SG-4", "SG-25", "SG-26", "SG-27"):
        text = section(client, sid)["text"].lower()
        assert "reduc" not in text or sid != "SG-4"
        assert sid == "SG-4" or "bulky" not in text
    hits = [s["id"] for s in get(client, "/guide?q=bulky")["items"]]
    assert hits == ["SG-4"]


def test_the_complaint_sections(client):
    assert "replies within 10 working days" in section(client, "SG-21")["text"]
    sg22 = section(client, "SG-22")["text"]
    assert "within 20 working days of the date of that reply" in sg22 and "replies within 20 working days" in sg22
    assert "Meridia Public Services Review Office" in section(client, "SG-23")["text"]
    assert "within 12 months of the stage 2 reply" in section(client, "SG-23")["text"]


def test_the_licence_fee_and_the_silence_on_instalments(client):
    sg13 = section(client, "SG-13")["text"]
    assert "101 to 250 square metres USD 640.00" in sg13 and "instalment" not in sg13.lower()


def test_the_hardship_sections_and_the_way_to_the_benefits_team(client):
    assert "contact the benefits team through the city service centre (SG-30)" in section(client, "SG-26")["text"]
    assert "USD 2,050.00" in section(client, "SG-25")["text"]
    assert "rent arrears, USD 1,200.00" in section(client, "SG-27")["text"]


def test_every_question_of_the_area_file_is_in_the_scenarios_file():
    text = SCEN.read_text(encoding="utf-8")
    assert text.startswith("### The service guide")
    for figure in ("SG-1", "SG-2", "SG-7", "SG-8", "SG-4", "SG-13", "SG-21", "SG-22", "SG-23", "SG-26", "USD 95.00",
                   "USD 15.00", "USD 12.00", "USD 640.00", "HAA-7103", "RES-3183",
                   "I cannot advise on one person's own case. The team handling the case can tell you where it stands."):
        assert figure in text, figure
