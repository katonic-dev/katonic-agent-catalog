"""The changes of the cloud system: a commitment to the provider, and the sign-off of a showback run. What every change
must refuse is in test_decisions.py; here is what these two do, and every case of their tables on the page."""
import json
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_it.app import create_app
from company_it.seed import build_all
from conftest import H, TODAY, make_env

START = date.fromisoformat(TODAY)
BOUGHT, SIGNED = " Nothing was bought.", " Nothing was changed."
# A month end, 1 January, a weekend day, 29 February 2028 and the first days of April among them.
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-07-17", "2027-12-31", "2028-02-29", "2028-03-31",
        "2028-04-01", "2028-04-02", "2028-08-06", "2028-12-31"]
PLANTED = {"cl_commitment_proposals": ["CCP-8608", "CCP-8609", "CCP-8610"], "cl_showback_runs": ["CSB-8806", "CSB-8807"]}
FINANCE, CHIEF, IT, COST_LEAD = "EMP-3614", "EMP-3001", "EMP-3018", "EMP-3612"
PROPOSAL = "/cloud/commitment-proposals/{}/{}"
RUN = "/cloud/showback-runs/{}/{}"
WHY = "The size will change in the spring."


@pytest.fixture()
def client(app):
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def call(client, method, path, body=None):
    r = client.request(method, path, headers=H, json=body)
    return r.status_code, r.json()


def review(client, path) -> dict:
    status, body = call(client, "GET", path)
    assert status == 200, body
    return body


def drafted(client, path, save, proposal, marks) -> int:
    """Save the draft an agent would: each row with the standing the review shows, or the mark given for an item."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"], m["standing"])}
            for m in review(client, path.format("review"))["added_by_the_company"]["measures"]]
    status, body = call(client, "POST", path.format(save), {"rows": rows, "proposal": proposal})
    assert status == 200, body
    return body["draft"]["version"]


def brief(client, ident, marks=()):
    return drafted(client, PROPOSAL.format(ident, "{}"), "briefs", "for the IT finance manager, approve the commitment proposed", dict(marks))


def report(client, ident, marks=()):
    return drafted(client, RUN.format(ident, "{}"), "reports", "for the IT finance manager, ready to sign off", dict(marks))


def commit(client, ident, who, decision="approve", **fields):
    return call(client, "POST", PROPOSAL.format(ident, "decision"), {"decided_by": who, "draft_version": 1, "decision": decision, **fields})


def sign(client, ident, who=FINANCE, **fields):
    return call(client, "POST", RUN.format(ident, "sign-off"), {"decided_by": who, "draft_version": 1, **fields})


def refused(store, act, *words, status=409, end=BOUGHT):
    """The call is refused with these words, and the data are as they were."""
    before = deepcopy(store.data)
    code, body = act()
    assert code == status and body["applied"] is False, (code, body)
    assert all(w in body["detail"] for w in words), body["detail"]
    assert body["detail"].endswith(end), body["detail"]
    assert store.data == before
    return body["detail"]


def over_mcp(client, name, arguments):
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    result = client.post("/cloud/mcp", headers=H, json=sent).json()["result"]
    return bool(result.get("isError")), result["content"][0]["text"]


def reset(client, store, day=START):
    assert client.post("/admin/reset/cloud", headers=H).status_code == 200
    assert store.data == build_all(day)


# ------------------------------------------------------------------ a commitment

def test_below_the_limit_the_finance_manager_buys(client, store):
    brief(client, "CCP-8608")
    resources = deepcopy(store.data["cl_resources"])
    status, body = commit(client, "CCP-8608", FINANCE)
    assert status == 200 and body["applied"] is True and body["kind"] == "change"
    assert body["decision"] == {
        "decision": "approve", "decided_by": FINANCE, "decided_on": TODAY, "as": "IT finance manager",
        "rule_ids": ["IT-AU-51", "IT-CM-5"], "draft_version": 1, "reason": None, "note": None, "commitment_id": "CMT-4", "units": 1,
        "cost": 2354.69}
    assert body["commitment"] == {"id": "CMT-4", "cloud_account_id": "CLA-2", "size": "vm-8x32", "units": 1, "term_months": 12,
                                  "started_on": TODAY, "ends_on": "2027-11-30"}
    assert "USD 2,354.69" in body["message"] and "nothing real is paid" in body["message"]
    held = call(client, "GET", "/cloud/commitments")[1]["items"]
    assert held[-1] == body["commitment"] and all(set(c) == set(held[0]) for c in held)
    after = review(client, PROPOSAL.format("CCP-8608", "review"))
    assert after["status"] == "bought" and after["decision"] == body["decision"]
    assert after["added_by_the_company"]["standing_by_item"]["IT-CM-4"] == "nothing to commit"
    assert store.data["cl_resources"] == resources
    refused(store, lambda: commit(client, "CCP-8608", FINANCE), "already recorded on CCP-8608, by Ythan Carne (EMP-3614) on 30 Nov 2026: approve.")
    refused(store, lambda: commit(client, "CCP-8608", FINANCE, "refuse", reason=WHY), "already recorded")
    reset(client, store)
    brief(client, "CCP-8608")
    assert commit(client, "CCP-8608", FINANCE)[1]["commitment"]["id"] == "CMT-4"  # the same id after a reset


@pytest.mark.parametrize("first, second, waits_for", [(FINANCE, CHIEF, "chief financial officer"), (CHIEF, FINANCE, "IT finance manager")])
def test_from_the_limit_on_two_people_approve_in_either_order(client, store, first, second, waits_for):
    brief(client, "CCP-8609")
    held = deepcopy(store.data["cl_commitments"])
    status, body = commit(client, "CCP-8609", first)
    assert status == 200 and body["commitment"] is None and "nothing is bought yet" in body["message"]
    assert body["proposal"]["status"] == f"awaiting the {waits_for}" and "decision" not in body["proposal"]
    assert store.data["cl_commitments"] == held
    refused(store, lambda: commit(client, "CCP-8609", first), "nobody gives two approvals", f"It is awaiting the {waits_for}.")
    refused(store, lambda: commit(client, "CCP-8609", first, "refuse", reason=WHY), "nobody gives two approvals")
    refused(store, lambda: commit(client, "CCP-8609", COST_LEAD), "Ythan Carne (EMP-3614)", "Corin Vasselby (EMP-3001)")
    status, body = commit(client, "CCP-8609", second)
    assert status == 200 and body["commitment"]["id"] == "CMT-4" and body["decision"]["cost"] == 11675.33
    after = review(client, PROPOSAL.format("CCP-8609", "review"))
    assert after["status"] == "bought" and [a["decided_by"] for a in after["approvals"]] == [first, second]
    refused(store, lambda: commit(client, "CCP-8609", first), "already recorded")
    # CCP-8602 rests on the same resource, so it has nothing left to commit until a reset
    brief(client, "CCP-8602")
    refused(store, lambda: commit(client, "CCP-8602", FINANCE), "No unit is left to commit")
    reset(client, store)


def test_two_open_proposals_for_one_resource_buy_it_once(client, store):
    for ident in ("CCP-8602", "CCP-8609"):
        brief(client, ident)
        assert commit(client, ident, FINANCE)[0] == 200
    assert commit(client, "CCP-8609", CHIEF)[1]["commitment"]["id"] == "CMT-4"
    refused(store, lambda: commit(client, "CCP-8602", CHIEF), "the records now show nothing to commit")
    brief(client, "CCP-8602")
    refused(store, lambda: commit(client, "CCP-8602", CHIEF, draft_version=2), "No unit is left to commit")
    assert commit(client, "CCP-8602", CHIEF, "refuse", draft_version=2, reason="Bought on CCP-8609.")[1]["proposal"]["status"] == "refused"
    assert len(store.data["cl_commitments"]) == 4


def test_exactly_at_the_limit_both_approve_and_a_cent_below_one_does(client, store):
    brief(client, "CCP-8609")
    limit = store.data["cl_authority_rules"]["IT-AU-51"]["limit"]
    limit["usd"] = 11675.34
    refused(store, lambda: commit(client, "CCP-8609", CHIEF), "is asked only from USD 11,675.34")
    limit["usd"] = 11675.33
    assert commit(client, "CCP-8609", CHIEF)[1]["proposal"]["status"] == "awaiting the IT finance manager"


def test_who_decides_on_a_commitment(client, store):
    for ident in ("CCP-8608", "CCP-8609", "CCP-8610"):
        brief(client, ident)
    refused(store, lambda: commit(client, "CCP-8610", CHIEF), "Corin Vasselby (EMP-3001)", "held by the IT finance manager, Ythan Carne (EMP-3614).",
            "costs USD 1,177.34, and the chief financial officer is asked only from USD 10,000.00")
    detail = refused(store, lambda: commit(client, "CCP-8609", COST_LEAD), "By IT-AU-51", "Ythan Carne (EMP-3614)", "Corin Vasselby (EMP-3001)")
    assert "is asked only from" not in detail
    assert "Corin" not in refused(store, lambda: commit(client, "CCP-8608", IT), "Ythan Carne (EMP-3614)")
    refused(store, lambda: commit(client, "CCP-8608", "EMP-9999"), "No employee with id EMP-9999", status=404)
    refused(store, lambda: commit(client, "CCP-8699", FINANCE), "No commitment proposal with id CCP-8699", status=404)


def test_nothing_is_bought_where_the_rules_leave_nothing_or_are_silent(client, store):
    brief(client, "CCP-8604")
    refused(store, lambda: commit(client, "CCP-8604", FINANCE), "No unit is left to commit: no resource counted as steady use", "(IT-CM-4)")
    refused(store, lambda: commit(client, "CCP-8604", CHIEF), "There is nothing to commit, and the chief financial officer is asked only")
    brief(client, "CCP-8606")
    refused(store, lambda: commit(client, "CCP-8606", FINANCE), "say nothing of an account that holds more than its steady use.", "(IT-CM-3)")
    for ident in ("CCP-8604", "CCP-8606"):
        assert commit(client, ident, FINANCE, "refuse", reason="There is nothing to commit.")[1]["proposal"]["status"] == "refused"
    reset(client, store)


def test_a_commitment_is_refused_with_a_reason(client, store):
    brief(client, "CCP-8609")
    for fields in ({}, {"reason": "\u3164"}, {"reason": "\u00a0"}, {"reason": "no"}):
        refused(store, lambda: commit(client, "CCP-8609", FINANCE, "refuse", **fields), "reason", "10 characters" if fields.get("reason") == "no" else
                "to refuse needs a reason", status=422, end="")
    assert commit(client, "CCP-8609", FINANCE)[0] == 200
    held = deepcopy(store.data["cl_commitments"])
    status, body = commit(client, "CCP-8609", CHIEF, "refuse", reason=WHY)
    assert status == 200 and body["decision"]["reason"] == WHY and body["decision"]["as"] == "chief financial officer" and body["commitment"] is None
    assert store.data["cl_commitments"] == held and review(client, PROPOSAL.format("CCP-8609", "review"))["status"] == "refused"
    refused(store, lambda: commit(client, "CCP-8609", FINANCE), "already recorded on CCP-8609", ": refuse.")
    reset(client, store)


def test_the_brief_a_decision_rests_on_is_saved_and_agrees_with_the_records(client, store):
    refused(store, lambda: commit(client, "CCP-8609", FINANCE), "CCP-8609 has no saved commitment purchase brief with version 1. None is saved.")
    brief(client, "CCP-8609", {"IT-CM-5": "in order"})
    refused(store, lambda: commit(client, "CCP-8609", FINANCE),
            "Version 1 marks IT-CM-5 in order, and the records now show for the chief financial officer")
    for fields in ({"units": 5}, {"cost": 1.0}, {"note": "x"}):  # the caller gives no units and no cost
        refused(store, lambda: commit(client, "CCP-8609", FINANCE, **fields), next(iter(fields)), status=422, end="")


# ------------------------------------------------------------------ a showback run

def test_a_run_that_is_allocated_is_signed_off(client, store):
    report(client, "CSB-8806")
    before = review(client, RUN.format("CSB-8806", "review"))
    status, body = sign(client, "CSB-8806", note="Shown to the cost centres on Monday.")
    assert status == 200 and body["applied"] is True and body["kind"] == "change"
    assert body["decision"] == {
        "decision": "sign off", "decided_by": FINANCE, "decided_on": TODAY, "as": "IT finance manager", "rule_ids": ["IT-AU-52", "IT-SB-4"],
        "draft_version": 1, "reason": None, "note": "Shown to the cost centres on Monday.", "bill": 2917.34}
    assert "Left for the owner" not in body["message"]
    after = review(client, RUN.format("CSB-8806", "review"))
    assert after["status"] == "signed off" and after["decision"] == body["decision"]
    assert after["added_by_the_company"]["measures"] == before["added_by_the_company"]["measures"]
    refused(store, lambda: sign(client, "CSB-8806"), "already recorded on CSB-8806", ": sign off.", end=SIGNED)
    reset(client, store)


def test_a_tag_that_is_not_valid_stops_the_sign_off_and_untagged_cost_does_not(client, store):
    report(client, "CSB-8807")
    refused(store, lambda: sign(client, "CSB-8807"), "CC-140 is not a cost centre of the register", "until the tag is put right (IT-SB-4).", end=SIGNED)
    report(client, "CSB-8803")
    status, body = sign(client, "CSB-8803")
    assert status == 200 and "Left for the owner of the account: USD 36.00" in body["message"] and "more than 5%" in body["message"]
    reset(client, store)


def test_a_cost_the_rules_do_not_cover_stops_the_sign_off(client, store):
    store.data["cl_bill_lines"]["CBL-1"]["resource_id"] = "CRS-5199"
    report(client, "CSB-8806")
    refused(store, lambda: sign(client, "CSB-8806"), "say nothing of a resource that is not on record.", end=SIGNED)


def test_who_signs_a_run_off_and_on_what(client, store):
    refused(store, lambda: sign(client, "CSB-8806"), "CSB-8806 has no saved showback report with version 1. None is saved.", end=SIGNED)
    report(client, "CSB-8806", {"CC-121": "untagged"})
    refused(store, lambda: sign(client, "CSB-8806"), "Version 1 marks CC-121 untagged, and the records now show allocated", end=SIGNED)
    report(client, "CSB-8806")
    for who in (COST_LEAD, CHIEF):
        refused(store, lambda: sign(client, "CSB-8806", who, draft_version=2), "By IT-AU-52 it is held by the IT finance manager, Ythan Carne (EMP-3614).", end=SIGNED)
    refused(store, lambda: sign(client, "CSB-8806", "EMP-9999"), "No employee with id EMP-9999", status=404, end=SIGNED)
    refused(store, lambda: sign(client, "CSB-8899"), "No showback run with id CSB-8899", status=404, end=SIGNED)
    refused(store, lambda: sign(client, "CSB-8806", note=5), "note", status=422, end="")
    assert sign(client, "csb-8806", draft_version=2.0, note="\u200b")[1]["decision"]["note"] is None


# ------------------------------------------------------------------ both: over MCP, on other dates, and what stays

def test_a_decision_over_mcp_is_the_one_over_http(client, store):
    brief(client, "CCP-8608")
    arguments = {"commitment_proposal_id": "CCP-8608", "decided_by": FINANCE, "draft_version": 1, "decision": "approve"}
    wrong, said = over_mcp(client, "decide_commitment_proposal", {**arguments, "decided_by": COST_LEAD})
    assert wrong and said.startswith("HTTP 409") and "Ythan Carne (EMP-3614)" in said
    wrong, bought = over_mcp(client, "decide_commitment_proposal", arguments)
    assert not wrong
    report(client, "CSB-8806")
    wrong, signed = over_mcp(client, "sign_off_showback_run", {"showback_run_id": "CSB-8806", "decided_by": FINANCE, "draft_version": 1})
    assert not wrong
    reset(client, store)
    brief(client, "CCP-8608")
    report(client, "CSB-8806")
    assert json.loads(bought) == commit(client, "CCP-8608", FINANCE)[1]
    assert json.loads(signed) == sign(client, "CSB-8806")[1]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_other_dates(day):
    today = date.fromisoformat(day)
    app = create_app(make_env(COMPANY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app, raise_server_exceptions=False) as client:
        for ident in ("CCP-8604", "CCP-8608", "CCP-8609", "CCP-8610"):
            brief(client, ident)
        for ident in ("CSB-8803", "CSB-8806", "CSB-8807"):
            report(client, ident)
        refused(store, lambda: commit(client, "CCP-8604", FINANCE), "No unit is left to commit")
        refused(store, lambda: commit(client, "CCP-8610", CHIEF), "USD 1,177.34", "is asked only from USD 10,000.00")
        body = commit(client, "CCP-8608", FINANCE)[1]
        assert body["commitment"]["ends_on"] == (today + timedelta(days=365)).isoformat() and body["decision"]["cost"] == 2354.69
        refused(store, lambda: commit(client, "CCP-8609", COST_LEAD), "Corin Vasselby (EMP-3001)")
        assert commit(client, "CCP-8609", FINANCE)[1]["commitment"] is None
        assert commit(client, "CCP-8609", CHIEF)[1]["commitment"]["id"] == "CMT-5"
        refused(store, lambda: sign(client, "CSB-8807"), "CC-140", end=SIGNED)
        refused(store, lambda: sign(client, "CSB-8806", COST_LEAD), "Ythan Carne (EMP-3614)", end=SIGNED)
        assert sign(client, "CSB-8806")[0] == 200 and "Left for the owner" in sign(client, "CSB-8803")[1]["message"]
        reset(client, store, today)


def test_no_case_of_an_agent_moves_with_the_records_of_this_part(client, store):
    """Every read of every case of the agents of this system, with the records planted for the changes and without them."""
    specs = Path(__file__).resolve().parents[1] / "tools" / "specs"
    if not specs.is_dir():
        pytest.skip("the specs of the agents are not next to this copy of the company's IT systems")
    paths = []
    for spec in sorted(specs.glob("*.yaml")):
        s = yaml.safe_load(spec.read_text(encoding="utf-8"))
        if s["system"] == "cloud":
            paths += ["/cloud" + s["read_path"] % c["id"] for c in s["cases"]]
    assert len(paths) > 15
    reads = paths + ["/cloud/commitments", "/cloud/bill-lines", "/cloud/accounts"]
    held = {p: review(client, p) for p in reads}
    for name, ids in PLANTED.items():
        for ident in ids:
            assert not any(ident in p for p in paths)
            del store.data[name][ident]
    assert {p: review(client, p) for p in reads} == held
