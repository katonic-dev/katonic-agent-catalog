"""The change of the reporting and metrics system: decide_dashboard_retirement, on the case DTRV-305 that SCENARIOS.md
gives."""
import json

import pytest

import decided_records as R
from decided_records import get, mcp, refused, save, send, standings
from conftest import H, TODAY

LEAD, OWNER, TRIAL_OWNER = "EMP-3728", "EMP-3350", "EMP-3730"  # Avery Nancarrow, Wilhelmina Corrow, Petroc Angwin
READ, PATH = "/reporting/retirement-reviews/%s/review", "/reporting/retirement-reviews/%s/dashboards/%s/decision"
CASE = "DTRV-305"
DECIDE = "for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm"
WHY = "The campaign it tracked is over."


def retirement_list(client, review=CASE, **marks) -> int:
    return save(client, READ % review, f"/reporting/retirement-reviews/{review}/retirement-lists", DECIDE, **marks)


def says(who, decision="retire", **more) -> dict:
    return {"decided_by": who, "draft_version": 1, "decision": decision, **more}


def at(board, review=CASE) -> str:
    return PATH % (review, board)


def test_the_bi_lead_decides_and_then_the_owner_confirms(client, store):
    retirement_list(client)
    refused(client, at("DTB-9"), says(OWNER), 409, "Wilhelmina Corrow (EMP-3350) owns DTB-9 and confirms its retirement once the BI lead, "
            "Avery Nancarrow (EMP-3728), has decided on it (DT-AU-31)")
    refused(client, at("DTB-9"), says(TRIAL_OWNER), 409, "By DT-AU-31 it is held by the BI lead, Avery Nancarrow (EMP-3728)")
    status, said = send(client, at("DTB-9"), says(LEAD))
    assert status == 200 and "DTB-9 is not retired yet: its owner, Wilhelmina Corrow (EMP-3350), confirms or keeps it" in said["message"]
    review = get(client, READ % CASE)
    assert review["approvals"] == [said["decision"]] and "dashboard_decisions" not in review
    assert "retired_on" not in get(client, "/reporting/dashboards/DTB-9")
    refused(client, at("DTB-9"), says(LEAD), 409, "Avery Nancarrow (EMP-3728) already decided on DTB-9 in DTRV-305, on 30 Nov 2026: retire")
    refused(client, at("DTB-9"), says(TRIAL_OWNER), 409, "held by the dashboard owner, Wilhelmina Corrow (EMP-3350)")
    status, said = send(client, at("dtb-9"), says(OWNER, note="Nobody asks for it."))
    assert status == 200 and said["dashboard"]["retired_on"] == TODAY and "stays in the inventory; nothing is deleted" in said["message"]
    assert said["decision"] == {"item": "DTB-9", "decision": "retire", "decided_by": OWNER, "decided_on": TODAY, "as": "dashboard owner",
                                "rule_ids": ["DT-AU-31"], "draft_version": 1, "reason": None, "note": "Nobody asks for it."}
    assert get(client, READ % CASE)["dashboard_decisions"] == [said["decision"]]
    assert get(client, "/reporting/dashboards/DTB-9")["retired_on"] == TODAY
    listed = get(client, "/reporting/dashboards")["items"]
    assert len(listed) == len(store.data["rp_dashboards"]) and [b["id"] for b in listed if "retired_on" in b] == ["DTB-9"]
    for who in (LEAD, OWNER):
        refused(client, at("DTB-9"), says(who, "keep"), 409, "A decision is already recorded on DTB-9 in DTRV-305, by Wilhelmina Corrow")
    R.as_at_the_start(client, "reporting")


def test_a_dashboard_viewed_on_the_last_day_of_the_window_is_not_retired(client, store):
    retirement_list(client)
    refused(client, at("DTB-8"), says(LEAD, reason="One view is not a use."), 409, "exactly the 90 days of the window, which is within it",
            "a dashboard in use is not retired (DT-DR-1)")
    log = next(v for v in store.data["rp_view_logs"].values() if v["dashboard_id"] == "DTB-8")
    log["last_viewed_on"] = "2026-08-31"  # 91 days, one past the window
    refused(client, at("DTB-8"), says(LEAD), 409, "Version 1 marks DTB-8 in use, and the records now show unused")
    retirement_list(client)
    assert send(client, at("DTB-8"), says(LEAD, draft_version=2))[0] == 200


def test_the_bi_lead_alone_retires_a_dashboard_with_no_owner_and_gives_a_reason(client):
    retirement_list(client)
    for more in ({}, *({"reason": b} for b in R.BLANKS)):
        refused(client, at("DTB-10"), says(LEAD, **more), 409, "with no owner on file", "the BI lead gives a reason (DT-DR-2, DT-AU-31)")
    refused(client, at("DTB-10"), says(OWNER, reason=WHY), 409, "held by the BI lead")
    status, said = send(client, at("DTB-10"), says(LEAD, reason=WHY))
    assert status == 200 and said["decision"]["as"] == "BI lead" and said["dashboard"]["retired_on"] == TODAY
    refused(client, at("DTB-10"), says(LEAD, reason=WHY), 409, "already recorded")
    # its use does not matter: DTB-6 was viewed two days ago (DT-DR-2)
    retirement_list(client, "DTRV-303")
    assert send(client, at("DTB-6", "DTRV-303"), says(LEAD, reason="The league table is not wanted."))[1]["review_status"] == "decided"


def test_the_owner_keeps_what_the_bi_lead_would_retire(client):
    retirement_list(client)
    assert send(client, at("DTB-11"), says(LEAD))[0] == 200
    status, said = send(client, at("DTB-11"), says(TRIAL_OWNER, "keep", reason="The trial starts in spring."))
    assert status == 200 and said["decision"]["decision"] == "keep" and "DTB-11 is kept" in said["message"] and "retired_on" not in said["dashboard"]
    refused(client, at("DTB-11"), says(LEAD), 409, "by Petroc Angwin (EMP-3730) on 30 Nov 2026: keep")


def test_the_bi_lead_keeps_a_dashboard_alone_and_the_review_ends_with_the_last_that_needs_a_decision(client):
    retirement_list(client)
    assert send(client, at("DTB-9"), says(LEAD, "keep"))[1]["review_status"] == "open, awaiting the BI lead"
    refused(client, at("DTB-9"), says(OWNER), 409, "already recorded")
    assert send(client, at("DTB-1"), says(LEAD, "keep"))[0] == 200  # in use, and kept
    assert send(client, at("DTB-10"), says(LEAD, reason=WHY))[1]["review_status"] == "open, awaiting the BI lead"
    assert send(client, at("DTB-11"), says(LEAD))[1]["review_status"] == "open, awaiting the BI lead"
    assert send(client, at("DTB-11"), says(TRIAL_OWNER))[1]["review_status"] == "decided"  # DTB-8 is in use and needs none


def test_a_dashboard_retired_on_one_review_is_closed_on_another(client):
    for review in (CASE, "DTRV-301"):
        retirement_list(client, review)
    for who in (LEAD, OWNER):
        assert send(client, at("DTB-9"), says(who))[0] == 200
    for decision in ("retire", "keep"):
        refused(client, at("DTB-9", "DTRV-301"), says(LEAD, decision), 409, "DTB-9 Legacy customer segment report was retired on 30 Nov 2026")
    assert send(client, at("DTB-10", "DTRV-301"), says(LEAD, "keep"))[1]["review_status"] == "decided"


def test_a_review_whose_last_open_dashboard_is_retired_on_another_is_decided(client):
    for review in (CASE, "DTRV-301"):
        retirement_list(client, review)
    status, said = send(client, at("DTB-10", "DTRV-301"), says(LEAD, reason=WHY))
    assert status == 200 and said["review_status"] == "open, awaiting the BI lead" and "nothing left to decide" not in said["message"]
    assert "nothing left to decide" not in send(client, at("DTB-9"), says(LEAD))[1]["message"]  # it waits for the owner
    assert get(client, READ % "DTRV-301")["status"] == "open, awaiting the BI lead"
    status, said = send(client, at("DTB-9"), says(OWNER))
    assert status == 200 and said["review_status"] == "open, awaiting the BI lead"  # DTB-11 is still to be decided there
    assert "DTRV-301 has nothing left to decide, so its status is decided." in said["message"]
    assert get(client, READ % "DTRV-301")["status"] == "decided"
    R.as_at_the_start(client, "reporting")


def test_a_dashboard_the_bi_lead_owns_is_retired_by_one_decision(client, store):
    store.data["rp_dashboards"]["DTB-9"]["owner_id"] = LEAD
    retirement_list(client)
    status, said = send(client, at("DTB-9"), says(LEAD))
    assert status == 200 and said["dashboard"]["retired_on"] == TODAY and said["decision"]["as"] == "BI lead"
    review = get(client, READ % CASE)
    assert review["dashboard_decisions"] == [said["decision"]] and "approvals" not in review


def test_the_decision_rests_on_a_saved_list_and_the_owner_on_the_same_one(client):
    refused(client, at("DTB-9"), says(LEAD), 409, "DTRV-305 has no saved dashboard retirement list with version 1. None is saved.")
    retirement_list(client, DTB_9="in use")
    refused(client, at("DTB-9"), says(LEAD), 409, "Version 1 marks DTB-9 in use, and the records now show unused")
    retirement_list(client)
    retirement_list(client)
    assert send(client, at("DTB-9"), says(LEAD, draft_version=2))[0] == 200
    refused(client, at("DTB-9"), says(OWNER, draft_version=3), 409, "The BI lead decided on version 2 of the list, and DTB-9 is confirmed on the same version")
    assert send(client, at("DTB-9"), says(OWNER, draft_version=2))[0] == 200


def test_what_is_not_held_and_odd_input_are_refused(client):
    retirement_list(client)
    refused(client, at("DTB-2"), says(LEAD), 404, "No dashboard with id DTB-2. DTRV-305 holds no dashboard with that id.")
    refused(client, at("DTB-99"), says(LEAD), 404, "DTB-99")
    refused(client, at("DTB-9", "DTRV-999"), says(LEAD), 404, "No retirement review with id DTRV-999")
    refused(client, at("DTB-9"), says("EMP-9999"), 404, "No employee with id EMP-9999")
    R.odd_input_is_refused(client, at("DTB-9"), says(LEAD), ("reason", "note", "decision"))
    refused(client, at("DTB-9"), says(LEAD, "delete"), 422, "body.decision")
    refused(client, at("DTB-10"), says(LEAD, reason="too short"), 422, "at least 10 characters")


def test_the_change_answers_the_same_over_mcp(client):
    retirement_list(client)
    ids = {"retirement_review_id": CASE, "dashboard_id": "DTB-10"}
    bad, said = mcp(client, "reporting", "decide_dashboard_retirement", {**ids, **says(LEAD)})
    assert bad and said.startswith("HTTP 409") and "DT-DR-2" in said
    bad, said = mcp(client, "reporting", "decide_dashboard_retirement", {**ids, **says(LEAD, reason=WHY)})
    assert not bad and json.loads(said)["decision"] == get(client, READ % CASE)["dashboard_decisions"][0]


@pytest.mark.parametrize("day", R.DAYS)
def test_the_case_holds_on_every_date(day):
    with R.of_day(day) as client:
        assert standings(client, READ % CASE) == {"DTB-1": "in use", "DTB-8": "in use", "DTB-9": "unused", "DTB-10": "owner missing",
                                                  "DTB-11": "unused"}
        retirement_list(client)
        refused(client, at("DTB-9"), says(OWNER), 409, "once the BI lead")
        for who in (LEAD, OWNER):
            assert send(client, at("DTB-9"), says(who))[0] == 200
        refused(client, at("DTB-8"), says(LEAD), 409, "DT-DR-1")
        refused(client, at("DTB-10"), says(LEAD), 409, "DT-DR-2")
        assert send(client, at("DTB-10"), says(LEAD, reason=WHY))[1]["dashboard"]["retired_on"] == day
        assert send(client, at("DTB-11"), says(LEAD))[0] == 200
        assert send(client, at("DTB-11"), says(TRIAL_OWNER, "keep"))[1]["review_status"] == "decided"


def test_no_case_of_an_agent_reads_the_planted_review_or_moves_with_a_dashboard_retired(client):
    retirement_list(client)
    before = R.cases_of(client)
    for who in (LEAD, OWNER):
        assert send(client, at("DTB-9"), says(who))[0] == 200
    assert R.cases_of(client) == before
    opened = client.post("/admin/simulate/retirement-review", headers=H)
    assert opened.status_code == 200 and get(client, READ % "DTRV-901")["dashboards"] == ["DTB-1", "DTB-5", "DTB-8", "DTB-10"]
    R.the_cases_do_not_read(client, {"rp_retirement_reviews": [CASE]})
