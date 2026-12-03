"""The MES: every right answer of scenarios/mes*.md proved against the service, the refusals, the limits and the arrivals."""
from conftest import H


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
