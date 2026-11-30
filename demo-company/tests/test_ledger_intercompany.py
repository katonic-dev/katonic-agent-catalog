"""Ledger, Intercompany Reconciliation: every right answer of the intercompany section of scenarios/ledger-intercompany.md
proved against the service, the tolerance that must not fire, and the draft."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/ledger{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/ledger{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def month(client, m):
    a = get(client, f"/intercompany/reconciliation?month={m}")["added_by_the_company"]
    return a, [x for x in a["rule_measures"]]


def test_october_an_unexplained_difference_and_exactly_the_tolerance(client):
    a, rows = month(client, "October 2026")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, an unexplained difference"
    assert [x["standing"] for x in rows] == ["within tolerance", "agree", "unexplained"]
    p12, p13, p23 = rows
    assert p12["facts"]["difference"] == 65560.0 and p12["facts"]["unexplained"] == 100.0  # must not fire
    assert {i["kind"]: i["amount"] for i in p12["facts"]["items"]} == {"in transit": 4500000, "booked in a different month": 2046000}
    assert p12["facts"]["unexplained_cell"] == "USD 100.00, ENT-1's side higher" and "exactly the tolerance" in p12["sentence"]
    assert p13["facts"]["unexplained_cell"] == "none"
    assert p23["facts"]["difference"] == 920.0 and p23["facts"]["unexplained"] == 600.0
    assert "currency difference USD 320.00 (OSM 80,000.00 at 0.2450 on 6 Oct 2026 is USD 19,600.00; at 0.2410 on 22 Oct 2026 is USD 19,280.00)" in p23["sentence"]
    assert "USD 500.00 over the tolerance" in p23["sentence"]


def test_september_differences_explained(client):
    a, rows = month(client, "2026-09")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, differences explained"
    assert [x["standing"] for x in rows] == ["agree", "explained", "explained"]
    assert "ENT-3's side higher; booked in a different month USD 8,850.00" in rows[1]["sentence"]
    assert "USD 12,400.00 at 0.2480" not in rows[2]["sentence"] and "at 0.2480 on 8 Sep 2026 is USD 12,400.00" in rows[2]["sentence"]
    assert "currency difference USD 150.00" in rows[2]["sentence"]


def test_august_the_journal_and_the_bank_line_disagree(client):
    a, rows = month(client, "August 2026")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, the records disagree"
    p12 = rows[0]
    assert p12["standing"] == "disagree" and p12["facts"]["unexplained_cell"] == "cannot be told"
    assert p12["facts"]["unexplained_by_the_journal"] == 0.0 and p12["facts"]["unexplained_by_the_bank_line"] == 60000.0
    assert "by JE-8141, paid on 31 Aug 2026, in transit" in p12["sentence"] and "by BSL-8261, the money left on 2 Sep 2026" in p12["sentence"]
    assert [x["standing"] for x in rows[1:]] == ["agree", "agree"]


def test_july_a_disputed_charge_the_rules_are_silent(client):
    a, rows = month(client, "Jul 2026")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, the rules do not cover it"
    p13 = rows[1]
    assert p13["standing"] == "rules silent" and p13["facts"]["unexplained_cell"] == "cannot be told"
    assert p13["facts"]["left_with_the_charge_set_aside"] == 0.0 and p13["facts"]["left_with_the_charge_counted"] == 18600.0
    assert "allocation key not agreed; not booked" in p13["sentence"] and "EMP-3046" in p13["sentence"]


def test_june_agree_and_may_a_control_point(client):
    a, rows = month(client, "June 2026")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, the balances agree"
    assert [x["standing"] for x in rows] == ["agree", "agree", "agree"]
    a, rows = month(client, "May 2026")
    assert a["proposal_the_rules_give"] == "for the group reporting accountant, a control point first"
    assert [x["standing"] for x in rows] == ["agree", "unexplained", "control point", "agree"]
    assert rows[1]["facts"]["unexplained"] == 1250.0 and "USD 1,150.00 over the tolerance" in rows[1]["sentence"]
    assert rows[2]["item"] == "JE-8145, ENT-3" and "explains nothing" in rows[2]["sentence"]


def test_april_is_not_held_and_november_has_not_ended(client):
    assert get(client, "/intercompany/reconciliation?month=April 2026", 404)["detail"].startswith(
        "The intercompany records start with May 2026.")
    nov = get(client, "/intercompany/reconciliation?month=November 2026")
    assert nov["sentence"] == ("The intercompany balances for November 2026 are reconciled once the month has ended; the run "
                               "is on 3 Dec 2026.") and nov["rule_measures"] == []
    assert get(client, "/intercompany/reconciliation?month=2026-11")["month_ended"] is False
    b = get(client, "/intercompany/balances/IC-2026-10-12")
    assert b["receivable_balance_1200"] == 214350.0 and b["added_by_the_company"]["difference"] == 65560.0
    assert "IC-2026-04-12" in get(client, "/intercompany/balances/IC-2026-04-12", 404)["detail"]


def test_a_reconciliation_is_a_draft(client, store):
    body = {"month": "October 2026", "rows": [{"pair": "ENT-1 and ENT-2, IC-2026-10-12", "balances_and_items": "x",
                                               "unexplained": "USD 100.00, ENT-1's side higher", "mark": "within tolerance"}],
            "proposal": "for the group reporting accountant, an unexplained difference"}
    assert post(client, "/intercompany/reconciliations", body)["draft"]["version"] == 1
    assert post(client, "/intercompany/reconciliations", body)["draft"]["version"] == 2
    assert get(client, "/intercompany/reconciliation?month=October 2026")["drafts_on_file"] == {"intercompany_reconciliations": 2}
    assert get(client, "/intercompany/reconciliations?month=2026-10")["count"] == 2
    post(client, "/intercompany/reconciliations", {**body, "month": "November 2026"}, 409)
    post(client, "/intercompany/reconciliations", {**body, "proposal": "post a journal"}, 422)
    assert store.data["gl_intercompany"]["IC-2026-10-12"]["payable_balance_2200"] == 148790.0


def test_an_empty_month_reads_the_last_month_ended(client):
    """A clock run sends no month: the read takes the last month that has ended and names it."""
    for value in ("", "today", "-"):
        r = client.get("/ledger/intercompany/reconciliation", params={"month": value}, headers=H)
        assert r.status_code == 200
        assert "October 2026" in r.json()["date_read_sentence"]
