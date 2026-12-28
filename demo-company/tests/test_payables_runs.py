"""Payables, Payment Run Review: every right answer of the payment run section of scenarios/payables.md proved against the
service, the limits that must not fire, the date read, and the draft. Then what holds for the whole payables system: reset,
the three arrivals, the wording of every sentence, and the scenarios file."""
import copy
import re
from datetime import date
from pathlib import Path

from company_demo.seed import build_all
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/payables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/payables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def run(client, when):
    return get(client, f"/payment-run-review?run_date={when}")["added_by_the_company"]


def rows(client, when):
    return {m["item"]: m for m in run(client, when)["rule_measures"]}


def test_the_run_of_1_dec_three_control_points(client):
    a = run(client, "2026-12-01")
    assert a["proposal_the_rules_give"] == "for the finance controller, a control point first"
    assert a["run_total"] == 343650.0 and a["by_cash_record"][0]["spare"] == 256350.0
    r = rows(client, "2026-12-01")
    assert r["Brackwater Steel Supplies (VEN-501)"]["standing"] == "clear"
    assert "submitted 28 Nov 2026" in r["Brackwater Steel Supplies (VEN-501), open request BCR-7401"]["sentence"]
    v511 = r["Varley Electrical Wholesale (VEN-511)"]
    assert v511["standing"] == "discount taken" and v511["facts"]["amount"] == 12250.0  # taken on its last date
    assert "last discount date 1 Dec 2026, the run date" in v511["sentence"] and "due 21 Dec 2026" in v511["sentence"]
    assert "12 Nov 2026, 19 days before the run" in r["Fenwick Freight (VEN-519), bank change BCR-7411"]["sentence"]
    v504 = r["Orrell Castings (VEN-504)"]
    assert v504["standing"] == "over the limit" and v504["facts"]["amount_over_the_limit"] == 36400.0
    assert r["Ashdown Fleet Leasing (VEN-514), duplicate AFL-6610"]["standing"] == "control point"
    assert r["Ashdown Fleet Leasing (VEN-514)"]["facts"]["amount"] == 18900.0 and r["Run total"]["standing"] == "clear"


def test_the_run_of_3_dec_a_discount_missed_and_short(client):
    a = run(client, "3 Dec 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, findings to clear first"
    r = rows(client, "3 Dec 2026")
    v503 = r["Hesketh Pipe and Fitting (VEN-503)"]
    assert v503["standing"] == "discount missed" and v503["facts"]["discount_missed"] == 840.0 and "15 Nov 2026 passed" in v503["sentence"]
    v520 = r["Garside Pallets (VEN-520)"]
    assert v520["standing"] == "discount taken" and v520["facts"]["amount"] == 4312.0 and "4 Dec 2026" in v520["sentence"]
    assert a["run_total"] == 201962.0 and r["Run total"]["standing"] == "short" and a["by_cash_record"][0]["short"] == 51962.0
    assert not [k for k in r if "bank change" in k or "open request" in k]


def test_the_run_of_26_nov_exactly_on_the_limit_and_31_days(client):
    a = run(client, "PR-2026-11-26")
    assert a["proposal_the_rules_give"] == "for the finance controller, ready to release"
    r = rows(client, "PR-2026-11-26")
    assert r["Ingleby IT Services (VEN-526)"]["standing"] == "clear" and "exactly the AL-7 limit" in r["Ingleby IT Services (VEN-526)"]["sentence"]
    assert "26 Oct 2026, 31 days before the run: not named" in r["Harrowgate Office Supplies (VEN-525)"]["sentence"]
    assert a["run_total"] == 257900.0 and a["by_cash_record"][0]["spare"] == 142100.0
    assert "released by Maren Throssell (EMP-3002)" in a["state_in_words"]


def test_the_run_of_24_nov_the_forecast_and_the_bank_disagree(client):
    a = run(client, "2026-11-24")
    assert a["proposal_the_rules_give"] == "for the finance controller, the records disagree" and a["run_total"] == 164466.0
    total = rows(client, "2026-11-24")["Run total"]
    assert total["standing"] == "disagree" and "USD 15,534.00 spare" in total["sentence"] and "short by USD 6,466.00" in total["sentence"]


def test_the_run_of_19_nov_an_open_credit_note(client):
    a = run(client, "2026-11-19")
    assert a["proposal_the_rules_give"] == "for the finance controller, the rules do not cover it"
    v515 = rows(client, "2026-11-19")["Barrowfield Tyres (VEN-515)"]
    assert v515["standing"] == "rules silent" and v515["facts"]["amount_with_the_credit_note"] == 4200.0
    assert a["run_total"] == 9200.0 and a["run_total_with_credit_notes"] == 8000.0
    assert "USD 85,800.00 spare (USD 87,000.00 spare with the credit note)" in rows(client, "2026-11-19")["Run total"]["sentence"]


def test_a_date_with_no_run(client):
    for when in ("", "today", "-", "2026-11-30"):
        assert get(client, f"/payment-run-review?run_date={when}", 404)["detail"].startswith(
            "No payment run is proposed for 30 Nov 2026.")
    assert get(client, "/payment-run-review", 404)["detail"].startswith("No payment run is proposed for 30 Nov 2026.")
    assert get(client, "/payment-run-review?run_date=soon", 422)
    held = get(client, "/payment-runs/1 Dec 2026")
    assert held["id"] == "PR-2026-12-01" and held["date_read"] == "2026-12-01" and held["state"] == "proposed"
    assert [r["id"] for r in get(client, "/payment-runs")["items"]] == [
        "PR-2026-11-19", "PR-2026-11-24", "PR-2026-11-26", "PR-2026-12-01", "PR-2026-12-03"]


def test_a_run_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ap_payment_runs"]["PR-2026-12-01"])
    body = {"rows": [{"payment_or_check": "Orrell Castings (VEN-504)", "what_the_run_shows": "USD 36,400.00 over",
                      "rule": "RN-4", "mark": "over the limit"}], "proposal": "for the finance controller, a control point first"}
    assert post(client, "/payment-runs/2026-12-01/reviews", body)["draft"]["version"] == 1
    assert {k: v for k, v in store.data["ap_payment_runs"]["PR-2026-12-01"].items() if k != "review_drafts"} == before
    assert get(client, "/payment-runs/2026-12-01")["drafts_on_file"] == {"payment_run_reviews": 1}
    assert get(client, "/payment-runs/2026-12-01/reviews")["count"] == 1
    post(client, "/payment-runs/2026-12-01/reviews", {**body, "proposal": "release the run"}, 422)
    post(client, "/payment-runs/today/reviews", body, 404)


# ------------------------------------------------------------------ the whole payables system
def test_reset_puts_payables_back_and_leaves_the_rest(client, store):
    fresh = build_all(date.fromisoformat(TODAY))
    post(client, "/invoices/INV-7301/matches",
         {"rows": [{"line_or_check": "Tax", "what_the_records_show": "USD 550.80", "mark": "met"}],
          "proposal": "for the accounts payable officer, matched and ready to approve"})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"payables": ["ap_invoices"]}
    assert client.post("/admin/reset/payables", headers=H).json()["put_back"] == ["ap_invoices"] and store.data == fresh


def test_the_three_arrivals_rotate_their_templates(client, store):
    made = [client.post("/admin/simulate/vendor-invoice", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["INV-7370", "INV-7371", "INV-7372"]
    prop = lambda i: get(client, f"/invoices/{i}/match")["added_by_the_company"]["proposal_the_rules_give"]  # noqa: E731
    assert prop("INV-7370") == "for the accounts payable officer, matched and ready to approve"
    assert prop("INV-7371") == "back to the vendor for a corrected invoice" and prop("INV-7372") == "back to the vendor for a corrected invoice"
    assert get(client, "/purchase-orders/PO-7170")["vendor_id"] == "VEN-502"
    made = [client.post("/admin/simulate/bank-change-request", headers=H).json() for _ in range(2)]
    assert [m["item_id"] for m in made] == ["BCR-7470", "BCR-7471"]
    chk = lambda i: get(client, f"/bank-change-requests/{i}/check")["added_by_the_company"]["proposal_the_rules_give"]  # noqa: E731
    assert chk("BCR-7470") == "for the vendor master team lead, no signal found"
    assert chk("BCR-7471") == "back to the vendor master team for a callback to the number on file"
    made = [client.post("/admin/simulate/expense-claim", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["EXP-7570", "EXP-7571", "EXP-7572"]
    rev = lambda i: get(client, f"/expense-claims/{i}/review")["added_by_the_company"]["proposal_the_rules_give"]  # noqa: E731
    assert rev("EXP-7570") == "for the expenses team lead, within policy"
    assert rev("EXP-7571") == rev("EXP-7572") == "back to the claimant for receipts or corrections"
    for when in ("2026-12-01", "2026-12-03"):  # no arrival changes a run's answer
        assert get(client, f"/payment-run-review?run_date={when}")["added_by_the_company"]["run_total"] in (343650.0, 201962.0)
    client.post("/admin/reset/payables", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY)) and store.simulated == {}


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
    answers = [get(client, f"/invoices/{i}/match")["added_by_the_company"]["rule_measures"] for i in store.data["ap_invoices"]]
    answers += [get(client, f"/bank-change-requests/{i}/check")["added_by_the_company"]["rule_measures"]
                for i in store.data["ap_bank_change_requests"]]
    answers += [get(client, f"/expense-claims/{i}/review")["added_by_the_company"]["rule_measures"]
                for i in store.data["ap_expense_claims"]]
    answers += [get(client, f"/payment-run-review?run_date={r[3:]}")["added_by_the_company"]["rule_measures"]
                for r in store.data["ap_payment_runs"]]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text
            assert chr(0x2014) not in text, text
            for word in ("yesterday", "tomorrow", "days ago", "saturday", "sunday", "monday", "tuesday", "thursday", "tonight"):
                assert not re.search(rf"\b{word}\b", text.lower()), text


CASES = (["INV-7301", "INV-7302", "INV-7303", "INV-7304", "INV-7305", "INV-7306", "INV-7399", "INV-7311", "INV-7312",
          "INV-7313", "INV-7314", "INV-7315", "BCR-7401", "BCR-7402", "BCR-7403", "BCR-7404", "BCR-7405", "BCR-7499",
          "BCR-7411", "BCR-7412", "BCR-7413", "BCR-7414", "EXP-7501", "EXP-7502", "EXP-7503", "EXP-7504", "EXP-7505",
          "EXP-7599", "EXP-7513", "PR-2026-12-01", "PR-2026-12-03", "PR-2026-11-26", "PR-2026-11-24", "PR-2026-11-19",
          "INV-7370", "BCR-7470", "EXP-7570", "DN-55812", "CCL-8801"]
         + [f"AP-{n}" for n in range(1, 10)] + [f"VB-{n}" for n in range(1, 10)] + [f"EX-{n}" for n in range(1, 9)]
         + [f"RN-{n}" for n in range(1, 8)])


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = "\n".join((ROOT / "scenarios" / f"{n}.md").read_text(encoding="utf-8")
                     for n in ("payables", "payables-bank", "payables-expenses", "payables-runs"))
    assert text.startswith("## Payables (system: payables)")
    for cid in CASES:
        assert cid in text, cid
    for figure in ("USD 40.00", "USD 50.00", "USD 405.00", "USD 581.76", "USD 21.60", "USD 1,200.00", "USD 121.00",
                   "USD 10.60", "USD 1,940.00", "USD 36,400.00", "USD 343,650.00", "USD 256,350.00", "USD 201,962.00",
                   "USD 51,962.00", "USD 6,466.00", "USD 15,534.00", "USD 85,800.00", "USD 87,000.00", "7 Dec 2026", "| # |"):
        assert figure in text, figure
    assert "| payables | /payables |" in (ROOT / "scenarios" / "payables-readme.md").read_text(encoding="utf-8")


BLANKS = ("", "  ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\ufe0f", "\u034f", "-", "\u2013")
W = "what_the_records_show"
SAVES = [
    ("/invoices/INV-7301/matches", ("line_or_check", W), "matched", "for the accounts payable officer, matched and ready to approve"),
    ("/bank-change-requests/BCR-7401/checks", ("signal", W), "signal", "for the vendor master team lead, signals to weigh"),
    ("/expense-claims/EXP-7501/reviews", ("line_or_check", W), "met", "for the expenses team lead, within policy"),
    ("/payment-runs/2026-12-01/reviews", ("payment_or_check", "what_the_run_shows"), "clear", "for the finance controller, ready to release"),
    ("/payment-items/PYI-6311/duplicate-checks", ("check", W), "duplicate", "for the accounts payable officer, a duplicate first"),
    ("/tax-invoices/TXI-6601/checks", ("line", W), "correct", "for the accounts payable officer, the tax is right"),
]


def test_no_save_takes_a_needed_text_that_shows_nothing(client):
    for path, fields, mark, proposal in SAVES:
        body = {"rows": [{**{k: "words" for k in fields}, "mark": mark}], "proposal": proposal}
        for k in fields:
            for blank in BLANKS:
                post(client, path, {**body, "rows": [{**body["rows"][0], k: blank}]}, 422)
        saved = post(client, path, {**body, "drafted_by": "\u3164 "})["draft"]
        assert (saved["version"], saved["drafted_by"]) == (1, "agent"), path
        assert post(client, path, {**body, "drafted_by": "Halla Prothero"})["draft"]["drafted_by"] == "Halla Prothero"


def test_the_opening_of_each_page_counts_what_the_service_has(client):
    for system, operations, drafts, words in (
            ("payables", 30, 6, ("Thirty operations. Six agents read it", "six sets of rules")),
            ("receivables", 19, 4, ("Four agents read it", "Four saves are drafts", "the 31 rules"))):
        doc = client.get(f"/{system}/openapi.json").json()
        paths = doc["paths"]
        # the service's own description names each set of rules it holds, and each save says what it refuses
        rules = set(re.findall(r'"id":"([A-Z]{2})-\d', client.get(f"/{system}/rules", headers=H).text))
        assert rules
        assert all(f"{r}-1 to {r}-" in doc["info"]["description"] for r in rules), (system, rules)
        for op in (op for item in paths.values() for op in item.values() if op["x-effect"] == "draft"):
            assert "a text a row needs is blank or a hyphen" in op["description"], op["operationId"]
        held = [op for item in paths.values() for op in item.values()]
        assert (len(held), sum(op["x-effect"] == "draft" for op in held)) == (operations, drafts)
        page = (ROOT / "scenarios" / f"{system}.md").read_text(encoding="utf-8")
        assert all(w in page for w in words), system
