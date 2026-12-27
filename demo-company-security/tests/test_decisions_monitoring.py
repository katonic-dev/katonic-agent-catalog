"""The changes of security monitoring, settle_alert and decide_containment_ask: every case of scenarios/monitoring-decisions.md,
what each refuses, and the chain from an alert to a case to a containment."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from company_security.seed_monitoring_containment import APPROVERS
from company_security.systems import monitoring_containment, monitoring_playbooks, monitoring_triage
from company_security.systems import decisions as D
from conftest import H, TODAY, make_env

START = build_all(date.fromisoformat(TODAY))
SENT = {**H, "Content-Type": "application/json"}
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
# Month ends, 1 January, weekend days, the first days of April, 29 February and public holidays among them.
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-06", "2027-04-01", "2027-04-04", "2027-06-30",
        "2027-11-16", "2028-01-31", "2028-02-29", "2028-03-01", "2028-04-02", "2028-10-12", "2028-12-31"]
HALVES = ["a reason of length \ud800", "\udfff a reason of length"]
UNSEEN = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", " \u200b\t"]
ASK, ALERT = "/monitoring/containment-asks/%s/decision", "/monitoring/alerts/%s/settle"
END_ASK, END_ALERT = " Nothing was decided.", " Nothing was settled."
BULK, TOOL = "data copied, read or archived in bulk", "an admin or support tool used on a task"
TEMPORARY = "a program run from a temporary folder"
NAMED, NOT_NAMED = "a known task named", "no known task named"


def picks(activity, words, known, quote) -> list:
    return [{"item": "activity", "choice": activity, "quote": words}, {"item": "known task", "choice": known, "quote": quote}]


MAINTENANCE = picks(TOOL, "Remote desktop from IT-WS-02 to FR-WS-03", NAMED, "planned maintenance change")
PICKS = {"SEA-7261": picks(BULK, "An archive of the whole share", NAMED, "nightly backup job of FR-BK-01 started as scheduled"),
         "SEA-7262": MAINTENANCE, "SEA-7263": MAINTENANCE,
         "SEA-7264": picks(TEMPORARY, "runs a program from a temporary folder", NOT_NAMED, "runs a program from a temporary folder"),
         "SEA-7251": picks(TEMPORARY, "runs a program from a temporary folder", NOT_NAMED, "runs a program from a temporary folder")}
# The same alert read so that the records do not settle a verdict: a remote support tool, with no task named.
NOT_SETTLED = picks(TOOL, "Remote desktop from IT-WS-02 to FR-WS-03", NOT_NAMED, "Remote desktop from IT-WS-02 to FR-WS-03")


def read(client, path, **params) -> dict:
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == 200, r.text
    return r.json()


def standings(case: dict) -> dict:
    return case["added_by_the_company"]["standing_by_item"]


def save(client, path, case, proposal, **marks) -> int:
    """Save the draft an agent saves, one row for each measure, and give its version. `marks` changes the mark of a row."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in case["added_by_the_company"]["measures"]]
    r = client.post(path, headers=H, json={"rows": rows, "proposal": proposal, "drafted_by": "the test"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def draft_ask(client, ask, **marks) -> int:
    return save(client, f"/monitoring/containment-asks/{ask}/requests",
                read(client, f"/monitoring/containment-asks/{ask}/request"), monitoring_containment.PROPOSALS[0], **marks)


def review(client, alert, chosen) -> dict:
    return read(client, f"/monitoring/alerts/{alert}/triage-review", answer=json.dumps({"picks": chosen}))


def draft_alert(client, alert, chosen=None, **marks) -> int:
    return save(client, f"/monitoring/alerts/{alert}/triage-notes", review(client, alert, chosen or PICKS[alert]),
                monitoring_triage.PROPOSALS[0], **marks)


def call(client, path, body) -> tuple:
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    out = r.json()
    assert out["applied"] is (r.status_code == 200), r.text
    return r.status_code, out if out["applied"] else out["detail"]


def refused(client, store, path, body, status, end, *words) -> str:
    """The change is refused in these words, ends with its closing sentence and leaves every record as it was."""
    before = copy.deepcopy(store.data)
    got, said = call(client, path, body)
    assert got == status and all(w in said for w in words), (got, said)
    assert status == 422 or said.endswith(end), said
    assert store.data == before
    return said


def decision(by, what="approve", version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "decision": what, **more}


def settle(alert, by, what="close as expected activity", version=1, at="09:00", **more) -> dict:
    return {**decision(by, what, version, at=at), "picks": PICKS.get(alert), **more}


def opened(alert, by, **more) -> dict:
    return settle(alert, by, "open a case", playbook_id="SEPB-3", **more)


def back_to_the_start(client, store, system, day=TODAY):
    assert client.post(f"/admin/reset/{system}", headers=H).status_code == 200
    assert store.data == build_all(date.fromisoformat(day))


# ------------------------------------------------------------------ every case of the page, on any date

def every_case(client, store):
    """Each row of the two tables, in the order of the page."""
    for ask in ("SECQ-9804", "SECQ-9805", "SECQ-9806", "SECQ-9807"):
        draft_ask(client, ask)
    refused(client, store, ASK % "SECQ-9804", decision("EMP-3701"), 409, END_ASK, "By SE-AU-31 it is held by the head of "
            "information security, Isaura Penhaligon (EMP-3700).")
    status, out = call(client, ASK % "SECQ-9804", decision("EMP-3700"))
    assert status == 200 and out["decision"]["as"] == "head of information security" and out["containment_ask"]["status"] == "approved"
    status, out = call(client, ASK % "SECQ-9805", decision("EMP-3701"))
    assert status == 200 and out["decision"]["as"] == "security operations lead" and out["decision"]["rule_ids"] == ["SE-AU-31"]
    refused(client, store, ASK % "SECQ-9806", decision("EMP-3701"), 409, END_ASK, "The case SEC-6206 holds 1 piece of evidence, "
            "and two are needed: E1 (SEA-7267). (SE-CT-2)")
    refused(client, store, ASK % "SECQ-9807", decision("EMP-3701"), 409, END_ASK, "Corentin Hosking (EMP-3701) asked for SECQ-9807, "
            "and nobody decides on their own request (SE-AU-1). Their line manager decides: Isaura Penhaligon (EMP-3700).")
    status, out = call(client, ASK % "SECQ-9807", decision("EMP-3700"))
    assert status == 200 and out["decision"]["as"] == "line manager, in place of the security operations lead"
    assert out["decision"]["rule_ids"] == ["SE-AU-31", "SE-AU-1"]

    for alert in ("SEA-7261", "SEA-7262", "SEA-7263", "SEA-7264"):
        draft_alert(client, alert)
    status, out = call(client, ALERT % "SEA-7261", settle("SEA-7261", "EMP-3702"))
    assert status == 200 and out["closed_case"]["id"] == "SEC-6991" and out["alert"]["status"] == "closed as expected activity"
    refused(client, store, ALERT % "SEA-7264", settle("SEA-7264", "EMP-3702"), 409, END_ALERT, "True positive: a program run from a "
            "temporary folder, with no known task named in the alert or its events. (SE-AT-6)")
    status, out = call(client, ALERT % "SEA-7264", opened("SEA-7264", "EMP-3702"))
    assert status == 200 and out["case"]["id"] == "SEC-6992" and out["alert"]["status"] == "in a case"
    case = read(client, "/monitoring/cases/SEC-6992/evidence-check")
    assert {k: v for k, v in standings(case).items() if k[0] == "E"} == {"E1": "present", "E2": "missing", "E3": "missing", "E4": "missing"}
    similar = next(m for m in review(client, "SEA-7263", MAINTENANCE)["added_by_the_company"]["measures"] if m["item"] == "SE-AT-5")
    assert "SEC-6121, closed as expected activity 90 days before, exactly the 90 days that count" in similar["sentence"]
    status, out = call(client, ALERT % "SEA-7263", settle("SEA-7263", "EMP-3704"))
    assert status == 200 and out["decision"]["as"] == "senior security analyst" and out["closed_case"]["id"] == "SEC-6993"
    refused(client, store, ALERT % "SEA-7262", settle("SEA-7262", "EMP-3706"), 409, END_ALERT, "Pedrek Vingoe (EMP-3706), detection "
            "engineer, does not hold this decision. By SE-AU-32 it is held by the security analyst, ")


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_every_case_of_the_page_holds_on_any_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        every_case(client, app.state.ctx.store)
        back_to_the_start(client, app.state.ctx.store, "monitoring", day)


def spec_cases(system) -> list:
    specs = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))]
    return [(s["read_path"] % c["id"], c.get("picks")) for s in specs if s["system"] == system for c in s["cases"]]


def answers(client, system) -> list:
    return [client.get(f"/{system}{path}", headers=H, params={"answer": json.dumps({"picks": p})} if p else None).json()
            for path, p in spec_cases(system)]


def without(store, planted: dict) -> int:
    """Take the planted records out of the store, and give how many there were."""
    for name, ids in planted.items():
        for ident in ids:
            del store.data[name][ident]
    return sum(map(len, planted.values()))


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    with_them = answers(client, "monitoring")
    assert len(with_them) > 40 and all("added_by_the_company" in a for a in with_them)
    without(store, {
        "mo_alerts": [f"SEA-{n}" for n in (7261, 7262, 7263, 7264, 7266, 7267)], "mo_events": ["SEVT-7361", "SEVT-7362", "SEVT-7363"],
        "mo_hosts": ["SEH-8", "SEH-9"], "mo_closed_cases": ["SEC-6141"], "mo_cases": ["SEC-6205", "SEC-6206"],
        "mo_containment_asks": [f"SECQ-{n}" for n in (9804, 9805, 9806, 9807)]})
    assert answers(client, "monitoring") == with_them


# ------------------------------------------------------------------ decide_containment_ask

def test_the_approver_of_a_rule_is_the_approver_the_read_names(store):
    d = store.data
    rule = D.authority_rules(d)["SE-AU-31"]
    for level, roles in (("critical", "head of information security"), ("high", "incident response lead"),
                         ("normal", "security operations lead")):
        assert [h["employee_id"] for h in D.holders(d, rule, {}, (roles,))] == [APPROVERS[level]]


def test_an_approval_stands_on_the_ask_and_the_read_shows_it(client, store):
    draft_ask(client, "SECQ-9805")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k != "mo_containment_asks"})
    status, out = call(client, ASK % "secq-9805", decision("emp-3701", note="Told by phone.", version=1.0))
    assert status == 200 and out["kind"] == "change" and out["ask_id"] == "SECQ-9805"
    made = {"decision": "approve", "decided_by": "EMP-3701", "decided_on": TODAY, "as": "security operations lead",
            "rule_ids": ["SE-AU-31"], "draft_version": 1, "reason": None, "note": "Told by phone."}
    assert out["decision"] == made and "no host is isolated and no account is disabled" in out["message"]
    shown = read(client, "/monitoring/containment-asks/SECQ-9805/request")
    assert shown["decision"] == made and shown["status"] == "approved" and standings(shown)["SE-CT-5"] == "request"
    assert {k: v for k, v in store.data.items() if k != "mo_containment_asks"} == before
    for by, what in (("EMP-3701", "approve"), ("EMP-3700", "refuse")):
        refused(client, store, ASK % "SECQ-9805", decision(by, what, reason="Decided the other way."), 409, END_ASK,
                "A decision is already recorded on SECQ-9805, by Corentin Hosking (EMP-3701) on 30 Nov 2026: approve.")
    back_to_the_start(client, store, "monitoring")


def test_an_ask_is_refused_with_a_reason_also_when_it_is_not_ready(client, store):
    for ask in ("SECQ-9805", "SECQ-9806"):
        draft_ask(client, ask)
        for reason in (*UNSEEN, "too short"):
            refused(client, store, ASK % ask, decision("EMP-3701", "refuse", reason=reason), 422, "")
        status, out = call(client, ASK % ask, decision("EMP-3701", "refuse", reason="The laptop is in quarantine already."))
        assert status == 200 and out["containment_ask"]["status"] == "refused"
        assert out["decision"]["reason"] == "The laptop is in quarantine already."


def test_a_target_of_high_criticality_is_for_the_incident_response_lead(client, store):
    draft_ask(client, "SECQ-9803")
    refused(client, store, ASK % "SECQ-9803", decision("EMP-3701"), 409, END_ASK, "the incident response lead, Tegwen Moyse (EMP-3705)")
    refused(client, store, ASK % "SECQ-9803", decision("EMP-3700"), 409, END_ASK, "the incident response lead, Tegwen Moyse (EMP-3705)")
    assert call(client, ASK % "SECQ-9803", decision("EMP-3705"))[0] == 200


def test_a_containment_rests_on_a_draft_that_is_saved_and_agrees(client, store):
    path = ASK % "SECQ-9805"
    refused(client, store, path, decision("EMP-3701"), 409, END_ASK, "SECQ-9805 has no saved containment request with version 1. None is saved.")
    draft_ask(client, "SECQ-9805", SE_CT_2="not ready")
    refused(client, store, path, decision("EMP-3701"), 409, END_ASK, "Version 1 marks SE-CT-2 not ready, and the records now show ready")
    draft_ask(client, "SECQ-9805")
    refused(client, store, path, decision("EMP-3701", version=3), 409, END_ASK, "The saved versions are 1 and 2.")
    held = store.data["mo_cases"]["SEC-6202"]["evidence"]
    taken = [held.pop(), held.pop(), held.pop()]
    refused(client, store, path, decision("EMP-3701", version=2), 409, END_ASK, "Version 2 marks SE-CT-2 ready, and the records now show not ready")
    held.append(taken[0])  # exactly two pieces again
    assert call(client, path, decision("EMP-3701", version=2))[0] == 200


# ------------------------------------------------------------------ settle_alert

def test_closing_an_alert_writes_a_closed_case_with_its_alert_and_time(client, store):
    draft_alert(client, "SEA-7261")
    status, out = call(client, ALERT % "SEA-7261", settle("SEA-7261", "EMP-3702", note="The job runs each night."))
    assert status == 200 and out["closed_case"] == store.data["mo_closed_cases"]["SEC-6991"] == {
        **START["mo_closed_cases"]["SEC-6141"], "id": "SEC-6991", "closed_on": TODAY, "closed_at": f"{TODAY}T09:00", "alert_id": "SEA-7261"}
    assert out["decision"] == {
        "decision": "close as expected activity", "decided_by": "EMP-3702", "decided_on": TODAY, "as": "security analyst",
        "rule_ids": ["SE-AU-32", "SE-AT-6"], "draft_version": 1, "reason": None, "note": "The job runs each night.",
        "at": f"{TODAY}T09:00", "verdict": "benign", "severity": "low", "case_id": "SEC-6991"}
    assert "SEC-6991" not in store.data["mo_cases"]
    question = read(client, "/monitoring/alerts/SEA-7261/triage-question")
    after = review(client, "SEA-7261", PICKS["SEA-7261"])
    for shown in (question, after):
        assert shown["status"] == "closed as expected activity" and shown["decision"] == out["decision"]
    assert standings(after)["SE-AT-6"] == "benign"
    r = client.get("/monitoring/cases/SEC-6991/evidence-check", headers=H)
    assert r.status_code == 404 and "is a closed case" in r.json()["detail"]
    back_to_the_start(client, store, "monitoring")


def test_a_closed_alert_moves_no_other_planted_alert(client, store):
    others = {a: review(client, a, PICKS[a])["added_by_the_company"] for a in ("SEA-7262", "SEA-7264", "SEA-7251")}
    for alert in ("SEA-7261", "SEA-7263"):
        draft_alert(client, alert)
        assert call(client, ALERT % alert, settle(alert, "EMP-3704"))[0] == 200
    assert {a: review(client, a, PICKS[a])["added_by_the_company"] for a in others} == others


def test_closing_an_alert_is_no_evidence_for_an_alert_raised_before_it(client, store):
    """SEA-7255 is a case of an agent: the same rule and account as SEA-7262 and SEA-7263, raised before they are closed."""
    chosen = {**PICKS, "SEA-7255": agents_picks("SEA-7255")}
    start = {a: review(client, a, chosen[a])["added_by_the_company"]["measures"] for a in ("SEA-7255", "SEA-7262", "SEA-7263")}
    for alert in ("SEA-7262", "SEA-7263", "SEA-7255"):
        draft_alert(client, alert, chosen[alert])
        body = {**settle(alert, "EMP-3704", at="16:00", reason="The holder of the account confirms it."), "picks": chosen[alert]}
        assert call(client, ALERT % alert, body)[0] == 200
        assert {a: review(client, a, chosen[a])["added_by_the_company"]["measures"] for a in start} == start


def agents_picks(alert) -> list:
    spec = yaml.safe_load((SPECS / "security-alert-triage-preparation.yaml").read_text(encoding="utf-8"))
    return next(c["picks"] for c in spec["cases"] if c["id"] == alert)


def test_an_alert_finds_only_the_cases_closed_before_it_was_raised(client, store):
    known = picks(TOOL, "scheduled task on DC-01", NAMED, "scheduled task on DC-01")

    def seen(alert) -> tuple:
        found = {m["item"]: m for m in review(client, alert, known)["added_by_the_company"]["measures"]}
        return found["SE-AT-5"]["sentence"], found["SE-AT-6"]["standing"]

    alerts = [client.post("/admin/simulate/alert-raised", headers=H).json()["item_id"] for _ in range(3)]  # raised at 05:20
    nothing = ("No closed case of SEDR-16 on the same host or account in the 90 days before the alert.", "not worked out")
    for alert, at in zip(alerts, ("16:00", "05:21", "05:20")):
        assert [seen(a) for a in alerts] == [nothing] * 3
        draft_alert(client, alert, known)
        body = {**settle(alert, "EMP-3702", at=at, reason="The owner of DC-01 confirms the task."), "picks": known}
        assert call(client, ALERT % alert, body)[0] == 200
    # closed in the minute the others were raised: it is before them, and still not before itself
    found = ("1 closed case of SEDR-16 on the same host or account in the 90 days before: SEC-6993, closed as expected activity "
             "0 days before.", "benign")
    assert [seen(a) for a in alerts] == [found, found, nothing]


def test_a_case_is_opened_with_the_alert_as_evidence_where_the_playbook_asks_for_it(client, store):
    draft_alert(client, "SEA-7264")
    severity = next({"standing": m["standing"], "severity": m["facts"]["severity"], "sentence": m["sentence"]}
                    for m in review(client, "SEA-7264", PICKS["SEA-7264"])["added_by_the_company"]["measures"] if m["item"] == "SE-AT-7")
    assert severity == {"standing": "proposed", "severity": "medium", "sentence": "Medium: a true positive, and the host is not rated "
                        "critical and the account is not a service or administrator account."}
    status, out = call(client, ALERT % "SEA-7264", opened("SEA-7264", "EMP-3702"))
    assert status == 200 and out["decision"]["severity"] == "medium" and out["decision"]["verdict"] == "true positive"
    assert out["case"] == store.data["mo_cases"]["SEC-6991"] == {
        "id": "SEC-6991", "alert_id": "SEA-7264", "playbook_id": "SEPB-3", "analyst_id": "EMP-3702", "opened_at": f"{TODAY}T09:00",
        "evidence": [{"code": "E1", "source": "SEA-7264", "collected_at": f"{TODAY}T09:00"}], "status": START["mo_cases"]["SEC-6201"]["status"]}
    assert set(out["case"]) == set(START["mo_cases"]["SEC-6201"])
    back_to_the_start(client, store, "monitoring")
    # SEPB-1 asks for sign-in records first, and an alert is none
    draft_alert(client, "SEA-7264")
    status, out = call(client, ALERT % "SEA-7264", {**opened("SEA-7264", "EMP-3714"), "playbook_id": " sepb-1 "})
    assert status == 200 and out["case"]["evidence"] == [] and out["case"]["playbook_id"] == "SEPB-1"
    check = standings(read(client, f"/monitoring/cases/{out['case']['id']}/evidence-check"))
    assert [check[e] for e in ("E1", "E2", "E3", "E4")] == ["missing"] * 4


def test_an_alert_is_settled_once(client, store):
    draft_alert(client, "SEA-7261")
    assert call(client, ALERT % "SEA-7261", settle("SEA-7261", "EMP-3702"))[0] == 200
    for body in (settle("SEA-7261", "EMP-3702"), opened("SEA-7261", "EMP-3704", reason="Another look is needed.")):
        refused(client, store, ALERT % "SEA-7261", body, 409, END_ALERT, "A decision is already recorded on SEA-7261, by Mireille "
                "Tangye (EMP-3702) on 30 Nov 2026: close as expected activity.")
    for alert, words in (("SEA-7201", "SEA-7201 is in an incident, and only a new alert is settled."),
                         ("SEA-7229", "SEA-7229 is closed as expected activity, and only a new alert is settled."),
                         ("SEA-7266", "SEA-7266 is in a case, and only a new alert is settled."),
                         ("SEA-7241", "SEA-7241 is settled already: SEC-6202 is open on it.")):
        refused(client, store, ALERT % alert, {**settle(alert, "EMP-3702"), "picks": MAINTENANCE}, 409, END_ALERT, words)


def test_a_reason_is_needed_where_the_verdict_does_not_carry_the_decision(client, store):
    draft_alert(client, "SEA-7262", NOT_SETTLED)
    sent = {**settle("SEA-7262", "EMP-3702"), "picks": NOT_SETTLED}
    for reason in UNSEEN:
        refused(client, store, ALERT % "SEA-7262", {**sent, "reason": reason}, 409, END_ALERT, "The verdict is not worked out: ",
                "(SE-AT-6) To close as expected activity here needs a reason.")
    refused(client, store, ALERT % "SEA-7262", {**sent, "decision": "open a case", "playbook_id": "SEPB-1"}, 409, END_ALERT,
            "To open a case here needs a reason.")
    status, out = call(client, ALERT % "SEA-7262", {**sent, "reason": "The service desk confirms the session."})
    assert status == 200 and out["decision"]["verdict"] == "not worked out" and out["decision"]["severity"] is None
    draft_alert(client, "SEA-7263")  # proposed as benign
    refused(client, store, ALERT % "SEA-7263", opened("SEA-7263", "EMP-3702"), 409, END_ALERT, "Benign: a known task is named",
            "To open a case here needs a reason.")
    assert call(client, ALERT % "SEA-7263", opened("SEA-7263", "EMP-3702", reason="The change has no number."))[0] == 200


def test_a_true_positive_is_not_closed_even_with_a_reason(client, store):
    draft_alert(client, "SEA-7264")
    refused(client, store, ALERT % "SEA-7264", settle("SEA-7264", "EMP-3702", reason="It looks like the update tool."), 409, END_ALERT,
            "An alert proposed as a true positive is not closed as expected activity.")


def test_the_draft_the_picks_and_the_playbook_of_a_settled_alert(client, store):
    path = ALERT % "SEA-7261"
    refused(client, store, path, settle("SEA-7261", "EMP-3702"), 409, END_ALERT, "SEA-7261 has no saved alert triage note with version 1.")
    draft_alert(client, "SEA-7261", SE_AT_6="true positive")
    refused(client, store, path, settle("SEA-7261", "EMP-3702"), 409, END_ALERT, "Version 1 marks SE-AT-6 true positive, and the records now show benign")
    draft_alert(client, "SEA-7261")
    other = picks(BULK, "words the alert does not hold", NAMED, "nightly backup job")
    refused(client, store, path, {**settle("SEA-7261", "EMP-3702", version=2), "picks": other}, 409, END_ALERT,
            "Version 2 marks SE-AT-1 proposed, and the records now show check the words")
    refused(client, store, path, settle("SEA-7261", "EMP-3702", version=2, playbook_id="SEPB-3"), 409, END_ALERT, "leave out playbook_id")
    refused(client, store, path, settle("SEA-7261", "EMP-3702", version=2, playbook_id="SEPB-9"), 404, END_ALERT, "No playbook with id SEPB-9.")
    for unseen in UNSEEN:
        refused(client, store, path, {**opened("SEA-7261", "EMP-3702"), "playbook_id": unseen}, 422, "", "to open a case needs a playbook")
    del store.data["mo_closed_cases"]["SEC-6141"]  # the draft was right when it was saved
    refused(client, store, path, settle("SEA-7261", "EMP-3702", version=2), 409, END_ALERT, "Version 2 marks SE-AT-5 evidence, and the records now show nothing found")


def test_a_note_written_from_other_picks_settles_nothing(client, store):
    """Two risky activities give the same marks and the same verdict, and the note names the one it was written from."""
    draft_alert(client, "SEA-7264", picks(BULK, "runs a program from a temporary folder", NOT_NAMED, "runs a program from a temporary folder"))
    refused(client, store, ALERT % "SEA-7264", opened("SEA-7264", "EMP-3702"), 409, END_ALERT, "Version 1 does not rest on the picks "
            "sent: its row on SE-AT-1 does not name a program run from a temporary folder, which the picks give.")
    away = [{"item": i, "choice": c, "quote": "words the alert does not hold"} for i, c in (("activity", TOOL), ("known task", NAMED))]
    draft_alert(client, "SEA-7264", away)
    sent = {**opened("SEA-7264", "EMP-3702", version=2, reason="The program is looked at by hand."), "picks": [{**away[0], "choice": BULK}, away[1]]}
    refused(client, store, ALERT % "SEA-7264", sent, 409, END_ALERT, f"its row on SE-AT-1 does not name {BULK}, which the picks give.")
    assert call(client, ALERT % "SEA-7264", {**sent, "picks": away})[0] == 200


def test_a_note_that_says_the_choice_in_other_words_settles_nothing(client, store):
    """The marks and the picks are right, and the row on the activity words the choice its own way."""
    case = review(client, "SEA-7264", PICKS["SEA-7264"])
    row = next(m for m in case["added_by_the_company"]["measures"] if m["item"] == "SE-AT-1")
    row["sentence"] = "The scheduled task starts a program out of a temp folder."
    save(client, "/monitoring/alerts/SEA-7264/triage-notes", case, monitoring_triage.PROPOSALS[0])
    refused(client, store, ALERT % "SEA-7264", opened("SEA-7264", "EMP-3702"), 409, END_ALERT,
            f"its row on SE-AT-1 does not name {TEMPORARY}, which the picks give.")


@pytest.mark.parametrize("system, path", [("monitoring", "/alerts/{alert_id}/settle"), ("mail", "/reported-emails/{report_id}/verdict")])
def test_the_description_says_that_each_row_names_the_choice_sent(client, system, path):
    said = client.get(f"/{system}/openapi.json", headers=H).json()["paths"][path]["post"]["description"]
    assert "each row on a pick names the choice sent, in the words of its list" in said
    assert "does not name the choice sent for it, in the words of its list" in said


def test_the_description_says_which_alert_is_closed_and_which_becomes_a_case(client):
    said = client.get("/monitoring/openapi.json", headers=H).json()["paths"]["/alerts/{alert_id}/settle"]["post"]["description"]
    assert "one proposed as a true positive is never closed, and a case is opened on it" in said
    assert "one whose verdict is not worked out is closed or opened as a case, either with a reason" in said


def test_the_time_is_not_before_the_alert_and_the_same_minute_counts(client, store):
    draft_alert(client, "SEA-7251")
    refused(client, store, ALERT % "SEA-7251", opened("SEA-7251", "EMP-3702", at="05:19"), 409, END_ALERT,
            "SEA-7251 was raised 30 Nov 2026 at 05:20, after the time given, 30 Nov 2026 at 05:19.")
    status, out = call(client, ALERT % "SEA-7251", opened("SEA-7251", "EMP-3702", at="05:20"))
    assert status == 200 and out["case"]["opened_at"] == f"{TODAY}T05:20"


def test_an_analyst_does_not_settle_an_alert_on_their_own_account(client, store):
    store.data["mo_alerts"]["SEA-7262"]["account"] = "EMP-3702"
    refused(client, store, ALERT % "SEA-7262", settle("SEA-7262", "EMP-3702"), 409, END_ALERT, "is the account holder SEA-7262 names", "(SE-AU-1)")


def test_an_alert_that_arrives_is_new_when_the_one_it_repeats_is_settled(client, store):
    start = copy.deepcopy(store.data["mo_alerts"]["SEA-7251"])
    draft_alert(client, "SEA-7251")
    assert call(client, ALERT % "SEA-7251", opened("SEA-7251", "EMP-3702"))[0] == 200
    new = client.post("/admin/simulate/alert-raised", headers=H).json()["item_id"]
    assert store.data["mo_alerts"][new] == {**start, "id": new}
    draft_alert(client, new, PICKS["SEA-7251"])
    assert call(client, ALERT % new, opened("SEA-7251", "EMP-3703"))[0] == 200


# ------------------------------------------------------------------ both changes

def test_odd_input_is_refused_and_never_an_error(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        draft_ask(client, "SECQ-9805")
        draft_alert(client, "SEA-7261")
        for path, right, texts, end in ((ASK % "SECQ-9805", decision("EMP-3701"), ("reason", "note", "decided_by", "decision"), END_ASK),
                                        (ALERT % "SEA-7261", settle("SEA-7261", "EMP-3702"),
                                         ("reason", "note", "decided_by", "decision", "playbook_id", "at"), END_ALERT)):
            for field in texts:
                for value in (*HALVES, None, 5, True, [], {}):
                    refused(client, store, path, {**right, field: value}, 422, end, f"body.{field}")
            for value in (True, "1", 1.5, 0, -1, None, float("nan"), float("inf"), []):
                refused(client, store, path, {**right, "draft_version": value}, 422, end, "body.draft_version")
            refused(client, store, path, {**right, "draft_version": 10 ** 30}, 409, end, "has no saved")
            for body in ("[]", "null", "1", "", "{", {}, {**right, "role": "head"}, {k: v for k, v in right.items() if k != "draft_version"}):
                refused(client, store, path, body, 422, end)
            refused(client, store, path, {**right, "decided_by": "EMP-9999"}, 404, end, "No employee with id EMP-9999.")
            for ident in ("SEA-0", "SECQ-9801x", "%20", "%F0%9F%98%80"):
                refused(client, store, path.replace("SECQ-9805", ident).replace("SEA-7261", ident), right, 404, end)
        for at in ("24:00", "9:00", "09:60", "", "09:00:00"):
            refused(client, store, ALERT % "SEA-7261", settle("SEA-7261", "EMP-3702", at=at), 422, "", "body.at")
        one = PICKS["SEA-7261"][0]
        for sent in ([], None, [one, one], [one, {**one, "item": " ACTIVITY "}], [{**one, "quote": "\ud800"}], [{**one, "more": 1}], ["x"]):
            refused(client, store, ALERT % "SEA-7261", {**settle("SEA-7261", "EMP-3702"), "picks": sent}, 422, "", "body.picks")
        refused(client, store, ALERT % "SEA-7261", {**settle("SEA-7261", "EMP-3702"), "picks": [one]}, 409, END_ALERT, "The answer gives no pick for the known task")


def mcp(client, system, name, arguments) -> tuple:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    said = client.post(f"/{system}/mcp", headers=H, json=body).json()["result"]
    return bool(said.get("isError")), said["content"][0]["text"]


def test_the_changes_answer_over_mcp_as_over_http(client, store):
    for path, ident, name, right, wrong in (
            (ASK, {"ask_id": "SECQ-9805"}, "decide_containment_ask", decision("EMP-3701"), decision("EMP-3702")),
            (ALERT, {"alert_id": "SEA-7261"}, "settle_alert", settle("SEA-7261", "EMP-3702"), settle("SEA-7261", "EMP-3706"))):
        (one,) = ident.values()
        over_http = []
        for door in ("http", "mcp"):
            draft_ask(client, "SECQ-9805")
            draft_alert(client, "SEA-7261")
            if door == "http":
                over_http = [call(client, path % one, wrong)[1], call(client, path % one, right)[1]]
            else:
                failed, said = mcp(client, "monitoring", name, {**ident, **wrong})
                assert failed and said.startswith("HTTP 409") and over_http[0] in said
                failed, said = mcp(client, "monitoring", name, {**ident, **right})
                assert not failed and json.loads(said) == over_http[1]
            back_to_the_start(client, store, "monitoring")


# ------------------------------------------------------------------ from an alert to a case to a containment

def test_an_alert_becomes_a_case_and_the_case_a_containment(client, store):
    draft_alert(client, "SEA-7251")
    status, out = call(client, ALERT % "SEA-7251", opened("SEA-7251", "EMP-3702"))
    assert status == 200
    case = out["case"]["id"]
    check = read(client, f"/monitoring/cases/{case}/evidence-check")
    assert [standings(check)[e] for e in ("E1", "E2", "E3", "E4")] == ["present", "missing", "missing", "missing"]
    save(client, f"/monitoring/cases/{case}/evidence-checklists", check, monitoring_playbooks.PROPOSALS[0])

    arrived = client.post("/admin/simulate/containment-asked", headers=H).json()
    ask = arrived["item_id"]
    assert ask == "SECQ-9891" and f"on the case {case}." in arrived["message"]
    held = read(client, f"/monitoring/containment-asks/{ask}/request")
    assert (held["case_id"], held["target"], held["asked_by"]) == (case, "DC-01", "EMP-3702")
    sentence = {m["item"]: m["sentence"] for m in held["added_by_the_company"]["measures"]}
    assert sentence["SE-CT-2"] == (f"The case {case} holds 2 pieces of evidence, exactly the two that are needed: E1 (SEA-7251) and "
                                   "E2 (the process tree of the host around the alert, attached to the case).")
    assert standings(held)["SE-CT-5"] == "request"
    assert standings(read(client, f"/monitoring/cases/{case}/evidence-check"))["E2"] == "present"

    draft_ask(client, ask)
    for by in ("EMP-3702", "EMP-3701"):
        refused(client, store, ASK % ask, decision(by), 409, END_ASK, "Isaura Penhaligon (EMP-3700)")
    status, out = call(client, ASK % ask, decision("EMP-3700"))
    assert status == 200 and read(client, f"/monitoring/containment-asks/{ask}/request")["status"] == "approved"

    # a case with its ask gets no second one: the next ask is on SEC-6202, as with no case opened
    second = client.post("/admin/simulate/containment-asked", headers=H).json()["item_id"]
    assert store.data["mo_containment_asks"][second]["case_id"] == "SEC-6202"
    back_to_the_start(client, store, "monitoring")


def test_a_target_outside_the_register_of_targets_stops_the_chain(client, store):
    """FR-WS-03 is a host of the inventory and no containment target, so the ask on its case is not ready."""
    draft_alert(client, "SEA-7264")
    call(client, ALERT % "SEA-7264", opened("SEA-7264", "EMP-3702"))
    ask = client.post("/admin/simulate/containment-asked", headers=H).json()["item_id"]
    draft_ask(client, ask)
    refused(client, store, ASK % ask, decision("EMP-3701"), 409, END_ASK, "it has no entry in the register. (SE-CT-1)")
