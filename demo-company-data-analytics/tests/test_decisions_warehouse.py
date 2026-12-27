"""The changes a member of staff makes in the data warehouse: a request for access approved or declined, a grant under
recertification kept or revoked, and a scanned column confirmed as personal data or not. Every row of the tables in
scenarios/warehouse-decisions.md is here."""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_data_analytics import events
from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from company_data_analytics.seed_common import long_date
from conftest import H, TODAY, make_env

GRANTED, CHANGED = "Nothing was granted.", "Nothing was changed."
WHY = "The team needs it for the year-end review."
OWNER, STEWARD, LEAD, MANAGER = "EMP-3043", "EMP-3731", "EMP-3723", "EMP-3032"
# a month end, 1 January, weekend days, 29 February, the first days of April and the last day the pages speak of
DAYS = ["2026-11-30", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-06-19", "2027-10-31",
        "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-13", "2028-12-31"]
SPECS = [s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(
    (Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))) if s["system"] in ("warehouse", "catalogue")]
KINDS = {"access": ("/warehouse/access-requests/%s/review", "/warehouse/access-requests/%s/checks"),
         "recert": ("/warehouse/recertifications/%s/review", "/warehouse/recertifications/%s/lists"),
         "scan": ("/warehouse/field-scans/%s/review", "/warehouse/field-scans/%s/check-lists")}


def start(day=TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def read(client, path) -> dict:
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def measures(client, kind, ident) -> dict:
    return {m["item"]: m for m in read(client, KINDS[kind][0] % ident)["added_by_the_company"]["measures"]}


def save(client, kind, ident, **marks) -> int:
    """Save the draft an agent would: one row for each measure, with its standing. `marks` puts another mark on an item."""
    rows = [{"item": f"{i} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(i.replace("-", "_"), m["standing"])} for i, m in measures(client, kind, ident).items()]
    path = KINDS[kind][1] % ident
    form = client.get("/warehouse/openapi.json").json()
    op = next(p for q, p in form["paths"].items() if q.removeprefix("/warehouse").split("{")[0] == path.removeprefix("/warehouse").split(ident)[0]
              and q.endswith(path.rsplit("/", 1)[1]))["post"]
    body = form["components"]["schemas"][op["requestBody"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[1]]
    proposal = body["properties"]["proposal"]["enum"][0]
    r = client.post(path, headers=H, json={"rows": rows, "proposal": proposal, "drafted_by": "agent"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def post(client, path, body):
    """Sent as Python writes JSON, so that half of a character pair can be sent."""
    return client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))


def access(client, ident, who, decision="approve", version=1, **more):
    return post(client, f"/warehouse/access-requests/{ident}/decision",
                {"decided_by": who, "decision": decision, "draft_version": version, **more})


def grant(client, ident, who, decision, version=1, recert="DTRT-504", **more):
    return post(client, f"/warehouse/recertifications/{recert}/grants/{ident}/decision",
                {"decided_by": who, "decision": decision, "draft_version": version, **more})


def column(client, name, who, decision, version=1, scan="DTPF-404", **more):
    return post(client, f"/warehouse/field-scans/{scan}/columns/{name}/classification",
                {"decided_by": who, "decision": decision, "draft_version": version, **more})


def done(r) -> dict:
    body = r.json()
    assert r.status_code == 200 and body["applied"] is True and body["kind"] == "change", r.text
    assert "simulated company" in body["message"], body["message"]
    return body


def refused(client, call, *args, says=(), closing=CHANGED, status=409, **kwargs) -> str:
    """The reason of a refusal, which ends with the closing sentence and leaves every record as it was."""
    data = client.app.state.ctx.store.data
    was = json.dumps(data, sort_keys=True)
    r = call(client, *args, **kwargs)
    detail = r.json()["detail"]
    assert (r.status_code, r.json()["applied"]) == (status, False), r.text
    assert status == 422 or detail.endswith(" " + closing), detail  # a refusal of the form is worded by the frame
    for words in [says] if isinstance(says, str) else says:
        assert words in detail, detail
    assert json.dumps(data, sort_keys=True) == was
    return detail


def reset(client, day=TODAY):
    assert client.post("/admin/reset/warehouse", headers=H).status_code == 200
    data = client.app.state.ctx.store.data
    assert data == start(day)


# ------------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_every_date(day):
    ends = {n: (date.fromisoformat(day) + timedelta(days=n)).isoformat() for n in (30, 60, 90, 365)}
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        for ident in ("DTY-805", "DTY-806", "DTY-807", "DTY-808", "DTY-809"):
            save(client, "access", ident)
        save(client, "recert", "DTRT-504")
        save(client, "scan", "DTPF-404")

        # DTY-805: two approvals, exactly 90 days
        refused(client, access, "DTY-805", "EMP-3350", closing=GRANTED, says=(
            "Wilhelmina Corrow (EMP-3350), sales operations manager, does not hold this decision. By DT-AU-11 and DT-AU-12",
            "the data owner, Imogen Hartree (EMP-3043) and the privacy steward, Delen Trezise (EMP-3731)"))
        first = done(access(client, "DTY-805", OWNER))
        assert first["grant"] is None and [s["employee_id"] for s in first["still_needed"]] == [STEWARD]
        assert first["access_request"]["status"] == "awaiting the privacy steward" and "decision" not in first["access_request"]
        refused(client, access, "DTY-805", OWNER, closing=GRANTED, says=f"already decided on DTY-805, on {long_date(day)}: approve.")
        second = done(access(client, "DTY-805", STEWARD))
        assert second["grant"] == {
            "id": "DTGR-91", "holder_id": "EMP-3040", "table_id": "DTT-24", "department_at_grant": "DEP-20", "granted_at": day,
            "last_used_at": None, "columns": ["CaseId", "Name", "Phone"], "ends_on": ends[90], "access_request_id": "DTY-805"}
        assert second["grant"] in read(client, "/warehouse/grants")["items"]
        for who in (OWNER, STEWARD, LEAD):
            refused(client, access, "DTY-805", who, closing=GRANTED, says="A decision is already recorded on DTY-805, by Delen Trezise")

        # DTY-806: the policy does not list the department, so a third approval and a reason in each
        refused(client, access, "DTY-806", OWNER, closing=GRANTED, says=("DEP-24", "is not among them.", "DT-AR-1, DT-AU-13"))
        assert [s["employee_id"] for s in done(access(client, "DTY-806", OWNER, reason=WHY))["still_needed"]] == [STEWARD, LEAD]
        assert done(access(client, "DTY-806", STEWARD, reason=WHY))["grant"] is None
        refused(client, access, "DTY-806", LEAD, closing=GRANTED, says="gives a reason")
        assert done(access(client, "DTY-806", LEAD, reason=WHY))["grant"]["ends_on"] == ends[60]

        # DTY-807: 120 days asked, 90 the most, and every column for reporting
        refused(client, access, "DTY-807", OWNER, closing=GRANTED, says=("asks for 120 days; the policy allows at most 90 days", "DT-AR-3"))
        done(access(client, "DTY-807", OWNER, days=90))
        made = done(access(client, "DTY-807", STEWARD))["grant"]
        assert (made["columns"], made["ends_on"]) == (["CaseId", "Topic"], ends[90])

        # DTY-808: the privacy steward's own request
        refused(client, access, "DTY-808", STEWARD, closing=GRANTED, says=(
            "nobody does (DT-AU-1)", "the line manager of the privacy steward, Sidony Polwhele (EMP-3723)"))
        stood_in = done(access(client, "DTY-808", LEAD))["decision"]
        assert stood_in["as"] == "line manager of the privacy steward" and "DT-AU-1" in stood_in["rule_ids"]
        assert done(access(client, "DTY-808", OWNER))["grant"]["ends_on"] == ends[30]

        # DTRT-504
        assert {i: m["standing"] for i, m in measures(client, "recert", "DTRT-504").items()} == {
            "DTGR-10": "in use", "DTGR-11": "unused", "DTGR-12": "role changed", "DTGR-13": "role changed", "DTGR-14": "in use"}
        done(grant(client, "DTGR-10", OWNER, "keep"))
        refused(client, grant, "DTGR-11", OWNER, "keep", says=("exactly the 90 days that make it unused", "an unused grant needs a reason (DT-AU-14)"))
        done(grant(client, "DTGR-11", OWNER, "keep", reason=WHY))
        for more in ({}, {"reason": WHY}):
            refused(client, grant, "DTGR-12", OWNER, "keep", says=("does not list it for personal data", "revoked and not kept (DT-AU-14)"), **more)
        assert done(grant(client, "DTGR-12", OWNER, "revoke"))["grant"]["revoked_on"] == day
        refused(client, grant, "DTGR-13", OWNER, "keep", says="whose holder's role has changed needs a reason")
        done(grant(client, "DTGR-13", OWNER, "keep", reason=WHY))
        refused(client, grant, "DTGR-14", OWNER, "keep", says=("nobody does (DT-AU-1)", "Clemence Ardley (EMP-3032)"))
        last = done(grant(client, "DTGR-14", MANAGER, "keep"))
        assert last["status"] == "decided" and last["still_to_decide"] == []
        refused(client, grant, "DTGR-1", OWNER, "keep", status=404, says="No grant with id DTGR-1. DTRT-504 covers no grant with that id.")

        # DTPF-404, and the request that waits on the same table
        assert {i: m["standing"] for i, m in measures(client, "scan", "DTPF-404").items()} == {
            "CallbackId": "no pattern", "ContactName": "not classified", "ContactPhone": "not classified",
            "ServicePhone": "not classified", "Region": "no pattern"}
        assert [m["standing"] for m in measures(client, "access", "DTY-809").values()] == ["allowed", "as asked", "within", "listed"]
        refused(client, column, "ContactName", LEAD, "personal", says="the privacy steward, Delen Trezise (EMP-3731)")
        refused(client, column, "Region", STEWARD, "personal", says=("Region matches no personal data pattern.", "DT-PD-4"))
        refused(client, column, "ServicePhone", STEWARD, "not personal", status=422, says="to say not personal needs a reason")
        made = done(column(client, "ContactName", STEWARD, "personal"))
        assert made["table"]["classification"] == "personal" and "was classified internal" in made["message"]
        done(column(client, "ServicePhone", STEWARD, "not personal", reason="It is the company's own support line."))
        assert done(column(client, "ContactPhone", STEWARD, "personal"))["status"] == "decided"
        refused(client, access, "DTY-809", OWNER, closing=GRANTED, says="marks DT-AR-1 allowed, and the records now show not allowed")
        assert [m["standing"] for m in measures(client, "access", "DTY-809").values()] == ["not allowed", "narrower", "too long", "listed"]

        # DTY-809 as it stands at the start: internal, so the owner alone, and no grant
        reset(client, day)
        save(client, "access", "DTY-809")
        made = done(access(client, "DTY-809", OWNER))
        assert made["grant"] is None and made["decision"]["ends_on"] == ends[365] and made["decision"]["grant_id"] is None
        assert made["decision"]["columns"] == ["CallbackId", "ContactName", "Region"]
        assert [g["id"] for g in read(client, "/warehouse/grants")["items"]] == [f"DTGR-{n}" for n in range(1, 15)]
        reset(client, day)


# ------------------------------------------------------------------ decide_access_request

def test_the_review_shows_the_approvals_and_the_decision_and_the_reset_gives_the_start_back(client):
    save(client, "access", "DTY-805")
    assert not {"approvals", "decision"} & set(read(client, "/warehouse/access-requests/DTY-805/review"))
    done(access(client, " dty-805 ", " emp-3043 ", days=60, note="For the winter campaign."))
    done(access(client, "DTY-805", STEWARD))
    held = read(client, "/warehouse/access-requests/DTY-805/review")
    assert held["status"] == "approved" and [(a["decided_by"], a["days"]) for a in held["approvals"]] == [(OWNER, 60), (STEWARD, 60)]
    assert held["approvals"][0] == {
        "decision": "approve", "decided_by": OWNER, "decided_on": TODAY, "as": "data owner", "rule_ids": ["DT-AU-11"],
        "draft_version": 1, "reason": None, "note": "For the winter campaign.", "days": 60}
    assert held["decision"]["rule_ids"] == ["DT-AU-11", "DT-AU-12"] and held["decision"]["ends_on"] == "2027-01-29"
    assert client.get("/admin/changes", headers=H).json()["changed_by"].keys() == {"warehouse"}
    reset(client)


def test_the_fewest_days_an_approver_gives_count(client):
    save(client, "access", "DTY-805")
    refused(client, access, "DTY-805", OWNER, days=91, closing=GRANTED, says="asks for 90 days, and an approval gives no more")
    refused(client, access, "DTY-805", OWNER, days=10 ** 30, closing=GRANTED, says="no more than was asked")
    done(access(client, "DTY-805", OWNER, days=30.0))
    assert done(access(client, "DTY-805", STEWARD, days=45))["grant"]["ends_on"] == "2026-12-30"
    save(client, "access", "DTY-807")
    refused(client, access, "DTY-807", OWNER, days=91, closing=GRANTED, says="allows at most 90 days")
    done(access(client, "DTY-807", OWNER, days=90))


def test_one_decline_settles_a_request_and_gives_a_reason(client):
    save(client, "access", "DTY-805")
    done(access(client, "DTY-805", OWNER))
    for reason in ("", " ", "\u00a0\u200b", "\u3164" * 12, "too short"):
        refused(client, access, "DTY-805", STEWARD, "decline", reason=reason, status=422, says="reason")
    refused(client, access, "DTY-805", STEWARD, "decline", reason=WHY, days=30, status=422, says="an approval only")
    refused(client, access, "DTY-805", OWNER, "decline", reason=WHY, closing=GRANTED, says="already decided on DTY-805")
    refused(client, access, "DTY-805", "EMP-3040", "decline", reason=WHY, closing=GRANTED, says="does not hold this decision")
    made = done(access(client, "DTY-805", STEWARD, "decline", reason=WHY))
    assert made["grant"] is None and made["decision"]["decision"] == "decline" and made["access_request"]["status"] == "declined"
    refused(client, access, "DTY-805", STEWARD, closing=GRANTED, says="already recorded")
    assert "DTGR-91" not in client.app.state.ctx.store.data["wh_grants"]


def test_an_approval_counts_for_the_draft_version_it_was_given_on(client):
    save(client, "access", "DTY-805")
    done(access(client, "DTY-805", OWNER))
    assert save(client, "access", "DTY-805") == 2
    second = done(access(client, "DTY-805", STEWARD, version=2))
    assert second["grant"] is None and [s["employee_id"] for s in second["still_needed"]] == [OWNER]
    refused(client, access, "DTY-805", STEWARD, version=2, closing=GRANTED, says="already decided")
    assert done(access(client, "DTY-805", OWNER, version=2))["grant"]["id"] == "DTGR-91"


def test_a_restricted_table_needs_the_data_governance_lead(client):
    save(client, "access", "DTY-802")  # DEP-14 is not listed for restricted data: the lead decides once, for both rules
    refused(client, access, "DTY-802", STEWARD, closing=GRANTED, says="data governance lead, Sidony Polwhele")
    done(access(client, "DTY-802", LEAD, reason=WHY))
    made = done(access(client, "DTY-802", "EMP-3151", reason=WHY))
    assert made["grant"]["columns"] == ["AccountCode", "Amount", "CostCentre"] and made["decision"]["rule_ids"] == ["DT-AU-11", "DT-AU-12", "DT-AU-13"]


def test_the_data_owner_does_not_decide_on_their_own_request(client, store):
    store.data["wh_access_requests"]["DTY-805"]["requested_by"] = OWNER
    save(client, "access", "DTY-805")
    refused(client, access, "DTY-805", OWNER, closing=GRANTED, says=("DT-AU-1", "Clemence Ardley (EMP-3032)"))
    done(access(client, "DTY-805", MANAGER))
    assert done(access(client, "DTY-805", STEWARD))["grant"]["holder_id"] == OWNER


def test_nothing_is_granted_where_the_least_access_is_no_column(client, store):
    store.data["wh_access_requests"]["DTY-806"].update(columns=["Name", "Phone"], requested_by="EMP-3040")
    save(client, "access", "DTY-806")
    refused(client, access, "DTY-806", OWNER, closing=GRANTED, says="leaves no column to grant (DT-AR-2)")


def test_a_decision_on_access_rests_on_a_saved_draft_that_still_holds(client):
    refused(client, access, "DTY-805", OWNER, closing=GRANTED, says="DTY-805 has no saved access request check with version 1. None is saved.")
    save(client, "access", "DTY-805", DT_AR_1="not allowed")
    refused(client, access, "DTY-805", OWNER, closing=GRANTED, says="Version 1 marks DT-AR-1 not allowed, and the records now show allowed")
    refused(client, access, "DTY-805", OWNER, version=2, closing=GRANTED, says="The saved versions are 1.")


# ------------------------------------------------------------------ decide_recertified_grant

def test_a_recertification_shows_its_decisions_and_the_reset_gives_the_start_back(client):
    save(client, "recert", "DTRT-504")
    made = done(grant(client, "dtgr-12", OWNER, "revoke", note="Moved to the warehouse."))
    assert made["still_to_decide"] == ["DTGR-10", "DTGR-11", "DTGR-13", "DTGR-14"] and made["status"] == "open, awaiting the data owner"
    held = read(client, "/warehouse/recertifications/DTRT-504/review")
    assert held["grant_decisions"] == [{
        "item": "DTGR-12", "decision": "revoke", "decided_by": OWNER, "decided_on": TODAY, "as": "data owner", "rule_ids": ["DT-AU-14"],
        "draft_version": 1, "reason": None, "note": "Moved to the warehouse."}]
    assert "DTGR-12" in measures(client, "recert", "DTRT-504")  # it stays in the one that revoked it
    listed = {g["id"]: g for g in read(client, "/warehouse/grants")["items"]}
    assert (listed["DTGR-12"]["revoked_on"], listed["DTGR-12"]["revoked_in"]) == (TODAY, "DTRT-504")
    refused(client, grant, "DTGR-12", OWNER, "keep", says="A decision is already recorded on DTGR-12 in DTRT-504")
    reset(client)


def test_a_recertification_whose_last_open_grant_is_revoked_in_another_is_decided(client, store):
    ident, who = events.simulate(store, "access-recertification")["item_id"], "EMP-3151"
    save(client, "recert", ident)
    save(client, "recert", "DTRT-501")
    for g in ("DTGR-1", "DTGR-2", "DTGR-4"):
        assert done(grant(client, g, who, "keep", recert=ident, reason=WHY))["status"] == "open, awaiting the data owner"
    made = done(grant(client, "DTGR-3", who, "revoke", recert="DTRT-501"))
    assert made["status"] == "open, awaiting the data owner"
    assert f"{ident} has nothing left to decide, so its status is decided." in made["message"]
    held = read(client, f"/warehouse/recertifications/{ident}/review")
    assert held["status"] == "decided" and len(held["grant_decisions"]) == 3
    assert store.data["wh_recertifications"]["DTRT-504"]["status"] == "open, awaiting the data owner"
    reset(client)


def later(store, days: int) -> str:
    """Another recertification of the same data owner, opened some days on."""
    opened = (date.fromisoformat(TODAY) + timedelta(days=days)).isoformat()
    store.data["wh_recertifications"]["DTRT-599"] = {
        "id": "DTRT-599", "owner_id": OWNER, "opened_at": f"{opened}T06:50", "status": "open, awaiting the data owner"}
    return "DTRT-599"


def test_a_later_recertification_leaves_out_what_was_revoked_and_can_decide_again_on_what_was_kept(client, store):
    save(client, "recert", "DTRT-504")
    done(grant(client, "DTGR-12", OWNER, "revoke"))
    done(grant(client, "DTGR-10", OWNER, "keep"))
    ident = later(store, 0)
    assert list(measures(client, "recert", ident)) == ["DTGR-10", "DTGR-11", "DTGR-13", "DTGR-14"]
    save(client, "recert", ident)
    refused(client, grant, "DTGR-12", OWNER, "revoke", recert=ident, status=404, says="covers no grant")
    made = done(grant(client, "DTGR-10", OWNER, "revoke", recert=ident))
    assert "DTGR-10" in measures(client, "recert", "DTRT-504")  # decided on there, so it stays there
    assert "every other recertification that has not decided on it leaves the grant out." in made["message"]


def test_a_grant_by_an_access_request_is_first_recertified_after_the_day_it_was_made(client, store):
    save(client, "access", "DTY-806")
    for who in (OWNER, STEWARD, LEAD):
        done(access(client, "DTY-806", who, reason=WHY))
    assert "DTGR-91" not in measures(client, "recert", "DTRT-504")
    assert "DTGR-91" not in measures(client, "recert", later(store, 0))
    ident = later(store, 1)
    assert measures(client, "recert", ident)["DTGR-91"]["standing"] == "in use"
    save(client, "recert", ident)
    # an exception lasts its days: a department the policy does not list keeps nothing in a recertification
    refused(client, grant, "DTGR-91", OWNER, "keep", recert=ident, reason=WHY, says="DTZ-3 does not list")
    done(grant(client, "DTGR-91", OWNER, "revoke", recert=ident))


def test_a_grant_revoked_is_not_in_a_recertification_that_arrives(client, store):
    save(client, "recert", "DTRT-501")
    done(grant(client, "DTGR-3", "EMP-3151", "revoke", recert="DTRT-501"))
    ident = events.simulate(store, "access-recertification")["item_id"]
    assert list(measures(client, "recert", ident)) == ["DTGR-1", "DTGR-2", "DTGR-4"]


def test_only_the_row_on_the_grant_must_still_hold(client):
    refused(client, grant, "DTGR-10", OWNER, "keep", says="no saved recertification list with version 1")
    save(client, "recert", "DTRT-504", DTGR_11="in use")
    done(grant(client, "DTGR-10", OWNER, "keep"))
    refused(client, grant, "DTGR-11", OWNER, "keep", reason=WHY, says="marks DTGR-11 in use, and the records now show unused")
    refused(client, grant, "DTGR-10", LEAD, "keep", recert="DTRT-501", status=404, says="DTRT-501 covers no grant")
    refused(client, grant, "DTGR-12", LEAD, "revoke", says="the data owner, Imogen Hartree (EMP-3043)")


def test_a_draft_row_on_another_grant_is_never_taken_for_this_one(client, store):
    # a list of DTRT-501 with a row on DTGR-1 only as part of a longer id has no row on DTGR-1
    save(client, "recert", "DTRT-501")
    rows = store.data["wh_recertifications"]["DTRT-501"]["recert_drafts"][0]["rows"]
    rows[0]["item"] = "DTGR-10 EMP-3044 on DTT-24"
    refused(client, grant, "DTGR-1", "EMP-3151", "keep", recert="DTRT-501", says="has no row on DTGR-1, and the records now show in use")


# ------------------------------------------------------------------ confirm_field_classification

def test_a_confirmed_column_is_in_the_register_and_the_reset_gives_the_start_back(client):
    save(client, "scan", "DTPF-404")
    done(column(client, "servicephone", STEWARD, "not personal", reason="It is the company's own support line."))
    table = read(client, "/catalogue/tables/DTT-25")
    assert table["columns"][-1] == {"name": "ServicePhone", "type": "text", "personal": False} and table["classification"] == "internal"
    done(column(client, "ContactPhone", STEWARD, "personal"))
    table = read(client, "/catalogue/tables/DTT-25")
    assert table["classification"] == "personal" and {c["name"]: c["personal"] for c in table["columns"]} == {
        "CallbackId": False, "ContactName": False, "ContactPhone": True, "RequestedDate": False, "Region": False, "ServicePhone": False}
    assert next(t for t in read(client, "/catalogue/tables")["items"] if t["id"] == "DTT-25") == {k: v for k, v in table.items() if k != "demo_data"}
    held = read(client, "/warehouse/field-scans/DTPF-404/review")
    assert held["added_by_the_company"]["standing_by_item"]["ContactPhone"] == "classified"
    assert [(x["item"], x["decision"]) for x in held["column_decisions"]] == [("ServicePhone", "not personal"), ("ContactPhone", "personal")]
    assert held["status"] == "scanned, awaiting the privacy steward"
    refused(client, column, "ContactPhone", STEWARD, "not personal", reason=WHY, says="A decision is already recorded on ContactPhone in DTPF-404")
    reset(client)


def test_a_scan_whose_last_open_column_is_classified_on_another_is_decided(client, store):
    ident = events.simulate(store, "field-scan")["item_id"]
    who = store.data["wh_field_scans"]["DTPF-401"]["steward_id"]
    left = [c for c, m in measures(client, "scan", "DTPF-401").items() if m["standing"] == "not classified"]
    save(client, "scan", "DTPF-401")
    save(client, "scan", ident)
    was = store.data["wh_field_scans"][ident]["status"]
    for c in left[1:]:
        done(column(client, c, who, "not personal", scan=ident, reason=WHY))
    assert store.data["wh_field_scans"][ident]["status"] == was
    made = done(column(client, left[0], who, "personal", scan="DTPF-401"))
    assert f"{ident} has nothing left to decide, so its status is decided." in made["message"]
    assert read(client, f"/warehouse/field-scans/{ident}/review")["status"] == "decided"
    reset(client)


def test_a_new_personal_column_is_added_and_the_grants_follow_the_classification(client):
    save(client, "scan", "DTPF-404")
    made = done(column(client, "ServicePhone", STEWARD, "personal"))
    assert made["table"]["columns"][-1] == {"name": "ServicePhone", "type": "text", "personal": True}
    assert "did not hold the column, so it is added" in made["message"] and "(DTPL-3)" in made["message"]


def test_a_column_classified_already_or_not_scanned_is_refused(client):
    save(client, "scan", "DTPF-402")
    refused(client, column, "Email", STEWARD, "personal", scan="DTPF-402", says=("holds it as personal", "DT-PD-2"))
    refused(client, column, "RequestedDate", STEWARD, "personal", status=404, says="DTPF-404 holds no column with that name.")
    refused(client, column, "ContactName", STEWARD, "personal", says="no saved personal data field check")
    save(client, "scan", "DTPF-404", ContactName="no pattern")
    refused(client, column, "ContactName", STEWARD, "personal", says="marks ContactName no pattern, and the records now show not classified")
    done(column(client, "ContactPhone", STEWARD, "personal"))


# ------------------------------------------------------------------ odd input and MCP

@pytest.mark.parametrize("call, args, closing", [
    (access, ("DTY-805", OWNER, "approve"), GRANTED), (grant, ("DTGR-12", OWNER, "revoke"), CHANGED),
    (column, ("ContactName", STEWARD, "personal"), CHANGED)])
def test_odd_input_is_refused_and_changes_nothing(client, call, args, closing):
    for kind, ident in (("access", "DTY-805"), ("recert", "DTRT-504"), ("scan", "DTPF-404")):
        save(client, kind, ident)
    item, who, decision = args
    for version in (0, -1, True, "1", 1.5, None, [1]):
        refused(client, call, item, who, decision, version=version, status=422, says="body.draft_version")
    refused(client, call, item, who, decision, version=10 ** 40, closing=closing, says="has no saved")
    for field in ("reason", "note"):
        refused(client, call, item, who, decision, status=422, says=f"body.{field}", **{field: "x\ud800" * 12})
    refused(client, call, item, who, "maybe", status=422, says="body.decision")
    refused(client, call, item, who, decision, status=422, says="role", role="data owner")
    refused(client, call, item, "EMP-9999", decision, status=404, says="No employee with id EMP-9999", closing=closing)
    for wrong in ("DTX-1", "%20", "%00", "%E3%85%A4", "x" * 300):
        r = call(client, wrong, who, decision)
        assert r.status_code == 404 and r.json()["applied"] is False and r.json()["detail"].endswith(closing)
    done(call(client, item, who, decision, version=1.0))


def over_mcp(client, system, name, **arguments) -> tuple:
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    said = client.post(f"/{system}/mcp", headers=H, json=call).json()["result"]
    return bool(said.get("isError")), said["content"][0]["text"]


def test_the_changes_over_mcp_are_as_over_http(client):
    for kind, ident in (("access", "DTY-809"), ("recert", "DTRT-504"), ("scan", "DTPF-404")):
        save(client, kind, ident)
    calls = [("decide_access_request", {"access_request_id": "DTY-809"}, OWNER, "approve", lambda: access(client, "DTY-809", OWNER)),
             ("decide_recertified_grant", {"recertification_id": "DTRT-504", "grant_id": "DTGR-12"}, OWNER, "revoke",
              lambda: grant(client, "DTGR-12", OWNER, "revoke")),
             ("confirm_field_classification", {"field_scan_id": "DTPF-404", "column": "ContactName"}, STEWARD, "personal",
              lambda: column(client, "ContactName", STEWARD, "personal"))]
    was = json.dumps(client.app.state.ctx.store.data)
    for name, ids, who, decision, _ in calls:
        failed, text = over_mcp(client, "warehouse", name, **ids, decided_by="EMP-3018", decision=decision, draft_version=1)
        assert failed and text.startswith("HTTP 409") and "does not hold this decision" in text
    assert json.dumps(client.app.state.ctx.store.data) == was
    for name, ids, who, decision, http in calls:
        failed, text = over_mcp(client, "warehouse", name, **ids, decided_by=who, decision=decision, draft_version=1)
        assert not failed and json.loads(text)["applied"] is True, text
        said = json.loads(text)
        client.app.state.ctx.store.data = json.loads(was)
        assert done(http()) == said
        client.app.state.ctx.store.data = json.loads(was)


# ------------------------------------------------------------------ the agents' cases

PLANTED = {"wh_access_requests": range(805, 810), "wh_grants": range(10, 15), "wh_recertifications": [504], "wh_field_scans": [404],
           "ca_doc_requests": [405]}


def test_the_records_planted_for_the_changes_move_no_case_of_an_agent(client, store):
    cases = [(spec, case) for spec in SPECS for case in spec["cases"]]
    assert len(cases) >= 25

    def reviews() -> list:
        out = []
        for spec, case in cases:
            asked = {"answer": json.dumps({"picks": case["picks"]})} if case.get("picks") else None
            r = client.get(f"/{spec['system']}{spec['read_path'] % case['id']}", headers=H, params=asked)
            assert r.status_code == 200, (case["id"], r.text)
            out.append(r.json())
        return out

    with_them = reviews()
    for name, numbers in PLANTED.items():
        prefix = next(iter(store.data[name])).split("-")[0]
        for n in numbers:
            del store.data[name][f"{prefix}-{n}"]
    assert reviews() == with_them
