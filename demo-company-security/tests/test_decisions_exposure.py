"""The changes of the exposure management system: an exception request approved or refused, a fix shortlist accepted, the
result of a retest recorded. Every case of the page scenarios/exposure-decisions.md is here."""
import copy
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from company_security.seed_common import long_date
from conftest import H, TODAY, make_env

SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
LEAD, HEAD, OTHER = "EMP-3708", "EMP-3700", "EMP-3701"
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
WHY = "The control does not cover the service."
REVIEW, RANKING, TRACKED = "/exposure/exception-requests/%s/review", "/exposure/scan-runs/%s/ranking", "/exposure/test-reports/%s/findings"
# A month end, a new year, a weekend day, a leap day, the first days of April, and the ends of the range.
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31", "2028-01-01",
        "2028-02-29", "2028-03-01", "2028-04-02", "2028-06-30", "2028-12-30", "2028-12-31"]


def start(day=TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def measures(client, path, ident) -> list:
    return client.get(path % ident, headers=H).json()["added_by_the_company"]["measures"]


def save(client, read, drafts, ident, proposal, **marks) -> int:
    """Save a draft as the agent writes it, each row from the read. `marks` puts another mark on an item."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in measures(client, read, ident)]
    r = client.post(drafts % ident, headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def memo(client, ident, **marks) -> int:
    return save(client, REVIEW, "/exposure/exception-requests/%s/memos", ident,
                "for the head of information security, grant the exception to the proposed expiry date, or refuse it", **marks)


def shortlist(client, ident="SESR-5105", **marks) -> int:
    return save(client, RANKING, "/exposure/scan-runs/%s/shortlists", ident,
                "for the vulnerability management lead, every finding goes to the normal cycle", **marks)


def call(client, path, body) -> tuple:
    r = client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    said = r.json()
    assert said["applied"] is (r.status_code == 200), r.text
    return r.status_code, said if said["applied"] else said["detail"]


def decide(client, ident, by, decision="approve", version=1, **more):
    return call(client, f"/exposure/exception-requests/{ident}/decision",
                {"decided_by": by, "decision": decision, "draft_version": version, **more})


def accept(client, by=LEAD, version=1, run="SESR-5105", **more):
    return call(client, f"/exposure/scan-runs/{run}/shortlists/{version}/accept", {"decided_by": by, **more})


def retest(client, finding="SEPF-9401", by=LEAD, on=TODAY, result="passed", report="SEPT-904", **more):
    return call(client, f"/exposure/test-reports/{report}/findings/{finding}/retest",
                {"decided_by": by, "retested_on": on, "result": result, **more})


def refused(store, act, closing, *words, status=409):
    """The call is refused with these words, and the data of the store is what it was."""
    before = copy.deepcopy(store.data), copy.deepcopy(store.counters)
    got, said = act()
    assert got == status, said
    assert (store.data, store.counters) == before
    for w in words:
        assert w in said, (w, said)
    if status != 422:
        assert said.endswith(" " + closing), said
    return said


GRANTED, ACCEPTED, RECORDED = "Nothing was granted.", "Nothing was accepted.", "Nothing was recorded."


# ------------------------------------------------------------------ decide_exception_request

def test_the_lead_grants_an_exception_exactly_at_the_limit(client, store):
    memo(client, "SEXR-9405")
    refused(store, lambda: decide(client, "SEXR-9405", OTHER), GRANTED, "Corentin Hosking (EMP-3701), security operations lead, "
            "does not hold this decision. By SE-AU-21 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708).")
    refused(store, lambda: decide(client, "SEXR-9405", HEAD), GRANTED, "Ewart Trounson (EMP-3708)")  # no critical system
    status, said = decide(client, "SEXR-9405", LEAD, note="Seen with the owner.")
    assert status == 200 and said["granted"] is True and said["approvals_awaited"] == []
    assert said["message"].startswith("SEXR-9405 is granted to 27 Feb 2027 in the simulated company, approved by Ewart Trounson (EMP-3708).")
    held = store.data["ex_exception_requests"]["SEXR-9405"]
    assert said["decision"] == held["decision"] == {
        "decision": "approve", "decided_by": LEAD, "decided_on": TODAY, "as": "vulnerability management lead", "rule_ids": ["SE-AU-21"],
        "draft_version": 1, "reason": None, "note": "Seen with the owner.", "granted_to": "2027-02-27"}
    assert len(held["approvals"]) == 1 and held["status"] == "granted"
    read = client.get(REVIEW % "SEXR-9405", headers=H).json()
    assert read["decision"] == held["decision"] and read["approvals"] == held["approvals"] and read["status"] == "granted"
    for by, decision in ((LEAD, "approve"), (HEAD, "refuse"), (OTHER, "approve")):
        refused(store, lambda: decide(client, "SEXR-9405", by, decision, reason=WHY), GRANTED,
                "A decision is already recorded on SEXR-9405, by Ewart Trounson (EMP-3708) on 30 Nov 2026: approve.")
    assert client.post("/admin/reset/exposure", headers=H).json()["applied"] is True
    assert store.data == start()


def test_one_day_over_the_limit_is_not_approved_and_may_be_refused(client, store):
    memo(client, "SEXR-9406")
    for by in (LEAD, HEAD):
        refused(store, lambda: decide(client, "SEXR-9406", by), GRANTED, "SEXR-9406 cannot be approved. SE-EX-3 is not met: ",
                "91 days from the request, but a severity score of 8.8 allows at most 90 days")
    status, said = decide(client, "SEXR-9406", LEAD, "refuse", reason=WHY)
    assert status == 200 and said["granted"] is False and said["decision"]["reason"] == WHY and "granted_to" not in said["decision"]
    assert store.data["ex_exception_requests"]["SEXR-9406"]["status"] == "refused" and "approvals" not in said["exception_request"]


@pytest.mark.parametrize("ident, rules", [("SEXR-9402", ["SE-EX-2", "SE-EX-3"]), ("SEXR-9403", ["SE-EX-1", "SE-EX-4", "SE-EX-5", "SE-EX-6"])])
def test_each_rule_not_met_is_quoted(client, store, ident, rules):
    memo(client, ident)
    sentences = {m["item"]: m["sentence"] for m in measures(client, REVIEW, ident)}
    said = refused(store, lambda: decide(client, ident, LEAD), GRANTED, *(f"{r} is not met: {sentences[r]}" for r in rules))
    assert re.findall(r"(SE-EX-\d) is not met", said) == rules


def test_a_critical_system_needs_two_approvals_by_two_people(client, store):
    memo(client, "SEXR-9408")
    refused(store, lambda: decide(client, "SEXR-9408", OTHER), GRANTED, "By SE-AU-21 it is held by the vulnerability management lead, "
            "Ewart Trounson (EMP-3708), and by SE-AU-22 it is held by the head of information security, Isaura Penhaligon (EMP-3700).")
    status, said = decide(client, "SEXR-9408", LEAD)
    assert status == 200 and said["granted"] is False and said["approvals_awaited"] == ["head of information security"]
    assert "SEAS-4 ERP database server is a critical system" in said["message"]
    held = store.data["ex_exception_requests"]["SEXR-9408"]
    assert "decision" not in held and held["status"] == "approved in part"
    assert client.get(REVIEW % "SEXR-9408", headers=H).json()["approvals"] == held["approvals"]
    for decision in ("approve", "refuse"):
        refused(store, lambda: decide(client, "SEXR-9408", LEAD, decision, reason=WHY), GRANTED,
                "Ewart Trounson (EMP-3708) gave an approval of SEXR-9408 on 30 Nov 2026, and each approval is given by another person.")
    status, said = decide(client, "SEXR-9408", HEAD)
    assert status == 200 and said["granted"] is True and said["decision"]["granted_to"] == "2027-02-27"
    assert said["decision"]["rule_ids"] == ["SE-AU-21", "SE-AU-22"] and [a["decided_by"] for a in held["approvals"]] == [LEAD, HEAD]
    assert "approved by Ewart Trounson (EMP-3708) and Isaura Penhaligon (EMP-3700)" in said["message"]
    refused(store, lambda: decide(client, "SEXR-9408", HEAD), GRANTED, "already recorded")
    client.post("/admin/reset/exposure", headers=H)
    assert store.data == start()


def test_the_two_approvals_come_in_either_order(client):
    memo(client, "SEXR-9408")
    assert decide(client, "SEXR-9408", HEAD)[1]["approvals_awaited"] == ["vulnerability management lead"]
    assert decide(client, "SEXR-9408", LEAD)[1]["granted"] is True


def test_the_head_refuses_after_the_first_approval_with_a_reason(client, store):
    memo(client, "SEXR-9407")
    assert decide(client, "SEXR-9407", LEAD)[1]["granted"] is False
    for reason in ({}, *({"reason": b} for b in BLANKS)):
        refused(store, lambda: decide(client, "SEXR-9407", HEAD, "refuse", **reason), GRANTED, "to refuse needs a reason", status=422)
    status, said = decide(client, "SEXR-9407", HEAD, "refuse", reason=WHY)
    held = store.data["ex_exception_requests"]["SEXR-9407"]
    assert status == 200 and said["granted"] is False and held["decision"]["decision"] == "refuse" and held["decision"]["as"] == "head of information security"
    assert [a["decided_by"] for a in held["approvals"]] == [LEAD] and held["status"] == "refused"


def test_nobody_approves_their_own_exception(client, store):
    store.data["ex_exception_requests"]["SEXR-9405"]["requested_by"] = LEAD
    store.data["ex_assets"]["SEAS-12"]["owner_id"] = LEAD
    memo(client, "SEXR-9405")
    refused(store, lambda: decide(client, "SEXR-9405", LEAD), GRANTED, "(EMP-3708) asked for SEXR-9405, and nobody decides on their own "
            "request (SE-AU-1). Their line manager decides: Isaura Penhaligon (EMP-3700).")
    status, said = decide(client, "SEXR-9405", HEAD)
    assert status == 200 and said["granted"] is True and said["decision"]["rule_ids"] == ["SE-AU-21", "SE-AU-1"]


def test_an_exception_rests_on_a_saved_memo_that_still_agrees(client, store):
    refused(store, lambda: decide(client, "SEXR-9405", LEAD), GRANTED, "SEXR-9405 has no saved exception review memo with version 1. None is saved.")
    memo(client, "SEXR-9405", SE_EX_3="not met")
    refused(store, lambda: decide(client, "SEXR-9405", LEAD), GRANTED, "Version 1 marks SE-EX-3 not met, and the records now show met: ")
    memo(client, "SEXR-9405")
    refused(store, lambda: decide(client, "SEXR-9405", LEAD, version=3), GRANTED, "The saved versions are 1 and 2.")
    store.data["ex_known_exploited"]["SEKE-99"] = {"id": "SEKE-99", "vulnerability_id": "SEVU-4113", "added_on": TODAY}
    refused(store, lambda: decide(client, "SEXR-9405", LEAD, version=2), GRANTED, "Version 2 marks SE-EX-1 met, and the records now show not met")
    del store.data["ex_known_exploited"]["SEKE-99"]
    assert decide(client, "SEXR-9405", LEAD, version=2.0)[0] == 200


# ------------------------------------------------------------------ accept_fix_shortlist

def test_a_shortlist_is_accepted_and_its_due_dates_are_counted(client, store):
    shortlist(client)
    refused(store, lambda: accept(client, HEAD), ACCEPTED, "By SE-AU-24 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708).")
    status, said = accept(client, note="As drafted.")
    assert status == 200 and said["shortlist_id"] == "SESL-5991"
    assert said["accepted_shortlist"] == store.data["ex_accepted_shortlists"]["SESL-5991"] == {
        "id": "SESL-5991", "scan_run_id": "SESR-5105", "accepted_on": TODAY, "accepted_by": LEAD, "status": "accepted; requests not yet raised",
        "findings": [{"finding_id": f, "rank": r} for f, r in (("SEF-5211", "fix next"), ("SEF-5222", "no fix published"),
                                                              ("SEF-5212", "fix in cycle"), ("SEF-5213", "fix in cycle"))]}
    requests = {m["item"]: m for m in measures(client, "/exposure/accepted-shortlists/%s/requests", "SESL-5991")}
    assert len(requests) == 3 and "due 14 Dec 2026, 14 days after acceptance" in requests["EMP-3014"]["sentence"]
    assert requests["EMP-3033"]["standing"] == "workaround to agree"
    run = client.get(RANKING % "SESR-5105", headers=H).json()
    assert run["status"] == "shortlist accepted as SESL-5991" and run["decision"] == said["decision"]
    assert said["decision"]["shortlist_id"] == "SESL-5991" and said["decision"]["draft_version"] == 1
    shortlist(client)
    for version in (1, 2):
        refused(store, lambda: accept(client, version=version), ACCEPTED, "The fix shortlist of SESR-5105 is already accepted as SESL-5991, "
                "by Ewart Trounson (EMP-3708) on 30 Nov 2026.")
    client.post("/admin/reset/exposure", headers=H)
    assert store.data == start() and store.counters == {}
    shortlist(client)
    assert accept(client)[1]["shortlist_id"] == "SESL-5991"  # the numbers start again


def test_a_run_accepted_at_the_start_is_not_accepted_again(client, store):
    for n in (1, 2, 3, 4):
        shortlist(client, f"SESR-510{n}")
        refused(store, lambda: accept(client, run=f"SESR-510{n}"), ACCEPTED, f"already accepted as SESL-530{n}, by Ewart Trounson (EMP-3708)")


def test_a_run_that_arrives_is_accepted_beside_the_shortlists_that_arrive(client, store):
    run = client.post("/admin/simulate/scan-run", headers=H).json()["item_id"]
    client.post("/admin/simulate/shortlist-accepted", headers=H)
    shortlist(client, run)
    assert accept(client, run=run)[1]["shortlist_id"] == "SESL-5991" and "SESL-5901" in store.data["ex_accepted_shortlists"]


def test_a_shortlist_that_ranks_a_finding_wrongly_or_leaves_one_out_is_refused(client, store):
    shortlist(client, SEF_5212="fix first")
    refused(store, lambda: accept(client), ACCEPTED, "Version 1 marks SEF-5212 fix first, and the records now show fix in cycle: ")
    refused(store, lambda: accept(client, version=2), ACCEPTED, "SESR-5105 has no saved fix shortlist with version 2. The saved versions are 1.")
    drafts = store.data["ex_scan_runs"]["SESR-5105"]["shortlist_drafts"]
    shortlist(client)
    left = drafts[1]["rows"].pop()
    refused(store, lambda: accept(client, version=2), ACCEPTED, "Version 2 has no row on SEF-5213")
    drafts[1]["rows"] += [left, {**left, "item": "SEF-5201 Another finding"}]
    refused(store, lambda: accept(client, version=2), ACCEPTED, 'Version 2 has a row on "SEF-5201 Another finding"')


# ------------------------------------------------------------------ record_retest_result

def test_a_retest_that_passed_closes_the_finding(client, store):
    refused(store, lambda: retest(client, by=OTHER), RECORDED, "By SE-AU-23 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708).")
    status, said = retest(client, note="Seen in the test log.")
    assert status == 200 and said["finding"] == store.data["ex_pentest_findings"]["SEPF-9401"]
    assert said["decision"]["result"] == "passed" and said["finding"]["retested_on"] == TODAY
    now = {m["item"]: m for m in measures(client, TRACKED, "SEPT-904")}["SEPF-9401"]
    assert now["standing"] == "closed" and "The retest of 30 Nov 2026 passed." in now["sentence"]
    for result in ("passed", "failed"):
        refused(store, lambda: retest(client, result=result, reason=WHY), RECORDED, "The retest of SEPF-9401 is already recorded, made on 30 Nov 2026: passed.")
    client.post("/admin/reset/exposure", headers=H)
    assert store.data == start()


def test_a_retest_that_failed_reopens_the_finding_and_says_what_was_found(client, store):
    for reason in ({}, *({"reason": b} for b in BLANKS), {"reason": "still"}):
        refused(store, lambda: retest(client, result="failed", **reason), RECORDED, "reason", status=422)
    status, said = retest(client, result="failed", reason="Another planner's list still opens by its number.")
    assert status == 200 and "open again" in said["message"] and said["decision"]["reason"].startswith("Another planner")
    now = {m["item"]: m for m in measures(client, TRACKED, "SEPT-904")}["SEPF-9401"]
    assert now["standing"] == "retest failed" and "The retest of 30 Nov 2026 failed" in now["sentence"]
    refused(store, lambda: retest(client), RECORDED, "already recorded, made on 30 Nov 2026: failed.")


def test_a_retest_is_made_from_the_day_the_ticket_closed_to_the_company_date(client, store):
    refused(store, lambda: retest(client, on="2026-11-25"), RECORDED, "The retest of 25 Nov 2026 is before the fix ticket SEPK-531 closed, on 26 Nov 2026")
    refused(store, lambda: retest(client, on="2026-12-01"), RECORDED, "is after the company date, 30 Nov 2026")
    for bad in ("2026-11-31", "30 Nov 2026", "", None, 5, True, "2026-11-30T10:00"):
        refused(store, lambda: retest(client, on=bad), RECORDED, "body.retested_on", status=422)
    assert retest(client, on="2026-11-26")[0] == 200


def test_a_finding_that_is_not_ready_for_retest_is_refused(client, store):
    refused(store, lambda: retest(client, "SEPF-9402"), RECORDED, "SEPF-9402 is not ready for retest (SE-PT-4). ", "fix ticket SEPK-532 in progress")
    refused(store, lambda: retest(client, "SEPF-9403"), RECORDED, "SEPF-9403 is not ready for retest (SE-PT-1). ", "has no owner; no fix ticket linked")
    refused(store, lambda: retest(client, "SEPF-9102", report="SEPT-901"), RECORDED, "SE-PT-4", "Overdue by 15 days")
    for finding, report, result in (("SEPF-9104", "SEPT-901", "passed"), ("SEPF-9202", "SEPT-902", "failed")):  # recorded at the start
        refused(store, lambda: retest(client, finding, report=report), RECORDED, f"The retest of {finding} is already recorded", f": {result}.")
    for finding in ("SEPF-9999", "SEPF-9101"):  # not held, and of another report
        refused(store, lambda: retest(client, finding), RECORDED, f"No test finding with id {finding}. The report SEPT-904 holds no finding", status=404)


# ------------------------------------------------------------------ every change of the system

RIGHT = [("decide_exception_request", {"request_id": "SEXR-9405"}, "/exposure/exception-requests/{request_id}/decision",
          {"decided_by": LEAD, "draft_version": 1, "decision": "approve", "reason": WHY, "note": "A note."}, GRANTED),
         ("accept_fix_shortlist", {"scan_run_id": "SESR-5105", "version": 1}, "/exposure/scan-runs/{scan_run_id}/shortlists/{version}/accept",
          {"decided_by": LEAD, "note": "A note."}, ACCEPTED),
         ("record_retest_result", {"report_id": "SEPT-904", "finding_id": "SEPF-9401"}, "/exposure/test-reports/{report_id}/findings/{finding_id}/retest",
          {"decided_by": LEAD, "retested_on": TODAY, "result": "failed", "reason": WHY, "note": "A note."}, RECORDED)]


@pytest.mark.parametrize("op, ids, path, body, closing", RIGHT, ids=[r[0] for r in RIGHT])
def test_odd_input_is_refused_and_the_change_is_the_same_over_mcp(client, store, op, ids, path, body, closing):
    memo(client, "SEXR-9405"), shortlist(client)
    at = path.format(**ids)
    refused(store, lambda: call(client, at, {**body, "decided_by": "EMP-9999"}), closing, "No employee with id EMP-9999.", status=404)
    refused(store, lambda: call(client, path.format(**{k: "ZZ-1" if v != 1 else 1 for k, v in ids.items()}), body), closing, "with id ZZ-1.", status=404)
    odd = [("role", "head"), ("decided_by", "Ewart Trounson")] + [(f, h) for f in body if f not in ("draft_version",) for h in HALVES + [None, [], {}, 5]]
    odd += [("draft_version", x) for x in (0, -1, True, "1", 1.5, float("nan"), float("inf"), None) if "draft_version" in body]
    odd += [(f, x) for f in ("decision", "result") if f in body for x in ("", "maybe", True)]
    for field, value in odd:
        refused(store, lambda: call(client, at, {**body, field: value}), closing, field, status=422)
    for field in body:
        if field not in ("reason", "note"):
            refused(store, lambda: call(client, at, {k: v for k, v in body.items() if k != field}), closing, f"body.{field}", status=422)
    if "draft_version" in body:
        refused(store, lambda: call(client, at, {**body, "draft_version": 10 ** 40}), closing, "no saved exception review memo")
    if "version" in ids:
        for version, status in (("0", 422), ("-1", 422), ("x", 422), ("1.5", 422), ("true", 422), ("nan", 422), ("9" * 5000, 422), ("9" * 40, 409)):
            refused(store, lambda: call(client, path.format(**{**ids, "version": version}), body), closing, status=status)
    before = copy.deepcopy(store.data)
    over_http = client.post(at, headers=H, json=body)
    assert over_http.status_code == 200, over_http.text
    after = copy.deepcopy(store.data)
    store.data = before
    store.counters.clear()
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": op, "arguments": {**ids, **body}}}
    over_mcp = client.post("/exposure/mcp", headers=H, json=sent).json()["result"]
    assert not over_mcp.get("isError") and json.loads(over_mcp["content"][0]["text"]) == over_http.json() and store.data == after
    again = client.post("/exposure/mcp", headers=H, json=sent).json()["result"]
    assert again["isError"] and again["content"][0]["text"].startswith("HTTP 409") and closing in again["content"][0]["text"]
    assert client.post(at, json=body).status_code == 401


def test_the_cases_of_the_agents_read_as_before_with_the_changes_made(client):
    """No case of an agent moves when every planted record is decided."""
    specs = [s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))) if s["system"] == "exposure"]
    assert len(specs) == 7

    def reads():
        return {(s["id"], c["id"]): client.get("/exposure" + s["read_path"] % c["id"], headers=H, params={
            "answer": json.dumps({"picks": c["picks"]})} if c.get("picks") else None).json() for s in specs for c in s["cases"]}

    before = reads()
    memo(client, "SEXR-9405"), memo(client, "SEXR-9408"), shortlist(client)
    assert [decide(client, "SEXR-9405", LEAD)[0], decide(client, "SEXR-9408", LEAD)[0], decide(client, "SEXR-9408", HEAD)[0],
            accept(client)[0], retest(client)[0]] == [200] * 5
    assert reads() == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    store, today = app.state.ctx.store, date.fromisoformat(day)
    ago = lambda n: (today - timedelta(days=n)).isoformat()  # noqa: E731
    with TestClient(app) as client:
        for ident in ("SEXR-9405", "SEXR-9406", "SEXR-9407", "SEXR-9408"):
            memo(client, ident)
        refused(store, lambda: decide(client, "SEXR-9405", HEAD), GRANTED, "Ewart Trounson (EMP-3708)")
        assert decide(client, "SEXR-9405", LEAD)[1]["decision"]["granted_to"] == ago(-89)
        refused(store, lambda: decide(client, "SEXR-9406", LEAD), GRANTED, "SE-EX-3 is not met", "91 days from the request")
        assert decide(client, "SEXR-9407", LEAD)[1]["granted"] is False
        assert decide(client, "SEXR-9407", HEAD, "refuse", reason=WHY)[0] == 200
        assert decide(client, "SEXR-9408", LEAD)[1]["granted"] is False and decide(client, "SEXR-9408", HEAD)[1]["granted"] is True
        shortlist(client, SEF_5212="fix first"), shortlist(client)
        refused(store, lambda: accept(client), ACCEPTED, "marks SEF-5212 fix first")
        assert accept(client, version=2)[1]["shortlist_id"] == "SESL-5991"
        assert len(measures(client, "/exposure/accepted-shortlists/%s/requests", "SESL-5991")) == 3
        refused(store, lambda: retest(client, on=ago(5)), RECORDED, f"closed, on {long_date(ago(4))}")
        refused(store, lambda: retest(client, on=ago(-1)), RECORDED, "is after the company date")
        for finding, rule in (("SEPF-9402", "SE-PT-4"), ("SEPF-9403", "SE-PT-1")):
            refused(store, lambda: retest(client, finding, on=day), RECORDED, f"not ready for retest ({rule})")
        assert retest(client, on=day)[0] == 200
        assert client.post("/admin/reset/exposure", headers=H).json()["applied"] is True
        assert store.data == start(day)
        assert retest(client, on=ago(4), result="failed", reason=WHY)[0] == 200


def test_the_page_of_the_changes_names_every_record_and_operation():
    page = (SPECS.parents[1] / "scenarios" / "exposure-decisions.md").read_text(encoding="utf-8")
    for name in ("SEXR-9405", "SEXR-9406", "SEXR-9407", "SEXR-9408", "SESR-5105", "SEPT-904", "SEPF-9401", "SEPF-9402", "SEPF-9403",
                  "SEPK-531", "SEPK-532", *(r[0] for r in RIGHT)):
        assert name in page, name
