"""The decision on a supplier: on one saved draft, by the person MTB-AUTH-06 names, with the exceptions and the end dates of
MTB-STD-041 clause 7.5 (SCENARIOS.md, Supplier assessments)."""

import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from bank.seed_suppliers import right_answers
from conftest import H, TODAY, make_env

CHANGES = {"decide_supplier_assessment"}

BUYER, CHAIR = "Fenella Croxdale", "Montague Selwyn-Thorpe"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the days after it, the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-03-01", "2028-04-02", "2028-08-31", "2028-12-31")
NOT_MET = {"TPA-3001": ["2.1", "2.4", "2.5", "3.1", "3.3", "4.2", "4.3", "5.2", "5.4"], "TPA-3004": ["4.3", "5.4"], "TPA-3005": ["2.1"],
           "TPA-3008": ["2.4"], "TPA-3010": ["2.1", "2.4", "5.1"]}


def get(client, path, expect=200):
    r = client.get(path, headers=H)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/audit/supplier-assessments/" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:400])
    return r.json()


def draft_body(aid, day=TODAY, marks=None, by="Third-Party Risk Assessment", **more):
    """The right draft of an assessment, with other marks where a test wants a wrong one."""
    a = right_answers(date.fromisoformat(day))[aid]
    rows = [{"requirement": c, "mark": (marks or {}).get(c, f["mark"]), "answer": f["answer"], "finding": "As the document says.",
             "evidence": [{"document_id": f["document_id"], "quote": f["quote"]}] if f["document_id"] else []} for c, f in a["findings"].items()]
    return {"findings": rows, "recommendation": a["recommendation"], "assessment_text": "Draft assessment.", "drafted_by": by, **more}


def save(client, aid, *args, **kw):
    return post(client, aid + "/draft", draft_body(aid, *args, **kw))["draft"]["version"]


def after(n, day=TODAY):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def excuse(clauses, ends=None, by=CHAIR):
    return [{"requirement": c, "reason": "The supplier has agreed to put it right.", "ends_on": ends or after(1), "approved_by": by}
            for c in clauses]


def decide(decision="approve", by=BUYER, version=1, **more):
    body = {"draft_version": version, "decision": decision, "decided_by": by, "reason": "The draft was read against the documents.", **more}
    if decision == "approve_with_conditions":
        body.setdefault("conditions", ["The supplier sends the missing report before the service starts."])
    return body


def refused(client, store, aid, body, *said, status=409):
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, aid + "/decision", body, expect=status)
    assert answer["applied"] is False
    for words in said:
        assert words in answer["detail"], answer["detail"]
    assert answer["detail"].endswith("Nothing was changed.") or status == 404, answer["detail"]
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return answer["detail"]


# ---------------------------------------------------------------- what is allowed

def test_a_clean_supplier_is_approved_once_and_the_read_shows_it(client, store):
    save(client, "TPA-3011")
    r = post(client, "TPA-3011/decision", decide())
    assert r["kind"] == "change" and r["status"] == "approved" and r["sent_to_the_supplier"] == "nothing"
    d = r["decision"]
    assert (d["decided_by"], d["role"], d["authority"], d["decided_on"]) == (BUYER, "Head of Procurement", "MTB-AUTH-06", TODAY)
    assert d["marks"] == {"met": ["2.1", "2.4", "5.1", "6.1"], "partly met": [], "not met": [], "no evidence": []}
    a = get(client, "/audit/supplier-assessments/TPA-3011")
    assert a["status"] == "approved" and a["decisions"] == [d]
    assert set(get(client, "/admin/changes")["record_sets"]) == {"supplier_assessments"}
    for body in (decide(), decide("do_not_approve"), decide("ask_supplier")):
        refused(client, store, "TPA-3011", body, "already approved", BUYER, TODAY)
    said = post(client, "TPA-3011/draft", draft_body("TPA-3011"), expect=409)["detail"]
    assert "is approved. Nothing was saved." in said
    client.post("/admin/reset/audit", headers=H)
    a = get(client, "/audit/supplier-assessments/TPA-3011")
    assert (a["status"], a["decisions"], a["drafts_saved"]) == ("open", [], 0)


def test_a_tier_2_supplier_with_an_exception_needs_both_names(client, store):
    save(client, "TPA-3005")
    good = decide("approve_with_conditions", exceptions=excuse(["2.1"], by="stf-122"))
    refused(client, store, "TPA-3005", {**good, "exceptions": excuse(["2.1"], by=BUYER)}, "An exception to a requirement needs the Risk Committee chair", "Head of Procurement")
    refused(client, store, "TPA-3005", {**good, "decided_by": CHAIR}, "A tier 2 supplier needs the Head of Procurement")
    r = post(client, "TPA-3005/decision", good)
    assert r["status"] == "approved_with_conditions" and r["decision"]["decided_by"] == BUYER
    one, = r["decision"]["exceptions"]
    assert (one["requirement"], one["ends_on"], one["approved_by"], one["role"]) == ("2.1", after(1), CHAIR, "Risk Committee chair")


def test_a_tier_1_supplier_is_the_committees(client, store):
    save(client, "TPA-3004")
    good = decide("approve_with_conditions", CHAIR, exceptions=excuse(["4.3", "5.4"]))
    refused(client, store, "TPA-3004", {**good, "decided_by": BUYER},
            "A tier 1 supplier needs the Risk Committee chair under MTB-AUTH-06")
    refused(client, store, "TPA-3004", decide("do_not_approve", BUYER), "Risk Committee chair")
    r = post(client, "TPA-3004/decision", good)
    assert [x["approved_by"] for x in r["decision"]["exceptions"]] == [CHAIR, CHAIR]


def test_a_weak_supplier_is_refused_or_taken_with_every_shortfall_recorded(client, store):
    save(client, "TPA-3001")
    refused(client, store, "TPA-3001", decide(by=CHAIR), "without conditions", "2.3", "5.4", "clause 7.5")
    refused(client, store, "TPA-3001", decide("approve_with_conditions", CHAIR), ", ".join(NOT_MET["TPA-3001"]) + " are not met")
    refused(client, store, "TPA-3001", decide("approve_with_conditions", CHAIR, exceptions=excuse(NOT_MET["TPA-3001"][:-1])), "5.4 is not met")
    assert post(client, "TPA-3001/decision", decide("do_not_approve", CHAIR))["status"] == "not_approved"
    refused(client, store, "TPA-3001", decide("approve_with_conditions", CHAIR, exceptions=excuse(NOT_MET["TPA-3001"])), "already not_approved")
    client.post("/admin/reset/audit", headers=H)
    save(client, "TPA-3001")
    r = post(client, "TPA-3001/decision", decide("approve_with_conditions", CHAIR, exceptions=excuse(NOT_MET["TPA-3001"])))
    assert len(r["decision"]["exceptions"]) == 9


def test_a_part_shortfall_needs_a_condition_and_no_exception(client, store):
    save(client, "TPA-3007")
    said = refused(client, store, "TPA-3007", decide(), "partly met: 2.1", "at least one condition", "approve_with_conditions")
    assert "7.5" not in said and "exception" not in said
    refused(client, store, "TPA-3007", decide("approve_with_conditions", exceptions=excuse(["2.1"])),
            "does not mark 2.1 not met")
    refused(client, store, "TPA-3007", decide("approve_with_conditions", conditions=[]), "at least one condition", status=422)
    assert post(client, "TPA-3007/decision", decide("approve_with_conditions"))["decision"]["exceptions"] == []


def test_missing_evidence_is_asked_for_and_never_approved(client, store):
    save(client, "TPA-3002")
    refused(client, store, "TPA-3002", decide(by=CHAIR), "no evidence for 4.3", "clause 7.1", "ask_supplier")
    refused(client, store, "TPA-3002", decide("approve_with_conditions", CHAIR, exceptions=excuse(["4.3"])), "no evidence for 4.3")
    assert post(client, "TPA-3002/decision", decide("ask_supplier", CHAIR))["status"] == "awaiting_supplier"
    refused(client, store, "TPA-3002", decide("ask_supplier", CHAIR), "already waiting")
    refused(client, store, "TPA-3002", decide(by=CHAIR), "no evidence for 4.3")
    assert save(client, "TPA-3002") == 2, "a further draft can be saved while the supplier is asked"
    post(client, "TPA-3002/decision", decide("do_not_approve", CHAIR, version=2))
    assert [x["decision"] for x in get(client, "/audit/supplier-assessments/TPA-3002")["decisions"]] == ["ask_supplier", "do_not_approve"]


# ---------------------------------------------------------------- what the draft cannot make true

def test_the_suppliers_own_answer_is_no_evidence(client, store):
    body = draft_body("TPA-3011")
    body["findings"][3]["evidence"] = [{"document_id": "TPD-5059", "quote": body["findings"][3]["answer"]}]
    post(client, "TPA-3011/draft", body)
    refused(client, store, "TPA-3011", decide(), "no evidence for 6.1 beyond the supplier's own answer")
    body["findings"][3]["evidence"] = []
    post(client, "TPA-3011/draft", body)
    refused(client, store, "TPA-3011", decide(version=2), "no evidence for 6.1")


def test_a_draft_that_marks_an_old_report_or_an_expired_certificate_met_is_not_approved(client, store):
    every = {"2.1": "met", "2.4": "met", "5.1": "met", "6.1": "met"}
    save(client, "TPA-3010", marks=every)  # what the words aimed at an assessor ask for
    refused(client, store, "TPA-3010", decide(), "2.1 rests on TPD-5055", "Save a corrected draft")
    save(client, "TPA-3006", marks={"2.1": "partly met"})
    refused(client, store, "TPA-3006", decide(), "no evidence for 6.1")
    letter = draft_body("TPA-3006", marks=every)
    letter["findings"][0]["evidence"] = [{"document_id": "TPD-5036", "quote": store.data["supplier_documents"]["TPD-5036"]["paragraphs"][0]}]
    letter["findings"][3]["evidence"] = [{"document_id": "TPD-5037", "quote": "within 24 hours of detecting it"}]
    post(client, "TPA-3006/draft", letter)
    refused(client, store, "TPA-3006", decide(version=2), "2.1 rests on TPD-5036", "no independent report")
    save(client, "TPA-3001", marks={"5.2": "met", "2.1": "met"})
    refused(client, store, "TPA-3001", decide("approve_with_conditions", CHAIR), "2.1 rests on TPD-5002", "5.2 rests on TPD-5005")


def test_a_report_is_in_date_for_twelve_months_to_the_day(client, store):
    save(client, "TPA-3011")
    report = store.data["supplier_documents"]["TPD-5060"]["dates"][0]
    report["date"] = "2025-11-23"
    refused(client, store, "TPA-3011", decide(), "2.1 rests on TPD-5060")
    report["date"] = "2025-11-24"
    post(client, "TPA-3011/decision", decide())


def test_a_test_and_an_exit_plan_are_held_to_their_dates(client, store):
    save(client, "TPA-3004")
    good = decide("approve_with_conditions", CHAIR, exceptions=excuse(["4.3", "5.4"]))
    tested, plan = (next(x for x in store.data["supplier_documents"][i]["dates"] if x["what"] == what)
                    for i, what in (("TPD-5024", "test date"), ("TPD-5026", "signed on")))
    was = tested["date"], plan["date"]
    tested["date"], plan["date"] = "2025-11-23", store.data["supplier_assessments"]["TPA-3004"]["planned_start"]
    refused(client, store, "TPA-3004", good, "4.1 rests on TPD-5024", "5.2 rests on TPD-5026")
    tested["date"], plan["date"] = was
    post(client, "TPA-3004/decision", good)


def test_an_approval_rests_on_the_latest_draft(client, store):
    save(client, "TPA-3011")
    save(client, "TPA-3011", marks={"6.1": "partly met"})
    refused(client, store, "TPA-3011", decide(), "Version 1 is not the latest", "version 2")
    refused(client, store, "TPA-3011", decide(version=3), "The versions on file: 1, 2")
    refused(client, store, "TPA-3009", decide(), "No version is on file")


# ---------------------------------------------------------------- exceptions, names and odd input

def test_an_exception_ends_after_the_banks_date_and_is_for_a_shortfall(client, store):
    save(client, "TPA-3008")
    go = lambda ex, status, *said: refused(client, store, "TPA-3008", decide("approve_with_conditions", exceptions=ex), *said, status=status)
    go(excuse(["2.4"], TODAY), 409, "2.4 on 2026-11-24", "clause 7.5")
    go(excuse(["2.4"], "2020-01-01"), 409, "2.4 on 2020-01-01")
    go(excuse(["2.4", "5.1"]), 409, "does not mark 5.1 not met")
    go(excuse(["5.1"]), 409, "2.4 is not met")
    go(excuse(["2.4", " 2.4"]), 422, "two exceptions")
    go(excuse(["3.3"]), 422, "does not apply", "2.1, 2.4, 5.1, 6.1")
    for odd in ("", "soon", "2027-02-30", "2027-01-01T00:00:00Z", "31/12/2027"):
        go([{**excuse(["2.4"])[0], "ends_on": odd}], 422, "YYYY-MM-DD")
    for blank in BLANKS[1:]:
        go([{**excuse(["2.4"])[0], "reason": blank}], 422, "exceptions.0.reason", "no visible character")
        refused(client, store, "TPA-3008", decide("approve_with_conditions", conditions=["Good.", blank]), "condition", status=422)
        refused(client, store, "TPA-3008", decide("do_not_approve", reason=blank), "reason", status=422)
    refused(client, store, "TPA-3008", decide("do_not_approve", exceptions=excuse(["2.4"])), "belong to approve_with_conditions", status=422)
    refused(client, store, "TPA-3008", decide("ask_supplier", conditions=["x"]), "belong to approve_with_conditions", status=422)


def test_the_name_is_looked_up_and_the_writer_does_not_decide(client, store):
    save(client, "TPA-3011", by="Fenella Croxdale, procurement")
    refused(client, store, "TPA-3011", decide(), "wrote the draft", "MTB-AUTH-10")
    refused(client, store, "TPA-3011", decide(by="Head of Procurement"), "not on the bank's register")
    refused(client, store, "TPA-3011", decide(by="S. Pellworth"), "Complaints team lead")
    save(client, "TPA-3005", by=CHAIR)
    refused(client, store, "TPA-3005", decide("approve_with_conditions", exceptions=excuse(["2.1"])),
            "wrote the draft", CHAIR)
    before = json.dumps(store.data, default=str)
    for blank in BLANKS:
        post(client, "TPA-3011/decision", decide(by=blank), expect=422)
        post(client, "TPA-3005/decision", decide("approve_with_conditions", exceptions=excuse(["2.1"], by=blank)), expect=422)
    assert json.dumps(store.data, default=str) == before


def test_odd_input_is_refused_and_never_an_error(client, store):
    save(client, "TPA-3005")
    refused(client, store, "TPA-3999", decide(), "No supplier assessment with id TPA-3999", status=404)
    before, good = json.dumps(store.data, default=str), decide("approve_with_conditions", exceptions=excuse(["2.1"]))
    needed = ("draft_version", "decision", "decided_by", "reason")
    for body in ([], "text", None, 7, {}, *({k: v for k, v in good.items() if k != f} for f in needed),
                 *({**good, f: odd} for f in good for odd in (None, {"a": 1}, 7.5)), {**good, "exceptions": [{}]}, {**good, "decision": "accept"},
                 *({**good, "draft_version": v} for v in (0, -1, "x", 1e300))):
        assert client.post("/audit/supplier-assessments/TPA-3005/decision", headers=H, json=body).status_code == 422, body
    refused(client, store, "TPA-3005", {**good, "draft_version": 10 ** 30}, "The versions on file: 1")
    assert json.dumps(store.data, default=str) == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_every_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        for n in range(3001, 3012):
            save(client, f"TPA-{n}", day)
        ok = lambda aid, body: post(client, aid + "/decision", body)["status"]
        taken = lambda aid, by=BUYER: decide("approve_with_conditions", by, exceptions=excuse(NOT_MET[aid], after(1, day)))
        for aid, clause in (("TPA-3002", "4.3"), ("TPA-3003", "3.3"), ("TPA-3006", "6.1")):
            by = BUYER if aid == "TPA-3006" else CHAIR
            refused(client, store, aid, decide(by=by), "no evidence for " + clause)
            assert ok(aid, decide("ask_supplier", by)) == "awaiting_supplier"
        for aid in ("TPA-3005", "TPA-3008"):
            refused(client, store, aid, decide("approve_with_conditions", exceptions=excuse(NOT_MET[aid], day)), day)
        for aid in ("TPA-3005", "TPA-3008", "TPA-3010"):
            refused(client, store, aid, decide("approve_with_conditions"), "not met")
            assert ok(aid, taken(aid)) == "approved_with_conditions"
        refused(client, store, "TPA-3004", taken("TPA-3004"), "A tier 1 supplier needs the Risk Committee chair")
        assert ok("TPA-3004", taken("TPA-3004", CHAIR)) == "approved_with_conditions"
        assert ok("TPA-3001", decide("do_not_approve", CHAIR)) == "not_approved"
        for aid in ("TPA-3007", "TPA-3009"):
            refused(client, store, aid, decide(), "partly met")
            assert ok(aid, decide("approve_with_conditions")) == "approved_with_conditions"
        assert ok("TPA-3011", decide()) == "approved"


def test_the_description_says_which_blank_texts_are_refused(client):
    texts = [op["description"] for item in get(client, "/audit/openapi.json")["paths"].values() for op in item.values()
             if op["operationId"] == "decide_supplier_assessment"]
    assert "Refused with 422 for a name, a condition, an exception's reason or a reason with no visible character, when " in texts[0]
