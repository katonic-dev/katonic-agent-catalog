"""The changes of the control testing system: a remediation action moved, closed or escalated, and a control issue raised.

The cases are the actions RXRA-13 to RXRA-17 in the digest RXOD-6106 and the checks of the digest RXD-4106. The form of
every change is tested in test_decisions.py.
"""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_common import long_date
from conftest import H, TODAY, make_env

# The pinned date, then days spread to the end of 2028: a month end, 1 January, weekend days, 29 February, early April.
DAYS = [TODAY, "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-15", "2027-10-31",
        "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-04", "2028-12-31"]
HEAD, ABOVE, OWNER, ANALYST = "EMP-3030", "EMP-3023", "EMP-3031", "EMP-3697"
DIGEST, CHECKS = "/controls/action-digests/RXOD-6106", "/controls/monitoring-digests/RXD-4106"
MOVE, CLOSE, ESCALATE = "move the due date", "close", "escalate"
WHY = "The spare part came late."
SPECS = Path(__file__).resolve().parents[1] / "tools" / "specs"


def start(day=TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def later(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def review(client, digest: str) -> dict:
    r = client.get(digest + "/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def line(client, digest: str, item: str) -> dict:
    return next(m for m in review(client, digest)["added_by_the_company"]["measures"] if m["item"] == item)


def drafted(client, digest: str, **marks) -> int:
    """Save a draft of the digest as its agent writes it, with a mark of an item changed where one is given."""
    if "action-digests" in digest:
        path, proposal = "drafts", "for the issue manager, check the reminder drafts and decide whether to send them"
    else:
        path, proposal = "exception-digests", "for the compliance monitoring analyst, every check passed: nothing to raise"
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])}
            for m in review(client, digest)["added_by_the_company"]["measures"]]
    r = client.post(f"{digest}/{path}", headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def refused(client, store, path: str, body: dict, status: int, *words) -> str:
    """A refusal: its status and words, and the data as it was."""
    held = copy.deepcopy(store.data)
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status and r.json()["applied"] is False, r.text
    said = r.json()["detail"]
    assert all(w in said for w in words), said
    assert store.data == held
    if status != 422:
        assert said.endswith(" Nothing was raised." if path.endswith("/issue") else " Nothing was changed."), said
    return said


def applied(client, path: str, body: dict, *words) -> dict:
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["applied"] is True and out["kind"] == "change" and all(w in out["message"] for w in words), out
    return out


def action(ident: str, digest: str = DIGEST) -> str:
    return f"{digest}/actions/{ident}/decision"


def by(person: str, decision: str, version: int = 1, **more) -> dict:
    return {"decided_by": person, "draft_version": version, "decision": decision, **more}


def issue(check: str, digest: str = CHECKS) -> str:
    return f"{digest}/checks/{check}/issue"


def raises(person: str, version: int = 1, **more) -> dict:
    return {"decided_by": person, "draft_version": version, "title": "Delivery reviews of two key suppliers not done", **more}


def call(client, name: str, **arguments):
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    said = client.post("/controls/mcp", headers=H, json=sent).json()["result"]
    return bool(said.get("isError")), said["content"][0]["text"]


def test_the_page_gives_the_moved_day_by_the_company_date():
    page = (SPECS.parents[1] / "scenarios" / "controls-decisions.md").read_text(encoding="utf-8")
    assert f"to a day 20 days after the company date ({long_date(later(TODAY, 20))} on {long_date(TODAY)})" in page


def test_the_list_of_the_actions_says_that_an_action_may_have_decisions(client, store):
    described = client.get("/controls/openapi.json").json()["paths"]["/remediation/actions"]["get"]["description"]
    assert "An action decided on by decide_remediation_action has its decisions as well, in the list decisions." in described


# ------------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("day", DAYS)
def test_the_cases_of_the_actions_hold_on_any_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        standing = review(client, DIGEST)["added_by_the_company"]["standing_by_item"]
        assert standing == {"RXRA-13": "past due", "RXRA-14": "past due", "RXRA-15": "past due", "RXRA-16": "meets escalation",
                            "RXRA-17": "past due"}
        drafted(client, DIGEST)
        due = later(day, 20)

        refused(client, store, action("RXRA-13"), by("EMP-3686", MOVE, new_due_on=due), 409,
                "Clemency Bawden (EMP-3686), controls testing lead, does not hold this decision",
                "RX-AU-31 it is held by the head of the function, Beatrix Mowbray (EMP-3030)")
        out = applied(client, action("RXRA-13"), by(HEAD, MOVE, new_due_on=due),
                      f"RXRA-13 is due on {long_date(due)}, and its due date has moved 1 time.", "No reminder was sent")
        assert out["decision"] == {
            "decision": MOVE, "decided_by": HEAD, "decided_on": day, "as": "head of the function", "rule_ids": ["RX-AU-31"],
            "draft_version": 1, "reason": None, "note": None, "action_digest_id": "RXOD-6106",
            "due_on_before": later(day, -12), "new_due_on": due}
        assert line(client, DIGEST, "RXRA-13")["standing"] == "not yet due"

        refused(client, store, action("RXRA-14"), by(HEAD, MOVE, new_due_on=due), 409,
                "by this move, for its due date will have moved 2 times (RX-RA-2)", "needs a reason (RX-AU-31)")
        applied(client, action("RXRA-14"), by(HEAD, MOVE, new_due_on=due, reason=WHY), "has moved 2 times")
        assert line(client, DIGEST, "RXRA-14")["standing"] == "meets escalation"

        refused(client, store, action("RXRA-15"), by(HEAD, ESCALATE), 409, "RXRA-15 does not meet the escalation rule",
                "30 days past due (RX-RA-1)", "RX-RA-2: An action more than 30 days past due")
        before = line(client, DIGEST, "RXRA-16")
        out = applied(client, action("RXRA-16"), by(HEAD, ESCALATE), "RXRA-16 is recorded as escalated", "no one was told")
        assert line(client, DIGEST, "RXRA-16") == before and out["action"]["status"] == "open"

        refused(client, store, action("RXRA-17"), by(HEAD, CLOSE, reason="The window is agreed."), 409,
                "Beatrix Mowbray (EMP-3030) owns RXRA-17, and nobody decides on their own request or their own work (RX-AU-1)",
                "then held by the line manager of the head of the function, Greer Ashworthy (EMP-3023)")
        out = applied(client, action("RXRA-17"), by(ABOVE, CLOSE, reason="The window is agreed."), "RXRA-17 is closed")
        assert out["decision"]["rule_ids"] == ["RX-AU-31", "RX-AU-1"]
        assert out["action"]["status"] == "closed" and out["action"]["closed_on"] == day
        after = review(client, DIGEST)["added_by_the_company"]
        assert "RXRA-17" not in after["standing_by_item"]
        assert {"label": "closed actions left out", "value": "RXRA-17"} in after["facts"]
        listed = {a["id"]: a for a in client.get("/controls/remediation/actions", headers=H).json()["items"]}
        assert [x["decision"] for x in listed["RXRA-16"]["decisions"]] == [ESCALATE]
        assert listed["RXRA-17"]["decisions"] == [out["decision"]] and "decisions" not in listed["RXRA-15"]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_of_the_checks_hold_on_any_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        assert review(client, CHECKS)["added_by_the_company"]["standing_by_item"] == {
            "RXM-9": "failed", "RXM-10": "passed", "RXM-4": "failed", "RXM-3": "not run"}
        assert "Ticket draft for Magnus Threlfall (EMP-3020)" in line(client, CHECKS, "RXM-9")["sentence"]
        drafted(client, CHECKS)
        for check, words in (("RXM-4", ["The issue RXJ-2, ", "is open for RXC-2, so no new ticket is drafted (RX-CM-4)."]),
                             ("RXM-10", ["RXM-10 passed on the day of the digest", "has passed. Nothing"]),
                             ("RXM-3", ["RXM-3 did not run on the day of the digest", "It is never counted as passed."])):
            refused(client, store, issue(check), raises(ANALYST), 409, *words)
        refused(client, store, issue("RXM-9"), raises("EMP-3687"), 409, "Jory Tremellen (EMP-3687), control tester",
                "By RX-AU-32 it is held by the compliance monitoring analyst, Gwithian Laity (EMP-3697)")
        out = applied(client, issue("RXM-9"), raises(ANALYST), "RXJ-4 is open on RXC-16", "owned by Magnus Threlfall (EMP-3020)")
        assert out["issue"] == {
            "id": "RXJ-4", "control_id": "RXC-16", "title": "Delivery reviews of two key suppliers not done",
            "owner_id": "EMP-3020", "opened_on": day, "closed_on": None, "status": "open", "raised_by": ANALYST,
            "raised_from": {"monitoring_digest_id": "RXD-4106", "check_id": "RXM-9",
                            "found": "2 key suppliers have had no delivery review in the quarter"}}
        assert "The issue RXJ-4, " in line(client, CHECKS, "RXM-9")["sentence"]
        assert review(client, CHECKS)["decisions"] == [out["decision"]] and out["decision"]["item"] == "RXM-9"
        assert "RXJ-4" in [i["id"] for i in client.get("/controls/issues", headers=H).json()["items"]]


# ------------------------------------------------------------------ remediation actions, at the edges

def test_a_closed_action_is_not_decided_on_and_an_action_is_escalated_once(client, store):
    drafted(client, DIGEST)
    applied(client, action("RXRA-16"), by(HEAD, ESCALATE))
    refused(client, store, action("RXRA-16"), by(HEAD, ESCALATE), 409,
            "A decision is already recorded on RXRA-16, by Beatrix Mowbray (EMP-3030) on 30 Nov 2026: escalate.")
    applied(client, action("RXRA-16"), by(HEAD, CLOSE, reason="The guard is replaced."))
    for sent in (by(HEAD, CLOSE, reason="The guard is replaced."), by(HEAD, ESCALATE), by(HEAD, MOVE, new_due_on="2027-01-10", reason=WHY)):
        refused(client, store, action("RXRA-16"), sent, 409, "already recorded on RXRA-16", ": close.")
    closed_before = "/controls/action-digests/RXOD-6101"
    drafted(client, closed_before)
    refused(client, store, action("RXRA-3", closed_before), by("EMP-3001", CLOSE, reason="Closed a second time."), 409,
            "RXRA-3 was closed on 20 Nov 2026, and a closed action is not decided on.")


def test_an_action_moves_again_only_on_a_draft_that_shows_it_as_it_is(client, store):
    assert drafted(client, DIGEST) == 1
    applied(client, action("RXRA-13"), by(HEAD, MOVE, new_due_on="2026-12-20"))
    refused(client, store, action("RXRA-13"), by(HEAD, MOVE, new_due_on="2026-12-22", reason=WHY), 409,
            "Version 1 marks RXRA-13 past due, and the records now show not yet due")
    # the decision on one line leaves the draft good for the others
    applied(client, action("RXRA-15"), by(HEAD, MOVE, new_due_on="2026-12-20"))
    assert drafted(client, DIGEST) == 2
    refused(client, store, action("RXRA-13"), by(HEAD, MOVE, 2, new_due_on="2026-12-22"), 409, "needs a reason (RX-AU-31)")
    out = applied(client, action("RXRA-13"), by(HEAD, MOVE, 2, new_due_on="2026-12-22", reason=WHY), "has moved 2 times")
    assert [x["new_due_on"] for x in out["action"]["decisions"]] == ["2026-12-20", "2026-12-22"]


def test_the_new_due_date_is_after_the_company_date(client, store):
    drafted(client, DIGEST)
    for day in ("2026-11-30", "2026-11-29", "0001-01-01"):
        refused(client, store, action("RXRA-13"), by(HEAD, MOVE, new_due_on=day), 409, "is not after the company date, 30 Nov 2026")
    applied(client, action("RXRA-13"), by(HEAD, MOVE, new_due_on="2026-12-01"), "due on 1 Dec 2026")
    ahead = "/controls/action-digests/RXOD-6104"  # RXRA-9 is due in five days
    drafted(client, ahead)
    refused(client, store, action("RXRA-9", ahead), by("EMP-3020", MOVE, new_due_on="2026-12-05"), 409, "is due on 5 Dec 2026 already")


def test_a_move_of_an_action_that_meets_the_escalation_rule_needs_a_reason(client, store):
    drafted(client, DIGEST)
    refused(client, store, action("RXRA-16"), by(HEAD, MOVE, new_due_on="2026-12-20"), 409,
            "RXRA-16 meets the escalation rule (RX-RA-2), so the move needs a reason", "31 days past due")
    applied(client, action("RXRA-16"), by(HEAD, MOVE, new_due_on="2026-12-20", reason="ten chars."), "has moved 1 time")


def test_an_action_refuses_a_draft_that_is_not_saved_or_not_true(client, store):
    sent = by(HEAD, MOVE, new_due_on="2026-12-20")
    refused(client, store, action("RXRA-13"), sent, 409, "RXOD-6106 has no saved overdue action digest with version 1. None is saved.")
    drafted(client, DIGEST, RXRA_13="meets escalation")
    refused(client, store, action("RXRA-13"), sent, 409, "Version 1 marks RXRA-13 meets escalation, and the records now show past due")
    refused(client, store, action("RXRA-13"), {**sent, "draft_version": 10 ** 30}, 409, "The saved versions are 1.")
    applied(client, action("RXRA-15"), by(HEAD, MOVE, new_due_on="2026-12-20"))


def test_an_action_refuses_a_record_a_person_and_a_form_it_does_not_take(client, store):
    drafted(client, DIGEST)
    sent = by(HEAD, MOVE, new_due_on="2026-12-20")
    refused(client, store, action("RXRA-1"), sent, 404, "No remediation action with id RXRA-1 in RXOD-6106.",
            "The digest is for DEP-17, and the action belongs to DEP-11.")
    refused(client, store, action("RXRA-99"), sent, 404, "RXRA-99")
    refused(client, store, action("RXRA-13", "/controls/action-digests/RXOD-6199"), sent, 404, "RXOD-6199")
    refused(client, store, action("RXRA-13"), {**sent, "decided_by": "EMP-9999"}, 404, "EMP-9999")
    refused(client, store, action("RXRA-16"), by(OWNER, ESCALATE), 409, "Ewan Stallard (EMP-3031), maintenance technician")
    for wrong, words in ((by(HEAD, MOVE), "needs the new due date"), (by(HEAD, CLOSE), "to close needs a reason"),
                         (by(HEAD, CLOSE, reason="\u3164\u200b"), "to close needs a reason"),
                         (by(HEAD, ESCALATE, new_due_on="2026-12-20"), "only to move the due date"),
                         (by(HEAD, MOVE, new_due_on="2026-12-20", reason="Too short"), "at least 10 characters")):
        refused(client, store, action("RXRA-13"), wrong, 422, words, "Nothing was changed.")
    out = applied(client, action("rxra-13"), {**sent, "new_due_on": "2026-12-20", "note": "Seen by the shift lead."})
    assert out["decision"]["note"] == "Seen by the shift lead."


# ------------------------------------------------------------------ control issues, at the edges

def test_an_issue_is_raised_once_and_reaches_the_owner_of_the_risk(client, store):
    asked = ["/risk/breach-reviews/RXKB-5104/review", "/risk/self-assessments/RXW-3104/review"]
    before = [client.get(p, headers=H).json() for p in asked]
    drafted(client, CHECKS)
    applied(client, issue("RXM-9"), raises(ANALYST))
    for path, was in zip(asked, before):
        now = client.get(path, headers=H).json()
        assert "RXJ-4" in json.dumps(now) and "RXJ-4" not in json.dumps(was), path
    refused(client, store, issue("RXM-9"), raises(ANALYST), 409,
            "A decision is already recorded on RXM-9 in RXD-4106, by Gwithian Laity (EMP-3697) on 30 Nov 2026: raise.")
    assert client.post("/admin/reset/controls", headers=H).status_code == 200
    assert store.data == start() and [client.get(p, headers=H).json() for p in asked] == before
    drafted(client, CHECKS)
    assert applied(client, issue("RXM-9"), raises(ANALYST))["issue_id"] == "RXJ-4"


def test_one_open_issue_stands_for_every_check_of_its_control(client, store):
    failed, drift = "/controls/monitoring-digests/RXD-4101", "/controls/monitoring-digests/RXD-4102"
    drafted(client, failed), drafted(client, drift)
    out = applied(client, issue("RXM-8", drift), raises(ANALYST, title="  Admin rights\n not on the baseline "))
    assert out["issue"]["title"] == "Admin rights not on the baseline" and out["issue"]["control_id"] == "RXC-3"
    refused(client, store, issue("RXM-1", failed), raises(ANALYST), 409, "The issue RXJ-4, ", "(RX-CM-4)")


def test_an_issue_refuses_a_draft_a_check_and_a_person_that_do_not_hold(client, store):
    refused(client, store, issue("RXM-9"), raises(ANALYST), 409, "RXD-4106 has no saved monitoring exceptions digest with version 1")
    drafted(client, CHECKS, RXM_9="passed")
    refused(client, store, issue("RXM-9"), raises(ANALYST), 409, "Version 1 marks RXM-9 passed, and the records now show failed")
    assert drafted(client, CHECKS) == 2
    refused(client, store, issue("RXM-1"), raises(ANALYST, 2), 404, "No automated check with id RXM-1 in RXD-4106.")
    refused(client, store, issue("RXM-99"), raises(ANALYST, 2), 404, "RXM-99")
    refused(client, store, issue("RXM-9", "/controls/monitoring-digests/RXD-4199"), raises(ANALYST, 2), 404, "RXD-4199")
    refused(client, store, issue("RXM-9"), raises("EMP-9999", 2), 404, "EMP-9999")
    for title in ("", " ", "\u115f", None):
        refused(client, store, issue("RXM-9"), raises(ANALYST, 2, title=title), 422, "body.title")
    applied(client, issue("RXM-9"), raises(ANALYST, 2))


# ------------------------------------------------------------------ both doors, the reset and the cases of the agents

def test_the_changes_are_the_same_over_mcp_and_the_reset_gives_the_start_back(client, store):
    asked = [("decide_remediation_action", action("RXRA-16"), {"action_digest_id": "RXOD-6106", "action_id": "RXRA-16"}, by(HEAD, ESCALATE)),
             ("raise_control_issue", issue("RXM-9"), {"monitoring_digest_id": "RXD-4106", "check_id": "RXM-9"}, raises(ANALYST))]
    answers = {}
    for door in ("http", "mcp"):
        drafted(client, DIGEST), drafted(client, CHECKS)
        for name, path, ids, body in asked:
            if door == "http":
                answers[name] = client.post(path, headers=H, json=body).json()
                again = client.post(path, headers=H, json=body).json()["detail"]
            else:
                wrong, text = call(client, name, **ids, **body)
                assert not wrong and json.loads(text) == answers[name]
                wrong, again = call(client, name, **ids, **body)
                assert wrong
            assert "HTTP 409" in again or door == "http"
            assert "already recorded" in again
        assert client.post("/admin/reset/controls", headers=H).status_code == 200
        assert store.data == start()


def test_the_cases_of_the_agents_read_the_same_without_the_records_of_the_changes(client, store):
    specs = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))]
    asked = [(f"/{s['system']}" + s["read_path"] % c["id"], {"answer": json.dumps({"picks": c["picks"]})} if c.get("picks") else None)
             for s in specs if s["system"] in ("controls", "risk", "audit") for c in s["cases"]]
    assert len(asked) >= 60
    full = [client.get(p, headers=H, params=q).json() for p, q in asked]
    for name, idents in (("ct_remediation_actions", [f"RXRA-{n}" for n in range(13, 18)]), ("ct_action_digests", ["RXOD-6106"]),
                         ("ct_checks", ["RXM-9", "RXM-10"]), ("ct_monitoring_digests", ["RXD-4106"])):
        for ident in idents:
            del store.data[name][ident]
    assert [client.get(p, headers=H, params=q).json() for p, q in asked] == full


def test_the_hint_of_a_control_names_the_library_as_it_is(client, store):
    said = client.get("/controls/controls/RXC-999", headers=H).json()["detail"]
    assert f"The controls are RXC-1 to RXC-{len(store.data['ct_controls'])}." in said
