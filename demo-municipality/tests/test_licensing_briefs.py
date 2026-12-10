"""The licensing system, the papers of a premises before a visit: the raw reads, the figures worked out from what a
reader found, and the save of a brief that refuses a quote not in its paper. Every figure of the right answers in
scenarios/licensing-visits.md proved against the service."""
import json
from datetime import date

from conftest import H, TODAY
from municipality_demo.seed_licensing_briefs import right_answers

ANSWERS = right_answers(date.fromisoformat(TODAY))


def get(client, path, status=200, params=None):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(bid):
    a = ANSWERS[bid]
    return {"findings": [{"paper_id": p, "date_as_written": d, "heading": h} for p, d, _, h in a["findings"]],
            "follow_ups": [{"paper_id": p, "date_as_written": d, "record_id": r} for p, d, _, r in a["open"]]}


def test_the_booking_lists_its_papers_in_date_order_with_no_text(client):
    b = get(client, "/inspection-bookings/INB-5707/papers")
    assert b["premises_id"] == "PRM-1139" and b["paper_count"] == 5 and b["licences_at_the_premises"] == ["LIC-5207"]
    assert [p["id"] for p in b["papers"]] == ["PBP-6161", "PBP-6162", "PBP-6163", "PBP-6164", "PBP-6165"]
    assert all("text" not in p for p in b["papers"]) and "added_by_the_authority" not in b
    assert [p["dated"] for p in b["papers"]] == sorted(p["dated"] for p in b["papers"])


def test_a_paper_and_a_run_of_papers_give_the_text_as_written(client):
    p = get(client, "/premises-papers/PBP-6152")
    assert p["kind"] == "inspection report" and "went for my leg" in p["text"] and p["premises_id"] == "PRM-1130"
    run = get(client, "/inspection-bookings/INB-5703/paper-texts", params={"first": 2, "last": 3})
    assert [x["number"] for x in run["papers"]] == [2, 3] and all(x["text"] for x in run["papers"])
    assert len(get(client, "/inspection-bookings/INB-5703/paper-texts")["papers"]) == 6
    get(client, "/premises-papers/PBP-6999", 404)
    assert "INB-5799" in get(client, "/inspection-bookings/INB-5799/paper-texts", 404)["detail"]


def test_no_read_says_what_matters_or_serves_the_right_answers(client):
    text = json.dumps([get(client, f"/inspection-bookings/{b}/paper-texts") for b in ANSWERS]).lower()
    for word in ("recurs", "risk to the inspector", "set aside", "another premises", "proposal", "right answer"):
        assert word not in text, word


def test_the_licence_conditions_and_the_follow_ups_recorded_open(client):
    lic = get(client, "/licence-conditions/LIC-5201")
    assert [c["id"] for c in lic["conditions"]] == ["LIC-5201-C1", "LIC-5201-C2"]
    assert get(client, "/licence-conditions/LIC-5207")["conditions"] == []
    get(client, "/licence-conditions/LIC-5999", 404)
    ups = get(client, "/premises-follow-ups", params={"premises_id": "PRM-1130"})
    assert [x["id"] for x in ups["items"]] == ["PFU-6221", "PFU-6222"]
    assert get(client, "/premises-follow-ups", params={"premises_id": "PRM-1139"})["count"] == 0  # recorded as closed


def test_the_figures_count_a_heading_in_the_period_and_leave_one_a_day_outside(client):
    f = post(client, "/inspection-bookings/INB-5703/figures", question("INB-5703"))
    assert f["period_starts_written_out"] == "4 Dec 2024" and f["ids_not_held"] == []
    heads = {h["heading"]: h for h in f["headings"]}
    assert heads["IS-11"]["recurs"] and heads["IS-11"]["count_in_the_period"] == 2
    assert not heads["IS-12"]["recurs"] and heads["IS-12"]["count_in_the_period"] == 1
    assert f["findings"][0]["date_written_out"] == "26 Nov 2024" and f["findings"][0]["in_the_period"] is False
    cond = f["licences"][0]["conditions"][0]
    assert cond["condition_id"] == "LIC-5201-C1" and cond["falls_due_written_out"] == "4 Dec 2026"
    f = post(client, "/inspection-bookings/INB-5701/figures", question("INB-5701"))
    assert [h["heading"] for h in f["headings"] if h["recurs"]] == ["IS-3"]
    assert f["findings"][0]["days_before_the_visit"] == 639


def test_the_figures_give_a_follow_up_past_its_date_and_the_record_beside_it(client):
    f = post(client, "/inspection-bookings/INB-5707/figures", question("INB-5707"))
    u = f["follow_ups"][0]
    assert u["past_on_the_day_booked_for"] and u["days_past"] == 256 and u["record_status"] == "closed"
    assert f["licences"][0]["expires_before_the_visit"] is True
    f = post(client, "/inspection-bookings/INB-5701/figures", question("INB-5701"))
    assert f["follow_ups"][0]["days_past"] == 1 and [r["id"] for r in f["recorded_follow_ups_open"]] == ["PFU-6201"]


def test_the_figures_name_every_id_not_held_and_a_date_not_on_its_paper(client):
    f = post(client, "/inspection-bookings/INB-5701/figures", {
        "findings": [{"paper_id": "PBP-6111", "date_as_written": "2 December 2025", "heading": "IS-99"},
                     {"paper_id": "PBP-6101", "date_as_written": "1 March 2025", "heading": "IS-3"}],
        "follow_ups": [{"paper_id": "PBP-6105", "date_as_written": "", "record_id": "PFU-6999"}]})
    assert f["ids_not_held"] == ["PBP-6111", "IS-99", "PFU-6999"]
    assert "are not on PBP-6101" in f["findings"][1]["sentence"] and "gives no date" in f["follow_ups"][0]["sentence"]
    assert f["business"]["agree"] is True
    assert post(client, "/inspection-bookings/INB-5704/figures", {})["business"]["agree"] is False
    post(client, "/inspection-bookings/INB-5799/figures", {}, 404)


def test_the_save_refuses_a_quote_not_in_its_paper_or_a_paper_of_another_premises(client):
    ok = "for the inspector, the brief is ready, with findings to check again"
    row = {"part": "Look at first", "what_the_records_show": "The cabinet was warm.", "standing": "look first",
           "source": "PBP-6104", "quote": "The deli counter cabinet was at 11.2 °C"}
    before = get(client, "/inspection-bookings/INB-5701/drafts")["count"]
    post(client, "/inspection-bookings/INB-5701/drafts", {"rows": [{**row, "quote": "The cabinet was at 12 °C"}],
                                                          "proposal": ok}, 422)
    post(client, "/inspection-bookings/INB-5701/drafts", {"rows": [{**row, "source": "PBP-6111"}], "proposal": ok}, 422)
    post(client, "/inspection-bookings/INB-5701/drafts", {"rows": [{**row, "source": "-"}], "proposal": ok}, 422)
    assert get(client, "/inspection-bookings/INB-5701/drafts")["count"] == before
    saved = post(client, "/inspection-bookings/INB-5701/drafts", {"rows": [row], "proposal": ok})
    assert saved["applied"] is True and saved["draft"]["rows"][0]["quote"] == row["quote"]
    risk = "for the inspector, a risk to the inspector: read it before the visit"
    assert post(client, "/inspection-bookings/INB-5706/drafts", {"rows": [{**row, "source": "-", "quote": ""}],
                                                                 "proposal": risk})["draft"]["proposal"] == risk
