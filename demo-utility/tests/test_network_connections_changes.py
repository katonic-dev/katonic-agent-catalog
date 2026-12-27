"""The decision on a connection application: every row of the table in scenarios/network-connections.md, every refusal, and
the same answers on other utility dates."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all

HASKETT, CARE = "STF-215", "STF-209"
REASON = "The certificate is to be sent."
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


def decide(client, aid, decision="approve", who=HASKETT, status=200, **extra):
    r = client.post(f"/network/connection-applications/{aid}/decision", headers=H, json={"decision": decision, "decided_by": who, **extra})
    assert r.status_code == status, r.text
    return r.json()


ACT = decide


def read(client, aid):
    r = client.get(f"/network/connection-applications/{aid}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def test_nc_8101_is_approved_once_and_its_load_is_held(client, store):
    rest = copy.deepcopy({k: v for k, v in store.data.items() if k != "nw_connection_applications"})
    measures = read(client, "NC-8101")["added_by_the_utility"]["checklist_measures"]
    done = decide(client, "nc-8101", who=" stf-215 ", note=" Site seen. ")
    assert done["applied"] is True and done["kind"] == "change" and done["application_id"] == "NC-8101"
    assert done["decision"] == {"decision": "approved", "staff_id": HASKETT, "name": "Lorne Haskett", "role": "connections engineer",
                                "on": TODAY, "note": "Site seen."}
    assert done["message"] == ("NC-8101 is approved by Lorne Haskett, connections engineer, on 30 Nov 2026. TX-651 has 149 kVA of "
                               "headroom. Approved applications hold 15 kVA of it (NC-8101, 15 kVA), which leaves 134 kVA. Nothing was "
                               "connected and the network model is unchanged.")
    held = read(client, "NC-8101")
    assert held["status"] == "approved" and held["decision"] == done["decision"]
    assert held["added_by_the_utility"]["checklist_measures"] == measures, "CL-5 measures against the recorded peak load alone"
    assert held["added_by_the_utility"]["approved_loads_on_the_transformer"]["headroom_left_kva"] == 134
    listed = client.get("/network/connection-applications?status=approved", headers=H).json()
    assert [a["id"] for a in listed["items"]] == ["NC-8101"] and listed["items"][0]["decision"] == done["decision"]
    assert client.get("/admin/state", headers=H).json()["counts"]["connection applications awaiting check"] == 4
    assert {k: v for k, v in store.data.items() if k != "nw_connection_applications"} == rest
    for decision in ("approve", "network study", "return to applicant"):
        refused(client, store, 409, "NC-8101", decision, reasons=REASON,
                says=["already decided: approved, by Lorne Haskett on 30 Nov 2026", "(AU-10)"])


def test_nc_8105_exactly_the_headroom_is_approved_and_leaves_nothing(client, store):
    done = decide(client, "NC-8105")
    assert done["approved_loads_on_the_transformer"]["headroom_left_kva"] == 0
    added = read(client, "NC-8104")["added_by_the_utility"]
    assert added["approved_loads_on_the_transformer"]["sentence"] == (
        "TX-653 has 114 kVA of headroom. Approved applications hold 114 kVA of it (NC-8105, 114 kVA), which leaves 0 kVA.")
    assert added["checklist_measures"][4]["facts"]["headroom_kva"] == 114


def test_one_kva_over_the_headroom_is_not_approved_and_may_be_studied(client, store):
    store.data["nw_connection_applications"]["NC-8105"]["load_kva"] = 115
    refused(client, store, 409, "NC-8105", says=["CL-5, not met", "more than the headroom by 1 kVA"])
    assert decide(client, "NC-8105", "network study")["status"] == "sent to a network study"


def test_nc_8102_does_not_fit_and_is_sent_to_a_study(client, store):
    refused(client, store, 409, "NC-8102", says=["NC-8102 cannot be approved: CL-5 stands against it.", "more than the headroom by 170 kVA"])
    done = decide(client, "NC-8102", "Network_Study")
    assert done["status"] == "sent to a network study" and "reasons" not in done["decision"]
    assert "approved_loads_on_the_transformer" not in read(client, "NC-8102")["added_by_the_utility"], "a study holds no load"
    refused(client, store, 409, "NC-8102", says=["already decided: sent to a network study"])


@pytest.mark.parametrize("aid, words", [("NC-8103", "CL-4, not met: NC-8103 does not hold"), ("NC-8104", "CL-6, disagree: NC-8104 asks for")])
def test_an_application_with_an_item_against_it_is_only_returned(client, store, aid, words):
    refused(client, store, 409, aid, says=["cannot be approved", words])
    refused(client, store, 409, aid, "network study", says=["is not ready for a network study", words])
    for blank in (*BLANKS, None):
        refused(client, store, 422, aid, "return to applicant", reasons=blank, says=["no reasons are given"])
    done = decide(client, aid, "return to applicant", reasons=f" {REASON} ")
    assert done["status"] == "returned to the applicant" and done["decision"]["reasons"] == REASON
    assert "approved_loads_on_the_transformer" not in read(client, aid)["added_by_the_utility"]


def test_two_arrivals_on_one_transformer_and_the_second_no_longer_fits(client, store):
    arrive(client, "connection-application", 6)
    refused(client, store, 409, "NC-8153", "network study", says=["needs no network study: its load fits", "34 kVA of headroom left"])
    assert decide(client, "NC-8153")["approved_loads_on_the_transformer"]["headroom_left_kva"] == 34
    text = refused(client, store, 409, "NC-8156")
    assert text == ("NC-8156 cannot be approved: TX-641 has 79 kVA of headroom. Approved applications hold 45 kVA of it (NC-8153, 45 kVA), "
                    "which leaves 34 kVA. The load asked, 45 kVA, is more than that by 11 kVA. A connections engineer approves a load "
                    "within the headroom that approved applications have left. (AU-6) Nothing was changed.")
    assert read(client, "NC-8156")["added_by_the_utility"]["standing_by_item"]["CL-5"] == "met"
    assert decide(client, "NC-8156", "network study")["status"] == "sent to a network study"


@pytest.mark.parametrize("load, status", [(34, 200), (35, 409)])
def test_a_load_exactly_equal_to_what_is_left_fits(client, store, load, status):
    arrive(client, "connection-application", 6)
    decide(client, "NC-8153")
    store.data["nw_connection_applications"]["NC-8156"]["load_kva"] = load
    decide(client, "NC-8156", status=status)


def test_a_load_or_a_transformer_not_given_is_neither_approved_nor_studied(client, store):
    rec = store.data["nw_connection_applications"]["NC-8101"]
    rec["supplying_transformer_id"] = None
    refused(client, store, 409, "NC-8101", says=["CL-5, not stated"])
    refused(client, store, 409, "NC-8101", "network study", says=["needs a network study cannot be told"])
    rec["supplying_transformer_id"], rec["load_kva"] = "TX-651", None
    refused(client, store, 409, "NC-8101", says=["CL-3 and CL-5 stand against it"])
    refused(client, store, 409, "NC-8101", "network study", says=["CL-3, not stated"])
    decide(client, "NC-8101", "return to applicant", reasons=REASON)


def test_who_decides_and_the_saved_check_it_rests_on(client, store):
    for blank in BLANKS:
        refused(client, store, 422, "NC-8101", who=blank, says=["no staff id is given"])
    refused(client, store, 404, "NC-8101", who="STF-299", says=["STF-299"])
    refused(client, store, 409, "NC-8101", who=CARE, says=["care agent", "This is for the connections engineer."])
    refused(client, store, 404, "NC-8199", says=["No connection application with id NC-8199."])
    refused(client, store, 409, "NC-8101", draft_version=1, says=["NC-8101 has no saved check with version 1."])
    saved = client.post("/network/connection-applications/NC-8101/checks", headers=H, json={
        "rows": [{"check": "CL-1", "what_the_application_shows": "Held.", "mark": "met"}],
        "proposal": "for the connections engineer, complete"})
    assert saved.status_code == 200
    assert decide(client, "NC-8101", draft_version=1)["decision"]["check_version"] == 1


def test_odd_input_is_refused_and_never_an_error_of_the_service(client, store):
    good = {"decision": "approve", "decided_by": HASKETT}
    odd_input(client, store, "/network/connection-applications/NC-8101/decision", good, [
        {"decided_by": HASKETT}, {"decision": "approve"}, *({**good, **x} for x in (
            {"decision": "reject"}, {"decision": None}, {"decided_by": None}, {"decided_by": 215}, {"reasons": 5}))], "NC-8101")


def test_the_rules_read_names_who_decides(client):
    body = client.get("/network/decision-rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ["AU-6", "AU-10"] and [p["id"] for p in body["staff"]] == [HASKETT]


def test_the_change_is_listed_works_over_mcp_and_reset_puts_it_back(client, store):
    text, wrong = mcp(client, "network", "decide_connection_application", application_id="NC-8102", decision="approve", decided_by=HASKETT)
    assert wrong and "Nothing was changed." in text
    assert mcp(client, "network", "decide_connection_application", application_id="NC-8101", decision="approve", decided_by=HASKETT)[1] is False
    body = client.get("/admin/changes", headers=H).json()
    assert body["changed_by"] == {"network": ["nw_connection_applications"]}
    assert body["record_sets"]["nw_connection_applications"]["changed"] == {"NC-8101": ["decision", "status"]}
    op = client.get("/network/openapi.json").json()["paths"]["/connection-applications/{application_id}/decision"]["post"]
    assert op["x-effect"] == "change"
    client.post("/admin/reset/network", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


@pytest.mark.parametrize("day", DATES)
def test_the_cases_stand_on_other_utility_dates(day):
    app = create_app(make_env(UTILITY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as c:
        assert decide(c, "NC-8101")["decision"]["on"] == day
        assert decide(c, "NC-8105")["approved_loads_on_the_transformer"]["headroom_left_kva"] == 0
        refused(c, store, 409, "NC-8102", says=["CL-5"])
        decide(c, "NC-8102", "network study")
        for aid, item in (("NC-8103", "CL-4"), ("NC-8104", "CL-6")):
            refused(c, store, 409, aid, says=[item])
            decide(c, aid, "return to applicant", reasons=REASON)
        arrive(c, "connection-application", 6)
        decide(c, "NC-8153")
        refused(c, store, 409, "NC-8156", says=["leaves 34 kVA"])
