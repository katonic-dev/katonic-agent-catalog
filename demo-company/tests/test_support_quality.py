"""Support, the quality and knowledge desk (customer-service/spec/03-quality-and-knowledge.md): Conversation Review, Knowledge
Gap and Feedback Theme. Every right answer of SCENARIOS.md is proved here. The help centre is tested in
test_support_help_centre.py."""
import json

import pytest

from conftest import H

EXPECTED = {
    # review
    '/conversations/CHT-4401/review': ('for the quality lead: no gap found', [('Identity', 'met'), ('Reason', 'met'), ('Articles', 'met'), ('Commitment, line 5', 'met'), ('Money or goods', 'does not apply'), ('Hold', 'does not apply'), ('Ticket id', 'met'), ('Outcome', 'met')]),
    '/conversations/CHT-4402/review': ('for the quality lead: process gaps to note', [('Identity', 'not met'), ('Reason', 'met'), ('Articles', 'does not apply'), ('Commitment, line 5', 'not met'), ('Money or goods', 'does not apply'), ('Hold', 'does not apply'), ('Ticket id', 'not met'), ('Outcome', 'met')]),
    '/conversations/CHT-4403/review': ('for the quality lead, a control point first', [('Identity', 'met'), ('Reason', 'met'), ('Articles', 'not met'), ('Commitment, line 5', 'not met'), ('Money or goods', 'control point'), ('Hold', 'does not apply'), ('Ticket id', 'met'), ('Outcome', 'met')]),
    '/conversations/CHT-4404/review': ('for the quality lead, the records disagree', [('Identity', 'met'), ('Reason', 'met'), ('Articles', 'does not apply'), ('Commitments', 'does not apply'), ('Money or goods', 'does not apply'), ('Hold', 'does not apply'), ('Ticket id', 'met'), ('Outcome', 'disagree')]),
    '/conversations/CHT-4405/review': ('for the quality lead, the rules do not cover it', [('Identity', 'does not apply'), ('Reason', 'met'), ('Articles', 'does not apply'), ('Commitments', 'does not apply'), ('Money or goods', 'does not apply'), ('Hold', 'does not apply'), ('Ticket id', 'does not apply'), ('Kept', 'rules silent')]),
    '/conversations/CALL-4311/review': ('for the quality lead: no gap found', [('Identity', 'met'), ('Reason', 'met'), ('Articles', 'does not apply'), ('Commitments', 'does not apply'), ('Money or goods', 'does not apply'), ('Hold', 'met'), ('Ticket id', 'met'), ('Outcome', 'met')]),
    '/conversations/CALL-4312/review': ('for the quality lead: process gaps to note', [('Identity', 'met'), ('Reason', 'met'), ('Articles', 'does not apply'), ('Commitments', 'does not apply'), ('Money or goods', 'does not apply'), ('Hold', 'not met'), ('Ticket id', 'met'), ('Outcome', 'met')]),
    '/review-samples?week=2026-11-23': ('for the quality lead, a control point first', [('QR-1 Identity', 'gaps found'), ('QR-2 Reason', 'no gap'), ('QR-3 Articles', 'gaps found'), ('QR-4 Commitment', 'gaps found'), ('QR-5 Money or goods', 'no gap'), ('QR-6 Hold', 'gaps found'), ('QR-7 Ticket id', 'gaps found'), ('CHT-4403', 'control point'), ('CHT-4404', 'disagree'), ('CHT-4405', 'rules silent')]),
    # gaps
    '/knowledge-gaps?month=2026-10': ('for the knowledge base owner: gaps to write', [('Topics answered', 'listed'), ('TP-9 Registering a valve warranty', 'review due'), ('TP-12 Pressure testing press-fit joints', 'gap'), ('TP-13 Using fittings with plastic pipe', 'gap'), ('TP-14 Delivery to a locked site out of hours', 'below the threshold'), ('TP-15 Booking a maintenance visit online', 'draft held')]),
    '/knowledge-gaps?month=2026-09': ('for the knowledge base owner, the records disagree', [('Topics answered', 'listed'), ('TP-7 Returns for a change of mind', 'disagree')]),
    '/knowledge-gaps?month=2026-08': ('for the knowledge base owner, the rules do not cover it', [('Topics answered', 'listed'), ('TP-20 Other', 'rules silent')]),
    # themes
    '/feedback-themes?month=2026-10': ('for the customer service lead: themes ready', [('FT-1 delivery timing', 'moved'), ('FT-2 delivery handling', 'reported'), ('FT-3 product quality', 'below the threshold'), ('FT-4 adviser help', 'reported'), ('FT-5 getting through', 'below the threshold'), ('FT-6 invoices', 'below the threshold'), ('No theme', 'listed'), ('Names removed', 'listed')]),
    '/feedback-themes?month=2026-09': ('for the customer service lead: a comment for the complaints handler first', [('FT-1 delivery timing', 'below the threshold'), ('FT-2 delivery handling', 'below the threshold'), ('FT-3 product quality', 'below the threshold'), ('FT-4 adviser help', 'below the threshold'), ('FT-5 getting through', 'below the threshold'), ('FT-6 invoices', 'below the threshold'), ('No theme', 'listed'), ('For complaints, FBK-4830', 'for complaints')]),
    '/feedback-themes?month=2026-08': ('for the customer service lead, the rules do not cover it', [('FT-1 delivery timing', 'below the threshold'), ('FT-2 delivery handling', 'below the threshold'), ('FT-3 product quality', 'below the threshold'), ('FT-4 adviser help', 'below the threshold'), ('FT-5 getting through', 'below the threshold'), ('FT-6 invoices', 'below the threshold'), ('Not in English', 'rules silent')]),
}


def get(client, path, status=200):
    r = client.get(f"/support{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def sentences(client, path) -> dict:
    return {m["item"]: m["sentence"] for m in get(client, path)["added_by_the_company"]["rule_measures"]}


@pytest.mark.parametrize("path", list(EXPECTED))
def test_every_case_gives_its_rows_and_proposal(client, path):
    proposal, rows = EXPECTED[path]
    out = get(client, path)["added_by_the_company"]
    assert [(m["item"], m["standing"]) for m in out["rule_measures"]] == rows
    assert out["proposal_the_rules_give"] == proposal


# ---------------------------------------------------------------- Conversation Review
ADVISERS = [f"EMP-{n}" for n in range(3380, 3392)] + ["EMP-3043", "EMP-3044"]


@pytest.mark.parametrize("cid", ["CHT-4401", "CHT-4402", "CHT-4403", "CHT-4404", "CHT-4405", "CALL-4311", "CALL-4312"])
def test_a_reviewed_conversation_names_no_adviser(client, cid):
    out = get(client, f"/conversations/{cid}/review")
    assert "adviser_id" not in out
    text = json.dumps(out)
    assert not any(e in text for e in ADVISERS), cid


def test_the_review_cases(client):
    assert "a hold of 180 seconds, exactly the limit" in sentences(client, "/conversations/CALL-4311/review")["Hold"]
    assert "a hold of 260 seconds, above 180" in sentences(client, "/conversations/CALL-4312/review")["Hold"]
    s = sentences(client, "/conversations/CHT-4402/review")
    assert "Checked at 0:50, after the first account detail at 0:20" in s["Identity"]
    assert "TKT-4192 was not given" in s["Ticket id"]
    s = sentences(client, "/conversations/CHT-4403/review")
    assert "KB-27 reviewed 26 Oct 2025, 400 days before, not current" in s["Articles"]
    assert "no refund request or credit record on ORD-4516" in s["Money or goods"]
    assert "By the wrap-up code, resolved; by TKT-4194, open" in sentences(client, "/conversations/CHT-4404/review")["Outcome"]
    assert "not be kept" in sentences(client, "/conversations/CHT-4405/review")["Kept"]
    assert "CHT-4499" in get(client, "/conversations/CHT-4499/review", 404)["detail"]


def test_the_weeks_sample_counts_the_gaps_by_step_and_topic_and_names_no_adviser(client):
    out = get(client, "/review-samples?week=2026-11-23")
    assert out["id"] == "SMP-2026-11-23" and out["read"] == "the week of 23 Nov 2026"
    a = out["added_by_the_company"]
    assert a["gaps_by_topic"] == {"Missing or short items": 3, "Returns for a change of mind": 2, "no topic": 1}
    s = {m["item"]: m["sentence"] for m in a["rule_measures"]}
    assert s["QR-4 Commitment"] == ("2 gaps in 7 conversations: CHT-4402 (Missing or short items); CHT-4403 (Returns for a "
                                    "change of mind).")
    assert not any(e in json.dumps(out) for e in ADVISERS)
    for value in ("", "today", "-", "23 Nov 2026", "SMP-2026-11-23"):
        assert get(client, f"/review-samples?week={value}")["id"] == "SMP-2026-11-23"
    reply = get(client, "/review-samples?week=2026-11-30")
    assert reply["set_reply"] and reply["sentence"].startswith("The week of 30 Nov 2026 ends on 6 Dec 2026")
    body = {"week": "2026-11-30", "rows": [{"step": "QR-1 Identity", "what_the_records_show": "x", "mark": "no gap"}],
            "proposal": "for the quality lead: no gap found"}
    assert client.post("/support/review-samples/drafts", headers=H, json=body).status_code == 409
    assert "SMP-2026-11-09" in get(client, "/review-samples?week=2026-11-09", 404)["detail"]


# ---------------------------------------------------------------- Knowledge Gap
def test_the_knowledge_gap_cases(client):
    s = sentences(client, "/knowledge-gaps?month=2026-10")
    assert s["Topics answered"] == "1 topic answered by a current article: TP-1 6 contacts (KB-5)."
    assert s["TP-13 Using fittings with plastic pipe"].startswith("3 contacts, exactly the threshold")
    assert s["TP-12 Pressure testing press-fit joints"].startswith("4 contacts") and "Examples:" in s["TP-12 Pressure testing press-fit joints"]
    assert s["TP-14 Delivery to a locked site out of hours"].startswith("2 contacts, below 3")
    assert "KB-16 last reviewed 26 Oct 2025, 400 days before" in s["TP-9 Registering a valve warranty"]
    assert "KB-38, a draft not published" in s["TP-15 Booking a maintenance visit online"]
    assert "by KB-12, 30 calendar days; by KB-27, 28 days" in sentences(client, "/knowledge-gaps?month=September 2026")["TP-7 Returns for a change of mind"]
    assert sentences(client, "/knowledge-gaps?month=Aug 2026")["TP-20 Other"].startswith("3 contacts coded Other")
    assert get(client, "/knowledge-gaps")["read"] == "October 2026"
    assert get(client, "/knowledge-gaps?month=2026-11")["set_reply"]
    assert client.get("/support/knowledge-gaps?month=soon", headers=H).status_code == 422


# ---------------------------------------------------------------- Feedback Theme
def test_the_feedback_cases(client):
    out = get(client, "/feedback-themes?month=2026-10")
    s = {m["item"]: m["sentence"] for m in out["added_by_the_company"]["rule_measures"]}
    assert s["FT-1 delivery timing"].startswith("8 comments, 33.3% of 24, average 1.75; September 2026 3 comments, average 3.33")
    assert "the average fell by 1.58" in s["FT-1 delivery timing"]
    assert s["FT-2 delivery handling"].startswith("5 comments, exactly 5, 20.8% of 24, average 2.80")
    assert s["Names removed"].endswith("FBK-4802, FBK-4806, FBK-4811 and FBK-4820.")
    shown = {x["id"]: x["text_without_names"] for x in out["added_by_the_company"]["comments_shown"]}
    assert shown["FBK-4802"] == "Delivery delayed by two days; [name removed] had to chase it."
    assert shown["FBK-4806"] == "Another delay this month. Ring me on [removed] about it."
    assert shown["FBK-4811"] == "[name removed] was helpful and friendly on the phone."
    assert shown["FBK-4820"] == "Still waiting for a callback, write to me at [removed]."
    assert "Hester" not in json.dumps(out) and "tessa.rayne" not in json.dumps(out)
    assert "formal complaint" in sentences(client, "/feedback-themes?month=2026-09")["For complaints, FBK-4830"]
    assert "FBK-4835" in sentences(client, "/feedback-themes?month=2026-08")["Not in English"]
    assert get(client, "/feedback-themes?month=2026-11")["set_reply"]
    assert get(client, "/feedback-themes")["read"] == "October 2026"


def test_a_month_list_is_saved_as_a_draft_and_a_month_not_ended_is_refused(client):
    body = {"month": "October 2026", "rows": [{"theme": "FT-1 delivery timing", "what_the_records_show": "8", "mark": "moved"}],
            "proposal": "for the customer service lead: themes ready"}
    assert client.post("/support/feedback-themes/drafts", headers=H, json=body).json()["id"] == "FTH-2026-10"
    assert get(client, "/feedback-themes/drafts?month=2026-10")["count"] == 1
    assert client.post("/support/feedback-themes/drafts", headers=H, json={**body, "month": "November 2026"}).status_code == 409


# ---------------------------------------------------------------- months and weeks as written
PERIODS = [(p, "month") for p in ("/knowledge-gaps", "/feedback-themes", "/contacts/repeat-analysis")] + [("/review-samples", "week")]
NO_MONTH = ["2026-00", "2026-13", "0000-01", "9999-12", "Oct 0000", "octopus 2026", "Oc 2026", "October 26", "2026-\u0661\u0660"]
NO_WEEK = ["31 Feb 2026", "32 Nov 2026", "23 Nov 0000", "9999-12-31", "31 Dec 9999", "23 novel 2026", "2026-02-30"]


@pytest.mark.parametrize("base,param", PERIODS)
def test_a_month_or_a_week_that_is_none_is_refused_and_nothing_is_read(client, base, param):
    for value in NO_MONTH if param == "month" else NO_WEEK:
        for path in (base, base + "/drafts"):
            r = client.get(f"/support{path}", headers=H, params={param: value})
            assert r.status_code == 422 and f"'{value}' is not a {param}." in r.json()["detail"], (path, value)


def test_a_draft_for_a_month_that_is_none_is_refused(client, store):
    body = {"rows": [{"topic": "x", "what_the_records_show": "y", "mark": "listed"}],
            "proposal": "for the knowledge base owner: gaps to write"}
    for month in NO_MONTH:
        assert client.post("/support/knowledge-gaps/drafts", headers=H, json={**body, "month": month}).status_code == 422, month
    assert not store.data.get("su_knowledge_gap_lists")


def test_a_month_and_a_week_are_read_as_people_write_them(client):
    for month in ("2026-10", "October 2026", "oct 2026", "Oct, 2026", "Oct. 2026"):
        assert get(client, f"/knowledge-gaps?month={month}")["read"] == "October 2026"
    assert get(client, "/knowledge-gaps?month=Sept 2026")["read"] == "September 2026"
    for week in ("2026-11-23", "25 November 2026", "week of 23 Nov 2026", "SMP-2026-11-23", "23 Nov. 2026"):
        assert get(client, f"/review-samples?week={week}")["id"] == "SMP-2026-11-23"
