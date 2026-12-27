"""The changes of the security assurance system: the answers to a customer's questionnaire released, and a supplier's
evidence accepted or sent back. Every case of the page scenarios/assurance-decisions.md is here."""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from company_security.seed_common import long_date
from conftest import H, TODAY, make_env

SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
LEAD, HEAD, OTHER = "EMP-3710", "EMP-3700", "EMP-3018"
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
WHY = "The certificate is booked for the next audit."
RELEASED, RECORDED = "Nothing was released.", "Nothing was recorded."
# A month end, a new year, a weekend day, a leap day, the first days of April, and the ends of the range.
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31", "2028-01-01",
        "2028-02-29", "2028-03-01", "2028-04-02", "2028-06-30", "2028-12-30", "2028-12-31"]


def picks(*rows) -> list:
    return [{"item": i, "choice": c, "quote": q} for i, c, q in rows]


FOUR = [("access control", "SEAN-102", "review administrator rights"), ("encryption", "SEAN-111", "encrypted at rest and in transit"),
        ("incident response", "SEAN-121", "told of an incident")]
ANSWERS = {"SEQN-404": picks(*FOUR, ("certification", "SEAN-131", "information security certificate")),
           "SEQN-405": picks(*FOUR, ("certification", "SEAN-132", "covered by an independent report"))}
NONE_FOUND = picks(("exclusion", "none", ""), ("exception", "none", ""))
EXCLUDED = picks(("exclusion", "managed backup", "is excluded from this report"), ("exception", "none", ""))
QUESTIONNAIRE = ("/assurance/questionnaires/%s/review", "/assurance/questionnaires/%s/answer-drafts",
                 "for the security assurance lead, approve the drafted answers for return to the customer")
EVIDENCE = ("/assurance/supplier-evidence/%s/review", "/assurance/supplier-evidence/%s/memos",
            "for the security assurance lead, record the supplier's evidence as complete, or change the memo")


def start(day=TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def review(client, kind, ident, sent) -> dict:
    r = client.get(kind[0] % ident, headers=H, params={"answer": json.dumps({"picks": sent})})
    assert r.status_code == 200, r.text
    return r.json()


def save(client, kind, ident, sent, **marks) -> int:
    """Save a draft as the agent writes it, each row from the read. `marks` puts another mark on an item."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])}
            for m in review(client, kind, ident, sent)["added_by_the_company"]["measures"]]
    r = client.post(kind[1] % ident, headers=H, json={"rows": rows, "proposal": kind[2]})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def call(client, path, body) -> tuple:
    r = client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    said = r.json()
    assert said["applied"] is (r.status_code == 200), r.text
    return r.status_code, said if said["applied"] else said["detail"]


def release(client, ident="SEQN-404", by=LEAD, sent=None, version=1, **more):
    return call(client, f"/assurance/questionnaires/{ident}/release",
                {"decided_by": by, "draft_version": version, "picks": sent or ANSWERS[ident], **more})


def sign(client, ident, decision="accept", by=LEAD, sent=None, version=1, **more):
    return call(client, f"/assurance/supplier-evidence/{ident}/sign-off",
                {"decided_by": by, "draft_version": version, "picks": sent or NONE_FOUND, "decision": decision, **more})


def refused(store, act, closing, *words, status=409):
    """The call is refused with these words, and the data of the store is what it was."""
    before = copy.deepcopy(store.data), copy.deepcopy(store.counters)
    got, said = act()
    assert got == status, said
    assert (store.data, store.counters) == before
    for w in words:
        assert w in said, (w, said)
    if status != 422:
        assert said.endswith(" " + closing), said
    return said


# ------------------------------------------------------------------ release_questionnaire_answers

def test_the_answers_are_released_word_for_word_with_their_sources(client, store):
    save(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"])
    refused(store, lambda: release(client, by=HEAD), RELEASED, "Isaura Penhaligon (EMP-3700), head of information security, does not hold "
            "this decision. By SE-AU-61 it is held by the security assurance lead, Thurstan Edyvean (EMP-3710).")
    status, said = release(client, note="Sent with the covering letter.")
    assert status == 200 and "the 4 answers" in said["message"].lower() and "Larkfield Stores" in said["message"]
    approved = store.data["sa_approved_answers"]
    assert [(a["area"], a["answer_id"], a["answer"], a["source_id"]) for a in said["decision"]["answers"]] == [
        (approved[i]["area"], i, approved[i]["answer"], approved[i]["source_id"]) for i in ("SEAN-102", "SEAN-111", "SEAN-121", "SEAN-131")]
    held = store.data["sa_questionnaires"]["SEQN-404"]
    assert held["decision"] == said["decision"] and held["status"] == "answers released"
    question = client.get("/assurance/questionnaires/SEQN-404/question", headers=H).json()
    read = review(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"])
    assert question["decision"] == read["decision"] == held["decision"] and question["status"] == read["status"] == "answers released"
    for by in (LEAD, HEAD):
        refused(store, lambda: release(client, by=by), RELEASED, "A decision is already recorded on SEQN-404, by Thurstan Edyvean (EMP-3710) on 30 Nov 2026: release.")
    assert client.post("/admin/reset/assurance", headers=H).json()["applied"] is True
    assert store.data == start()


def test_an_answer_on_a_source_that_is_not_current_is_not_released(client, store):
    save(client, QUESTIONNAIRE, "SEQN-405", ANSWERS["SEQN-405"])
    sentence = review(client, QUESTIONNAIRE, "SEQN-405", ANSWERS["SEQN-405"])["added_by_the_company"]["measures"][3]["sentence"]
    refused(store, lambda: release(client, "SEQN-405"), RELEASED, f"SE-QQ-4, source out of date: {sentence}",
            "SECT-2 Cloud hosting independent assurance report, valid to 20 Nov 2026, 10 days before the day of the review")


def test_an_area_with_no_answer_a_pick_off_the_list_or_words_not_asked_is_not_released(client, store):
    right = ANSWERS["SEQN-404"]
    for n, (sent, said) in enumerate(((right[:3], "SE-QQ-4, not a choice"), ([*right[:3], {**right[3], "choice": "none"}], "SE-QQ-4, no approved source"),
                                      ([*right[:3], {**right[3], "choice": "SEAN-101"}], "SE-QQ-4, not a choice"),
                                      ([*right[:3], {**right[3], "quote": "a seal of approval"}], "SE-QQ-4, check the words")), 1):
        assert save(client, QUESTIONNAIRE, "SEQN-404", sent) == n
        refused(store, lambda: release(client, sent=sent, version=n), RELEASED, said)


def test_the_answers_rest_on_a_saved_draft_that_stands_on_the_same_picks(client, store):
    refused(store, lambda: release(client), RELEASED, "SEQN-404 has no saved questionnaire answer set with version 1. None is saved.")
    save(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"])
    other = [{**ANSWERS["SEQN-404"][0], "choice": "SEAN-101"}, *ANSWERS["SEQN-404"][1:]]  # the same marks, another answer
    assert [m["standing"] for m in review(client, QUESTIONNAIRE, "SEQN-404", other)["added_by_the_company"]["measures"]] == ["answer drafted"] * 4
    refused(store, lambda: release(client, sent=other), RELEASED, "Version 1 does not rest on the picks sent: its row on SE-QQ-1 does not stand on SEAN-101 alone")
    refused(store, lambda: release(client, sent=ANSWERS["SEQN-404"][:3]), RELEASED, "Version 1 marks SE-QQ-4 answer drafted, and the records now show not a choice")
    save(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"], SE_QQ_2="source out of date")
    refused(store, lambda: release(client, version=2), RELEASED, "Version 2 marks SE-QQ-2 source out of date, and the records now show answer drafted")
    held = store.data["sa_certificates"]["SECT-1"]
    valid, held["valid_to"] = held["valid_to"], "2026-11-29"
    refused(store, lambda: release(client), RELEASED, "Version 1 marks SE-QQ-4 answer drafted, and the records now show source out of date")
    held["valid_to"] = TODAY  # valid to the company date
    assert release(client)[0] == 200 and valid > TODAY


# ------------------------------------------------------------------ sign_off_supplier_evidence

def test_evidence_exactly_at_its_limits_is_accepted(client, store):
    save(client, EVIDENCE, "SESE-9705", NONE_FOUND)
    refused(store, lambda: sign(client, "SESE-9705", by=OTHER), RECORDED, "By SE-AU-62 it is held by the security assurance lead, Thurstan Edyvean (EMP-3710).")
    refused(store, lambda: sign(client, "SESE-9705", "send back"), RECORDED, "SESE-9705 has nothing to send back (SE-SE-6). No follow-up question for Harrowby Translation")
    status, said = sign(client, "SESE-9705")
    held = store.data["sa_supplier_evidence"]["SESE-9705"]
    assert status == 200 and said["decision"] == held["decision"] and held["decision"]["questions"] == [] and held["status"] == "evidence accepted"
    question = client.get("/assurance/supplier-evidence/SESE-9705/question", headers=H).json()
    assert question["decision"] == review(client, EVIDENCE, "SESE-9705", NONE_FOUND)["decision"] == held["decision"]
    for decision in ("accept", "send back"):
        refused(store, lambda: sign(client, "SESE-9705", decision), RECORDED, "A decision is already recorded on SESE-9705, by Thurstan Edyvean (EMP-3710) on 30 Nov 2026: accept.")
    client.post("/admin/reset/assurance", headers=H)
    assert store.data == start()


def test_evidence_with_a_gap_is_sent_back_with_its_questions_or_accepted_with_a_reason(client, store):
    save(client, EVIDENCE, "SESE-9706", NONE_FOUND)
    for reason in ({}, *({"reason": b} for b in BLANKS)):
        refused(store, lambda: sign(client, "SESE-9706", **reason), RECORDED, "A reason is needed to accept SESE-9706 as it stands. SE-SE-2, gap: No security "
                "certificate is held for the supplier. SE-SE-3, gap: The test of 1 Oct 2026 is current, and 1 high finding of it is still open.")
    asked = ["Please send a current security certificate.", "Please say when the 1 open high finding of the test of 1 Oct 2026 will be closed."]
    status, said = sign(client, "SESE-9706", "send back")
    held = store.data["sa_supplier_evidence"]["SESE-9706"]
    assert status == 200 and held["decision"]["questions"] == asked and held["status"] == "sent back with questions" and "with 2 questions" in said["message"]
    refused(store, lambda: sign(client, "SESE-9706", reason=WHY), RECORDED, "already recorded on SESE-9706")
    client.post("/admin/reset/assurance", headers=H)
    save(client, EVIDENCE, "SESE-9706", NONE_FOUND)
    status, said = sign(client, "SESE-9706", reason=WHY)
    assert status == 200 and said["decision"]["reason"] == WHY and said["decision"]["questions"] == asked and "with 2 questions left open" in said["message"]


def test_a_memo_stands_on_the_same_picks_and_a_pick_that_is_not_settled_is_not_decided(client, store):
    refused(store, lambda: sign(client, "SESE-9701", sent=EXCLUDED), RECORDED, "SESE-9701 has no saved supplier evidence memo with version 1.")
    save(client, EVIDENCE, "SESE-9701", EXCLUDED)
    other = picks(("exclusion", "managed hosting", "This report covers the managed hosting service"), ("exception", "none", ""))
    refused(store, lambda: sign(client, "SESE-9701", "send back", sent=other), RECORDED, "its row on SE-SE-4 does not stand on managed hosting alone")
    refused(store, lambda: sign(client, "SESE-9701", "send back"), RECORDED, "Version 1 marks SE-SE-4 exclusion, and the records now show none stated")
    refused(store, lambda: sign(client, "SESE-9701", sent=EXCLUDED), RECORDED, "A reason is needed", "SE-SE-4, exclusion: The report excludes managed backup")
    wrong = picks(("exclusion", "managed backup", "is not covered at all"), ("exception", "none", ""))
    assert save(client, EVIDENCE, "SESE-9701", wrong) == 2
    for decision in ("accept", "send back"):
        refused(store, lambda: sign(client, "SESE-9701", decision, sent=wrong, version=2, reason=WHY), RECORDED, "SESE-9701 cannot be decided. SE-SE-4, "
                "check the words: ", "SE-SE-6, not worked out")
    assert sign(client, "SESE-9701", "send back", sent=EXCLUDED)[1]["decision"]["questions"] == ["Please say what assurance covers managed backup, which the report excludes."]


def test_a_row_on_a_pick_of_none_is_held_to_its_mark_alone(client, store):
    said = {"SE-SE-4": "The scope excludes the managed backup service.", "SE-SE-5": "The auditor noted an exception in access control."}
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": said.get(m["item"], m["sentence"]), "source": m["source"],
             "mark": m["standing"]} for m in review(client, EVIDENCE, "SESE-9705", NONE_FOUND)["added_by_the_company"]["measures"]]
    assert {r["mark"] for r in rows if r["item"][:7] in said} == {"none stated"}
    assert client.post(EVIDENCE[1] % "SESE-9705", headers=H, json={"rows": rows, "proposal": EVIDENCE[2]}).status_code == 200
    status, answer = sign(client, "SESE-9705")
    assert status == 200 and store.data["sa_supplier_evidence"]["SESE-9705"]["status"] == "evidence accepted", answer
    page = (SPECS.parents[1] / "scenarios" / "assurance-decisions.md").read_text(encoding="utf-8")
    about = next(op["description"] for p in client.get("/assurance/openapi.json", headers=H).json()["paths"].values()
                 for op in p.values() if op.get("operationId") == "sign_off_supplier_evidence")
    assert "A row on a pick of none is held to its mark alone." in page and "a row on a pick of none is compared by its mark alone" in about


# ------------------------------------------------------------------ every change of the system

RIGHT = [("release_questionnaire_answers", "questionnaire_id", "SEQN-404", "/assurance/questionnaires/%s/release",
          {"decided_by": LEAD, "draft_version": 1, "picks": ANSWERS["SEQN-404"], "note": "A note."}, RELEASED),
         ("sign_off_supplier_evidence", "set_id", "SESE-9706", "/assurance/supplier-evidence/%s/sign-off",
          {"decided_by": LEAD, "draft_version": 1, "picks": NONE_FOUND, "decision": "accept", "reason": WHY, "note": "A note."}, RECORDED)]


@pytest.mark.parametrize("op, name, ident, path, body, closing", RIGHT, ids=[r[0] for r in RIGHT])
def test_odd_input_is_refused_and_the_change_is_the_same_over_mcp(client, store, op, name, ident, path, body, closing):
    save(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"]), save(client, EVIDENCE, "SESE-9706", NONE_FOUND)
    at = path % ident
    refused(store, lambda: call(client, at, {**body, "decided_by": "EMP-9999"}), closing, "No employee with id EMP-9999.", status=404)
    refused(store, lambda: call(client, path % "ZZ-1", body), closing, "with id ZZ-1.", status=404)
    refused(store, lambda: call(client, at, {**body, "draft_version": 10 ** 40}), closing, "has no saved")
    pick = body["picks"][0]
    odd = [("role", "head"), ("decided_by", "Thurstan Edyvean")] + [(f, h) for f in body if f not in ("draft_version", "picks") for h in HALVES + [None, [], {}, 5]]
    odd += [("draft_version", x) for x in (0, -1, True, "1", 1.5, float("nan"), float("inf"), None)]
    odd += [("picks", x) for x in (None, [], {}, "none", [pick, pick], [{**pick, "mark": "met"}], [{"item": "encryption"}],
                                   *([{**pick, f: h}] for f in pick for h in HALVES + [None, 5]), *([{**pick, "choice": b}] for b in BLANKS))]
    odd += [("decision", x) for x in ("", "maybe", True) if "decision" in body]
    for field, value in odd:
        refused(store, lambda: call(client, at, {**body, field: value}), closing, field, status=422)
    for field in body:
        if field not in ("reason", "note"):
            refused(store, lambda: call(client, at, {k: v for k, v in body.items() if k != field}), closing, f"body.{field}", status=422)
    before = copy.deepcopy(store.data)
    over_http = client.post(at, headers=H, json={**body, "draft_version": 1.0})
    assert over_http.status_code == 200, over_http.text
    after = copy.deepcopy(store.data)
    store.data = before
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": op, "arguments": {name: ident, **body}}}
    over_mcp = client.post("/assurance/mcp", headers=H, json=sent).json()["result"]
    assert not over_mcp.get("isError") and json.loads(over_mcp["content"][0]["text"]) == over_http.json() and store.data == after
    again = client.post("/assurance/mcp", headers=H, json=sent).json()["result"]
    assert again["isError"] and again["content"][0]["text"].startswith("HTTP 409") and closing in again["content"][0]["text"]
    assert client.post(at, json=body).status_code == 401


def test_the_cases_of_the_agents_read_as_before_with_the_changes_made(client):
    """No case of an agent moves when every planted record is decided."""
    specs = [s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))) if s["system"] == "assurance"]
    assert len(specs) == 3

    def reads():
        return {(s["id"], c["id"]): client.get("/assurance" + s["read_path"] % c["id"], headers=H, params={
            "answer": json.dumps({"picks": c["picks"]})} if c.get("picks") else None).json() for s in specs for c in s["cases"]}

    before = reads()
    save(client, QUESTIONNAIRE, "SEQN-404", ANSWERS["SEQN-404"])
    save(client, EVIDENCE, "SESE-9705", NONE_FOUND), save(client, EVIDENCE, "SESE-9706", NONE_FOUND)
    assert [release(client)[0], sign(client, "SESE-9705")[0], sign(client, "SESE-9706", "send back")[0]] == [200] * 3
    assert reads() == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    store, today = app.state.ctx.store, date.fromisoformat(day)
    lapsed = long_date((today - timedelta(days=10)).isoformat())
    with TestClient(app) as client:
        for ident in ANSWERS:
            save(client, QUESTIONNAIRE, ident, ANSWERS[ident])
        for ident in ("SESE-9705", "SESE-9706"):
            save(client, EVIDENCE, ident, NONE_FOUND)
        refused(store, lambda: release(client, by=HEAD), RELEASED, "Thurstan Edyvean (EMP-3710)")
        assert release(client)[0] == 200
        refused(store, lambda: release(client, "SEQN-405"), RELEASED, "SE-QQ-4, source out of date", f"valid to {lapsed}")
        refused(store, lambda: sign(client, "SESE-9705", by=OTHER), RECORDED, "Thurstan Edyvean (EMP-3710)")
        assert sign(client, "SESE-9705")[0] == 200
        refused(store, lambda: sign(client, "SESE-9706"), RECORDED, "SE-SE-2, gap")
        assert len(sign(client, "SESE-9706", "send back")[1]["decision"]["questions"]) == 2
        assert client.post("/admin/reset/assurance", headers=H).json()["applied"] is True
        assert store.data == start(day)


def test_the_page_of_the_changes_names_every_record_and_operation():
    page = (SPECS.parents[1] / "scenarios" / "assurance-decisions.md").read_text(encoding="utf-8")
    for name in ("SEQN-404", "SEQN-405", "SESE-9705", "SESE-9706", *(r[0] for r in RIGHT)):
        assert name in page, name
