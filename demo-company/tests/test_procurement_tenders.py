"""Procurement group 4, Tender Clarification Log: every measure of scenarios/procurement-checks.md proved against the
service, the rule that must not fire, the documents as the model is given them, a save that is a draft and sends
nothing, and the records the cases sit on."""
from datetime import date

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/tender-clarifications/"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [(m["item"], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def test_the_rules_tc_are_listed_with_the_other_procurement_rules(client):
    rules = get(client, "/procurement/rules?prefix=TC")["items"]
    assert [r["id"] for r in rules] == ["TC-1", "TC-2", "TC-3", "TC-4", "TC-5", "TC-6"]
    assert "A question received exactly at the deadline is in time." in rules[0]["text"]


def test_each_tender_holds_six_sections_split_into_whole_sentences(client):
    r = get(client, P + "TND-9101")
    assert [s["id"] for s in r["documents"]] == ["TDS-9101-%d" % n for n in range(1, 7)]
    for s in r["documents"]:
        assert " ".join(s["sentences"]) == s["text"] and all(x.endswith(".") for x in s["sentences"])
    assert r["documents"][2]["sentences"] == ["Each order is delivered within 5 working days of the order date.",
                                              "Deliveries are made between 07:00 and 15:00 on working days."]
    assert r["deadline_written_out"] == "20 Nov 2026 at 12:00" and r["drafts_on_file"] == {"clarification_logs": 0}


def test_the_measures_of_each_tender_and_a_question_exactly_at_the_deadline_is_in_time(client):
    r = get(client, P + "TND-9101")
    assert [s for _, s in marks(r)] == ["to answer"] * 4
    assert "exactly at the clarification deadline, in time" in r["added_by_the_company"]["rule_measures"][2]["sentence"]
    assert marks(get(client, P + "TND-9102")) == [("TCQ-9102-1", "to answer"), ("TCQ-9102-2", "to answer"), ("TCQ-9102-3", "to answer")]
    late = get(client, P + "TND-9103")
    assert marks(late)[1] == ("TCQ-9103-2", "late") and "24 Nov 2026 at 12:01" in late["added_by_the_company"]["rule_measures"][1]["sentence"]
    assert late["added_by_the_company"]["questions_to_answer"] == ["TCQ-9103-1", "TCQ-9103-3"]
    outsider = get(client, P + "TND-9104")
    assert marks(outsider)[1] == ("TCQ-9104-2", "control point")
    assert "not among the bidders invited to TND-9104" in outsider["added_by_the_company"]["rule_measures"][1]["sentence"]
    assert outsider["questions"][1]["invited"] is False
    unknown = get(client, P + "TND-9105")
    assert marks(unknown)[1] == ("TCQ-9105-2", "cannot tell")
    assert "by post, the date of receipt not recorded" in unknown["added_by_the_company"]["rule_measures"][1]["sentence"]


def test_a_tender_not_held_answers_404(client):
    assert get(client, P + "TND-9199", 404)["detail"].startswith("No tender with id TND-9199.")
    assert get(client, P + "TND-9199/logs", 404)


def test_a_save_is_a_draft_kept_in_versions_and_sends_nothing(client):
    before = get(client, P + "TND-9102")
    body = {"rows": [{"question": "TCQ-9102-2: samples", "group": "-", "drafted_answer": "x", "mark": "Not in the documents"}],
            "proposal": "for the category manager, questions the documents do not answer", "summary": "s", "drafted_by": "t"}
    for n in (1, 2):
        saved = client.post(P + "TND-9102/logs", headers=H, json=body).json()
        assert saved["applied"] is True and saved["draft"]["version"] == n and "No bidder was answered" in saved["message"]
    assert [x["version"] for x in get(client, P + "TND-9102/logs")["items"]] == [1, 2]
    after = get(client, P + "TND-9102")
    assert after["questions"] == before["questions"] and after["documents"] == before["documents"]
    bad = dict(body, proposal="send the answers")
    assert client.post(P + "TND-9102/logs", headers=H, json=bad).status_code == 422


def test_the_times_move_with_the_company_date():
    later = build_all(date(2027, 8, 17))
    assert later["pc_tenders"]["TND-9101"]["clarification_deadline"] == "2027-08-07T12:00"
    assert later["pc_tender_questions"]["TCQ-9105-2"]["received_at"] is None
    assert build_all(date.fromisoformat(TODAY))["pc_tender_questions"]["TCQ-9101-3"]["received_at"] == "2026-11-20T12:00"
