"""The procurement system, part 2: supplier due diligence, the debarment list and the contracts. Every right answer of
scenarios/procurement-suppliers.md proved against the service, and every refusal."""
import copy
from pathlib import Path

from conftest import H, TODAY

RULES = [f"SD-{n}" for n in range(1, 8)]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def dd(client, supplier, tender="TND-9101"):
    return get(client, f"/suppliers/{supplier}/due-diligence?tender_id={tender}")


def measures(client, supplier, tender="TND-9101"):
    return {m["rule"]: m for m in dd(client, supplier, tender)["added_by_the_authority"]["rule_measures"]}


def standings(client, supplier, tender="TND-9101"):
    return dd(client, supplier, tender)["added_by_the_authority"]["standing_by_rule"]


def body(mark="met", proposal="for the procurement officer, nothing found", tender="TND-9101", **extra):
    return {"tender_id": tender, "rows": [{"check": r, "what_the_records_show": f"What {r} shows.", "source": "-",
                                           "mark": mark} for r in RULES], "proposal": proposal, **extra}


def test_the_rules_the_debarment_list_and_the_contracts(client):
    assert [r["id"] for r in get(client, "/due-diligence-rules")["items"]] == RULES
    debs = {e["id"]: e for e in get(client, "/debarments")["items"]}
    assert {k: v["state"] for k, v in debs.items()} == {"DEB-91": "expired", "DEB-93": "active", "DEB-95": "active",
                                                        "DEB-97": "active", "DEB-98": "active"}
    assert debs["DEB-97"]["supplier_id"] is None and debs["DEB-98"]["supplier_id"] is None  # listed by name only
    assert debs["DEB-91"]["end_written_out"] == "28 Feb 2025"
    assert [c["id"] for c in get(client, "/contracts?supplier_id=BUS-2108")["items"]] == ["CON-9301", "CON-9302"]
    con = get(client, "/contracts/CON-9310")
    assert con["documents_attached"][0]["late_milestones"] == 2
    assert get(client, "/contracts/CON-9399", 404)["detail"].startswith("No contract with id CON-9399.")
    assert get(client, "/contracts?supplier_id=BUS-2156")["count"] == 0


def test_bus_2108_a_declared_interest_matched_by_identifier_and_an_expired_debarment(client):
    case = dd(client, "BUS-2108")
    a = case["added_by_the_authority"]
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert a["standing_by_rule"] == {"SD-1": "recorded", "SD-2": "met", "SD-3": "met", "SD-4": "met", "SD-5": "met",
                                     "SD-6": "met", "SD-7": "declared interest"}
    [match] = a["declarations_matched_by_identifier"]
    assert (match["declaration_id"], match["staff_id"], match["staff_name"]) == ("DEC-455", "STF-417", "Teodor Linn")
    assert match["sits_on_the_evaluation_committee"] is True and match["owner"]["resident_id"] == "RES-3109"
    assert m["SD-1"]["sentence"].endswith("ended 28 Feb 2025 and has expired; it is recorded and does not count.")
    assert m["SD-6"]["facts"]["late"] == 2 and "under 3, which meets the rule" in m["SD-6"]["sentence"]
    assert case["id"] == "BUS-2108" and case["supplier"]["legal_form"] == "company"
    assert [o["personal_identifier"]["id"] for o in case["supplier"]["beneficial_owners"]] == ["4471-0926", "5520-1987"]
    assert a["bids_sentence"] == "BUS-2108 bid on TND-9101: BID-9201 and BID-9206."
    assert a["thirty_six_months_from_written_out"] == "30 Nov 2023"


def test_bus_2154_the_same_name_with_another_identifier_is_not_a_match(client):
    a = dd(client, "BUS-2154")["added_by_the_authority"]
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert m["SD-7"]["standing"] == "not a match" and a["declarations_matched_by_identifier"] == []
    [name_only] = a["declarations_matched_by_name_only"]
    assert name_only["declaration_id"] == "DEC-456"
    assert "MPR 6604-3391" in name_only["sentence"] and "MPR 6604-3312" in name_only["sentence"]
    assert name_only["sentence"].endswith("same name, different identifier: not a match.")
    assert m["SD-2"]["sentence"].endswith("expires 30 Nov 2026, the day of the check, and is in date.")
    assert "equal to the tender's minimum of USD 5,000,000, which meets it" in m["SD-3"]["sentence"]
    assert m["SD-6"]["facts"]["late"] == 1
    assert [r for r, s in a["standing_by_rule"].items() if s != "met"] == ["SD-7"]


def test_bus_2156_an_active_debarment_entry(client):
    m = measures(client, "BUS-2156")
    assert m["SD-1"]["standing"] == "not met"
    assert m["SD-1"]["sentence"] == ("DEB-93, 3 Jul 2026 to 2 Jul 2027, reason recorded \"a false statement in a tender "
                                     "declaration\": active on the day of the check.")
    assert m["SD-5"]["sentence"] == "No contract held with the authority."
    assert m["SD-6"]["sentence"] == "No contract held with the authority, so no late milestone."
    assert [r for r, x in m.items() if x["standing"] != "met"] == ["SD-1"]


def test_bus_2155_a_termination_expired_insurance_and_a_debt_past_due(client):
    m = measures(client, "BUS-2155")
    assert m["SD-5"]["standing"] == "not met" and "terminated on 24 Oct 2025" in m["SD-5"]["sentence"]
    assert m["SD-3"]["standing"] == "not met" and "expired 18 Nov 2026, 12 days before the check" in m["SD-3"]["sentence"]
    assert m["SD-4"]["standing"] == "not met" and "35 days past its due date" in m["SD-4"]["sentence"]
    assert m["SD-6"]["facts"]["late"] == 1
    assert {r for r, x in m.items() if x["standing"] == "met"} == {"SD-1", "SD-2", "SD-6", "SD-7"}


def test_bus_2158_the_performance_record_and_the_close_out_report_disagree(client):
    m = measures(client, "BUS-2158")
    six = m["SD-6"]
    assert six["standing"] == "disagree"
    assert six["facts"] == {"late_by_the_performance_record": 3, "late_by_the_other_record": 2}
    assert "exactly 3, which does not meet the rule" in six["sentence"]
    assert "gives 2 late on CON-9310, so 2 in all: under 3, which meets the rule" in six["sentence"]
    assert [r for r, x in m.items() if x["standing"] != "met"] == ["SD-6"]


def test_bus_2159_a_tax_letter_from_another_country(client):
    case = dd(client, "BUS-2159", "TND-9104")
    m = {x["rule"]: x for x in case["added_by_the_authority"]["rule_measures"]}
    assert m["SD-2"]["standing"] == "rules silent"
    assert "holds nothing on a letter from another country" in m["SD-2"]["sentence"]
    assert case["added_by_the_authority"]["rules_silent_sentence"] == m["SD-2"]["sentence"]
    assert m["SD-7"]["standing"] == "met" and m["SD-7"]["sentence"].endswith("No declaration carries the scheme CPR.")
    assert "cover USD 3,000,000, at least the tender's minimum of USD 2,000,000" in m["SD-3"]["sentence"]
    assert case["supplier"]["beneficial_owners"][0]["personal_identifier"] == {"scheme": "CPR", "id": "210477-5512"}


def test_a_supplier_or_a_tender_not_held(client):
    nf = get(client, "/suppliers/BUS-2199/due-diligence?tender_id=TND-9101", 404)
    assert nf["detail"].startswith("No supplier with id BUS-2199.") and nf["applied"] is False
    assert get(client, "/suppliers/BUS-2108/due-diligence?tender_id=TND-9199", 404)["detail"].startswith(
        "No tender with id TND-9199.")


def test_values_on_and_across_the_limits(client, store):
    store.data["pr_compliance_documents"]["CMP-2154-1"]["expires_on"] = "2026-11-29"
    assert measures(client, "BUS-2154")["SD-2"]["standing"] == "not met"
    store.data["pr_compliance_documents"]["CMP-2154-2"]["cover_usd"] = 4999999.0
    assert measures(client, "BUS-2154")["SD-3"]["standing"] == "not met"
    store.data["pr_debarments"]["DEB-91"]["end_date"] = TODAY
    assert measures(client, "BUS-2108")["SD-1"]["standing"] == "not met"
    store.data["pr_contracts"]["CON-9302"]["milestones"][0]["delivered_on"] = "2025-10-27"  # due 26 Oct 2025
    assert measures(client, "BUS-2108")["SD-6"]["standing"] == "not met"
    store.data["pr_contracts"]["CON-9305"]["termination"]["terminated_on"] = "2023-11-29"
    assert measures(client, "BUS-2155")["SD-5"]["standing"] == "met"
    store.data["pr_contracts"]["CON-9305"]["termination"]["terminated_on"] = "2023-11-30"
    assert measures(client, "BUS-2155")["SD-5"]["standing"] == "not met"


def test_a_check_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(dd(client, "BUS-2108"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "pr_due_diligence_checks"})
    first = post(client, "/suppliers/BUS-2108/due-diligence-checks",
                 body("declared interest", "for the procurement officer, a declared interest to manage"))
    assert first["kind"] == "draft" and first["draft"]["version"] == 1 and first["tender_id"] == "TND-9101"
    after = dd(client, "BUS-2108")
    assert after["drafts_on_file"] == {"due_diligence_checks": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "pr_due_diligence_checks"} == others
    assert get(client, "/suppliers/BUS-2108/due-diligence-checks?tender_id=TND-9101")["count"] == 1
    assert get(client, "/suppliers/BUS-2108/due-diligence-checks?tender_id=TND-9104")["count"] == 0


def test_a_check_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/suppliers/BUS-2154/due-diligence-checks",
                 body("Not_a_match", "Proposal: for the procurement officer, nothing found."))["draft"]
    assert saved["proposal"] == "for the procurement officer, nothing found" and saved["rows"][0]["mark"] == "not a match"
    assert post(client, "/suppliers/BUS-2154/due-diligence-checks", body("excluded"), 422)["applied"] is False
    assert post(client, "/suppliers/BUS-2156/due-diligence-checks", body(proposal="exclude the supplier"), 422)["applied"] is False
    assert post(client, "/suppliers/BUS-2199/due-diligence-checks", body(), 404)["applied"] is False
    assert post(client, "/suppliers/BUS-2108/due-diligence-checks", body(tender="TND-9199"), 404)["applied"] is False


def test_reset_puts_the_checks_back(client, store):
    post(client, "/suppliers/BUS-2108/due-diligence-checks", body())
    put_back = client.post("/admin/reset/procurement", headers=H).json()
    assert put_back["put_back"] == ["pr_due_diligence_checks"] and store.data["pr_due_diligence_checks"] == {}


def test_no_rule_sentence_holds_a_field_name(client):
    for sup, tid in (("BUS-2108", "TND-9101"), ("BUS-2154", "TND-9101"), ("BUS-2156", "TND-9101"), ("BUS-2155", "TND-9101"),
                     ("BUS-2158", "TND-9101"), ("BUS-2159", "TND-9104")):
        for m in measures(client, sup, tid).values():
            assert "_" not in m["sentence"], m["sentence"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "procurement-suppliers.md").read_text(encoding="utf-8")
    assert text.startswith("### Supplier due diligence")
    for cid in RULES + ["BUS-2108", "BUS-2154", "BUS-2156", "BUS-2155", "BUS-2158", "BUS-2159", "BUS-2199", "DEB-91", "DEB-93",
                        "DEB-95", "CON-9301", "CON-9302", "CON-9305", "CON-9310", "CON-9312", "CON-9320", "CON-9321",
                        "DEC-455", "DEC-456"]:
        assert cid in text, cid
    for figure in ("28 Feb 2025", "3 Jul 2026 to 2 Jul 2027", "24 Oct 2025", "12 days", "35 days", "30 Nov 2023",
                   "same name, different identifier: not a match", "| # |"):
        assert figure in text, figure
