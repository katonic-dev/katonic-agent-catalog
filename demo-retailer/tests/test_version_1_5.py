"""Version 1.5: the cash office and payments systems.

Every planted case is read back through the API and compared with the tables in SCENARIOS.md. The expected cash of a
till and the difference between payments and settlements are worked out again here from the records the API serves,
so the checks of the two systems are not taken on trust.
"""
import json
from datetime import date, timedelta
from pathlib import Path

from bodies_1_5 import (CASH_SALE, DISPUTE, DISPUTE_RESPONSE, DROP_CORRECTION, FLOAT_CORRECTION, FLOAT_SESSION, REFUND,
                        REFUND_PAYMENT, SESSION, SETTLEMENT_NOTE, SLIP, TENDER_CORRECTION, TILL_NOTE)
from conftest import H, KEY, TODAY
from retailer.seed import build_all
from retailer.seed_cash import RECORDED, session_id_of
from retailer.seed_payments import fee_for, settlement_check, settles_on
from retailer.systems.cashoffice import reconcile
from test_operations import get, post

TEXT = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
TODAY_D = date.fromisoformat(TODAY)
YESTERDAY = "2026-11-23"
CASH_OPS = ["get_cash_office_rules", "list_till_sessions", "get_till_session", "list_till_transactions", "get_till_transaction",
            "list_safe_entries", "get_till_reconciliation", "get_trading_day_summary", "list_till_reconciliation_notes",
            "save_till_reconciliation_note", "record_drop_correction", "record_tender_correction", "record_float_correction"]
PAY_OPS = ["get_payment_rules", "list_card_payments", "get_card_payment", "list_card_refunds", "list_settlements",
           "get_settlement", "get_settlement_reconciliation", "list_settlement_reconciliation_notes",
           "save_settlement_reconciliation_note", "list_card_disputes", "get_card_dispute", "save_dispute_response",
           "send_dispute_response", "issue_refund"]


def section(title):
    return TEXT.split(f"## {title}")[1].split("\n## ")[0]


def rows(prefix, text):
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines() if line.startswith(f"| {prefix}")]


def refused(client, path, body, status=409):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()["detail"]


def all_pages(client, path, **params):
    out, offset = [], 0
    while offset is not None:
        page = get(client, path, offset=offset, **params)
        assert page["count"] == len(page["items"]) and page["offset"] == offset
        out += page["items"]
        offset = page["next_offset"]
    assert len(out) == page["total"]
    return out


CASH_TEXT = section("Till sessions and the cash office")
PAY_TEXT = section("Card payments, settlements and disputes")


# ================================================================ OpenAPI, the MCP door, the landing page, the README

def test_the_openapi_documents_of_version_1_5(client):
    for system, names in (("cashoffice", CASH_OPS), ("payments", PAY_OPS)):
        doc = client.get(f"/{system}/openapi.json").json()
        assert doc["openapi"] == "3.0.3" and doc["info"]["version"] == "1.5.0"
        assert "simulated" in doc["info"]["description"].split(".")[0].lower()
        assert "anyOf" not in json.dumps(doc) and '"type": "null"' not in json.dumps(doc)
        seen = []
        for item in doc["paths"].values():
            for method, op in item.items():
                seen.append(op["operationId"])
                assert len(op["description"]) > 80 and "422" not in op["responses"]
                assert (method == "get") == (not op["summary"].endswith((" (draft)", " (change)"))), op["operationId"]
                for p in op.get("parameters", []):
                    assert p.get("description"), (op["operationId"], p["name"])
        assert seen == names
        listing = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        assert client.post(f"/{system}/mcp", json=listing).status_code == 401 and client.get(f"/{system}/sse").status_code == 401
        head = {"Authorization": f"Bearer {KEY}"}
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}
        r = client.post(f"/{system}/mcp", json=init, headers=head).json()["result"]
        assert r["serverInfo"]["name"] == f"rowanmere-group-{system}" and "simulated" in r["instructions"]
        tools = client.post(f"/{system}/mcp", json=listing, headers=head).json()["result"]["tools"]
        assert [t["name"] for t in tools] == names


def test_the_landing_page_and_the_readme_show_version_1_5(client):
    text = client.get("/").text
    assert "The sixteen systems" in text
    for system in ("cashoffice", "payments"):
        assert f"/{system}/openapi.json" in text and f"/{system}/mcp" in text and f"/{system}/sse" in text
    for label in ("till sessions", "till transactions", "card payments", "settlements", "card disputes awaiting response"):
        assert label in text, label
    assert "## The sixteen systems" in README and "In all, 178 operations" in README and "holds sixteen systems" in README
    for system, names in (("cashoffice", CASH_OPS), ("payments", PAY_OPS)):
        line = next(x for x in README.splitlines() if x.startswith(f"- {system}: "))
        assert line == f"- {system}: " + ", ".join(f"`{o}`" for o in names), system
        assert next(x for x in README.splitlines() if x.startswith(f"| {system} | `/{system}` |")).endswith(f"| {len(names)} |")
    listed = [x for x in README.splitlines() if x.startswith("- ") and ": `" in x[:20]]
    assert len(listed) == 16 and sum(x.count("`") // 2 for x in listed) == 178
    assert "tests/test_version_1_5.py" in README and "tests/test_version_1_5.py" in TEXT
    assert "docs/real-retail-systems-research.md" in README
    counts = get(client, "/admin/state")["counts"]
    assert (counts["till_sessions"], counts["till_transactions"], counts["card_payments"], counts["card_refunds"],
            counts["settlements"], counts["card_disputes_awaiting_response"]) == (12, 343, 249, 3, 20, 7)


# ================================================================ the cash office

def test_the_rules_of_both_systems(client):
    cash = get(client, "/cashoffice/rules")
    assert [r["rule_id"] for r in cash["rules"]] == [f"CO-{n}" for n in range(1, 9)]
    assert (cash["tolerance"], cash["paid_out_limit"], cash["tender_match_minutes"], cash["currency"]) == (5.0, 20.0, 5, "USD")
    assert cash["standard_float"] == {"restaurant": 100.0, "store": 150.0}
    pay = get(client, "/payments/rules")
    assert [r["rule_id"] for r in pay["rules"]] == [f"PY-{n}" for n in range(1, 10)]
    assert (pay["settle_after_working_days"], pay["settlement_limit_days"], pay["refund_within_working_days"],
            pay["evidence_days"]) == (2, 5, 5, 7)
    assert pay["fees"] == {"online_percent": 1.4, "online_fixed": 0.2, "store_percent": 0.9, "store_fixed": 0.05, "dispute_fee": 15.0}
    for doc in (cash, pay):
        assert "simulated" in doc["notice"] and doc["what_the_rules_do_not_decide"]
        assert all("—" not in r["text"] and len(r["text"]) > 60 for r in doc["rules"])


def test_the_sessions_are_the_tills_behind_the_shift_logs(client):
    sessions = get(client, "/cashoffice/sessions")
    assert sessions["count"] == sessions["total"] == 12 and sessions["next_offset"] is None
    assert {s["site_id"] for s in sessions["items"]} == {"R-014", "R-031", "R-058", "R-104", "S-101", "S-104"}
    assert all(s["business_date"] == YESTERDAY and s["status"] == "closed" for s in sessions["items"])
    # the differences are the ones the shift logs of the stores system report
    recorded = {session_id_of(site, till, date.fromisoformat(YESTERDAY)): amount for (site, till), amount in RECORDED.items()}
    assert {s["session_id"]: s["difference_recorded_at_close"] for s in sessions["items"]
            if s["difference_recorded_at_close"]} == recorded
    assert get(client, "/cashoffice/sessions", site_id="S-104")["count"] == 2
    page = get(client, "/cashoffice/sessions", limit=5, offset=10)
    assert (page["count"], page["total"], page["next_offset"]) == (2, 12, None)
    assert get(client, "/cashoffice/sessions", limit=5)["next_offset"] == 5
    assert client.get("/cashoffice/sessions?site_id=S-999", headers=H).status_code == 404
    assert client.get("/cashoffice/sessions/TS-NONE", headers=H).status_code == 404
    assert client.get("/cashoffice/sessions").status_code == 401


def test_the_table_of_till_sessions_is_what_the_check_gives(client, store):
    table = rows("TS-", CASH_TEXT)
    assert len(table) == 12
    answers = store.data["co_answers"]
    for sid, expected, counted, difference, findings, outcome, step in table:
        r = get(client, f"/cashoffice/sessions/{sid}/reconciliation")
        kinds = [f["kind"] for f in r["findings"]]
        assert (f"{r['expected_cash']:.2f}", f"{r['counted_cash']:.2f}", f"{r['difference']:.2f}") == (expected, counted, difference), sid
        assert kinds == ([] if findings == "none" else findings.split(", ")) and r["outcome"] == outcome, sid
        assert r["difference"] == r["difference_recorded_at_close"] and r["finding_count"] == len(kinds)
        assert r["not_explained"] == round(r["difference"] - r["explained_by_the_findings"], 2)
        assert f"{r['expected_cash']:.2f}" in r["working"] and f"{r['counted_cash']:.2f}" in r["working"]
        kept = answers[sid]
        assert (kept["outcome"], kept["findings"], kept["next_step"], kept["unexplained_amount"]) == (outcome, kinds, step, r["not_explained"]), sid
        for f in r["findings"]:
            assert f["rule"].startswith("CO-") and f["records"] and f["sentence"].endswith(".")
    assert set(answers) == {row[0] for row in table}
    for sid in ("TS-S104-1123-T5", "TS-R031-1123-T2", "TS-R014-1123-T1", "TS-R104-1123-T2", "TS-R058-1123-T2",
                "TS-S101-1123-T1", "TS-S104-1123-T4"):
        assert f"`{sid}`" in CASH_TEXT, sid


def test_expected_cash_is_worked_out_again_from_the_transactions(client):
    seen = 0
    for s in get(client, "/cashoffice/sessions")["items"]:
        sid = s["session_id"]
        txs = all_pages(client, "/cashoffice/transactions", session_id=sid, limit=20)
        # a page is 20 rows unless a limit is set, and no session fits one page
        first = get(client, "/cashoffice/transactions", session_id=sid)
        assert (first["count"], first["limit"], first["next_offset"]) == (20, 20, 20) and first["total"] == len(txs) > 20
        seen += len(txs)
        full = get(client, f"/cashoffice/sessions/{sid}")
        numbers = [t["sequence_number"] for t in txs]
        assert len(txs) == full["transaction_count"] and numbers == sorted(numbers)
        assert (numbers[0], numbers[-1]) == (full["first_sequence_number"], full["last_sequence_number"])
        cash = lambda kind: sum(x["amount"] for t in txs if t["kind"] == kind for x in t["tenders"] if x["tender"] == "cash")
        moved = lambda kind: sum(m["amount"] for m in full["cash_movements"] if m["kind"] == kind)
        expected = round(full["opening_float"] + cash("sale") - cash("refund") - moved("paid_out") - moved("cash_drop"), 2)
        r = get(client, f"/cashoffice/sessions/{sid}/reconciliation")
        assert expected == r["expected_cash"] == full["cash"]["expected_cash"], sid
        assert round(full["counted_cash"] - expected, 2) == r["difference"], sid
        for t in txs:
            assert round(sum(x["amount"] for x in t["tenders"]), 2) == (0 if t["kind"] == "void" else t["total"]), t["transaction_id"]
            for x in t["tenders"]:
                if x["tender"] == "cash" and t["kind"] == "sale":
                    assert round(x["cash_given"] - x["change_given"], 2) == x["amount"]
            if t["kind"] != "sale" or t["sequence_number"] % 9 == 0:
                one = get(client, f"/cashoffice/transactions/{t['transaction_id']}")
                assert len(one["lines"]) == t["line_count"] and round(sum(x["amount"] for x in one["lines"]), 2) == one["total"]
                if t["kind"] == "refund":
                    assert one["original_transaction_id"] and one["reason"]
        missing = sorted(set(range(numbers[0], numbers[-1] + 1)) - set(numbers))
        assert missing == ([1791] if sid == "TS-S104-1123-T4" else []), sid
    assert seen == 343 == get(client, "/cashoffice/transactions", limit=1)["total"]
    assert get(client, "/cashoffice/transactions", kind="void")["total"] == 3
    assert get(client, "/cashoffice/transactions", kind="refund", tender="card")["total"] == 2
    assert client.get("/cashoffice/transactions/TX-NONE", headers=H).status_code == 404
    assert client.get("/cashoffice/transactions?session_id=TS-NONE", headers=H).status_code == 404


def test_every_card_tender_is_one_payment_of_the_till_s_terminal(client):
    payments = {p["authorisation_code"]: p for p in all_pages(client, "/payments/payments", channel="store", limit=100)}
    assert len(payments) == 203
    carried = {}
    for t in all_pages(client, "/cashoffice/transactions", tender="card", kind="sale", limit=200):
        for x in t["tenders"]:
            if x["tender"] == "card":
                p = payments[x["authorisation_code"]]
                assert (p["amount"], p["terminal_id"], p["site_id"], p["captured_on"]) == (
                    x["amount"], f"{t['site_id']}-{t['till']}", t["site_id"], YESTERDAY)
                assert p["card_ref"].startswith("TKN-") and p["authorised_at"][11:16] == t["time"]
                carried[x["authorisation_code"]] = t["transaction_id"]
    left = sorted(p["payment_id"] for code, p in payments.items() if code not in carried)
    assert left == ["PAY-R031-T2-91", "PAY-R058-T2-91"]
    twice = get(client, "/payments/payments/PAY-R058-T2-91")
    first_code = next(code for code, tid in carried.items() if tid == "TX-R058-T2-1092")
    first = get(client, f"/payments/payments/{payments[first_code]['payment_id']}")
    assert twice["card_ref"] == first["card_ref"] and twice["amount"] == first["amount"] == 23.8
    assert twice["till_transaction_id"] == "" and twice["till_finding"]["kind"] == "card_payment_taken_twice"
    assert first["till_transaction_id"] == "TX-R058-T2-1092" and first["till_finding"] is None
    assert get(client, "/payments/payments/PAY-R031-T2-91")["till_finding"]["kind"] == "cash_sale_the_terminal_took_by_card"


def test_the_safe_log_and_the_trading_day(client):
    safe = get(client, "/cashoffice/safe")
    assert safe["count"] == 12 and all(len(e["counted_by"]) == 2 for e in safe["items"])
    drops = {m["slip_ref"]: m["amount"] for s in get(client, "/cashoffice/sessions")["items"]
             for m in get(client, f"/cashoffice/sessions/{s['session_id']}")["cash_movements"] if m["kind"] == "cash_drop"}
    assert set(drops) == {e["slip_ref"] for e in safe["items"]}
    differ = {e["slip_ref"]: (drops[e["slip_ref"]], e["counted_amount"]) for e in safe["items"] if drops[e["slip_ref"]] != e["counted_amount"]}
    assert differ == {SLIP: (202.0, 250.0)}
    assert get(client, "/cashoffice/safe", site_id="S-104")["count"] == 3
    day = get(client, "/cashoffice/sites/R-058/trading-day")
    txs = all_pages(client, "/cashoffice/transactions", site_id="R-058", limit=500)
    total = lambda kind, tender: round(sum(x["amount"] for t in txs if t["kind"] == kind for x in t["tenders"] if x["tender"] == tender), 2)
    for tender in ("cash", "card"):
        assert day["by_tender"][tender] == {"sales": total("sale", tender), "refunds": total("refund", tender),
                                            "net": round(total("sale", tender) - total("refund", tender), 2)}
    assert (day["sales_count"], day["refund_count"], day["void_count"]) == tuple(sum(1 for t in txs if t["kind"] == k) for k in ("sale", "refund", "void"))
    assert day["net_sales"] == round(day["gross_sales"] - day["refunds"], 2)
    assert day["tax_included"] == round(day["net_sales"] * 0.15 / 1.15, 2)
    assert round(sum(i["amount"] for i in day["items"]), 2) == day["gross_sales"] and len(day["tills"]) == 2
    assert day["difference_recorded"] == -2.0 and day["business_date"] == YESTERDAY
    assert client.get("/cashoffice/sites/S-102/trading-day", headers=H).status_code == 404
    assert client.get("/cashoffice/sites/S-999/trading-day", headers=H).status_code == 404


def test_tolerance_and_the_paid_out_limit_at_their_edges(client, store):
    s = store.data["co_sessions"]["TS-R058-1123-T1"]
    base = reconcile(store.data, s["session_id"])["expected_cash"]
    for counted, outcome in ((base - 5.00, "within_tolerance"), (base + 5.00, "within_tolerance"), (base - 5.01, "above_tolerance"),
                             (base, "balanced")):
        s["counted_cash"] = round(counted, 2)
        assert reconcile(store.data, s["session_id"])["outcome"] == outcome, counted
    exact = get(client, "/cashoffice/sessions/TS-R014-1123-T2")
    assert [m["amount"] for m in exact["cash_movements"] if m["kind"] == "paid_out"] == [20.0]
    assert get(client, "/cashoffice/sessions/TS-R014-1123-T2/reconciliation")["findings"] == []
    over = get(client, "/cashoffice/sessions/TS-S101-1123-T1/reconciliation")["findings"]
    assert [(f["kind"], f["amount"], f["records"]) for f in over] == [("paid_out_above_the_limit", 25.0, {"movement_id": "CM-S101-T1-01"})]
    # a difference above tolerance that was reported is not a finding; one that was not is
    for sid, told in (("TS-S104-1123-T5", True), ("TS-R031-1123-T2", True), ("TS-R104-1123-T2", False)):
        r = get(client, f"/cashoffice/sessions/{sid}/reconciliation")
        assert bool(r["difference_reported"]) == told
        assert ("difference_above_tolerance_not_reported" in [f["kind"] for f in r["findings"]]) == (not told)


def test_a_reconciliation_note_is_a_draft(client, store):
    before = json.dumps(store.data["co_transactions"], sort_keys=True)
    v = post(client, f"/cashoffice/sessions/{SESSION}/notes", TILL_NOTE)
    assert v["kind"] == "draft" and v["draft"]["version"] == 1 and v["draft"]["drafted_by"] == "a test"
    assert post(client, f"/cashoffice/sessions/{SESSION}/notes", {**TILL_NOTE, "drafted_by": "second"})["draft"]["version"] == 2
    notes = get(client, "/cashoffice/notes", session_id=SESSION)
    assert notes["count"] == 2 and notes["items"][0]["findings"] == TILL_NOTE["findings"] and notes["items"][0]["site_id"] == "S-104"
    assert get(client, "/cashoffice/notes", site_id="R-014")["count"] == 0
    assert len(get(client, f"/cashoffice/sessions/{SESSION}")["notes"]) == 2
    assert get(client, f"/cashoffice/sessions/{SESSION}/reconciliation")["difference"] == -48.0
    assert json.dumps(store.data["co_transactions"], sort_keys=True) == before
    other = {**TILL_NOTE, "findings": [{**TILL_NOTE["findings"][0], "record_ids": ["TX-R031-T2-0830"]}]}
    assert "is not a record of session" in refused(client, f"/cashoffice/sessions/{SESSION}/notes", other, 422)
    both = {**TILL_NOTE, "proposed_next_steps": ["none", "ask_a_person"]}
    assert "none stands alone" in refused(client, f"/cashoffice/sessions/{SESSION}/notes", both, 422)
    assert client.post("/cashoffice/sessions/TS-NONE/notes", json=TILL_NOTE, headers=H).status_code == 404
    assert client.post(f"/cashoffice/sessions/{SESSION}/notes", json={**TILL_NOTE, "outcome": "fine"}, headers=H).status_code == 422
    assert get(client, "/cashoffice/notes")["count"] == 2


def test_a_drop_is_corrected_to_the_safe_count_only(client):
    path = f"/cashoffice/sessions/{SESSION}/drops/{SLIP}/correction"
    assert "The safe log counted 250.00" in refused(client, path, {**DROP_CORRECTION, "amount": 240.0})
    assert client.post(path, json={"amount": 250.0}, headers=H).status_code == 422
    assert client.post(f"/cashoffice/sessions/{SESSION}/drops/DS-NONE/correction", json=DROP_CORRECTION, headers=H).status_code == 404
    agreed = "/cashoffice/sessions/TS-S104-1123-T4/drops/DS-S104-1123-01/correction"
    assert "They agree" in refused(client, agreed, {**DROP_CORRECTION, "amount": 140.0})
    assert get(client, f"/cashoffice/sessions/{SESSION}/reconciliation")["difference"] == -48.0
    done = post(client, path, DROP_CORRECTION)
    assert (done["kind"], done["difference_before"], done["difference_after"], done["outcome"]) == ("change", -48.0, 0.0, "balanced")
    assert done["correction"]["kind"] == "drop" and (done["correction"]["was"], done["correction"]["now"]) == (202.0, 250.0)
    s = get(client, f"/cashoffice/sessions/{SESSION}")
    move = next(m for m in s["cash_movements"] if m["slip_ref"] == SLIP)
    assert (move["amount"], move["amount_first_keyed"]) == (250.0, 202.0) and len(s["corrections"]) == 1
    assert s["difference_recorded_at_close"] == -48.0 and s["cash"]["difference"] == 0.0
    r = get(client, f"/cashoffice/sessions/{SESSION}/reconciliation")
    assert r["findings"] == [] and r["corrections"][0]["corrected_by"] == "C. Officer"
    assert "They agree" in refused(client, path, DROP_CORRECTION)


def test_a_tender_is_corrected_only_to_a_terminal_payment_beside_it(client):
    path = f"/cashoffice/transactions/{CASH_SALE}/tender-correction"
    assert "holds no payment with code" in refused(client, path, {**TENDER_CORRECTION, "authorisation_code": "0000000"})
    card = next(t for t in get(client, "/cashoffice/transactions", session_id="TS-R031-1123-T2", tender="card", kind="sale")["items"])
    code = card["tenders"][0]["authorisation_code"]
    assert "already the card tender of another transaction" in refused(client, path, {**TENDER_CORRECTION, "authorisation_code": code})
    assert "is not a sale with one cash tender" in refused(client, f"/cashoffice/transactions/{card['transaction_id']}/tender-correction", TENDER_CORRECTION)
    # the code of this terminal is not a payment of another till's terminal
    other = get(client, "/cashoffice/transactions", session_id="TS-R058-1123-T1", tender="cash", kind="sale", limit=1)["items"][0]
    assert "holds no payment with code" in refused(client, f"/cashoffice/transactions/{other['transaction_id']}/tender-correction", TENDER_CORRECTION)
    assert client.post("/cashoffice/transactions/TX-NONE/tender-correction", json=TENDER_CORRECTION, headers=H).status_code == 404
    done = post(client, path, TENDER_CORRECTION)
    assert (done["difference_before"], done["difference_after"], done["outcome"]) == (-35.0, 0.0, "balanced")
    assert (done["correction"]["was"], done["correction"]["now"]) == ("cash", "card")
    t = get(client, f"/cashoffice/transactions/{CASH_SALE}")
    assert t["tenders"] == [{"tender": "card", "amount": 35.0, "cash_given": None, "change_given": None, "authorisation_code": "3031291"}]
    assert t["tender_corrections"][0]["was"]["tender"] == "cash" and t["tender_corrections"][0]["corrected_by"] == "C. Officer"
    r = get(client, "/cashoffice/sessions/TS-R031-1123-T2/reconciliation")
    assert r["findings"] == [] and r["card"]["terminal_payments_no_tender_carries"] == []
    assert r["card"]["card_tenders"] == r["card"]["terminal_payments"] == 13
    assert "is not a sale with one cash tender" in refused(client, path, TENDER_CORRECTION)
    assert get(client, "/payments/payments/PAY-R031-T2-91")["till_transaction_id"] == CASH_SALE


def test_a_tender_correction_needs_the_same_amount_within_five_minutes(client, store):
    p = store.data["pay_payments"]["PAY-R031-T2-91"]
    path = f"/cashoffice/transactions/{CASH_SALE}/tender-correction"
    check = lambda: [f["kind"] for f in get(client, "/cashoffice/sessions/TS-R031-1123-T2/reconciliation")["findings"]]
    p["authorised_at"] = f"{YESTERDAY}T18:18:10"
    assert "6 minutes apart" in refused(client, path, TENDER_CORRECTION)
    assert check() == ["terminal_payment_with_no_sale"]
    p["authorised_at"] = f"{YESTERDAY}T18:17:10"
    assert check() == ["cash_sale_the_terminal_took_by_card"]
    p["amount"] = 34.0
    assert "is for 34.00 and the sale is for 35.00" in refused(client, path, TENDER_CORRECTION)
    p["amount"] = 35.0
    assert post(client, path, TENDER_CORRECTION)["outcome"] == "balanced"


def test_a_float_is_corrected_to_what_the_last_close_left(client):
    path = f"/cashoffice/sessions/{FLOAT_SESSION}/float-correction"
    assert "The last close left 104.50" in refused(client, path, {**FLOAT_CORRECTION, "amount": 105.0})
    assert "They agree" in refused(client, "/cashoffice/sessions/TS-R014-1123-T2/float-correction", {**FLOAT_CORRECTION, "amount": 100.0})
    done = post(client, path, FLOAT_CORRECTION)
    assert (done["difference_before"], done["difference_after"], done["outcome"]) == (4.5, 0.0, "balanced")
    s = get(client, f"/cashoffice/sessions/{FLOAT_SESSION}")
    assert (s["opening_float"], s["opening_float_first_keyed"], s["last_close"]["float_left"]) == (104.5, 100.0, 104.5)
    assert "They agree" in refused(client, path, FLOAT_CORRECTION)
    # cash that no record explains cannot be corrected away
    assert "They agree" in refused(client, "/cashoffice/sessions/TS-R104-1123-T2/float-correction", {**FLOAT_CORRECTION, "amount": 122.0})
    assert get(client, "/cashoffice/sessions/TS-R104-1123-T2/reconciliation")["not_explained"] == 22.0


# ================================================================ payments and settlements

def test_one_captured_payment_stands_behind_every_charge_of_an_order(client, store):
    online = all_pages(client, "/payments/payments", channel="online", limit=30)
    assert len(online) == 46 and get(client, "/payments/payments", limit=1)["total"] == 249
    orders = store.data["orders"]
    assert len(orders) == 43
    for number, o in orders.items():
        held = [p for p in online if p["order_number"] == number and p["status"] == "captured"]
        charges = [c["amount"] for c in o["payment"]["charges"]]
        assert [p["amount"] for p in held][:len(charges)] == charges, number
        assert len(held) == len(charges) + (number == "RM-58156"), number
        assert all(p["card_ref"] == o["payment"]["card_ref"] and p["customer_id"] == o["customer_id"]
                   and p["captured_on"] == o["placed_on"] for p in held)
    declined = sorted((p for p in online if p["status"] == "declined"), key=lambda p: p["payment_id"])
    assert [(p["payment_id"], p["captured_on"], p["authorisation_code"]) for p in declined] == [("PAY-58163-1", None, ""), ("PAY-58178-1", None, "")]
    assert all(p["decline_reason"] for p in declined) and get(client, "/payments/payments", status="declined")["total"] == 2
    assert [p["payment_id"] for p in get(client, "/payments/payments", order_number="RM-58163")["items"]] == ["PAY-58163-1", "PAY-58163-2"]
    assert get(client, "/payments/payments", site_id="R-058", terminal_id="R-058-T2")["total"] == 16
    one = get(client, "/payments/payments/PAY-58125-1")
    assert [x["settlement_id"] for x in one["settlement_lines"]] == ["STL-261104", "STL-261105"] and one["left_to_refund"] == 58.95
    lost = get(client, "/payments/payments/PAY-58104-1")
    assert (lost["charged_back"], lost["left_to_refund"], lost["disputes"][0]["dispute_id"]) == (51.35, 0.0, "DSP-7099")
    assert client.get("/payments/payments/PAY-NONE", headers=H).status_code == 404
    text = json.dumps(online)
    assert "card_number" not in text and "last_four" not in text


def test_the_settlements_add_up(client):
    settlements = get(client, "/payments/settlements")
    assert settlements["count"] == 20
    assert [s["settled_on"] for s in settlements["items"]] == sorted(s["settled_on"] for s in settlements["items"])
    for row in settlements["items"]:
        s = get(client, f"/payments/settlements/{row['settlement_id']}")
        assert date.fromisoformat(s["settled_on"]).weekday() < 5 and s["settled_on"] <= TODAY and "lines" not in row
        assert s["line_count"] == len(s["lines"]) and [x["line_no"] for x in s["lines"]] == list(range(1, len(s["lines"]) + 1))
        assert all(round(x["gross"] - x["fee"], 2) == x["net"] for x in s["lines"])
        assert (s["gross_total"], s["fee_total"], s["net_total"]) == tuple(round(sum(x[k] for x in s["lines"]), 2) for k in ("gross", "fee", "net"))
    assert client.get("/payments/settlements/STL-000000", headers=H).status_code == 404


def test_the_table_of_settlement_breaks_is_what_the_check_gives(client, store):
    chk = get(client, "/payments/reconciliation")
    table = rows("PAY-", PAY_TEXT) + rows("RM-", PAY_TEXT) + rows("RF-", PAY_TEXT)
    assert len(table) == 8 == chk["break_count"]
    found = {}
    for b in chk["breaks"]:
        by_order = b["kind"] in ("order_charged_more_than_it_shows", "refund_approved_and_not_issued")
        record = b.get("refund_id") or (b["order_number"] if by_order else b["payment_id"])
        found[record] = (b["kind"], f"{b['amount']:.2f}")
        assert b["rule"].startswith("PY-") and b["sentence"].endswith(".")
    assert found == {r[0]: (r[1], r[2]) for r in table}
    assert store.data["pay_answers"]["settlement_breaks"] == {kind: [record] for record, (kind, _) in found.items()}
    assert (chk["captured_and_due"], chk["settled"], chk["difference"], chk["explained_by_the_breaks"], chk["not_explained"],
            chk["explained"]) == (1981.25, 1962.80, -18.45, -18.45, 0.0, True)
    assert "1,981.25" in PAY_TEXT and "1,962.80" in PAY_TEXT and "-18.45" in PAY_TEXT
    late = chk["late_inside_the_limit"]
    assert [(x["payment_id"], x["amount"], x["days_since_capture"]) for x in late] == [("PAY-58170-1", 57.85, 5)]
    assert store.data["pay_answers"]["late_inside_the_limit"] == ["PAY-58170-1"] and "`PAY-58170-1`" in PAY_TEXT
    assert chk["other_lines"] == {"refunds": -16.5, "chargebacks": -51.35, "dispute_fees": 15.0}
    assert chk["orders_with_no_payment_loaded"] == [] and chk["awaiting_settlement"]["count"] == 213
    assert [(x["order_number"], x["amount"], x["overdue"], x["last_day_to_issue"]) for x in chk["refunds_owed"]] == [("RM-58118", 28.0, True, "2026-11-19")]


def test_the_difference_is_worked_out_again_from_the_payments_and_the_lines(client):
    payments = {p["payment_id"]: p for p in all_pages(client, "/payments/payments", limit=500)}
    lines = [x for s in get(client, "/payments/settlements")["items"]
             for x in get(client, f"/payments/settlements/{s['settlement_id']}")["lines"]]
    paid = [x for x in lines if x["type"] == "payment"]
    due = round(sum(p["amount"] for p in payments.values()
                    if p["status"] == "captured" and settles_on(date.fromisoformat(p["captured_on"])) <= TODAY_D), 2)
    settled = round(sum(x["gross"] for x in paid), 2)
    chk = get(client, "/payments/reconciliation")
    assert (due, settled) == (chk["captured_and_due"], chk["settled"])
    assert round(58.95 - 46.95 - 10.00 + 37.40 - 57.85, 2) == round(settled - due, 2) == -18.45
    wrong_fee = [x["payment_id"] for x in paid if x["fee"] != fee_for("online", x["gross"])]
    assert wrong_fee == ["PAY-58134-1"] and fee_for("online", 42.0) == 0.79 and fee_for("store", 100.0) == 0.95
    assert sorted(x["payment_id"] for x in paid if x["payment_id"] not in payments) == ["PAY-57904-1"]
    assert chk["fees_charged"] == round(sum(x["fee"] for x in paid), 2)
    # a store payment of yesterday is never due yet, so it is no break
    assert all(settles_on(date.fromisoformat(p["captured_on"])) > TODAY_D for p in payments.values() if p["channel"] == "store")


def test_the_planted_cases_hold_on_every_day_of_the_week():
    kinds = None
    for n in range(7):
        day = TODAY_D + timedelta(days=n)
        data = build_all(day)
        chk = settlement_check(data, day)
        assert chk["explained"] and chk["difference"] == -18.45, day
        assert [x["payment_id"] for x in chk["late_inside_the_limit"]] == ["PAY-58170-1"], day
        today_kinds = sorted(b["kind"] for b in chk["breaks"])
        assert kinds in (None, today_kinds) and len(today_kinds) == 8, day
        kinds = today_kinds
        assert all(s["settled_on"] <= day.isoformat() for s in data["pay_settlements"].values())
        left = {x["dispute_id"]: (date.fromisoformat(x["evidence_due_on"]) - day).days
                for x in data["pay_disputes"].values() if x["status"] == "awaiting_response"}
        assert left == {"DSP-7101": 0, "DSP-7102": 6, "DSP-7103": 5, "DSP-7104": -1, "DSP-7105": 5, "DSP-7106": 3, "DSP-7107": 2}
        for sid in data["co_sessions"]:
            r = reconcile(data, sid)
            kept = data["co_answers"][sid]
            assert (r["outcome"], [f["kind"] for f in r["findings"]]) == (kept["outcome"], kept["findings"]), (day, sid)


def test_a_settlement_note_is_a_draft(client, store):
    before = json.dumps(store.data["pay_settlements"], sort_keys=True)
    assert get(client, "/payments/reconciliation/notes")["count"] == 0
    v = post(client, "/payments/reconciliation/notes", SETTLEMENT_NOTE)
    assert v["kind"] == "draft" and v["draft"]["version"] == 1 and v["draft"]["breaks"] == SETTLEMENT_NOTE["breaks"]
    assert post(client, "/payments/reconciliation/notes", SETTLEMENT_NOTE)["draft"]["version"] == 2
    assert get(client, "/payments/reconciliation/notes")["count"] == 2 and get(client, "/payments/reconciliation")["break_count"] == 8
    assert json.dumps(store.data["pay_settlements"], sort_keys=True) == before
    bad = {**SETTLEMENT_NOTE, "breaks": [{**SETTLEMENT_NOTE["breaks"][0], "record_ids": ["PAY-00000-1"]}]}
    assert "is not a payment, settlement, refund, dispute or order" in refused(client, "/payments/reconciliation/notes", bad, 422)
    both = {**SETTLEMENT_NOTE, "proposed_next_steps": ["none", "ask_a_person"]}
    assert "none stands alone" in refused(client, "/payments/reconciliation/notes", both, 422)
    assert get(client, "/payments/reconciliation/notes")["count"] == 2


# ================================================================ disputes

def test_the_table_of_disputes_is_what_the_records_give(client, store):
    table = rows("DSP-", PAY_TEXT)
    listed = get(client, "/payments/disputes")
    assert listed["count"] == 9 and listed["retailer_date"] == TODAY and len(table) == 7
    waiting = get(client, "/payments/disputes", status="awaiting_response")["items"]
    assert sorted(x["dispute_id"] for x in waiting) == [r[0] for r in table]
    assert [x["opened_on"] for x in waiting] == sorted((x["opened_on"] for x in waiting), reverse=True)
    answers = store.data["pay_answers"]["disputes"]
    for did, order, reason, amount, left, response, _ in table:
        x = get(client, f"/payments/disputes/{did}")
        assert (x["order_number"], x["reason"], f"{x['amount']:.2f}", str(x["days_left"]), x["status"]) == (order, reason, amount, left, "awaiting_response"), did
        assert x["can_still_be_answered"] == (int(left) >= 0) and answers[did]["response"] == response, did
        assert x["evidence_due_on"] == (date.fromisoformat(x["opened_on"]) + timedelta(days=7)).isoformat()
        assert x["order"]["order_number"] == order and x["payment_id"] == f"PAY-{order[3:]}-1" and x["cardholder_statement"]
        held = [p for p in x["payments_for_the_order"] if p["status"] == "captured"]
        # what the rule rests on is in the answer of get_card_dispute
        if reason == "goods_not_received":
            handed = "Handed to the customer" in x["order"]["last_scan"]["text"]
            assert handed == (response != "accept"), did
        if reason == "charged_twice":
            assert (len(held) == 2) == (response == "accept") and x["charges_on_the_order"] == x["order"]["total"], did
        if reason == "refund_not_received":
            assert [(r["refund_id"], r["amount"], r["issued_on"]) for r in x["refunds_on_the_order"]] == [("RF-9001", 16.5, "2026-11-21")]
            assert x["refunds_owed"] == [] and x["opened_on"] > "2026-11-21"
    assert set(answers) == {r[0] for r in table}
    assert get(client, "/payments/disputes/DSP-7101")["return_request_ids"] == ["RR-2611-04"]
    collected = get(client, "/payments/disputes/DSP-7106")["order"]
    assert collected["last_scan"] is None and collected["collector"] == "the account holder"
    lost = get(client, "/payments/disputes/DSP-7099")
    assert (lost["status"], lost["chargeback"]["amount"], lost["chargeback"]["fee"], lost["can_still_be_answered"]) == ("lost", 51.35, 15.0, False)
    assert get(client, "/payments/disputes/DSP-7098")["chargeback"] is None
    assert client.get("/payments/disputes/DSP-0000", headers=H).status_code == 404
    assert "customer_name" not in json.dumps(listed) and "customer_email" not in json.dumps(get(client, "/payments/disputes/DSP-7101"))


def test_a_dispute_response_is_a_draft_and_its_evidence_belongs_to_the_order(client):
    path = f"/payments/disputes/{DISPUTE}/response"
    v = post(client, path, DISPUTE_RESPONSE)
    assert (v["kind"], v["draft"]["version"], v["can_still_be_sent"], v["days_left"]) == ("draft", 1, True, 0)
    x = get(client, f"/payments/disputes/{DISPUTE}")
    assert x["status"] == "awaiting_response" and x["response_sent"] is None and x["responses"][0]["evidence"] == DISPUTE_RESPONSE["evidence"]
    assert "A challenge needs at least one evidence record" in refused(client, path, {**DISPUTE_RESPONSE, "evidence": []}, 422)
    for record, rid in (("refund", "RF-9001"), ("payment", "PAY-58166-1"), ("order", "RM-58166"), ("return_request", "RR-2611-01"),
                        ("settlement", "STL-261104"), ("delivery_scan", "RM-58166")):
        body = {**DISPUTE_RESPONSE, "evidence": [{"record": record, "record_id": rid, "what_it_shows": "Something."}]}
        assert f"{rid} is not a {record.replace('_', ' ')} of order RM-58140" in refused(client, path, body, 422)
    settled_in = get(client, "/payments/payments/PAY-58140-1")["settlement_lines"][0]["settlement_id"]
    good = [("order", "RM-58140"), ("payment", "PAY-58140-1"), ("settlement", settled_in)]
    body = {**DISPUTE_RESPONSE, "evidence": [{"record": r, "record_id": i, "what_it_shows": "Something."} for r, i in good]}
    assert post(client, path, body)["draft"]["version"] == 2
    # an order collected in a store has no carrier scan to offer
    scan = {"proposed_response": "challenge", "explanation": "x",
            "evidence": [{"record": "delivery_scan", "record_id": "RM-58112", "what_it_shows": "x"}]}
    assert "is not a delivery scan of order RM-58112" in refused(client, "/payments/disputes/DSP-7106/response", scan, 422)
    assert "no longer waits for a response" in refused(client, "/payments/disputes/DSP-7099/response", DISPUTE_RESPONSE)
    assert client.post("/payments/disputes/DSP-0000/response", json=DISPUTE_RESPONSE, headers=H).status_code == 404


def test_sending_a_response_and_the_evidence_date(client):
    send = lambda did: client.post(f"/payments/disputes/{did}/send", json={"sent_by": "P. Desk"}, headers=H)
    assert send(DISPUTE).status_code == 409 and "has no saved response" in send(DISPUTE).json()["detail"]
    assert client.post(f"/payments/disputes/{DISPUTE}/send", json={}, headers=H).status_code == 422
    # the last day is in time
    post(client, f"/payments/disputes/{DISPUTE}/response", DISPUTE_RESPONSE)
    done = post(client, f"/payments/disputes/{DISPUTE}/send", {"sent_by": "P. Desk", "note": "Sent on the last day."})["dispute"]
    assert (done["status"], done["days_left"], done["response_sent"]["response"], done["response_sent"]["sent_on"],
            done["chargeback"]) == ("response_sent", 0, "challenge", TODAY, None)
    assert done["response_sent"]["evidence"] == DISPUTE_RESPONSE["evidence"] and done["response_sent"]["version"] == 1
    assert "no longer waits for a response" in send(DISPUTE).json()["detail"]
    # one day after the evidence date nothing can be sent, though a draft can still be saved
    scan = [{"record": "delivery_scan", "record_id": "RM-58121", "what_it_shows": "Handed to the customer."}]
    late = post(client, "/payments/disputes/DSP-7104/response", {**DISPUTE_RESPONSE, "evidence": scan})
    assert late["can_still_be_sent"] is False and late["days_left"] == -1
    r = send("DSP-7104")
    assert r.status_code == 409 and "The evidence date of dispute DSP-7104 was 2026-11-23" in r.json()["detail"]
    assert get(client, "/payments/disputes/DSP-7104")["status"] == "awaiting_response"
    # a dispute referred to a person is not sent
    post(client, "/payments/disputes/DSP-7106/response", {"proposed_response": "refer_to_a_person", "explanation": "PY-8 does not decide it."})
    assert "refers it to a person" in send("DSP-7106").json()["detail"]
    # an accept closes the dispute and records the chargeback and the fee
    post(client, "/payments/disputes/DSP-7102/response", {"proposed_response": "accept", "explanation": "Left with a neighbour (PY-8)."})
    done = post(client, "/payments/disputes/DSP-7102/send", {"sent_by": "P. Desk"})["dispute"]
    assert (done["status"], done["closed_on"], done["chargeback"]) == ("accepted", TODAY, {"amount": 69.0, "fee": 15.0, "recorded_on": TODAY})
    assert get(client, "/payments/payments/PAY-58166-1")["left_to_refund"] == 0.0
    assert get(client, "/payments/disputes", status="awaiting_response")["count"] == 5
    assert get(client, "/payments/disputes", status="accepted")["count"] == 1
    assert client.post("/payments/disputes/DSP-0000/send", json={"sent_by": "x"}, headers=H).status_code == 404


# ================================================================ refunds

def test_the_overdue_refund_is_issued_and_the_order_shows_it_paid(client):
    path = f"/payments/payments/{REFUND_PAYMENT}/refunds"
    start = get(client, "/payments/refunds")
    assert start["count"] == 3 and [x["order_number"] for x in start["refunds_owed"]] == ["RM-58118"]
    assert "shows no refund of 30.00 that is approved and not paid" in refused(client, path, {**REFUND, "amount": 30.0})
    assert "so 44.45 is left. The amount sent is 50.00" in refused(client, path, {**REFUND, "amount": 50.0})
    assert client.post(path, json={"amount": 28.0, "reason": "approved_refund_on_the_order"}, headers=H).status_code == 422
    assert client.post(path, json={**REFUND, "reason": "goodwill"}, headers=H).status_code == 422
    assert "shows no refund of 10.00" in refused(client, "/payments/payments/PAY-58131-1/refunds", {**REFUND, "amount": 10.0})
    done = post(client, path, REFUND)
    assert done["kind"] == "change" and done["left_to_refund"] == 16.45
    assert (done["refund"]["refund_id"], done["refund"]["amount"], done["refund"]["issued_on"], done["refund"]["source"],
            done["refund"]["issued_by"]) == ("RF-9004", 28.0, TODAY, "payments_desk", "P. Desk")
    o = get(client, "/orders/orders/RM-58118")
    assert o["refunds"] == [{"amount": 28.0, "for": "Cotton bath towel set, returned", "approved_on": "2026-11-12", "paid_on": TODAY}]
    assert o["payment"]["status"] == "part_refunded"
    chk = get(client, "/payments/reconciliation")
    assert chk["refunds_owed"] == [] and "refund_approved_and_not_issued" not in [b["kind"] for b in chk["breaks"]] and chk["break_count"] == 7
    assert "so 16.45 is left. The amount sent is 28.00" in refused(client, path, REFUND)
    assert "shows no refund of 10.00 that is approved and not paid. It shows: none" in refused(client, path, {**REFUND, "amount": 10.0})
    assert [r["refund_id"] for r in get(client, "/payments/refunds", order_number="RM-58118")["items"]] == ["RF-9004"]
    assert get(client, "/payments/refunds", channel="store")["count"] == 2
    assert get(client, "/payments/refunds", payment_id="PAY-58154-1")["count"] == 1


def test_a_refund_on_a_return_needs_the_approval(client):
    path = "/payments/payments/PAY-58131-1/refunds"
    body = {"amount": 64.0, "reason": "approved_return", "return_request_id": "RR-2611-01", "issued_by": "P. Desk"}
    assert "has the status requested and covers 64.00" in refused(client, path, body)
    assert client.post(path, json={**body, "return_request_id": "RR-0000-00"}, headers=H).status_code == 404
    post(client, "/orders/returns/RR-2611-01/assessment", {"conditions": [{"condition": "1.1", "result": "met"}], "proposed_decision": "approve"})
    post(client, "/orders/returns/RR-2611-01/approve", {"approved_by": "G. Leader"})
    owed = get(client, "/payments/refunds")["refunds_owed"]
    assert ("RM-58131", "RR-2611-01", 64.0, False) in [(x["order_number"], x["return_request_id"], x["amount"], x["overdue"]) for x in owed]
    assert "so 64.00 is left. The amount sent is 64.50" in refused(client, path, {**body, "amount": 64.5})
    assert "Payment PAY-58125-1 is on order RM-58125" in refused(client, "/payments/payments/PAY-58125-1/refunds", {**body, "amount": 1.0})
    done = post(client, path, body)
    assert (done["refund"]["return_request_id"], done["refund"]["amount"], done["refund"]["reason"]) == ("RR-2611-01", 64.0, "approved_return")
    o = get(client, "/orders/orders/RM-58131")
    assert o["refunds"][-1] == {"amount": 64.0, "for": "1 x Cast-iron casserole, 24 cm, returned", "approved_on": TODAY, "paid_on": TODAY}
    assert o["payment"]["status"] in ("part_refunded", "refunded")
    assert "so 0.00 is left. The amount sent is 1.00" in refused(client, path, {**body, "amount": 1.0})
    assert [x["order_number"] for x in get(client, "/payments/refunds")["refunds_owed"]] == ["RM-58118"]
    breaks = get(client, "/payments/reconciliation")["breaks"]
    assert [b["refund_id"] for b in breaks if b["kind"] == "refund_with_no_approval_behind_it"] == ["RF-9001"]


def test_a_refund_on_a_return_is_never_more_than_the_return_covers(client, store):
    payments = {p["order_number"]: p for p in store.data["pay_payments"].values() if p["status"] == "captured" and p["order_number"]}
    disputed = {x["order_number"] for x in store.data["pay_disputes"].values() if x["status"] == "awaiting_response"}
    tried = 0
    for r in store.data["return_requests"].values():
        covers = round(r["unit_price"] * r["quantity"], 2)
        p = payments[r["order_number"]]
        if covers + 0.01 > p["amount"] or r["order_number"] in disputed:
            continue
        r["status"] = "approved"
        path = f"/payments/payments/{p['payment_id']}/refunds"
        body = {"amount": round(covers + 0.01, 2), "reason": "approved_return", "return_request_id": r["request_id"], "issued_by": "P. Desk"}
        assert f"covers {covers:.2f}" in refused(client, path, body), r["request_id"]
        assert post(client, path, {**body, "amount": covers})["left_to_refund"] == round(p["amount"] - covers, 2)
        assert "already names it" in refused(client, path, {**body, "amount": 0.01}), r["request_id"]
        tried += 1
    assert tried >= 3
    # a return on an order with an open dispute is not refunded while the dispute is open
    r = store.data["return_requests"]["RR-2611-04"]
    r["status"] = "approved"
    body = {"amount": 1.0, "reason": "approved_return", "return_request_id": "RR-2611-04", "issued_by": "P. Desk"}
    assert "Dispute DSP-7101 is open on order RM-58140" in refused(client, "/payments/payments/PAY-58140-1/refunds", body)


def test_no_refund_while_a_dispute_is_open_and_none_on_top_of_one(client, store):
    twice = {"amount": 60.95, "reason": "payment_taken_twice", "issued_by": "P. Desk"}
    for pid in ("PAY-58156-1", "PAY-58156-2"):
        assert "Dispute DSP-7105 is open on order RM-58156" in refused(client, f"/payments/payments/{pid}/refunds", twice)
    post(client, "/payments/disputes/DSP-7105/response", {"proposed_response": "accept", "explanation": "Two captured payments for one charge (PY-8)."})
    post(client, "/payments/disputes/DSP-7105/send", {"sent_by": "P. Desk"})
    assert "0.00 is extra and the amount sent is 60.95" in refused(client, "/payments/payments/PAY-58156-2/refunds", twice)
    assert "0.00 is left" in refused(client, "/payments/payments/PAY-58156-1/refunds", twice)
    chk = get(client, "/payments/reconciliation")
    assert "order_charged_more_than_it_shows" not in [b["kind"] for b in chk["breaks"]] and chk["break_count"] == 7
    # the same order with the dispute decided for the retailer: the extra payment is returned once, and only once
    store.data["pay_disputes"]["DSP-7105"].update(status="won", chargeback=None)
    assert get(client, "/payments/reconciliation")["break_count"] == 8
    assert "so 60.95 is left. The amount sent is 70.00" in refused(client, "/payments/payments/PAY-58156-2/refunds", {**twice, "amount": 70.0})
    done = post(client, "/payments/payments/PAY-58156-2/refunds", twice)
    assert done["left_to_refund"] == 0.0 and done["refund"]["reason"] == "payment_taken_twice"
    assert "0.00 is extra" in refused(client, "/payments/payments/PAY-58156-1/refunds", twice)
    assert get(client, "/payments/reconciliation")["break_count"] == 7
    # an order charged once has nothing extra, and a declined payment took nothing
    assert "0.00 is extra" in refused(client, "/payments/payments/PAY-58131-1/refunds", {**twice, "amount": 5.0})
    assert "was declined" in refused(client, "/payments/payments/PAY-58163-1/refunds", {**twice, "amount": 5.0})
    no_sale = {**twice, "amount": 5.0, "reason": "terminal_payment_with_no_sale"}
    assert "is an online payment" in refused(client, "/payments/payments/PAY-58131-1/refunds", no_sale)
    assert client.post("/payments/payments/PAY-NONE/refunds", json=twice, headers=H).status_code == 404


def test_a_terminal_payment_is_returned_only_when_the_till_shows_no_sale_for_it(client, store):
    twice = {"amount": 23.8, "reason": "payment_taken_twice", "issued_by": "P. Desk"}
    assert "stands beside cash sale TX-R031-T2-0830" in refused(client, "/payments/payments/PAY-R031-T2-91/refunds", {**twice, "amount": 35.0})
    matched = get(client, "/payments/payments", terminal_id="R-058-T2", limit=1)["items"][0]
    assert "is the card tender of till transaction" in refused(client, f"/payments/payments/{matched['payment_id']}/refunds", {**twice, "amount": matched["amount"]})
    on_a_return = {**twice, "reason": "approved_return", "return_request_id": "RR-2611-01"}
    assert "is a store payment" in refused(client, "/payments/payments/PAY-R058-T2-91/refunds", on_a_return)
    no_sale = {**twice, "reason": "terminal_payment_with_no_sale"}
    assert "does not fit the reason terminal_payment_with_no_sale" in refused(client, "/payments/payments/PAY-R058-T2-91/refunds", no_sale)
    assert "returned in full" in refused(client, "/payments/payments/PAY-R058-T2-91/refunds", {**twice, "amount": 20.0})
    done = post(client, "/payments/payments/PAY-R058-T2-91/refunds", twice)
    assert (done["refund"]["refund_id"], done["refund"]["channel"], done["left_to_refund"]) == ("RF-9004", "store", 0.0)
    f = get(client, "/cashoffice/sessions/TS-R058-1123-T2/reconciliation")["findings"][0]
    assert f["records"]["refund_ids"] == ["RF-9004"] and f["sentence"].endswith("Refund RF-9004 has returned it.")
    assert "0.00 is left" in refused(client, "/payments/payments/PAY-R058-T2-91/refunds", twice)
    # a terminal payment with no sale of its amount beside it
    extra = {**store.data["pay_payments"]["PAY-R058-T2-91"], "payment_id": "PAY-R058-T2-92", "amount": 99.99,
             "authorisation_code": "3058292", "authorised_at": f"{YESTERDAY}T16:01:10", "card_ref": "TKN-3058292"}
    store.data["pay_payments"]["PAY-R058-T2-92"] = extra
    kinds = [f["kind"] for f in get(client, "/cashoffice/sessions/TS-R058-1123-T2/reconciliation")["findings"]]
    assert kinds == ["card_payment_taken_twice", "terminal_payment_with_no_sale"]
    assert "does not fit the reason payment_taken_twice" in refused(client, "/payments/payments/PAY-R058-T2-92/refunds", {**twice, "amount": 99.99})
    done = post(client, "/payments/payments/PAY-R058-T2-92/refunds", {"amount": 99.99, "reason": "terminal_payment_with_no_sale", "issued_by": "P. Desk"})
    assert done["left_to_refund"] == 0.0


# ================================================================ the service around the two systems

def test_resetting_one_of_the_new_systems_puts_back_what_it_changed(client, store):
    post(client, f"/cashoffice/sessions/{SESSION}/drops/{SLIP}/correction", DROP_CORRECTION)
    post(client, f"/cashoffice/transactions/{CASH_SALE}/tender-correction", TENDER_CORRECTION)
    post(client, f"/payments/payments/{REFUND_PAYMENT}/refunds", REFUND)
    post(client, "/payments/reconciliation/notes", SETTLEMENT_NOTE)
    changed = get(client, "/admin/state")["changed_by"]
    assert changed == {"cashoffice": ["co_sessions", "co_transactions"], "payments": ["orders", "pay_notes", "pay_refunds"]}
    assert post(client, "/admin/reset/payments")["applied"] is True
    assert get(client, "/orders/orders/RM-58118")["payment"]["status"] == "refund_approved_not_paid"
    assert get(client, "/payments/refunds")["count"] == 3
    assert get(client, f"/cashoffice/sessions/{SESSION}/reconciliation")["difference"] == 0.0
    assert post(client, "/admin/reset/cashoffice")["applied"] is True
    assert store.data == build_all(TODAY_D)


def test_the_data_of_the_two_systems_is_the_same_on_every_start():
    a, b = build_all(TODAY_D), build_all(TODAY_D)
    for key in ("co_sessions", "co_transactions", "co_safe_entries", "pay_payments", "pay_refunds", "pay_disputes", "pay_settlements"):
        assert json.dumps(a[key], sort_keys=True) == json.dumps(b[key], sort_keys=True), key
    text = json.dumps({k: v for k, v in a.items() if k.startswith(("co_", "pay_"))})
    assert "—" not in text and "@" not in text
