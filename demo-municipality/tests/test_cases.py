"""The cases system, part 1: service requests, the routing rules and the triage. Every right answer of scenarios/cases.md
proved against the service, and every refusal. Also the whole system's operations, reset and the arrivals."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["REQ-6101", "REQ-6102", "REQ-6103", "REQ-6104", "REQ-6105", "REQ-6106", "REQ-6199"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"
ALL_OPS = {
    "list_services", "get_service_definition", "get_routing_rules", "list_service_requests", "get_service_request",
    "get_request_triage", "list_request_triages", "save_request_triage",
    "get_reply_case", "list_case_reply_drafts", "save_case_reply", "send_case_reply", "get_reply", "get_contact_preference",
    "list_case_correspondence", "get_reply_standards", "work_out_reply_dates",
    "search_service_guide", "get_guide_section",
    # group 3: information requests (cases_information)
    "get_information_request_rules", "list_information_requests", "get_information_request", "get_information_request_review",
    "list_information_request_reviews", "save_information_request_review", "get_record_held",
    "get_information_request_as_received", "search_records_held", "get_record_text", "read_record_texts",
    "get_resident_as_recorded", "work_out_information_figures",
    # the release part (cases_release)
    "get_release_texts", "list_redaction_proposals", "save_redaction_proposal",
    # the complaints register (cases_complaints)
    "get_complaints_year_report", "list_complaints_report_drafts", "save_complaints_report_draft",
    "list_year_complaints", "get_complaint_texts", "read_complaint_texts", "get_last_year_complaints_report", "work_out_complaint_theme_figures",
    # the ombudsman's enquiries (cases_ombudsman)
    "get_ombudsman_enquiry_pack", "list_ombudsman_pack_drafts", "save_ombudsman_pack_draft",
    "get_ombudsman_enquiry_as_received", "list_ombudsman_file_documents", "get_ombudsman_file_document",
    "read_ombudsman_file_run", "get_complaint_handling_rules", "get_complaint_file_as_recorded", "work_out_ombudsman_figures",
    # the inbox (cases_inbox)
    "list_inbound_messages", "get_inbound_message", "work_out_message_routes", "list_message_triages",
    "save_message_triage", "search_case_residents", "get_case_resident", "search_case_premises", "get_case_premises",
    # the review files (cases_review)
    "list_review_files", "get_review_file", "get_review_page", "read_review_pages", "get_review_rules",
    "work_out_review_figures", "list_review_file_summaries", "save_review_file_summary",
    # the post (cases_post)
    "list_post_items", "get_post_item", "get_post_kinds", "get_post_urgency_rules", "search_authority_cases",
    "get_authority_case", "get_case_business", "work_out_post_figures", "list_post_triages", "save_post_triage",
    # the legislation, policies and rulings (cases_rulings)
    "search_legal_sources", "get_legal_source", "list_source_versions", "list_ruling_treatment",
    "check_answer_passages",
    # the resident portal (cases_portal)
    "list_signed_in_requests", "get_signed_in_request", "list_new_request_needs", "check_request_answer",
    "save_request_draft", "list_request_drafts",
    # the visits (cases_visits)
    "get_visit", "get_visit_turn", "get_case_note_standard", "list_case_notes", "work_out_visit_note_figures",
    "list_visit_note_drafts", "save_visit_note_draft",
    # the redaction part read page by page (cases_redaction)
    "get_record_pages", "read_record_pages", "get_exemption_sections", "get_redaction_guidance",
    "work_out_redaction_figures", "list_redaction_drafts", "save_redaction_draft",
    # the member enquiries (cases_member_enquiries)
    "get_member_enquiry", "list_earlier_member_enquiries", "get_member_enquiry_protocol",
    "work_out_member_enquiry_figures", "list_member_enquiry_briefings", "save_member_enquiry_briefing",
    # the notices about to be sent (cases_notices)
    "get_outgoing_notice", "get_resident_language", "get_plain_language_standard", "work_out_notice_figures",
    "list_plain_notice_drafts", "save_plain_notice_draft",
    # the contact centre (cases_contact)
    "find_contact_resident", "list_contact_requests", "search_contact_guide", "get_contact_section",
    "work_out_contact_figures", "save_contact_note", "list_contact_notes"}
DRAFTS = {"save_request_triage", "save_case_reply", "save_information_request_review", "save_redaction_proposal",
          "save_complaints_report_draft", "save_ombudsman_pack_draft", "save_message_triage",
          "save_review_file_summary", "save_post_triage", "save_request_draft", "save_visit_note_draft",
          "save_redaction_draft", "save_member_enquiry_briefing",
          "save_plain_notice_draft", "save_contact_note"}
CHANGES = {"send_case_reply"}
READS = {"work_out_message_routes", "read_record_texts", "work_out_information_figures",
         "work_out_review_figures", "work_out_post_figures", "check_answer_passages", "work_out_ombudsman_figures",
         "work_out_complaint_theme_figures", "check_request_answer", "work_out_visit_note_figures",
         "read_record_pages", "work_out_redaction_figures",
         "work_out_member_enquiry_figures", "work_out_notice_figures", "work_out_contact_figures"}


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def triage(client, rid):
    return get(client, f"/requests/{rid}/triage")["added_by_the_authority"]


def routes(client, rid):
    return [(m["rule"], m["agency_responsible"], m["service_level_working_days"], m["due_written_out"])
            for m in triage(client, rid)["routing_rules_matched"]]


def body(mark="met", proposal="for the case officer, one route", **extra):
    return {"rows": [{"finding": "routing rule", "what_the_record_shows": "RR-3 matches.", "source": "RR-3", "mark": mark}],
            "proposal": proposal, **extra}


# ------------------------------------------------------------------ services, rules, list, not held
def test_the_services_and_the_routing_rules(client):
    services = get(client, "/services")
    assert [s["service_code"] for s in services["items"]] == ["MISSED-BIN", "FLY-TIP", "STREETLIGHT", "POTHOLE", "NOISE",
                                                             "TREE-PRIVATE", "COMPLAINT"]
    fly = get(client, "/services/fly-tip")
    assert fly["group"] == "Waste" and [a["code"] for a in fly["attributes"]] == ["location_detail", "waste_type", "size"]
    assert all(a["required"] for a in fly["attributes"]) and fly["attributes"][1]["datatype"] == "multivaluelist"
    rules = get(client, "/routing-rules")
    assert [r["id"] for r in rules["items"]] == [f"RR-{n}" for n in range(1, 10)]
    assert "17:00 exactly counts as received that day" in rules["clock"]
    assert rules["two_rules_sentence"] == "two rules match and the rules give no order"
    assert rules["no_rule_sentence"] == "no routing rule matches this request"
    assert get(client, "/services/GRAFFITI", 404)["applied"] is False


def test_the_plain_read_answers_with_the_id_and_holds_nothing_worked_out(client):
    r = get(client, "/requests/req-6101")
    assert r["id"] == r["service_request_id"] == "REQ-6101" and r["status"] == "open" and r["expected_datetime"] is None
    assert r["added_by_the_authority"] == {"stage": "awaiting triage", "complaint_stage": None}
    assert r["drafts_on_file"] == {"request_triages": 0, "case_replies": 0}


def test_the_list_and_a_search_that_matches_any_word(client):
    every = get(client, "/requests")
    assert every["count"] == 27 and all("triage_drafts" not in r for r in every["items"])
    assert [r["id"] for r in get(client, "/requests?q=pothole zebra")["items"]] == ["REQ-6105", "REQ-6112", "REQ-6404"]
    assert [r["id"] for r in get(client, "/requests?address_id=PRM-1181")["items"]] == ["REQ-6105", "REQ-6112"]
    assert get(client, "/requests?status=closed")["count"] == 8
    none = get(client, "/requests?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The case system holds no service "
                                                       "request that matches.")


def test_a_request_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/requests/REQ-6199", "/requests/REQ-6199/triage", "/requests/REQ-6199/triages",
                 "/requests/REQ-6199/reply-case"):
        b = get(client, path, 404)
        assert "REQ-6199" in b["detail"] and b["applied"] is False
    assert post(client, "/requests/REQ-6199/triages", body(), 404)["applied"] is False


# ------------------------------------------------------------------ the triage cases
def test_req_6101_rr9_takes_the_place_of_rr1_and_the_resident_is_named(client):
    t = triage(client, "REQ-6101")
    assert t["required_attributes_missing"] == [] and routes(client, "REQ-6101") == [
        ("RR-9", "Waste Services, assisted collections", 1, "1 Dec 2026")]
    assert t["rules_set_aside"] == ["RR-1"] and "RR-9 takes the place of RR-1" in t["routing_sentence"]
    assert t["due_written_out"] == "1 Dec 2026"
    assert t["vulnerability_sentence"] == "The registry flags RES-3197 Joram Vell as vulnerable: lives alone, aged over 80."
    [other] = t["open_requests_same_resident_or_premises"]
    assert other["id"] == "REQ-6113" and other["service_code"] == "STREETLIGHT" and other["due_written_out"] == "1 Dec 2026"
    assert other["mark_worked_out"] == "same resident, another service" and t["duplicates_of_open_requests"] == []


def test_req_6102_two_rules_match_and_neither_is_chosen(client):
    t = triage(client, "REQ-6102")
    assert routes(client, "REQ-6102") == [("RR-2", "Street Cleansing", 3, "3 Dec 2026"),
                                          ("RR-8", "Environmental Health, hazardous waste", 1, "1 Dec 2026")]
    assert t["routing_sentence"] == "RR-2 and RR-8 both match: two rules match and the rules give no order."
    assert t["due_date"] is None and t["due_written_out"] == "cannot be told"
    assert t["open_requests_same_resident_or_premises"] == []


def test_req_6103_no_rule_matches(client):
    t = triage(client, "REQ-6103")
    assert t["routing_rules_matched"] == [] and t["routing_sentence"] == "No routing rule matches this request."
    assert t["service_level_working_days"] is None and t["due_written_out"] == "cannot be told"
    assert t["required_attributes_missing"] == []
    assert t["open_requests_sentence"] == "No other open request from RES-3196 or at PRM-1196."


def test_req_6104_at_17_00_exactly_the_clock_counts_from_that_day(client):
    t = triage(client, "REQ-6104")
    assert routes(client, "REQ-6104") == [("RR-3", "Highways, street lighting", 5, "4 Dec 2026")]
    assert t["clock_moved"] is False and t["clock_counts_from_written_out"] == "27 Nov 2026"
    assert "A request at 17:00 exactly is not after 17:00" in t["clock_sentence"]
    assert t["open_requests_same_resident_or_premises"] == []  # REQ-6126 from the same resident is closed


def test_req_6111_at_17_01_the_clock_moves(client):
    t = triage(client, "REQ-6111")
    assert t["clock_moved"] is True and t["clock_counts_from_written_out"] == "30 Nov 2026"
    assert t["due_written_out"] == "7 Dec 2026" and "after 17:00" in t["clock_sentence"]
    assert get(client, "/requests/REQ-6111")["expected_datetime"] == "2026-12-07"


def test_req_6105_rr5_does_not_fire_and_an_open_request_is_the_same_service(client):
    t = triage(client, "REQ-6105")
    assert routes(client, "REQ-6105") == [("RR-4", "Highways, road repairs", 5, "7 Dec 2026")]
    assert "under 40 mm, so RR-5 does not fire" in t["routing_rules_matched"][0]["why"]
    [other] = t["open_requests_same_resident_or_premises"]
    assert (other["id"], other["mark_worked_out"], other["due_written_out"]) == (
        "REQ-6112", "same service at the same premises", "3 Dec 2026")
    assert other["received_written_out"] == "26 Nov 2026 at 14:30" and t["duplicates_of_open_requests"] == ["REQ-6112"]


def test_req_6106_times_heard_missing_and_a_weekend_receipt(client):
    t = triage(client, "REQ-6106")
    assert t["required_attributes_missing"] == ["times heard"]
    assert t["attributes_sentence"] == "Required attributes missing: times heard."
    assert routes(client, "REQ-6106") == [("RR-6", "Environmental Health, noise team", 5, "7 Dec 2026")]
    assert t["clock_moved"] is True and t["clock_counts_from_written_out"] == "30 Nov 2026"
    assert "on a weekend day" in t["clock_sentence"]


def test_a_deep_pothole_matches_rr5_and_a_holiday_moves_the_clock(client, store):
    req = store.data["cs_requests"]["REQ-6105"]
    req["attributes"]["depth_mm"] = 40
    assert routes(client, "REQ-6105") == [("RR-5", "Highways, road repairs, urgent", 1, "1 Dec 2026")]
    req["requested_datetime"] = "2026-11-16T09:00"
    t = triage(client, "REQ-6105")
    assert "on Charter Day, a holiday of Meridia" in t["clock_sentence"] and t["clock_counts_from"] == "2026-11-17"


def test_the_complaint_routes_to_the_team_leader_of_the_service_complained_of(client):
    assert routes(client, "REQ-6122") == [("RR-7", "the team leader of Environmental Health, noise team", 10, "30 Nov 2026")]
    assert get(client, "/requests/REQ-6122")["expected_datetime"] == "2026-11-30"


# ------------------------------------------------------------------ the triage save
def test_a_triage_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/requests/REQ-6105/triage"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "cs_requests"})
    first = post(client, "/requests/REQ-6105/triages", body("worth a look", "for the case officer, a duplicate of an open request"))
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/requests/REQ-6105/triage")
    assert after["status"] == "open" and after["agency_responsible"] is None
    assert after["drafts_on_file"] == {"request_triages": 1, "case_replies": 0} and "triage_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "cs_requests"} == others
    post(client, "/requests/REQ-6105/triages", body(drafted_by="officer two"))
    listed = get(client, "/requests/REQ-6105/triages")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "officer two"


def test_a_triage_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/requests/REQ-6106/triages",
                 body("Worth_a_look", "Proposal: back to the resident for missing details."))["draft"]
    assert saved["proposal"] == "back to the resident for missing details" and saved["rows"][0]["mark"] == "worth a look"
    assert post(client, "/requests/REQ-6101/triages", body("approved"), 422)["applied"] is False
    assert post(client, "/requests/REQ-6101/triages", body(proposal="route it"), 422)["applied"] is False
    assert post(client, "/requests/REQ-6101/triages", {"rows": [], "proposal": "for the case officer, one route"},
                422)["applied"] is False
    assert get(client, "/requests/REQ-6101/triages")["count"] == 0


# ------------------------------------------------------------------ the whole system
def test_the_system_has_its_operations_and_only_drafts_and_one_change_write(client):
    doc = client.get("/cases/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | CHANGES | READS
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS) and ops["send_case_reply"][1].endswith("(change)")
    assert all(ops[n][1].endswith("(reads only)") for n in READS)


def test_reset_puts_the_case_records_back_and_leaves_another_system_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/requests/REQ-6101/triages", body())
    other = client.post("/licensing/licence-applications/LAP-5101/checks", headers=H, json={
        "rows": [{"rule": "LR-1", "what_the_application_shows": "x", "mark": "not met"}],
        "proposal": "back to the applicant for documents"})
    assert other.status_code == 200
    assert client.get("/admin/state", headers=H).json()["changed_by"]["cases"] == ["cs_requests"]
    put_back = client.post("/admin/reset/cases", headers=H).json()
    assert put_back["put_back"] == ["cs_requests"] and store.data["cs_requests"] == fresh["cs_requests"]
    assert len(store.data["lc_licence_applications"]["LAP-5101"]["check_drafts"]) == 1


def test_a_new_service_request_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/service-request", headers=H).json()
        assert made["system"] == "cases" and made["item_id"] == f"REQ-617{n}" and made["item_id"] in made["message"]
        r = get(client, f"/requests/{made['item_id']}/triage")
        assert r["status"] == "open" and r["requested_datetime"].startswith(TODAY)
        seen.append(r["service_code"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert routes(client, "REQ-6171")[0][0] == "RR-5"
    client.post("/admin/reset/cases", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_a_case_ready_for_a_reply_arrives_from_three_rotating_templates(client, store):
    for n in range(3):
        made = client.post("/admin/simulate/case-ready-for-reply", headers=H).json()
        assert made["item_id"] == f"REQ-617{n}" and made["item_id"] in made["message"]
        case = get(client, f"/requests/{made['item_id']}/reply-case")
        assert case["request"]["status"] == "closed" and case["added_by_the_authority"]["what_was_done"]
        assert case["request"]["expected_datetime"]
    client.post("/admin/reset/cases", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["service requests awaiting triage"] == 6 and counts["service requests open"] == 19
    assert counts["service guide sections"] == 40 and counts["inbound messages unsorted"] == 12


def test_no_sentence_the_triage_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k != "attributes" and k != "service_definition":
                    yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    for rid in store.data["cs_requests"]:
        t = triage(client, rid)
        for text in values({k: v for k, v in t.items() if k.endswith("sentence") or k == "routing_rules_matched"}):
            if " " in text:
                assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "cases.md").read_text(encoding="utf-8")
    assert text.startswith("## Cases (system: cases)")
    for cid in CASES + ["REQ-6111", "REQ-6112", "REQ-6113", "REQ-6114", "REQ-6170"] + [f"RR-{n}" for n in range(1, 10)]:
        assert cid in text, cid
    for figure in ("1 Dec 2026", "3 Dec 2026", "4 Dec 2026", "7 Dec 2026", "27 Nov 2026", "| # |"):
        assert figure in text, figure
    assert "| cases | /cases |" in (SCEN / "cases-readme.md").read_text(encoding="utf-8")


def test_a_request_with_no_premises_is_placed_by_its_address_as_written(client):
    assert triage(client, "REQ-6404")["open_requests_sentence"] == "No other open request from RES-3162."
    assert triage(client, "REQ-6401")["open_requests_sentence"].startswith(
        "REQ-6402, MISSED-BIN from RES-3157 at 19 Northgate Row, Northgate, received 30 Nov 2026")
    for n in range(6401, 6409):
        assert "None" not in triage(client, f"REQ-{n}")["open_requests_sentence"]
