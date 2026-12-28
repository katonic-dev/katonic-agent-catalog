"""Procurement, what a save refuses whichever check it belongs to: a text that shows nothing, a month or a quarter that cannot be
read or has not started, and an award no rule supports. Nothing is saved by a refused call."""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

NOTHING_SEEN = ["  ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
LINES = "what_the_records_show"
AWARD = "for the category manager to approve, an award is drafted"

# the save, its row's two texts, the mark, the proposal
SAVES = [
    ("/requisitions/PRQ-7601/checks", ("line_or_check", LINES), "within", "for the approver, ready to approve"),
    ("/rfqs/RFQ-7702/comparisons", ("quote_or_check", LINES), "not reached", "back to the buyer, too few compliant quotes"),
    ("/sole-source-requests/SSR-7901/checks", ("check", LINES), "met",
     "for the category manager, the justification is complete"),
    ("/po-change-requests/POC-8001/reviews", ("line_or_check", LINES), "met", "for the buyer, within the buyer's authority"),
    ("/onboarding-checks/SOB-8201/reviews", ("check", LINES), "met", "for the procurement lead, ready to decide"),
    ("/supplier-scorecards/VEN-504", ("measure_or_check", LINES), "on target", "for the category manager, keep as approved"),
    ("/supplier-risk/VEN-504/reviews", ("risk_or_check", LINES), "clear", "for the procurement lead, no action"),
    ("/catalogue-price-checks/VEN-525", ("line", LINES), "within tolerance", "for the buyer, prices as contracted"),
    ("/renewal-watch", ("contract", "notice_date_and_renewal"), "renew", "for the category manager, a renewal to decide"),
    ("/off-contract-reviews/CC-113", ("spend_line", "amount_and_contract_price"), "within",
     "for the procurement lead, nothing to follow up"),
    ("/clause-checks/CTR-8650/reviews", ("clause_or_check", "what_the_draft_shows"), "present",
     "for the procurement lead, the clauses follow the library"),
    ("/receipt-discrepancy-reviews/GRN-8901/reviews", ("order_line", "ordered_and_counted"), "matched",
     "for the buyer, the receipt matches the order"),
    ("/tender-clarifications/TND-9101/logs", ("question", "drafted_answer"), "answered",
     "for the category manager, every answer drawn from the tender documents"),
    ("/certificate-checks/VEN-510", ("certificate", LINES), "valid",
     "for the supplier onboarding officer, every certificate in date"),
    ("/savings-check", ("claim", "order_and_saving"), "supported",
     "for the procurement lead, every saving has its order"),
    ("/maverick-report", ("group", "lines_and_route"), "within",
     "for the procurement lead, no repeat buying outside the agreed routes"),
    ("/award-recommendations/TEV-9201/papers", ("bidder", "score_and_due_diligence"), "recommended",
     "for the approver, award to the highest-ranked bidder"),
]


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, (path, r.text)
    return r.json()


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, (path, r.text)
    return r.json()


@pytest.mark.parametrize("path,texts,mark,proposal", SAVES, ids=[s[0].split("/")[1] for s in SAVES])
def test_a_text_that_shows_nothing_is_refused_in_every_save(client, store, path, texts, mark, proposal):
    row = {texts[0]: "Line 1", texts[1]: "-", "mark": mark}  # a hyphen is a text
    body = {"rows": [row], "proposal": proposal}
    before = copy.deepcopy(store.data)
    for blank in NOTHING_SEEN:
        for text in texts:
            assert "Nothing was saved" in str(post(client, path, {**body, "rows": [{**row, text: blank}]}, 422)), (text, blank)
        assert "Nothing was saved" in str(post(client, path, {**body, "drafted_by": blank}, 422)), repr(blank)
    assert store.data == before
    assert post(client, path, body)["draft"]["drafted_by"] == "agent"
    assert post(client, path, {**body, "drafted_by": ""})["draft"]["drafted_by"] == "agent"
    assert post(client, path, {**body, "drafted_by": "Ottilie Varden"})["draft"]["drafted_by"] == "Ottilie Varden"


def test_a_month_or_a_quarter_that_cannot_be_read_is_refused(client, store):
    before = copy.deepcopy(store.data)
    for quarter in ("0000-Q1", "9999-Q4", "1999-Q4", "2101-Q1", "the third quarter"):
        for path in (f"/supplier-scorecards/VEN-504?quarter={quarter}", f"/supplier-scorecards?quarter={quarter}"):
            assert f"'{quarter}' cannot be read as a quarter" in get(client, path, 422)["detail"], path
        body = {"rows": [{"measure_or_check": "Quality", LINES: "x", "mark": "on target"}], "quarter": quarter,
                "proposal": "for the category manager, keep as approved"}
        assert post(client, "/supplier-scorecards/VEN-504", body, 422)["detail"].endswith("Nothing was saved.")
    months = ("0000-12", "0000-05", "9999-12", "1999-12", "2101-01", "2026-13", "November -5", "mayhem 2026", "Septic 2026",
              "November 99999", "November 26", "November 2026 5")
    for month in months:
        for path in ("/off-contract-reviews/CC-113", "/savings-check", "/maverick-report", "/catalogue-price-checks/VEN-525",
                     "/spend-lines", "/catalogue-price-checks", "/off-contract-reviews", "/savings-checks",
                     "/maverick-reports"):
            assert f"'{month}' cannot be read as a month" in get(client, f"{path}?month={month}", 422)["detail"], path
    for path, texts, mark, proposal in SAVES:
        if path.split("/")[1] in ("catalogue-price-checks", "off-contract-reviews", "savings-check", "maverick-report"):
            for month in months:
                body = {"rows": [{texts[0]: "x", texts[1]: "x", "mark": mark}], "proposal": proposal, "month": month}
                assert post(client, path, body, 422)["detail"].endswith("Nothing was saved."), (path, month)
    assert store.data == before
    for month in ("October 2026", "oct 2026", "October, 2026", "2026-10", "last month"):
        assert get(client, f"/catalogue-price-checks/VEN-525?month={month}")["month"] == "October 2026"


def test_a_scorecard_and_a_price_check_are_saved_once_their_period_has_started(client, store):
    card = {"rows": [{"measure_or_check": "Quality", LINES: "x", "mark": "on target"}],
            "proposal": "for the category manager, keep as approved"}
    check = {"rows": [{"line": "Line 1", LINES: "x", "mark": "within tolerance"}], "proposal": "for the buyer, prices as contracted"}
    before = copy.deepcopy(store.data)
    assert post(client, "/supplier-scorecards/VEN-504", {**card, "quarter": "2027-Q1"}, 409)["detail"] == (
        "2027-Q1 starts on 1 Jan 2027. A scorecard is saved once its quarter has started. Nothing was saved.")
    for month in ("2026-12", "2027-05"):
        assert post(client, "/catalogue-price-checks/VEN-525", {**check, "month": month}, 409)["detail"].endswith(
            "A price check is saved once its month has started. Nothing was saved.")
    assert store.data == before
    assert post(client, "/supplier-scorecards/VEN-504", {**card, "quarter": "2026-Q4"})["scorecard_id"] == "SCO-VEN-504-2026-Q4"
    assert post(client, "/catalogue-price-checks/VEN-525", {**check, "month": "2026-11"})["check_id"] == "CPC-VEN-525-2026-11"


def test_a_month_is_read_by_its_usual_short_forms(client):
    for month in ("Sept 2026", "Sep. 2026", "Sep 2026", "sept. 2026", "September 2026"):
        for path in ("/off-contract-reviews/CC-113", "/savings-check", "/maverick-report", "/catalogue-price-checks/VEN-525"):
            assert "September 2026" in str(get(client, f"{path}?month={month}")), (path, month)


def award_draft(client, rid, quote, status=200, notice="The award notice."):
    return post(client, f"/rfqs/{rid}/comparisons", {
        "rows": [{"quote_or_check": "Required number", LINES: "x", "mark": "reached"}], "proposal": AWARD,
        "award_quote_id": quote, "award_notice": notice}, status)


def test_an_award_draft_names_a_quote_of_the_request_and_carries_its_notice(client, store):
    before = copy.deepcopy(store.data)
    for notice in ("", *NOTHING_SEEN):
        assert award_draft(client, "RFQ-7701", "QTE-7803", 422, notice)["detail"] == (
            "The proposal is the award, and award_notice holds no award notice. Nothing was saved.")
    for quote in ("QTE-9999", "QTE-7806"):
        assert award_draft(client, "RFQ-7701", quote, 422)["detail"] == (
            f"{quote} is not a quote received for RFQ-7701. Nothing was saved.")
    assert award_draft(client, "RFQ-7711", "QTE-7832", 409)["detail"] == "RFQ-7711 was awarded on 1 Oct 2026. Nothing was saved."
    assert award_draft(client, "RFQ-7701", "QTE-7803", 422, "-")["detail"].endswith("holds no award notice. Nothing was saved.")
    assert store.data == before
    # a draft held with no notice is not recorded
    award_draft(client, "RFQ-7701", "QTE-7803")
    for notice in ("\u200b", "-", " \u2013 "):
        store.data["pc_rfqs"]["RFQ-7701"]["comparison_drafts"][0]["award_notice"] = notice
        out = post(client, "/rfqs/RFQ-7701/award", {"awarded_by": "Imelda Garrow"}, 409)
        assert out["detail"] == "The latest draft for RFQ-7701 holds no award notice. Nothing was recorded."
    assert store.data["pc_rfqs"]["RFQ-7701"]["award"] is None


def test_an_award_the_rules_do_not_recommend_is_not_recorded(client, store):
    for rid, quote, by, said in (
            ("RFQ-7701", "QTE-7802", "EMP-3300", "The sourcing rules recommend QTE-7803 for RFQ-7701, not QTE-7802."),
            ("RFQ-7703", "QTE-7808", "EMP-3300", "The sourcing rules propose no award for RFQ-7703: for the category manager, a "
                                                  "control point first."),
            ("RFQ-7704", "QTE-7812", "EMP-3301", "The sourcing rules propose no award for RFQ-7704: for the category manager, the "
                                                  "records disagree."),
            ("RFQ-7705", "QTE-7816", "EMP-3300", "The sourcing rules propose no award for RFQ-7705: for the category manager, the "
                                                  "rules do not cover it.")):
        award_draft(client, rid, quote)
        assert post(client, f"/rfqs/{rid}/award", {"awarded_by": by}, 409)["detail"] == f"{said} Nothing was recorded."
        assert store.data["pc_rfqs"][rid]["award"] is None and store.data["pc_rfqs"][rid]["state"] == "closed"


def test_an_award_names_the_version_asked_for(client):
    post(client, "/rfqs/RFQ-7701/comparisons", {"rows": [{"quote_or_check": "x", LINES: "x", "mark": "reached"}],
                                                "proposal": "for the category manager, a control point first"})
    award_draft(client, "RFQ-7701", "QTE-7803")

    def award(version, status=409):
        return post(client, "/rfqs/RFQ-7701/award", {"awarded_by": "Imelda Garrow", "draft_version": version}, status)

    assert award(99)["detail"] == "RFQ-7701 holds no comparison version 99. Nothing was recorded."
    assert award(1)["detail"] == "Comparison version 1 of RFQ-7701 holds no award. Nothing was recorded."
    assert award(2, 200)["award"]["from_draft_version"] == 2


def test_an_unknown_kind_of_contract_is_refused_by_the_clause_library(client):
    assert get(client, "/standard-clauses?kind=leases", 422)["detail"] == (
        "'leases' is not a kind of contract. Send goods, services, or goods and services, or leave it out for the whole library. "
        "Nothing was looked up.")
    counts = {"": 30, " ": 30, "goods": 20, "Services": 21, "goods and services": 24}
    assert {k: get(client, f"/standard-clauses?kind={k}")["count"] for k in counts} == counts


def test_no_arrival_takes_the_id_of_a_record_not_held():
    with TestClient(create_app(make_env())) as client:
        for kind, prefix, first in (("purchase-requisition", "PRQ", 7670), ("rfq-closed", "RFQ", 7770),
                                    ("sole-source-request", "SSR", 7970), ("po-change-request", "POC", 8070),
                                    ("supplier-onboarding", "SOB", 8270), ("contract-draft", "CTR", 8670)):
            ids = [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(31)]
            assert ids == [f"{prefix}-{n}" for n in range(first, first + 32) if n % 100 != 99], kind
        for path in ("/requisitions/PRQ-7699/check", "/rfqs/RFQ-7799/comparison", "/sole-source-requests/SSR-7999/check",
                     "/po-change-requests/POC-8099/review", "/onboarding-checks/SOB-8299", "/clause-checks/CTR-8699"):
            get(client, path, 404)


def test_a_requisition_with_no_supplier_says_so(client):
    for n in range(7621, 7626):
        a = get(client, f"/requisitions/PRQ-{n}/check")["added_by_the_company"]
        row = next(m for m in a["rule_measures"] if m["item"] == "Supplier")
        assert (row["standing"], row["sentence"]) == ("does not apply", "No supplier is proposed on the requisition."), n


def test_the_plain_records_keep_the_rules(client, store):
    # each contract holds one first start and one category manager
    for cid, first in (("CTR-8640", "2024-06-29"), ("CTR-8641", "2024-11-10")):
        c = store.data["pc_contracts"][cid]
        assert c["starts_on"] == c["first_start"] == first and c["owner_id"] == c["category_manager_id"] == "EMP-3300"
        assert c["ends_on"] == c["term_end"]
    # a requisition priced by quote holds the quotes it needs, and only two are approved outside the management line
    outside = set()
    for n in range(7611, 7621):
        a = get(client, f"/requisitions/PRQ-{n}/check")["added_by_the_company"]
        marks = {m["item"]: m["standing"] for m in a["rule_measures"]}
        assert marks["Quotes"] == "met", n
        if marks["Approver"] == "control point":
            outside.add(n)
    assert outside == {7617, 7620}
    # no approved change is decided by the person who asked for it (CO-5)
    for ch in store.data["pc_po_changes"].values():
        assert ch["decided_by"] is None or ch["decided_by"] != ch["requested_by"], ch["id"]
    # no evaluation is of a purchase a tender still open for clarification is for
    titles = {t["title"] for t in store.data["pc_tenders"].values()}
    assert not titles & {e["title"] for e in store.data["pc_tender_evaluations"].values()}
    assert {t.split(",")[0] for t in titles} & {e["title"].split(",")[0] for e in
                                                  store.data["pc_tender_evaluations"].values()} == set()
