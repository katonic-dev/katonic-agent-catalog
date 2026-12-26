"""The changes made on vessel calls, dangerous goods declarations and dispute invoices in the name of a member of staff: every
planted case allowed and refused, the limit of authority, what a refusal leaves untouched, odd input, and other dates."""
import copy
from datetime import date

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed import build_all
from conftest import H, TODAY, make_env

NOTHING_TO_SEE = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164")
DATES = ["2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-11-16", "2027-12-31",
         "2028-01-01", "2028-02-29", "2028-04-02", "2028-06-22", "2028-10-31", "2028-12-31"]
DUTY, MASTER, DG, OFFICER, MANAGER = "STF-903", "STF-904", "STF-908", "STF-909", "STF-901"
PARTS = {  # by the prefix of an id: the path, the read with the proposal, where drafts are saved, the change, who by
    "VC-": ("vessel-calls", "readiness", "readiness-checks", "clearance", "decided_by"),
    "DGD": ("dangerous-goods-declarations", "check", "checks", "decision", "decided_by"),
    "DND": ("dispute-cases", "review", "reviews", "invoice-correction", "corrected_by"),
}


def call(client, method, path, status=200, **kw):
    r = client.request(method, f"/terminal{path}", headers=H, **kw)
    assert r.status_code == status, r.text
    return r.json()


def read(client, ident):
    base, whole, *_ = PARTS[ident[:3].upper()]
    return call(client, "GET", f"/{base}/{ident}/{whole}")


def proposal(client, ident):
    return read(client, ident)["added_by_the_operator"]["proposal_the_rules_give"]


def save(client, ident, words=None):
    """Save a draft with the proposal the rules give, or with other words."""
    base, _, drafts, *_ = PARTS[ident[:3].upper()]
    row = {"VC-": {"rule": "BR-1", "what_the_call_shows": "as read", "mark": "met"},
           "DGD": {"rule": "SG-1", "what_the_declaration_shows": "as read", "mark": "met"},
           "DND": {"item": "the invoice", "what_the_records_show": "as read", "mark": "as invoiced"}}[ident[:3]]
    body = {"rows": [row], "proposal": words or proposal(client, ident)}
    if ident.startswith("DND"):
        body["reply_text"] = "The system's figures, by the charge rules."
    return call(client, "POST", f"/{base}/{ident}/{drafts}", json=body)


def change(client, ident, person, status=200, **body):
    base, _, _, path, by = PARTS[ident[:3].upper()]
    return call(client, "POST", f"/{base}/{ident}/{path}", status, json={by: person, **body})


def refused(client, store, ident, person, *said, status=409, **body):
    """The change is refused, says why, ends with what was not done, and leaves the data as it was."""
    before = copy.deepcopy(store.data)
    out = change(client, ident, person, status, **body)
    assert store.data == before and out["applied"] is False, ident
    for text in said:
        assert text in out["detail"], out["detail"]
    ending = {"VC-": "Nothing was cleared or returned.", "DGD": "Nothing was accepted, returned or held.",
              "DND": "The invoice was not corrected."}[ident[:3]]
    if status != 422 or said:
        assert out["detail"].endswith(ending), out["detail"]
    return out


def reply(client, ident):
    return call(client, "POST", f"/dispute-cases/{ident}/reply", json={"sent_by": "Talia Vossberg"})


def arrive(client, kind, n):
    return [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(n)]


# ------------------------------------------------------------------ dangerous goods declarations
def test_dgd_5201_is_accepted_and_the_reads_show_it(client, store):
    fresh = copy.deepcopy(store.data["tm_dg_declarations"]["DGD-5201"])
    save(client, "DGD-5201")
    out = change(client, "DGD-5201", " stf-908 ", decision="Accept", note="Limited quantity on both.")
    assert out["kind"] == "change" and out["applied"] is True and out["message"].endswith("No container was moved.")
    entry = out["decision"]
    assert {k: v for k, v in entry.items() if k != "decided_at"} == {
        "decision": "accept", "draft_version": 1, "note": "Limited quantity on both.", "decided_by": DG,
        "decided_by_name": "Leontine Harrop", "role": "dangerous goods officer", "decided_on": TODAY}
    assert read(client, "DGD-5201")["decision"] == entry
    assert call(client, "GET", "/dangerous-goods-declarations/DGD-5201")["decision"] == entry
    held = store.data["tm_dg_declarations"]["DGD-5201"]
    assert {k: v for k, v in held.items() if k not in ("decision", "check_drafts")} == fresh
    changed = client.get("/admin/changes", headers=H).json()["record_sets"]
    assert set(changed) == {"tm_dg_declarations"} and set(changed["tm_dg_declarations"]["changed"]) == {"DGD-5201"}
    for decision in ("accept", "return to shipper", "hold for a ruling"):
        refused(client, store, "DGD-5201", DG, "already decided (accept), by Leontine Harrop on 30 Nov 2026 (DA-2)",
                decision=decision, reasons="Again.")
    client.post("/admin/reset/terminal", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


@pytest.mark.parametrize("ident, said", [
    ("DGD-5202", ["SG-4 not met", "short by 2.0 m"]), ("DGD-5203", ["SG-2 not met", "SG-6 not met"]),
    ("DGD-5204", ["SG-4 disagree", "SG-8 disagree"]), ("DGD-5205", ["SG-9 rules silent", "no class K8"])])
def test_goods_with_a_rule_open_are_not_accepted(client, store, ident, said):
    save(client, ident)
    refused(client, store, ident, DG, "(DA-10)", *said, decision="accept", reasons="Accept them.")
    refused(client, store, ident, DG, "Reasons are needed", status=422, decision="hold for a ruling")
    if ident != "DGD-5205":
        refused(client, store, ident, DG, "Reasons are needed", status=422, decision="return to shipper", reasons="\u200b")
        assert change(client, ident, DG, decision="return to shipper", reasons="Rules open.")["decision"]["reasons"] == "Rules open."
        refused(client, store, ident, DG, "(DA-2)", decision="hold for a ruling", reasons="Again.")


def test_a_class_the_table_does_not_hold_is_held_and_then_returned_on_the_ruling(client, store):
    save(client, "DGD-5205")
    refused(client, store, "DGD-5205", DG, "held for a ruling first (DA-10, SG-9)", decision="return to shipper", reasons="No class.")
    hold = change(client, "DGD-5205", DG, decision="hold for a ruling", reasons="K8 is not in the class table.")["decision"]
    refused(client, store, "DGD-5205", DG, "already decided (hold for a ruling)", decision="hold for a ruling", reasons="Again.")
    refused(client, store, "DGD-5205", DG, "SG-9 rules silent", decision="accept")
    out = change(client, "DGD-5205", DG, decision="return to shipper", reasons="The ruling: not taken at the terminal.")
    x = read(client, "DGD-5205")
    assert x["decision"] == out["decision"] and x["earlier_decisions"] == [hold]
    refused(client, store, "DGD-5205", DG, "already decided (return to shipper)", decision="hold for a ruling", reasons="Again.")


def test_a_declaration_is_not_decided_once_the_container_left_and_not_returned_with_every_rule_met(client, store):
    for ident in ("DGD-5227", "DGD-5201"):
        save(client, ident)
    for decision in ("accept", "return to shipper", "hold for a ruling"):
        refused(client, store, "DGD-5227", DG, "left the terminal on 29 Nov 2026 at 10:05", decision=decision, reasons="Late.")
    for decision in ("return to shipper", "hold for a ruling"):
        refused(client, store, "DGD-5201", DG, "nothing to correct", decision=decision, reasons="To be safe.")


def test_the_declarations_that_arrive(client, store):
    assert arrive(client, "dg-declaration", 3) == ["DGD-5270", "DGD-5271", "DGD-5272"]
    for ident in ("DGD-5270", "DGD-5271", "DGD-5272"):
        save(client, ident)
    assert change(client, "DGD-5270", DG, decision="accept")["decision"]["decision"] == "accept"
    refused(client, store, "DGD-5271", DG, "SG-3 not met", "1,000 kg over", decision="accept")
    refused(client, store, "DGD-5272", DG, "SG-8 disagree", decision="accept")


# ------------------------------------------------------------------ vessel calls
def test_vc_5101_is_cleared_with_two_rules_on_the_limit(client, store):
    fresh = copy.deepcopy(store.data["tm_vessel_calls"]["VC-5101"])
    save(client, "VC-5101")
    refused(client, store, "VC-5101", DUTY, "nothing for the line to put right", decision="return to the line", reasons="Wind.")
    out = change(client, "VC-5101", DUTY, decision="clear")
    assert {k: v for k, v in out["decision"].items() if k != "decided_at"} == {
        "decision": "clear", "draft_version": 1, "decided_by": DUTY, "decided_by_name": "Corin Ashlock",
        "role": "harbour duty officer", "decided_on": TODAY}
    assert read(client, "VC-5101")["decision"] == call(client, "GET", "/vessel-calls/VC-5101")["decision"] == out["decision"]
    held = store.data["tm_vessel_calls"]["VC-5101"]
    assert {k: v for k, v in held.items() if k not in ("decision", "readiness_drafts")} == fresh
    for person in (DUTY, MASTER):
        refused(client, store, "VC-5101", person, "already decided (clear)", "(DA-2)", decision="return to the line", reasons="x")
    assert client.get("/admin/changes", headers=H).json()["changed_by"] == {"terminal": ["tm_vessel_calls"]}


@pytest.mark.parametrize("ident, said", [
    ("VC-5102", ["BR-1 not met", "BR-4 not met", "BR-9 not met"]), ("VC-5103", ["BR-5 not met", "BR-6 not met", "BR-8 not met"]),
    ("VC-5104", ["BR-3 disagree"])])
def test_a_call_with_a_rule_not_met_is_cleared_by_no_one_and_returned_with_reasons(client, store, ident, said):
    save(client, ident)
    for person in (DUTY, MASTER):
        refused(client, store, ident, person, "(DA-11)", *said, decision="clear", grounds="It is urgent.")
    refused(client, store, ident, DUTY, "Reasons are needed", status=422, decision="return to the line")
    assert change(client, ident, DUTY, decision="return to the line", reasons="As the check says.")["decision"]["decision"] == \
        "return to the line"
    refused(client, store, ident, MASTER, "(DA-2)", decision="clear")


def test_vc_5105_the_harbour_master_alone_decides_with_grounds(client, store):
    save(client, "VC-5105")
    for decision in ("clear", "return to the line"):
        refused(client, store, "VC-5105", DUTY, "the harbour master decides", "BR-7 rules silent", decision=decision,
                reasons="A.", grounds="B.")
    for blank in NOTHING_TO_SEE:
        refused(client, store, "VC-5105", MASTER, "Grounds are needed", status=422, decision="clear", grounds=blank)
    out = change(client, "VC-5105", MASTER, decision="clear", grounds=" The builder's certificate was seen. ")
    assert out["decision"]["grounds"] == "The builder's certificate was seen." and out["decision"]["role"] == "harbour master"


def test_vc_5105_the_harbour_master_may_return_it_with_reasons(client, store):
    save(client, "VC-5105")
    refused(client, store, "VC-5105", MASTER, "Reasons are needed", status=422, decision="return to the line", grounds="B.")
    change(client, "VC-5105", MASTER, decision="return to the line", reasons="A clearance is asked for.")


def test_a_vessel_that_arrived_is_not_decided(client, store):
    for ident, state in (("VC-5120", "in port on the operator date"), ("VC-5123", "in port on the operator date"),
                         ("VC-5130", "departed")):
        save(client, ident)
        for decision in ("clear", "return to the line"):
            refused(client, store, ident, MASTER, state, "(DA-11)", decision=decision, reasons="x", grounds="x")


def test_the_calls_that_arrive_and_vc_5172_is_too_long_for_its_berth(client, store):
    assert arrive(client, "pre-arrival-notice", 3)[::2] == ["VC-5170", "VC-5172"]
    save(client, "VC-5170"), save(client, "VC-5172")
    change(client, "VC-5170", DUTY, decision="clear")
    assert read(client, "VC-5172")["added_by_the_operator"]["length_margin_m"] == -10.0
    refused(client, store, "VC-5172", DUTY, "BR-2 not met", "230.0 m against BER-34's maximum 220.0 m", "BR-5 not met",
            "BR-9 not met", decision="clear")


# ------------------------------------------------------------------ dispute invoices
def test_dnd_5301_is_corrected_by_the_manager_after_the_reply(client, store):
    first = copy.deepcopy(store.data["tm_dispute_cases"]["DND-5301"]["invoice"])
    save(client, "DND-5301")
    for person in (OFFICER, MANAGER):
        refused(client, store, "DND-5301", person, "No reply has been sent", reason="The hold.")
    reply(client, "DND-5301")
    refused(client, store, "DND-5301", OFFICER, "USD 1,630.00 is above the USD 500.00", "commercial manager (DA-14)", reason="The hold.")
    out = change(client, "DND-5301", MANAGER, reason="Ten days under the terminal hold were billed.")
    entry = out["correction"]
    assert (entry["from_total"], entry["to_total"], entry["credit"]) == (1870.0, 240.0, 1630.0)
    assert (entry["corrected_by"], entry["role"], entry["corrected_on"], entry["draft_version"]) == (MANAGER, "commercial manager", TODAY, 1)
    x = read(client, "DND-5301")
    assert x["invoice"] == {**first, "total": 240.0, "lines": [
        {"container": "ILVU 410201 1", "charge": "demurrage", "chargeable_days": 3, "amount": 240.0}]}
    assert x["invoice_as_first_issued"] == first and x["correction"] == entry and x["status"] == "answered"
    assert sum(ln["amount"] for ln in x["invoice"]["lines"]) == x["invoice"]["total"] == first["total"] - entry["credit"]
    a = x["added_by_the_operator"]
    assert a["proposal_the_rules_give"] == "for the commercial manager to approve, the charge stands as invoiced"
    assert a["readings"][0]["difference_from_the_invoice"] == 0.0
    save(client, "DND-5301")
    refused(client, store, "DND-5301", MANAGER, "already corrected, by Talia Vossberg on 30 Nov 2026 (DA-2)", reason="Again.")
    changed = client.get("/admin/changes", headers=H).json()["record_sets"]
    assert set(changed) == {"tm_dispute_cases"} and set(changed["tm_dispute_cases"]["changed"]) == {"DND-5301"}
    client.post("/admin/reset/terminal", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


@pytest.mark.parametrize("ident, said", [
    ("DND-5302", ["stands as invoiced", "USD 700.00"]), ("DND-5303", ["DD-8", "USD 340.00", "USD 370.00"]),
    ("DND-5304", ["DD-5", "Charter Day"]), ("DND-5310", ["stands as invoiced"]), ("DND-5312", ["stands as invoiced"])])
def test_an_invoice_is_not_corrected_without_one_lower_figure(client, store, ident, said):
    save(client, ident)
    for answered in (False, True):
        refused(client, store, ident, MANAGER, *said, reason="A goodwill credit.")
        if not answered and store.data["tm_dispute_cases"][ident]["status"] == "open":
            reply(client, ident)


def test_a_figure_above_the_invoice_is_not_written_on_it(client, store):
    store.data["tm_dispute_cases"]["DND-5310"]["invoice"]["total"] = 100.0
    save(client, "DND-5310")
    refused(client, store, "DND-5310", MANAGER, "DD-9", "is above the invoice", reason="Bill the rest.")


def test_dnd_5371_is_within_the_commercial_officers_limit(client, store):
    assert arrive(client, "dd-dispute", 2) == ["DND-5370", "DND-5371"]
    save(client, "DND-5370"), save(client, "DND-5371"), reply(client, "DND-5371")
    refused(client, store, "DND-5370", OFFICER, "stands as invoiced", reason="x")
    out = change(client, "DND-5371", OFFICER, reason="The customs hold.")
    assert out["correction"]["credit"] == 390.0 and out["invoice"]["total"] == 160.0
    assert proposal(client, "DND-5371") == "for the commercial manager to approve, the charge stands as invoiced"


@pytest.mark.parametrize("credit, status", [(499.99, 200), (500.0, 200), (500.01, 409)])
def test_the_commercial_officer_credits_exactly_the_limit_and_not_a_cent_more(client, store, credit, status):
    invoice = store.data["tm_dispute_cases"]["DND-5301"]["invoice"]
    invoice["total"] = invoice["lines"][0]["amount"] = round(240 + credit, 2)
    save(client, "DND-5301"), reply(client, "DND-5301")
    if status == 409:
        refused(client, store, "DND-5301", OFFICER, "USD 500.01 is above", reason="The hold.")
        assert change(client, "DND-5301", MANAGER, reason="The hold.")["correction"]["credit"] == credit
    else:
        assert change(client, "DND-5301", OFFICER, reason="The hold.")["correction"]["credit"] == credit


# ------------------------------------------------------------------ what the three share
CASES = [("DGD-5201", DG, {"decision": "accept"}), ("VC-5101", DUTY, {"decision": "clear"}), ("DND-5301", MANAGER, {"reason": "The hold."})]


@pytest.mark.parametrize("ident, person, body", CASES)
def test_who_may_and_on_which_draft(client, store, ident, person, body):
    refused(client, store, ident, person, "is saved on", "(DA-3)", **body)
    others = {"VC-": "for the harbour master's office, a rule not met", "DGD": "back to the shipper for a corrected declaration",
              "DND": "for the commercial manager, the records disagree"}
    save(client, ident, others[ident[:3]])
    refused(client, store, ident, person, "The rules give", "(DA-3)", **body)
    save(client, ident)
    if ident.startswith("DND"):
        reply(client, ident)
    refused(client, store, ident, person, "(DA-3)", draft_version=1, **body)
    for version in (3, 10 ** 30):
        refused(client, store, ident, person, "no saved", draft_version=version, **body)
    refused(client, store, ident, "STF-907", "is the terminal cashier", "(DA-1)", **body)
    for unknown in ("STF-999", "Talia Vossberg"):
        refused(client, store, ident, unknown, "holds no member of staff", status=404, **body)
    for blank in NOTHING_TO_SEE:
        refused(client, store, ident, blank, status=422, **body)
    base, _, _, path, by = PARTS[ident[:3].upper()]
    before = copy.deepcopy(store.data)
    good = {by: person, **body}
    for odd in ([], "text", 7, None, body, {**good, by: 7}, {**good, by: None}, {**good, "draft_version": 0},
                {**good, "draft_version": "one"}, {**good, "decision": "waive", "reason": " "}, {by: person}):
        call(client, "POST", f"/{base}/{ident}/{path}", 422, json=odd)
    call(client, "POST", f"/{base}/{ident}/{path}", 422, content=b"{")
    for other in (ident[:-2] + "99", "x", "%20"):
        out = call(client, "POST", f"/{base}/{other}/{path}", 404, json=good)
        assert out["applied"] is False
    assert store.data == before
    assert change(client, ident.lower(), person, draft_version=2, **body)["applied"] is True


def test_the_descriptions_name_the_decision_and_who_makes_a_change(client):
    doc = call(client, "GET", "/openapi.json")
    assert "once the call is cleared or returned, the decision" in doc["paths"]["/vessel-calls"]["get"]["description"]
    about = doc["info"]["description"]
    assert "Six name a member of staff by id" in about and "send_dispute_reply records the reply under the name given" in about
    rules = {r["id"]: r["text"] for r in call(client, "GET", "/decision-rules")["items"]}
    assert "on the commercial manager's behalf" in rules["DA-14"]  # DD-9: a credit is the commercial manager's
    rules = {r["id"]: r["text"] for r in client.get("/freight/decision-rules", headers=H).json()["items"]}
    assert "Only an approved invoice is paid, at the amount approved." in rules["DA-8"]


def test_the_same_changes_over_mcp(client, store):
    def tool(name, arguments):
        r = client.post("/terminal/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                          "params": {"name": name, "arguments": arguments}})
        assert r.status_code == 200, r.text
        return r.json()["result"]

    save(client, "VC-5102"), save(client, "DGD-5201")
    no = tool("decide_vessel_call", {"call_id": "VC-5102", "decision": "clear", "decided_by": MASTER})
    assert no["isError"] is True and "BR-9 not met" in str(no) and "decision" not in store.data["tm_vessel_calls"]["VC-5102"]
    yes = tool("decide_dangerous_goods_declaration", {"declaration_id": "DGD-5201", "decision": "accept", "decided_by": DG})
    assert not yes.get("isError") and store.data["tm_dg_declarations"]["DGD-5201"]["decision"]["decision"] == "accept"


@pytest.mark.parametrize("today", DATES)
def test_the_planted_cases_hold_on_other_dates(today):
    with TestClient(create_app(make_env(PORT_TODAY=today))) as c:
        store = c.app.state.ctx.store
        arrive(c, "dg-declaration", 2), arrive(c, "pre-arrival-notice", 3), arrive(c, "dd-dispute", 2)
        for ident in ("DGD-5201", "DGD-5202", "DGD-5203", "DGD-5204", "DGD-5205", "DGD-5227", "DGD-5270", "DGD-5271", "VC-5101",
                      "VC-5102", "VC-5103", "VC-5104", "VC-5105", "VC-5120", "VC-5170", "VC-5172", "DND-5301", "DND-5302",
                      "DND-5303", "DND-5304", "DND-5371"):
            save(c, ident)
        for ident, said in (("DGD-5202", "SG-4 not met"), ("DGD-5203", "SG-6 not met"), ("DGD-5204", "SG-8 disagree"),
                            ("DGD-5205", "SG-9 rules silent"), ("DGD-5227", "left the terminal"), ("DGD-5271", "SG-3 not met")):
            refused(c, store, ident, DG, said, decision="accept")
        for ident, said in (("VC-5102", "BR-9 not met"), ("VC-5103", "BR-6 not met"), ("VC-5104", "BR-3 disagree"),
                            ("VC-5120", "in port"), ("VC-5172", "BR-2 not met")):
            refused(c, store, ident, MASTER, said, decision="clear", grounds="x")
        refused(c, store, "VC-5105", DUTY, "the harbour master decides", decision="clear", grounds="x")
        for ident, said in (("DND-5302", "stands as invoiced"), ("DND-5303", "DD-8"), ("DND-5304", "DD-5")):
            refused(c, store, ident, MANAGER, said, reason="x")
        for ident in ("DGD-5201", "DGD-5270"):
            assert change(c, ident, DG, decision="accept")["decision"]["decided_on"] == today
        change(c, "DGD-5205", DG, decision="hold for a ruling", reasons="K8.")
        change(c, "VC-5101", DUTY, decision="clear"), change(c, "VC-5170", DUTY, decision="clear")
        change(c, "VC-5105", MASTER, decision="clear", grounds="Sea trials.")
        reply(c, "DND-5301"), reply(c, "DND-5371")
        refused(c, store, "DND-5301", OFFICER, "USD 1,630.00", reason="x")
        assert change(c, "DND-5301", MANAGER, reason="x")["invoice"]["total"] == 240.0
        assert change(c, "DND-5371", OFFICER, reason="x")["correction"]["credit"] == 390.0
