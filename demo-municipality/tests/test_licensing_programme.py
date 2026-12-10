"""The licensing system, the food inspection programme of a month: the raw reads of the papers received since each
premises' last food inspection, the programme policy, the figures worked out from the grounds a reader names, and the
save that refuses a quote not in the paper it cites. What scenarios/licensing-due.md says, proved against the service."""
from datetime import date

from conftest import H, TODAY
from municipality_demo.seed_licensing_programme import right_answers

ANSWERS = right_answers(date.fromisoformat(TODAY))


def get(client, path, status=200, params=None):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(month):
    return {"premises": [{"premises_id": pid, "grounds": [{"ground": g, "paper_id": p} for g, p, *_ in grounds]}
                         for pid, grounds in ANSWERS[month]["premises"].items()]}


def test_the_due_list_as_recorded_lists_the_premises_of_the_due_list_and_marks_nothing(client):
    for month in ANSWERS:
        due = get(client, f"/inspection-due/{month}")["added_by_the_authority"]["parts"][1:]
        raw = get(client, f"/inspection-programme/{month}")
        assert sorted(e["premises_id"] for e in raw["premises"]) == sorted(p["part"].split()[0] for p in due)
        assert sorted(e["premises_id"] for e in raw["premises"]) == sorted(ANSWERS[month]["premises"])
        for e in raw["premises"]:
            assert "standing" not in e and "overdue" not in str(e)
    december = {e["premises_id"]: e for e in get(client, "/inspection-programme/2026-12")["premises"]}
    assert december["PRM-1151"]["due_on"] == "2026-12-31" and december["PRM-1151"]["category"] == "E"
    assert december["PRM-1111"]["business_id"] == "BUS-2122"
    assert [x["id"] for x in december["PRM-1111"]["businesses_the_registry_holds_there"]] == ["BUS-2123"]
    november = {e["premises_id"]: e for e in get(client, "/inspection-programme/2026-11")["premises"]}
    assert november["PRM-1130"]["category"] is None and november["PRM-1130"]["due_on"] is None
    get(client, "/inspection-programme/2027-06", 404)


def test_the_papers_since_the_last_inspection_by_list_and_by_text(client):
    listed = get(client, "/programme-premises/PRM-1139/papers")
    ids = [x["id"] for x in listed["items"]]
    assert ids == ["PBP-6161", "PBP-6162", "PBP-6163", "PBP-6164", "IPP-6307", "PBP-6165", "IPP-6308"]
    assert listed["last_inspection_from"] == "INR-5461" and "text" not in listed["items"][0]
    texts = get(client, "/programme-premises/PRM-1139/paper-texts", params={"first": 5, "last": 5})
    assert [p["id"] for p in texts["papers"]] == ["IPP-6307"] and "no live insects found" in texts["papers"][0]["text"]
    # A paper from before the last inspection is not listed.
    assert "PBP-6151" not in [x["id"] for x in get(client, "/programme-premises/PRM-1130/papers")["items"]]
    get(client, "/programme-premises/PRM-9999/papers", 404)


def test_the_month_read_holds_the_text_of_every_paper_of_every_premises_listed(client):
    read = get(client, "/inspection-programme/2026-12/paper-texts")
    held = {e["premises_id"]: [p["id"] for p in e["papers"]] for e in read["premises"]}
    assert held == {"PRM-1135": ["PBP-6111", "IPP-6303", "PBP-6112", "PBP-6113", "IPP-6304"],
                    "PRM-1111": ["IPP-6305", "IPP-6306"], "PRM-1151": ["IPP-6301", "IPP-6302"]}
    assert read["paper_count"] == 9
    get(client, "/inspection-programme/2027-06/paper-texts", 404)


def test_the_policy_is_text_with_its_grounds_and_its_table(client):
    policy = get(client, "/inspection-programme-policy")
    assert [g["id"] for g in policy["grounds"]] == ["IPG-1", "IPG-2", "IPG-3", "IPG-4", "IPG-5"]
    assert "never changes a due date or a risk category" in policy["purpose"]
    assert any("tie" in line for line in policy["table"])


def test_the_figures_give_the_order_the_table_gives_with_ties_weeks_and_capacity(client):
    for month, answer in ANSWERS.items():
        f = post(client, f"/inspection-programme/{month}/figures", question(month))
        assert [o["premises_id"] for o in f["order"]] == answer["order"], month
        assert [t["premises_ids"] for t in f["ties"]] == answer["ties"], month
        assert [u["premises_id"] for u in f["unplaced"]] == answer["unplaced"], month
        assert [w["week"] for w in f["weeks"] if w["over_by"]] == answer["over"], month
        assert f["ids_not_held"] == [] and f["grounds_for_papers_not_held"] == []
    december = post(client, "/inspection-programme/2026-12/figures", question("2026-12"))
    places = {p["premises_id"]: p["place"] for p in december["premises"]}
    assert places == {"PRM-1151": 1, "PRM-1135": 3, "PRM-1111": 3}
    assert "over by 1" in december["weeks"][-1]["sentence"] and december["weeks"][-1]["capacity"] == 0
    fish = next(p for p in december["premises"] if p["premises_id"] == "PRM-1135")
    assert fish["change_of_operator"]["registry_shows_a_change"] is False
    november = post(client, "/inspection-programme/2026-11/figures", question("2026-11"))
    late = next(p for p in november["premises"] if p["premises_id"] == "PRM-1139")
    assert late["overdue_on_the_day_of_the_check"] is True and late["days_to_due"] == -112


def test_with_no_ground_the_table_puts_an_overdue_visit_before_one_with_none(client):
    f = post(client, "/inspection-programme/2026-11/figures", {"premises": []})
    late = next(p for p in f["premises"] if p["premises_id"] == "PRM-1139")
    assert late["place"] == 4 and "overdue" in late["place_sentence"]
    f = post(client, "/inspection-programme/2026-12/figures", {"premises": []})
    assert {p["place"] for p in f["premises"]} == {5}
    assert [t["premises_ids"] for t in f["ties"]] == [["PRM-1135", "PRM-1111"]]


def test_the_figures_name_every_id_not_held_and_every_paper_the_premises_does_not_hold(client):
    f = post(client, "/inspection-programme/2026-12/figures", {"premises": [
        {"premises_id": "PRM-1135", "grounds": [{"ground": "IPG-9", "paper_id": "IPP-6303"},
                                                {"ground": "IPG-1", "paper_id": "IPP-6301"},
                                                {"ground": "IPG-1", "paper_id": "IPP-6399"}]},
        {"premises_id": "PRM-1139", "grounds": []}]})
    assert set(f["ids_not_held"]) == {"IPG-9", "IPP-6399", "PRM-1139"}
    assert [x["paper_id"] for x in f["grounds_for_papers_not_held"]] == ["IPP-6301"]
    fish = next(p for p in f["premises"] if p["premises_id"] == "PRM-1135")
    assert fish["place"] == 5
    post(client, "/inspection-programme/2027-06/figures", {"premises": []}, 404)


def test_a_save_refuses_a_quote_not_in_the_paper_it_cites_and_changes_nothing(client):
    ok = "for the environmental health manager, the records disagree: settle them before the visits are booked"
    before = get(client, "/inspection-programme/2026-12/paper-texts")
    row = {"part": "Reasons", "what_the_records_show": "x", "quote": "By the evening we were both being sick",
           "source": "IPP-6301", "standing": "ground"}
    saved = post(client, "/inspection-due/2026-12/drafts", {"rows": [row], "proposal": ok, "drafted_by": "test"})
    assert saved["applied"] is True and saved["draft"]["rows"][0]["quote"] == row["quote"]
    said = post(client, "/inspection-due/2026-12/drafts", {"rows": [{**row, "quote": "We were all sick for a week"}],
                                                           "proposal": ok}, 422)
    assert "the quote of row 1 is not in a paper it cites" in said["detail"]
    said = post(client, "/inspection-due/2026-12/drafts", {"rows": [{**row, "source": "PBP-6152"}], "proposal": ok}, 422)
    assert "PBP-6152, which is not a paper of a premises listed in 2026-12" in said["detail"]
    post(client, "/inspection-due/2026-12/drafts", {"rows": [{**row, "standing": "booked"}], "proposal": ok}, 422)
    assert get(client, "/inspection-due/2026-12/drafts")["count"] == 1
    assert get(client, "/inspection-programme/2026-12/paper-texts") == before


def test_the_right_answers_are_served_by_no_operation(client):
    blob = client.get("/licensing/openapi.json", headers=H).text
    assert "right_answers" not in blob and "work_out_programme_figures" in blob
    for month in ANSWERS:
        read = client.get(f"/licensing/inspection-programme/{month}/paper-texts", headers=H).text
        assert '"order"' not in read and "proposal" not in read
