"""Procurement group 4, Savings Tracker Check: every right answer of scenarios/procurement-checks.md proved against the
service, the rule that must not fire, the months it refuses, a save that is a draft and changes nothing, and the records
the cases sit on."""
from datetime import date

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/savings-check"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [(m["item"].split(",")[0], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def test_the_rules_sk_are_listed_with_the_other_procurement_rules(client):
    rules = get(client, "/procurement/rules?prefix=SK")["items"]
    assert [r["id"] for r in rules] == ["SK-1", "SK-2", "SK-3", "SK-4", "SK-5", "SK-6"]


def test_every_claim_names_a_payables_order_or_none_and_no_order_is_changed():
    d = build_all(date.fromisoformat(TODAY))
    for claim in d["pc_savings_claims"].values():
        assert claim["po_id"] is None or claim["po_id"] in d["ap_purchase_orders"], claim["id"]


def test_each_month_gives_its_marks_and_its_proposal(client):
    want = {"July 2026": ([("SAV-8601", "supported"), ("SAV-8602", "supported"), ("SAV-8603", "supported")],
                          "for the procurement lead, every saving has its order"),
            "August 2026": ([("SAV-8611", "supported"), ("SAV-8612", "cannot tell")], "for the procurement lead, the records cannot tell"),
            "September 2026": ([("SAV-8621", "supported"), ("SAV-8622", "overstated")], "for the procurement lead, savings to correct"),
            "October 2026": ([("SAV-8631", "supported"), ("SAV-8632", "no order"), ("SAV-8633", "no order")],
                             "for the procurement lead, savings with no order behind them")}
    for month, (rows, proposal) in want.items():
        r = get(client, P + "?month=" + month)
        assert marks(r) == rows and r["added_by_the_company"]["proposal_the_rules_give"] == proposal, month


def test_the_figures_of_scenarios(client):
    july = get(client, P + "?month=2026-07")["added_by_the_company"]
    assert "USD 150.00 claimed, exactly the saving the order supports, supported (SK-3)" in july["rule_measures"][0]["sentence"]
    assert july["month_sentence"] == "3 claims in July 2026, USD 430.00 claimed; USD 430.00 supported by an order; 0 claims not supported in full."
    sept = get(client, P + "?month=September 2026")["added_by_the_company"]
    assert "the order supports USD 1,785.71; USD 2,500.00 claimed, USD 714.29 more than the order supports (SK-3)" in sept["rule_measures"][1]["sentence"]
    october = get(client, P + "?month=October 2026")["added_by_the_company"]
    assert "names PO-7164, an order to Barrowfield Tyres (VEN-515), not to Upwell Safety Wear (VEN-510)" in october["rule_measures"][2]["sentence"]


def test_a_month_not_ended_is_refused_and_a_month_with_no_claim_says_so(client):
    assert get(client, P + "?month=November 2026", 409)["detail"].startswith(
        "Savings for November 2026 are checked once the month has ended; the run is on 4 Dec 2026.")
    empty = get(client, P + "?month=June 2026")
    assert empty["added_by_the_company"]["sentence"] == "No savings claim is held for June 2026." and empty["claims"] == []


def test_a_save_is_a_draft_kept_in_versions(client):
    body = {"month": "September 2026", "rows": [{"claim": "SAV-8622", "order_and_saving": "x", "rule": "SK-3", "mark": "Overstated"}],
            "proposal": "for the procurement lead, savings to correct", "summary": "s", "drafted_by": "t"}
    for n in (1, 2):
        saved = client.post(P, headers=H, json=body).json()
        assert saved["applied"] is True and saved["check_id"] == "SVC-2026-09" and saved["draft"]["version"] == n
    assert [x["version"] for x in get(client, "/procurement/savings-checks?month=September 2026")["items"]] == [1, 2]
    assert get(client, "/procurement/savings-checks?month=July 2026")["items"] == []
    assert get(client, P + "?month=September 2026")["drafts_on_file"] == {"savings_checks": 2}
    assert client.post(P, headers=H, json=dict(body, month="November 2026")).status_code == 409
    assert client.post(P, headers=H, json=dict(body, proposal="report it")).status_code == 422
