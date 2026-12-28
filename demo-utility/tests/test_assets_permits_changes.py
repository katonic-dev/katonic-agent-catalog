"""The permit issued or refused on a contractor's request: every row of the table in scenarios/assets-permits.md, every
refusal, and the same answers on other utility dates."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all

STAVRIN, PASK = "STF-216", "STF-217"
REASON = "The gap is to be closed first."
BLANKS = ("", " ", "\t\n", "\u00a0", "\u200b", "-")
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-10-10", "2028-01-01", "2028-02-29",
         "2028-03-05", "2028-04-02", "2028-06-22", "2028-08-31", "2028-12-31"]


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


def refused(client, store, status, *args, says=(), **kwargs):
    """The call is refused, and neither the data nor a counter differs after it."""
    before = copy.deepcopy((store.data, store.counters))
    body = ACT(client, *args, status=status, **kwargs)
    assert (store.data, store.counters) == before and body["applied"] is False
    for words in says:
        assert words in body["detail"], body["detail"]
    assert body["detail"].startswith("The request is not valid.") or body["detail"].endswith("Nothing was changed.")
    return body["detail"]


def arrive(client, kind, n=1):
    return [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(n)][-1]


def mcp(client, system, name, **arguments):
    reply = client.post(f"/{system}/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                           "params": {"name": name, "arguments": arguments}}).json()
    return json.dumps(reply), reply["result"].get("isError", False)


def odd_input(client, store, url, good, odd, held):
    """Every odd body answers 422, half a character too; an unknown id 404; no key 401. Nothing changes."""
    before = copy.deepcopy((store.data, store.counters))
    for body in [[], "yes", None, 7, {}, *odd, *({**good, **x} for x in (
            {"draft_version": 0}, {"draft_version": -1}, {"draft_version": 1.5}, {"draft_version": "one"}, {"note": ["x"]},
            {"status": "done"}))]:
        assert client.post(url, headers=H, json=body).status_code == 422, body
    assert client.post(url, headers=H, json={**good, "draft_version": 10 ** 30}).status_code == 409
    raw = json.dumps({**good, "note": "a@b"}).replace("@", "\\ud800")
    assert client.post(url, headers={**H, "Content-Type": "application/json"}, content=raw).status_code == 422
    assert client.post(url, json=good).status_code == 401
    for ident in ("%00", "x" * 500, "%C2%A0", held.split("-")[1]):
        assert client.post(url.replace(held, ident), headers=H, json=good).status_code == 404, ident
    assert (store.data, store.counters) == before


def decide(client, rid, decision="issue", who=STAVRIN, status=200, **extra):
    r = client.post(f"/assets/permit-requests/{rid}/permit", headers=H, json={"decision": decision, "decided_by": who, **extra})
    assert r.status_code == status, r.text
    return r.json()


ACT = decide
CASES = {"PRQ-5102": ["PW-1, the low voltage board of TX-633, Weir Lane, gap: ISL-6103", "PW-1, FUS-1222, Weir Lane, gap: No isolation is recorded"],
         "PRQ-5103": ["PW-2, permit holder CW-1105, gap: CW-1105, Rhona Sallis", "PW-3, CW-1106, gap: CW-1106, Benno Kett, holds no card"],
         "PRQ-5104": ["PW-3, CW-1109, cannot be told: The assets system holds no competency record of CW-1109"]}


def read(client, rid):
    return client.get(f"/assets/permit-requests/{rid}", headers=H).json()


def test_prq_5101_a_card_that_expires_on_the_day_is_in_date_and_the_permit_is_issued_once(client, store):
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "am_permit_requests"})
    before = read(client, "PRQ-5101")
    done = decide(client, "prq-5101", who=" stf-216 ", note=" Briefed. ")
    assert done["applied"] is True and done["kind"] == "change" and done["status"] == "permit issued"
    assert done["permit"] == {"id": "PTW-5101", "permit_holder_id": "CW-1101", "worker_ids": ["CW-1102", "CW-1103"],
                              "work_starts_on": "2026-12-05"}
    assert done["decision"] == {"decision": "permit issued", "staff_id": STAVRIN, "name": "Tilda Stavrin", "role": "permit issuer",
                                "on": TODAY, "note": "Briefed."}
    assert done["message"] == ("Permit PTW-5101 is issued for PRQ-5101 by Tilda Stavrin, permit issuer, on 30 Nov 2026, for work that "
                               "starts on 5 Dec 2026. No isolation was changed.")
    after = read(client, "PRQ-5101")
    assert after["permit"] == done["permit"] and after["added_by_the_utility"] == before["added_by_the_utility"]
    assert [r["id"] for r in client.get("/assets/permit-requests?status=permit issued", headers=H).json()["items"]] == ["PRQ-5101"]
    assert client.get("/admin/state", headers=H).json()["counts"]["permit requests awaiting check"] == 3
    assert {k: v for k, v in store.data.items() if k != "am_permit_requests"} == others
    for decision in ("issue", "refuse"):
        refused(client, store, 409, "PRQ-5101", decision, reasons=REASON, says=["already decided: permit issued, by Tilda Stavrin", "(AU-10)"])


def test_a_card_that_expires_the_day_before_the_start_is_a_gap(client, store):
    card = store.data["am_contractor_workers"]["CW-1103"]["cards"][1]
    assert card["expires_on"] == "2026-12-05"
    card["expires_on"] = "2026-12-04"
    refused(client, store, 409, "PRQ-5101", says=["PW-3, CW-1103, gap:", "expired on 4 Dec 2026"])


@pytest.mark.parametrize("rid", CASES)
def test_a_request_with_a_gap_or_a_check_that_cannot_be_told_gets_no_permit(client, store, rid):
    text = refused(client, store, 409, rid, says=[f"No permit can be issued for {rid}.", "(AU-7)", *CASES[rid]])
    sentences = {m["check"]: m["sentence"] for m in read(client, rid)["added_by_the_utility"]["check_measures"] if m["standing"] != "in place"}
    assert len(sentences) == len(CASES[rid]) and all(s in text for s in sentences.values())
    for blank in (*BLANKS, None):
        refused(client, store, 422, rid, "refuse", reasons=blank, says=["no reasons are given"])
    done = decide(client, rid, "Refuse", reasons=REASON)
    assert done["status"] == "permit refused" and "permit" not in done and "permit" not in read(client, rid)
    assert done["message"].endswith("No permit was issued.")
    refused(client, store, 409, rid, says=["already decided: permit refused"])


def test_a_method_statement_not_approved_or_not_named_stands_in_the_way(client, store):
    rec = store.data["am_permit_requests"]["PRQ-5101"]
    rec["method_statement"]["approved_by_the_utility"] = False
    refused(client, store, 409, "PRQ-5101", says=["PW-4, method statement, gap"])
    rec["method_statement"] = None
    refused(client, store, 409, "PRQ-5101", says=["PW-4, method statement, cannot be told"])


def test_who_decides_and_the_saved_check_it_rests_on(client, store):
    for blank in BLANKS:
        refused(client, store, 422, "PRQ-5101", who=blank, says=["no staff id is given"])
    refused(client, store, 404, "PRQ-5101", who="STF-299", says=["STF-299"])
    refused(client, store, 409, "PRQ-5101", who=PASK, says=["work planner", "This is for the permit issuer."])
    refused(client, store, 404, "PRQ-5199", says=["No permit request with id PRQ-5199."])
    refused(client, store, 409, "PRQ-5101", draft_version=1, says=["PRQ-5101 has no saved permit check with version 1."])
    saved = client.post("/assets/permit-requests/PRQ-5101/checks", headers=H, json={
        "rows": [{"check": "PW-1, a point", "what_the_records_show": "Shows.", "rule": "PW-1", "mark": "in place"}],
        "proposal": "for the permit issuer, no gap found"})
    assert saved.status_code == 200
    assert decide(client, "PRQ-5101", draft_version=1)["decision"]["check_version"] == 1


def test_odd_input_is_refused_and_never_an_error_of_the_service(client, store):
    good = {"decision": "issue", "decided_by": STAVRIN}
    odd_input(client, store, "/assets/permit-requests/PRQ-5101/permit", good, [
        {"decided_by": STAVRIN}, {"decision": "issue"}, *({**good, **x} for x in (
            {"decision": "approve"}, {"decision": None}, {"decided_by": None}, {"decided_by": 216}, {"reasons": {}}))], "PRQ-5101")


def test_the_change_is_listed_works_over_mcp_and_reset_puts_it_back(client, store):
    text, wrong = mcp(client, "assets", "issue_contractor_permit", request_id="PRQ-5104", decision="issue", decided_by=STAVRIN)
    assert wrong and "Nothing was changed." in text
    assert mcp(client, "assets", "issue_contractor_permit", request_id="PRQ-5101", decision="issue", decided_by=STAVRIN)[1] is False
    body = client.get("/admin/changes", headers=H).json()
    assert body["changed_by"] == {"assets": ["am_permit_requests"]}
    assert body["record_sets"]["am_permit_requests"]["changed"] == {"PRQ-5101": ["decision", "permit", "status"]}
    op = client.get("/assets/openapi.json").json()["paths"]["/permit-requests/{request_id}/permit"]["post"]
    assert op["x-effect"] == "change"
    client.post("/admin/reset/assets", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


@pytest.mark.parametrize("day", DATES)
def test_the_cases_stand_on_other_utility_dates(day):
    app = create_app(make_env(UTILITY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as c:
        assert decide(c, "PRQ-5101")["decision"]["on"] == day
        for rid, words in CASES.items():
            refused(c, store, 409, rid, says=words)
            decide(c, rid, "refuse", reasons=REASON)
