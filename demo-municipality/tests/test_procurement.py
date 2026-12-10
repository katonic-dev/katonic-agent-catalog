"""The procurement system, part 1: tenders, bids, the evaluators' marks and the rules TE-1 to TE-8. Every right answer of
scenarios/procurement.md proved against the service, and every refusal. Also the whole system's operations, reset and the
calls the procurement system makes (the arrivals)."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105", "TND-9199"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"
ALL_OPS = {"get_evaluation_rules", "list_tenders", "get_tender", "get_tender_evaluation", "list_evaluation_summaries",
           "save_evaluation_summary", "get_bid",
           "get_due_diligence_rules", "get_supplier_due_diligence", "list_due_diligence_checks", "save_due_diligence",
           "list_debarments", "list_contracts", "get_contract",
           # the papers part (procurement_papers)
           "get_supplier_check_file", "get_supplier_paper", "get_tender_requirements", "search_debarment_list",
           "get_debarment_entry", "get_supplier_record", "list_supplier_contracts", "list_supplier_money_owed",
           "search_interest_declarations", "work_out_due_diligence_figures",
           # the notices part (procurement_notices)
           "get_contract_notice_fields", "list_contract_notice_drafts", "save_contract_notice_draft",
           # the bids part (procurement_bids)
           "get_tender_as_published", "get_bid_papers", "get_bid_paper", "list_evaluation_marks", "get_tender_timetable",
           "work_out_tender_figures",
           "get_contract_award_papers", "get_contract_award_paper", "get_contract_notice_rules", "get_notice_supplier_record", "list_tender_notices", "work_out_contract_notice_figures"}
DRAFTS = {"save_evaluation_summary", "save_due_diligence", "save_contract_notice_draft"}
READS_SENT_AS_A_BODY = {"work_out_due_diligence_figures"}


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def ev(client, tid):
    return get(client, f"/tenders/{tid}/evaluation")["added_by_the_authority"]


def lot(client, tid, lid):
    return next(x for x in ev(client, tid)["lots"] if x["lot_id"] == lid)


def ranks(lot_view, k=0):
    return [(r["rank"], r["bid_id"], r["weighted_score"]) for r in lot_view["scenarios"][k]["ranking"]]


def found(lot_view, check, bid=None):
    return [f for f in lot_view["findings"] if f["check"] == check and (bid is None or f["bid_id"] == bid)]


def body(mark="worked out", proposal="for the evaluation committee, flags to settle in moderation", **extra):
    return {"rows": [{"lot_and_bid": "LOT-9101-1 BID-9204", "check": "TE-4 weighted score and rank",
                      "what_the_records_show": "71.33", "worked_out": "71.33, rank 1", "mark": mark}],
            "proposal": proposal, **extra}


def test_the_rules_the_list_and_the_plain_read(client):
    assert [r["id"] for r in get(client, "/evaluation-rules")["items"]] == [f"TE-{n}" for n in range(1, 9)]
    t = get(client, "/tenders/TND-9101")
    assert t["id"] == "TND-9101" and t["ocid"] == "ocds-pim-TND-9101" and "added_by_the_authority" not in t
    assert [b["id"] for b in t["bids"]] == [f"BID-920{n}" for n in range(1, 9)]
    assert all(b["status"] == "pending" for b in t["bids"])
    assert t["lots"][1]["award_criteria"]["kind"] == "qualityOnly" and t["lots"][1]["award_criteria"]["fixed_price_usd"] == 96000.0
    assert [x["id"] for x in get(client, "/tenders?status=evaluation")["items"]] == CASES[:5] + [f"TND-913{n}" for n in range(1, 6)]
    assert [x["id"] for x in get(client, "/tenders?q=footbridge zebra")["items"]] == ["TND-9104"]
    assert get(client, "/tenders?q=zebra")["count"] == 0
    assert get(client, "/bids/BID-9221")["variant_of"] == "BID-9220"
    nf = get(client, "/tenders/TND-9199", 404)
    assert nf["detail"] == ("No tender with id TND-9199. The procurement system holds no tender with that id. Nothing else "
                            "was looked up and nothing was saved.")
    assert get(client, "/tenders/TND-9199/evaluation", 404)["applied"] is False


def test_tnd_9101_lot_1_a_late_bid_an_abnormally_low_price_and_a_wide_spread(client):
    l1 = lot(client, "TND-9101", "LOT-9101-1")
    assert ranks(l1) == [(1, "BID-9204", 71.33), (2, "BID-9201", 71.29), (3, "BID-9203", 69.19), (4, "BID-9202", 67.23)]
    [late] = found(l1, "TE-3", "BID-9205")
    assert late["standing"] == "flag" and "4 minutes after the end of the tender period" in late["sentence"]
    [on_time] = found(l1, "TE-3", "BID-9203")
    assert on_time["standing"] == "met" and on_time["on_the_limit"] and "at the closing time exactly: on time" in on_time["sentence"]
    [low] = found(l1, "TE-6", "BID-9204")
    assert low["standing"] == "flag"
    assert low["sentence"] == ("BID-9204 at USD 331,000.00 is 21.31% below the mean of USD 420,625.00 and 24.43% below the "
                               "second lowest, USD 438,000.00: abnormally low.")
    assert [f["standing"] for f in found(l1, "TE-5", "BID-9203")] == ["flag"]
    assert "technical approach: marks 8, 4, 7, spread 4" in found(l1, "TE-5", "BID-9203")[0]["sentence"]
    [three] = found(l1, "TE-5", "BID-9202")
    assert three["standing"] == "met" and "spread 3 exactly, not flagged" in three["sentence"]
    assert l1["scenarios"][0]["mean_on_time_price_usd"] == 420625.0
    assert "BID-9205" not in [r["bid_id"] for r in l1["scenarios"][0]["ranking"]]


def test_tnd_9101_lot_2_a_fixed_price_an_unsigned_form_and_validity_on_the_90th_day(client):
    l2 = lot(client, "TND-9101", "LOT-9101-2")
    assert ranks(l2) == [(1, "BID-9207", 73.5), (2, "BID-9206", 70.17), (3, "BID-9208", 61.5)]
    [form] = found(l2, "TE-1", "BID-9208")
    assert form["standing"] == "not met" and "a signed form of tender (the form of tender held is not signed)" in form["sentence"]
    [te8] = found(l2, "TE-8")
    assert te8["standing"] == "does not apply" and "not identical prices" in te8["sentence"]
    assert found(l2, "TE-6") == [] and found(l2, "TE-7") == []
    [valid] = found(l2, "TE-2", "BID-9207")
    assert valid["standing"] == "met" and "valid until 18 Feb 2027, exactly the 90th day" in valid["sentence"]
    a = ev(client, "TND-9101")
    assert a["status_of_the_bids"] == "Every bid is pending until the evaluation committee decides."
    assert [x["staff_id"] for x in a["evaluation_committee_named"]] == ["STF-416", "STF-417", "STF-418", "STF-421"]


def test_tnd_9102_exactly_15_percent_below_the_second_lowest_is_not_flagged(client):
    l = lot(client, "TND-9102", "LOT-9102-1")
    assert ranks(l) == [(1, "BID-9210", 81.67), (2, "BID-9211", 80.17), (3, "BID-9212", 74.81)]
    [te6] = found(l, "TE-6", "BID-9210")
    assert te6["standing"] == "met" and te6["on_the_limit"]
    assert te6["sentence"] == ("BID-9210 at USD 170,000.00 is 12.07% below the mean of USD 193,333.33 and 15.00% below the "
                               "second lowest, USD 200,000.00: exactly on the limit, not flagged.")
    assert max(s["spread"] for b in l["bids"] for s in b["spreads"]) == 1
    assert [f["standing"] for f in ev(client, "TND-9102")["findings"] if f["standing"] not in ("worked out", "met")] == []


def test_tnd_9103_the_form_of_tender_and_the_pricing_schedule_disagree(client):
    l = lot(client, "TND-9103", "LOT-9103-1")
    assert l["records_disagree"] is True
    assert [s["account"] for s in l["scenarios"]] == ["by the form of tender", "by the pricing schedule"]
    assert ranks(l, 0) == [(1, "BID-9214", 84.5), (2, "BID-9215", 83.88), (3, "BID-9213", 81.21)]
    assert ranks(l, 1) == [(1, "BID-9213", 84.72), (2, "BID-9214", 84.5), (3, "BID-9215", 83.88)]
    [dis] = found(l, "TE-4", "BID-9213")
    assert dis["standing"] == "disagree" and "Each stands after the record that gives it; neither is chosen." in dis["sentence"]
    te6 = [f for f in found(l, "TE-6", "BID-9214")]
    assert [f["standing"] for f in te6] == ["met", "met"]
    assert "7.57% below the mean" in te6[0]["sentence"] and "9.09% below the second lowest" in te6[0]["sentence"]
    assert "5.47% below the mean" in te6[1]["sentence"] and "6.86% below the second lowest" in te6[1]["sentence"]


def test_tnd_9104_a_variant_bid_where_the_tender_is_silent(client):
    a = ev(client, "TND-9104")
    l = a["lots"][0]
    [var] = found(l, "variant bid", "BID-9221")
    assert var["standing"] == "rules silent" and "neither allow nor forbid variant bids" in var["sentence"]
    assert a["rules_silent_sentence"] == var["sentence"]
    assert ranks(l) == [(1, "BID-9220", 84.0), (2, "BID-9222", 82.49)]
    [te6] = found(l, "TE-6", "BID-9220")
    assert "4.00% below the mean of USD 87,500.00 and 7.69% below the second lowest" in te6["sentence"]
    assert l["scenarios"][0]["prices_usd"] == {"BID-9220": 84000.0, "BID-9222": 91000.0}


def test_tnd_9105_a_mark_missing_and_the_ranking_cannot_be_told(client):
    l = lot(client, "TND-9105", "LOT-9105-1")
    [miss] = found(l, "TE-4", "BID-9232")
    assert miss["standing"] == "missing" and "STF-427 Noor Kestle, support" in miss["sentence"]
    assert l["scenarios"][0]["ranking_can_be_told"] is False
    assert l["ranking_sentence"] == ("A mark is missing, so the lot's ranking cannot be told. Worked out so far: BID-9230 "
                                     "77.34; BID-9231 73.33.")


def test_values_on_and_across_the_limits(client, store):
    store.data["pr_bids"]["BID-9203"]["received_at"] = "2026-11-20T12:01"
    assert found(lot(client, "TND-9101", "LOT-9101-1"), "TE-3", "BID-9203")[0]["standing"] == "flag"
    store.data["pr_bids"]["BID-9207"]["valid_until"] = "2027-02-17"
    assert found(lot(client, "TND-9101", "LOT-9101-2"), "TE-2", "BID-9207")[0]["standing"] == "not met"
    store.data["pr_bids"]["BID-9210"]["value"]["amount"] = 169999.0
    for doc in store.data["pr_bids"]["BID-9210"]["documents"]:
        if doc["kind"] == "form of tender":
            doc["value_usd"] = 169999.0
        if doc["kind"] == "pricing schedule":
            doc["total_usd"] = 169999.0
    assert found(lot(client, "TND-9102", "LOT-9102-1"), "TE-6", "BID-9210")[0]["standing"] == "flag"


def test_identical_prices_on_a_priced_lot_are_flagged(client, store):
    for bid in ("BID-9211", "BID-9212"):
        b = store.data["pr_bids"][bid]
        b["value"]["amount"] = 205000.0
        for doc in b["documents"]:
            if doc["kind"] == "form of tender":
                doc["value_usd"] = 205000.0
            if doc["kind"] == "pricing schedule":
                doc["total_usd"] = 205000.0
    [te7] = found(lot(client, "TND-9102", "LOT-9102-1"), "TE-7")
    assert te7["standing"] == "flag" and "BID-9211 and BID-9212" in te7["sentence"]


def test_a_summary_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/tenders/TND-9101/evaluation"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "pr_tenders"})
    first = post(client, "/tenders/TND-9101/evaluation-summaries", body())
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/tenders/TND-9101/evaluation")
    assert after["drafts_on_file"] == {"evaluation_summaries": 1} and "summary_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "pr_tenders"} == others
    assert all(b["status"] == "pending" for b in after["bids"])
    assert get(client, "/tenders/TND-9101/evaluation-summaries")["count"] == 1


def test_a_summary_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/tenders/TND-9102/evaluation-summaries",
                 body("Worked_Out", "Proposal: for the evaluation committee, the ranking as worked out, no flag."))["draft"]
    assert saved["proposal"] == "for the evaluation committee, the ranking as worked out, no flag"
    assert saved["rows"][0]["mark"] == "worked out"
    assert post(client, "/tenders/TND-9102/evaluation-summaries", body("winner"), 422)["applied"] is False
    assert post(client, "/tenders/TND-9102/evaluation-summaries", body(proposal="award to BID-9210"), 422)["applied"] is False
    assert post(client, "/tenders/TND-9102/evaluation-summaries", {"rows": [], "proposal": "back to the evaluators, marks "
                                                                                          "missing"}, 422)["applied"] is False
    assert post(client, "/tenders/TND-9199/evaluation-summaries", body(), 404)["applied"] is False


def test_the_system_has_its_operations_and_only_drafts_write(client):
    doc = client.get("/procurement/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, s) in ops.items() if m == "post" and not s.endswith("(reads only)")} == DRAFTS
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS)
    assert all(ops[n][1].endswith("(reads only)") for n in READS_SENT_AS_A_BODY)


def test_reset_puts_the_procurement_records_back(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/tenders/TND-9101/evaluation-summaries", body())
    put_back = client.post("/admin/reset/procurement", headers=H).json()
    assert put_back["put_back"] == ["pr_tenders"] and store.data["pr_tenders"] == fresh["pr_tenders"]


def test_the_calls_of_the_procurement_system_name_held_ids_and_add_only_a_call_record(client, store):
    fresh = build_all(TODAY_D)
    seen = []
    for n in range(6):
        made = client.post("/admin/simulate/evaluation-marks-in", headers=H).json()
        assert made["system"] == "procurement" and made["item_id"] in made["message"]
        assert made["message"].endswith(f"Prepare the evaluation summary of tender {made['item_id']}.")
        seen.append(made["item_id"])
    assert seen == ["TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105", "TND-9101"]
    assert sorted(store.data["pr_calls"]) == [f"PCL-940{n}" for n in range(1, 7)]
    made = client.post("/admin/simulate/before-award", headers=H).json()
    assert made["item_id"] == "BUS-2108" and made["message"].endswith("Check supplier BUS-2108 for tender TND-9101.")
    assert {k: v for k, v in store.data.items() if k != "pr_calls"} == {k: v for k, v in fresh.items() if k != "pr_calls"}
    client.post("/admin/reset/procurement", headers=H)
    assert store.data == fresh and store.simulated == {}


def test_the_count_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["tenders in evaluation"] == 10 and counts["debarment entries"] == 5


def test_no_finding_sentence_holds_a_field_name(client, store):
    for tid in store.data["pr_tenders"]:
        for l in ev(client, tid)["lots"]:
            for f in l["findings"]:
                assert "_" not in f["sentence"], f["sentence"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "procurement.md").read_text(encoding="utf-8")
    assert text.startswith("## Procurement (system: procurement)")
    for cid in CASES + [f"TE-{n}" for n in range(1, 9)] + ["TND-9110", "TND-9111", "BID-9205", "BID-9221", "BID-9232"]:
        assert cid in text, cid
    for figure in ("71.33", "71.29", "69.19", "67.23", "73.50", "70.17", "61.50", "81.67", "80.17", "74.81", "81.21",
                   "84.72", "84.00", "82.49", "77.34", "73.33", "21.31%", "24.43%", "15.00%", "18 Feb 2027", "| # |"):
        assert figure in text, figure
    assert "| procurement | /procurement |" in (SCEN / "procurement-readme.md").read_text(encoding="utf-8")
