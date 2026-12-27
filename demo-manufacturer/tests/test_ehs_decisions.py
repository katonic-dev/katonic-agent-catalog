"""The changes of the EHS system, record_regulator_report and record_days_lost: every planted case of
scenarios/ehs-1-incident.md, allowed and refused."""
import copy
import json
from datetime import date, timedelta

import pytest

from conftest import H, TODAY, client_on

MANAGER = "EMP-411"
COMPLETE = "for the safety manager, report complete"
DUE = "for the safety manager, a regulator report to file by its due date"
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-10-31", "2028-01-01",
         "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-15", "2028-12-31"]


def report(client, iid, filed_on=TODAY, status=200, by=MANAGER, reference="HSR-26-118"):
    r = client.post(f"/ehs/incidents/{iid}/regulator-report", headers=H,
                    json={"filed_on": filed_on, "filed_by": by, "reference": reference})
    assert r.status_code == status, r.text
    return r.json() if status == 200 else r.json()["detail"]


def lost(client, iid, days, status=200, by=MANAGER):
    r = client.post(f"/ehs/incidents/{iid}/days-lost", headers=H, json={"days_lost": days, "recorded_by": by})
    assert r.status_code == status, r.text
    return r.json() if status == 200 else r.json()["detail"]


def refused(store, call, client, *args, status=409, **kw):
    before = copy.deepcopy(store.data)
    detail = call(client, *args, status=status, **kw)
    assert store.data == before and "Nothing was changed." in detail
    return detail


def review(client, iid):
    x = client.get(f"/ehs/incidents/{iid}/check", headers=H).json()["added_by_the_company"]
    return x["proposal_the_rules_give"], {r["item"]: r for r in x["check_rows"]}


# ------------------------------------------------------------ the report to the regulator

def test_a_report_filed_in_time(client, store):
    before = copy.deepcopy(store.data["ehs_incidents"])
    made = report(client, "SIR-2104")
    assert (made["applied"], made["kind"], made["incident_id"]) == (True, "change", "SIR-2104")
    held = {"id": "HSR-26-118", "filed_on": TODAY, "by": MANAGER, "on": TODAY}
    assert made["regulator_report"] == held and made["due"] == "2026-12-11" and made["days_late"] == 0
    assert "in time" in made["message"] and "Nothing was sent to the regulator." in made["message"]
    proposal, rows = review(client, "SIR-2104")
    assert proposal == made["proposal_the_rules_give"] == COMPLETE and rows["regulator report"]["standing"] == "filed"
    before["SIR-2104"]["regulator_report"] = held
    assert store.data["ehs_incidents"] == before
    changes = str(client.get("/admin/changes", headers=H).json())
    assert "ehs_incidents" in changes and "regulator_report" in changes


def test_a_report_filed_late_is_recorded_and_said_to_be_late(client, store):
    made = report(client, "SIR-2102")
    assert made["days_late"] == 5 and "5 days late: it was due by 25 Nov 2026" in made["message"]
    proposal, rows = review(client, "SIR-2102")
    assert proposal == COMPLETE
    assert rows["regulator report"]["sentence"] == (
        "Reported to the regulator on 30 Nov 2026 (HSR-26-118), due by 25 Nov 2026, so 5 days late.")
    detail = refused(store, report, client, "SIR-2102")
    assert "already recorded on SIR-2102, by EMP-411 Petra Galloway on 30 Nov 2026 (DR-2)" in detail
    assert "HSR-26-118, was filed on 30 Nov 2026 with 12 days lost" in refused(store, lost, client, "SIR-2102", 13)


@pytest.mark.parametrize("filed_on, late", [("2026-11-25", 0), ("2026-11-26", 1), ("2026-11-10", 0)])
def test_the_fifteenth_day_is_in_time(client, filed_on, late):
    made = report(client, "SIR-2102", filed_on)
    assert made["days_late"] == late
    assert review(client, "SIR-2102")[1]["regulator report"]["facts"]["days_past_due"] == late


def test_what_is_not_reportable_or_cannot_be_told_is_refused(client, store):
    assert "7 days lost, not more than 7: not reportable (SI-2, DR-14)" in refused(store, report, client, "SIR-2101")
    assert "A near miss" in refused(store, report, client, "SIR-2105")
    assert "cannot be told" in refused(store, report, client, "SIR-2103")


def test_the_filing_day_lies_between_the_incident_and_the_company_date(client, store):
    assert "is before SIR-2102 happened, on 10 Nov 2026 (DR-14)" in refused(store, report, client, "SIR-2102", "2026-11-09")
    assert "is after the company date, 30 Nov 2026" in refused(store, report, client, "SIR-2102", "2026-12-01")


# ------------------------------------------------------------ the days lost

def test_days_lost_are_recorded_up_to_the_days_that_have_passed(client, store):
    assert "24 Nov 2026, 6 days before the company date, so 7 days" in refused(store, lost, client, "SIR-2103", 7)
    made = lost(client, "SIR-2103", 6)
    assert made["days_lost_record"] == {"days_lost": 6, "before": None, "by": MANAGER, "on": TODAY}
    assert made["proposal_the_rules_give"] == COMPLETE == review(client, "SIR-2103")[0]
    assert made["regulator_report_due"] is None
    held = client.get("/ehs/incidents/SIR-2103", headers=H).json()
    assert held["days_lost"] == 6 and held["days_lost_records"] == [made["days_lost_record"]]
    assert "the same figure" in refused(store, lost, client, "SIR-2103", 6)
    assert "is lower" in refused(store, lost, client, "SIR-2103", 0)


def test_an_eighth_day_makes_the_injury_reportable_and_the_report_can_be_recorded(client, store):
    assert "5 is lower" in refused(store, lost, client, "SIR-2101", 5)
    assert "the same figure" in refused(store, lost, client, "SIR-2101", 7)
    assert "cannot have been lost" in refused(store, lost, client, "SIR-2101", 13)
    refused(store, report, client, "SIR-2101")
    made = lost(client, "SIR-2101", 8)
    assert made["regulator_report_due"] == "2026-12-03" and made["proposal_the_rules_give"] == DUE
    assert "corrected from 7" in made["message"] and "due by 3 Dec 2026" in made["message"]
    assert report(client, "SIR-2101")["days_late"] == 0
    assert "(DR-14)" in refused(store, lost, client, "SIR-2101", 9)


def test_a_figure_is_corrected_upward_more_than_once_and_each_is_kept(client):
    lost(client, "SIR-2101", 8)
    lost(client, "SIR-2101", 12)  # exactly the days since the incident
    rows = client.get("/ehs/incidents/SIR-2101", headers=H).json()["days_lost_records"]
    assert [(r["before"], r["days_lost"]) for r in rows] == [(7, 8), (8, 12)]


def test_days_lost_are_for_an_injury_only(client, store):
    assert "is a dangerous occurrence" in refused(store, lost, client, "SIR-2104", 1)
    assert "is a near miss" in refused(store, lost, client, "SIR-2105", 1)


def test_an_injury_with_no_day_lost(client):
    assert "0 days lost are recorded on SIR-2103" in lost(client, "SIR-2103", 0)["message"]
    assert review(client, "SIR-2103")[0] == COMPLETE


# ------------------------------------------------------------ who, and odd input

def test_only_the_safety_manager(client, store):
    for by, why in (("EMP-405", "is shift supervisor"), ("EMP-999", "no person with id EMP-999")):
        assert why in refused(store, report, client, "SIR-2104", by=by)
        assert why in refused(store, lost, client, "SIR-2103", 6, by=by)
    assert "SIR-2199" in refused(store, report, client, "SIR-2199", status=404)
    assert "SIR-2199" in refused(store, lost, client, "SIR-2199", 6, status=404)


def test_odd_input_is_refused_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data)
    good = {"regulator-report": {"filed_on": TODAY, "filed_by": MANAGER, "reference": "HSR-1"},
            "days-lost": {"days_lost": 8, "recorded_by": MANAGER}}
    odd = {"regulator-report": [{"filed_on": "2026-02-30"}, {"filed_on": "2026-11-30T10:00:00+02:00"}, {"filed_on": 20261130},
                                {"filed_on": None}, {"filed_by": "\u00a0"}, {"filed_by": 411}, {"reference": " \t"},
                                {"reference": "x" * 81}, {"reference": "\ud800"}, {"reference": None}, {"due": TODAY}],
           "days-lost": [{"days_lost": -1}, {"days_lost": True}, {"days_lost": 7.5}, {"days_lost": 10 ** 30}, {"days_lost": 1e400},
                         {"days_lost": "many"}, {"days_lost": None}, {"days_lost": [8]}, {"recorded_by": ""}, {"kind": "injury"}]}
    for path, body in good.items():
        url = f"/ehs/incidents/SIR-2102/{path}"
        for change in odd[path]:
            r = client.post(url, headers={**H, "Content-Type": "application/json"}, content=json.dumps({**body, **change}))
            assert r.status_code == 422, (change, r.text)
        for missing in body:
            assert client.post(url, headers=H, json={k: v for k, v in body.items() if k != missing}).status_code == 422
    assert store.data == before


def test_the_arrivals_have_no_day_behind_them(client, store):
    for _ in range(2):
        client.post("/admin/simulate/safety-incident-reported", headers=H)
    assert "0 days before the company date, so 1 day cannot" in refused(store, lost, client, "SIR-2171", 1)
    refused(store, report, client, "SIR-2171")


@pytest.mark.parametrize("day", DATES)
def test_the_cases_hold_on_any_date(day):
    def ago(n):
        return (date.fromisoformat(day) - timedelta(days=n)).isoformat()

    with client_on(day) as client:
        lost(client, "SIR-2103", 7, 409)
        assert lost(client, "SIR-2103", 6)["proposal_the_rules_give"] == COMPLETE
        report(client, "SIR-2101", day, 409)
        lost(client, "SIR-2101", 13, 409)
        assert lost(client, "SIR-2101", 8)["regulator_report_due"] == ago(-3)
        assert report(client, "SIR-2101", day)["days_late"] == 0
        for iid in ("SIR-2103", "SIR-2105"):
            report(client, iid, day, 409)
        report(client, "SIR-2102", ago(21), 409)
        report(client, "SIR-2102", ago(-1), 409)
        assert report(client, "SIR-2102", day)["days_late"] == 5
        assert report(client, "SIR-2104", day)["due"] == ago(-11)
