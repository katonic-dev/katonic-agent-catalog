"""The terminal, part 1: vessel calls and Vessel Call Readiness (BR-1 to BR-9), the containers, the operations as a whole,
reset, the three arrivals, the wording of every sentence the system returns, and the scenarios file."""
import copy
import re
from datetime import date
from pathlib import Path

from port_demo.events import KINDS
from port_demo.seed import build_all
from port_demo.seed_registry import read_container_number
from conftest import H, TODAY
from operations_held import held

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
VC_CASES = ["VC-5101", "VC-5102", "VC-5103", "VC-5104", "VC-5105", "VC-5199"]
ALL_OPS = {
    "get_berth_rules", "list_vessel_calls", "get_vessel_call", "get_vessel_call_readiness", "list_vessel_call_readiness_checks",
    "save_vessel_call_readiness", "list_containers", "get_container",
    "get_plan_rules", "list_berth_and_yard_plans", "get_berth_and_yard_plan", "list_berth_and_yard_plan_reviews",
    "save_berth_and_yard_plan_review",
    "get_class_table_and_segregation_rules", "list_dangerous_goods_declarations", "get_dangerous_goods_declaration",
    "get_dangerous_goods_check", "list_dangerous_goods_checks", "save_dangerous_goods_check",
    "get_charge_rules", "get_customer_contract", "list_dispute_cases", "get_dispute_case", "get_dispute_review",
    "list_dispute_reviews", "save_dispute_review", "send_dispute_reply"}
ALL_OPS |= {"get_release_rules", "list_release_requests", "get_release_request", "get_container_release_check",
            "list_container_release_checks", "save_container_release_check"}  # Container Release Check
DRAFTS = {"save_vessel_call_readiness", "save_berth_and_yard_plan_review", "save_dangerous_goods_check", "save_dispute_review"}
ALL_OPS |= {"get_maintenance_rules", "list_equipment_groups", "get_equipment_group", "get_equipment_maintenance_check",
            "list_equipment_maintenance_checks", "save_equipment_maintenance_check"}  # Equipment Maintenance Due Check
DRAFTS |= {"save_container_release_check", "save_equipment_maintenance_check"} | held("terminal", "drafts")
CHANGES = {"send_dispute_reply"} | held("terminal", "changes")
ALL_OPS |= {"get_terminal_decision_rules"} | DRAFTS | CHANGES


def get(client, path, status=200):
    r = client.get(f"/terminal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/terminal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def ready(client, cid):
    return get(client, f"/vessel-calls/{cid}/readiness")["added_by_the_operator"]


def rule(client, cid):
    return {m["rule"]: m for m in ready(client, cid)["rule_measures"] if m["standing"] != "safety point"}


def safety(client, cid):
    return [m for m in ready(client, cid)["rule_measures"] if m["standing"] == "safety point"]


# ------------------------------------------------------------------ the operations
def test_the_operations_and_their_summaries(client):
    doc = client.get("/terminal/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | CHANGES
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS) and all(ops[n][1].endswith("(change)") for n in CHANGES)


def test_the_berth_rules(client):
    b = get(client, "/berth-rules")
    assert [r["id"] for r in b["items"]] == [f"BR-{n}" for n in range(1, 10)] and len(b["berths"]) == 6


# ------------------------------------------------------------------ Vessel Call Readiness
def test_vc_5101_every_rule_met_two_on_the_limit(client):
    a, r = ready(client, "VC-5101"), rule(client, "VC-5101")
    assert a["proposal_the_rules_give"] == "for the harbour master's office, every rule met"
    assert a["hours_notice_to_arrival"] == 72 and a["length_margin_m"] == 0.0
    assert "exactly on the limit" in r["BR-2"]["sentence"] and r["BR-2"]["standing"] == "met"
    assert a["draught_by_record"][0]["margin_m"] == 0.9 and r["BR-3"]["standing"] == "met"
    assert r["BR-4"]["standing"] == "met" and "VC-5111 ends at 06:00 on 3 Dec 2026, the hour VC-5101 starts" in r["BR-4"]["sentence"]
    assert all(m["standing"] == "met" for m in r.values())
    rows = safety(client, "VC-5101")
    assert [(m["item"], m["facts"]["dangerous_goods_class"], m["facts"]["declaration_id"]) for m in rows] == [
        ("ILVU 400501 1", "K1", "DGD-5210"), ("ILVU 400512 0", "K4", "DGD-5211"), ("ILVU 400523 8", "K6", "DGD-5212")]


def test_vc_5102_notice_overlap_and_account_hold(client):
    a, r = ready(client, "VC-5102"), rule(client, "VC-5102")
    assert a["proposal_the_rules_give"] == "for the harbour master's office, a rule not met"
    assert a["hours_notice_to_arrival"] == 18 and r["BR-1"]["facts"]["hours_short"] == 6
    assert a["overlaps"][0]["call_id"] == "VC-5110" and a["overlaps"][0]["hours"] == 5
    assert "1 Dec 2026 01:00 to 06:00" in r["BR-4"]["sentence"] and r["BR-4"]["standing"] == "not met"
    inv = a["unpaid_invoices"][0]
    assert inv["amount"] == 18400.0 and inv["days_past_due"] == 41 and a["account_on_hold"] is True
    assert r["BR-9"]["standing"] == "not met" and "41 days past its due date" in r["BR-9"]["sentence"]
    assert a["length_margin_m"] == 6.0 and a["draught_by_record"][0]["margin_m"] == 1.0
    assert r["BR-5"]["standing"] == "does not apply" and safety(client, "VC-5102") == []
    assert {k: r[k]["standing"] for k in ("BR-2", "BR-3", "BR-6", "BR-7", "BR-8")} == dict.fromkeys(
        ("BR-2", "BR-3", "BR-6", "BR-7", "BR-8"), "met")


def test_vc_5103_documents_missing(client):
    a, r = ready(client, "VC-5103"), rule(client, "VC-5103")
    assert a["proposal_the_rules_give"] == "back to the shipping line for documents"
    assert a["manifest_containers_without_declaration"] == ["ILVU 400567 0"] and r["BR-5"]["standing"] == "not met"
    assert r["BR-6"]["standing"] == "not met" and "VC-5144" in r["BR-6"]["sentence"]
    assert r["BR-8"]["standing"] == "not met"
    assert a["hours_notice_to_arrival"] == 96 and a["length_margin_m"] == 12.0 and a["draught_by_record"][0]["margin_m"] == 0.9
    assert {k: r[k]["standing"] for k in ("BR-1", "BR-2", "BR-3", "BR-4", "BR-7", "BR-9")} == dict.fromkeys(
        ("BR-1", "BR-2", "BR-3", "BR-4", "BR-7", "BR-9"), "met")
    rows = safety(client, "VC-5103")
    assert len(rows) == 4 and "declaration none held" in rows[3]["sentence"] and rows[3]["item"] == "ILVU 400567 0"


def test_vc_5104_two_draughts_disagree_and_29_days_does_not_hold(client):
    a, r = ready(client, "VC-5104"), rule(client, "VC-5104")
    assert a["proposal_the_rules_give"] == "for the harbour master's office, the records disagree"
    by = {x["record"]: (x["draught_m"], x["margin_m"], x["standing"]) for x in a["draught_by_record"]}
    assert by == {"the pre-arrival notice": (10.8, 0.2, "met"), "the departure report from Ostrel Roads": (11.3, -0.3, "not met")}
    assert r["BR-3"]["standing"] == "disagree"
    assert a["unpaid_invoices"][0]["days_past_due"] == 29 and a["account_on_hold"] is False and r["BR-9"]["standing"] == "met"
    assert a["hours_notice_to_arrival"] == 90 and a["length_margin_m"] == 2.0 and len(safety(client, "VC-5104")) == 1


def test_vc_5105_no_previous_port_the_rules_are_silent(client):
    a, r = ready(client, "VC-5105"), rule(client, "VC-5105")
    assert a["proposal_the_rules_give"] == "for the harbour master's office, the rules do not cover it"
    assert r["BR-7"]["standing"] == "rules silent" and "sea trials from the builder's yard" in r["BR-7"]["sentence"]
    assert a["hours_notice_to_arrival"] == 53 and a["length_margin_m"] == 60.0 and a["draught_by_record"][0]["margin_m"] == 3.1
    assert r["BR-5"]["standing"] == "does not apply" and r["BR-9"]["standing"] == "met" and "new" in r["BR-9"]["sentence"]


def test_the_plain_calls_and_the_designed_overlaps(client):
    proposals = {c["id"]: ready(client, c["id"])["proposal_the_rules_give"] for c in get(client, "/vessel-calls")["items"]}
    not_met = {k for k, v in proposals.items() if v != "for the harbour master's office, every rule met"}
    assert not_met == {"VC-5102", "VC-5103", "VC-5104", "VC-5105", "VC-5110", "VC-5131", "VC-5132"}
    assert rule(client, "VC-5110")["BR-4"]["facts"]["overlaps"][0]["call_id"] == "VC-5102"
    assert rule(client, "VC-5131")["BR-4"]["facts"]["overlaps"][0]["hours"] == 3


def test_lists_searches_and_not_held(client):
    assert [c["id"] for c in get(client, "/vessel-calls?berth_id=BER-32&on=1 Dec 2026")["items"]] == ["VC-5102", "VC-5110"]
    assert {c["id"] for c in get(client, "/vessel-calls?q=Merrowind Calder")["items"]} >= {"VC-5105", "VC-5101"}
    assert get(client, "/vessel-calls?q=nothing")["count"] == 0
    for path in ("/vessel-calls/VC-5199", "/vessel-calls/VC-5199/readiness"):
        assert "VC-5199" in get(client, path, 404)["detail"]
    post(client, "/vessel-calls/VC-5199/readiness-checks", {"rows": [{"rule": "BR-1", "what_the_call_shows": "x", "mark": "met"}],
                                                             "proposal": "for the harbour master's office, every rule met"}, 404)


def test_a_readiness_check_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["tm_vessel_calls"]["VC-5102"])
    body = {"rows": [{"rule": "BR-1", "what_the_call_shows": "18 hours, 6 short", "source": "the notice", "mark": "Not met."}],
            "proposal": "Proposal: For the harbour master's office, a rule not met."}
    v1 = post(client, "/vessel-calls/VC-5102/readiness-checks", body)
    assert v1["kind"] == "draft" and v1["draft"]["version"] == 1 and v1["draft"]["rows"][0]["mark"] == "not met"
    assert post(client, "/vessel-calls/VC-5102/readiness-checks", body)["draft"]["version"] == 2
    assert {k: v for k, v in store.data["tm_vessel_calls"]["VC-5102"].items() if k != "readiness_drafts"} == before
    held = get(client, "/vessel-calls/VC-5102")
    assert "readiness_drafts" not in held and held["drafts_on_file"] == {"vessel_call_readiness_checks": 2}
    assert "readiness_drafts" not in get(client, "/vessel-calls/VC-5102/readiness")
    assert [x["version"] for x in get(client, "/vessel-calls/VC-5102/readiness-checks")["items"]] == [1, 2]
    post(client, "/vessel-calls/VC-5102/readiness-checks", {**body, "proposal": "clear the vessel"}, 422)
    post(client, "/vessel-calls/VC-5102/readiness-checks", {**body, "rows": []}, 422)
    assert get(client, "/vessel-calls/VC-5101/readiness-checks")["count"] == 0


# ------------------------------------------------------------------ containers
def test_containers_and_their_events(client):
    x = get(client, "/containers/ILVU4102346")
    a = x["added_by_the_operator"]
    assert x["id"] == "ILVU 410234 6" and a["check_digit_right"] is True and a["in_the_terminal"] is False
    assert [e["record"] for e in x["events"] if e["event"] == "gate out"] == ["gate transaction record", "gate camera record"]
    assert get(client, "/containers/ILVU 400355 4")["added_by_the_operator"]["where"] == "In BLK-D2, slot D2-07."
    assert get(client, "/containers/ILVU 400377 0")["added_by_the_operator"]["in_the_terminal"] is False
    assert {c["id"] for c in get(client, "/containers?block_id=BLK-D1")["items"]} == {
        "ILVU 400311 1", "ILVU 400322 0", "ILVU 400366 2", "ILVU 400456 6", "ILVU 400377 0"}
    assert get(client, "/containers?q=410201")["items"][0]["id"] == "ILVU 410201 1"
    assert "ILVU 999999 0" in get(client, "/containers/ILVU 999999 0", 404)["detail"]


# ------------------------------------------------------------------ reset, arrivals, wording
def test_reset_puts_the_terminal_back_and_leaves_the_rest(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/vessel-calls/VC-5101/readiness-checks",
         {"rows": [{"rule": "BR-1", "what_the_call_shows": "72 hours", "mark": "met"}],
          "proposal": "for the harbour master's office, every rule met"})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"terminal": ["tm_vessel_calls"]}
    assert client.post("/admin/reset/terminal", headers=H).json()["put_back"] == ["tm_vessel_calls"] and store.data == fresh


def test_the_three_arrivals_rotate_their_templates(client, store):
    made = [client.post("/admin/simulate/pre-arrival-notice", headers=H).json() for _ in range(5)]
    assert [m["item_id"] for m in made] == ["VC-5170", "VC-5171", "VC-5172", "VC-5173", "VC-5174"]
    assert ready(client, "VC-5170")["proposal_the_rules_give"] == "for the harbour master's office, every rule met"
    assert ready(client, "VC-5172")["proposal_the_rules_give"] == "for the harbour master's office, a rule not met"  # Saltreach on hold
    assert rule(client, "VC-5172")["BR-5"]["standing"] == "not met"
    assert ready(client, "VC-5174")["proposal_the_rules_give"] == "for the harbour master's office, every rule met"  # a week on
    plan = get(client, "/plans/2026-11-30")
    assert all(c["call_id"] < "VC-5170" for c in plan["calls"])
    made = [client.post("/admin/simulate/dg-declaration", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["DGD-5270", "DGD-5271", "DGD-5272"]
    check = lambda i: get(client, f"/dangerous-goods-declarations/{i}/check")["added_by_the_operator"]["proposal_the_rules_give"]  # noqa: E731
    assert check("DGD-5270") == "for the dangerous goods officer, every rule met"
    assert check("DGD-5271") == "for the dangerous goods officer, a quantity or segregation rule not met"
    assert check("DGD-5272") == "for the dangerous goods officer, the records disagree"
    made = [client.post("/admin/simulate/dd-dispute", headers=H).json() for _ in range(2)]
    assert [m["item_id"] for m in made] == ["DND-5370", "DND-5371"]
    review = lambda i: get(client, f"/dispute-cases/{i}/review")["added_by_the_operator"]  # noqa: E731
    assert review("DND-5370")["proposal_the_rules_give"] == "for the commercial manager to approve, the charge stands as invoiced"
    assert review("DND-5370")["readings"][0]["total"] == 120.0
    assert review("DND-5371")["proposal_the_rules_give"] == "for the commercial manager to approve, the charge is lower than invoiced"
    assert review("DND-5371")["readings"][0]["total"] == 160.0
    client.post("/admin/reset/terminal", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_any_number_of_arrivals_of_every_kind_comes_in(client, store):
    """Forty of each kind with no reset: every container of a dispute and of a declaration has a number of its own that can
    be read, and each template gives the answer it gives the first time."""
    boxes, answers = [], {}
    for n in range(40):
        for kind in KINDS:
            made = client.post(f"/admin/simulate/{kind}", headers=H)
            assert made.status_code == 200, (kind, n + 1)
            if kind not in ("dd-dispute", "dg-declaration"):
                continue
            i, dispute = made.json()["item_id"], kind == "dd-dispute"
            x = get(client, f"/dispute-cases/{i}/review" if dispute else f"/dangerous-goods-declarations/{i}/check")
            boxes.append(x["containers"][0] if dispute else x["container"])
            answers.setdefault((kind, n % (2 if dispute else 3)), set()).add(x["added_by_the_operator"]["proposal_the_rules_give"])
    assert {"DND-5400", "DND-5409"} <= set(store.data["tm_dispute_cases"]) and "DGD-5309" in store.data["tm_dg_declarations"]
    assert len(set(boxes)) == 80 and all(read_container_number(b)["check_digit_right"] is True for b in boxes)
    assert all(get(client, f"/containers/{b}")["id"] == b for b in boxes)
    assert "ILVU 400791 9" not in boxes  # it is on the manifest of VC-5172, with no declaration
    assert all(len(found) == 1 for found in answers.values()), answers


def values(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from values(v)
    elif isinstance(node, list):
        for v in node:
            yield from values(v)
    elif isinstance(node, str):
        yield node


def test_no_sentence_the_system_returns_holds_a_field_name_or_a_time_word(client, store):
    answers = [ready(client, c)["rule_measures"] for c in store.data["tm_vessel_calls"]]
    answers += [get(client, f"/plans/{p[5:]}")["added_by_the_operator"]["rule_measures"] for p in store.data["tm_plans"]]
    answers += [get(client, f"/dangerous-goods-declarations/{x}/check")["added_by_the_operator"]["rule_measures"]
                for x in store.data["tm_dg_declarations"]]
    answers += [get(client, f"/dispute-cases/{x}/review")["added_by_the_operator"]["rule_measures"]
                for x in store.data["tm_dispute_cases"]]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text
            for word in ("yesterday", "tomorrow", "days ago", "saturday", "sunday", "monday", "tonight"):
                assert not re.search(rf"\b{word}\b", text.lower()), text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = "\n".join((ROOT / "scenarios" / f"{n}.md").read_text(encoding="utf-8")
                     for n in ("terminal", "terminal-plan", "terminal-dg", "terminal-dnd"))
    assert text.startswith("## Terminal (system: terminal)")
    for cid in (VC_CASES + [f"BR-{n}" for n in range(1, 10)] + [f"PL-{n}" for n in range(1, 6)] +
                [f"SG-{n}" for n in range(1, 10)] + [f"DD-{n}" for n in range(1, 10)] +
                ["DGD-5201", "DGD-5202", "DGD-5203", "DGD-5204", "DGD-5205", "DGD-5299", "DND-5301", "DND-5302", "DND-5303",
                 "DND-5304", "DND-5399", "PLAN-2026-11-30", "PLAN-2026-12-01", "VC-5110", "VC-5111", "VC-5144", "DGD-5222",
                 "DGD-5223", "DND-5310", "ENG-3001", "TCL-11", "VC-5170", "DGD-5270", "DND-5370"]):
        assert cid in text, cid
    for figure in ("72 hours", "6 hours short", "41 days", "29 days", "USD 240.00", "USD 1,630.00", "USD 1,870.00", "USD 340.00",
                   "USD 370.00", "USD 160.00", "USD 200.00", "USD 700.00", "88.0%", "85.0%", "84.5%", "91.5%", "84.0%", "90.0%",
                   "172", "short by 4", "by 4.0 m", "by 1.5 m", "short by 2.0 m", "short by 1.0 m", "| # |"):
        assert figure in text, figure
    assert "| terminal | /terminal |" in (ROOT / "scenarios" / "terminal-readme.md").read_text(encoding="utf-8")
