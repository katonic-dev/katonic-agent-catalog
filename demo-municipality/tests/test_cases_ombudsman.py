"""The case system, the ombudsman's enquiries: an enquiry read as the parts of the response pack. What
scenarios/cases-ombudsman.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, enquiry):
    return get(client, f"/ombudsman-enquiries/{enquiry}")["added_by_the_authority"]["parts"]


def by_name(client, enquiry):
    return {p["part"]: p for p in parts(client, enquiry)}


def test_a_whole_file_gives_both_stages_in_time_and_every_document_held(client):
    p = by_name(client, "OEQ-8101")
    assert p["The enquiry"]["sentence"].endswith("The response is due by 22 Dec 2026.")
    assert p["Stage 1 (CH-1)"]["sentence"].endswith("8 working days, within the 10 of CH-1.")
    assert p["Stage 2 (CH-2)"]["standing"] == "on time"
    asked = [x for x in parts(client, "OEQ-8101") if x["part"].startswith("Document asked for")]
    assert [x["standing"] for x in asked] == ["on file", "held", "held", "held", "held"]


def test_the_chronology_is_every_dated_event_in_date_order(client):
    rows = [x for x in parts(client, "OEQ-8103") if x["part"].startswith("Chronology")]
    assert len(rows) == 5
    assert rows[3]["sentence"] == "2 Oct 2026: The complaints manager sent the stage 2 reply."
    assert rows[4]["sentence"] == "7 Oct 2026: The resident asked for the complaint to go to stage 2."


def test_a_document_asked_for_and_not_held_says_so(client):
    p = by_name(client, "OEQ-8102")
    assert p["Document asked for 5"]["sentence"] == "The inspector's notes of the site visit: not held on the file."
    assert p["Document asked for 5"]["standing"] == "not held"


def test_a_reply_before_the_request_is_records_disagree_and_not_counted(client):
    s2 = by_name(client, "OEQ-8103")["Stage 2 (CH-2)"]
    assert s2["standing"] == "records disagree" and "Neither date is chosen" in s2["sentence"]
    assert "working days are not counted" in s2["sentence"]


def test_a_stage_over_the_rules_time_is_late(client):
    s1 = by_name(client, "OEQ-8104")["Stage 1 (CH-1)"]
    assert s1["standing"] == "late" and "14 working days, over the 10 of CH-1" in s1["sentence"]


def test_an_enquiry_not_held_answers_404(client):
    r = client.get("/cases/ombudsman-enquiries/OEQ-8199", headers=H)
    assert r.status_code == 404 and "OEQ-8199" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_enquiry_is_unchanged(client):
    before = get(client, "/ombudsman-enquiries/OEQ-8101")
    body = {"rows": [{"part": "The enquiry", "what_the_records_show": "x", "source": "OEQ-8101", "standing": "on file"}],
            "proposal": "Proposal: for the complaints manager, the pack is ready to check before it goes to the ombudsman.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/ombudsman-enquiries/OEQ-8101/drafts", body)
    second = post(client, "/ombudsman-enquiries/OEQ-8101/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/ombudsman-enquiries/OEQ-8101")
    assert after["drafts_on_file"] == {"pack drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the complaints manager, the pack is ready to check before it goes to the ombudsman"
    row = {"part": "The enquiry", "what_the_records_show": "x", "source": "-", "standing": "sent"}
    post(client, "/ombudsman-enquiries/OEQ-8102/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/ombudsman-enquiries/OEQ-8102/drafts", {"rows": [row], "proposal": "offer a remedy"}, 422)
    post(client, "/ombudsman-enquiries/OEQ-8102/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/ombudsman-enquiries/OEQ-8199/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/ombudsman-enquiries/OEQ-8102/drafts")["count"] == 0
