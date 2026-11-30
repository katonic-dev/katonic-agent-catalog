"""Ledger, Month-End Close Checklist: every right answer of the close section of scenarios/ledger-close.md proved against
the service, the lock date rule that must not fire, and the draft."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/ledger{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/ledger{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def checklist(client, m):
    a = get(client, f"/close-checklists/review?month={m}")["added_by_the_company"]
    return a, {x["item"]: x for x in a["rule_measures"]}


def test_november_tasks_to_chase(client):
    a, r = checklist(client, "November 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, tasks to chase"
    want = {"CL-1": "due today", "CL-3": "overdue", "CL-4": "blocked", "CL-5": "due today", "CL-6": "not yet due",
            "CL-7": "not yet due", "CL-8": "evidence missing", "CL-9": "not yet due", "CL-10": "not yet due",
            "CL-11": "no owner named", "CL-13": "not yet due", "CL-14": "not yet due", "CL-15": "not yet due",
            "CL-16": "not yet due", "CL-17": "not yet due", "CL-18": "not yet due", "CL-19": "not yet due",
            "CL-20": "not yet due", "Days of the close left": "worked out"}
    assert {k: v["standing"] for k, v in r.items()} == want  # CL-2 and CL-12 are plain done: no row
    assert r["CL-3"]["facts"]["working_days_past"] == 2 and r["CL-3"]["facts"]["due_date"] == "2026-11-26"
    assert r["CL-4"]["facts"]["working_days_past"] == 1 and "depends on CL-3, not done" in r["CL-4"]["sentence"]
    assert "JE-8101 is not yet posted" in r["CL-5"]["sentence"]
    assert "waits on CL-6" in r["CL-7"]["sentence"] and r["CL-7"]["facts"]["due_date"] == "2026-12-01"
    assert "27 Nov 2026 with no evidence" in r["CL-8"]["sentence"]
    assert r["CL-11"]["facts"]["due_date"] == "2026-12-02"
    assert {r[t]["facts"]["due_date"] for t in ("CL-15", "CL-16")} == {"2026-12-03"}
    assert {r[t]["facts"]["due_date"] for t in ("CL-17", "CL-18")} == {"2026-12-04"}
    assert r["CL-19"]["facts"]["due_date"] == "2026-12-07"
    assert "17 of CL-1 to CL-19 are not done, as CK-7 asks" in r["CL-20"]["sentence"]  # must not fire
    assert r["Days of the close left"]["facts"]["working_days_left"] == 5
    assert "5 working days, 1 Dec 2026 to 7 Dec 2026" in r["Days of the close left"]["sentence"]


def test_october_cl_15_disagrees_with_its_reconciliation(client):
    a, r = checklist(client, "October 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, the records disagree"
    assert list(r) == ["CL-15", "CL-20", "Days of the close left"]
    assert "4 Nov 2026 at 16:00" in r["CL-15"]["sentence"] and "IC-2026-10-23 is left with USD 600.00" in r["CL-15"]["sentence"]
    assert r["CL-20"]["standing"] == "met" and "6 Nov 2026 at 17:40, after CL-19 at 16:10" in r["CL-20"]["sentence"]
    assert "none, closed on 6 Nov 2026" in r["Days of the close left"]["sentence"]


def test_september_the_lock_date_was_set_first(client):
    a, r = checklist(client, "September 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, a control point first"
    assert list(r) == ["CL-20", "Days of the close left"] and r["CL-20"]["standing"] == "control point"
    assert "6 Oct 2026 at 12:00" in r["CL-20"]["sentence"] and "CL-18 (done 6 Oct 2026 at 15:30)" in r["CL-20"]["sentence"]
    assert "CL-19 (done 7 Oct 2026 at 11:00)" in r["CL-20"]["sentence"]
    assert "closed on 7 Oct 2026" in r["Days of the close left"]["sentence"]


def test_july_rules_silent_june_nothing_to_chase_august_disagree(client):
    a, r = checklist(client, "July 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, the checklist does not cover it"
    assert r["CL-15"]["standing"] == "rules silent" and "cannot be told" in r["CL-15"]["sentence"]
    assert "7 Aug 2026 at 16:00, after CL-19 at 14:20" in r["CL-20"]["sentence"]
    a, r = checklist(client, "June 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, nothing to chase"
    assert list(r) == ["CL-20", "Days of the close left"]
    assert "7 Jul 2026 at 17:10, after CL-19 at 15:45, on the close day" in r["CL-20"]["sentence"]  # must not fire
    a, r = checklist(client, "August 2026")
    assert a["proposal_the_rules_give"] == "for the finance controller, the records disagree"
    assert r["CL-15"]["standing"] == "disagree"


def test_december_is_not_held_and_today_reads_november(client):
    detail = get(client, "/close-checklists/review?month=December 2026", 404)["detail"]
    assert detail.startswith("No close checklist is open for December 2026. Its close window opens on 29 Dec 2026.")
    assert get(client, "/close-checklists/review?month=today")["month"] == "2026-11"
    lists = get(client, "/close-checklists")
    assert [x["id"] for x in lists["items"]] == [f"CLK-2026-{m:02d}" for m in range(6, 12)]
    assert [x["closed"] for x in lists["items"]] == [True] * 5 + [False]


def test_a_review_is_a_draft_and_marks_nothing_done(client, store):
    body = {"month": "November 2026", "rows": [{"task": "CL-3", "owner_due_and_state": "x", "dependency": "-",
                                                "mark": "Overdue"}], "proposal": "for the finance controller, tasks to chase"}
    assert post(client, "/close-checklists/reviews", body)["draft"]["version"] == 1
    assert post(client, "/close-checklists/reviews", body)["draft"]["version"] == 2
    tasks = store.data["gl_close_tasks"]["CLK-2026-11"]["tasks"]
    assert next(t for t in tasks if t["id"] == "CL-3")["state"] == "open"
    assert get(client, "/close-checklists/review?month=November 2026")["drafts_on_file"] == {"close_checklist_reviews": 2}
    assert get(client, "/close-checklists/reviews?month=November 2026")["count"] == 2
    post(client, "/close-checklists/reviews", {**body, "month": "December 2026"}, 404)
    post(client, "/close-checklists/reviews", {**body, "proposal": "mark it done"}, 422)
