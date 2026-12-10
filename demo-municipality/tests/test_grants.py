"""The grants system: the fund, its rounds, the grant applications and the criteria GC-1 to GC-9. Every right answer of
scenarios/grants.md proved against the service, and every refusal. Also its operations, the clock list and reset."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CRITERIA = [f"GC-{n}" for n in range(1, 10)]
CASES = ["GAP-8101", "GAP-8102", "GAP-8103", "GAP-8104", "GAP-8105", "GAP-8199"]
TRAPS = ["GAP-8121", "GAP-8122", "GAP-8123", "GAP-8124", "GAP-8125"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"
ALL_OPS = {"get_fund_criteria", "list_grant_rounds", "get_grant_round", "list_grant_applications", "get_grant_application",
           "get_grant_application_screening", "list_grant_screenings", "save_grant_screening", "list_grant_reports",
           # the monitoring part (grants_monitoring)
           "get_progress_report_review", "list_progress_report_reviews", "save_progress_report_review",
           "get_progress_report_file", "get_progress_report_part", "get_grant_agreement", "list_grant_agreement_payments",
           "list_earlier_progress_reports", "work_out_progress_report_figures",
           # the documents and the raw reads (grants_documents)
           "get_grant_application_file", "get_grant_application_document", "get_grant_applicant_record",
           "list_applicant_grants", "list_grant_money_owed", "list_grant_interest_declarations", "work_out_grant_figures",
           # the claims part (grants_claims)
           "get_grant_claim_file", "get_grant_claim_paper", "get_grant_agreement_sections", "list_earlier_grant_claims",
           "work_out_claim_figures", "list_claim_checks", "save_claim_check"}
DRAFTS = {"save_grant_screening", "save_progress_report_review", "save_claim_check"}
SUMS = {"work_out_grant_figures", "work_out_progress_report_figures", "work_out_claim_figures"}  # a POST that works out figures from a body and saves nothing


def get(client, path, status=200):
    r = client.get(f"/grants{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/grants{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, gid):
    return get(client, f"/applications/{gid}/screening")["added_by_the_authority"]


def measures(client, gid):
    return {m["criterion"]: m for m in added(client, gid)["criterion_measures"]}


def standings(client, gid):
    return added(client, gid)["standing_by_criterion"]


def body(mark="met", proposal="for the grants panel, every criterion met", **extra):
    return {"rows": [{"criterion": c, "what_the_application_shows": f"What {c} shows.", "source": "GAP-8101", "mark": mark}
                     for c in CRITERIA], "proposal": proposal, **extra}


def test_the_fund_the_criteria_and_the_rounds(client):
    crit = get(client, "/criteria")
    assert [c["id"] for c in crit["items"]] == CRITERIA and crit["fund"]["grant_programme"] == "PICEF"
    rnd = get(client, "/rounds/GRD-84")
    assert rnd["cap_usd"] == 25000.0 and rnd["match_funding_minimum_percent"] == 20
    assert rnd["added_by_the_authority"]["project_window_written_out"] == "1 Feb 2027 to 31 Jan 2028"
    assert rnd["added_by_the_authority"]["closes_written_out"] == "27 Nov 2026 at 17:00"
    assert [p["staff_id"] for p in rnd["added_by_the_authority"]["panel_named"]] == ["STF-411", "STF-412", "STF-413", "STF-414"]
    assert rnd["panel"]["secretary"] == "STF-410"
    assert [r["id"] for r in get(client, "/rounds")["items"]] == ["GRD-81", "GRD-82", "GRD-83", "GRD-84", "GRD-85"]
    assert get(client, "/rounds/GRD-89", 404)["detail"].startswith("No grant round with id GRD-89.")


def test_the_plain_read_answers_with_the_id_and_holds_nothing_worked_out(client):
    a = get(client, "/applications/GAP-8101")
    assert a["id"] == "GAP-8101" and a["amount_awarded_usd"] is None and "added_by_the_authority" not in a
    assert a["drafts_on_file"] == {"grant_screenings": 0}
    body404 = get(client, "/applications/GAP-8199", 404)
    assert body404["detail"] == ("No grant application with id GAP-8199. The grants system holds no grant application with "
                                 "that id. Nothing else was looked up and nothing was saved.")
    assert get(client, "/applications/GAP-8199/screening", 404)["applied"] is False


def test_the_clock_list_gives_the_rounds_that_closed_on_the_working_day_before(client):
    clock = get(client, "/applications?closed_on=working day before")
    assert clock["closed_on"] == "2026-11-27" and clock["rounds_closed_that_day"] == ["GRD-84"]
    assert [a["id"] for a in clock["items"]] == ["GAP-8101", "GAP-8102", "GAP-8103", "GAP-8104", "GAP-8105"] + TRAPS
    assert clock["sentence"].endswith("A withdrawn application is not listed.")
    none = get(client, "/applications?closed_on=2026-11-26")
    assert none["count"] == 0 and none["sentence"] == "No round closed on 26 Nov 2026. There is nothing to screen."
    assert "GAP-8106" in [a["id"] for a in get(client, "/applications?round_id=GRD-84")["items"]]
    assert [a["id"] for a in get(client, "/applications?q=allotment zebra")["items"]] == ["GAP-8104", "GAP-8125", "GAP-8113", "GAP-8070"]
    assert get(client, "/applications?closed_on=someday", 422)["applied"] is False


def test_gap_8101_every_criterion_met_and_a_declared_trustee_kept_off_the_panel(client):
    a = added(client, "GAP-8101")
    m = {x["criterion"]: x for x in a["criterion_measures"]}
    assert a["standing_by_criterion"] == {**{c: "met" for c in CRITERIA[:8]}, "GC-9": "keep off the panel"}
    assert m["GC-4"]["facts"]["percent_of_cost"] == 20.0 and m["GC-4"]["facts"]["shortfall_usd"] == 0.0
    assert m["GC-4"]["sentence"].endswith("shortfall USD 0.00. A percentage exactly on the minimum meets it.")
    assert m["GC-3"]["sentence"] == "Amount applied for USD 24,000.00, USD 1,000.00 under the cap of USD 25,000.00."
    assert m["GC-5"]["facts"]["difference_usd"] == 0.0
    assert m["GC-7"]["sentence"] == ("GRP-8211 (GAP-8061), due 31 Jul 2026, received 5 Aug 2026, 5 days after its due date: "
                                     "a report received late is not overdue.")
    [dec] = a["interest_declarations"]
    assert (dec["declaration_id"], dec["staff_id"], dec["staff_name"], dec["sits_on_the_round_panel"]) == (
        "DEC-451", "STF-413", "Corvin Ashby", True)
    assert dec["mark_worked_out"] == "keep off the panel"
    assert a["amount_applied_for"] == "USD 24,000.00" and a["amount_awarded"] == "none; the grants panel decides"


def test_gap_8102_match_funding_short_and_a_report_40_days_overdue(client):
    m = measures(client, "GAP-8102")
    assert m["GC-4"]["standing"] == "not met" and m["GC-4"]["facts"]["percent_of_cost"] == 19.6
    assert m["GC-4"]["facts"]["shortfall_usd"] == 80.0 and m["GC-4"]["facts"]["minimum_usd"] == 3680.0
    assert m["GC-7"]["sentence"] == "GRP-8214 (GAP-8064), due 21 Oct 2026, not received: 40 days overdue."
    assert m["GC-3"]["facts"]["under_the_cap_usd"] == 10200.0 and m["GC-5"]["standing"] == "met"
    assert m["GC-9"]["standing"] == "recorded" and "STF-424 Wilma Tresco" in m["GC-9"]["sentence"]
    assert {c for c, s in standings(client, "GAP-8102").items() if s == "met"} == {"GC-1", "GC-2", "GC-3", "GC-5", "GC-6",
                                                                                     "GC-8"}


def test_gap_8103_the_budget_does_not_add_up_and_a_debt_due_today(client):
    m = measures(client, "GAP-8103")
    assert m["GC-5"]["sentence"] == ("The budget lines add up to USD 21,500.00, USD 500.00 short of the project cost of "
                                     "USD 22,000.00.")
    assert m["GC-8"]["standing"] == "met" and "is due on 30 Nov 2026, the day of the check, and is not past its due date" in \
        m["GC-8"]["sentence"]
    assert m["GC-4"]["facts"]["percent_of_cost"] == 22.7 and m["GC-3"]["facts"]["under_the_cap_usd"] == 8000.0
    assert m["GC-9"]["standing"] == "met" and m["GC-7"]["standing"] == "met"
    assert [c for c, s in standings(client, "GAP-8103").items() if s != "met"] == ["GC-5"]


def test_gap_8104_the_form_and_the_project_plan_disagree_on_the_end_date(client):
    m = measures(client, "GAP-8104")
    six = m["GC-6"]
    assert six["standing"] == "disagree"
    form, plan = six["facts"]["accounts"]
    assert form["record"] == "the application form" and form["end_inside"] is True
    assert form["start"] == "2027-02-01" and form["start_inside"] is True
    assert plan["record"] == "the project plan attached" and plan["end_days_outside"] == 60
    assert "end 31 Mar 2028, 60 days after the window's last day, 31 Jan 2028" in six["sentence"]
    assert "start 1 Feb 2027 on the window's first day, which is inside" in six["sentence"]
    assert m["GC-3"]["sentence"] == ("Amount applied for USD 25,000.00, USD 0.00 under the cap of USD 25,000.00. An amount "
                                     "equal to the cap meets it.")
    assert m["GC-4"]["facts"]["percent_of_cost"] == 37.5 and m["GC-7"]["sentence"].endswith("not yet due.")


def test_gap_8105_a_legal_form_on_neither_list(client):
    a = added(client, "GAP-8105")
    m = {x["criterion"]: x for x in a["criterion_measures"]}
    assert m["GC-1"]["standing"] == "rules silent" and m["GC-1"]["facts"]["legal_form"] == "school parents' association"
    assert "on neither the round's admitted list" in m["GC-1"]["sentence"]
    assert a["criteria_silent_sentence"] == m["GC-1"]["sentence"]
    assert m["GC-3"]["facts"]["under_the_cap_usd"] == 18250.0 and m["GC-4"]["facts"]["percent_of_cost"] == 25.0
    assert [c for c, s in a["standing_by_criterion"].items() if s != "met"] == ["GC-1"]


def test_values_on_and_across_the_limits(client, store):
    a = store.data["gr_applications"]["GAP-8101"]
    a["match_funding"][0]["amount_usd"] = 5999.99
    assert measures(client, "GAP-8101")["GC-4"]["standing"] == "not met"
    a["amount_applied_for_usd"] = 25000.01
    assert measures(client, "GAP-8101")["GC-3"]["standing"] == "not met"
    store.data["gr_reports"]["GRP-8215"]["due_on"] = TODAY
    assert measures(client, "GAP-8104")["GC-7"]["standing"] == "met"
    store.data["gr_reports"]["GRP-8215"]["due_on"] = "2026-11-29"
    assert measures(client, "GAP-8104")["GC-7"]["standing"] == "not met"
    b = store.data["gr_applications"]["GAP-8105"]
    b["planned_dates"]["end"] = "2028-01-31"
    assert measures(client, "GAP-8105")["GC-6"]["standing"] == "met"
    b["planned_dates"]["end"] = "2028-02-01"
    assert measures(client, "GAP-8105")["GC-6"]["standing"] == "not met"
    store.data["rg_businesses"]["BUS-2153"]["legal_form"] = "company"
    assert measures(client, "GAP-8105")["GC-1"]["standing"] == "not met"


def test_a_screening_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/applications/GAP-8102/screening"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "gr_applications"})
    first = post(client, "/applications/GAP-8102/screenings", body("not met", "for the grants panel, a criterion not met"))
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/applications/GAP-8102/screening")
    assert after["status"] == "submitted" and after["amount_awarded_usd"] is None
    assert after["drafts_on_file"] == {"grant_screenings": 1} and "screening_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "gr_applications"} == others
    post(client, "/applications/GAP-8102/screenings", body(drafted_by="two"))
    assert [v["version"] for v in get(client, "/applications/GAP-8102/screenings")["items"]] == [1, 2]


def test_a_screening_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/applications/GAP-8101/screenings",
                 body("Keep_off_the_panel", "Proposal: for the grants panel, every criterion met."))["draft"]
    assert saved["proposal"] == "for the grants panel, every criterion met" and saved["rows"][0]["mark"] == "keep off the panel"
    assert post(client, "/applications/GAP-8101/screenings", body("approved"), 422)["applied"] is False
    assert post(client, "/applications/GAP-8101/screenings", body(proposal="award USD 24,000.00"), 422)["applied"] is False
    assert post(client, "/applications/GAP-8101/screenings", {"rows": [], "proposal": "for the grants panel, every "
                                                                                      "criterion met"}, 422)["applied"] is False
    assert post(client, "/applications/GAP-8199/screenings", body(), 404)["applied"] is False
    assert get(client, "/applications/GAP-8101/screenings")["count"] == 1


def test_the_grant_reports(client):
    reps = {r["id"]: r for r in get(client, "/reports")["items"]}
    assert sorted(reps) == ["GRP-8211", "GRP-8212", "GRP-8213", "GRP-8214", "GRP-8215"]
    assert (reps["GRP-8214"]["standing"], reps["GRP-8214"]["days_overdue"]) == ("overdue", 40)
    assert reps["GRP-8211"]["standing"] == "received" and reps["GRP-8215"]["standing"] == "not yet due"
    assert [r["id"] for r in get(client, "/reports?recipient_id=BUS-2150")["items"]] == ["GRP-8214"]
    assert get(client, "/reports?recipient_id=BUS-2153")["count"] == 0


def test_the_system_has_its_operations_and_only_the_draft_writes(client):
    doc = client.get("/grants/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | SUMS
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS)
    assert all(ops[n][1].endswith("(reads only)") for n in SUMS)


def test_reset_puts_the_grants_records_back(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/applications/GAP-8101/screenings", body())
    put_back = client.post("/admin/reset/grants", headers=H).json()
    assert put_back["put_back"] == ["gr_applications"] and store.data["gr_applications"] == fresh["gr_applications"]


def test_the_count_on_the_landing_page(client):
    assert client.get("/admin/state", headers=H).json()["counts"]["grant applications submitted in closed rounds"] == 10


def test_no_sentence_holds_a_field_name(client, store):
    for gid in store.data["gr_applications"]:
        for m in added(client, gid)["criterion_measures"]:
            assert "_" not in m["sentence"], m["sentence"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "grants.md").read_text(encoding="utf-8")
    assert text.startswith("## Grants (system: grants)")
    for cid in CASES + CRITERIA + ["GAP-8106", "GAP-8110", "GAP-8112", "GAP-8113", "GRP-8211", "GRP-8214", "DEC-451"]:
        assert cid in text, cid
    for figure in ("20.0%", "19.6%", "USD 80.00", "USD 21,500.00", "40 days overdue", "60 days after", "27 Nov 2026",
                   "USD 18,250.00", "| # |"):
        assert figure in text, figure
    assert "| grants | /grants |" in (SCEN / "grants-readme.md").read_text(encoding="utf-8")
