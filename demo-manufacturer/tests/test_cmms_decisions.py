"""The changes named staff make in the CMMS: a permit issued, a work order scheduled, a maintenance request decided. Every
case of scenarios/cmms-6-decisions.md, what each refuses, what each writes, and that the cases stand on any date."""
import copy
from datetime import date, timedelta

import pytest

from conftest import H, TODAY, client_on

DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-05-31", "2027-10-30", "2028-01-01",
         "2028-02-29", "2028-04-02", "2028-08-31", "2028-11-26", "2028-12-31"]
READY = "for the maintenance planner, ready to schedule"
BOTH = ["electrical isolation", "work at height"]


class Desk:
    """The CMMS on one date, asked the way its staff ask it. Days are counted from the company date."""

    def __init__(self, client, today=TODAY):
        self.client, self.today = client, date.fromisoformat(today)
        self.store = client.app.state.ctx.store

    def day(self, n):
        return (self.today + timedelta(days=n)).isoformat()

    def get(self, path):
        r = self.client.get(f"/cmms{path}", headers=H)
        assert r.status_code == 200, r.text
        return r.json()

    def worked(self, path):
        return self.get(f"{path}/check")["added_by_the_company"]

    def save(self, path, proposal=None):
        """Save the draft an agent would: the job pack of a work order or the review of a request."""
        body = {"rows": [{"point": "asset", "what_the_records_show": "As recorded.", "mark": "recorded"}],
                "proposal": proposal or self.worked(path)["proposal_the_rules_give"]}
        kind = "job-packs" if path.startswith("/work-orders") else "request-reviews"
        r = self.client.post(f"/cmms{path}/{kind}", headers=H, json=body)
        assert r.status_code == 200, r.text

    def send(self, path, body, status=200):
        """Send a change. A refusal says that nothing was changed and leaves the data exactly as it was."""
        before = copy.deepcopy((self.store.data, self.store.counters))
        r = self.client.post(f"/cmms{path}", headers=H, json=body)
        assert r.status_code == status, r.text
        if status == 200:
            assert r.json()["applied"] is True and r.json()["kind"] == "change"
            return r.json()
        assert (self.store.data, self.store.counters) == before
        assert r.json()["applied"] is False and "Nothing was changed." in r.json()["detail"]
        return r.json()["detail"]

    def issue(self, pid, first, last, status=200, by="EMP-411"):
        return self.send(f"/permits/{pid}/issue", {"issued_by": by, "valid_from": self.day(first), "valid_to": self.day(last)}, status)

    def schedule(self, wid, day, status=200, **more):
        return self.send(f"/work-orders/{wid}/schedule", {"planned_day": self.day(day), "technician": "EMP-410",
                                                          "scheduled_by": "EMP-409", "draft_version": 1, **more}, status)

    def accept(self, rid, status=200, **more):
        return self.send(f"/requests/{rid}/decision", {
            "decision": "accept", "decided_by": "EMP-409", "draft_version": 1, "priority": 1, "planned_day": self.day(2),
            "failure_code": "BRAKE-WEAR", "hazards": BOTH, **more}, status)

    def decline(self, rid, status=200, **more):
        return self.send(f"/requests/{rid}/decision", {"decision": "decline", "decided_by": "EMP-409", "draft_version": 1,
                                                       "reason": "The same fault is in hand.", **more}, status)


@pytest.fixture()
def desk(client):
    return Desk(client)


def changed(desk):
    return desk.client.get("/admin/changes", headers=H).json()["record_sets"]


# ------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("today", [TODAY] + DATES)
def test_the_planted_cases_stand_on_any_date(today):
    with client_on(today) as client:
        desk = Desk(client, today)
        for wid in ("MWO-5101", "MWO-5102", "MWO-5103", "MWO-5104", "MWO-5105", "MWO-5111"):
            desk.save(f"/work-orders/{wid}")
        for rid in ("MNR-5401", "MNR-5402", "MNR-5403", "MNR-5404", "MNR-5405", "MNR-5406", "MNR-5411"):
            desk.save(f"/requests/{rid}")
        # permits
        assert "EMP-409 Brigid Folau is maintenance planner" in desk.issue("PTW-5304", 0, 3, 409, by="EMP-409")
        assert "does not hold" in desk.issue("PTW-5304", 0, 2, 409)
        assert "already issued, by EMP-411" in desk.issue("PTW-5301", 0, 3, 409)
        assert "MWO-5111, which is closed" in desk.issue("PTW-5307", 0, 3, 409)
        assert "PTW-5304 is requested, not issued" in desk.schedule("MWO-5103", 3, 409)
        desk.issue("PTW-5304", 0, 3)
        assert desk.worked("/work-orders/MWO-5103")["proposal_the_rules_give"] == READY
        # work orders
        assert "Save the job pack again first (DR-3)" in desk.schedule("MWO-5103", 3, 409)
        desk.save("/work-orders/MWO-5103")
        desk.schedule("MWO-5103", 3, draft_version=2)
        assert "PTW-5301 runs to" in desk.schedule("MWO-5101", 4, 409)
        assert "does not hold the maintenance skill" in desk.schedule("MWO-5101", 3, 409, technician="EMP-420")
        desk.schedule("MWO-5101", 3)
        assert "short by 1" in desk.schedule("MWO-5102", 2, 409)
        assert "repeat_failure_note is empty" in desk.schedule("MWO-5104", 1, 409, repeat_failure_note=" \u00a0")
        assert "PTW-5305 runs to" in desk.schedule("MWO-5104", 2, 409, repeat_failure_note="Supply cable to be checked.")
        desk.schedule("MWO-5104", 1, repeat_failure_note="Supply cable to be checked.")
        assert "no isolation point for AST-5007" in desk.schedule("MWO-5105", 4, 409)
        assert "MWO-5111 is closed" in desk.schedule("MWO-5111", 1, 409)
        # requests
        assert "MX-5 gives MNR-5406 priority 1, and priority 2 is given" in desk.accept("MNR-5406", 409, priority=2)
        assert desk.accept("MNR-5406")["decision"]["work_order_id"] == "MWO-5201"
        desk.accept("MNR-5401", priority=2, failure_code="SENSOR-FAULT")
        assert "open work order MWO-5104" in desk.accept("MNR-5402", 409, priority=2)
        assert "No production impact is recorded" in desk.accept("MNR-5404", 409)
        assert "names no asset" in desk.accept("MNR-5405", 409)
        desk.decline("MNR-5402", duplicate_of="MWO-5104")
        desk.decline("MNR-5403", duplicate_of="MNR-5411")
        assert "Save the request review again first (DR-3)" in desk.accept("MNR-5411", 409, priority=3)
        desk.save("/requests/MNR-5411")
        desk.accept("MNR-5411", draft_version=2, priority=3, failure_code="BRG-NOISE", hazards=[])


# ------------------------------------------------------------ permits

def test_an_issued_permit_is_read_by_the_job_pack_and_changes_nothing_else(desk):
    answer = desk.issue("PTW-5304", 0, 3)
    assert answer["permit_id"] == "PTW-5304" and answer["permit"] == {
        "id": "PTW-5304", "work_order_id": "MWO-5103", "kind": "hot work permit", "status": "issued", "issued_by": "EMP-411",
        "valid_from": TODAY, "valid_to": "2026-12-03", "issued_on": TODAY}
    found = changed(desk)
    assert list(found) == ["cmms_permits"] and list(found["cmms_permits"]["changed"]) == ["PTW-5304"]
    assert desk.worked("/work-orders/MWO-5103")["standing_by_row"]["permit hot work permit"] == "issued"
    assert "already issued, by EMP-411 Petra Galloway" in desk.issue("PTW-5304", 0, 5, 409)


def test_the_validity_holds_the_planned_day_at_both_ends(desk):
    assert "does not hold" in desk.issue("PTW-5304", 4, 9, 409)
    assert "before it begins" in desk.issue("PTW-5304", 4, 3, 409)
    assert "before the company date" in desk.issue("PTW-5304", -1, 3, 409)
    desk.issue("PTW-5304", 3, 3)


def test_a_permit_that_begins_after_the_day_does_not_hold_it(desk):
    desk.issue("PTW-5304", 3, 5)
    desk.save("/work-orders/MWO-5103")
    assert "PTW-5304 begins on 3 Dec 2026, after the planned day 2 Dec 2026 (DR-10)" in desk.schedule("MWO-5103", 2, 409)


def test_a_permit_needs_an_open_work_order_with_a_planned_day(desk):
    desk.store.data["cmms_work_orders"]["MWO-5103"]["planned_day"] = None
    assert "has no planned day" in desk.issue("PTW-5304", 0, 3, 409)
    desk.store.data["cmms_permits"]["PTW-5304"]["work_order_id"] = "MWO-5199"
    assert "MWO-5199, which is not held" in desk.issue("PTW-5304", 0, 3, 409)


def test_the_permits_are_listed(desk):
    held = desk.get("/permits")
    assert [p["id"] for p in held["items"]] == [f"PTW-{n}" for n in range(5301, 5308)]
    assert held["sentence"] == "7 permits to work, 2 requested and not issued."


# ------------------------------------------------------------ the schedule

def test_a_scheduled_order_stays_open_and_shows_who_does_it(desk):
    desk.save("/work-orders/MWO-5101")
    before = changed(desk)
    answer = desk.schedule("MWO-5101", 0, scheduled_by=" emp-409 ", technician="emp-410")
    assert answer["work_order"]["planned_day"] == TODAY and "pack_drafts" not in answer["work_order"]
    held = desk.get("/work-orders/MWO-5101")
    assert held["status"] == "open" and held["scheduled"] == {"technician": "EMP-410", "repeat_failure_note": "",
                                                              "by": "EMP-409", "on": TODAY}
    pack = desk.worked("/work-orders/MWO-5101")
    assert "scheduled, technician EMP-410 Anders Kell." in pack["headline"]
    assert pack["decides"] == ("The job is scheduled for 30 Nov 2026, technician EMP-410 Anders Kell, by EMP-409 Brigid Folau "
                               "on 30 Nov 2026.")
    assert desk.worked("/work-orders/MWO-5104")["decides"] == (
        "The maintenance planner EMP-409 Brigid Folau decides when the job is scheduled and who does it.")
    assert list(before) == list(changed(desk)) == ["cmms_work_orders"]
    assert changed(desk)["cmms_work_orders"]["changed"] == {"MWO-5101": ["pack_drafts", "planned_day", "scheduled"]}
    assert "A schedule is already recorded on MWO-5101, by EMP-409 Brigid Folau on 30 Nov 2026 (DR-2)" in desk.schedule(
        "MWO-5101", 1, 409)


def test_what_a_schedule_refuses(desk):
    assert "no job pack with version 1, none saved" in desk.schedule("MWO-5101", 1, 409)
    desk.save("/work-orders/MWO-5101")
    assert "with version 2, 1 version saved" in desk.schedule("MWO-5101", 1, 409, draft_version=2)
    assert "before the company date" in desk.schedule("MWO-5101", -1, 409)
    assert "The ERP holds no person with id EMP-999" in desk.schedule("MWO-5101", 1, 409, technician="EMP-999")
    assert "The ERP holds no person with id EMP-999 (DR-1)" in desk.schedule("MWO-5101", 1, 409, scheduled_by="EMP-999")
    assert "belongs to the maintenance planner (DR-1)" in desk.schedule("MWO-5101", 1, 409, scheduled_by="EMP-410")
    desk.schedule("MWO-5101", 1, 422, technician="\u00a0")
    desk.save("/work-orders/MWO-5104", READY)  # a job pack that leaves the repeat failure out
    assert "ready, with a repeat failure to look at" in desk.schedule("MWO-5104", 1, 409, repeat_failure_note="Seen.")


# ------------------------------------------------------------ the decision on a request

def test_an_accepted_request_raises_its_work_order_and_its_permits(desk):
    desk.save("/requests/MNR-5406")
    answer = desk.accept("MNR-5406", priority="priority 1", hazards=["Work at height", "electrical isolation", "work at height"],
                         parts=[{"spare_id": "spr-5206", "quantity": 3}])
    assert answer["decision"] == {"decision": "accept", "priority": 1, "work_order_id": "MWO-5201",
                                  "permit_ids": ["PTW-5311", "PTW-5312"], "by": "EMP-409", "on": TODAY}
    w = desk.get("/work-orders/MWO-5201")
    assert w["asset_id"] == "AST-5011" and w["request_id"] == "MNR-5406" and w["priority"] == 1 and w["status"] == "open"
    assert w["title"] == "Hoist brake slips under load" and w["parts"] == [{"spare_id": "SPR-5206", "quantity": 3}]
    assert [(p["kind"], p["status"], p["issued_by"]) for p in answer["permits"]] == [
        ("work at height permit", "requested", None), ("isolation permit", "requested", None)]
    marks = desk.worked("/work-orders/MWO-5201")["standing_by_row"]
    assert marks["part SPR-5206"] == "in stock" and marks["permit isolation permit"] == "not issued"
    review = desk.worked("/requests/MNR-5406")  # its own work order is no duplicate of it and not its history
    assert review["standing_by_row"]["duplicates"] == "no duplicate" and "accepted, as work order MWO-5201." in review["headline"]
    assert set(changed(desk)) == {"cmms_permits", "cmms_requests", "cmms_work_orders"}
    assert "A decision is already recorded on MNR-5406" in desk.accept("MNR-5406", 409)
    assert "A decision is already recorded on MNR-5406" in desk.decline("MNR-5406", 409)
    assert desk.get("/work-orders")["count"] == 9


def test_what_an_acceptance_refuses(desk):
    desk.save("/requests/MNR-5406")
    for more, words in [
        ({"priority": None}, "no priority is given"), ({"planned_day": None}, "needs planned_day"), ({"planned_day": " "}, "needs planned_day"),
        ({"failure_code": "\u00a0"}, "needs failure_code"), ({"hazards": None}, "needs hazards (an empty list says there is none)"),
        ({"planned_day": desk.day(-1)}, "before the company date"), ({"failure_code": "WORN"}, "WORN is not on the failure code list"),
        ({"parts": [{"spare_id": "SPR-5299", "quantity": 1}]}, "no spare part with id SPR-5299"),
        ({"parts": [{"spare_id": "SPR-5205", "quantity": 2}, {"spare_id": "spr-5205", "quantity": 1}]}, "SPR-5205 is listed twice"),
        ({"reason": "Not needed."}, "reason belongs to decline"), ({"duplicate_of": "MWO-5104"}, "duplicate_of belongs to decline"),
        ({"decided_by": "EMP-410"}, "belongs to the maintenance planner (DR-1)"), ({"draft_version": 2}, "with version 2, 1 version saved"),
    ]:
        assert words in desk.accept("MNR-5406", 409, **more), more
    desk.save("/requests/MNR-5402", "for the maintenance planner, ready to accept at the proposed priority")
    assert "check the possible duplicate first" in desk.accept("MNR-5402", 409, priority=2)
    desk.accept("MNR-5406", planned_day=TODAY)  # the company date itself is allowed


def test_a_decline_gives_its_reason_and_names_only_what_the_review_names(desk):
    desk.save("/requests/MNR-5402")
    for blank in ("", " ", "\t", "\u00a0"):
        assert "reason MNR-5402 is declined is not given" in desk.decline("MNR-5402", 409, reason=blank)
    assert "The review names MWO-5104" in desk.decline("MNR-5402", 409, duplicate_of="MWO-5101")
    assert "priority belongs to accept" in desk.decline("MNR-5402", 409, priority=2)
    answer = desk.decline("MNR-5402", duplicate_of=" mwo-5104 ")
    assert answer["decision"] == {"decision": "decline", "reason": "The same fault is in hand.", "duplicate_of": "MWO-5104",
                                  "by": "EMP-409", "on": TODAY}
    assert list(changed(desk)) == ["cmms_requests"] and desk.get("/requests/MNR-5402")["status"] == "declined"
    desk.save("/requests/MNR-5405")
    desk.decline("MNR-5405", 409, duplicate_of="MWO-5101")  # with no asset the review names no duplicate
    desk.decline("MNR-5405")


def test_the_review_of_a_decided_request_gives_the_decision(desk):
    still_open = "The maintenance planner EMP-409 Brigid Folau accepts or declines the request and sets its priority."
    for rid in ("MNR-5406", "MNR-5401", "MNR-5402"):
        assert desk.worked(f"/requests/{rid}")["decides"] == still_open
        desk.save(f"/requests/{rid}")
    desk.accept("MNR-5406")
    desk.decline("MNR-5401")
    desk.decline("MNR-5402", duplicate_of="MWO-5104")
    by = "by EMP-409 Brigid Folau on 30 Nov 2026."
    assert [desk.worked(f"/requests/{rid}")["decides"] for rid in ("MNR-5406", "MNR-5401", "MNR-5402", "MNR-5403")] == [
        f"The request is accepted at priority 1, {by}", f"The request is declined, {by}", f"The request is declined, {by}",
        still_open]


def test_of_two_requests_that_are_duplicates_one_stays(desk):
    for rid in ("MNR-5403", "MNR-5411"):
        desk.save(f"/requests/{rid}")
    desk.decline("MNR-5403", duplicate_of="MNR-5411")
    desk.save("/requests/MNR-5411")
    assert "MNR-5403 is not a possible duplicate" in desk.decline("MNR-5411", 409, draft_version=2, duplicate_of="MNR-5403")


# ------------------------------------------------------------ from request to schedule, and the arrival

def test_from_a_request_to_a_scheduled_job(desk):
    desk.save("/requests/MNR-5406")
    desk.accept("MNR-5406")
    desk.issue("PTW-5311", 0, 2)
    desk.save("/work-orders/MWO-5201")
    assert "PTW-5312 is requested, not issued" in desk.schedule("MWO-5201", 2, 409)
    desk.issue("PTW-5312", 0, 4)
    desk.save("/work-orders/MWO-5201")
    assert "PTW-5311 runs to" in desk.schedule("MWO-5201", 3, 409, draft_version=2)
    desk.schedule("MWO-5201", 2, draft_version=2)


def arrives(desk, kind):
    r = desk.client.post(f"/admin/simulate/{kind}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def test_a_permit_arrives_for_the_work_order_that_lacks_one(desk):
    arrives(desk, "maintenance-work-order-raised")
    made = arrives(desk, "permit-requested")
    assert made["item_id"] == "PTW-5370" and "for maintenance work order MWO-5170" in made["message"]
    desk.issue("PTW-5370", 0, 2)
    desk.save("/work-orders/MWO-5170")
    desk.schedule("MWO-5170", 2)


def test_a_permit_with_no_order_to_wait_for_arrives_with_one(desk):
    made = arrives(desk, "permit-requested")
    assert made["message"].startswith("Maintenance work order MWO-5170 is raised") and made["item_id"] == "PTW-5370"
    assert arrives(desk, "maintenance-work-order-raised")["item_id"] == "MWO-5171"


def test_no_arrival_writes_over_a_work_order_a_change_raised(desk):
    desk.save("/requests/MNR-5406")
    desk.accept("MNR-5406")
    ids = [arrives(desk, "maintenance-work-order-raised")["item_id"] for _ in range(32)]
    assert len(set(ids)) == 32 and not {"MWO-5199", "MWO-5201"} & set(ids)
    assert desk.get("/work-orders/MWO-5201")["request_id"] == "MNR-5406"


# ------------------------------------------------------------ odd input

def test_odd_input_is_refused_and_never_an_error(desk):
    desk.save("/work-orders/MWO-5101")
    desk.save("/requests/MNR-5406")
    days = {"issued_by": "EMP-411", "valid_from": TODAY, "valid_to": "2026-12-03"}
    for odd in ("2026-02-30", "2026-12-03T10:00", "2026-12-03T10:00:00Z", "", None, 20261203, "9999-12-31", [], {}):
        for path, body in (("/permits/PTW-5304/issue", {**days, "valid_to": odd}),
                           ("/work-orders/MWO-5101/schedule", {"planned_day": odd, "technician": "EMP-410", "scheduled_by": "EMP-409",
                                                               "draft_version": 1})):
            assert desk.client.post(f"/cmms{path}", headers=H, json=body).status_code == 422, (path, odd)
    for more in ({"priority": 0}, {"priority": 4}, {"priority": True}, {"priority": "high"}, {"priority": 10 ** 30}, {"hazards": "hot work"},
                 {"hazards": ["noise"]}, {"hazards": [None]}, {"parts": [{}]}, {"parts": "SPR-5201"}, {"decision": "maybe"},
                 {"parts": [{"spare_id": "SPR-5201", "quantity": 0}]}, {"parts": [{"spare_id": "SPR-5201", "quantity": 10 ** 30}]},
                 {"parts": [{"spare_id": "SPR-5201", "quantity": True}]}, {"parts": [{"spare_id": " ", "quantity": 1}]},
                 {"failure_code": "X" * 5000}, {"planned_day": "2027-02-29"}, {"colour": "red"}):
        r = desk.client.post("/cmms/requests/MNR-5406/decision", headers=H, json={
            "decision": "accept", "decided_by": "EMP-409", "draft_version": 1, "priority": 1, "planned_day": TODAY,
            "failure_code": "BRAKE-WEAR", "hazards": [], **more})
        assert r.status_code == 422, (more, r.text)
    assert "No permit to work with id PTW-5399" in desk.issue("PTW-5399", 0, 3, 404)
    assert "MWO-5199" in desk.schedule("MWO-5199", 1, 404) and "MNR-5499" in desk.accept("MNR-5499", 404)
    assert set(changed(desk)) == {"cmms_work_orders", "cmms_requests"}  # the two drafts and nothing else
