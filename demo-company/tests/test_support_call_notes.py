"""The support system's after-call notes for the rebuilt Call Summary: a call's transcript as recorded, the codes, the
checks of what a reader found and the draft note. The right answers are the ones kept with the seed."""
from datetime import date

import pytest

from company_demo.seed_support_intake import call_answers
from conftest import H, TODAY

P = "/support"
ANSWERS = call_answers(date.fromisoformat(TODAY))


def question(a: dict) -> dict:
    return {"records": [r[0] for r in a["records"]], "commitment_lines": [c[0] for c in a["commitments"]],
            "money_lines": [m[0] for m in a["money"]]}


def test_a_transcript_is_served_line_by_line_and_names_no_adviser(client):
    call = client.get(P + "/calls/CALL-4306/transcript", headers=H).json()
    assert [x["line"] for x in call["lines"]] == list(range(1, 14)) and call["duration_written_out"] == "11 minutes 30 seconds"
    assert "EMP-" not in str(call) and call["ticket_id"] == "TKT-4104"
    for ident in ("CALL-4399", "CHT-4401"):
        answer = client.get(P + "/calls/%s/transcript" % ident, headers=H)
        assert answer.status_code == 404 and ident in answer.json()["detail"]


def test_the_codes_are_eight_reasons_and_five_outcomes(client):
    codes = client.get(P + "/call-codes", headers=H).json()
    assert [c["id"] for c in codes["reason_codes"]] == ["RSN-%d" % n for n in range(1, 9)]
    assert [c["id"] for c in codes["outcome_codes"]] == ["OUT-%d" % n for n in range(1, 6)]


@pytest.mark.parametrize("cid", sorted(ANSWERS))
def test_the_right_answer_of_each_call_gives_the_follow_ups_the_seed_holds(client, cid):
    a = ANSWERS[cid]
    checks = client.post(P + "/calls/%s/checks" % cid, headers=H, json=question(a)).json()
    assert checks["ids_not_held"] == [] and checks["lines_not_held"] == []
    assert [bool(c["follow_up"]) for c in checks["commitments"]] == [r == "recorded" for _, r, _ in a["commitments"]]
    assert all(c["adviser_line"] for c in checks["commitments"])
    assert [m["refund_requests_held"] for m in checks["money"]] == [[] for _ in a["money"]]


def test_the_checks_read_the_records_back_and_name_the_systems_own_findings(client):
    checks = client.post(P + "/calls/CALL-4306/checks", headers=H, json=question(ANSWERS["CALL-4306"])).json()
    order = next(r for r in checks["records"] if r["id"] == "ORD-4516")
    assert order["of_the_customer"] is True and order["record"]["lines"][0]["quantity"] == 16
    assert checks["identity"]["standing"] == "identity checked first"
    assert client.post(P + "/calls/CALL-4303/checks", headers=H, json={}).json()["identity"]["standing"] == \
        "identity checked after an account detail"
    gap = client.post(P + "/calls/CALL-4305/checks", headers=H, json={}).json()
    assert gap["recording_gaps"] and gap["third_party"]["present"] is True
    differs = client.post(P + "/calls/CALL-4304/checks", headers=H, json={"records": ["ORD-4527"]}).json()
    assert differs["order_on_ticket"]["differs"] is True and "Neither is chosen" in differs["order_on_ticket"]["sentence"]
    wrong = client.post(P + "/calls/CALL-4306/checks", headers=H,
                        json={"records": ["ORD-4999"], "commitment_lines": [42], "cited_ids": ["RSN-9"]}).json()
    assert wrong["ids_not_held"] == ["ORD-4999", "RSN-9"] and wrong["lines_not_held"] == [42]


def test_a_save_is_a_draft_and_refuses_a_code_off_the_list_or_a_quote_not_in_its_line(client):
    body = {"rows": [{"mark": "reason", "finding": "Cracked valves.", "lines": "2",
                      "quote": "5 of the 16 valves are cracked and leaking at the joint", "source": "RSN-2"}],
            "proposal": "for the adviser, a control point first", "reason_code": "RSN-2", "outcome_code": "OUT-5",
            "note": "The caller reported cracked valves.", "drafted_by": "test"}
    saved = client.post(P + "/calls/CALL-4306/notes", headers=H, json=body).json()
    assert saved["applied"] is True and saved["kind"] == "draft" and "Nothing is recorded on a ticket" in saved["message"]
    listed = client.get(P + "/calls/CALL-4306/notes", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["reason_code"] == "RSN-2"
    for change, words in ((dict(reason_code="OUT-5"), "is not a reason code"), (dict(outcome_code="RSN-2"), "is not an outcome code"),
                          (dict(rows=[dict(body["rows"][0], lines="5")]), "not in the lines it cites"),
                          (dict(rows=[dict(body["rows"][0], source="ORD-4999")]), "does not hold")):
        answer = client.post(P + "/calls/CALL-4306/notes", headers=H, json=dict(body, **change))
        assert answer.status_code == 422 and words in answer.text, change
    assert client.get(P + "/calls/CALL-4306/notes", headers=H).json()["count"] == 1
    ticket = client.get(P + "/tickets/TKT-4104", headers=H).json()
    assert ticket["drafts_on_file"].get("call_note", 0) == 0
