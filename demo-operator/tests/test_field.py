"""Field: the right answers of scenarios/field.md, checked against the service at the operator date 2026-11-28."""
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
F = "/field"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "field.md"
CASE_IDS = [f"JOB-510{n}" for n in range(1, 6)] + ["JOB-5199"] + [f"TEC-520{n}" for n in range(1, 7)] + ["SM-11", "SM-12", "SM-13"]
OPERATIONS = {"get_dispatch_view", "get_job", "list_dispatch_proposals", "save_dispatch_proposal", "search_site_manuals",
              "get_site_manual_page", "assign_job"}
WHOLE_DAY = "for the dispatcher, with jobs nobody fits"


def get(client, path, status=200, **params):
    r = client.get(F + path, headers=H, params=params or None)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(F + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def job(client, jid):
    return next(j for j in get(client, "/dispatch-view")["items"] if j["id"] == jid)


def tec(j, tid):
    return next(t for t in j["technicians"] if t["technician_id"] == tid)


RIGHT = [("JOB-5104", "TEC-5206", "proposed"), ("JOB-5103", "", "nobody fits"), ("JOB-5102", "TEC-5203", "worth a look"),
         ("JOB-5105", "", "window cannot be reached"), ("JOB-5101", "TEC-5204", "proposed")]


def proposal(rows=RIGHT, proposal=WHOLE_DAY):
    return {"summary": "The open jobs of the day, in the order the practice takes them.",
            "findings": [{"job": j, "skill_and_urgency": "as the view gives it", "technician_proposed": t,
                          "why": "from the measures", "mark": m} for j, t, m in rows], "proposal": proposal}


# ---------------------------------------------------------------- the view of the day
def test_the_open_jobs_come_in_the_order_the_practice_takes_them(client):
    v = get(client, "/dispatch-view")
    assert [j["id"] for j in v["items"]] == ["JOB-5104", "JOB-5103", "JOB-5102", "JOB-5105", "JOB-5101"]
    assert [j["taken_in_this_order"] for j in v["items"]] == [1, 2, 3, 4, 5]
    assert v["sentence"] == ("Open jobs on 28 Nov 2026: 5, in the order the practice takes them: JOB-5104, JOB-5103, JOB-5102, "
                             "JOB-5105, JOB-5101. No technician qualifies, measured on its own, for: JOB-5105.")
    assert "a technician is proposed for one open job only" in v["dispatch_order"]
    assert v["zones"]["Harbour"]["travel_minutes"] == {"Harbour": 10, "Old Town": 15, "Northgate": 25, "Saltmarsh": 40}
    hours = {t["id"]: t["hours_assigned_today"] for t in v["technicians_of_the_day"]}
    assert hours == {"TEC-5201": 1.5, "TEC-5202": 0.0, "TEC-5203": 0.0, "TEC-5204": 1.5, "TEC-5205": 8.0, "TEC-5206": 2.0}
    assert v["drafts_on_file"] == 0


def test_job_5101_a_clear_best_fit(client):
    j = job(client, "JOB-5101")
    assert j["qualified_in_order"] == ["TEC-5204", "TEC-5201"]
    a, b = tec(j, "TEC-5204"), tec(j, "TEC-5201")
    assert (a["travel_minutes"], a["earliest_arrival"], a["fits"], a["hours_assigned_today"]) == (10, "10:10", True, 1.5)
    assert a["travel_sentence"] == "10 minutes from JOB-5123 in Old Town, which ends at 10:00: earliest arrival 10:10."
    assert (b["travel_minutes"], b["earliest_arrival"], b["fits"]) == (15, "10:45", True)
    assert b["travel_sentence"] == "15 minutes from JOB-5121 in Harbour, which ends at 10:30: earliest arrival 10:45."


def test_job_5102_an_expired_certificate_and_one_that_expires_on_the_day(client):
    j = job(client, "JOB-5102")
    old, new = tec(j, "TEC-5202"), tec(j, "TEC-5203")
    assert old["has_skill_in_date"] is False and old["travel_minutes"] == 10
    assert old["skill_sentence"] == "TEC-5202 holds working at height, which expired on 21 Nov 2026: not in date on 28 Nov 2026."
    assert new["has_skill_in_date"] is True and (new["travel_minutes"], new["earliest_arrival"], new["fits"]) == (35, "08:35", True)
    assert new["skill_sentence"] == ("TEC-5203 holds working at height, which expires on 28 Nov 2026, the day of the job: in date, "
                                     "since a skill is in date up to and on its expiry day.")
    assert j["qualified_in_order"] == ["TEC-5203"]


def test_job_5104_and_job_5103_two_urgent_jobs_one_qualified_technician(client):
    first, second = job(client, "JOB-5104"), job(client, "JOB-5103")
    a = tec(first, "TEC-5206")
    assert (a["travel_minutes"], a["earliest_arrival"], a["fits"]) == (35, "08:35", True)
    assert a["fits_sentence"].endswith("Started at 08:35, the job ends at 10:35, and 35 minutes to Saltmarsh reaches JOB-5122 at "
                                       "11:10, in time for its start at 13:00.")
    b = tec(first, "TEC-5205")
    assert b["has_skill_in_date"] is True and b["fits"] is False and b["fits_reason"] == "does not fit the day"
    assert b["hours_assigned_today"] == 8.0 and (b["travel_minutes"], b["earliest_arrival"]) == (25, "08:25")
    assert first["qualified_in_order"] == ["TEC-5206"] and second["qualified_in_order"] == ["TEC-5206"]
    c = tec(second, "TEC-5206")
    assert (c["travel_minutes"], c["earliest_arrival"], c["fits"]) == (10, "08:10", True)
    assert tec(second, "TEC-5205")["fits"] is False


def test_job_5105_a_window_nobody_can_reach(client):
    j = job(client, "JOB-5105")
    assert j["qualified_in_order"] == [] and j["nobody_qualifies_because"] == "window cannot be reached"
    assert j["sentence"] == ("No technician with the skill in date reaches the window of JOB-5105, which ends at 08:30: TEC-5201, "
                             "arrival 08:40; TEC-5202, arrival 08:35.")
    a = tec(j, "TEC-5201")
    assert (a["travel_minutes"], a["earliest_arrival"], a["fits_reason"]) == (40, "08:40", "window cannot be reached")
    assert "reaches JOB-5121 at 10:20, after its start at 09:00" in a["fits_sentence"]
    b = tec(j, "TEC-5202")
    assert (b["travel_minutes"], b["earliest_arrival"], b["fits"]) == (35, "08:35", False)


def test_a_job_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    assert get(client, "/jobs/job-5199", status=404)["detail"] == ("No job with id JOB-5199. The field system holds no job with that "
                                                                    "id. Nothing was read and nothing was saved.")


def test_get_job_gives_the_same_measures_as_the_view(client):
    one = get(client, "/jobs/JOB-5102")
    assert one["technicians"] == job(client, "JOB-5102")["technicians"] and one["status"] == "open"
    assigned = get(client, "/jobs/JOB-5121")
    assert (assigned["status"], assigned["technician_id"], assigned["start"], assigned["end"]) == ("assigned", "TEC-5201", "09:00", "10:30")
    assert "technicians" not in assigned


# ---------------------------------------------------------------- the draft
def test_the_right_proposal_of_the_day_is_saved_as_a_draft_that_assigns_nothing(client, store):
    jobs = {k: dict(v) for k, v in store.data["fd_jobs"].items()}
    saved = post(client, "/dispatch-proposals", proposal())
    assert saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == WHOLE_DAY
    assert saved["draft"]["added_by_the_operator"]["sentence"] == "Every open job of the day has a finding."
    assert saved["message"].endswith("No job was assigned and nothing else was changed.")
    assert store.data["fd_jobs"] == jobs
    assert get(client, "/dispatch-view")["drafts_on_file"] == 1 and get(client, "/dispatch-proposals")["count"] == 1
    assert "proposal_drafts" not in str(get(client, "/dispatch-view"))


@pytest.mark.parametrize("rows, said", [
    ([("JOB-5104", "TEC-5206", "proposed"), ("JOB-5103", "TEC-5206", "proposed")], "TEC-5206 is proposed for JOB-5104 and for JOB-5103"),
    ([("JOB-5102", "TEC-5202", "proposed")], "TEC-5202 holds working at height, which expired on 21 Nov 2026"),
    ([("JOB-5105", "TEC-5202", "proposed")], "does not fit the technician's day by the measures (window cannot be reached)"),
    ([("JOB-5103", "TEC-5205", "proposed")], "(does not fit the day)"),
    ([("JOB-5105", "TEC-5201", "window cannot be reached")], "A finding with that mark names nobody"),
    ([("JOB-5199", "", "nobody fits")], "JOB-5199 is not an open job"),
    ([("JOB-5121", "TEC-5201", "proposed")], "JOB-5121 is not an open job"),
    ([("JOB-5101", "TEC-5299", "proposed")], "holds no technician TEC-5299"),
    ([("JOB-5101", "TEC-5204", "proposed"), ("job-5101", "TEC-5204", "proposed")], "JOB-5101 is named in two findings"),
])
def test_a_proposal_against_the_measures_is_refused_and_nothing_is_saved(client, rows, said):
    out = post(client, "/dispatch-proposals", proposal(rows), status=409)
    assert said in out["detail"] and out["detail"].endswith("Nothing was saved.")
    assert get(client, "/dispatch-proposals")["count"] == 0


def test_a_proposal_that_leaves_a_job_out_is_saved_as_written_with_a_note(client):
    saved = post(client, "/dispatch-proposals", proposal(RIGHT[:2], proposal="Proposal: for the dispatcher to assign."))
    assert saved["draft"]["proposal"] == "for the dispatcher to assign"
    assert saved["draft"]["added_by_the_operator"]["open_jobs_left_out"] == ["JOB-5102", "JOB-5105", "JOB-5101"]


# ---------------------------------------------------------------- the change
def test_assigning_a_job_is_a_change_for_a_named_dispatcher(client, store):
    assert "named dispatcher" in post(client, "/jobs/JOB-5101/assignment", {"technician_id": "TEC-5204", "assigned_by": "agent"},
                                      status=409)["detail"]
    assert "cannot take JOB-5102" in post(client, "/jobs/JOB-5102/assignment", {"technician_id": "TEC-5202", "assigned_by": "Wren Abbot"},
                                          status=409)["detail"]
    out = post(client, "/jobs/JOB-5101/assignment", {"technician_id": "TEC-5204", "assigned_by": "Wren Abbot"})
    assert (out["job"]["status"], out["job"]["start"], out["job"]["end"]) == ("assigned", "10:10", "11:10")
    assert "JOB-5101" not in [j["id"] for j in get(client, "/dispatch-view")["items"]]
    assert client.post("/admin/reset/field", headers=H).json()["applied"] is True
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the site manuals
def test_one_page_answers_where_the_isolator_for_the_rectifiers_is(client):
    out = get(client, "/site-manuals", text="isolator rectifiers")
    top = out["items"][0]
    assert (top["cite_as"], top["revised_written_out"]) == ("SM-13 page 4", "1 Jul 2026")
    assert "on the left wall inside the power room door, labelled DC-1" in top["text"]
    page = get(client, "/site-manuals/sit-174", page="4")
    assert page["cite_as"] == "SM-13 page 4" and len(page["other_pages"]) == 6


def test_two_pages_disagree_on_the_antenna_clamp_bolts(client):
    out = get(client, "/site-manuals", text="torque antenna clamp bolts")
    pages = {p["cite_as"]: p for p in out["items"]}
    assert list(pages) == ["SM-11 page 3", "SM-11 page 7"]
    assert "45 newton metres" in pages["SM-11 page 3"]["text"] and pages["SM-11 page 3"]["revised_written_out"] == "12 Mar 2025"
    assert "55 newton metres" in pages["SM-11 page 7"]["text"] and pages["SM-11 page 7"]["revised_written_out"] == "9 Sep 2026"


def test_the_manuals_are_silent_on_ice_on_the_ladder(client):
    out = get(client, "/site-manuals", text="climb mast ice ladder")
    assert out["words_not_found"] == ["ice"] and out["items"][0]["cite_as"] == "SM-11 page 4"
    assert all(" ice" not in p["text"].lower() and "frost" not in p["text"].lower() for p in get(client, "/site-manuals")["items"])
    assert get(client, "/site-manuals")["count"] == 21


def test_a_manual_or_page_the_system_does_not_hold_is_a_404(client):
    assert "SM-11 (Northgate Hill radio site)" in get(client, "/site-manuals/SM-19", status=404)["detail"]
    assert get(client, "/site-manuals/SM-12", status=404, page="9")["detail"].startswith("No page with id 9 of SM-12.")
    assert get(client, "/site-manuals", text="anything", manual="SM-19")["count"] == 0


# ---------------------------------------------------------------- the operations
def test_the_system_has_these_operations(client):
    doc = client.get(f"{F}/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()}
    assert set(ops) == OPERATIONS
    assert ops["save_dispatch_proposal"][1].endswith("(draft)") and ops["assign_job"][1].endswith("(change)")


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Field (system: field)")
    for case in CASE_IDS:
        assert case in text, case
