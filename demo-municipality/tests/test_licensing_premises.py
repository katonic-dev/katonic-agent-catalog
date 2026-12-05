"""The licensing system, part 9: premises licences for the sale of alcohol and recorded music, read with the residents'
complaints about the premises. What scenarios/licensing-premises.md says the system gives, proved against the service,
and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_a_licence_gives_its_conditions_in_order_with_the_words_they_are_filed_under(client):
    lic = get(client, "/premises-licences/PLN-5901")
    assert [c["number"] for c in lic["conditions"]] == [1, 2, 3, 4]
    assert lic["conditions"][0]["text"].startswith("Recorded music is played inside only")
    assert "bass" in lic["conditions"][0]["words"] and "still open" in lic["conditions"][1]["words"]
    assert lic["premises_id"] == "PRM-1123" and lic["premises_address"] == "7 Tannery Yard"


def test_each_complaint_gives_the_day_it_was_received_and_the_residents_text(client):
    lic = get(client, "/premises-licences/PLN-5901")
    assert [c["id"] for c in lic["complaints"]] == ["LPC-5911", "LPC-5912", "LPC-5913"]
    first = lic["complaints"][0]
    assert first["received_on_words"] == "18 Nov 2026" and first["text_held"] is True
    assert first["text"].startswith("Music from the bar was so loud")


def test_a_complaint_taken_with_no_text_says_so(client):
    lic = get(client, "/premises-licences/PLN-5903")
    gone = lic["complaints"][-1]
    assert gone["id"] == "LPC-5932" and gone["text"] is None and gone["text_held"] is False
    assert lic["added_by_the_authority"]["sentence"] == (
        "2 conditions on the licence and 2 complaints about the premises, 1 with the resident's text held.")


def test_the_case_line_names_the_licence_the_premises_and_the_address(client):
    worked = get(client, "/premises-licences/PLN-5904")["added_by_the_authority"]
    assert worked["case_line"] == ("PLN-5904, the premises licence for the sale of alcohol and recorded music of Cooper's "
                                   "Row Music Bar, 9 Cooper's Row.")
    assert worked["for_whom"] == "the licensing officer"


def test_a_complaint_names_no_resident(client):
    text = str(get(client, "/premises-licences/PLN-5901")["complaints"])
    assert "RES-" not in text and "resident_id" not in text


def test_a_licence_not_held_answers_404(client):
    r = client.get("/licensing/premises-licences/PLN-5999", headers=H)
    assert r.status_code == 404 and "PLN-5999" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_licence_is_unchanged(client):
    before = get(client, "/premises-licences/PLN-5902")
    body = {"rows": [{"part": "The licence", "what_the_records_show": "x", "source": "PLN-5902", "standing": "on file"}],
            "proposal": ("Proposal: for the licensing officer, no complaint bears on a condition of the licence: the "
                         "complaints are set apart."),
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/premises-licences/PLN-5902/drafts", body)
    second = post(client, "/premises-licences/PLN-5902/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/premises-licences/PLN-5902")
    assert after["drafts_on_file"] == {"review drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the licensing officer, complaints have no text held: get them before the file is read"
    row = {"part": "The licence", "what_the_records_show": "x", "source": "-", "standing": "in breach"}
    post(client, "/premises-licences/PLN-5903/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/premises-licences/PLN-5903/drafts", {"rows": [row], "proposal": "review the licence"}, 422)
    post(client, "/premises-licences/PLN-5903/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/premises-licences/PLN-5999/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/premises-licences/PLN-5903/drafts")["count"] == 0
