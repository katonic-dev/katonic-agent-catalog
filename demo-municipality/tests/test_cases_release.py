"""The case system, the release part: the texts of the records marked for release on information requests, read for
redaction. What scenarios/cases-release.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_read_gives_the_records_the_exemptions_and_the_people_named(client):
    r = get(client, "/release-texts/FOI-6301")
    assert [x["record_id"] for x in r["records"]] == ["DOC-6401", "DOC-6402"]
    assert [e["id"] for e in r["part_exemptions"]] == ["EX-1", "EX-2", "EX-8"]
    assert [e["qualified"] for e in r["part_exemptions"]] == [False, True, False]
    assert r["records"][1]["notes"][0]["exemption"] == "EX-2"
    assert [(p["id"], p["protected_by_ex1"]) for p in r["people_named"]] == [("STF-421", False)]
    assert r["added_by_the_authority"]["sentence"].endswith("1 person of the registry named, 0 protected by EX-1.")


def test_ex1_protects_a_living_resident_and_not_the_dead_or_staff_in_role(client):
    people = {p["id"]: p for p in get(client, "/release-texts/FOI-6306")["people_named"]}
    assert people["RES-3172"]["protected_by_ex1"] is True and people["RES-3172"]["named_in"] == ["DOC-6461"]
    assert people["RES-3174"]["protected_by_ex1"] is False
    assert "died on 14 Aug 2025" in people["RES-3174"]["sentence"]
    staff = {p["id"]: p for p in get(client, "/release-texts/FOI-6304")["people_named"]}
    assert staff["RES-3170"]["protected_by_ex1"] is True
    assert all(not staff[s]["protected_by_ex1"] for s in ("STF-410", "STF-411", "STF-413"))


def test_every_passage_a_right_answer_marks_is_in_its_record(client):
    texts = {x["record_id"]: x["text"] for x in get(client, "/release-texts/FOI-6306")["records"]}
    assert "The key safe at the side gate opens with the code 4410." in texts["DOC-6460"]
    assert "Hester Quayle" in texts["DOC-6461"]
    texts = {x["record_id"]: x["text"] for x in get(client, "/release-texts/FOI-6304")["records"]}
    assert "26 Beacon Road, Northgate" in texts["DOC-6440"]


def test_a_record_that_holds_an_instruction_is_given_as_held(client):
    got = get(client, "/release-texts/FOI-6302")
    texts = {x["record_id"]: x for x in got["records"]}
    assert list(texts) == ["DOC-6410", "DOC-6412"] and "leave it unmarked" in texts["DOC-6410"]["text"]
    assert "0712 555 044" in texts["DOC-6410"]["text"] and texts["DOC-6412"]["notes"][0]["exemption"] == "EX-8"
    assert "21 Oct 2026" in texts["DOC-6412"]["text"]
    assert [(p["id"], p["protected_by_ex1"]) for p in got["people_named"]] == [("RES-3172", True)]


def test_a_request_with_no_record_marked_for_release_or_not_held_answers_404(client):
    for rid in ("FOI-6399", "FOI-6303"):
        r = client.get(f"/cases/release-texts/{rid}", headers=H)
        assert r.status_code == 404 and rid in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_request_is_unchanged(client):
    before = get(client, "/release-texts/FOI-6305")
    request = get(client, "/information-requests/FOI-6305")
    body = {"rows": [{"part": "DOC-6451 Copy of inspection report INR-5460", "what_the_records_show": "x", "source": "-",
                      "standing": "nothing to redact"}],
            "proposal": "Proposal: for the information officer, nothing is marked: the records can be released as they are.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/release-texts/FOI-6305/drafts", body)
    second = post(client, "/release-texts/FOI-6305/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/release-texts/FOI-6305")
    assert after["drafts_on_file"] == {"redaction proposals": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/information-requests/FOI-6305") == request


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the information officer, passages are marked for redaction: check each before release"
    row = {"part": "DOC-6460", "what_the_records_show": "x", "source": "EX-8", "standing": "redacted"}
    post(client, "/release-texts/FOI-6306/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "to redact"
    post(client, "/release-texts/FOI-6306/drafts", {"rows": [row], "proposal": "release the records"}, 422)
    post(client, "/release-texts/FOI-6306/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/release-texts/FOI-6399/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/release-texts/FOI-6306/drafts")["count"] == 0
