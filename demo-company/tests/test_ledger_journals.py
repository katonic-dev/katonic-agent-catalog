"""Ledger, Journal Entry Review: every right answer of the journal section of scenarios/ledger.md proved against the
service, the limits that must not fire, the chart, the lock dates, the draft and the arrival."""
import copy
from pathlib import Path

from conftest import H

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/ledger{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/ledger{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, jid):
    a = get(client, f"/journals/{jid}/review")["added_by_the_company"]
    return a, {m["item"]: m for m in a["rule_measures"]}


def marks(client, jid):
    return [m["standing"] for m in review(client, jid)[0]["rule_measures"]]


ITEMS = ["Balance", "Preparer and approver", "Approver's limit", "Period", "Restricted accounts", "Supporting document",
         "Reversal", "Round amounts", "Working hours"]


def test_je_8101_the_schedule_on_a_day_that_is_not_a_working_day_is_not_flagged(client):
    a, r = review(client, "JE-8101")
    assert [m["item"] for m in a["rule_measures"]] == ITEMS
    assert a["proposal_the_rules_give"] == "for the finance controller, ready to post"
    assert marks(client, "JE-8101") == ["met", "met", "met", "met", "met", "met", "does not apply", "not flagged", "not flagged"]
    assert a["total_debits"] == 27318.44 and a["difference"] == 0.0
    assert "set up by Corvin Fairleigh (EMP-3153)" in r["Preparer and approver"]["sentence"]
    assert "USD 27,318.44 against Lucan Dewhirst (EMP-3011)'s AL-9 limit of USD 50,000.00" in r["Approver's limit"]["sentence"]
    assert "30 Nov 2026, after the month lock date 31 Oct 2026" in r["Period"]["sentence"]
    assert "28 Nov 2026 is not a working day" in r["Working hours"]["sentence"]  # must not fire


def test_je_8102_four_errors_and_the_lock_date_includes_its_own_date(client):
    a, r = review(client, "JE-8102")
    assert a["proposal_the_rules_give"] == "back to the preparer, corrections first"
    assert marks(client, "JE-8102") == ["error", "met", "met", "error", "met", "error", "error", "not flagged", "not flagged"]
    assert "Debits USD 4,785.50 and credits USD 4,758.50, difference USD 27.00" in r["Balance"]["sentence"]
    assert "31 Oct 2026, on the month lock date 31 Oct 2026, which includes its own date: locked" in r["Period"]["sentence"]
    assert r["Supporting document"]["sentence"] == "No supporting document is attached."
    assert "names no journal" in r["Reversal"]["sentence"] and "JE-8113" not in str(a["rule_measures"])
    assert "27 Nov 2026 at 16:05" in r["Working hours"]["sentence"]


def test_je_8103_two_control_points(client):
    a, r = review(client, "JE-8103")
    assert a["proposal_the_rules_give"] == "for the finance controller, a control point first"
    assert r["Preparer and approver"]["standing"] == "control point" and a["preparer_is_the_approver"] is True
    assert r["Restricted accounts"]["standing"] == "control point" and "Line 1 on 2000 Trade payables" in r["Restricted accounts"]["sentence"]
    assert r["Approver's limit"]["standing"] == "met" and r["Supporting document"]["standing"] == "met"
    assert r["Round amounts"]["standing"] == "not flagged" and r["Working hours"]["standing"] == "not flagged"


def test_je_8104_exactly_at_the_limit_and_the_reversal_met_two_flags(client):
    a, r = review(client, "JE-8104")
    assert a["proposal_the_rules_give"] == "for the finance controller, flags to weigh"
    assert "limit of USD 50,000.00 on 30 Nov 2026, equal to the limit: within" in r["Approver's limit"]["sentence"]  # must not fire
    assert r["Reversal"]["standing"] == "met" and "JE-8112 is held, posted" in r["Reversal"]["sentence"]  # must not fire
    assert r["Period"]["standing"] == "met" and "2 Nov 2026" in r["Period"]["sentence"]
    assert r["Round amounts"]["standing"] == "flag" and r["Round amounts"]["facts"]["lines"] == [1, 2]
    assert r["Working hours"]["standing"] == "flag" and "29 Nov 2026 at 21:14; 29 Nov 2026 is not a working day" in r["Working hours"]["sentence"]


def test_je_8105_the_document_disagrees(client):
    a, r = review(client, "JE-8105")
    assert a["proposal_the_rules_give"] == "for the finance controller, the records disagree"
    doc = r["Supporting document"]
    assert doc["standing"] == "disagree" and doc["facts"]["difference"] == 3600.0
    assert "USD 14,860.00; FF-SL-1126" in doc["sentence"] and "USD 18,460.00; USD 3,600.00 apart" in doc["sentence"]
    assert r["Round amounts"]["standing"] == "not flagged"


def test_je_8106_a_delegation_the_rules_are_silent(client):
    a, r = review(client, "JE-8106")
    assert a["proposal_the_rules_give"] == "for the finance controller, the rules do not cover it"
    lim = r["Approver's limit"]
    assert lim["rule"] == "GL-9" and lim["standing"] == "rules silent"
    assert lim["facts"]["own_limit"] == 50000.0 and lim["facts"]["delegation_figure"] == 150000.0
    assert "USD 68,640.00 below the journal's USD 118,640.00" in lim["sentence"] and "DL-1125" in lim["sentence"]
    assert "holds no delegation" in lim["sentence"]


def test_je_8199_is_not_held_and_lists_and_reads(client):
    assert "JE-8199" in get(client, "/journals/JE-8199/review", 404)["detail"]
    assert get(client, "/journals/JE-8101")["id"] == "JE-8101"
    assert get(client, "/journals/JE-8101")["drafts_on_file"] == {"journal_reviews": 0}
    assert len(get(client, "/journals?state=submitted")["items"]) == 6
    assert get(client, "/journals?state=posted")["count"] > 6
    assert get(client, "/journals?preparer_id=EMP-3153")["items"][0]["id"] == "JE-8101"
    assert [x["id"] for x in get(client, "/journals?posting_date=today&entity_id=ENT-1")["items"]] == ["JE-8101", "JE-8103", "JE-8106"]
    nothing = get(client, "/journals?entity_id=ENT-9")
    assert nothing["count"] == 0 and "holds no journal" in nothing["sentence"]
    assert review(client, "JE-8114")[0]["proposal_the_rules_give"] == "for the finance controller, ready to post"


def test_the_chart_the_lock_dates_and_only_the_last_four_digits(client):
    chart = get(client, "/accounts")
    ids = [x["id"] for x in chart["items"]]
    assert {"6100", "6150", "6200", "6350", "6500"} <= set(ids) and "1099" not in ids
    assert all("account_number" not in x for x in chart["items"])
    assert next(x for x in chart["items"] if x["id"] == "1010")["account_ending"] == "3301"
    locks = {x["id"]: x["date_written_out"] for x in get(client, "/lock-dates")["items"]}
    assert locks == {"month": "31 Oct 2026", "year": "31 Dec 2025", "tax": "30 Sep 2026"}


def test_a_review_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["gl_journals"]["JE-8101"])
    body = {"rows": [{"check": "Balance", "what_the_records_show": "USD 27,318.44 each side", "rule": "GL-1", "mark": "Met"}],
            "proposal": "Proposal: for the finance controller, ready to post."}
    assert post(client, "/journals/JE-8101/reviews", body)["draft"]["version"] == 1
    assert post(client, "/journals/JE-8101/reviews", body)["draft"]["version"] == 2
    assert {k: v for k, v in store.data["gl_journals"]["JE-8101"].items() if k != "review_drafts"} == before
    assert get(client, "/journals/JE-8101")["drafts_on_file"] == {"journal_reviews": 2}
    assert "review_drafts" not in get(client, "/journals/JE-8101/review")
    assert get(client, "/journals/JE-8101/reviews")["count"] == 2
    post(client, "/journals/JE-8101/reviews", {**body, "proposal": "post it"}, 422)
    post(client, "/journals/JE-8101/reviews", {**body, "rows": [{**body["rows"][0], "mark": "fraud"}]}, 422)
    post(client, "/journals/JE-8199/reviews", body, 404)


def test_the_arrival_makes_journals_of_the_three_templates(client, store):
    seen = []
    for _ in range(3):
        out = client.post("/admin/simulate/manual-journal", headers=H).json()
        seen.append(review(client, out["item_id"])[0]["proposal_the_rules_give"])
        assert out["item_id"].startswith("JE-81") and int(out["item_id"][3:]) >= 8170
    assert seen == ["for the finance controller, ready to post", "for the finance controller, flags to weigh",
                    "for the finance controller, a control point first"]
    client.post("/admin/reset/ledger", headers=H)
    assert "JE-8170" not in store.data["gl_journals"]


def test_reset_puts_the_ledger_back_and_leaves_another_system_alone(client, store):
    body = {"rows": [{"check": "Balance", "what_the_records_show": "x", "mark": "met"}],
            "proposal": "for the finance controller, ready to post"}
    post(client, "/journals/JE-8102/reviews", body)
    r = client.post("/payables/invoices/INV-7301/matches", headers=H, json={
        "rows": [{"line_or_check": "Line 1", "what_the_records_show": "x", "mark": "matched"}],
        "proposal": "for the accounts payable officer, matched and ready to approve"})
    client.post("/admin/reset/ledger", headers=H)
    assert "review_drafts" not in store.data["gl_journals"]["JE-8102"]
    if r.status_code == 200:
        assert store.data["ap_invoices"]["INV-7301"].get("match_drafts")


def test_every_case_is_in_the_scenarios_file():
    text = (ROOT / "scenarios" / "ledger.md").read_text(encoding="utf-8")
    assert text.startswith("## Ledger (system: ledger)")
    for case in ("JE-8101", "JE-8102", "JE-8103", "JE-8104", "JE-8105", "JE-8106", "JE-8199"):
        assert case in text, case
