"""Receivables, Budget Variance Commentary: every right answer of the budget section of scenarios/receivables-budgets.md
proved against the service, the thresholds that must not fire, and the draft."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/receivables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/receivables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def var(client, cc, month="October 2026"):
    a = get(client, f"/budget-lines/variance?cost_centre_id={cc}&month={month}")["added_by_the_company"]
    return a, {m["item"].split()[0]: m for m in a["rule_measures"]}


def f(m, *keys):
    return tuple(m["facts"][k] for k in keys)


def test_cc_115_unexplained_variance_to_follow_up(client):
    a, r = var(client, "CC-115")
    assert a["proposal_the_rules_give"] == "for the finance business partner, unexplained variance to follow up"
    assert {k: v["standing"] for k, v in r.items()} == {
        "6100": "within threshold", "6150": "unexplained part", "6200": "within threshold", "6300": "within threshold",
        "6400": "within threshold", "6450": "explained", "Cost": "worked out"}
    assert f(r["6100"], "variance", "percent") == (2100.0, 2.5)
    assert f(r["6150"], "variance", "percent", "parts_added_up", "unexplained") == (7800.0, 65.0, 6600.0, 1200.0)
    assert f(r["6300"], "variance", "percent") == (-380.0, -4.0)
    assert f(r["6400"], "variance", "percent", "commented") == (3000.0, 10.0, False)  # must not fire
    assert "exactly 10.0%, not commented" in r["6400"]["sentence"]
    assert f(r["6450"], "variance", "percent", "unexplained") == (-3060.0, -17.0, 0.0)
    assert f(r["Cost"], "budget", "actual", "variance", "percent") == (193500.0, 202960.0, 9460.0, 4.9)
    assert [x["account"] for x in a["commented_lines"]] == ["6150", "6450"]


def test_cc_117_fully_explained(client):
    a, r = var(client, "CC-117")
    assert a["proposal_the_rules_give"] == "for the finance business partner, fully explained"
    assert f(r["6150"], "variance", "percent", "commented") == (2000.0, 40.0, False)  # must not fire
    assert "exactly USD 2,000.00, not commented" in r["6150"]["sentence"]
    assert r["6350"]["standing"] == "explained" and f(r["6350"], "variance", "percent") == (5240.0, 20.2)
    assert r["6400"]["standing"] == "explained" and f(r["6400"], "variance", "percent") == (3350.0, 41.9)
    assert r["6500"]["standing"] == "not checked" and f(r["6500"], "variance", "percent") == (2600.0, 11.6)
    assert f(r["Cost"], "budget", "actual", "variance", "percent") == (102500.0, 114870.0, 12370.0, 12.1)


def test_cc_109_a_stop_line_over_budget(client):
    a, r = var(client, "CC-109")
    assert a["proposal_the_rules_give"] == "for the finance business partner, a control point first"
    assert r["5000"]["standing"] == "within threshold" and f(r["5000"], "percent") == (9.0,)
    assert r["6300"]["standing"] == "unexplained part" and f(r["6300"], "unexplained", "percent") == (1320.0, 13.0)
    s = r["6400"]
    assert s["standing"] == "control point" and f(s, "variance", "percent", "unexplained") == (6600.0, 44.0, 0.0)
    assert s["facts"]["override_by_the_finance_controller"] is False
    assert "recorded by Leopold Harnett (EMP-3024) on 20 Oct 2026, and no override by the finance controller is held" in s["sentence"]
    assert f(r["Cost"], "budget", "actual", "variance", "percent") == (262204.10, 290564.10, 28360.0, 10.8)


def test_cc_123_a_revision_memo_not_entered(client):
    a, r = var(client, "CC-123")
    assert a["proposal_the_rules_give"] == "for the finance business partner, the records disagree"
    m = r["5000"]
    assert m["standing"] == "disagree" and f(m, "variance", "percent", "unexplained") == (18800.0, 47.0, 12000.0)
    assert m["facts"]["by_the_memo"] == {"budget": 52000.0, "variance": 6800.0, "percent": 13.1, "unexplained": 0.0}
    assert r["6350"]["standing"] == "within threshold" and f(r["6350"], "variance", "percent") == (-900.0, -12.0)  # must not fire
    t = r["Cost"]["facts"]
    assert (t["budget"], t["actual"], t["variance"], t["percent"]) == (152500.0, 171840.0, 19340.0, 12.7)
    assert t["by_the_memo"] == {"budget": 164500.0, "variance": 7340.0, "percent": 4.5}


def test_cc_105_an_account_with_no_budget_line(client):
    a, r = var(client, "CC-105")
    assert a["proposal_the_rules_give"] == "for the finance business partner, the rules do not cover it"
    assert r["6900"]["standing"] == "rules silent" and r["6900"]["facts"]["percent"] is None
    assert r["6400"]["standing"] == "explained" and f(r["6400"], "variance", "percent") == (2200.0, 55.0)
    assert f(r["Cost"], "budget", "actual", "variance", "percent") == (160640.0, 165270.0, 4630.0, 2.9)


def test_a_month_not_closed_and_a_line_not_held(client):
    nov = get(client, "/budget-lines/variance?cost_centre_id=CC-115&month=November 2026")
    assert nov["sentence"] == "The variance commentary for November 2026 is written once the month closes on 7 Dec 2026."
    assert "BUD-CC-199-2026-10" in get(client, "/budget-lines/variance?cost_centre_id=CC-199&month=October 2026", 404)["detail"]
    assert "BUD-CC-115-2026-09" in get(client, "/budget-lines/variance?cost_centre_id=CC-115&month=September 2026", 404)["detail"]
    assert get(client, "/budget-lines?month=October 2026")["count"] == 30
    assert get(client, "/budget-lines?month=September 2026")["count"] == 0
    for n in range(101, 131):
        if n in (105, 109, 115, 117, 123):
            continue
        a, _ = var(client, f"CC-{n}")
        assert a["proposal_the_rules_give"] == "for the finance business partner, fully explained", n


def test_a_commentary_is_a_draft(client, store):
    body = {"rows": [{"account_line": "6150 temporary staff", "budget_actual_and_variance": "+7,800.00, 65.0%",
                      "explained_and_unexplained": "USD 1,200.00 unexplained", "mark": "Unexplained part"}],
            "commentary": "6150 temporary staff is USD 7,800.00 over budget, 65.0%.",
            "proposal": "for the finance business partner, unexplained variance to follow up"}
    path = "/budget-lines/commentaries?cost_centre_id=CC-115&month=October 2026"
    assert post(client, path, body)["draft"]["version"] == 1
    assert post(client, path, body)["draft"]["version"] == 2
    assert get(client, "/budget-lines/variance?cost_centre_id=CC-115&month=October 2026")["drafts_on_file"] == {
        "variance_commentaries": 2}
    assert get(client, path)["count"] == 2
    post(client, "/budget-lines/commentaries?cost_centre_id=CC-115&month=November 2026", body, 409)
    post(client, path, {**body, "proposal": "enter the revision"}, 422)
    assert store.data["ar_budgets"]["BUD-CC-123-2026-10"]["revision_memos"][0]["entered_on_the_budget_line"] is False


def test_an_empty_month_reads_the_last_month_ended(client):
    """A clock run sends no month: the read takes the last month ended and names it."""
    for value in ("", "today", "-"):
        r = client.get("/receivables/budget-lines/variance", params={"cost_centre_id": "CC-115", "month": value}, headers=H)
        assert r.status_code == 200
        assert "October 2026" in r.json()["date_read_sentence"]
