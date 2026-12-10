"""The raw reads of the housing system and its one figures operation: the application as received with its documents,
each document, the allocation rules as text, the applicant as the registry holds them, earlier applications, and the
ages, bedrooms, sums, months, days and band worked out from the facts sent. The right answers of what only a reader
finds are kept with the seed and served by no operation."""
import json

from conftest import H
from municipality_demo.seed_housing_evidence import READER_FINDS

READER_APPS = [f"HRA-{n}" for n in range(4321, 4329)]


def get(client, path, status=200, **params):
    r = client.get(f"/housing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def figures(client, hid, body, status=200):
    r = client.post(f"/housing/applications/{hid}/figures", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_file_lists_the_documents_and_gives_their_words_when_asked(client):
    f = get(client, "/applications/HRA-4301/file")
    assert f["applicant_resident_id"] == "RES-3190" and f["household"]["size"] == 5
    assert f["documents"][0]["document_id"] == "HRD-4301-1" and "text" not in f["documents"][0]
    with_text = get(client, "/applications/HRA-4301/file", with_text="true")
    assert all(d["text"] for d in with_text["documents"])
    doc = get(client, "/documents/HRD-4301-1")
    assert doc["text"] == with_text["documents"][0]["text"] and doc["application_id"] == "HRA-4301"
    assert "HRD-4399-1" in get(client, "/documents/HRD-4399-1", 404)["detail"]
    assert "HRA-4399" in get(client, "/applications/HRA-4399/file", 404)["detail"]


def test_every_reader_case_is_held_and_its_quote_stands_in_its_document(client):
    for hid in READER_APPS:
        f = get(client, f"/applications/{hid}/file", with_text="true")
        find = READER_FINDS[hid]
        if find.get("document"):
            text = next(d["text"] for d in f["documents"] if d["document_id"] == find["document"])
            if find.get("quote"):
                assert find["quote"] in text, hid
    served = json.dumps([get(client, f"/applications/{h}/file", with_text="true") for h in READER_APPS])
    assert "right answer" not in served.lower() and "READER_FINDS" not in served


def test_the_rules_are_text_and_the_applicant_is_raw(client):
    rules = get(client, "/allocation-rules")
    assert rules["rules"] == [f"HR-{n}" for n in range(1, 7)] and "bedroom standard" in rules["text"]
    flagged = get(client, "/applicant-records/RES-3187")
    assert flagged["vulnerability_flag"] is True and "registered disability" in flagged["sentence"]
    assert "Signe" not in flagged["sentence"]
    plain = get(client, "/applicant-records/RES-3190")
    assert plain["vulnerability_flag"] is False and "age" not in plain
    earlier = get(client, "/applicant-records/RES-3182/earlier-applications")
    assert [e["id"] for e in earlier["items"]] == ["HRA-4190"]
    assert [e["id"] for e in get(client, "/applicant-records/RES-3190/earlier-applications")["items"]] == ["HRA-4185"]
    assert get(client, "/applicant-records/RES-3183/earlier-applications")["items"] == []
    assert "RES-9999" in get(client, "/applicant-records/RES-9999", 404)["detail"]


def test_the_figures_count_pay_every_two_weeks_as_a_month(client):
    out = figures(client, "HRA-4324", {"incomes": [{"by": "HRD-4324-4", "amount_usd": 1140.0, "per": "2 weeks"}]})
    first, line = out["income"]["readings"]
    assert first["at_or_below_the_limit"] is True and line["income_per_month_usd"] == 2470.0
    assert line["at_or_below_the_limit"] is False


def test_the_figures_give_the_household_as_read_and_the_days_to_a_notice(client):
    out = figures(client, "HRA-4321", {"members": [
        {"name": "Hana Croft", "relationship": "applicant", "born": None, "by": "the form"},
        {"name": "Kai Croft", "relationship": "son", "born": None, "by": "the form"},
        {"name": "Rosa Ilves", "relationship": "mother", "born": "2 May 1955", "by": "the words of HRD-4321-1"}]})
    assert out["household"]["listed"]["size"] == 2 and out["household"]["as_read"]["size"] == 3
    notice = figures(client, "HRA-4323", {"notices": [{"by": "HRD-4323-4", "ends": "14 December 2026"}]})
    assert notice["notices"]["readings"][0]["days_to_the_end"] == 14
    assert notice["notices"]["readings"][0]["within_56_days"] is True


def test_the_figures_refuse_what_they_cannot_read_and_save_nothing(client):
    said = figures(client, "HRA-4301", {"needs": [{"need": "a large family", "by": "HRD-4302-1"}],
                                        "notices": [{"by": "x", "ends": "soon"}],
                                        "incomes": [{"by": "x", "amount_usd": 1, "per": "now and then"}]}, 422)
    text = json.dumps(said)
    assert "a large family" in text and "HRD-4302-1" in text and "soon" in text and "now and then" in text
    assert get(client, "/applications/HRA-4301/file")["drafts_on_file"] == {"housing_application_checks": 0}


def test_the_measured_read_still_answers_for_the_reader_cases(client):
    for hid in READER_APPS:
        added = get(client, f"/applications/{hid}/check")["added_by_the_authority"]
        assert {m["rule"] for m in added["rule_measures"]} == {f"HR-{n}" for n in range(1, 7)}
