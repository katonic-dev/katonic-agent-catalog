"""The council system, part 4: the agenda of a meeting to come read against the register of members' interests. What
scenarios/council-interests.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/council{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/council{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, agenda):
    return get(client, f"/agendas/{agenda}")["added_by_the_authority"]["parts"]


def test_an_agenda_no_entry_touches_has_every_item_none_found(client):
    p = parts(client, "AGD-4701")
    assert p[0]["sentence"].startswith("The Transport Committee, 18 Dec 2026. Members: Councillor Petra Vane")
    assert [x["standing"] for x in p[1:]] == ["none found", "none found"]


def test_an_entry_naming_a_business_or_premises_the_item_concerns_is_a_possible_interest(client):
    p = [x for x in parts(client, "AGD-4702") if x["standing"] == "possible interest"]
    assert [x["source"] for x in p] == ["MIR-4803", "MIR-4810"]
    assert p[0]["sentence"].startswith("Councillor Osric Blume: a trustee of BUS-2168 Ferry Row Youth Club")
    assert p[1]["sentence"].startswith("Councillor Bram Hollis: land owned, PRM-1104 14 Quay Street")
    assert all(x["sentence"].endswith("No finding is made.") for x in p)


def test_a_home_in_the_district_an_item_covers_is_in_the_area(client):
    p = [x for x in parts(client, "AGD-4703") if x["standing"] == "in the area"]
    assert len(p) == 1 and p[0]["source"] == "MIR-4805" and "home in Kiln Quarter" in p[0]["sentence"]


def test_a_member_with_no_register_entry_is_listed(client):
    p = parts(client, "AGD-4704")[-1]
    assert p["part"] == "Member: Councillor Wren Tallis" and p["standing"] == "not on the register"


def test_only_the_entries_of_members_on_the_committee_are_read(client):
    text = str(parts(client, "AGD-4701"))
    assert "MIR-4801" not in text and "BUS-2108" not in text


def test_an_agenda_not_held_answers_404(client):
    r = client.get("/council/agendas/AGD-4799", headers=H)
    assert r.status_code == 404 and "AGD-4799" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_agenda_is_unchanged(client):
    before = get(client, "/agendas/AGD-4701")
    body = {"rows": [{"part": "The meeting", "what_the_records_show": "x", "source": "AGD-4701", "standing": "on file"}],
            "proposal": ("Proposal: for the monitoring officer, no registered interest touches the agenda: nothing to "
                         "raise before the meeting."),
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/agendas/AGD-4701/drafts", body)
    second = post(client, "/agendas/AGD-4701/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/agendas/AGD-4701")
    assert after["drafts_on_file"] == {"check drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting"
    row = {"part": "The meeting", "what_the_records_show": "x", "source": "-", "standing": "conflicted"}
    post(client, "/agendas/AGD-4702/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/agendas/AGD-4702/drafts", {"rows": [row], "proposal": "the member must leave"}, 422)
    post(client, "/agendas/AGD-4702/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/agendas/AGD-4799/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/agendas/AGD-4702/drafts")["count"] == 0
