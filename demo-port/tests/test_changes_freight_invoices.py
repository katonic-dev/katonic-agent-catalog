"""Carrier invoices after the audit: the query to the carrier, the decision and the payment, held to DA-1 to DA-3, DA-7 and
DA-8 of the decision rules."""
import copy
import json

import pytest
from fastapi.testclient import TestClient

from conftest import H, create_app, make_env

OFFICER, MANAGER, CLERK = "STF-911", "STF-912", "STF-913"
TODAY = "2026-11-30"
WITHIN = "every line within the tolerance"
INVOICE = "/freight/carrier-invoices"
# invoice: invoiced, payable, withheld, the lines withheld with the amount of each
CASES = {
    "CIN-7201": (1140.70, 1140.70, 0.0, {}),
    "CIN-7202": (552.0, 498.0, 54.0, {2: 19.0, 4: 35.0}),
    "CIN-7203": (1050.0, 350.0, 700.0, {1: 350.0, 3: 350.0}),
    "CIN-7204": (591.6, 501.6, 90.0, {3: 90.0}),
    "CIN-7205": (939.6, 421.2, 518.4, {3: 480.0, 4: 38.4}),
}
# the starting day, a month end, 1 January, weekend days, 29 February 2028, the first days of April, the end of 2028
DATES = ["2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-03-09", "2027-04-01",
         "2027-04-03", "2027-08-17", "2028-02-29", "2028-03-01", "2028-04-02", "2028-12-31"]


def call(client, method, path, body=None, status=200):
    r = client.request(method, path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def get(client, cid):
    return call(client, "GET", f"{INVOICE}/{cid}")


def audited(client, cid):
    """Save the audit the rules give on an invoice, and give its proposal."""
    m = call(client, "GET", f"{INVOICE}/{cid}/audit")["added_by_the_operator"]
    rows = [{"line": r["item"], "what_the_invoice_and_the_card_show": r["sentence"], "rule": r["rule"], "mark": r["standing"]}
            for r in m["rule_measures"]]
    call(client, "POST", f"{INVOICE}/{cid}/audits", {"rows": rows, "proposal": m["proposal_the_rules_give"]})
    return m["proposal_the_rules_give"]


def decide(client, cid, decision, by=OFFICER, status=200, **more):
    if decision != "approve":
        more = {"reasons": "the lines withheld are not supported by the audit", **more}
    return call(client, "POST", f"{INVOICE}/{cid}/decision", {"decision": decision, "decided_by": by, **more}, status)


def pay(client, cid, by=CLERK, status=200, on=TODAY, **more):
    return call(client, "POST", f"{INVOICE}/{cid}/payment", {"paid_by": by, "paid_on": on, "reference": "BT-4417", **more}, status)


def query(client, cid, status=200, **more):
    return call(client, "POST", f"{INVOICE}/{cid}/queries", {"query_text": "Please explain the lines below.", **more}, status)


def arrival(client):
    return call(client, "POST", "/admin/simulate/carrier-invoice")["item_id"]


class Unchanged:
    """Every call inside leaves the data exactly as it was."""
    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.before = copy.deepcopy(self.store.data)

    def __exit__(self, kind, *_):
        if kind is None:
            assert self.store.data == self.before


# ------------------------------------------------------------------ the decision
def test_a_charge_of_a_shipment_is_approved_on_one_invoice_only(client, store):
    """SHP-7151 has no container, so AU-8 finds no duplicate when it is billed again: DA-7 withholds the charge."""
    ids = [arrival(client) for _ in range(13)]
    first, again = [i for i in ids if any(ln["shipment_id"] == "SHP-7151" for ln in store.data["fr_carrier_invoices"][i]["lines"])]
    for cid in (first, again):
        audited(client, cid)
    assert decide(client, first, "approve in part")["decision"]["amount_approved"] == 418.0
    with Unchanged(store):
        for decision in ("approve", "approve in part"):
            said = decide(client, again, decision, MANAGER, 409)["detail"]
            assert f"already approved on {first}" in said and "(DA-7) (DA-7)" not in said and "(DA-7)" in said and said.endswith("Nothing was approved or disputed.")
    asked = query(client, again)["draft"]
    assert asked["amount_withheld"] == 430.0 and f"is already approved on {first}" in asked["lines_withheld"][0]["sentence"]
    assert decide(client, again, "dispute")["decision"]["amount_approved"] == 0.0
    pay(client, first)
    pay(client, again, status=409)


def test_a_charge_on_a_disputed_invoice_is_still_payable_on_another(client, store):
    ids = [arrival(client) for _ in range(13)]
    first, again = [i for i in ids if any(ln["shipment_id"] == "SHP-7151" for ln in store.data["fr_carrier_invoices"][i]["lines"])]
    for cid in (first, again):
        audited(client, cid)
    decide(client, first, "dispute")
    assert decide(client, again, "approve in part")["decision"]["amount_approved"] == 418.0


@pytest.mark.parametrize("disputed, paid", [(0, 11), (11, 0)])
def test_a_duplicate_is_payable_on_one_invoice_once_the_other_is_disputed(client, store, disputed, paid):
    """SHP-7150 is billed twice with its container: neither invoice is approved before one of the two is decided."""
    ids = [arrival(client) for _ in range(12)]
    for i in (disputed, paid):
        assert "a duplicate" in audited(client, ids[i])
    with Unchanged(store):
        for i in (disputed, paid):
            for decision in ("approve", "approve in part"):
                assert "501.60 is withheld" in decide(client, ids[i], decision, status=409)["detail"]
    decide(client, ids[disputed], "dispute")
    with Unchanged(store):
        assert "no part to dispute" in decide(client, ids[paid], "dispute", status=409)["detail"]
        query(client, ids[paid], status=409)
    d = decide(client, ids[paid], "approve")["decision"]
    assert d["amount_approved"] == 501.6 and {(x["rule"], x["standing"]) for x in d["lines"]} == {
        ("AU-2", "as expected"), ("AU-3", "as expected")}
    pay(client, ids[paid])
    more = [arrival(client) for _ in range(11)]  # billed a third time: one of the two before is approved
    assert store.data["fr_carrier_invoices"][more[-1]]["lines"][0]["shipment_id"] == "SHP-7150"
    audited(client, more[-1])
    with Unchanged(store):
        assert "is payable: all of USD 501.60" in decide(client, more[-1], "approve in part", status=409)["detail"]


def test_a_duplicate_line_the_other_invoice_left_out_is_payable_and_one_it_approved_is_not(client, store):
    ids = [arrival(client) for _ in range(12)]
    invs = store.data["fr_carrier_invoices"]
    fuel = next(ln for ln in invs[ids[0]]["lines"] if ln["charge"] == "fuel")
    base = next(ln for ln in invs[ids[0]]["lines"] if ln["charge"] == "base")
    moved = invs.pop(ids[11])
    fuel["amount"] = 100.0  # overcharged: approved at 61.60, so the charge is approved
    audited(client, ids[0])
    assert decide(client, ids[0], "approve in part")["decision"]["amount_approved"] == 501.6
    invs[ids[11]] = moved
    audited(client, ids[11])
    with Unchanged(store):
        decide(client, ids[11], "approve in part", status=409)
    # had the first left its fuel out, the second is paid the fuel and not the base
    entry = invs[ids[0]]["decision"]
    next(x for x in entry["lines"] if x["line"] == fuel["line"])["payable"] = 0.0
    d = decide(client, ids[11], "approve in part")["decision"]
    assert d["amount_approved"] == 61.6 and d["amount_withheld"] == base["amount"]


@pytest.mark.parametrize("cid", CASES)
def test_the_amounts_are_worked_out_line_by_line_and_add_up(client, cid):
    invoiced, payable, withheld, lines = CASES[cid]
    audited(client, cid)
    d = decide(client, cid, "approve in part" if withheld else "approve", MANAGER)["decision"]
    assert (d["amount_invoiced"], d["amount_payable"], d["amount_withheld"]) == (invoiced, payable, withheld)
    assert d["amount_approved"] == payable and round(payable + withheld, 2) == invoiced
    assert {x["line"]: x["withheld"] for x in d["lines"] if x["withheld"]} == lines
    for key, total in (("invoiced", invoiced), ("payable", payable), ("withheld", withheld)):
        assert round(sum(x[key] for x in d["lines"]), 2) == total


def test_an_invoice_above_the_officers_limit_goes_to_the_finance_manager(client, store):
    audited(client, "CIN-7201")
    with Unchanged(store):
        said = decide(client, "CIN-7201", "approve", status=409)
        assert "USD 1,140.70 is above the USD 1,000.00" in said["detail"] and "freight finance manager (DA-8)" in said["detail"]
        assert said["detail"].endswith("Nothing was approved or disputed.")
    done = decide(client, "CIN-7201", "approve", MANAGER)
    assert done["applied"] is True and done["kind"] == "change" and done["state"] == "approved"
    held = get(client, "CIN-7201")
    assert held["state"] == "approved" and held["approved_by"] == "the freight finance manager"
    assert held["decision"]["decided_by"] == MANAGER and held["decision"]["decided_on"] == TODAY
    assert held["decision"]["draft_version"] == 1 and "query_version" not in held["decision"]
    found = call(client, "GET", f"{INVOICE}?state=approved")["items"]
    assert [x["id"] for x in found] == ["CIN-7201"]


@pytest.mark.parametrize("cid", [c for c in CASES if c != "CIN-7201"])
def test_an_invoice_with_a_line_withheld_is_approved_in_part_and_not_whole(client, store, cid):
    audited(client, cid)
    with Unchanged(store):
        for by in (OFFICER, MANAGER):
            said = decide(client, cid, "approve", by, 409)["detail"]
            assert "is withheld" in said and "(DA-7)" in said
    assert decide(client, cid, "approve in part")["state"] == "approved in part"


def test_an_undercharged_line_is_paid_as_invoiced_and_an_overcharged_one_as_expected(client):
    audited(client, "CIN-7202")
    lines = decide(client, "CIN-7202", "approve in part")["decision"]["lines"]
    assert [(x["standing"], x["invoiced"], x["payable"]) for x in lines] == [
        ("as expected", 380.0, 380.0), ("overcharged", 57.0, 38.0), ("undercharged", 80.0, 80.0),
        ("not in the contract", 35.0, 0.0)]


def test_nothing_withheld_leaves_nothing_to_leave_out_or_to_dispute(client, store):
    audited(client, "CIN-7201")
    with Unchanged(store):
        assert "no part to leave out (DA-7)" in decide(client, "CIN-7201", "approve in part", MANAGER, 409)["detail"]
        assert "no part to dispute (DA-7)" in decide(client, "CIN-7201", "dispute", MANAGER, 409)["detail"]


def test_a_dispute_approves_nothing_and_has_no_limit(client):
    audited(client, "CIN-7203")
    done = decide(client, "CIN-7203", "dispute")
    assert done["state"] == "disputed" and done["decision"]["amount_approved"] == 0.0
    assert "approved_by" not in get(client, "CIN-7203")
    assert "nothing of USD 1,050.00 is approved" in done["message"]


def test_a_decision_is_made_once(client, store):
    for cid, first in (("CIN-7202", "approve in part"), ("CIN-7203", "dispute"), ("CIN-7201", "approve")):
        audited(client, cid)
        decide(client, cid, first, MANAGER)
        with Unchanged(store):
            for again in ("approve", "approve in part", "dispute"):
                said = decide(client, cid, again, MANAGER, 409)["detail"]
                assert f"is already decided ({first}), by Yselle Norcott on 30 Nov 2026 (DA-2)" in said


@pytest.mark.parametrize("cid, day", [("CIN-7210", "10 Nov 2026"), ("CIN-7213", "25 Nov 2026")])
def test_a_paid_invoice_is_closed(client, store, cid, day):
    audited(client, cid)
    with Unchanged(store):
        for said in (decide(client, cid, "approve", status=409), pay(client, cid, status=409), query(client, cid, 409)):
            assert f"already approved and paid: approved by the freight payables officer, paid on {day} (DA-2)" in said["detail"]


def test_a_decision_rests_on_an_audit_the_rules_have_not_moved_past(client, store):
    with Unchanged(store):
        assert "No carrier invoice audit is saved on CIN-7202" in decide(client, "CIN-7202", "approve in part", status=409)["detail"]
    call(client, "POST", f"{INVOICE}/CIN-7202/audits", {
        "rows": [{"line": "line 1", "what_the_invoice_and_the_card_show": "as expected", "mark": "as expected"}],
        "proposal": f"for the freight payables officer, {WITHIN}"})
    with Unchanged(store):
        assert "The rules give: for the freight payables officer, lines outside the tolerance" in decide(
            client, "CIN-7202", "approve in part", status=409)["detail"]
    audited(client, "CIN-7202")
    with Unchanged(store):
        decide(client, "CIN-7202", "approve in part", status=409, draft_version=1)
        assert "no saved carrier invoice audit with version 3" in decide(
            client, "CIN-7202", "approve in part", status=409, draft_version=3)["detail"]
        decide(client, "CIN-7202", "approve in part", status=409, draft_version=10**30)
    assert decide(client, "CIN-7202", "approve in part", draft_version=2)["decision"]["draft_version"] == 2


def test_only_the_two_roles_decide_and_reasons_are_needed(client, store):
    audited(client, "CIN-7202")
    with Unchanged(store):
        assert "This belongs to the freight payables officer or the freight finance manager (DA-1)" in decide(
            client, "CIN-7202", "approve in part", CLERK, 409)["detail"]
        for nobody in ("STF-999", "Edmer Trask"):
            assert "Nothing was approved or disputed." in decide(client, "CIN-7202", "approve in part", nobody, 404)["detail"]
        for blank in ("", "  ", "\t", "\u00a0", "\u200b"):
            decide(client, "CIN-7202", "approve in part", blank, 422)
            for decision in ("approve in part", "dispute"):
                assert "needs reasons" in decide(client, "CIN-7202", decision, status=422, reasons=blank)["detail"]
        decide(client, "CIN-7299", "approve", status=404)


# ------------------------------------------------------------------ the arrivals and the limit
def test_the_first_three_arrivals_and_the_limit_exactly(client, store):
    first, second, third = arrival(client), arrival(client), arrival(client)
    assert (first, second, third) == ("CIN-7270", "CIN-7271", "CIN-7272")
    assert WITHIN in audited(client, first)
    assert decide(client, first, "approve")["decision"]["amount_approved"] == 501.6
    audited(client, second)
    d = decide(client, second, "approve in part")["decision"]
    assert (d["amount_invoiced"], d["amount_payable"], d["amount_withheld"]) == (430.0, 418.0, 12.0)
    assert WITHIN in audited(client, third)
    lines = store.data["fr_carrier_invoices"][third]["lines"]
    lines[0]["amount"] = 350.01
    with Unchanged(store):
        assert "USD 1,000.01 is above" in decide(client, third, "approve", status=409)["detail"]
    lines[0]["amount"] = 350.0
    done = decide(client, third, "approve")
    assert done["decision"]["amount_approved"] == 1000.0 and done["decision"]["decided_by"] == OFFICER
    assert {x["standing"] for x in done["decision"]["lines"]} == {"as expected"}


def test_the_arrivals_come_in_any_number(client, store):
    ids = [arrival(client) for _ in range(23)]
    assert len(set(ids)) == 23
    invs = store.data["fr_carrier_invoices"]
    billed = [invs[i]["lines"][0]["shipment_id"] for i in ids]
    assert billed[:3] == ["SHP-7150", "SHP-7151", "SHP-7300"] and billed[3:11] == [f"SHP-{n}" for n in range(7152, 7160)]
    assert [billed[2], billed[13]] == ["SHP-7300", "SHP-7302"]
    for i in (ids[2], ids[13]):
        assert WITHIN in audited(client, i)
        assert decide(client, i, "approve")["decision"]["amount_approved"] == 1000.0
    # the same shipment billed a second time: every line of the carrier's second invoice is a duplicate
    assert billed[11] == billed[0]
    audited(client, ids[11])
    with Unchanged(store):
        assert "is payable: all of USD 501.60 is withheld" in decide(client, ids[11], "approve in part", status=409)["detail"]
    assert decide(client, ids[11], "dispute")["state"] == "disputed"


# ------------------------------------------------------------------ the query to the carrier
def test_a_query_holds_the_lines_withheld_and_the_decision_names_it(client):
    before = get(client, "CIN-7202")
    assert "queries" not in before and before["drafts_on_file"] == {"carrier_invoice_audits": 0}
    v = query(client, "CIN-7202", drafted_by=" ")["draft"]
    assert v["version"] == 1 and v["drafted_by"] == "agent" and v["amount_withheld"] == 54.0
    assert [(x["line"], x["rule"], x["withheld"]) for x in v["lines_withheld"]] == [(2, "AU-3", 19.0), (4, "AU-6", 35.0)]
    assert all(x["sentence"] for x in v["lines_withheld"])
    query(client, "CIN-7202", query_text="A second wording.")
    held = get(client, "CIN-7202")
    assert [q["version"] for q in held["queries"]] == [1, 2] and held["drafts_on_file"]["carrier_queries"] == 2
    assert held["state"] == "received" and held["lines"] == before["lines"]
    for read in (f"{INVOICE}/CIN-7202/audit", INVOICE, f"{INVOICE}/CIN-7201/audit", f"{INVOICE}/CIN-7204/audit"):
        assert "query_drafts" not in json.dumps(call(client, "GET", read)), read
    audited(client, "CIN-7202")
    done = decide(client, "CIN-7202", "dispute")
    assert done["decision"]["query_version"] == 2 and "version 2 of the query" in done["message"]


def test_a_query_on_a_duplicate_and_a_shipment_not_held(client):
    v = query(client, "CIN-7203")["draft"]
    assert [(x["line"], x["rule"], x["standing"]) for x in v["lines_withheld"]] == [
        (1, "AU-8", "duplicate"), (3, "AU-9", "shipment not held")] and v["amount_withheld"] == 700.0


def test_a_query_needs_a_line_withheld_and_a_text(client, store):
    with Unchanged(store):
        said = query(client, "CIN-7201", 409)["detail"]
        assert said.startswith("No line of CIN-7201 is withheld") and said.endswith("(DA-7). Nothing was saved.")
        for blank in ("", " ", "\u00a0", "\u200b"):
            query(client, "CIN-7202", 422, query_text=blank)
        call(client, "POST", f"{INVOICE}/CIN-7202/queries", {}, 422)
        query(client, "CIN-7299", 404)
    audited(client, "CIN-7201")
    decide(client, "CIN-7201", "approve", MANAGER)
    with Unchanged(store):
        assert "it is approved whole" in query(client, "CIN-7201", 409)["detail"]


def test_a_query_on_other_lines_than_those_withheld_is_not_named(client, store):
    query(client, "CIN-7202")
    store.data["fr_carrier_invoices"]["CIN-7202"]["lines"][3]["amount"] = 40.0
    audited(client, "CIN-7202")
    assert "query_version" not in decide(client, "CIN-7202", "approve in part")["decision"]


# ------------------------------------------------------------------ the payment
def test_an_invoice_is_paid_after_its_approval_and_once(client, store):
    with Unchanged(store):
        assert "is not approved: its state is received" in pay(client, "CIN-7201", status=409)["detail"]
    audited(client, "CIN-7201")
    decide(client, "CIN-7201", "approve", MANAGER)
    done = pay(client, "CIN-7201")
    assert done["payment"]["amount_usd"] == 1140.70 and done["state"] == "approved and paid"
    held = get(client, "CIN-7201")
    assert (held["state"], held["paid_on"], held["approved_by"]) == ("approved and paid", TODAY, "the freight finance manager")
    assert held["payment"]["paid_by"] == CLERK and held["payment"]["reference"] == "BT-4417"
    with Unchanged(store):
        assert "already approved and paid" in pay(client, "CIN-7201", status=409)["detail"]
        decide(client, "CIN-7201", "approve", MANAGER, 409)


def test_an_invoice_approved_in_part_is_paid_at_the_part(client):
    audited(client, "CIN-7202")
    decide(client, "CIN-7202", "approve in part")
    assert query(client, "CIN-7202")["draft"]["amount_withheld"] == 54.0
    done = pay(client, "CIN-7202")
    assert done["payment"]["amount_usd"] == 498.0 and "USD 54.00 stays withheld" in done["message"]
    assert get(client, "CIN-7202")["decision"]["amount_withheld"] == 54.0


def test_a_disputed_invoice_is_not_paid(client, store):
    audited(client, "CIN-7204")
    decide(client, "CIN-7204", "dispute")
    with Unchanged(store):
        assert "is disputed, by Edmer Trask on 30 Nov 2026" in pay(client, "CIN-7204", status=409)["detail"]


def test_who_pays_when_and_with_what_reference(client, store):
    audited(client, "CIN-7204")
    decide(client, "CIN-7204", "approve in part")
    with Unchanged(store):
        assert "This belongs to the payments clerk (DA-1)" in pay(client, "CIN-7204", OFFICER, 409)["detail"]
        pay(client, "CIN-7204", "STF-999", 404)
        for on in ("2026-11-29", "2026-12-01"):
            assert "is outside those days. Nothing was paid." in pay(client, "CIN-7204", status=409, on=on)["detail"]
        for on in ("2026-11-31", "2026-11-30T10:00Z", "30 Nov 2026", ""):
            pay(client, "CIN-7204", status=422, on=on)
        for blank in ("", " ", "\u00a0", "\u200b"):
            pay(client, "CIN-7204", status=422, reference=blank)
            pay(client, "CIN-7204", blank, 422)
        pay(client, "CIN-7299", status=404)
    store.data["rg_staff"][OFFICER]["role"] = "payments clerk"  # one person with both roles
    with Unchanged(store):
        assert "Edmer Trask (STF-911) approved CIN-7204, and whoever approved an invoice does not pay it (DA-8)" in pay(
            client, "CIN-7204", OFFICER, 409)["detail"]
    assert pay(client, "CIN-7204")["payment"]["amount_usd"] == 501.6


# ------------------------------------------------------------------ odd input, what changed, MCP, other dates
def test_odd_input_is_refused_and_changes_nothing(client, store):
    audited(client, "CIN-7202")
    with Unchanged(store):
        for path in ("decision", "payment", "queries"):
            for body in ([], "text", 5, None, {}):
                call(client, "POST", f"{INVOICE}/CIN-7202/{path}", body, 422)
            r = client.post(f"{INVOICE}/CIN-7202/{path}", headers={**H, "Content-Type": "application/json"}, content=b"{")
            assert r.status_code == 422
        decide(client, "CIN-7202", "pay it", status=422)
        for wrong in (0, -1, "one", 1.5):
            decide(client, "CIN-7202", "approve in part", status=422, draft_version=wrong)
        for wrong in (5, None, ["STF-911"], {}):
            decide(client, "CIN-7202", "approve in part", wrong, 422)
            pay(client, "CIN-7202", wrong, 422)
            query(client, "CIN-7202", 422, query_text=wrong)


def test_the_changes_read_names_the_invoice_and_reset_puts_it_back(client, store):
    start = copy.deepcopy(store.data)
    audited(client, "CIN-7202")
    query(client, "CIN-7202")
    decide(client, "CIN-7202", "approve in part")
    pay(client, "CIN-7202")
    body = call(client, "GET", "/admin/changes")
    assert body["record_sets"] == {"fr_carrier_invoices": {"added": [], "removed": [], "changed": {"CIN-7202": [
        "approved_by", "audit_drafts", "decision", "paid_on", "payment", "query_drafts", "state"]}}}
    call(client, "POST", "/admin/reset/freight")
    assert store.data == start


def test_the_three_operations_over_mcp(client):
    def tool(name, **arguments):
        r = client.post("/freight/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                         "params": {"name": name, "arguments": arguments}})
        return json.dumps(r.json())

    audited(client, "CIN-7202")
    assert "Query version 1" in tool("save_carrier_query", invoice_id="CIN-7202", query_text="Please explain.")
    assert "approved in part" in tool("decide_carrier_invoice", invoice_id="CIN-7202", decision="approve in part",
                                      decided_by=OFFICER, reasons="two lines withheld")
    assert "498.00" in tool("pay_carrier_invoice", invoice_id="CIN-7202", paid_by=CLERK, paid_on=TODAY, reference="BT-1")
    assert get(client, "CIN-7202")["state"] == "approved and paid"


@pytest.mark.parametrize("day", DATES)
def test_the_cases_hold_on_another_date(day):
    with TestClient(create_app(make_env(PORT_TODAY=day))) as client:
        for cid, (invoiced, payable, withheld, lines) in CASES.items():
            audited(client, cid)
            if withheld:
                assert query(client, cid)["draft"]["amount_withheld"] == withheld
                decide(client, cid, "approve", MANAGER, 409)
            else:
                query(client, cid, 409)
                decide(client, cid, "approve", status=409)
            d = decide(client, cid, "approve in part" if withheld else "approve", MANAGER)["decision"]
            assert (d["amount_invoiced"], d["amount_payable"], d["amount_withheld"]) == (invoiced, payable, withheld)
            assert {x["line"]: x["withheld"] for x in d["lines"] if x["withheld"]} == lines and d["decided_on"] == day
            assert pay(client, cid, on=day)["payment"]["amount_usd"] == payable
        for amount, decision in ((501.6, "approve"), (418.0, "approve in part"), (1000.0, "approve")):
            cid = arrival(client)
            audited(client, cid)
            assert decide(client, cid, decision)["decision"]["amount_approved"] == amount
        decide(client, "CIN-7213", "approve", status=409)
