"""The licensing system, part 7: the drawing sheets of building permit applications, read for their figures. What
scenarios/licensing-drawings.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_read_gives_the_sheets_the_figures_to_find_and_the_form(client):
    r = get(client, "/permit-drawings/BPA-5304")
    assert [s["sheet"] for s in r["sheets"]] == ["A-103", "A-303"]
    assert [f["id"] for f in r["figures_to_find"]] == ["F-1", "F-2", "F-3", "F-4", "F-5", "F-6", "F-7"]
    assert r["form_figures"] == {"F-2": 140, "F-3": 4.2, "F-4": 1}
    assert r["added_by_the_authority"]["sentence"].endswith("it leaves F-1, F-5, F-6, F-7 blank.")
    assert r["where"] == "Berth 4, Old Harbour quay"


def test_every_figure_a_right_answer_names_is_on_its_sheet(client):
    texts = {s["sheet"]: s["text"] for s in get(client, "/permit-drawings/BPA-5303")["sheets"]}
    assert "The ridge of the new roof is 13.1 m above the pavement." in texts["A-302"]
    assert "The existing parapet is at 11.8 m." in texts["A-302"]
    assert "setback" not in texts["A-102"]


def test_the_form_figures_agree_with_the_application_form_where_both_give_one(client):
    assert get(client, "/permit-drawings/BPA-5303")["form_figures"]["F-3"] == 11.8
    assert get(client, "/building-permit-applications/BPA-5303")["application_form_figures"] == {"height_m": 11.8}


def test_an_application_with_no_sheets_or_not_held_answers_404(client):
    for aid in ("BPA-5399", "BPA-5310"):
        r = client.get(f"/licensing/permit-drawings/{aid}", headers=H)
        assert r.status_code == 404 and aid in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_application_is_unchanged(client):
    before = get(client, "/permit-drawings/BPA-5301")
    review = get(client, "/building-permit-applications/BPA-5301")
    body = {"rows": [{"part": "F-1 plot area", "what_the_records_show": "x", "source": "A-100", "standing": "same as the form"}],
            "proposal": "Proposal: for the building control officer, the figures are ready to check.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/permit-drawings/BPA-5301/drafts", body)
    second = post(client, "/permit-drawings/BPA-5301/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/permit-drawings/BPA-5301")
    assert after["drafts_on_file"] == {"figure drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/building-permit-applications/BPA-5301") == review


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the building control officer, the figures are ready to check"
    row = {"part": "F-1 plot area", "what_the_records_show": "x", "source": "A-100", "standing": "accepted"}
    post(client, "/permit-drawings/BPA-5302/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "same as the form"
    post(client, "/permit-drawings/BPA-5302/drafts", {"rows": [row], "proposal": "accept the application"}, 422)
    post(client, "/permit-drawings/BPA-5302/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/permit-drawings/BPA-5399/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/permit-drawings/BPA-5302/drafts")["count"] == 0


def test_an_application_held_without_sheets_is_not_said_to_be_unknown(client):
    get(client, "/building-permit-applications/BPA-5310")
    for path in ("", "/drafts"):
        assert get(client, "/permit-drawings/BPA-5310" + path, 404)["detail"] == (
            "The licensing system holds no drawing sheets for BPA-5310. Nothing else was looked up and nothing was saved.")
    assert "No building permit application with id BPA-5399" in get(client, "/permit-drawings/BPA-5399", 404)["detail"]
