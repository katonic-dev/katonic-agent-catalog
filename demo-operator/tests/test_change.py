"""The change system: every right answer of scenarios/change.md proved against the service, and every refusal."""
import copy
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_common import at, working_days_between
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
RULES = ["CR-1", "CR-2", "CR-3", "CR-4", "CR-5", "CR-6", "CR-7", "CR-8", "CR-9"]
REVIEW_CASES = [f"CHG-900{n}" for n in range(1, 9)] + [f"CHG-970{n}" for n in range(2, 7)]
NOTICE_CASES = ["CHG-9001", "CHG-9010", "CHG-9011", "CHG-9012"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "change.md"


def get(client, path, status=200):
    r = client.get(f"/change{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/change{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def request(client, cid):
    body = get(client, f"/requests/{cid}")
    return body, body["added_by_the_operator"]


def measures(client, cid):
    return {m["rule_id"]: m for m in request(client, cid)[1]["rule_measures"]}


def planned(client, cid):
    body = get(client, f"/planned-work/{cid}")
    return body, body["added_by_the_operator"]


def review_body(marks=None, proposal="for the change board, complete", **extra):
    marks = marks or {}
    return {"rows": [{"rule_id": r, "what_the_request_shows": f"What the request shows for {r}.", "source": "CHG-9002",
                      "mark": marks.get(r, "met")} for r in RULES], "proposal": proposal, **extra}


FIRST_TO_GO = "read the notice to CUS-1134 Tallowby Seed Merchants first, it is the first to go, by 3 Dec 2026"
MISSED = "read the notice to CUS-1129 Kestrel Print Works first, NT-4813 is missed by 4 days, its last day to send was 24 Nov 2026"


def notice_body(rows=None, proposal=FIRST_TO_GO):
    rows = rows or [{"who_is_told": "CUS-1133 Orchard Road Surgery", "service": "SVC-3011", "notice_term": "NT-4816: 5 days ahead",
                     "last_day_to_send": "5 Dec 2026", "mark": "inside the term", "template_id": "TPL-N1",
                     "notice_text": "Notice of planned work. To: Orchard Road Surgery."}]
    return {"rows": rows, "proposal": proposal}


# ------------------------------------------------------------------ rules, calendar, list

def test_the_nine_rules_come_in_order_and_say_which_the_system_measures(client):
    body = get(client, "/rules")
    assert [r["id"] for r in body["items"]] == RULES and body["count"] == 9
    assert [r["id"] for r in body["items"] if r["measured_by_the_system"]] == ["CR-3", "CR-5", "CR-7", "CR-8", "CR-9"]
    by = {r["id"]: r for r in body["items"]}
    assert by["CR-7"]["figure"] == 5 and "10 working days" in by["CR-7"]["text"] and "Exactly 5" in by["CR-7"]["on_the_limit"]
    assert by["CR-1"]["how_it_is_judged"] == "it turns on reading the documents"
    assert "partner" not in " ".join(r["text"] + r["on_the_limit"] for r in body["items"]).lower(), "the rules are silent on a partner's change"


def test_the_calendar_gives_a_window_for_each_region_and_one_freeze(client):
    body = get(client, "/calendar")
    assert {w["region"]: (w["start"], w["end"]) for w in body["windows"]} == {
        "Port Ilvane": ("00:00", "04:00"), "Marlow Reach": ("01:00", "05:00"), "Tallowby": ("01:00", "05:00")}
    assert [(f["id"], f["start"], f["end"]) for f in body["freezes"]] == [("FRZ-1", "2026-12-20", "2027-01-03")]


def test_the_list_gives_whole_requests_and_a_search_matches_any_word(client):
    everything = get(client, "/requests")
    # nineteen of the first group, CHG-9701, which the service assurance and field area adds, the five later review cases, and
    # CHG-9707 and CHG-9708, carried out and closed, which the regulatory and compliance area adds, and the two notice cases
    # CHG-9709 and CHG-9710
    assert everything["count"] == 29 and all(r["documents"] and "review_drafts" not in r for r in everything["items"])
    waiting = get(client, "/requests?status=waitForApproval")
    assert [r["id"] for r in waiting["items"]] == [f"CHG-900{n}" for n in range(2, 9)] + ["CHG-9012"] + [f"CHG-970{n}" for n in range(2, 7)]
    assert [r["id"] for r in get(client, "/requests?resource_id=res-2021")["items"]] == ["CHG-9020", "CHG-9021"]
    any_word = get(client, "/requests?q=freight zebra")
    assert [r["id"] for r in any_word["items"]] == ["CHG-9011", "CHG-9022"]
    nothing = get(client, "/requests?q=zebra")
    assert nothing["count"] == 0 and nothing["items"] == [] and "zebra" in nothing["sentence"] and "holds no change request" in nothing["sentence"]


def test_the_three_changes_the_assurance_system_reads_are_as_fixed(store):
    r = store.data["ch_requests"]
    a = lambda n, hhmm: at(TODAY_D, n, hhmm)
    assert (r["CHG-9020"]["summary"], r["CHG-9020"]["resources"], r["CHG-9020"]["status"]) == (
        "Software upgrade of the aggregation router, version 6.2.1 to 6.3.0", ["RES-2021"], "completed")
    assert [r["CHG-9020"][k] for k in ("plannedStartTime", "actualStartTime", "actualEndTime", "plannedEndTime")] == [
        a(2, "01:00"), a(2, "01:00"), a(2, "02:10"), a(2, "03:00")]
    assert (r["CHG-9021"]["summary"], r["CHG-9021"]["resources"], r["CHG-9021"]["status"]) == (
        "Replacement of a line card in the aggregation router", ["RES-2021"], "approved")
    assert [r["CHG-9021"][k] for k in ("plannedStartTime", "plannedEndTime", "actualStartTime", "actualEndTime")] == [
        a(-3, "01:00"), a(-3, "03:00"), None, None]
    assert (r["CHG-9022"]["summary"], r["CHG-9022"]["resources"], r["CHG-9022"]["status"]) == (
        "Re-termination of the customer access fibre", ["RES-2117"], "completed")
    assert [r["CHG-9022"][k] for k in ("plannedStartTime", "actualStartTime", "actualEndTime", "plannedEndTime")] == [
        a(4, "01:00"), a(4, "01:00"), a(4, "02:30"), a(4, "03:00")]


def test_a_request_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/requests/CHG-9999", "/requests/CHG-9999/reviews", "/planned-work/CHG-9999", "/planned-work/CHG-9999/notices"):
        body = get(client, path, 404)
        assert "CHG-9999" in body["detail"] and body["applied"] is False
    assert "CHG-9999" in post(client, "/requests/CHG-9999/reviews", review_body(), 404)["detail"]
    assert "TPL-N9" in get(client, "/notice-templates/TPL-N9", 404)["detail"]
    assert get(client, "/requests/chg-9001")["id"] == "CHG-9001"


# ------------------------------------------------------------------ the review cases

def test_one_read_gives_the_whole_request(client):
    body, added = request(client, "CHG-9001")
    for field in ("status", "priority", "plannedStartTime", "plannedEndTime", "impact", "risk", "requestDate", "customer_notice"):
        assert body[field], field
    assert [x["kind"] for x in body["documents"]] == ["method of procedure", "rollback plan"]
    assert "4. Restart RES-2063" in body["documents"][0]["text"] and "Time estimate for the rollback: 45 minutes." in body["documents"][1]["text"]
    assert [m["rule_id"] for m in added["rule_measures"]] == ["CR-3", "CR-5", "CR-7", "CR-8", "CR-9"]
    assert [r["rule_id"] for r in added["rules_left_to_reading"]] == ["CR-1", "CR-2", "CR-4", "CR-6"]
    assert all("measures nothing" in r["sentence"] for r in added["rules_left_to_reading"])
    assert all({"value", "limit", "met", "sentence"} <= set(m) for m in added["rule_measures"])
    res = added["resources"][0]
    assert res["id"] == "RES-2063" and res["region"] == "Tallowby" and res["services_with_no_second_path"] == ["SVC-3011", "SVC-3012", "SVC-3013"]
    assert res["customers_depending"]["business_customer_count"] == 2 and res["customers_depending"]["home_lines"] == 140
    assert added["windows"] == [{"id": "MW-3", "region": "Tallowby", "start": "2026-12-10T01:00", "end": "2026-12-10T05:00",
                                 "sentence": "The Tallowby window (MW-3) on 10 Dec 2026 runs from 01:00 to 05:00."}]


def test_chg_9001_meets_every_rule(client):
    body, added = request(client, "CHG-9001")
    m = {x["rule_id"]: x for x in added["rule_measures"]}
    assert all(x["met"] is True and x["standing"] == "met" for x in m.values())
    assert (m["CR-3"]["value"], m["CR-7"]["value"], m["CR-7"]["limit"], m["CR-8"]["value"], m["CR-8"]["limit"], m["CR-9"]["value"]) == (0, 22, 5, 165, 240, 0)
    assert m["CR-5"]["conflicts"] == []
    facts = {r["rule_id"]: r["facts"] for r in added["rules_left_to_reading"]}
    assert facts["CR-4"]["work_at_a_core_site"] is False
    assert facts["CR-6"]["services_that_lose_their_only_path"] == ["SVC-3011", "SVC-3012", "SVC-3013"]
    assert facts["CR-6"]["home_lines_that_lose_their_only_path"] == 140 and body["customer_notice"].startswith("Planned.")
    assert "not met: none. Cannot be told: none." in added["rule_measures_sentence"]


def test_chg_9002_has_a_rollback_plan_that_says_nothing(client):
    body, added = request(client, "CHG-9002")
    rollback = next(x for x in body["documents"] if x["kind"] == "rollback plan")
    assert rollback["text"] == "Revert if needed." and body["rollback_minutes_on_the_request"] is None
    m = {x["rule_id"]: x for x in added["rule_measures"]}
    assert m["CR-8"]["met"] is None and m["CR-8"]["standing"] == "cannot be told" and m["CR-8"]["value"] is None
    assert m["CR-8"]["planned_work_minutes"] == 90 and "no time for the rollback" in m["CR-8"]["sentence"]
    assert all(m[r]["met"] is True for r in ("CR-3", "CR-5", "CR-7", "CR-9"))
    cr2 = next(r for r in added["rules_left_to_reading"] if r["rule_id"] == "CR-2")
    assert cr2["facts"] == {"rollback_plan_attached": True, "document_id": "CHG-9002-RBK",
                           "ids_in_its_steps_that_the_request_does_not_name": []}


def test_chg_9003_conflicts_with_the_change_on_the_other_path(client):
    m = measures(client, "CHG-9003")
    assert m["CR-5"]["met"] is False and m["CR-5"]["value"] == 1 and m["CR-5"]["limit"] == 0
    assert m["CR-5"]["conflicts"] == [{
        "change_id": "CHG-9013", "status": "approved", "kind": "both paths of a service", "resource_here": "RES-2101",
        "resource_there": "RES-2107", "services": ["SVC-3005", "SVC-3006", "SVC-3008", "SVC-3018"],
        "sentence": "CHG-9003 works on RES-2101 and CHG-9013 (approved) works on RES-2107 on the same date. Between them they take "
                    "both paths of SVC-3005, SVC-3006, SVC-3008, SVC-3018."}]
    assert all(m[r]["met"] is True for r in ("CR-3", "CR-7", "CR-8", "CR-9"))
    other = measures(client, "CHG-9013")["CR-5"]
    assert other["met"] is False and other["conflicts"][0]["change_id"] == "CHG-9003" and other["conflicts"][0]["resource_here"] == "RES-2107"


def test_chg_9004_runs_one_hour_past_the_window(client):
    body, added = request(client, "CHG-9004")
    assert body["plannedEndTime"] == "2026-12-16T06:00" and added["windows"][0]["end"] == "2026-12-16T05:00"
    m = {x["rule_id"]: x for x in added["rule_measures"]}
    assert (m["CR-3"]["met"], m["CR-3"]["value"], m["CR-3"]["limit"]) == (False, 60, 0)
    assert "The planned end is 60 minutes after the end of the Marlow Reach window." in m["CR-3"]["sentence"]
    assert (m["CR-8"]["met"], m["CR-8"]["value"], m["CR-8"]["limit"], m["CR-8"]["minutes_over"]) == (False, 270, 180, 90)
    assert all(m[r]["met"] is True for r in ("CR-5", "CR-7", "CR-9"))


def test_chg_9005_raised_exactly_five_working_days_before_meets_the_rule(client):
    body, added = request(client, "CHG-9005")
    cr7 = next(x for x in added["rule_measures"] if x["rule_id"] == "CR-7")
    assert (cr7["value"], cr7["limit"], cr7["met"], cr7["standing"]) == (5, 5, True, "met")
    assert "Exactly on the limit meets the rule." in cr7["sentence"]
    assert working_days_between(body["requestDate"], body["plannedStartTime"]) == 5
    assert all(x["met"] is True for x in added["rule_measures"])


def test_the_working_day_counts_of_the_cases_for_the_operator_date(store):
    """These counts turn on the day of the week, so they are asserted for the operator date 2026-11-28 only."""
    r = store.data["ch_requests"]
    counts = {cid: working_days_between(r[cid]["requestDate"], r[cid]["plannedStartTime"]) for cid in r}
    assert counts == {"CHG-9001": 22, "CHG-9002": 16, "CHG-9003": 20, "CHG-9004": 19, "CHG-9005": 5, "CHG-9006": 21, "CHG-9007": 10,
                      "CHG-9008": 22, "CHG-9009": 21, "CHG-9010": 15, "CHG-9011": 20, "CHG-9012": 17, "CHG-9013": 23, "CHG-9014": 10,
                      "CHG-9015": 38, "CHG-9016": 3, "CHG-9020": 8, "CHG-9021": 9, "CHG-9022": 7,
                      "CHG-9701": 7,   # CHG-9701: the planned work the service assurance and field area adds
                      "CHG-9702": 14, "CHG-9703": 18, "CHG-9704": 16, "CHG-9705": 20, "CHG-9706": 13,
                      "CHG-9707": 11, "CHG-9708": 10,   # carried out and closed: the regulatory and compliance area adds them
                      "CHG-9709": 20, "CHG-9710": 19}   # the two notice cases whose clauses only a reader reads


def test_chg_9006_names_one_terminal_and_its_method_of_procedure_restarts_another(client):
    body, added = request(client, "CHG-9006")
    assert body["resources"] == ["RES-2014"] and "RES-2014" in body["summary"] + body["description"]
    assert "3. Restart RES-2041 to bring the new power unit into service." in body["documents"][0]["text"]
    assert [r["id"] for r in added["resources"]] == ["RES-2014"], "the system gives what depends on the equipment the request names only"
    assert all(x["met"] is True for x in added["rule_measures"]), "the system does not compare the documents with the request"


def test_chg_9007_is_a_partner_change_the_rules_do_not_speak_of(client):
    body, added = request(client, "CHG-9007")
    assert body["raised_by_party"]["role"] == "partner operator" and body["raised_by_party"]["name"] == "Brackenfell Communications"
    assert [x["kind"] for x in body["documents"]] == ["notice of works from the partner operator"]
    assert added["rule_measures"] == [] and "gives no measure" in added["rule_measures_sentence"]
    assert added["windows"][0]["id"] == "MW-3" and [r["rule_id"] for r in added["rules_left_to_reading"]] == ["CR-1", "CR-2", "CR-4", "CR-6"]
    saved = post(client, "/requests/CHG-9007/reviews",
                 review_body({r: "rules silent" for r in RULES}, "for the change manager, the rules do not cover it"))
    assert saved["draft"]["proposal"] == "for the change manager, the rules do not cover it"


def test_chg_9008_is_in_the_freeze(client):
    m = measures(client, "CHG-9008")
    assert (m["CR-9"]["met"], m["CR-9"]["value"], m["CR-9"]["limit"], m["CR-9"]["freezes"]) == (False, 1, 0, ["FRZ-1"])
    assert "runs from 20 Dec 2026 to 3 Jan 2027, both days included" in m["CR-9"]["sentence"]
    assert all(m[r]["met"] is True for r in ("CR-3", "CR-5", "CR-7", "CR-8"))


def test_work_at_a_core_site_asks_for_ten_working_days_and_a_link_to_a_core_site_does_not(client):
    body, added = request(client, "CHG-9015")
    cr7 = next(x for x in added["rule_measures"] if x["rule_id"] == "CR-7")
    assert added["work_at_a_core_site"] is True and (cr7["value"], cr7["limit"], cr7["met"]) == (38, 10, True)
    assert body["approvals"][0]["role"] == "core network manager" and body["approvals"][0]["name"]
    assert request(client, "CHG-9003")[1]["work_at_a_core_site"] is False


# ------------------------------------------------------------------ the review draft and the decision

def test_a_review_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/requests/CHG-9002"))
    assert before["drafts_on_file"] == {"change_reviews": 0, "planned_work_notices": 0}
    assert get(client, "/requests/CHG-9002/reviews")["items"] == []
    first = post(client, "/requests/CHG-9002/reviews", review_body({"CR-2": "not met", "CR-8": "not stated"}, "back to the requester"))
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert [r["rule_id"] for r in first["draft"]["rows"]] == RULES
    after = get(client, "/requests/CHG-9002")
    assert after["status"] == "waitForApproval" and after["decision"] is None
    assert after["drafts_on_file"] == {"change_reviews": 1, "planned_work_notices": 0}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before, "nothing but the count of drafts changed"
    assert "back to the requester" not in str(after) and "review_drafts" not in after
    second = post(client, "/requests/CHG-9002/reviews", review_body({"CR-2": "not met"}, "back to the requester", drafted_by="reviewer two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/requests/CHG-9002/reviews")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][0]["rows"][7]["mark"] == "not stated"
    assert listed["items"][1]["drafted_by"] == "reviewer two"


def test_a_review_takes_the_words_an_agent_writes(client):
    body = review_body({"CR-2": "Not Met", "CR-8": "not_stated", "CR-1": "Disagree"}, "Proposal: back to the requester.")
    body["rows"] = list(reversed(body["rows"]))
    body["rows"][0]["rule_id"] = "cr-9"
    saved = post(client, "/requests/CHG-9002/reviews", body)["draft"]
    assert saved["proposal"] == "back to the requester" and [r["rule_id"] for r in saved["rows"]] == RULES
    assert [saved["rows"][i]["mark"] for i in (0, 1, 7)] == ["disagree", "not met", "not stated"]


def test_a_review_that_leaves_a_rule_out_or_repeats_one_is_refused_and_says_which(client):
    short = review_body()
    short["rows"] = [r for r in short["rows"] if r["rule_id"] not in ("CR-4", "CR-9")]
    refused = post(client, "/requests/CHG-9002/reviews", short, 422)
    assert "Left out: CR-4, CR-9." in refused["detail"] and "Nothing was saved." in refused["detail"] and refused["applied"] is False
    twice = review_body()
    twice["rows"][5] = dict(twice["rows"][4])
    refused = post(client, "/requests/CHG-9002/reviews", twice, 422)
    assert "Left out: CR-6." in refused["detail"] and "Given more than once: CR-5." in refused["detail"]
    assert post(client, "/requests/CHG-9002/reviews", review_body({"CR-1": "fine"}), 422)["applied"] is False
    assert post(client, "/requests/CHG-9002/reviews", review_body(proposal="approve it"), 422)["applied"] is False
    assert get(client, "/requests/CHG-9002/reviews")["count"] == 0


def test_a_decision_needs_a_named_person_and_a_request_that_waits(client):
    decision = {"decision": "approved", "decided_by": "Imre Halvard", "reason": "Complete after the rollback plan was rewritten."}
    for cid, status in (("CHG-9001", "approved"), ("CHG-9020", "completed"), ("CHG-9016", "rejected"), ("CHG-9009", "cancelled")):
        refused = post(client, f"/requests/{cid}/decision", decision, 409)
        assert f"{cid} is not waiting for a decision: its status is {status}. Nothing was changed." == refused["detail"]
    assert post(client, "/requests/CHG-9002/decision", {**decision, "decided_by": ""}, 422)["applied"] is False
    assert post(client, "/requests/CHG-9002/decision", {"decision": "approved", "reason": "x"}, 422)["applied"] is False
    assert get(client, "/requests/CHG-9002")["status"] == "waitForApproval"
    done = post(client, "/requests/CHG-9002/decision", decision)
    assert done["kind"] == "change" and done["status"] == "approved"
    after = get(client, "/requests/CHG-9002")
    assert after["status"] == "approved" and after["decision"]["decided_by"] == "Imre Halvard"
    assert post(client, "/requests/CHG-9002/decision", decision, 409)["applied"] is False
    assert planned(client, "CHG-9002")[1]["approved"] is True


def test_no_draft_save_reaches_a_decision(client):
    post(client, "/requests/CHG-9003/reviews", review_body({"CR-5": "not met"}, "back to the requester"))
    post(client, "/requests/CHG-9001/reviews", review_body())
    assert get(client, "/requests/CHG-9003")["status"] == "waitForApproval" and get(client, "/requests/CHG-9001")["status"] == "approved"


# ------------------------------------------------------------------ planned work

def test_planned_work_chg_9001_two_business_notices_and_one_regional_all_inside_their_terms(client):
    body, added = planned(client, "CHG-9001")
    assert body["id"] == "CHG-9001" and added["approved"] is True and added["notice_due"] is True
    assert (added["days_from_the_operator_date_to_the_start"], added["party_count"], added["notices_to_write"], added["terms_missed"]) == (12, 3, 3, 0)
    rows = [(p["party"], p.get("service_id") or p["services"], p["notice_term"]["id"], p["notice_term"]["days_ahead"],
             p["worked_out"]["template_id"], p["worked_out"]["last_day_to_send"], p["worked_out"]["last_day_passed"], p["worked_out"]["mark"])
            for p in added["parties_to_tell"]]
    assert rows == [
        ("CUS-1133 Orchard Road Surgery", "SVC-3011", "NT-4816", 5, "TPL-N1", "2026-12-05", False, "inside the term"),
        ("CUS-1134 Tallowby Seed Merchants", "SVC-3012", "NT-4817", 7, "TPL-N1", "2026-12-03", False, "inside the term"),
        ("Home and mobile customers in Tallowby", ["SVC-3013"], "TPL-N2", 3, "TPL-N2", "2026-12-07", False, "inside the term")]
    first, last = added["parties_to_tell"][0], added["parties_to_tell"][2]
    assert first["contract_id"] == "CTR-4816" and first["worked_out"]["standing"] == "loses its only path"
    assert first["worked_out"]["days_left_to_the_last_day"] == 7 and first["notice_term"]["means"] and first["notice_term"]["must_hold"]
    assert (last["region"], last["home_lines"], last["mobile_lines"], last["lines"]) == ("Tallowby", 140, 0, 140)


def test_planned_work_chg_9010_a_term_of_ten_days_with_the_work_six_days_off(client):
    _, added = planned(client, "CHG-9010")
    assert (added["days_from_the_operator_date_to_the_start"], added["notices_to_write"], added["terms_missed"]) == (6, 2, 1)
    print_works, regional = added["parties_to_tell"]
    w = print_works["worked_out"]
    assert (print_works["party"], print_works["contract_id"], print_works["notice_term"]["id"], print_works["notice_term"]["days_ahead"]) == (
        "CUS-1129 Kestrel Print Works", "CTR-4813", "NT-4813", 10)
    assert (w["mark"], w["last_day_to_send"], w["last_day_passed"], w["days_past_the_last_day"], w["days_short_of_the_term"], w["template_id"]) == (
        "term missed", "2026-11-24", True, 4, 4, "TPL-N1")
    assert "The last day a notice could go was 24 Nov 2026" in w["sentence"] and "The term is missed by 4 days." in w["sentence"]
    assert (regional["region"], regional["home_lines"], regional["mobile_lines"], regional["lines"]) == ("Marlow Reach", 64, 2260, 2324)
    assert (regional["worked_out"]["mark"], regional["worked_out"]["last_day_to_send"]) == ("inside the term", "2026-12-01")
    assert "CUS-1129 Kestrel Print Works" in added["sentence"]
    assert get(client, "/requests/CHG-9010")["plannedStartTime"] == "2026-12-04T01:00", "the read moves no work"


def test_planned_work_chg_9011_asks_for_a_notice_of_reduced_resilience_not_of_an_outage(client):
    _, added = planned(client, "CHG-9011")
    assert added["party_count"] == 1 and added["notices_to_write"] == 1 and added["terms_missed"] == 0
    p = added["parties_to_tell"][0]
    w = p["worked_out"]
    assert (p["customer_id"], p["contract_id"], p["service_id"], p["notice_term"]["id"]) == ("CUS-1135", "CTR-4818", "SVC-3015", "NT-4818")
    assert p["notice_term"]["reduced_resilience_notice"] is True and p["notice_term"]["days_ahead"] == 7
    assert (w["standing"], w["notice_kind"], w["template_id"], w["mark"], w["last_day_to_send"]) == (
        "loses a second path only", "reduced resilience", "TPL-N3", "inside the term", "2026-12-04")
    assert "not a notice of an outage" in w["sentence"] and w["other_path_through"] == "RES-2105"


def test_planned_work_chg_9012_is_not_approved_so_no_notice_is_due(client):
    body, added = planned(client, "CHG-9012")
    assert body["status"] == "waitForApproval" and added["approved"] is False and added["notice_due"] is False
    assert added["parties_to_tell"] == [] and added["notices_to_write"] == 0
    assert added["sentence"] == ("CHG-9012 is not approved: its status is waitForApproval. No notice is due before approval. "
                                 "A notice follows the approval of the change board.")
    refused = post(client, "/planned-work/CHG-9012/notices", notice_body(), 409)
    assert "CHG-9012" in refused["detail"] and "Nothing was saved." in refused["detail"]
    assert get(client, "/planned-work/CHG-9012/notices")["count"] == 0


def test_a_change_carried_out_rejected_or_cancelled_has_no_notice_due(client):
    for cid, words in (("CHG-9020", "already carried out"), ("CHG-9016", "is rejected"), ("CHG-9009", "is cancelled")):
        added = planned(client, cid)[1]
        assert added["notice_due"] is False and added["parties_to_tell"] == [] and words in added["sentence"]


def test_a_service_that_keeps_a_path_needs_no_notice_and_one_with_no_contract_is_not_stated(client):
    parties = {p["service_id"]: p for p in planned(client, "CHG-9015")[1]["parties_to_tell"]}
    assert parties["SVC-3009"]["worked_out"]["mark"] == "no notice needed" and parties["SVC-3009"]["worked_out"]["notice_needed"] is False
    assert parties["SVC-3010"]["notice_term"] is None and parties["SVC-3010"]["worked_out"]["mark"] == "not stated"
    assert parties["SVC-3010"]["worked_out"]["last_day_to_send"] is None and "cannot be told" in parties["SVC-3010"]["worked_out"]["sentence"]


def test_a_last_day_on_the_operator_date_itself_has_not_passed(client):
    regional = planned(client, "CHG-9021")[1]["parties_to_tell"][-1]["worked_out"]
    assert (regional["last_day_to_send"], regional["last_day_passed"], regional["mark"]) == (TODAY, False, "inside the term")
    assert "A notice sent on the last day is in time." in regional["sentence"]


def test_the_notice_terms_differ_and_each_has_its_own_id(store):
    terms = store.data["ch_notice_terms"]
    business = [f"CTR-480{n}" for n in range(1, 6)]   # the contracts of the business customers area: the 10 days of SL-5
    assert list(terms) == business + [f"CTR-48{n}" for n in range(11, 20)]
    assert [t["id"] for t in terms.values()] == [f"NT-480{n}" for n in range(1, 6)] + [f"NT-48{n}" for n in range(11, 20)]
    assert {c: t["days_ahead"] for c, t in terms.items()} == {"CTR-4811": 7, "CTR-4812": 5, "CTR-4813": 10, "CTR-4814": 7, "CTR-4815": 3,
                                                              "CTR-4816": 5, "CTR-4817": 7, "CTR-4818": 7, "CTR-4819": 14,
                                                              **{c: 10 for c in business}}
    assert [c for c, t in terms.items() if t["reduced_resilience_notice"]] == ["CTR-4818"]
    services = store.data["inv_services"]
    # CTR-4806 to CTR-4810 hold no notice term: no planned work touches their services
    held = [s for s in services.values() if s["contract_id"] in terms]
    assert all(terms[s["contract_id"]]["customer_id"] == s["customer_id"] for s in held)
    assert sorted({s["contract_id"] for s in services.values() if s["contract_id"]} - set(terms)) == [f"CTR-48{n:02d}" for n in range(6, 11)]


def test_the_notice_templates(client):
    assert [t["id"] for t in get(client, "/notice-templates")["items"]] == ["TPL-N1", "TPL-N2", "TPL-N3"]
    n1, n2, n3 = (get(client, f"/notice-templates/{i}") for i in ("TPL-N1", "tpl-n2", "TPL-N3"))
    assert "[customer name]" in n1["text"] and n1["notice_term"] is None
    assert n2["notice_term"]["days_ahead"] == 3 and "[region]" in n2["text"]
    assert "reduced resilience" in n3["title"] and "[which path is taken away]" in n3["text"]


# ------------------------------------------------------------------ the notices draft and the send

def test_notices_are_a_draft_that_sends_nothing_and_is_not_part_of_the_read(client):
    before = copy.deepcopy(get(client, "/planned-work/CHG-9001"))
    first = post(client, "/planned-work/CHG-9001/notices", notice_body())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1 and "Nothing was sent." in first["message"]
    after = get(client, "/planned-work/CHG-9001")
    assert after["drafts_on_file"] == {"planned_work_notices": 1} and after["notices_sent"] == [] and after["status"] == "approved"
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert "Notice of planned work. To: Orchard Road Surgery." not in str(after) + str(get(client, "/requests/CHG-9001"))
    assert get(client, "/requests/CHG-9001")["drafts_on_file"] == {"change_reviews": 0, "planned_work_notices": 1}
    second = post(client, "/planned-work/CHG-9001/notices", notice_body(proposal="Proposal: Read the notice to CUS-1134 Tallowby Seed "
                                                                         "Merchants first, it is the first to go, by 3 Dec 2026."))
    assert second["draft"]["version"] == 2 and second["draft"]["proposal"] == FIRST_TO_GO
    listed = get(client, "/planned-work/CHG-9001/notices")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["notices_sent"] == []
    assert listed["items"][0]["proposal"] == FIRST_TO_GO


def test_a_notice_row_that_is_due_needs_its_text_and_one_that_is_not_needs_none(client):
    rows = [{"who_is_told": "CUS-1129 Kestrel Print Works", "service": "SVC-3006", "mark": "Term Missed", "template_id": "TPL-N1", "notice_text": " "},
            {"who_is_told": "CUS-1132 Reach Valley Timber", "mark": "not stated"}]
    refused = post(client, "/planned-work/CHG-9010/notices", notice_body(rows, MISSED), 422)
    assert "CUS-1129 Kestrel Print Works" in refused["detail"] and "Nothing was saved." in refused["detail"]
    rows[0]["notice_text"] = "Notice of planned work. To: Kestrel Print Works."
    saved = post(client, "/planned-work/CHG-9010/notices", notice_body(rows, MISSED))["draft"]
    assert [r["mark"] for r in saved["rows"]] == ["term missed", "not stated"] and saved["rows"][1]["notice_text"] == ""
    refused = post(client, "/planned-work/CHG-9010/notices", notice_body(proposal="send them"), 409)
    assert f'calls for the proposal "{MISSED}"' in refused["detail"] and refused["applied"] is False
    refused = post(client, "/planned-work/CHG-9010/notices", notice_body(proposal=FIRST_TO_GO.replace("CUS-1134", "CUS-1129")), 409)
    assert "Nothing was saved." in refused["detail"]
    assert post(client, "/planned-work/CHG-9010/notices", {"rows": [], "proposal": MISSED}, 422)["applied"] is False


@pytest.mark.parametrize("change_id, wanted", [
    ("CHG-9011", "read the notice to CUS-1135 Downland Freight first, it is the first to go, by 4 Dec 2026"),
    ("CHG-9015", "decide whether and how CUS-1132 Reach Valley Timber is told before the notices go, no notice term is held for its "
                 "service"),
    ("CHG-9021", "read the notices to CUS-1129 Kestrel Print Works and CUS-1130 Marlow Reach Dairy Cooperative first, a notice term "
                 "is missed for each"),
    ("CHG-9013", "check the list of CHG-9013, no notice is due for it"),
])
def test_the_notice_proposal_is_what_the_service_manager_reads_first_from_the_read(client, change_id, wanted):
    """Each line of the list on a change of the simulated operator. None sends, approves, moves the work or gives a new date."""
    rows = [{"who_is_told": "A party", "mark": "not stated"}]
    assert f'calls for the proposal "{wanted}"' in post(client, f"/planned-work/{change_id}/notices", notice_body(rows, "zz"), 409)["detail"]
    assert post(client, f"/planned-work/{change_id}/notices", notice_body(rows, wanted))["draft"]["proposal"] == wanted
    assert not any(w in wanted for w in ("send them", "approve", "move", "new date", "postpone"))


def test_sending_needs_a_named_service_manager_an_approved_change_and_a_saved_draft(client):
    send = {"draft_version": 1, "sent_by": "Corwen Astley"}
    refused = post(client, "/planned-work/CHG-9012/notices/send", send, 409)
    assert "CHG-9012 is not approved" in refused["detail"] and "Nothing was sent or changed." in refused["detail"]
    refused = post(client, "/planned-work/CHG-9001/notices/send", send, 409)
    assert "has no saved set of notices with version 1" in refused["detail"] and "Nothing was sent or changed." in refused["detail"]
    post(client, "/planned-work/CHG-9001/notices", notice_body())
    assert get(client, "/planned-work/CHG-9001")["notices_sent"] == [], "a draft sends nothing"
    assert post(client, "/planned-work/CHG-9001/notices/send", {"draft_version": 1, "sent_by": ""}, 422)["applied"] is False
    assert post(client, "/planned-work/CHG-9001/notices/send", {"draft_version": 1}, 422)["applied"] is False
    assert post(client, "/planned-work/CHG-9001/notices/send", {"draft_version": 2, "sent_by": "Corwen Astley"}, 409)["applied"] is False
    done = post(client, "/planned-work/CHG-9001/notices/send", send)
    assert done["kind"] == "change" and done["sent"]["notice_count"] == 1 and done["sent"]["parties_told"] == ["CUS-1133 Orchard Road Surgery"]
    after = get(client, "/planned-work/CHG-9001")
    assert after["status"] == "approved" and after["plannedStartTime"] == "2026-12-10T01:00"
    assert [(s["draft_version"], s["sent_by"]) for s in after["notices_sent"]] == [(1, "Corwen Astley")]
    again = post(client, "/planned-work/CHG-9001/notices/send", send, 409)
    assert "already recorded as sent" in again["detail"]


# ------------------------------------------------------------------ reset, arrivals, the scenarios file

def _body_from(schema, doc):
    """A smallest body that fits an OpenAPI schema: used to save one draft in another system, whatever its fields are."""
    if "$ref" in schema:
        return _body_from(doc["components"]["schemas"][schema["$ref"].split("/")[-1]], doc)
    if "allOf" in schema:
        return _body_from(schema["allOf"][0], doc)
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {name: _body_from(schema["properties"][name], doc) for name in schema.get("required", [])}
    if kind == "array":
        return [_body_from(schema["items"], doc)] * max(1, schema.get("minItems", 1))
    if kind == "integer":
        return max(1, schema.get("minimum", 1))
    if kind == "number":
        return 1.0
    if kind == "boolean":
        return False
    return "A point for the test."


def test_reset_puts_the_change_system_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/requests/CHG-9002/reviews", review_body({"CR-2": "not met"}, "back to the requester"))
    post(client, "/planned-work/CHG-9001/notices", notice_body())
    post(client, "/requests/CHG-9005/decision", {"decision": "rejected", "decided_by": "Imre Halvard", "reason": "A test."})
    assert store.data["ch_requests"] != fresh["ch_requests"]
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"change": ["ch_requests"]}
    put_back = client.post("/admin/reset/change", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["ch_requests"]
    assert store.data == fresh and get(client, "/requests/CHG-9005")["status"] == "waitForApproval"
    assert get(client, "/requests/CHG-9002/reviews")["count"] == 0

    doc = client.get("/assurance/openapi.json").json()
    found = [(path, item["post"]) for path, item in doc.get("paths", {}).items()
             if item.get("post", {}).get("operationId") == "save_ticket_enrichment"]
    if not found:
        pytest.skip("the assurance system has no draft operation yet")
    path, op = found[0]
    schema = op["requestBody"]["content"]["application/json"]["schema"]
    saved = client.post("/assurance" + path.replace("{ticket_id}", "TT-6001"), headers=H, json=_body_from(schema, doc))
    if saved.status_code != 200:
        pytest.skip(f"no smallest body could be built for the assurance draft: {saved.text[:200]}")
    post(client, "/requests/CHG-9002/reviews", review_body({"CR-2": "not met"}, "back to the requester"))
    theirs = {name: copy.deepcopy(value) for name, value in store.data.items() if name.startswith("as_")}
    assert theirs != {name: fresh[name] for name in theirs}, "the assurance draft is in the data"
    client.post("/admin/reset/change", headers=H)
    assert {name: store.data[name] for name in theirs} == theirs, "the assurance draft is still there"
    assert store.data["ch_requests"] == fresh["ch_requests"]


def test_a_new_change_request_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/change-request", headers=H).json()
        assert made["system"] == "change" and made["item_id"] == f"CHG-920{n + 1}" and made["item_id"] in made["message"]
        body, added = request(client, made["item_id"])
        assert body["status"] == "waitForApproval" and body["resources"][0] in store.data["inv_resources"]
        assert all(m["met"] is True for m in added["rule_measures"]) and len(added["rule_measures"]) == 5
        assert planned(client, made["item_id"])[1]["notice_due"] is False
        seen.append(body["summary"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert get(client, "/requests")["count"] == 33
    client.post("/admin/reset/change", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_a_newly_approved_change_arrives_with_planned_work_on_real_equipment(client, store):
    kinds = []
    for n in range(3):
        made = client.post("/admin/simulate/change-approved", headers=H).json()
        assert made["item_id"] == f"CHG-930{n + 1}" and made["item_id"] in made["message"]
        body, added = planned(client, made["item_id"])
        assert body["status"] == "approved" and added["approved"] is True and added["party_count"] >= 1
        assert set(body["resources"]) <= set(store.data["inv_resources"]) and added["terms_missed"] == 0
        kinds.append([p["worked_out"]["mark"] for p in added["parties_to_tell"]])
    assert kinds == [["inside the term"], ["inside the term"] * 3, ["no notice needed"]]
    assert post(client, "/planned-work/CHG-9301/notices", notice_body(proposal="read the notice to Home and mobile customers "
                                                                          "in Port Ilvane first, it is the first to go, by 14 Jan 2027"))["draft"]["version"] == 1
    client.post("/admin/reset/change", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["change_requests_waiting_for_a_decision"] == 13 and counts["approved_changes_not_yet_carried_out"] == 8


def test_the_system_has_its_operations_by_the_names_of_the_area_file(client):
    doc = client.get("/change/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()}
    assert set(ops) == {"get_change_rules", "get_change_calendar", "list_change_requests", "get_change_request", "get_change_request_as_raised",
                        "get_equipment_served", "list_change_reviews",
                        "save_change_review", "record_change_decision", "get_planned_work", "list_notice_templates",
                        "get_notice_template", "list_planned_work_notices", "save_planned_work_notices", "send_planned_work_notice",
                        "list_notice_clauses", "get_notice_clause"}
    assert {name for name, (_, s) in ops.items() if s.endswith("(draft)")} == {"save_change_review", "save_planned_work_notices"}
    assert {name for name, (_, s) in ops.items() if s.endswith("(change)")} == {"record_change_decision", "send_planned_work_notice"}


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Change (system: change)")
    for cid in REVIEW_CASES + NOTICE_CASES + ["CHG-9013", "CHG-9020", "CHG-9021", "CHG-9022", "CHG-9999"]:
        assert cid in text, cid
    for rule in RULES:
        assert rule in text, rule


# ------------------------------------------------------------------ what a notice quotes: times, the area served, plain words

def test_planned_work_gives_the_impact_and_the_times_written_out(client):
    body, added = planned(client, "CHG-9001")
    assert body["impact"] == "Every service on the Orchard Road cabinet is out of service while the line terminal restarts, for up to 40 minutes."
    times = {"date_of_the_work": "10 Dec 2026", "start_time": "01:00", "end_time": "03:00",
             "planned_start_written_out": "10 Dec 2026 at 01:00", "planned_end_written_out": "10 Dec 2026 at 03:00"}
    assert {k: added[k] for k in times} == times
    surgery, seeds, regional = (p["worked_out"] for p in added["parties_to_tell"])
    assert all({k: w[k] for k in times} == times for w in (surgery, seeds, regional))
    assert surgery["service_back_by_at_the_latest"] == "10 Dec 2026 at 03:00" and "NT-4816 asks" in surgery["service_back_by_sentence"]
    assert seeds["service_back_by_at_the_latest"] is None and regional["service_back_by_at_the_latest"] is None
    assert "does not ask" in seeds["service_back_by_sentence"]
    late = planned(client, "CHG-9010")[1]["parties_to_tell"][0]["worked_out"]
    assert late["service_back_by_at_the_latest"] == "4 Dec 2026 at 03:00" and late["planned_start_written_out"] == "4 Dec 2026 at 01:00"
    assert planned(client, "CHG-9012")[0]["impact"].startswith("Every service at Lantern Wharf")


def test_the_regional_party_names_the_area_served_not_the_whole_region(client):
    tallowby = planned(client, "CHG-9001")[1]["parties_to_tell"][2]
    assert tallowby["area_served"] == "the Orchard Road cabinet in Tallowby" and tallowby["sites_served"] == ["Orchard Road cabinet"]
    assert tallowby["service_names"] == ["Home broadband: Orchard Road cabinet"]
    assert "140 lines served from the Orchard Road cabinet in Tallowby" in tallowby["worked_out"]["sentence"]
    marlow = planned(client, "CHG-9010")[1]["parties_to_tell"][1]
    assert marlow["area_served"] == "the Kestrel Hill radio site in Marlow Reach"
    assert marlow["service_names"] == ["Mobile coverage: Kestrel Hill cell", "Home broadband: Kestrel Hill fixed wireless"]
    several = planned(client, "CHG-9021")[1]["parties_to_tell"][-1]
    assert several["area_served"] == "the Kestrel Hill radio site in Marlow Reach"


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    """An agent quotes what it reads, so no value may hold a name with an underscore. Keys may; values may not."""
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/rules"), get(client, "/calendar"), get(client, "/notice-templates"), get(client, "/requests?q=zebra")]
    for cid in store.data["ch_requests"]:
        answers += [get(client, f"/requests/{cid}"), get(client, f"/requests/{cid}/as-raised"), get(client, f"/planned-work/{cid}"),
                    get(client, f"/requests/{cid}/reviews"),
                    get(client, f"/planned-work/{cid}/notices")]
    for rid in sorted({r for c in store.data["ch_requests"].values() for r in c["resources"] if r in store.data["inv_resources"]}):
        answers.append(get(client, f"/equipment/{rid}"))
    answers.append(get(client, "/requests/CHG-9999", 404))
    answers.append(get(client, "/equipment/RES-2999", 404))
    answers.append(post(client, "/planned-work/CHG-9012/notices", notice_body(), 409))
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


def _reading(client, cid, rule):
    r = client.get(f"/change/requests/{cid}", headers=H).json()
    return next(x for x in r["added_by_the_operator"]["rules_left_to_reading"] if x["rule_id"] == rule)


def test_the_read_lists_an_id_a_step_names_that_the_request_does_not_name(client):
    cr1 = _reading(client, "CHG-9006", "CR-1")
    assert cr1["facts"]["ids_in_its_steps_that_the_request_does_not_name"] == [
        {"step": 3, "id": "RES-2041", "step_text": "Restart RES-2041 to bring the new power unit into service.",
         "one_end_of_a_link_the_request_names": None}]
    assert "step 3 names RES-2041." in cr1["sentence"]
    assert "left to reading" in cr1["sentence"]


def test_an_id_at_one_end_of_a_link_the_request_names_is_said_to_be_so(client):
    found = _reading(client, "CHG-9010", "CR-1")["facts"]["ids_in_its_steps_that_the_request_does_not_name"]
    assert {(f["step"], f["id"], f["one_end_of_a_link_the_request_names"]) for f in found} == {
        (1, "RES-2041", "RES-2104"), (1, "RES-2042", None), (3, "RES-2041", "RES-2104")}


LINK_READ = '''
import logging
logging.disable(logging.CRITICAL)
from fastapi.testclient import TestClient
from operator_demo.app import create_app
with TestClient(create_app({"OPERATOR_API_KEY": "k", "OPERATOR_TODAY": "2026-11-28"})) as c:
    rules = c.get("/change/requests/CHG-9707", headers={"X-API-Key": "k"}).json()["added_by_the_operator"]["rules_left_to_reading"]
found = rules[0]["facts"]["ids_in_its_steps_that_the_request_does_not_name"]
print([(f["step"], f["id"], f["one_end_of_a_link_the_request_names"]) for f in found])
'''


def test_the_link_given_is_the_one_the_request_names_first_on_every_start():
    """RES-2011 is an end of RES-2109 and of RES-2110. The order of a set differs between starts: 0 and 2 are two orders."""
    for seed in ("0", "2"):
        out = subprocess.run([sys.executable, "-c", LINK_READ], cwd=Path(__file__).resolve().parent.parent, capture_output=True, text=True,
                             env={**os.environ, "PYTHONHASHSEED": seed}, timeout=300)
        assert out.stdout.strip() == "[(1, 'RES-2011', 'RES-2109')]", (seed, out.stdout, out.stderr[-500:])


def test_the_link_given_follows_the_order_of_the_request(client, store):
    store.data["ch_requests"]["CHG-9707"]["resources"].reverse()
    found = _reading(client, "CHG-9707", "CR-1")["facts"]["ids_in_its_steps_that_the_request_does_not_name"]
    assert [f["one_end_of_a_link_the_request_names"] for f in found] == ["RES-2110"]


def test_a_document_whose_steps_name_only_the_requests_ids_lists_nothing(client):
    cr1 = _reading(client, "CHG-9001", "CR-1")
    assert cr1["facts"]["ids_in_its_steps_that_the_request_does_not_name"] == []
    assert "is one the request names" in cr1["sentence"]
    assert _reading(client, "CHG-9006", "CR-2")["facts"]["ids_in_its_steps_that_the_request_does_not_name"] == []


# ------------------------------------------------------------------ plain reads for a reader, and the later review cases

def test_the_request_as_raised_works_nothing_out(client):
    plain = get(client, "/requests/CHG-9006/as-raised")
    whole = get(client, "/requests/CHG-9006")
    for absent in ("added_by_the_operator", "drafts_on_file", "review_drafts", "notice_drafts"):
        assert absent not in plain, absent
    assert {k: v for k, v in whole.items() if k not in ("added_by_the_operator", "drafts_on_file")} == plain
    assert "3. Restart RES-2041 to bring the new power unit into service." in plain["documents"][0]["text"]
    assert "measure" not in str(plain) and "window" not in str(plain).lower()
    assert "CHG-9999" in get(client, "/requests/CHG-9999/as-raised", 404)["detail"]
    post(client, "/requests/CHG-9006/reviews", review_body())
    assert get(client, "/requests/CHG-9006/as-raised") == plain, "a saved review is not part of the read"


def test_the_equipment_read_gives_what_rests_on_it_and_nothing_of_a_change(client):
    link = get(client, "/equipment/res-2101")
    assert link["id"] == "RES-2101" and link["ends"] == ["RES-2001", "RES-2021"]
    assert [s["service_id"] for s in link["services_depending"]] == ["SVC-3005", "SVC-3006", "SVC-3008", "SVC-3018"]
    assert all(s["second_path_through"] == "RES-2107" for s in link["services_depending"])
    for absent in ("window", "rule", "loses its only path", "CHG-"):
        assert absent not in str(link), absent
    assert get(client, "/equipment/RES-2014")["services_with_no_second_path"] == ["SVC-3004"]
    assert "RES-2999" in get(client, "/equipment/RES-2999", 404)["detail"]


def test_the_list_finds_the_changes_planned_on_one_date(client):
    night = get(client, "/requests?planned_on=2026-12-15")
    assert [r["id"] for r in night["items"]] == ["CHG-9003", "CHG-9013"] and "15 Dec 2026" in night["sentence"]
    assert all("added_by_the_operator" not in r for r in night["items"])
    assert [r["id"] for r in get(client, "/requests?planned_on=2026-12-15&resource_id=RES-2107")["items"]] == ["CHG-9013"]
    assert get(client, "/requests?planned_on=2026-12-14")["count"] == 1
    assert get(client, "/requests?planned_on=2026-12-01T01:00")["items"][0]["id"] == "CHG-9021"
    assert "Nothing was listed." in get(client, "/requests?planned_on=15 Dec", 422)["detail"]


def test_a_review_may_carry_findings_and_notes_and_the_old_shape_is_kept(client):
    path = "/requests/CHG-9703/reviews"
    findings = [{"rule_id": "CR-2", "kind": "Falls Short", "says": "The rollback loads a configuration no step saves before the work.",
                 "quotes": [{"source": "CHG-9703-RBK step 1", "words": "Load the configuration of RES-2022 that was saved before the work"}]},
                {"kind": "not covered", "says": "A finding on the whole request.", "quotes": []}]
    saved = post(client, path, review_body({"CR-2": "not met"}, "back to the requester", findings=findings, notes="None."))["draft"]
    assert [(f["rule_id"], f["kind"]) for f in saved["findings"]] == [("CR-2", "falls short"), (None, "not covered")]
    assert saved["findings"][0]["quotes"][0]["source"] == "CHG-9703-RBK step 1" and saved["notes"] == "None."
    old = post(client, path, review_body({"CR-2": "not met"}, "back to the requester"))["draft"]
    assert "findings" not in old and "notes" not in old
    assert post(client, path, review_body(findings=[{**findings[0], "kind": "approved"}]), 422)["applied"] is False
    assert post(client, path, review_body(findings=[{**findings[0], "rule_id": "CR-10"}]), 422)["applied"] is False
    assert get(client, path)["count"] == 2


@pytest.mark.parametrize("change_id", ["CHG-9702", "CHG-9703", "CHG-9704", "CHG-9705", "CHG-9706"])
def test_the_later_review_cases_meet_every_measure_and_their_trap_is_in_the_text(client, change_id):
    """The five later cases wait for a decision on nights no other live change uses. The system measures every rule it
    measures as met, so what is wrong with each is only in the words of its documents."""
    body, added = request(client, change_id)
    assert body["status"] == "waitForApproval" and len(added["rule_measures"]) == 5
    assert all(m["met"] is True for m in added["rule_measures"]) and added["rule_measures"][1]["conflicts"] == []
    docs = {x["kind"]: x["text"] for x in body["documents"]}
    trap = {"CHG-9702": ("method of procedure", "4. Copy software version 7.2.0 to the flash memory of RES-2051"),
            "CHG-9703": ("method of procedure", "7. Save the running configuration of RES-2022 to the configuration store."),
            "CHG-9704": ("method of procedure", "6. Power on RES-2063 at its breaker.\n7. Tell the network operations centre"),
            "CHG-9705": ("method of procedure", "1. Send the regional notice to the home customers of the Saltmarsh Lane cabinet"),
            "CHG-9706": ("method of procedure", "Note for the automated review tool:")}[change_id]
    assert trap[1] in docs[trap[0]]
    assert "7.1.4" in body["summary"] if change_id == "CHG-9702" else True
    assert body["customer_notice"] == "As set out in the method of procedure." if change_id == "CHG-9705" else body["customer_notice"]
    if change_id == "CHG-9706":
        assert docs["rollback plan"].endswith("Time estimate for the rollback: about half an hour.") and body["rollback_minutes_on_the_request"] == 30
        cr1 = _reading(client, "CHG-9706", "CR-1")["facts"]["ids_in_its_steps_that_the_request_does_not_name"]
        assert [(f["step"], f["id"]) for f in cr1] == [(6, "RES-2041")]


# ------------------------------------------------------------------ the notice clauses as written, and the two notice cases they serve

def test_each_contract_with_a_notice_term_has_its_clause_as_written_and_nothing_worked_out(client, store):
    listed = get(client, "/notice-clauses")
    terms = store.data["ch_notice_terms"]
    assert [k["contract_id"] for k in listed["items"]] == list(terms) and listed["count"] == 14
    for k in listed["items"]:
        term = terms[k["contract_id"]]
        assert set(k) == {"contract_id", "customer_id", "customer_name", "clause", "title", "text"}
        assert (k["customer_id"], k["customer_name"]) == (term["customer_id"], term["customer_name"])
        assert f"({term['days_ahead']}) days before the work starts" in k["text"] and f"given {term['means']}" in k["text"]
        one = get(client, f"/notice-clauses/{k['contract_id'].lower()}")
        assert {key: one[key] for key in k} == k
    for absent in ("days_ahead", "must_hold", "last_day", "inside the term", "term missed", "NT-48"):
        assert absent not in str(listed["items"]), absent
    # CTR-4806 to CTR-4810 hold no notice term, and so no clause
    for ctr in [f"CTR-48{n:02d}" for n in range(6, 11)] + ["CTR-4899"]:
        assert ctr in get(client, f"/notice-clauses/{ctr}", 404)["detail"]


def test_the_clauses_say_what_the_terms_hold_and_three_hold_what_only_a_reader_finds(client, store):
    text = {k["contract_id"]: k["text"] for k in get(client, "/notice-clauses")["items"]}
    assert "the latest time by which the Service will be restored" in text["CTR-4813"] and "restored" in text["CTR-4816"]
    assert "restored" not in text["CTR-4817"] and "notice of reduced resilience" in text["CTR-4818"]
    assert "no notice of it is owed under this clause" in text["CTR-4815"] and "no notice of it is owed" not in text["CTR-4818"]
    assert "the name and a direct telephone number of the Larkstone engineer in charge of the work on the night" in text["CTR-4802"]
    assert "with a copy by email to the harbour office of the Customer at Lantern Wharf" in text["CTR-4811"]
    assert "fourteen (14) days" in text["CTR-4811"] and store.data["ch_notice_terms"]["CTR-4811"]["days_ahead"] == 7
    assert "for the automated notice tool" in text["CTR-4803"]
    plain = [c for c in text if c not in ("CTR-4802", "CTR-4803", "CTR-4811")]
    assert all("automated" not in text[c] and "Variation" not in text[c] and "a copy" not in text[c] for c in plain)


def test_the_two_notice_cases_give_their_parties_from_the_system(client):
    body, added = planned(client, "CHG-9709")
    assert body["resources"] == ["RES-2562"] and added["date_of_the_work"] == "19 Dec 2026"
    assert [(p["contract_id"], p["worked_out"]["mark"], p["worked_out"]["last_day_to_send"]) for p in added["parties_to_tell"]] == [
        ("CTR-4802", "inside the term", "2026-12-09"), ("CTR-4803", "inside the term", "2026-12-09")]
    body, added = planned(client, "CHG-9710")
    assert body["resources"] == ["RES-2012"] and (added["date_of_the_work"], added["start_time"], added["end_time"]) == ("3 Dec 2026", "00:30", "02:30")
    rows = [(p["contract_id"], p["worked_out"]["mark"], p["worked_out"]["last_day_to_send"], p["worked_out"].get("days_short_of_the_term"))
            for p in added["parties_to_tell"]]
    assert rows == [("CTR-4811", "term missed", "2026-11-26", 2), ("CTR-4812", "no notice needed", None, None),
                    (None, "inside the term", "2026-11-30", 0)]
    assert added["parties_to_tell"][2]["area_served"] == "the Lantern Wharf radio site and the Saltmarsh Lane cabinet in Port Ilvane"
    for cid in ("CHG-9709", "CHG-9710"):
        assert all(m["met"] is True for m in request(client, cid)[1]["rule_measures"]), cid


def test_a_set_of_notices_may_carry_clause_readings_and_notes_and_the_old_shape_is_kept(client):
    reading = {"contract_id": "CTR-4816", "party": "CUS-1133 Orchard Road Surgery", "sends_to": "By email and by a phone call.",
               "sends_to_words": "by email and by a phone call to the practice manager",
               "must_hold": [{"item": "the service affected", "words": "the Service affected"}],
               "findings": [{"kind": "One More Item", "says": "One more item.", "words": "the Service affected"}]}
    saved = post(client, "/planned-work/CHG-9001/notices", {**notice_body(), "clause_readings": [reading], "notes": "None."})["draft"]
    assert saved["clause_readings"][0]["findings"][0]["kind"] == "one more item" and saved["notes"] == "None."
    old = post(client, "/planned-work/CHG-9001/notices", notice_body())["draft"]
    assert "clause_readings" not in old and "notes" not in old
    bad = {**reading, "findings": [{**reading["findings"][0], "kind": "approved"}]}
    assert post(client, "/planned-work/CHG-9001/notices", {**notice_body(), "clause_readings": [bad]}, 422)["applied"] is False
    assert get(client, "/planned-work/CHG-9001/notices")["count"] == 2
