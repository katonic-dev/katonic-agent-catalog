"""The licensing system, part 1: business licence applications and the licence rules. Every right answer of
scenarios/licensing.md proved against the service, and every refusal. Also the whole system's operations, reset and
the licence-application arrival."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from municipality_demo.systems.licensing_enforcement_file import OPERATIONS as ENFORCEMENT_FILE_OPS
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
RULES = [f"LR-{n}" for n in range(1, 10)]
CASES = ["LAP-5101", "LAP-5102", "LAP-5103", "LAP-5104", "LAP-5105", "LAP-5199"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "licensing.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "licensing-readme.md"
ALL_OPS = {
    "get_licence_rules", "list_licence_applications", "get_licence_application", "get_licence_application_check",
    "list_licence_application_checks", "save_licence_application_check",
    "get_building_rules", "list_building_permit_applications", "get_building_permit_review", "list_building_permit_reviews",
    "save_building_permit_review",
    "get_inspection_standard", "list_inspection_reports", "get_inspection_report_review", "list_inspection_follow_ups",
    "save_inspection_follow_up",
    "get_renewal_rules", "get_licence", "list_licences_for_renewal", "get_licence_renewal", "list_renewal_lists",
    "save_renewal_list",
    "get_enforcement_case_file", "list_enforcement_case_files", "save_enforcement_case_file",
    "get_pre_inspection_brief", "list_pre_inspection_briefs", "save_pre_inspection_brief",
    "get_permit_drawings", "list_drawing_figure_drafts", "save_drawing_figures",
    "get_inspection_due_list", "list_inspection_due_lists", "save_inspection_due_list",
    "get_premises_complaints", "list_complaint_reviews", "save_complaint_review",
    "get_licence_application_file", "get_application_document", "get_business_record", "list_money_owed_records",
    "list_person_licences", "list_premises_inspections", "work_out_licence_figures",
    "get_permit_application_file", "get_permit_sheet", "get_permit_document", "get_permit_objection", "get_permit_premises",
    "get_building_rule_matters", "work_out_permit_figures"} | ENFORCEMENT_FILE_OPS
DRAFTS = {"save_licence_application_check", "save_building_permit_review", "save_inspection_follow_up", "save_renewal_list",
          "save_enforcement_case_file", "save_pre_inspection_brief", "save_drawing_figures",
          "save_inspection_due_list", "save_complaint_review"}
SUMS = {"work_out_licence_figures", "work_out_permit_figures", "read_enforcement_texts", "work_out_enforcement_figures"}  # a POST that works out figures from a body and saves nothing
ALL_OPS.update({"get_inspection_report_as_filed", "get_inspection_report_part", "get_inspected_premises", "work_out_inspection_figures"}); SUMS.add("work_out_inspection_figures")  # the inspection report as filed, for a reader
ALL_OPS |= {"get_inspection_booking_papers", "get_premises_paper", "read_premises_papers", "get_licence_conditions", "list_premises_follow_ups", "work_out_brief_figures"}
SUMS |= {"work_out_brief_figures"}
ALL_OPS |= {"get_programme_due_list", "list_papers_since_inspection", "read_papers_since_inspection", "read_programme_papers", "get_inspection_programme_policy", "work_out_programme_figures"}; SUMS |= {"work_out_programme_figures"}
ALL_OPS |= {"list_renewal_month", "get_renewal_file", "get_renewal_file_part", "get_renewal_business", "get_renewal_rules_text", "read_renewal_files", "work_out_renewal_figures", "list_renewal_notice_drafts", "save_renewal_notices"}
SUMS |= {"read_renewal_files", "work_out_renewal_figures"}; DRAFTS |= {"save_renewal_notices"}  # the renewal files, for a reader
from municipality_demo.systems.licensing_complaint_file import OPERATIONS as COMPLAINT_FILE_OPS; ALL_OPS |= COMPLAINT_FILE_OPS; SUMS |= {"read_premises_file_texts", "work_out_complaint_figures"}  # the premises licences as written, for a reader of the complaints
from municipality_demo.systems.licensing_preapp import OPERATIONS as PREAPP_OPS; ALL_OPS |= PREAPP_OPS; SUMS |= {"work_out_preapp_figures"}; DRAFTS |= {"save_preapp_note"}  # questions asked before an application
from municipality_demo.systems.licensing_setup import OPERATIONS as SETUP_OPS; ALL_OPS |= SETUP_OPS; SUMS |= {"work_out_setup_figures"}; DRAFTS |= {"save_setup_pack"}  # a resident who opens a business
TRAPS = ["LAP-5121", "LAP-5122", "LAP-5123", "LAP-5124"]


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, aid):
    return get(client, f"/licence-applications/{aid}/check")["added_by_the_authority"]


def measures(client, aid):
    return {m["rule"]: m for m in check(client, aid)["rule_measures"]}


def body(mark="met", proposal="for the licensing officer to decide, every rule met", **extra):
    return {"rows": [{"rule": r, "what_the_application_shows": f"What {r} shows.", "source": "LAP-5101", "mark": mark}
                     for r in RULES], "proposal": proposal, **extra}


# ------------------------------------------------------------------ rules, list, not held
def test_the_rules_and_their_tables(client):
    b = get(client, "/licence-rules")
    assert [r["id"] for r in b["items"]] == RULES
    assert b["licence_kinds"] == ["food business licence", "general trading licence", "light industrial licence"]
    assert b["fee_table"]["food business licence"][1] == {"band": "101 to 250 square metres", "fee_usd": 640}
    assert b["zones_allowed"]["light industrial licence"] == ["commercial", "industrial"]


def test_the_list_and_a_search_that_matches_any_word(client):
    every = get(client, "/licence-applications")
    assert [a["id"] for a in every["items"]] == CASES[:5] + ["LAP-5110", "LAP-5111", "LAP-5112"] + TRAPS
    assert all(a["drafts_on_file"] == {"licence_application_checks": 0} and "added_by_the_authority" not in a
               for a in every["items"])
    assert [a["id"] for a in get(client, "/licence-applications?q=bakery takeaway zebra")["items"]] == ["LAP-5102", "LAP-5103"]
    none = get(client, "/licence-applications?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The licensing system holds no "
                                                       "licence application that matches.")
    assert get(client, "/licence-applications?status=Awaiting check")["count"] == 12


def test_the_plain_read_answers_with_the_id(client):
    a = get(client, "/licence-applications/lap-5101")
    assert a["id"] == "LAP-5101" and a["fee_paid_usd"] == 640 and "added_by_the_authority" not in a


def test_an_application_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/licence-applications/LAP-5199", "/licence-applications/LAP-5199/check",
                 "/licence-applications/LAP-5199/checks"):
        b = get(client, path, 404)
        assert b["detail"] == ("No licence application with id LAP-5199. The licensing system holds no licence application "
                               "with that id. Nothing else was looked up and nothing was saved.") and b["applied"] is False
    assert "nothing was saved" in post(client, "/licence-applications/LAP-5199/checks", body(), 404)["detail"]


# ------------------------------------------------------------------ the five cases
def test_lap_5101_the_certificate_is_out_of_date_and_only_lr1_is_not_met(client):
    added = check(client, "LAP-5101")
    assert added["standing_by_rule"] == {**{r: "met" for r in RULES}, "LR-1": "not met"}
    m = {x["rule"]: x for x in added["rule_measures"]}
    assert m["LR-1"]["sentence"] == ("LAP-5101: The food hygiene certificate of the person in charge expired on 12 Nov 2026, "
                                     "before the day of the check, 30 Nov 2026.")
    assert m["LR-3"]["sentence"] == ("PRM-1104 is in the heritage area and holds heritage consent HC-1104-A for restaurant use, "
                                     "issued 3 Aug 2026.")
    assert m["LR-7"]["facts"]["latest_passed"] == "INR-5421"
    assert m["LR-8"]["facts"]["readings"][0]["band"] == "101 to 250 square metres" and m["LR-8"]["facts"]["readings"][0]["fee_usd"] == 640
    assert "OWE-1501" in m["LR-5"]["sentence"] and "It does not count." in m["LR-5"]["sentence"]
    assert [x["in_date"] for x in added["documents_measured"]] == [True, True, True, False, None]


def test_lap_5102_two_rules_that_must_not_fire(client):
    added = check(client, "LAP-5102")
    assert added["standing_by_rule"] == {r: "met" for r in RULES}
    m = {x["rule"]: x for x in added["rule_measures"]}
    assert m["LR-5"]["sentence"] == ("No money owed by the business or its owner is unpaid past its due date. OWE-1503, an "
                                     "unpaid fee of USD 85, is due on 30 Nov 2026, the day of the check, and is not past its "
                                     "due date. It does not count.")
    assert m["LR-6"]["sentence"] == ("LIC-5240 of BUS-2122 Cinder Lane Cafe was revoked on 29 Nov 2024, 1 day before the "
                                     "window. The window of 24 months starts on 30 Nov 2024. It does not count.")
    assert m["LR-6"]["facts"]["window_starts"] == "2024-11-30"
    assert added["owner_licences"][0]["id"] == "LIC-5240" and added["owner_licences"][0]["status"] == "revoked"


def test_a_revocation_on_the_first_day_of_the_window_counts(client, store):
    store.data["lc_licences"]["LIC-5240"]["revoked_on"] = "2024-11-30"
    m = measures(client, "LAP-5102")["LR-6"]
    assert m["standing"] == "not met" and m["facts"]["revocations_inside"] == ["LIC-5240"]


def test_a_debt_one_day_past_due_counts(client, store):
    store.data["rg_money_owed"]["OWE-1503"]["due_on"] = "2026-11-29"
    m = measures(client, "LAP-5102")["LR-5"]
    assert m["standing"] == "not met" and m["sentence"] == ("OWE-1503, an unpaid fee of USD 85 due 29 Nov 2026, is unpaid and "
                                                            "1 day past its due date.")


def test_a_document_expiring_on_the_day_of_the_check_is_in_date(client, store):
    store.data["lc_licence_applications"]["LAP-5101"]["documents"][3]["expires_on"] = TODAY
    assert measures(client, "LAP-5101")["LR-1"]["standing"] == "met"


def test_lap_5103_zone_debt_and_inspection_not_met(client):
    added = check(client, "LAP-5103")
    assert added["standing_by_rule"] == {**{r: "met" for r in RULES}, "LR-2": "not met", "LR-5": "not met", "LR-7": "not met"}
    m = {x["rule"]: x for x in added["rule_measures"]}
    assert m["LR-5"]["sentence"] == "OWE-1505, a fine of USD 600 due 2 Oct 2026, is unpaid and 59 days past its due date."
    assert m["LR-7"]["sentence"].startswith("No passed inspection of PRM-1111 is held.")
    assert m["LR-8"]["facts"]["readings"][0]["fee_usd"] == 420
    assert added["inspections_of_the_premises"] == []


def test_lap_5104_the_form_and_the_floor_plan_disagree(client):
    added = check(client, "LAP-5104")
    assert added["standing_by_rule"] == {**{r: "met" for r in RULES}, "LR-8": "disagree"}
    lr8 = {x["rule"]: x for x in added["rule_measures"]}["LR-8"]
    assert [(r["floor_area_sqm"], r["fee_usd"], r["short_by_usd"]) for r in lr8["facts"]["readings"]] == [(240, 380, 0),
                                                                                                          (262, 560, 180)]
    assert lr8["sentence"].endswith("by the floor plan attached, 262 square metres, band over 250 square metres and USD 560, "
                                    "short by USD 180. Neither figure is chosen.")


def test_two_areas_in_the_same_band_are_met(client, store):
    store.data["lc_licence_applications"]["LAP-5104"]["documents"][3]["floor_area_sqm"] = 248
    m = measures(client, "LAP-5104")["LR-8"]
    assert m["standing"] == "met" and "gives 248 square metres, in the same band" in m["sentence"]


def test_lap_5105_the_rules_do_not_cover_it(client):
    added = check(client, "LAP-5105")
    silent = ["LR-1", "LR-2", "LR-3", "LR-7", "LR-8", "LR-9"]
    assert added["standing_by_rule"] == {r: ("rules silent" if r in silent else "met") for r in RULES}
    m = {x["rule"]: x for x in added["rule_measures"]}
    assert m["LR-1"]["sentence"] == ("The licence rules name no licence kind called market stall food licence, so they list "
                                     "no documents for it.")
    assert m["LR-9"]["sentence"] == ("LAP-5105 names no premises the registry holds (a stall at the Ferry Row street market), "
                                     "and the registry holds no premises for BUS-2124, so the rule has nothing to compare.")
    assert added["premises"] is None and added["standings_sentence"] == (
        "Met: LR-4, LR-5 and LR-6. Not met: none. Disagree: none. Rules silent: LR-1, LR-2, LR-3, LR-7, LR-8 and LR-9.")


def test_the_plain_applications_meet_every_rule(client):
    for aid in ("LAP-5110", "LAP-5111", "LAP-5112"):
        assert check(client, aid)["standing_by_rule"] == {r: "met" for r in RULES}, aid


def test_another_applicant_than_the_owner_and_another_premises_are_not_met(client, store):
    rec = store.data["lc_licence_applications"]["LAP-5110"]
    rec["applicant_resident_id"], rec["premises_id"] = "RES-3145", "PRM-1145"
    m = measures(client, "LAP-5110")
    assert m["LR-4"]["standing"] == "not met" and m["LR-9"]["standing"] == "not met"


# ------------------------------------------------------------------ drafts
def test_a_check_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/licence-applications/LAP-5104/check"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "lc_licence_applications"})
    first = post(client, "/licence-applications/LAP-5104/checks",
                 body("disagree", "for the licensing officer, the records disagree"))
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/licence-applications/LAP-5104/check")
    assert after["status"] == "awaiting check" and after["drafts_on_file"] == {"licence_application_checks": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before and "check_drafts" not in after
    assert {k: v for k, v in store.data.items() if k != "lc_licence_applications"} == others
    post(client, "/licence-applications/LAP-5104/checks", body("disagree", "for the licensing officer, the records disagree",
                                                               drafted_by="reviewer two"))
    listed = get(client, "/licence-applications/LAP-5104/checks")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "reviewer two"


def test_a_check_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/licence-applications/LAP-5101/checks",
                 body("Not_Met", "Proposal: back to the applicant for documents."))["draft"]
    assert saved["proposal"] == "back to the applicant for documents" and saved["rows"][0]["mark"] == "not met"
    assert post(client, "/licence-applications/LAP-5102/checks", body("does not apply"), 422)["applied"] is False
    assert post(client, "/licence-applications/LAP-5102/checks", body(proposal="grant the licence"), 422)["applied"] is False
    assert post(client, "/licence-applications/LAP-5102/checks", {"rows": [], "proposal": "back to the applicant for documents"},
                422)["applied"] is False
    assert get(client, "/licence-applications/LAP-5102/checks")["count"] == 0


# ------------------------------------------------------------------ the whole system
def test_the_system_has_its_operations_and_only_drafts_write(client):
    doc = client.get("/licensing/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | SUMS
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS) and all(ops[n][1].endswith("(reads only)") for n in SUMS)


def test_reset_puts_the_licensing_records_back(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/licence-applications/LAP-5101/checks", body("not met", "back to the applicant for documents"))
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"licensing": ["lc_licence_applications"]}
    put_back = client.post("/admin/reset/licensing", headers=H).json()
    assert put_back["put_back"] == ["lc_licence_applications"] and store.data == fresh


def test_a_new_licence_application_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/licence-application", headers=H).json()
        assert made["system"] == "licensing" and made["item_id"] == f"LAP-515{n + 1}" and made["item_id"] in made["message"]
        a = get(client, f"/licence-applications/{made['item_id']}/check")
        assert a["status"] == "awaiting check" and a["submitted_on"] == TODAY
        seen.append(a["business_id"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert measures(client, "LAP-5152")["LR-8"]["standing"] == "met"
    assert measures(client, "LAP-5153")["LR-8"]["standing"] == "not met"
    client.post("/admin/reset/licensing", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["licence applications awaiting check"] == 12
    assert counts["building permit applications awaiting review"] == 16
    assert counts["inspection reports"] == 18 and counts["licences issued"] == 14


def test_no_sentence_the_part_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/licence-applications?q=zebra"), get(client, "/licence-applications/LAP-5199", 404)]
    answers += [get(client, f"/licence-applications/{a}/check")["added_by_the_authority"]["rule_measures"]
                for a in store.data["lc_licence_applications"]]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Licensing (system: licensing)")
    for cid in CASES + RULES + TRAPS + ["LAP-5110", "LAP-5112", "INR-5421", "INR-5422", "LIC-5240", "OWE-1503", "OWE-1505",
                                        "LAD-5101-4", "LAD-5121-2", "LAD-5122-2", "LAD-5123-4", "LAD-5124-3"]:
        assert cid in text, cid
    for figure in ("59 days", "USD 180", "USD 560", "30 Nov 2024", "12 Nov 2026", "| # |", "128.0 square metres", "USD 120"):
        assert figure in text, figure
    assert "| licensing | /licensing |" in README.read_text(encoding="utf-8")
