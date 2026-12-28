"""Legal, the legal front door desk: every right answer of scenarios/legal-front.md for Legal Request Triage, Data Subject
Request Preparation and IP Renewal Check proved against the service, the rules that must not fire, the control points,
the set replies and the arrivals."""
import pytest
from conftest import H, make_env
from fastapi.testclient import TestClient

from company_demo.app import create_app


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/legal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, path):
    return get(client, path)["added_by_the_company"]


def marks(a):
    return [(m["item"], m["standing"]) for m in a["rule_measures"]]


def mark_of(a, item):
    return next(m for m in a["rule_measures"] if m["item"] == item)


# ---------------------------------------------------------------- agent 1, Legal Request Triage
def trg(client, rid):
    return added(client, f"/request-triages/{rid}")


def test_lrq_9501_exactly_250000_goes_to_commercial_counsel(client):
    a = trg(client, "LRQ-9501")
    assert marks(a) == [("Kind", "listed"), ("Required information", "complete"), ("Owner", "proposed"),
                        ("Response target", "within target"), ("Open matters check", "nothing found")]
    assert mark_of(a, "Owner")["facts"]["owner_id"] == "EMP-3441"
    assert mark_of(a, "Response target")["facts"]["target"] == "2026-12-04"
    assert a["proposal_the_rules_give"] == "for the legal operations manager, assign as proposed"


def test_lrq_9502_information_missing(client):
    a = trg(client, "LRQ-9502")
    assert marks(a)[1:3] == [("Missing, the yearly value", "missing"), ("Missing, the draft attached", "missing")]
    assert mark_of(a, "Response target")["facts"]["target"] == "2026-12-07"
    assert a["proposal_the_rules_give"] == "back to the requester, information missing"


def test_lrq_9503_an_open_matter_and_a_deadline_sooner_than_the_target(client):
    a = trg(client, "LRQ-9503")
    assert mark_of(a, "Response target")["standing"] == "sooner than the target"
    assert mark_of(a, "Response target")["facts"]["target"] == "2026-11-30"
    assert mark_of(a, "Open matters check")["standing"] == "control point"
    assert a["proposal_the_rules_give"] == "for the legal operations manager, a control point first"


def test_lrq_9504_form_and_attachment_disagree(client):
    a = trg(client, "LRQ-9504")
    assert mark_of(a, "Kind")["standing"] == mark_of(a, "Response target")["standing"] == "disagree"
    assert [w["target"] for w in mark_of(a, "Response target")["facts"]["ways"]] == ["2026-11-27", "2026-12-02"]
    assert mark_of(a, "Owner")["standing"] == "proposed"
    assert a["proposal_the_rules_give"] == "for the legal operations manager, the records disagree"


def test_lrq_9505_a_personal_matter_and_not_held(client):
    a = trg(client, "LRQ-9505")
    assert [s for _, s in marks(a)][:4] == ["rules silent"] * 4
    assert a["proposal_the_rules_give"] == "for the legal operations manager, the rules do not cover it"
    assert "LRQ-9599" in get(client, "/request-triages/LRQ-9599", 404)["detail"]


def test_a_target_crosses_no_holiday_here_but_counts_working_days(client):
    # 26 Nov 2026 is a Thursday: two working days are 27 Nov and 30 Nov 2026
    assert mark_of(trg(client, "LRQ-9503"), "Response target")["facts"]["target"] == "2026-11-30"


# ---------------------------------------------------------------- agent 2, Data Subject Request Preparation
def dsr(client, did):
    return added(client, f"/data-subject-request-checks/{did}")


def test_dsr_4801_ready_to_reply(client):
    a = dsr(client, "DSR-4801")
    assert marks(a) == [("Request type", "listed"), ("Identity", "verified"), ("Due date", "within time"),
                        ("Records in scope", "in scope")]
    assert a["records_by_system"] == {"registry": 1, "people": 6, "payroll": 24, "payables": 3}
    assert a["proposal_the_rules_give"] == "for privacy counsel, ready to reply"


def test_dsr_4802_identity_first_and_nothing_gathered(client):
    out = get(client, "/data-subject-request-checks/DSR-4802")
    a = out["added_by_the_company"]
    assert mark_of(a, "Identity")["standing"] == "not verified" and mark_of(a, "Records in scope")["standing"] == "nothing found"
    assert out["index"] == "not gathered before identity is verified"
    assert a["proposal_the_rules_give"] == "back to the privacy team, identity first"


def test_dsr_4803_exactly_7_days_and_withholdings(client):
    a = dsr(client, "DSR-4803")
    assert (mark_of(a, "Due date")["standing"], mark_of(a, "Due date")["facts"]["days_ahead"]) == ("due soon", 7)
    assert [s for _, s in marks(a)][4:] == ["possible withholding", "possible withholding"]
    assert a["proposal_the_rules_give"] == "for privacy counsel, withholdings to decide"


def test_dsr_4804_a_legal_hold_is_a_control_point(client):
    a = dsr(client, "DSR-4804")
    assert ("Legal hold, MAT-4401", "control point") in marks(a)
    assert a["proposal_the_rules_give"] == "for privacy counsel, a control point first"


def test_dsr_4805_mailbox_and_form_disagree(client):
    a = dsr(client, "DSR-4805")
    r = mark_of(a, "Due date")
    assert r["standing"] == "disagree"
    assert [(w["due"], w["standing"]) for w in r["facts"]["ways"]] == [("2026-12-02", "due soon"), ("2026-12-09", "within time")]
    assert a["proposal_the_rules_give"] == "for privacy counsel, the records disagree"


def test_dsr_4806_portability_and_4807_retention(client):
    a = dsr(client, "DSR-4806")
    assert mark_of(a, "Request type")["standing"] == mark_of(a, "Due date")["standing"] == "rules silent"
    assert a["proposal_the_rules_give"] == "for privacy counsel, the rules do not cover it"
    b = dsr(client, "DSR-4807")
    assert [s for _, s in marks(b)][4:] == ["kept by retention", "kept by retention"]
    assert b["proposal_the_rules_give"] == "for privacy counsel, withholdings to decide"
    assert "DSR-4899" in get(client, "/data-subject-request-checks/DSR-4899", 404)["detail"]


def test_a_dsr_answer_names_no_other_person_or_content(client):
    text = str(get(client, "/data-subject-request-checks/DSR-4803"))
    assert "names other people" in text and "grievance record" in text and "GRV-" not in text


# ---------------------------------------------------------------- agent 3, IP Renewal Check
def ipr(client, right):
    return added(client, f"/ip-renewal-check?right={right}")


def test_ipr_4901_exactly_90_days_is_due(client):
    a = ipr(client, "IPR-4901")
    assert marks(a) == [("IPR-4901, trade mark TARNWELL (word)", "renew due")] and a["rule_measures"][0]["facts"]["days"] == 90
    assert a["proposal_the_rules_give"] == "for IP counsel, renewals to instruct"


def test_ipr_4903_in_grace_and_4907_nothing_due(client):
    a = ipr(client, "IPR-4903")
    assert a["rule_measures"][0]["standing"] == "in grace" and "10 Apr 2027" in a["rule_measures"][0]["sentence"]
    assert a["proposal_the_rules_give"] == "for IP counsel, a renewal in its grace period"
    assert ipr(client, "IPR-4907")["proposal_the_rules_give"] == "for IP counsel, nothing due"
    assert ipr(client, "IPR-4902")["rule_measures"][0]["facts"]["days"] == 20


def test_ipr_4904_held_by_a_person_4905_disagree_4906_silent(client):
    a = ipr(client, "IPR-4904")
    assert [s for _, s in marks(a)] == ["nothing due", "control point"]
    assert a["proposal_the_rules_give"] == "for IP counsel, a control point first"
    b = ipr(client, "IPR-4905")
    assert [(w["days"], w["standing"]) for w in b["rule_measures"][0]["facts"]["ways"]] == [(65, "renew due"), (93, "nothing due")]
    assert b["proposal_the_rules_give"] == "for IP counsel, the records disagree"
    assert ipr(client, "IPR-4906")["proposal_the_rules_give"] == "for IP counsel, the rules do not cover it"
    assert "IPR-4999" in get(client, "/ip-renewal-check?right=IPR-4999", 404)["detail"]


def test_the_run_for_today_leaves_out_92_days(client):
    out = get(client, "/ip-renewal-check")
    assert out["rights_read"] == ["IPR-4903", "IPR-4902", "IPR-4905", "IPR-4901", "IPR-4904", "IPR-4906"]
    assert "IPR-4911" not in out["rights_read"]
    assert out["added_by_the_company"]["proposal_the_rules_give"] == "for IP counsel, the rules do not cover it"
    body = {"right": "today", "rows": [{"right": "IPR-4903", "mark": "in grace"}],
            "proposal": "for IP counsel, the rules do not cover it"}
    assert post(client, "/ip-renewal-check/reviews", body)["check_id"] == "IPC-2026-11-30"


@pytest.mark.parametrize("day", ["2027-08-30", "2027-12-01", "2027-12-31", "2028-02-29", "2028-04-20", "2028-08-29",
                                 "2028-11-30", "2028-12-31"])
def test_the_rights_hold_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        for right, standing in (("IPR-4901", "renew due"), ("IPR-4902", "renew due"), ("IPR-4903", "in grace"),
                                ("IPR-4905", "disagree"), ("IPR-4907", "nothing due"), ("IPR-4911", "nothing due"),
                                ("IPR-4912", "nothing due")):
            assert ipr(client, right)["rule_measures"][0]["standing"] == standing, right
        assert ipr(client, "IPR-4901")["rule_measures"][0]["facts"]["days"] == 90
        assert sorted(get(client, "/ip-renewal-check")["rights_read"]) == [f"IPR-490{n}" for n in range(1, 7)]


# ---------------------------------------------------------------- the arrivals
def test_the_arrivals_of_the_desk(client):
    r = client.post("/admin/simulate/legal-request", headers=H).json()
    assert r["item_id"] == "LRQ-9570"
    assert added(client, "/request-triages/LRQ-9570")["proposal_the_rules_give"] == \
        "for the legal operations manager, assign as proposed"
    r = client.post("/admin/simulate/legal-request", headers=H).json()
    assert added(client, f"/request-triages/{r['item_id']}")["proposal_the_rules_give"] == \
        "back to the requester, information missing"
    r = client.post("/admin/simulate/data-subject-request", headers=H).json()
    assert r["item_id"] == "DSR-4870"
    assert added(client, "/data-subject-request-checks/DSR-4870")["proposal_the_rules_give"] == "for privacy counsel, ready to reply"


@pytest.mark.parametrize("kind, record_set, not_held, path, said", [
    ("legal-request", "lg_requests", "LRQ-9599", "/request-triages/", "Requests start at LRQ-9501."),
    ("data-subject-request", "lg_subject_requests", "DSR-4899", "/data-subject-request-checks/",
     "Requests for personal data start at DSR-4801.")])
def test_no_arrival_takes_the_id_not_held(client, store, kind, record_set, not_held, path, said):
    ids = {client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(40)}
    assert len(ids) == 40 and not_held not in ids and max(store.data[record_set]) > not_held
    assert get(client, path + not_held, 404)["detail"].endswith(said)


def test_an_assigned_request_takes_no_triage(client, store):
    body = {"rows": [{"check": "Kind", "mark": "listed"}],
            "proposal": "for the legal operations manager, assign as proposed"}
    assert post(client, "/request-triages/LRQ-9511/reviews", body, 409)["detail"] == (
        "LRQ-9511 is assigned. A triage covers a request not yet assigned. Nothing was saved.")
    assert not store.data["lg_requests"]["LRQ-9511"].get("triage_drafts")
    assert get(client, "/request-triages/LRQ-9511")["id"] == "LRQ-9511"
