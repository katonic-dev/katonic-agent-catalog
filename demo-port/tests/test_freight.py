"""The freight system: shipment exceptions (EX-1 to EX-9), carrier invoices (AU-1 to AU-9), proof of delivery disputes (PD-1 to
PD-8) and the driver hours and vehicle check (FL-1 to FL-9). Every right answer of scenarios/freight*.md proved against the
service, the limits that must not fire, the refusals, the drafts, the arrivals and the register additions."""
import pytest
import copy
import re
from datetime import date
from pathlib import Path

from port_demo.seed import build_all
from port_demo.seed_registry import container_number
from conftest import H, TODAY
from operations_held import held


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT.parent / "logistics" / "spec" / "03-freight-and-fleet.md"
PARTS = ("freight", "freight-invoices", "freight-pod", "freight-fleet")
ALL_OPS = {"get_exception_rules", "get_freight_contract", "list_shipments", "get_shipment", "list_shipment_exceptions",
           "get_shipment_exception_triage", "list_exception_triages", "save_exception_triage", "get_audit_rules",
           "get_carrier_contract", "list_carrier_invoices", "get_carrier_invoice", "get_carrier_invoice_audit",
           "list_carrier_invoice_audits", "save_carrier_invoice_audit", "get_delivery_rules", "list_delivery_disputes",
           "get_delivery_dispute", "get_delivery_dispute_review", "list_delivery_dispute_reviews",
           "save_delivery_dispute_review", "get_fleet_rules", "list_duty_records", "get_duty_record",
           "get_driver_and_vehicle_check", "list_driver_and_vehicle_checks", "save_driver_and_vehicle_check"}
ALL_OPS |= {"get_cycle_count_rules", "list_cycle_counts", "get_cycle_count", "get_cycle_count_review",
            "list_cycle_count_reviews", "save_cycle_count_review"}  # Warehouse Cycle Count Review
ALL_OPS |= {"get_route_cost_rules", "list_route_cost_months", "get_route_cost_month", "get_route_cost_review",
            "list_route_cost_reviews", "save_route_cost_review"}  # Route Cost Variance Review
ALL_OPS |= {"get_cold_chain_rules", "list_reefer_shipments", "get_reefer_shipment", "get_cold_chain_excursion_review",
            "list_cold_chain_excursion_reviews", "save_cold_chain_excursion_review"}  # Cold Chain Excursion Review
NEW_SAVES = {"save_cycle_count_review", "save_route_cost_review", "save_cold_chain_excursion_review"} | held("freight", "drafts")
CHANGES = held("freight", "changes")
ALL_OPS |= {"get_freight_decision_rules"} | NEW_SAVES | CHANGES


def get(client, path, status=200):
    r = client.get(f"/freight{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/freight{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rows(added):
    return {m["item"]: m for m in added["rule_measures"]}


def triage(client, sid):
    return get(client, f"/shipments/{sid}/exception-triage")["added_by_the_operator"]


def audit(client, cid):
    return get(client, f"/carrier-invoices/{cid}/audit")["added_by_the_operator"]


def review(client, pid):
    return get(client, f"/delivery-disputes/{pid}/review")["added_by_the_operator"]


def day(client, query=""):
    return get(client, f"/driver-checks{query}")["added_by_the_operator"]


# ------------------------------------------------------------------ the service and the register
def test_the_operations_and_their_marks(client):
    doc = client.get("/freight/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    posts = {k for k, (m, _) in ops.items() if m == "post"}
    assert posts == {"save_exception_triage", "save_carrier_invoice_audit", "save_delivery_dispute_review",
                     "save_driver_and_vehicle_check"} | NEW_SAVES | CHANGES
    assert all(ops[k][1].endswith("(change)" if k in CHANGES else "(draft)") for k in posts)


def test_the_register_additions(client):
    found = client.get("/registry/parties?q=Brackwater Sallowmere", headers=H).json()["items"]
    assert [p["id"] for p in found] == ["PTY-1170", "PTY-1185"] and found[0]["kind"] == "customer"
    d = build_all(date.fromisoformat(TODAY))
    assert [d["rg_parties"][f"PTY-{n}"]["name"] for n in (1174, 1176, 1179)] == [
        "Lindenhay Electronics", "Wyecombe Builders Merchants", "Ashwend Community Kitchen"]
    assert "PTY-1186" not in d["rg_parties"]
    ulla = client.get("/registry/drivers/DRV-640", headers=H).json()
    assert ulla["name"] == "Ulla Brenner" and ulla["employer"] == "own fleet" and ulla["dangerous_goods_trained"] is False
    assert "VEH-740" not in d["rg_vehicles"]


def test_every_container_number_carries_the_check_digit_worked_out_the_standard_way():
    d = build_all(date.fromisoformat(TODAY))
    boxes = {s["container"] for s in d["fr_shipments"].values() if s.get("container")}
    for number in boxes:
        assert container_number(number[:4], number[5:11]) == number, number
    assert {"ILVU 710101 9", "ILVU 710112 7", "ILVU 710123 5", "ILVU 710134 3", "ILVU 710145 1", "ILVU 710156 0",
            "ILVU 710167 8", "ILVU 400377 0"} <= boxes


def test_the_mcp_read_answers_with_the_id(client):
    s = get(client, "/shipments/SHP-7101")
    assert s["id"] == "SHP-7101" and s["drafts_on_file"] == {"exception_triages": 0}
    assert s["added_by_the_operator"]["customer"] == "Brackwater Home Stores (PTY-1170)"
    assert "SHP-7199" in get(client, "/shipments/SHP-7199", 404)["detail"]


# ------------------------------------------------------------------ Shipment Exception Triage
def test_shp_7101_an_estimate_never_makes_it_late(client):
    a = triage(client, "SHP-7101")
    assert a["proposal_the_rules_give"] == "for the customer service team, the customer to be told"
    assert a["promised_time"]["promised"] == "2026-12-01T14:00"
    r = rows(a)
    assert r["hours late"]["standing"] == "not late" and a["hours_late_by_record"] == []
    assert a["estimates_not_counted"][0]["minutes_after_the_promise"] == 330
    assert "5 hours 30 after the promise, is an estimate" in r["hours late"]["sentence"]
    assert a["holder_worked_out"]["holder"] == "the carrier" and "DEP-58" in r["who holds it"]["sentence"]
    assert r["contract promise"]["standing"] == "recorded" and "not met" in r["contract promise"]["sentence"]
    assert "dangerous goods" not in r
    assert a["earlier_exceptions_on_the_lane"]["counted"] == ["SHP-7111"] and r["earlier exceptions on the lane"]["standing"] == "counted"
    assert a["route_worked_out"] == "for the customer service team, the customer to be told"


def test_shp_7102_dangerous_goods_damaged_goes_to_the_operations_controller(client):
    a = triage(client, "SHP-7102")
    assert a["proposal_the_rules_give"] == "for the operations controller, a shipment to move"
    r = rows(a)
    dg = r["dangerous goods"]
    assert dg["standing"] == "safety point" and dg["sentence"].startswith("ILVU 400377 0, class K4, corrosive substances")
    assert a["dangerous_goods_worked_out"]["declaration_id"] == "DGD-5227"
    assert "3 photos" in r["kind and evidence"]["sentence"] and a["promised_time"]["promised"] == "2026-12-01T10:05"
    assert r["hours late"]["standing"] == "not late" and a["holder_worked_out"]["holder"] == "the carrier"
    assert a["earlier_exceptions_on_the_lane"]["count"] == 0
    assert "would also go to the claims team" in a["route_sentence"]


def test_shp_7103_short_and_a_repeat_with_one_outside_the_window(client):
    a = triage(client, "SHP-7103")
    assert a["proposal_the_rules_give"] == "for the claims team, a claim to open"
    assert a["short_worked_out"]["short_by"] == 4
    assert a["promised_time"]["promised"] == "2026-11-28T09:00"
    b = a["hours_late_by_record"][0]
    assert b["minutes_late"] == -60 and b["standing"] == "on time" and "1 hour before" in b["sentence"]
    assert a["holder_worked_out"]["holder"] == "the customer"
    e = a["earlier_exceptions_on_the_lane"]
    assert e["counted"] == ["SHP-7112", "SHP-7113", "SHP-7114"] and e["window_from"] == "2026-10-29"
    assert e["not_counted_outside_the_window"] == ["SHP-7115"] and e["repeat_on_the_lane"] is True
    assert rows(a)["earlier exceptions on the lane"]["standing"] == "repeat on the lane"


def test_shp_7104_the_feed_and_the_handheld_disagree(client):
    a = triage(client, "SHP-7104")
    assert a["proposal_the_rules_give"] == "for the operations controller, the records disagree"
    by = {b["record"]: b for b in a["hours_late_by_record"]}
    assert by["the carrier's event feed"]["minutes_late"] == 760 and by["the carrier's event feed"]["meets_claim_threshold"] is False
    assert by["the driver's handheld"]["minutes_late"] == 1530 and by["the driver's handheld"]["meets_claim_threshold"] is True
    assert {r["by"]: r["route"] for r in a["routes_by_record"]} == {
        "the carrier's event feed": "for the customer service team, the customer to be told",
        "the driver's handheld": "for the claims team, a claim to open"}
    r = rows(a)
    assert r["hours late"]["standing"] == "disagree" and "12 hours 40 late" in r["hours late"]["sentence"]
    assert "25 hours 30 late" in r["hours late"]["sentence"] and r["contract promise"]["standing"] == "disagree"


def test_shp_7105_a_hold_by_another_body_is_silent(client):
    a = triage(client, "SHP-7105")
    assert a["proposal_the_rules_give"] == "for the operations controller, the rules do not cover it"
    r = rows(a)
    assert r["who holds it"]["standing"] == "rules silent" and "Meridia Medicines Office" in r["who holds it"]["sentence"]
    assert a["promised_time"]["promised"] == "2026-12-01T05:00" and r["hours late"]["standing"] == "not late"
    assert [x["route"] for x in a["routes_by_record"]] == ["for the operations controller, a shipment to move",
                                                           "for the customer service team, the customer to be told"]
    assert a["earlier_exceptions_on_the_lane"]["counted"] == ["SHP-7116", "SHP-7117"]


def test_the_exception_list_the_plain_shipments_and_the_triage_draft(client, store):
    found = get(client, "/exceptions?lane=QMNGZ&kind=short")["items"]
    assert [x["shipment_id"] for x in found] == ["SHP-7103", "SHP-7112", "SHP-7113"]
    assert len(get(client, "/exceptions?state=open")["items"]) == 5
    assert get(client, "/exceptions?customer=Nobody Here")["count"] == 0
    plain = triage(client, "SHP-7150")
    assert plain["proposal_the_rules_give"] is None and "No exception is raised" in plain["exception_sentence"]
    assert get(client, "/customer-contracts/PTY-1179")["authorised_receivers"] is None
    assert "PTY-1199" in get(client, "/customer-contracts/PTY-1199", 404)["detail"]
    before = copy.deepcopy(store.data["fr_shipments"]["SHP-7103"])
    body = {"rows": [{"point": "kind and evidence", "what_the_records_show": "20 against 24, 4 pallets short", "rule": "EX-1",
                      "mark": "Recorded"}], "proposal": "Proposal: for the claims team, a claim to open."}
    saved = post(client, "/shipments/SHP-7103/exception-triages", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert {k: v for k, v in store.data["fr_shipments"]["SHP-7103"].items() if k != "triage_drafts"} == before
    assert get(client, "/shipments/SHP-7103")["drafts_on_file"] == {"exception_triages": 1}
    assert "triage_drafts" not in get(client, "/shipments/SHP-7103/exception-triage")
    assert get(client, "/shipments/SHP-7103/exception-triages")["count"] == 1
    post(client, "/shipments/SHP-7103/exception-triages", {**body, "proposal": "reroute SHP-7103"}, 422)
    post(client, "/shipments/SHP-7199/exception-triages", body, 404)


# ------------------------------------------------------------------ Carrier Invoice Audit
def lines(a):
    return {x["line"]: x for x in a["lines_worked_out"]}


def test_cin_7201_exactly_at_the_tolerance_and_the_card_of_the_shipment_date(client):
    a = audit(client, "CIN-7201")
    assert a["proposal_the_rules_give"] == "for the freight payables officer, every line within the tolerance"
    x = lines(a)
    assert (x[1]["card"], x[1]["expected"], x[1]["variance"], x[1]["tolerance"], x[1]["within_tolerance"]) == (
        "B", 530.0, 10.6, 10.6, True)
    assert x[1]["standing"] == "within tolerance" and "exactly at the tolerance, within" in x[1]["sentence"]
    assert (x[2]["expected"], x[2]["standing"]) == (74.2, "as expected") and x[3]["expected"] == 18.0
    assert (x[4]["card"], x[4]["expected"], x[4]["standing"]) == ("A", 420.0, "as expected")
    assert "card B starts on 21 Nov 2026, after the shipment date" in x[4]["sentence"]
    assert x[5]["expected"] == 50.4
    w = x[6]["by_record"][0]
    assert (w["minutes_at_the_site"], w["chargeable_minutes"], x[6]["expected"]) == (110, 50, 37.5)
    t = a["totals"]
    assert (t["invoiced"], t["expected_for_the_lines_priced"], t["variance_of_the_lines_priced"]) == (1140.7, 1130.1, 10.6)
    assert rows(a)["Duplicates"]["standing"] == "not a duplicate"


def test_cin_7202_both_ways_and_a_charge_not_in_the_contract(client):
    a = audit(client, "CIN-7202")
    assert a["proposal_the_rules_give"] == "for the freight payables officer, lines outside the tolerance"
    x = lines(a)
    assert x[1]["standing"] == "as expected"
    assert (x[2]["expected"], x[2]["variance"], x[2]["tolerance"], x[2]["standing"]) == (38.0, 19.0, 10.0, "overcharged")
    w = x[3]["by_record"][0]
    assert (w["minutes_at_the_site"], w["chargeable_minutes"]) == (210, 150)
    assert (x[3]["expected"], x[3]["variance"], x[3]["standing"]) == (100.0, -20.0, "undercharged")
    assert (x[4]["expected"], x[4]["variance"], x[4]["standing"]) == (0.0, 35.0, "not in the contract")
    t = a["totals"]
    assert (t["invoiced"], t["expected_for_the_lines_priced"], t["variance_of_the_lines_priced"]) == (552.0, 518.0, 34.0)


def test_cin_7203_duplicates_and_a_shipment_not_held(client):
    a = audit(client, "CIN-7203")
    assert a["proposal_the_rules_give"] == "for the freight payables officer, a duplicate or a shipment not held"
    assert a["duplicates_by_number"] == ["CIN-7213"]
    assert a["duplicate_lines"] == [{"line": 1, "invoice_id": "CIN-7213", "other_line": 1, "container": "ILVU 710134 3",
                                     "shipment_date": "2026-11-15"}]
    r = rows(a)
    assert r["line 1 SHP-7124 base"]["standing"] == "duplicate" and lines(a)[1]["expected"] == 350.0
    assert r["line 2 SHP-7127 base"]["standing"] == "as expected"
    assert a["same_container_on_another_date"][0]["line"] == 2 and "is not a duplicate" in r["Duplicates"]["sentence"]
    assert r["line 3 SHP-7199 base"]["standing"] == "shipment not held" and lines(a)[3]["expected"] is None
    t = a["totals"]
    assert (t["invoiced"], t["expected_for_the_lines_priced"], t["not_priced"]) == (1050.0, 700.0, 350.0)


def test_cin_7204_the_handheld_and_the_gate_log_disagree(client):
    a = audit(client, "CIN-7204")
    assert a["proposal_the_rules_give"] == "for the freight payables officer, the records disagree"
    x = lines(a)
    assert (x[1]["expected"], x[2]["expected"]) == (440.0, 61.6)
    by = {b["record"]: b for b in x[3]["by_record"]}
    hh, gl = by["the driver's handheld"], by["the site's gate log"]
    assert (hh["minutes_at_the_site"], hh["chargeable_minutes"], hh["expected"], hh["variance"]) == (180, 120, 90.0, 0.0)
    assert (gl["minutes_at_the_site"], gl["chargeable_minutes"], gl["expected"], gl["variance"]) == (125, 65, 48.75, 41.25)
    assert gl["within_tolerance"] is False and x[3]["standing"] == "disagree"
    assert {b["record"]: b["expected"] for b in a["totals"]["expected_by_record"]} == {
        "the driver's handheld": 591.6, "the site's gate log": 550.35}
    assert a["totals"]["invoiced"] == 591.6


def test_cin_7205_a_container_size_the_card_does_not_price(client):
    a = audit(client, "CIN-7205")
    assert a["proposal_the_rules_give"] == "for the freight payables officer, the rules do not cover it"
    x = lines(a)
    assert (x[1]["expected"], x[2]["expected"]) == (390.0, 31.2)
    assert x[3]["standing"] == "rules silent" and "holds nothing for 45 ft" in x[3]["sentence"]
    assert x[4]["standing"] == "rules silent" and "8% of a base the card does not price" in x[4]["sentence"]
    t = a["totals"]
    assert (t["invoiced"], t["expected_for_the_lines_priced"], t["not_priced"]) == (939.6, 421.2, 518.4)


def test_the_paid_invoices_the_list_and_the_audit_draft(client, store):
    for n in (7210, 7211, 7212, 7214):
        assert audit(client, f"CIN-{n}")["proposal_the_rules_give"].endswith("every line within the tolerance"), n
    paid = get(client, "/carrier-invoices?state=approved and paid")["items"]
    assert [x["id"] for x in paid] == ["CIN-7210", "CIN-7211", "CIN-7212", "CIN-7213", "CIN-7214"]
    assert [x["id"] for x in get(client, "/carrier-invoices?number=DH-5502")["items"]] == ["CIN-7203", "CIN-7213"]
    assert [x["id"] for x in get(client, "/carrier-invoices?container=ILVU7101343")["items"]] == ["CIN-7203", "CIN-7213"]
    assert get(client, "/carrier-contracts/PTY-1129")["cards"][1]["first_day"] == "2026-11-21"
    assert "CIN-7299" in get(client, "/carrier-invoices/CIN-7299/audit", 404)["detail"]
    before = copy.deepcopy(store.data["fr_carrier_invoices"]["CIN-7202"])
    body = {"rows": [{"line": "line 2 SHP-7123 fuel", "what_the_invoice_and_the_card_show": "expected 38.00",
                      "rule": "AU-3", "mark": "Overcharged"}],
            "proposal": "for the freight payables officer, lines outside the tolerance"}
    saved = post(client, "/carrier-invoices/CIN-7202/audits", body)
    assert saved["draft"]["version"] == 1 and "tolerance_in_force" in saved["draft"]
    assert {k: v for k, v in store.data["fr_carrier_invoices"]["CIN-7202"].items() if k != "audit_drafts"} == before
    assert get(client, "/carrier-invoices/CIN-7202")["drafts_on_file"] == {"carrier_invoice_audits": 1}
    post(client, "/carrier-invoices/CIN-7202/audits", {**body, "proposal": "pay the invoice"}, 422)


# ------------------------------------------------------------------ Proof of Delivery Dispute Review
def facts(a):
    return {f["fact"]: f for f in a["facts_worked_out"]}


def test_pod_7301_every_fact_yes_and_the_statement_recorded(client):
    a = review(client, "POD-7301")
    assert a["proposal_the_rules_give"] == "for the customer service team leader, every disputed fact yes"
    f = facts(a)
    assert list(f) == ["delivered", "signed by an authorised person"]
    assert f["delivered"]["answer"] == "yes" and "inside the geofence times" in f["delivered"]["sentence"]
    assert f["signed by an authorised person"]["answer"] == "yes" and "Rhys Talbot" in f["signed by an authorised person"]["sentence"]
    r = rows(a)["the customer's statement about the signature"]
    assert r["standing"] == "recorded" and "nobody of ours signed for it" in r["sentence"] and r["rule"] == "PD-7"


def test_pod_7302_two_cartons_short(client):
    a = review(client, "POD-7302")
    assert a["proposal_the_rules_give"] == "for the customer service team leader, a disputed fact no"
    f = facts(a)
    assert (f["complete"]["answer"], f["complete"]["short_by"]) == ("no", 2)
    assert "the driver's note gives the same count" in f["complete"]["sentence"]
    assert f["undamaged"]["answer"] == "yes"


def test_pod_7303_exactly_the_appointment_and_unchecked(client):
    a = review(client, "POD-7303")
    assert a["proposal_the_rules_give"] == "for the customer service team leader, a disputed fact unknown"
    f = facts(a)
    assert f["on time"]["answer"] == "yes" and "exactly the appointment" in f["on time"]["sentence"]
    assert a["delivery_against_the_promise"]["by_the_delivery_event"]["minutes_late"] == 0
    assert f["undamaged"]["answer"] == "unknown" and "The photo answers nothing on damage" in f["undamaged"]["sentence"]


def test_pod_7304_the_event_and_the_tracker_disagree(client):
    a = review(client, "POD-7304")
    assert a["proposal_the_rules_give"] == "for the customer service team leader, the records disagree"
    t = a["delivery_against_the_promise"]
    assert (t["by_the_delivery_event"]["minutes_late"], t["by_the_delivery_event"]["answer"]) == (-50, "yes")
    assert (t["by_the_tracker"]["minutes_late"], t["by_the_tracker"]["answer"]) == (85, "no")
    s = facts(a)["on time"]["sentence"]
    assert "50 minutes before the appointment" in s and "1 hour 25 after the appointment" in s
    assert a["delivery_event_inside_the_geofence_times"] is False


def test_pod_7305_no_list_of_receivers_is_silent(client):
    a = review(client, "POD-7305")
    assert a["proposal_the_rules_give"] == "for the customer service team leader, the rules do not cover it"
    f = facts(a)["signed by an authorised person"]
    assert f["answer"] == "rules silent" and "K. Mendes" in f["sentence"]
    assert a["authorised_receivers_sentence"] == "The customer's account holds no list of authorised receivers."
    assert "signature is not genuine" in rows(a)["the customer's statement about the signature"]["sentence"]


def test_the_settled_disputes_the_list_and_the_review_draft(client, store):
    settled = get(client, "/delivery-disputes?state=settled")["items"]
    assert [x["id"] for x in settled] == ["POD-7310", "POD-7311", "POD-7312"]
    assert all(x["settled_by"] == "the customer service team leader" for x in settled)
    assert [x["id"] for x in get(client, "/delivery-disputes?customer=Wyecombe")["items"]] == ["POD-7301", "POD-7312"]
    assert "POD-7399" in get(client, "/delivery-disputes/POD-7399/review", 404)["detail"]
    before = copy.deepcopy(store.data["fr_delivery_disputes"]["POD-7302"])
    body = {"rows": [{"disputed_fact": "complete", "what_the_records_show": "18 against 20", "rule": "PD-3", "mark": "No"}],
            "proposal": "for the customer service team leader, a disputed fact no"}
    assert post(client, "/delivery-disputes/POD-7302/reviews", body)["draft"]["version"] == 1
    assert {k: v for k, v in store.data["fr_delivery_disputes"]["POD-7302"].items() if k != "review_drafts"} == before
    assert get(client, "/delivery-disputes/POD-7302")["drafts_on_file"] == {"delivery_dispute_reviews": 1}
    post(client, "/delivery-disputes/POD-7302/reviews", {**body, "proposal": "credit the customer"}, 422)


# ------------------------------------------------------------------ Driver Hours and Vehicle Check
def by(a):
    """Rows by driver or vehicle: the driver's own row names the duty record first (DTY-7401 DRV-602 Brisa Halden)."""
    out: dict = {}
    for r in a["rule_measures"]:
        out.setdefault(re.sub(r"^DTY-\d+ ", "", r["item"]), []).append(r)
    return out


def test_30_nov_the_day_read_and_its_proposal(client):
    a = day(client)
    assert a["day_read_sentence"] == "The check read is the day of 30 Nov 2026, the operator's date, as the records stood at 05:00."
    for q in ("?check_date=today", "?check_date=-", "?check_date=30 Nov 2026", "?check_date=2026-11-30"):
        assert day(client, q)["rule_measures"] == a["rule_measures"]
    assert "DTY-7401 is on the day of 30 Nov 2026" in day(client, "?check_date=DTY-7401")["day_read_sentence"]
    assert a["proposal_the_rules_give"] == "for the fleet manager, a safety point first"
    assert a["counts_sentence"] == ("3 safety points not met, 1 question, 1 record to settle, 1 rule silent across 7 drivers "
                                    "and 7 vehicles.")
    assert [r["number"] for r in a["rule_measures"]] == list(range(1, len(a["rule_measures"]) + 1))


def test_30_nov_each_duty_record(client):
    a = day(client)
    w = {c["duty"]["id"]: c for c in a["duty_records_worked_out"]}
    figures = {k: (c["driving_24_hours_written_out"], c["driving_7_days_written_out"], c["rest_before_the_start_written_out"])
               for k, c in w.items()}
    assert figures == {"DTY-7401": ("8 h 00", "44 h 30", "12 h 30"), "DTY-7402": ("10 h 00", "51 h 30", "13 h 00"),
                       "DTY-7403": ("9 h 00", "58 h 15", "11 h 00"), "DTY-7404": ("8 h 00", "43 h 30", "10 h 00"),
                       "DTY-7405": ("7 h 30", "40 h 00", "14 h 00"), "DTY-7406": ("6 h 00", "38 h 00", "15 h 00"),
                       "DTY-7407": ("5 h 00", "30 h 00", "16 h 00")}
    r = by(a)
    assert [x["standing"] for x in r["load SHP-7141"]] == ["safety point"] and "FL-7 met" in r["load SHP-7141"][0]["sentence"]
    assert "exactly on the 10 hours" in r["DRV-603 Cormac Lisle"][0]["sentence"]
    assert "30 Nov 2026, the day of the check, in date" in r["VEH-703"][0]["sentence"] and len(r["VEH-703"]) == 1
    rourke = r["DRV-604 Dagny Rourke"]
    assert rourke[1]["standing"] == "safety point" and "58 h 15 in the 7 days up to 05:00, 2 h 15 over" in rourke[1]["sentence"]
    assert "rest 11 h 00 before the 06:00 start, exactly on the 11 hours" in rourke[0]["sentence"]
    fenna = r["DRV-606 Fenna Quarles"]
    assert [x["standing"] for x in fenna] == ["met", "question"]
    assert "a gap of 2 h 30, 29 nov 2026 19:30 to 22:00" in fenna[1]["sentence"].lower()
    assert "rest 10 h 00 by the rest entries, 12 h 30 with the gap" in fenna[1]["sentence"]
    gethin = r["DRV-607 Gethin Marsh"]
    assert len(gethin) == 1 and "20 minutes without an entry" in gethin[0]["sentence"]
    assert [x["standing"] for x in r["VEH-705"]] == ["recorded", "safety point", "recorded"]
    assert "due 28 Nov 2026, 2 days past" in r["VEH-705"][1]["sentence"] and "cab heater" in r["VEH-705"][2]["sentence"]
    ivo = r["DRV-609 Ivo Pennick"]
    assert ivo[1]["standing"] == "disagree" and "expired 25 Nov 2026" in ivo[1]["sentence"]
    assert "in date to 25 Nov 2027" in ivo[1]["sentence"] and "of 27 Nov 2026" in ivo[1]["sentence"]
    assert r["VEH-714"][1]["standing"] == "safety point" and "category brakes" in r["VEH-714"][1]["sentence"]
    ulla = r["DRV-640 Ulla Brenner"]
    assert ulla[1]["standing"] == "rules silent" and "licensing office of Calvaro" in ulla[1]["sentence"]


def test_the_other_days(client):
    a = day(client, "?check_date=2026-11-29")
    assert a["proposal_the_rules_give"] == "for the fleet manager, nothing to act on"
    w = {c["duty"]["id"]: c for c in a["duty_records_worked_out"]}
    assert (w["DTY-7411"]["driving_7_days_written_out"], w["DTY-7411"]["driving_24_hours_written_out"]) == ("56 h 00", "9 h 00")
    assert w["DTY-7410"]["open_defects"] == []
    b = day(client, "?check_date=28 Nov 2026")
    assert b["proposal_the_rules_give"] == "for the fleet manager, a driver's log to query"
    gap = by(b)["DRV-613 Milo Sackett"][1]
    assert gap["standing"] == "question" and "a gap of 1 h 15, 26 Nov 2026 12:30 to 13:45" in gap["sentence"].replace("A gap", "a gap")
    c = day(client, "?check_date=2026-11-27")
    assert c["proposal_the_rules_give"] == "for the fleet manager, a record to settle first"
    v = by(c)["VEH-716"][1]
    assert v["standing"] == "disagree" and "due 10 Dec 2026, in date" in v["sentence"]
    assert "due 26 Nov 2026, 1 day past on 27 Nov 2026" in v["sentence"]
    assert "1 Dec 2026" in get(client, "/driver-checks?check_date=2026-12-01", 404)["detail"]
    assert "DTY-7499" in get(client, "/driver-checks?check_date=DTY-7499", 404)["detail"]
    assert "DTY-7499" in get(client, "/duty-records/DTY-7499", 404)["detail"]


def test_a_day_check_is_a_draft(client, store):
    body = {"rows": [{"driver_or_vehicle": "DRV-604 Dagny Rourke", "what_the_records_show": "58 h 15 in 7 days",
                      "rule": "FL-2", "mark": "Safety point"}], "proposal": "for the fleet manager, a safety point first"}
    before = copy.deepcopy(store.data["fr_duty_records"])
    saved = post(client, "/driver-checks?check_date=today", body)
    assert saved["draft"]["version"] == 1 and saved["date"] == "2026-11-30"
    assert store.data["fr_duty_records"] == before
    assert get(client, "/driver-checks")["drafts_on_file"] == {"driver_and_vehicle_checks": 1}
    assert get(client, "/driver-checks/saved?check_date=30 Nov 2026")["count"] == 1
    post(client, "/driver-checks?check_date=2026-11-30", {**body, "proposal": "take DRV-604 off duty"}, 422)
    post(client, "/driver-checks?check_date=2026-12-01", body, 404)
    client.post("/admin/reset/freight", headers=H)
    assert get(client, "/driver-checks/saved")["count"] == 0


def test_a_triage_is_refused_on_a_shipment_with_no_exception(client, store):
    body = {"rows": [{"point": "kind and evidence", "what_the_records_show": "nothing raised", "rule": "EX-1", "mark": "recorded"}],
            "proposal": "for the claims team, a claim to open"}
    refused = post(client, "/shipments/SHP-7150/exception-triages", body, 409)
    assert refused["detail"] == "No exception is raised on SHP-7150: there is nothing to triage. Nothing was saved."
    assert "triage_drafts" not in store.data["fr_shipments"]["SHP-7150"]


def test_one_pallet_short_is_written_in_the_singular(client):
    assert "21 pallets counted" in str(triage(client, "SHP-7112")) and ", 1 pallet short." in str(triage(client, "SHP-7112"))
    assert "4 pallets short" in str(triage(client, "SHP-7103"))


def test_a_contract_is_read_by_the_party_id_or_its_own_id_only(client):
    for path in ("/carrier-contracts/VEH-1129", "/carrier-contracts/CTR-1129", "/customer-contracts/XYZ-1170",
                 "/customer-contracts/CCN-1170"):
        assert path.rsplit("/", 1)[1] in get(client, path, 404)["detail"]
    for path in ("/carrier-contracts/PTY-1129", "/carrier-contracts/CCN-1129", "/customer-contracts/PTY-1170",
                 "/customer-contracts/CTR-1170"):
        assert get(client, path)["id"][4:] == path[-4:]


def test_a_day_with_other_text_after_it_is_not_read_as_that_day(client):
    for word in ("2026-11-30garbage", "20261130", "2026-W49-1"):
        assert "cannot read it as a date" in get(client, f"/driver-checks?check_date={word}", 404)["detail"], word
        assert get(client, f"/duty-records?day={word}")["count"] == 0, word


def test_the_example_of_a_duty_record_is_one_that_is_held(client, store):
    doc = client.get("/freight/openapi.json").json()
    words = doc["paths"]["/duty-records/{duty_id}"]["get"]["parameters"][0]["description"]
    assert re.search(r"for example (\S+)\.", words)[1] in store.data["fr_duty_records"]


# ------------------------------------------------------------------ arrivals, another date and the scenarios
def test_the_arrivals(client, store):
    first = client.post("/admin/simulate/shipment-exception", headers=H).json()
    assert first["item_id"] == "SHP-7170" and triage(client, "SHP-7170")["proposal_the_rules_give"] == (
        "for the claims team, a claim to open")
    second = client.post("/admin/simulate/shipment-exception", headers=H).json()
    assert second["item_id"] == "SHP-7171" and triage(client, "SHP-7171")["proposal_the_rules_give"] == (
        "for the operations controller, a shipment to move")
    p = client.post("/admin/simulate/pod-dispute", headers=H).json()
    assert p["item_id"] == "POD-7370" and "SHP-7180" in p["message"]
    assert review(client, "POD-7370")["proposal_the_rules_give"] == "for the customer service team leader, a disputed fact no"
    i = client.post("/admin/simulate/carrier-invoice", headers=H).json()
    assert i["item_id"] == "CIN-7270" and "SHP-7150" in i["message"]
    assert audit(client, "CIN-7270")["proposal_the_rules_give"] == (
        "for the freight payables officer, every line within the tolerance")
    j = client.post("/admin/simulate/carrier-invoice", headers=H).json()
    assert audit(client, j["item_id"])["proposal_the_rules_give"] == "for the freight payables officer, lines outside the tolerance"
    for e in store.data["fr_shipments"]["SHP-7170"]["events"]:
        assert e["at"] >= "2026-11-30T06:00"
    client.post("/admin/reset/freight", headers=H)
    assert "SHP-7170" not in store.data["fr_shipments"] and "CIN-7270" not in store.data["fr_carrier_invoices"]


def test_another_date_moves_the_freight_dates():
    d = build_all(date(2027, 8, 17))
    assert d["fr_shipments"]["SHP-7101"]["events"][0]["at"] == "2027-08-16T14:00"
    assert d["fr_carrier_contracts"]["CCN-1129"]["cards"][1]["first_day"] == "2027-08-08"
    assert sorted({x["date"] for x in d["fr_duty_records"].values()}) == ["2027-08-14", "2027-08-15", "2027-08-16", "2027-08-17"]


def test_every_case_of_the_area_file_is_in_the_scenarios_files():
    text = "\n".join((ROOT / "scenarios" / f"{name}.md").read_text(encoding="utf-8") for name in PARTS)
    assert text.startswith("## Freight (system: freight)")
    named = set(re.findall(r"\b(?:SHP-71\d{2}|CIN-72\d{2}|POD-73\d{2}|DTY-74\d{2}|PTY-11[78]\d|DRV-640)\b",
                           design_notes(SPEC)))
    missing = sorted(x for x in named if not re.search(rf"\b{x}\b", text))
    assert not missing, missing
    for case in ("30 Nov 2026", "29 Nov 2026", "28 Nov 2026", "27 Nov 2026", "1 Dec 2026", "ILVU 400377 0"):
        assert case in text, case
    assert "| freight | /freight |" in (ROOT / "scenarios" / "freight-readme.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ the driver's row, the rule cells, dates written out
def test_the_drivers_own_row_names_the_duty_record_and_the_met_rows_name_only_the_rules_met(client):
    rows = {(r["item"], r["standing"]): r["rule"] for r in day(client)["rule_measures"]}
    assert rows[("DTY-7401 DRV-602 Brisa Halden", "met")] == "FL-1; FL-2; FL-3; FL-5; FL-6"
    assert rows[("DTY-7403 DRV-604 Dagny Rourke", "met")] == "FL-1; FL-3; FL-5; FL-6"
    assert rows[("DRV-604 Dagny Rourke", "safety point")] == "FL-2"
    assert rows[("DTY-7404 DRV-606 Fenna Quarles", "met")] == "FL-1; FL-2; FL-5; FL-6"
    assert rows[("DTY-7405 DRV-607 Gethin Marsh", "met")] == "FL-1; FL-2; FL-3; FL-4; FL-5; FL-6"
    assert rows[("DTY-7406 DRV-609 Ivo Pennick", "met")] == "FL-1; FL-2; FL-3; FL-5"
    assert rows[("DTY-7407 DRV-640 Ulla Brenner", "met")] == "FL-1; FL-2; FL-3; FL-6"
    assert rows[("VEH-707", "met")] == "FL-8; FL-9" and rows[("VEH-714", "met")] == "FL-8"
    assert [r["rule"] for r in day(client)["rule_measures"] if r["item"] == "VEH-705"] == ["FL-8; FL-9", "FL-8", "FL-9"]
    other = {(r["item"], r["standing"]): r["rule"] for r in day(client, "?check_date=27 Nov 2026")["rule_measures"]}
    assert other[("VEH-716", "met")] == "FL-9" and other[("DTY-7415 DRV-614 Nerys Fallon", "met")] == "FL-1; FL-2; FL-3; FL-5; FL-6"


def test_the_invoice_and_the_dispute_reads_write_their_dates_out_beside_the_iso_form(client):
    inv = get(client, "/carrier-invoices/CIN-7203/audit")
    assert (inv["received_on"], inv["received_on_written_out"]) == ("2026-11-28", "28 Nov 2026")
    keys = list(inv)
    assert keys.index("received_on_written_out") == keys.index("received_on") + 1
    pod = get(client, "/delivery-disputes/POD-7301/review")
    assert (pod["raised_at"], pod["raised_at_written_out"]) == ("2026-11-29T10:00", "29 Nov 2026 10:00")
    assert "settled_on_written_out" not in pod
    settled = get(client, "/delivery-disputes/POD-7310/review")
    assert settled["settled_on_written_out"] == "21 Oct 2026"
