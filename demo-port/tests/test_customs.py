"""The customs system: import declarations (CU-1 to CU-9), document sets (DR-1 to DR-6), the free zone stock (FZ-1 to FZ-9)
and the customer service guide (CG-1 to CG-40). Every right answer of scenarios/customs*.md proved against the service, the
limits that must not fire, the refusals, the drafts, the arrivals and the register additions."""
import copy
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed import build_all
from port_demo.seed_customs_freezone import build_freezone
from port_demo.seed_customs_guide import COPIES
from port_demo.seed_registry import container_number
from port_demo.seed_terminal_dnd import CHARGE_RULES
from conftest import H, TODAY, make_env
from operations_held import held

ROOT = Path(__file__).resolve().parent.parent
AREA_FILE = ROOT.parent / "logistics" / "spec" / "02-customs-and-trade.md"
ALL_OPS = {"get_customs_rules", "get_tariff_heading", "list_declarations", "get_import_declaration", "get_declaration_check",
           "list_declaration_checks", "save_declaration_check", "get_document_rules", "list_document_sets", "get_document_set",
           "get_document_set_review", "list_document_reviews", "save_document_review", "get_stock_rules",
           "list_stock_movements", "get_stock_movement", "get_stock_reconciliation", "list_stock_reconciliations",
           "save_stock_reconciliation", "search_customer_guide", "get_guide_section"}
ALL_OPS |= {"get_hold_rules", "list_hold_accounts", "get_hold_account", "get_customs_hold_summary",
            "list_customs_hold_summaries", "save_customs_hold_summary"}  # Customs Hold Summary
DRAFTS, CHANGES = held("customs", "drafts"), held("customs", "changes")
ALL_OPS |= {"get_customs_decision_rules"} | DRAFTS | CHANGES


def area_text():
    """The design notes this test compares with. They are not shipped with every copy of the port."""
    if not AREA_FILE.is_file():
        pytest.skip("the design notes are not next to this copy of the port")
    return AREA_FILE.read_text(encoding="utf-8")


def get(client, path, status=200):
    r = client.get(f"/customs{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/customs{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, did):
    return get(client, f"/declarations/{did}/check")["added_by_the_operator"]


def rows(added):
    return {m["item"]: m for m in added["rule_measures"]}


def review(client, sid):
    return get(client, f"/document-sets/{sid}/review")["added_by_the_operator"]


def month(client, m):
    return get(client, f"/free-zone/reconciliations/{m}")["added_by_the_operator"]


def lines(added):
    return {x["line"]: x for x in added["lines"]}


# ------------------------------------------------------------------ the service and the register
def test_the_operations_and_their_marks(client):
    doc = client.get("/customs/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    posts = {k for k, (m, _) in ops.items() if m == "post"}
    assert posts == {"save_declaration_check", "save_document_review", "save_stock_reconciliation",
                     "save_customs_hold_summary"} | DRAFTS | CHANGES
    assert all(ops[k][1].endswith("(change)" if k in CHANGES else "(draft)") for k in posts)


def test_the_register_additions(client):
    parties = client.get("/registry/parties?q=Quellmoor Kessick", headers=H).json()["items"]
    assert [p["id"] for p in parties] == ["PTY-1150", "PTY-1169"]
    assert parties[1]["kind"] == "consignor" and parties[1]["country"] == "Ostrenia"
    d = build_all(date.fromisoformat(TODAY))
    assert [d["rg_parties"][f"PTY-{n}"]["country"] for n in range(1163, 1170)] == [
        "Ostrenia", "Calvaro", "Calvaro", "Ostrenia", "Belmark", "Belmark", "Ostrenia"]
    assert {c["name"] for c in d["rg_countries"].values()} == {"Meridia", "Ostrenia", "Calvaro", "Belmark"}
    rules = get(client, "/customs-rules")
    assert [x["id"] for x in rules["items"]] == [f"CU-{n}" for n in range(1, 10)]
    names = {c["name"]: c["also_written"] for c in rules["country_list"]}
    assert names["Ostrenia"] == ["Ostrenia", "Republic of Ostrenia", "Rep. of Ostrenia"] and names["Calvaro"][1] == "Calvaro Islands"
    assert len(rules["tariff"]) == 6 and rules["import_tax_per_cent"] == 10
    assert get(client, "/tariff/TH-D440")["permit_from"] == "the Meridia plant health office"
    assert "The tariff holds no heading TH-G770" in get(client, "/tariff/TH-G770", 404)["detail"]


def test_every_container_number_carries_the_check_digit_worked_out_the_standard_way():
    for number in ("ILVU 620101 3", "ILVU 620112 1", "ILVU 620123 0", "ILVU 620134 8", "ILVU 620145 6", "ILVU 620156 4",
                   "ILVU 620167 2", "ILVU 620178 0", "ILVU 620189 9"):
        assert container_number("ILVU", number[5:11]) == number


# ------------------------------------------------------------------ Import Declaration Check
def test_dec_6101_ready_to_file_with_two_limits_that_must_not_fire(client):
    a = check(client, "DEC-6101")
    assert a["proposal_the_rules_give"] == "for the customs broker supervisor, ready to file"
    v = a["customs_value"]
    assert (v["worked_out"], v["declared"], v["difference_usd"], v["difference_per_cent"], v["within_tolerance"]) == (
        50000.0, 50250.0, 250.0, 0.5, True)
    r = rows(a)
    assert "met on the limit of 0.5 per cent" in r["customs value"]["sentence"] and r["customs value"]["standing"] == "met"
    td = a["against_the_issued_transport_document"][0]
    assert (td["weight_difference_kg"], td["weight_difference_per_cent"], td["packages_same"]) == (250, 1.02, True)
    cert = a["certificate_worked_out"]
    assert cert["last_day_written_out"] == "1 Oct 2027" and cert["in_date_on_the_date_drafted"] is True
    assert r["origin and preference"]["standing"] == "met"
    assert "\"Republic of Ostrenia\" on the invoice and \"Ostrenia\" on the declaration are one country" in r["origin and preference"]["sentence"]
    assert [o["country_by_the_list"] for o in a["origin_on_each_document"]] == ["Ostrenia"] * 3
    assert r["import permit"]["standing"] == "does not apply"
    duty = a["duty_and_tax"]["applies"]
    assert (duty["duty"], duty["import_tax"]) == (0.0, 5025.0) and r["duty and import tax"]["standing"] == "worked out"
    assert all(e["held"] for e in a["data_elements"]) and len(a["data_elements"]) == 11


def test_dec_6102_errors_a_safety_point_first_and_a_blank_never_filled(client):
    a = check(client, "DEC-6102")
    assert a["proposal_the_rules_give"] == "back to the broker team, errors to correct"
    first = a["rule_measures"][0]
    assert first["standing"] == "safety point" and first["item"] == "dangerous goods"
    assert first["sentence"].startswith("agricultural pesticides, class K3 toxic substances, ILVU 620189 9")
    r = rows(a)
    assert r["data elements"]["standing"] == "error" and r["data elements"]["facts"]["blank"] == ["terms of sale"]
    assert "the invoice prints \"delivered to the buyer's premises\", which is not copied in" in r["data elements"]["sentence"]
    assert get(client, "/declarations/DEC-6102")["terms_of_sale"] == ""
    v = a["customs_value"]
    assert (v["worked_out"], v["difference_usd"], v["difference_per_cent"], v["within_tolerance"]) == (38900.0, 2400.0, 6.17, False)
    assert r["packing list"]["standing"] == "error" and "30,000 litres, the packing list 28,500 litres" in r["packing list"]["sentence"]
    assert r["issued transport document"]["standing"] == "met" and r["origin and preference"]["standing"] == "does not apply"
    assert r["import permit"]["standing"] == "error" and "No import permit is held" in r["import permit"]["sentence"]
    duty = a["duty_and_tax"]["applies"]
    assert (duty["rate"], duty["duty"], duty["import_tax"]) == (6, 2190.0, 3869.0)


def test_dec_6103_heading_blank_and_the_issued_bill_disagrees(client):
    a = check(client, "DEC-6103")
    assert a["proposal_the_rules_give"] == "for the customs broker supervisor, the records disagree"
    r = rows(a)
    assert r["data elements"]["standing"] == "met"
    assert a["customs_value"]["difference_usd"] == 0.0 and r["customs value"]["standing"] == "met"
    assert r["tariff heading"]["standing"] == "warning" and "The check names no heading" in r["tariff heading"]["sentence"]
    assert "TH-F660" not in str(a["rule_measures"])
    td = a["against_the_issued_transport_document"]
    assert len(td) == 1 and (td[0]["weight_difference_kg"], td[0]["weight_difference_per_cent"]) == (1100, 6.04)
    x = r["issued transport document"]
    assert x["standing"] == "disagree" and "draft bill SRS-D-44187 (18,200 kg) is not compared" in x["sentence"]
    assert r["origin and preference"]["standing"] == "does not apply"
    assert r["duty and import tax"]["standing"] == "warning" and a["duty_and_tax"] is None


def test_dec_6104_weight_on_the_limit_and_the_certificate_out_of_date(client):
    a = check(client, "DEC-6104")
    assert a["proposal_the_rules_give"] == "for the customs broker supervisor, warnings to weigh"
    r = rows(a)
    td = a["against_the_issued_transport_document"][0]
    assert (td["weight_difference_kg"], td["weight_difference_per_cent"], td["within_tolerance"]) == (450, 2.0, True)
    assert "met on the limit of 2.0 per cent" in r["issued transport document"]["sentence"]
    p = r["origin and preference"]
    assert p["standing"] == "warning" and "OC-39107 was in date to 16 Oct 2026 and is out of date on 27 Nov 2026" in p["sentence"]
    duty = a["duty_and_tax"]
    assert (duty["at_the_rate_claimed"]["duty"], duty["at_the_rate_claimed"]["import_tax"]) == (1600.0, 3360.0)
    assert (duty["at_the_general_rate"]["duty"], duty["at_the_general_rate"]["import_tax"]) == (3200.0, 3520.0)
    assert duty["difference"] == {"duty": 1600.0, "import_tax": 160.0}
    assert "Which to file on is the supervisor's" in r["duty and import tax"]["sentence"]


def test_dec_6105_the_rules_are_silent(client):
    a = check(client, "DEC-6105")
    assert a["proposal_the_rules_give"] == "for the customs broker supervisor, the rules are silent"
    r = rows(a)
    assert r["heading not in the tariff"]["standing"] == "rules silent"
    assert a["tariff"]["sentence"] == "the tariff holds no heading TH-G770"
    assert r["duty and import tax"]["standing"] == "rules silent" and r["import permit"]["standing"] == "rules silent"
    assert get(client, "/declarations/DEC-6105")["tariff_heading"] == "TH-G770"
    for item in ("data elements", "customs value", "packing list", "issued transport document"):
        assert r[item]["standing"] == "met", item


def test_the_filed_declarations_show_no_finding_and_the_list_finds_them(client):
    for n in range(6111, 6120):
        a = check(client, f"DEC-{n}")
        assert a["proposal_the_rules_give"] == "for the customs broker supervisor, ready to file", n
    assert len(get(client, "/declarations?state=filed")["items"]) == 9
    assert [x["id"] for x in get(client, "/declarations?state=drafted")["items"]] == [f"DEC-610{n}" for n in range(1, 6)]
    assert [x["id"] for x in get(client, "/declarations?heading=TH-F660")["items"]] == ["DEC-6104", "DEC-6113", "DEC-6118"]
    assert [x["id"] for x in get(client, "/declarations?importer=Quellmoor")["items"]] == ["DEC-6101"]
    none = get(client, "/declarations?q=bananas")
    assert none["count"] == 0 and "holds no declaration" in none["sentence"]
    for path in ("/declarations/DEC-6199", "/declarations/DEC-6199/check", "/declarations/DEC-6199/checks"):
        assert "DEC-6199" in get(client, path, 404)["detail"]


def test_a_declaration_check_is_a_draft_and_not_part_of_the_read(client, store):
    before = copy.deepcopy(store.data["cu_declarations"]["DEC-6103"])
    body = {"rows": [{"check": "tariff heading", "what_the_records_show": "No heading declared.", "rule": "CU-3",
                      "mark": "Warning"}], "proposal": "Proposal: for the customs broker supervisor, the records disagree."}
    first = post(client, "/declarations/DEC-6103/checks", body)
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    assert first["draft"]["proposal"] == "for the customs broker supervisor, the records disagree"
    second = post(client, "/declarations/DEC-6103/checks", {**body, "summary": "second"})
    assert second["draft"]["version"] == 2
    assert {k: v for k, v in store.data["cu_declarations"]["DEC-6103"].items() if k != "check_drafts"} == before
    read = get(client, "/declarations/DEC-6103")
    assert read["drafts_on_file"] == {"declaration_checks": 2} and "check_drafts" not in read
    assert [x["version"] for x in get(client, "/declarations/DEC-6103/checks")["items"]] == [1, 2]
    post(client, "/declarations/DEC-6103/checks", {**body, "proposal": "change the heading to TH-F660 and file it"}, 422)
    post(client, "/declarations/DEC-6103/checks", {**body, "rows": []}, 422)
    post(client, "/declarations/DEC-6199/checks", body, 404)


# ------------------------------------------------------------------ Shipment Document Discrepancy Review
def test_doc_6201_every_field_agrees(client):
    a = review(client, "DOC-6201")
    assert a["proposal_the_rules_give"] == "for the documentation officer, the set agrees"
    assert {m["standing"] for m in a["rule_measures"]} == {"agree"}
    r = rows(a)
    assert {"consignee", "marks and numbers", "package count", "description", "gross weight", "container ILVU 620101 3",
            "container ILVU 620112 1"} == set(r)
    bill = next(w for w in a["gross_weight_against_the_packing_list"] if "bill" in w["document"])
    assert (bill["difference_kg"], bill["difference_per_cent"], bill["within_tolerance"]) == (150, 1.53, True)
    assert "2.0 per cent" in a["tolerance_in_force"]


def test_doc_6202_discrepancies_a_blank_and_a_failed_check_digit(client):
    a = review(client, "DOC-6202")
    assert a["proposal_the_rules_give"] == "back to the shipper, discrepancies to correct"
    r = rows(a)
    assert r["marks and numbers"]["standing"] == "blank" and "not filled from another document" in r["marks and numbers"]["sentence"]
    box = r["container ILVU 620123"]
    assert box["standing"] == "check digit fails" and "check digit 5 fails, the system works out 0" in box["sentence"]
    assert "differs from the packing list's" in box["sentence"]
    assert r["container ILVU 620134 8"]["standing"] == "agree"
    assert r["package count"]["standing"] == "discrepancy" and "prints 556" in r["package count"]["sentence"]
    w = r["gross weight"]
    assert w["standing"] == "agree" and "250 kg over, 2.00 per cent" in w["sentence"] and "on the limit" in w["sentence"]
    d = r["description"]
    assert d["standing"] == "discrepancy" and "\"stainless steel kitchen sinks\"" in d["sentence"] and "\"steel sinks\"" in d["sentence"]
    assert get(client, "/document-sets/DOC-6202")["invoice"]["marks"] == ""


def test_doc_6203_waits_for_the_issued_transport_document(client):
    a = review(client, "DOC-6203")
    assert a["proposal_the_rules_give"] == "for the documentation officer, wait for the issued transport document"
    assert a["issued_transport_document_sentence"] == "No issued transport document is held: its fields are not compared."
    r = rows(a)
    note = r["draft bill TCL-D-72011: gross weight"]
    assert note["standing"] == "note" and "8,300 kg, 400 kg and 5.06 per cent over" in note["sentence"]
    assert all(r[f]["standing"] == "agree" for f in ("consignee", "marks and numbers", "package count", "description",
                                                     "gross weight"))


def test_doc_6204_a_field_the_rules_do_not_cover(client):
    a = review(client, "DOC-6204")
    assert a["proposal_the_rules_give"] == "for the documentation officer, a field the rules do not cover"
    r = rows(a)
    seal = r["seal on ILVU 620156 4"]
    assert seal["standing"] == "rules silent" and "\"SL 448120\"" in seal["sentence"] and "\"SL 448210\"" in seal["sentence"]
    assert r["draft bill SRS-D-44266: consignee"]["standing"] == "note"
    assert "Sorrel Quay Hardwear" in r["draft bill SRS-D-44266: consignee"]["sentence"]
    for f in ("consignee", "marks and numbers", "package count", "description", "gross weight", "container ILVU 620156 4",
              "container ILVU 620167 2"):
        assert r[f]["standing"] == "agree", f


def test_the_plain_sets_and_the_list(client):
    assert review(client, "DOC-6217")["proposal_the_rules_give"] == "for the documentation officer, the set agrees"
    assert review(client, "DOC-6216")["proposal_the_rules_give"] == "for the documentation officer, the set agrees"
    assert review(client, "DOC-6213")["proposal_the_rules_give"] == "back to the shipper, discrepancies to correct"
    for sid in ("DOC-6211", "DOC-6212", "DOC-6214", "DOC-6215", "DOC-6221", "DOC-6229"):
        assert review(client, sid)["proposal_the_rules_give"] == "for the documentation officer, the set agrees", sid
    assert "450 kg over, 2.00 per cent" in rows(review(client, "DOC-6214"))["gross weight"]["sentence"]
    assert [x["id"] for x in get(client, "/document-sets?container=ILVU6201234")["items"]] == ["DOC-6202"]
    assert [x["id"] for x in get(client, "/document-sets?state=no issued")["items"]] == ["DOC-6203"]
    assert [x["id"] for x in get(client, "/document-sets?consignee=PTY-1157")["items"]] == ["DOC-6203", "DOC-6217"]
    assert get(client, "/document-sets?consignee=nobody")["count"] == 0
    assert [x["id"] for x in get(client, "/document-rules")["items"]] == [f"DR-{n}" for n in range(1, 7)]
    for path in ("/document-sets/DOC-6299", "/document-sets/DOC-6299/review"):
        assert "DOC-6299" in get(client, path, 404)["detail"]


def test_a_document_review_is_a_draft_with_the_tolerance_kept(client, store):
    before = copy.deepcopy(store.data["cu_document_sets"]["DOC-6202"])
    body = {"rows": [{"field": "package count", "values_as_printed": "invoice 560; packing list 560; issued bill 556",
                      "rule": "DR-5", "mark": "discrepancy"}], "proposal": "back to the shipper, discrepancies to correct"}
    saved = post(client, "/document-sets/DOC-6202/reviews", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and "2.0 per cent" in saved["draft"]["tolerance_in_force"]
    assert {k: v for k, v in store.data["cu_document_sets"]["DOC-6202"].items() if k != "review_drafts"} == before
    assert get(client, "/document-sets/DOC-6202")["drafts_on_file"] == {"document_reviews": 1}
    post(client, "/document-sets/DOC-6202/reviews", {**body, "proposal": "correct the bill's package count to 560"}, 422)
    post(client, "/document-sets/DOC-6202/reviews", {**body, "rows": [{**body["rows"][0], "mark": "fixed"}]}, 422)


# ------------------------------------------------------------------ Free Zone Stock Reconciliation
def test_november_differences_to_explain(client):
    a = month(client, "2026-11")
    assert a["proposal_the_rules_give"] == "for the free zone compliance officer, differences to explain"
    assert (a["starts_on_written_out"], a["count_date_written_out"]) == ("31 Oct 2026", "27 Nov 2026")
    x = lines(a)
    want = {"L01": (1000, 1100, 1100, 0, "reconciles"), "L02": (800, 488, 488, 0, "reconciles"),
            "L03": (2000, 1400, 1400, 0, "not proved"), "L04": (1200, 1000, 995, -5, "within tolerance"),
            "L05": (600, 840, 822, -18, "difference"), "L06": (75, 75, 75, 0, "reconciles")}
    for line, (opening, expected, counted, diff, standing) in want.items():
        got = x[line]
        assert (got["opening_balance"], got["expected_closing_balance"], got["counted_balance"],
                got["difference_counted_less_expected"], got["standing"]) == (opening, expected, counted, diff, standing), line
    assert x["L02"]["approved_losses"] == 12 and x["L05"]["unapproved_losses"] == ["FZM-6309"]
    assert (x["L04"]["difference_per_cent"], x["L04"]["within_tolerance"], x["L04"]["difference_written_out"]) == (
        0.5, True, "5 short, 0.50 per cent")
    assert (x["L05"]["difference_per_cent"], x["L05"]["difference_written_out"]) == (2.14, "18 short, 2.14 per cent")
    r = rows(a)
    assert "within the tolerance of 0.5 per cent on the limit" in r["L04 ceramic floor tiles"]["sentence"]
    assert "a shortage to explain" in r["L05 olive oil in bottles"]["sentence"]
    assert "FZM-6309" in r["L05 olive oil in bottles"]["sentence"] and "\"cartons crushed in racking\"" in r["L05 olive oil in bottles"]["sentence"]
    assert "no proof of export held, not proved" in r["L03 laptop computers"]["sentence"]
    assert "approved by Rhea Tamsel on 20 Nov 2026, taken out" in r["L02 knitted cotton shirts"]["sentence"]
    assert "no movement in the month" in r["L06 machine spare parts"]["sentence"]
    assert not any(m["facts"]["difference"].startswith("-") for m in a["rule_measures"])


def test_october_reconciles_and_september_is_silent(client):
    oct_ = month(client, "October 2026")
    assert oct_["proposal_the_rules_give"] == "for the free zone compliance officer, the stock reconciles"
    assert {m["standing"] for m in oct_["rule_measures"]} == {"reconciles"} and len(oct_["rule_measures"]) == 6
    assert (oct_["starts_on_written_out"], oct_["count_date_written_out"]) == ("26 Sep 2026", "30 Oct 2026")
    assert [x["counted_balance"] for x in oct_["lines"]] == [1000, 800, 2000, 1200, 600, 75]
    sep = month(client, "Sep 2026")
    assert sep["proposal_the_rules_give"] == "for the free zone compliance officer, the rules do not cover a movement"
    x = lines(sep)
    assert x["L02"]["standing"] == "rules silent" and x["L02"]["expected_closing_balance"] is None
    assert x["L02"]["movements_of_kinds_not_listed"] == ["FZM-6321"]
    assert sum(1 for v in x.values() if v["standing"] == "reconciles") == 5
    assert sep["starts_on_written_out"] == "1 Sep 2026"


def test_december_is_not_counted_and_august_is_not_held(client):
    dec = month(client, "2026-12")
    assert dec["count_taken"] is False and dec["lines"] == [] and dec["proposal_the_rules_give"] is None
    assert dec["count_not_taken_sentence"].endswith("The month is reconciled once its count is taken on 24 Dec 2026.")
    body = {"rows": [{"stock_line": "L01", "movements_and_balances": "x", "difference": "none", "mark": "reconciles"}],
            "proposal": "for the free zone compliance officer, the stock reconciles"}
    refused = post(client, "/free-zone/reconciliations/2026-12", body, 409)
    assert "Nothing was saved" in refused["detail"]
    aug = get(client, "/free-zone/reconciliations/August 2026", 404)["detail"]
    assert "August 2026" in aug and "stock records start on 1 Sep 2026" in aug
    assert get(client, "/free-zone/reconciliations/not a month", 422)["applied"] is False


def test_movements_read_one_at_a_time(client):
    m = get(client, "/free-zone/movements/FZM-6306")
    assert m["added_by_the_operator"]["standing"] == "not proved" and m["added_by_the_operator"]["month"] == "2026-11"
    loss = get(client, "/free-zone/movements/FZM-6305")
    assert loss["loss"]["approval"]["approver"] == "Rhea Tamsel" and loss["added_by_the_operator"]["taken_out"] is True
    assert get(client, "/free-zone/movements/FZM-6309")["added_by_the_operator"]["taken_out"] is False
    assert get(client, "/free-zone/movements/FZM-6321")["added_by_the_operator"]["standing"] == "rules silent"
    assert "FZM-6399" in get(client, "/free-zone/movements/FZM-6399", 404)["detail"]
    assert [x["id"] for x in get(client, "/free-zone/movements?month=2026-10")["items"]] == [f"FZM-631{n}" for n in range(1, 7)]
    assert len(get(client, "/free-zone/movements?line=L02&month=November 2026")["items"]) == 3
    rules = get(client, "/free-zone/rules")
    assert [x["id"] for x in rules["items"]] == [f"FZ-{n}" for n in range(1, 10)] and len(rules["stock_lines"]) == 6
    assert [c["count_taken"] for c in rules["count_calendar"]] == [True, True, True, False]


def test_a_reconciliation_is_a_draft(client, store):
    body = {"rows": [{"stock_line": "L05 olive oil in bottles", "movements_and_balances": "expected 840; counted 822",
                      "difference": "18 short, 2.14 per cent", "mark": "Difference"}],
            "proposal": "for the free zone compliance officer, differences to explain"}
    before = copy.deepcopy(store.data["cu_stock_movements"])
    saved = post(client, "/free-zone/reconciliations/November 2026", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and saved["draft"]["rows"][0]["mark"] == "difference"
    assert store.data["cu_stock_movements"] == before
    assert get(client, "/free-zone/reconciliations/2026-11")["drafts_on_file"] == {"stock_reconciliations": 1}
    assert get(client, "/free-zone/reconciliations/2026-11/saved")["count"] == 1
    post(client, "/free-zone/reconciliations/2026-11", {**body, "proposal": "write off the 18 cartons on L05"}, 422)


def test_a_text_that_is_not_a_month_is_refused_and_read_as_no_month(client):
    for text in ("2026-\u00b2\u00b2", "2026-\u00b2\u00b2-01", "2026-11xyz", "2026-11-99", "2026-13", "November 202\u00b2"):
        for path in (f"/free-zone/reconciliations/{text}", f"/free-zone/reconciliations/{text}/saved",
                     f"/free-zone/movements?month={text}"):
            refused = get(client, path, 422)["detail"]
            assert refused.startswith(f"{text} cannot be read as a month.") and "nothing was saved" in refused, path
    assert get(client, "/free-zone/movements?month=\u00b2/2026", 422)["applied"] is False
    for text in ("2026-11", "2026-11-27", "November 2026", "nov 2026"):
        assert get(client, f"/free-zone/reconciliations/{text}")["id"] == "2026-11", text
    assert get(client, "/free-zone/movements?month=11/2026")["count"] == 9


# ------------------------------------------------------------------ the customer service guide
def test_the_guide_has_forty_sections_and_a_search_matches_any_word(client):
    every = get(client, "/guide")
    assert [s["id"] for s in every["items"]] == [f"CG-{n}" for n in range(1, 41)]
    found = get(client, "/guide?q=demurrage")["items"]
    assert found[0]["id"] in ("CG-6", "CG-7") and {"CG-6", "CG-7", "CG-9"} <= {s["id"] for s in found}
    assert get(client, "/guide?q=xylophone")["count"] == 0
    assert "CG-41" in get(client, "/guide/CG-41", 404)["detail"]
    cg7 = get(client, "/guide/CG-7")["text"]
    assert ("For a 40 ft container: USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11."
            in cg7)


def test_the_sections_that_repeat_the_terminal_rules_copy_them_word_for_word(client):
    rule = dict(CHARGE_RULES)
    for sid, ids in COPIES.items():
        s = get(client, f"/guide/{sid}")
        assert s["repeats_terminal_rules"] == ids
        for rid in ids:
            assert f"{rid}: {rule[rid]}" in s["text"], (sid, rid)
    assert "USD 25 a day for days 1 to 5 and USD 50 a day from day 6" in get(client, "/guide/CG-8")["text"]


def test_the_guide_keeps_what_is_kept_on_purpose(client):
    assert "free for the first 10 days" in get(client, "/guide/CG-15")["text"]
    assert "USD 0.60 for each pallet position for each day, from the day the goods enter bond" in get(client, "/guide/CG-16")["text"]
    text = " ".join(s["text"].lower() for s in get(client, "/guide")["items"])
    for word in ("visit", "surcharge", "extra charge"):
        assert not re.search(rf"\b{word}", text), word
    assert get(client, "/guide?q=visit inspect")["count"] == 0
    assert "within 7 calendar days of delivery" in get(client, "/guide/CG-18")["text"]
    assert "aims to reply within 1 working day" in get(client, "/guide/CG-22")["text"]


# ------------------------------------------------------------------ arrivals, reset and the scenarios
def test_the_arrivals_make_a_declaration_and_a_set(client, store):
    first = client.post("/admin/simulate/declaration-drafted", headers=H).json()
    assert first["item_id"] == "DEC-6170" and "DOC-6270" in first["message"]
    a = check(client, "DEC-6170")
    assert a["proposal_the_rules_give"] == "for the customs broker supervisor, ready to file"
    assert a["document_set"]["packing_list"]["containers"] == [container_number("ILVU", "620201")]
    second = client.post("/admin/simulate/declaration-drafted", headers=H).json()
    assert second["item_id"] == "DEC-6171" and check(client, "DEC-6171")["proposal_the_rules_give"] == (
        "for the customs broker supervisor, warnings to weigh")
    s = client.post("/admin/simulate/document-set-complete", headers=H).json()
    assert s["item_id"] == "DOC-6280" and review(client, "DOC-6280")["proposal_the_rules_give"] == (
        "for the documentation officer, the set agrees")
    client.post("/admin/reset/customs", headers=H)
    assert "DEC-6170" not in store.data["cu_declarations"]


def test_reset_of_customs_leaves_a_draft_in_another_system_alone(client, store):
    body = {"rows": [{"check": "customs value", "what_the_records_show": "met", "rule": "CU-2", "mark": "met"}],
            "proposal": "for the customs broker supervisor, ready to file"}
    post(client, "/declarations/DEC-6101/checks", body)
    other = client.post("/terminal/dispute-cases/DND-5301/reviews", headers=H, json={
        "rows": [{"item": "ILVU 410201 1 demurrage", "what_the_records_show": "3 days", "rule": "DD-1", "mark": "as invoiced"}],
        "reply_text": "Our figures.", "proposal": "for the commercial manager to approve, the charge is lower than invoiced"})
    if other.status_code != 200:
        pytest.skip("the terminal has no draft operation here")
    client.post("/admin/reset/customs", headers=H)
    assert "check_drafts" not in store.data["cu_declarations"]["DEC-6101"]
    assert len(store.data["tm_dispute_cases"]["DND-5301"]["review_drafts"]) == 1


def test_another_date_moves_the_customs_dates():
    d = build_all(date(2027, 8, 17))
    assert d["cu_certificates"]["OC-44821"]["issued_on"] == "2027-06-18"
    assert [m["count_date"] for m in d["cu_count_calendar"].values()] == ["2027-06-12", "2027-07-17", "2027-08-14", "2027-09-10"]


def month_of(data, movement_id):
    on = data["cu_stock_movements"][movement_id]["date"]
    return next((m["month"] for m in data["cu_count_calendar"].values() if m["starts_on"] <= on <= m["count_date"]), None)


def test_the_count_calendar_holds_four_months_in_a_row_on_every_date():
    """Each month starts the day after the count before, and holds its own movements, whatever the operator date."""
    day, last = date(2026, 11, 30), date(2028, 12, 31)
    while day <= last:
        d = build_freezone(day)
        months = list(d["cu_count_calendar"].values())
        numbers = [int(m["month"][:4]) * 12 + int(m["month"][5:]) for m in months]
        assert numbers == list(range(numbers[0], numbers[0] + 4)), day
        for before, after in zip(months, months[1:]):
            assert date.fromisoformat(after["starts_on"]) == date.fromisoformat(before["count_date"]) + timedelta(days=1), day
        assert months[2]["count_date"] <= day.isoformat() < months[3]["count_date"], day
        assert month_of(d, "FZM-6321") == months[0]["month"], day
        assert {month_of(d, f"FZM-631{n}") for n in range(1, 7)} == {months[1]["month"]}, day
        assert {month_of(d, f"FZM-630{n}") for n in range(1, 10)} == {months[2]["month"]}, day
        day += timedelta(days=1)


@pytest.mark.parametrize("today", ["2026-12-04", "2026-12-07", "2027-01-03", "2028-03-01"])
def test_the_free_zone_cases_give_the_same_answers_on_another_date(today):
    with TestClient(create_app(make_env(PORT_TODAY=today))) as c:
        calendar = get(c, "/free-zone/rules")["count_calendar"]
        assert [m["count_taken"] for m in calendar] == [True, True, True, False]
        first, second, third = (month(c, m["month"]) for m in calendar[:3])
        assert lines(first)["L02"]["standing"] == "rules silent"
        assert {m["standing"] for m in second["rule_measures"]} == {"reconciles"}
        assert {k: v["standing"] for k, v in lines(third).items()} == {
            "L01": "reconciles", "L02": "reconciles", "L03": "not proved", "L04": "within tolerance", "L05": "difference",
            "L06": "reconciles"}
        for did, mid in (("DEC-6111", "FZM-6302"), ("DEC-6119", "FZM-6316")):  # an exit is on the day its declaration is filed
            filed = c.app.state.ctx.store.data["cu_declarations"][did]
            assert get(c, f"/free-zone/movements/{mid}")["date"] in str(filed), did


def test_every_case_of_the_area_file_is_in_the_scenarios_files():
    text = "\n".join((ROOT / "scenarios" / f"{name}.md").read_text(encoding="utf-8")
                     for name in ("customs", "customs-documents", "customs-freezone", "customs-guide"))
    assert text.startswith("## Customs (system: customs)")
    if AREA_FILE.is_file():
        named = set(re.findall(r"\b(?:DEC-61\d{2}|DOC-62\d{2}|FZM-63\d{2}|CG-\d{1,2}|PTY-11[56]\d)\b",
                               area_text()))
        missing = sorted(x for x in named if not re.search(rf"\b{x}\b", text))
        assert not missing, missing
    for case in ("November 2026", "October 2026", "September 2026", "December 2026", "TH-G770", "ILVU 620178 0"):
        assert case in text, case
    assert "| customs | /customs |" in (ROOT / "scenarios" / "customs-readme.md").read_text(encoding="utf-8")
