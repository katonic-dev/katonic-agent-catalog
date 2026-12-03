"""Procurement group 4, Maverick Buyer Report: every right answer of scenarios/procurement-checks.md proved against the
service, the rule that must not fire, the months it refuses, a save that is a draft and changes nothing, and the spend
lines added beside the contracts desk's."""
from datetime import date

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/maverick-report"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [m["standing"] for m in read["added_by_the_company"]["rule_measures"]]


def test_the_rules_mv_are_listed_with_the_other_procurement_rules(client):
    assert [r["id"] for r in get(client, "/procurement/rules?prefix=MV")["items"]] == ["MV-%d" % n for n in range(1, 7)]


def test_the_lines_added_sit_in_june_july_and_august_and_leave_september_and_october_as_they_were():
    d = build_all(date.fromisoformat(TODAY))
    added = [x for x in d["pc_spend_lines"].values() if x["id"] >= "SPL-8851"]
    assert len(added) == 15 and {x["date"][:7] for x in added} == {"2026-06", "2026-07", "2026-08"}
    assert len([x for x in d["pc_spend_lines"].values() if x["date"][:7] == "2026-10"]) == 34
    assert not [x for x in d["pc_spend_lines"].values() if x["date"][:7] == "2026-09"]


def test_each_month_gives_its_marks_and_its_proposal(client):
    want = {"August 2026": (["once or twice", "within"], "for the procurement lead, no repeat buying outside the agreed routes"),
            "June 2026": (["repeat off contract", "follow up"], "for the procurement lead, repeat buying off contract to follow up"),
            "July 2026": (["repeat no contract", "follow up"], "for the procurement lead, repeat buying with no contract to source")}
    for month, (rows, proposal) in want.items():
        r = get(client, P + "?month=" + month)
        assert marks(r) == rows and r["added_by_the_company"]["proposal_the_rules_give"] == proposal, month
    october = get(client, P + "?month=October 2026")
    assert len(marks(october)) == 11 and marks(october).count("cannot tell") == 3 and marks(october)[-1] == "cannot tell"
    assert marks(october).count("repeat no contract") == 2 and marks(october).count("once or twice") == 6
    assert october["added_by_the_company"]["proposal_the_rules_give"] == "for the procurement lead, the records cannot tell"


def test_the_sentences_of_scenarios_and_two_lines_are_not_repeat(client):
    august = get(client, P + "?month=August 2026")["added_by_the_company"]["rule_measures"]
    assert "two lines and not three, not repeat buying (MV-2)" in august[0]["sentence"]
    assert august[1]["sentence"].startswith("5 spend lines outside a purchase order in August 2026, USD 10,552.00")
    june = get(client, P + "?month=June 2026")["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert "CTR-8601's Saltby Industrial Gases (VEN-508) was available" in june and "6758" not in june
    rows = get(client, P + "?month=October 2026")["added_by_the_company"]["rule_measures"]
    assert [r["item"] for r in rows[:-1]] == sorted(r["item"] for r in rows[:-1])


def test_a_month_not_ended_is_refused_and_a_month_with_no_line_says_so(client):
    assert "is checked once the month has ended" in get(client, P + "?month=November 2026", 409)["detail"]
    empty = get(client, P + "?month=May 2026")
    assert empty["added_by_the_company"]["sentence"] == "No spend line outside a purchase order is held for May 2026."


def test_a_save_is_a_draft_kept_in_versions(client):
    body = {"month": "June 2026", "rows": [{"group": "CC-115", "lines_and_route": "x", "rule": "MV-2", "mark": "repeat off contract"}],
            "proposal": "for the procurement lead, repeat buying off contract to follow up", "summary": "s", "drafted_by": "t"}
    for n in (1, 2):
        saved = client.post(P, headers=H, json=body).json()
        assert saved["applied"] is True and saved["report_id"] == "MVR-2026-06" and saved["draft"]["version"] == n
    assert [x["version"] for x in get(client, "/procurement/maverick-reports?month=June 2026")["items"]] == [1, 2]
    assert client.post(P, headers=H, json=dict(body, rows=[])).status_code == 422
