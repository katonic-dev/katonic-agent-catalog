"""The MES: every right answer of scenarios/mes*.md proved against the service, the refusals, the limits and the arrivals."""
import pytest

from conftest import H, client_on


def get(client, path, status=200):
    r = client.get(f"/mes{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/mes{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, path):
    return get(client, path)["added_by_the_company"]


def marks(client, path):
    return {r["item"]: r["standing"] for r in worked(client, path)["check_rows"]}


# ---------------------------------------------------------------- Downtime Cause Review

def week(client, w):
    return worked(client, f"/downtime-weeks/{w}/check")


def test_each_week_and_its_proposal(client):
    assert [week(client, w)["proposal_the_rules_give"] for w in ("2026-W48", "2026-W47", "2026-W46", "2026-W45")] == [
        "for the production manager, causes above the limit to look at",
        "for the production manager, causes above the limit to look at",
        "for the production manager, no cause above the limit",
        "for the production manager, cannot tell: stoppages without a reason code"]
    assert marks(client, "/downtime-weeks/2026-W48/check") == {
        "LN-11 RC-MECH": "above limit", "LN-12 RC-MAT": "within limit", "LN-21 RC-TOOL": "within limit"}
    w = week(client, "2026-W48")
    assert w["check_rows"][0]["facts"]["minutes"] == 135 and w["minutes_in_all"] == 250
    assert w["headline"].startswith("Week 2026-W48, 23 Nov 2026 to 29 Nov 2026: 7 stoppages on 3 lines")


def test_the_limits_of_the_week_and_the_minutes(client):
    late = week(client, "2026-W48")["check_rows"][1]
    assert "STP-7105" in late["facts"]["ids"]  # started Sunday 29 Nov at 23:40, so in 2026-W48
    assert all("STP-7141" not in r["facts"]["ids"] for r in week(client, "2026-W48")["check_rows"])
    edge = next(r for r in week(client, "2026-W47")["check_rows"] if r["item"] == "LN-21 RC-ELEC")
    assert edge["facts"]["minutes"] == 120 and edge["standing"] == "above limit"
    below = week(client, "2026-W46")["check_rows"][0]
    assert below["facts"]["minutes"] == 119 and below["standing"] == "within limit"
    uncoded = week(client, "2026-W45")["check_rows"][-1]
    assert uncoded["item"] == "STP-7133" and uncoded["standing"] == "cannot tell" and uncoded["facts"]["reason_code"] is None


def test_rules_lists_and_a_week_not_held(client):
    assert [x["id"] for x in get(client, "/dt-rules")["items"]] == [f"DT-{n}" for n in range(1, 5)]
    assert get(client, "/reason-codes")["count"] == 6
    assert get(client, "/stoppages")["count"] == 17
    assert get(client, "/downtime-weeks/2026-W30/check", 404)["detail"] == (
        "No downtime week with id 2026-W30. The MES holds no downtime week with that id. Nothing else was looked up and "
        "nothing was saved.")
    assert get(client, "/downtime-weeks/2026-W49", 404)["detail"].startswith("No downtime week with id 2026-W49.")


def test_a_review_is_a_draft_that_changes_no_stoppage(client):
    before = get(client, "/stoppages")
    body = {"rows": [{"point": "STP-7133", "what_the_records_show": "No reason code.", "mark": "cannot tell"}],
            "proposal": "for the production manager, cannot tell: stoppages without a reason code"}
    saved = post(client, "/downtime-weeks/2026-W45/reviews", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert get(client, "/downtime-weeks/2026-W45")["drafts_on_file"] == {"downtime_reviews": 1}
    assert get(client, "/stoppages") == before
    post(client, "/downtime-weeks/2026-W45/reviews", {**body, "proposal": "replace the fixture"}, 422)


# ---------------------------------------------------------------- Scrap and Rework Analysis

def month(client, m):
    return worked(client, f"/scrap-months/{m}/check")


def test_each_month_and_its_proposal(client):
    assert [month(client, m)["proposal_the_rules_give"] for m in ("2026-11", "2026-10", "2026-09", "2026-08")] == [
        "for the quality manager, scrap above target to look at", "for the quality manager, every work centre within target",
        "for the quality manager, cannot tell: production counts missing",
        "for the quality manager, scrap above target to look at"]
    assert marks(client, "/scrap-months/2026-11/check") == {"WC-111": "above target", "WC-212": "within target",
                                                             "WC-221": "within target"}
    lathe = month(client, "2026-11")["check_rows"][0]
    assert lathe["facts"]["rate_percent"] == 2.5 and lathe["facts"]["produced"] == 1200 and lathe["source"] == "PCT-6401"


def test_the_limits_of_the_rate_and_the_month(client):
    edge = month(client, "2026-11")["check_rows"][2]
    assert edge["standing"] == "within target" and "exactly the target of 1.00 per cent" in edge["sentence"]
    assert month(client, "2026-10")["check_rows"][1]["standing"] == "within target"  # 2 of 400 against 0.50 per cent
    assert "SCR-6311" in month(client, "2026-10")["check_rows"][0]["facts"]["ids"]  # recorded 31 Oct
    assert "SCR-6301" in month(client, "2026-11")["check_rows"][0]["facts"]["ids"]  # recorded 1 Nov
    missing = month(client, "2026-09")["check_rows"][1]
    assert missing["standing"] == "cannot tell" and missing["facts"]["produced"] is None
    paint = month(client, "2026-08")["check_rows"][0]
    assert paint["facts"]["scrapped"] == 15 and paint["facts"]["reworked"] == 20 and paint["standing"] == "above target"


def test_scrap_lists_and_a_month_not_held(client):
    assert [x["id"] for x in get(client, "/sr-rules")["items"]] == [f"SR-{n}" for n in range(1, 5)]
    assert get(client, "/scrap-targets")["count"] == 8
    assert get(client, "/scrap-entries")["count"] == 11
    assert get(client, "/production-counts")["count"] == 8
    assert get(client, "/scrap-months/2026-01/check", 404)["detail"] == (
        "No scrap month with id 2026-01. The MES holds no scrap month with that id. Nothing else was looked up and "
        "nothing was saved.")


def test_an_analysis_is_a_draft_that_changes_no_entry(client):
    before = get(client, "/scrap-entries")
    body = {"rows": [{"point": "WC-111", "what_the_records_show": "2.50 per cent.", "mark": "above target"}],
            "proposal": "for the quality manager, scrap above target to look at"}
    saved = post(client, "/scrap-months/2026-11/analyses", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert get(client, "/scrap-months/2026-11")["drafts_on_file"] == {"scrap_analyses": 1}
    assert get(client, "/scrap-entries") == before
    post(client, "/scrap-months/2026-11/analyses", {**body, "proposal": "change the insert supplier"}, 422)


# ---------------------------------------------------------------- Batch Record Check

def batch(client, bid):
    return worked(client, f"/batch-records/{bid}/check")


def test_each_batch_record_and_its_proposal(client):
    assert [batch(client, b)["proposal_the_rules_give"] for b in ("BR-4101", "BR-4102", "BR-4103", "BR-4104", "BR-4105")] == [
        "for the quality assurance reviewer, record complete, ready for review",
        "for the quality assurance reviewer, a test outside its limits",
        "for the quality assurance reviewer, record incomplete", "for the quality assurance reviewer, record incomplete",
        "for the quality assurance reviewer, cannot tell: test results missing"]
    assert set(marks(client, "/batch-records/BR-4101/check").values()) == {"signed", "released", "within"}
    assert marks(client, "/batch-records/BR-4102/check")["test hardness"] == "outside"
    assert marks(client, "/batch-records/BR-4103/check")["step 3"] == "unsigned"


def test_the_limits_of_signatures_lots_and_results(client):
    m = marks(client, "/batch-records/BR-4104/check")
    assert m["lot LOT-7705"] == "not released" and m["lot LOT-7704"] == "released" and m["test viscosity"] == "within"
    same_day = next(r for r in batch(client, "BR-4104")["check_rows"] if r["item"] == "lot LOT-7704")
    assert "the day of the batch, which counts" in same_day["sentence"]
    assert marks(client, "/batch-records/BR-4105/check")["test viscosity"] == "cannot tell"
    assert [r["item"] for r in batch(client, "BR-4101")["check_rows"]][:5] == [f"step {n}" for n in range(1, 6)]


def test_batch_lists_and_a_record_not_held(client):
    assert [x["id"] for x in get(client, "/br-rules")["items"]] == [f"BR-{n}" for n in range(1, 5)]
    assert get(client, "/recipes")["items"][0]["revision"] == "C"
    assert get(client, "/material-lots")["count"] == 6
    assert get(client, "/batch-records/BR-4199/check", 404)["detail"] == (
        "No batch record with id BR-4199. The MES holds no batch record with that id. Nothing else was looked up and "
        "nothing was saved.")


def test_a_check_is_a_draft_that_releases_nothing(client):
    before = get(client, "/batch-records/BR-4102")
    body = {"rows": [{"point": "test hardness", "what_the_records_show": "76 Shore A.", "mark": "outside"}],
            "proposal": "for the quality assurance reviewer, a test outside its limits"}
    saved = post(client, "/batch-records/BR-4102/checks", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/batch-records/BR-4102")
    assert after["status"] == before["status"] == "closed" and after["drafts_on_file"] == {"batch_record_checks": 1}
    post(client, "/batch-records/BR-4102/checks", {**body, "proposal": "release the batch"}, 422)


def test_a_batch_record_that_arrives(client):
    made = client.post("/admin/simulate/batch-record-closed", headers=H).json()
    assert made["item_id"] == "BR-4170" and "BR-4170" in made["message"]
    assert batch(client, "BR-4170")["proposal_the_rules_give"] == (
        "for the quality assurance reviewer, record complete, ready for review")
    made = client.post("/admin/simulate/batch-record-closed", headers=H).json()
    assert made["item_id"] == "BR-4171"
    assert marks(client, "/batch-records/BR-4171/check")["step 5"] == "unsigned"


# ---------------------------------------------------------------- Production Shift Handover

def shift(client, sid):
    return worked(client, f"/shifts/{sid}/check")


def test_each_shift_and_its_proposal(client):
    assert [shift(client, s)["proposal_the_rules_give"] for s in ("SFT-3101", "SFT-3102", "SFT-3103", "SFT-3104", "SFT-3105")] == [
        "for the incoming shift supervisor, every line on plan", "for the incoming shift supervisor, lines behind plan",
        "for the incoming shift supervisor, a line stopped to pick up",
        "for the incoming shift supervisor, cannot tell: output counts missing",
        "for the incoming shift supervisor, holds to carry over"]
    assert marks(client, "/shifts/SFT-3102/check") == {"LN-11": "behind plan", "LN-12": "on plan", "LN-13": "on plan",
                                                        "HLD-3302": "on hold"}


def test_the_limits_of_plan_stoppages_and_holds(client):
    exact = shift(client, "SFT-3101")["check_rows"][1]
    assert exact["facts"]["percent"] == 95 and exact["standing"] == "on plan"
    assert "HLD-3302" not in marks(client, "/shifts/SFT-3101/check")  # released at 09:00, before the end at 14:00
    assert "HLD-3302" in marks(client, "/shifts/SFT-3105/check")  # open at the end at 06:00
    assert "HLD-3303" not in marks(client, "/shifts/SFT-3102/check")  # released at 20:00, before the end at 22:00
    assert marks(client, "/shifts/SFT-3103/check")["LN-21"] == "stopped"
    assert marks(client, "/shifts/SFT-3104/check")["LN-21"] == "cannot tell"


def test_shift_lists_a_shift_not_held_and_a_handover_that_changes_nothing(client):
    assert [x["id"] for x in get(client, "/sh-rules")["items"]] == [f"SH-{n}" for n in range(1, 5)]
    assert get(client, "/shifts")["count"] == 5 and get(client, "/holds")["count"] == 3
    assert get(client, "/shifts/SFT-3199/check", 404)["detail"].startswith("No shift with id SFT-3199.")
    before = get(client, "/holds")
    body = {"rows": [{"point": "LN-21", "what_the_records_show": "Stopped since 13:20.", "mark": "stopped"}],
            "proposal": "for the incoming shift supervisor, a line stopped to pick up"}
    assert post(client, "/shifts/SFT-3103/handovers", body)["draft"]["version"] == 1
    assert get(client, "/holds") == before
    post(client, "/shifts/SFT-3103/handovers", {**body, "proposal": "send maintenance"}, 422)


# ---------------------------------------------------------------- The same cases on other dates

@pytest.mark.parametrize("day", [f"2026-12-{n}" for n in range(21, 28)])
def test_the_four_weeks_hold_their_cases_on_every_day_of_the_week(client, day):
    held = [week(client, w) for w in ("2026-W45", "2026-W46", "2026-W47", "2026-W48")]
    with client_on(day) as c:
        there = [week(c, w) for w in c.app.state.ctx.store.data["mes_downtime_weeks"]]
        own = next(x for x in get(c, "/stoppages")["items"] if x["id"] == "STP-7141")
    assert own["started_at"] == f"{day}T01:00"
    assert [w["proposal_the_rules_give"] for w in there] == [w["proposal_the_rules_give"] for w in held]
    assert [[(r["item"], r["facts"]) for r in w["check_rows"]] for w in there] == \
        [[(r["item"], r["facts"]) for r in w["check_rows"]] for w in held]


@pytest.mark.parametrize("day", ["2027-01-01", "2026-12-15", "2026-12-31", "2027-02-28", "2027-05-31"])
def test_the_four_months_hold_their_cases_on_other_dates(client, day):
    held = [month(client, m) for m in ("2026-08", "2026-09", "2026-10", "2026-11")]
    with client_on(day) as c:
        there = [month(c, m) for m in c.app.state.ctx.store.data["mes_scrap_months"]]
        assert all(x["recorded_on"] <= day for x in get(c, "/scrap-entries")["items"])
    assert [m["proposal_the_rules_give"] for m in there] == [m["proposal_the_rules_give"] for m in held]
    assert [[(r["item"], r["facts"]) for r in m["check_rows"]] for m in there] == \
        [[(r["item"], r["facts"]) for r in m["check_rows"]] for m in held]
