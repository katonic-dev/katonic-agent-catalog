"""The council system, part 3: committee meetings already held, read for their minutes. What
scenarios/council-minutes.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/council{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/council{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_read_gives_the_attendance_the_agenda_and_the_notes(client):
    r = get(client, "/meetings/MTG-4601")
    worked = r["added_by_the_authority"]
    assert worked["case_line"] == "MTG-4601, the Transport Committee, held on 18 Nov 2026, chaired by Councillor Petra Vane."
    assert worked["attendance"].startswith("Present: Councillor Petra Vane (chair), Councillor Osric Blume")
    assert "Apologies: Councillor Ines Moor." in worked["attendance"]
    assert [it["number"] for it in r["items"]] == [1, 2, 3]
    assert r["items"][2]["resolution_sentence"].endswith("be approved (carried 4 to 1).")
    assert worked["notes_held"] is True and "Saltmarsh route" in r["notes"]


def test_an_item_to_note_has_no_vote_and_an_item_with_no_resolution_says_so(client):
    r = get(client, "/meetings/MTG-4603")
    assert r["items"][0]["resolution_sentence"] == "Resolved: That the update be noted."
    assert r["items"][2]["resolution_sentence"] == "No resolution was recorded for this item."
    assert "2 with a resolution recorded" in r["added_by_the_authority"]["sentence"]


def test_a_meeting_with_no_notes_says_so(client):
    r = get(client, "/meetings/MTG-4605")
    assert r["notes"] == "" and r["added_by_the_authority"]["notes_held"] is False
    assert r["added_by_the_authority"]["sentence"].endswith("the officer's notes of the discussion are not held.")


def test_a_meeting_not_held_answers_404(client):
    r = client.get("/council/meetings/MTG-4699", headers=H)
    assert r.status_code == 404 and "MTG-4699" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_meeting_is_unchanged(client):
    before = get(client, "/meetings/MTG-4602")
    body = {"rows": [{"part": "Present", "what_the_records_show": "x", "source": "the clerk's record", "standing": "recorded"}],
            "proposal": "Proposal: for the committee clerk, interests were declared: check each before the minutes go to the chair.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/meetings/MTG-4602/drafts", body)
    second = post(client, "/meetings/MTG-4602/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/meetings/MTG-4602")
    assert after["drafts_on_file"] == {"minutes drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the committee clerk, the minutes are ready to check before they go to the chair"
    row = {"part": "Present", "what_the_records_show": "x", "source": "-", "standing": "approved"}
    post(client, "/meetings/MTG-4604/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "recorded"
    post(client, "/meetings/MTG-4604/drafts", {"rows": [row], "proposal": "publish the minutes"}, 422)
    post(client, "/meetings/MTG-4604/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/meetings/MTG-4699/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/meetings/MTG-4604/drafts")["count"] == 0


def test_a_member_given_twice_as_out_of_the_room_is_counted_once(client):
    m = get(client, "/meetings/MTG-4601/record")
    member = next(p for p in m["attendance"]["present"] if p in m["attendance"]["members"] and p != m["attendance"]["chair"])
    item = m["agenda"]["items"][0]["number"]
    said = [post(client, "/meetings/MTG-4601/minutes-figures", {
        "votes": [{"item": item, "kind": "motion", "for": 1, "against": 0}],
        "left_the_room": [{"item": item, "member": member}] * n})["votes"][0]["may_vote"] for n in (0, 1, 2)]
    assert said[1] == said[2] == said[0] - 1
