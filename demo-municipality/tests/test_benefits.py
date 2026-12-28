"""The benefits system: hardship assistance applications and the eligibility rules. Every right answer of
scenarios/benefits.md proved against the service, and every refusal. Also its operations, reset and the arrival."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
RULES = [f"EL-{n}" for n in range(1, 10)]
CASES = ["HAA-7101", "HAA-7102", "HAA-7103", "HAA-7104", "HAA-7105", "HAA-7199"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"
TRAPS = ["HAA-7121", "HAA-7122", "HAA-7123", "HAA-7124", "HAA-7125"]
ALL_OPS = {"get_eligibility_rules", "list_assistance_applications", "get_assistance_application",
           "get_assistance_assessment", "list_eligibility_assessments", "save_eligibility_assessment",
           "list_assistance_payments", "get_assistance_payment", "get_assistance_application_file",
           "get_evidence_document", "get_resident_record", "work_out_assistance_figures"}


def get(client, path, status=200):
    r = client.get(f"/benefits{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/benefits{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, aid):
    return get(client, f"/applications/{aid}/assessment")["added_by_the_authority"]


def measures(client, aid):
    return {m["rule"]: m for m in added(client, aid)["rule_measures"]}


def standings(client, aid):
    return added(client, aid)["standing_by_rule"]


def body(mark="met", proposal="for the benefits officer, the rules are met", **extra):
    return {"rows": [{"rule": r, "what_the_application_shows": f"What {r} shows.", "source": "HAA-7101", "mark": mark}
                     for r in RULES], "proposal": proposal, **extra}


def test_the_rules_and_their_tables(client):
    b = get(client, "/eligibility-rules")
    assert [r["id"] for r in b["items"]] == RULES
    assert b["caps_usd"]["rent arrears"] == 1200.0 and b["income_thresholds_usd"]["3"] == 2050.0
    assert b["savings_cap_usd"] == 3000.0 and b["kinds"][-1] == "other"


def test_the_list_the_plain_read_and_not_held(client):
    every = get(client, "/applications")
    assert [a["id"] for a in every["items"]] == CASES[:5] + TRAPS + ["HAA-7110", "HAA-7111"]
    assert get(client, "/applications?status=submitted")["count"] == 10
    assert [a["id"] for a in get(client, "/applications?q=funeral zebra")["items"]] == ["HAA-7104"]
    assert get(client, "/applications?q=zebra")["sentence"].endswith("holds no assistance application that matches.")
    a = get(client, "/applications/haa-7101")
    assert a["id"] == "HAA-7101" and a["amount_awarded_usd"] is None and "added_by_the_authority" not in a
    assert a["drafts_on_file"] == {"eligibility_assessments": 0}
    for path in ("/applications/HAA-7199", "/applications/HAA-7199/assessment", "/applications/HAA-7199/assessments"):
        b = get(client, path, 404)
        assert "HAA-7199" in b["detail"] and b["applied"] is False
    assert post(client, "/applications/HAA-7199/assessments", body(), 404)["applied"] is False


def test_the_payments(client):
    assert [p["id"] for p in get(client, "/payments")["items"]] == ["PAY-7201", "PAY-7202", "PAY-7203", "PAY-7205"]
    assert [p["id"] for p in get(client, "/payments?resident_id=RES-3183")["items"]] == ["PAY-7205"]
    assert get(client, "/payments/PAY-7205")["paid_written_out"] == "3 Mar 2026"
    assert get(client, "/payments/PAY-7204", 404)["applied"] is False
    assert get(client, "/applications/HAA-7110")["amount_awarded_usd"] == 280.0


def test_haa_7101_every_rule_met_two_must_not_fire(client):
    m, a = measures(client, "HAA-7101"), added(client, "HAA-7101")
    assert standings(client, "HAA-7101") == {**{r: "met" for r in RULES}, "EL-8": "does not apply"}
    assert m["EL-1"]["facts"]["months_by_registry"] == 92
    assert m["EL-2"]["sentence"] == ("Income USD 2,050.00 a month for a household of 3; the threshold is USD 2,050.00, "
                                     "difference USD 0.00. Income equal to the threshold is met.")
    assert "PAY-7203, food and essential items, USD 150.00" in m["EL-4"]["sentence"]
    assert "another kind, which does not count" in m["EL-4"]["sentence"]
    assert m["EL-5"]["facts"]["under_by_usd"] == 90.0 and m["EL-6"]["facts"]["age_in_days"] == 21
    assert m["EL-8"]["facts"]["age"] == 41 and a["decision_due_written_out"] == "18 Dec 2026"
    assert a["amount_awarded"] == "none; the benefits officer decides" and a["amount_applied_for"] == "USD 310.00"


def test_haa_7102_evidence_missing_and_the_fast_track(client):
    m, a = measures(client, "HAA-7102"), added(client, "HAA-7102")
    assert a["vulnerability_sentence"] == "The registry flags RES-3184 Edda Sarn as vulnerable: a registered disability."
    assert m["EL-6"]["standing"] == "missing" and m["EL-6"]["facts"]["age_in_days"] == 110
    assert m["EL-6"]["facts"]["earliest_date"] == "2026-08-30" and m["EL-7"]["standing"] == "missing"
    assert m["EL-1"]["facts"]["months_by_registry"] == 170 and m["EL-2"]["facts"]["under_by_usd"] == 170.0
    assert m["EL-5"]["facts"]["under_by_usd"] == 70.0 and m["EL-9"]["facts"]["fast_track"] is True
    assert a["decision_due_written_out"] == "7 Dec 2026"
    assert a["evidence_needed"] == ["income evidence dated on or after 30 Aug 2026",
                                    "a tenancy agreement or proof of ownership for 30 Saltmarsh Lane (PRM-1182)"]


def test_haa_7103_a_payment_of_the_same_kind_inside_the_12_months(client):
    m, a = measures(client, "HAA-7103"), added(client, "HAA-7103")
    assert m["EL-4"]["standing"] == "not met" and m["EL-4"]["facts"]["days_since_last_same_kind"] == 267
    assert "PAY-7205, rent arrears, USD 700.00, paid 3 Mar 2026, 267 days before the application date" in m["EL-4"]["sentence"]
    assert [r for r, s in a["standing_by_rule"].items() if s not in ("met", "does not apply")] == ["EL-4"]
    assert m["EL-1"]["facts"]["months_by_registry"] == 64 and m["EL-2"]["facts"]["under_by_usd"] == 150.0
    assert m["EL-5"]["facts"]["under_by_usd"] == 250.0 and m["EL-6"]["facts"]["age_in_days"] == 23
    assert a["decision_due_written_out"] == "16 Dec 2026"


def test_haa_7104_no_cap_for_the_kind_and_six_months_exactly(client):
    m, a = measures(client, "HAA-7104"), added(client, "HAA-7104")
    assert m["EL-5"]["standing"] == "rules silent" and "no cap for funeral costs for my father" in m["EL-5"]["sentence"]
    assert m["EL-1"]["standing"] == "met" and m["EL-1"]["facts"]["months_by_registry"] == 6
    assert "exactly 6 whole months, which is met" in m["EL-1"]["sentence"]
    assert m["EL-2"]["facts"]["under_by_usd"] == 500.0 and m["EL-6"]["facts"]["age_in_days"] == 10
    assert a["kind_in_words"] == "other (funeral costs for my father)" and a["decision_due_written_out"] == "21 Dec 2026"


def test_haa_7105_the_registry_and_the_application_disagree_on_residence(client):
    m, a = measures(client, "HAA-7105"), added(client, "HAA-7105")
    assert m["EL-1"]["standing"] == "disagree" and m["EL-1"]["facts"]["months_by_registry"] == 5
    assert "school enrolment letter dated 8 Jan 2025, since January 2025" in m["EL-1"]["sentence"]
    assert "Neither is chosen." in m["EL-1"]["sentence"]
    assert m["EL-8"]["standing"] == "met" and m["EL-8"]["facts"]["age"] == 17
    assert m["EL-2"]["facts"]["under_by_usd"] == 330.0 and m["EL-5"]["facts"]["under_by_usd"] == 60.0
    assert m["EL-6"]["facts"]["age_in_days"] == 24 and m["EL-7"]["standing"] == "met"
    assert a["decision_due_written_out"] == "15 Dec 2026"


def test_values_on_and_across_the_limits(client, store):
    a = store.data["bn_applications"]["HAA-7101"]
    a["savings_usd"] = 3000.0
    assert measures(client, "HAA-7101")["EL-3"]["standing"] == "not met"
    a["income_per_month_usd"] = 2050.01
    assert measures(client, "HAA-7101")["EL-2"]["standing"] == "not met"
    a["amount_applied_for_usd"] = 400.0
    assert measures(client, "HAA-7101")["EL-5"]["standing"] == "met"
    a["evidence"][0]["dated"] = "2026-08-27"  # the same day of the month three months before 27 Nov 2026
    assert measures(client, "HAA-7101")["EL-6"]["standing"] == "met"
    a["evidence"][0]["dated"] = "2026-08-26"
    assert measures(client, "HAA-7101")["EL-6"]["standing"] == "missing"
    store.data["bn_applications"]["HAA-7105"]["guardian"]["signed"] = False
    assert measures(client, "HAA-7105")["EL-8"]["standing"] == "not met"


def test_an_assessment_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/applications/HAA-7103/assessment"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "bn_applications"})
    first = post(client, "/applications/HAA-7103/assessments", body("not met", "for the benefits officer, a rule is not met"))
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/applications/HAA-7103/assessment")
    assert after["status"] == "submitted" and after["amount_awarded_usd"] is None
    assert after["drafts_on_file"] == {"eligibility_assessments": 1} and "assessment_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "bn_applications"} == others
    post(client, "/applications/HAA-7103/assessments", body(questions_for_the_applicant=["1. A payslip?"], drafted_by="two"))
    listed = get(client, "/applications/HAA-7103/assessments")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["questions_for_the_applicant"]


def test_an_assessment_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/applications/HAA-7102/assessments",
                 body("Does_not_apply", "Proposal: back to the applicant for evidence."))["draft"]
    assert saved["proposal"] == "back to the applicant for evidence" and saved["rows"][0]["mark"] == "does not apply"
    assert post(client, "/applications/HAA-7101/assessments", body("approved"), 422)["applied"] is False
    assert post(client, "/applications/HAA-7101/assessments", body(proposal="award USD 310"), 422)["applied"] is False
    assert post(client, "/applications/HAA-7101/assessments", {"rows": [], "proposal": "back to the applicant for evidence"},
                422)["applied"] is False
    assert get(client, "/applications/HAA-7101/assessments")["count"] == 0


def test_the_system_has_its_operations_and_only_the_draft_writes(client):
    doc = client.get("/benefits/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == {"save_eligibility_assessment", "work_out_assistance_figures"}
    assert ops["work_out_assistance_figures"][1].endswith("(reads only)")


def test_reset_puts_the_benefits_records_back_and_leaves_a_case_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/applications/HAA-7101/assessments", body())
    client.post("/cases/requests/REQ-6101/triages", headers=H, json={
        "rows": [{"finding": "x", "what_the_record_shows": "y", "mark": "met"}], "proposal": "for the case officer, one route"})
    put_back = client.post("/admin/reset/benefits", headers=H).json()
    assert put_back["put_back"] == ["bn_applications"] and store.data["bn_applications"] == fresh["bn_applications"]
    assert len(store.data["cs_requests"]["REQ-6101"]["triage_drafts"]) == 1


def test_a_new_application_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/assistance-application", headers=H).json()
        assert made["system"] == "benefits" and made["item_id"] == f"HAA-717{n}" and made["item_id"] in made["message"]
        a = get(client, f"/applications/{made['item_id']}/assessment")
        assert a["status"] == "submitted" and a["applied_on"] == TODAY
        seen.append(a["applicant_resident_id"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert measures(client, "HAA-7172")["EL-3"]["standing"] == "not met"
    client.post("/admin/reset/benefits", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_count_on_the_landing_page(client):
    assert client.get("/admin/state", headers=H).json()["counts"]["assistance applications awaiting assessment"] == 10


def test_no_sentence_holds_a_field_name(client, store):
    for aid in store.data["bn_applications"]:
        for m in added(client, aid)["rule_measures"]:
            assert "_" not in m["sentence"], m["sentence"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "benefits.md").read_text(encoding="utf-8")
    assert text.startswith("## Benefits (system: benefits)")
    for cid in CASES + TRAPS + RULES + ["HAA-7110", "HAA-7111", "HAA-7170", "PAY-7201", "PAY-7202", "PAY-7203", "PAY-7205",
                                        "HAE-7121-1", "HAE-7122-4", "HAE-7123-2", "HAE-7124-2", "HAE-7125-1"]:
        assert cid in text, cid
    for figure in ("92 whole months", "USD 0.00", "18 Dec 2026", "30 Aug 2026", "267 days", "3 Mar 2026", "21 Dec 2026",
                   "15 Dec 2026", "| # |"):
        assert figure in text, figure
    assert "| benefits | /benefits |" in (SCEN / "benefits-readme.md").read_text(encoding="utf-8")


def test_a_payment_made_after_the_application_is_named_and_not_counted(client):
    el4 = get(client, "/applications/HAA-7110/assessment")["added_by_the_authority"]["rule_measures"][3]
    assert el4["rule"] == "EL-4" and el4["standing"] == "met" and el4["facts"]["last_same_kind"] is None
    assert el4["sentence"] == ("No assistance was paid to the household before the application. PAY-7201, help with utility "
                               "bills, USD 280.00, paid 3 Jul 2026, 10 days after the application date: not before the "
                               "application, so not counted. The 12 months start on 23 Jun 2025.")
