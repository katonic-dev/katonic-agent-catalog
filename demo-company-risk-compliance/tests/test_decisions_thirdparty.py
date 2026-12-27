"""The changes of the third-party risk system, decide_intake_request and rate_third_party: every case of
scenarios/thirdparty-decisions.md, what each refuses, and the chain from a request to the owner's due list."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_thirdparty_diligence import file_record
from company_risk_compliance.systems import thirdparty_diligence, thirdparty_intake
from conftest import H, TODAY, long_row, make_env, took

START = build_all(date.fromisoformat(TODAY))
SENT = {**H, "Content-Type": "application/json"}
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
# Month ends, 1 January, weekend days, the first days of April, 29 February and public holidays among them.
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-06", "2027-04-01", "2027-04-04", "2027-06-30",
        "2027-11-16", "2028-01-31", "2028-02-29", "2028-03-01", "2028-04-02", "2028-10-12", "2028-12-31"]
HALVES = ["a reason of length \ud800", "\udfff a reason of length"]
UNSEEN = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", " \u200b\t"]
ASKED = ["ownership", "financial statements", "continuity plan", "subcontractors", "audit clause", "exit clause"]
REQUEST, FILE = "/thirdparty/intake-requests/%s/decision", "/thirdparty/diligence/%s/rating"
END_REQUEST, END_FILE = " Nothing was changed.", " Nothing was rated."
WHY = "The present cleaner does not clean windows at height."
ACTIONS = "The continuity plan is reviewed within a month."


# ------------------------------------------------------------------ what the tests of both systems use

def read(client, path, **params) -> dict:
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == 200, r.text
    return r.json()


def standings(case: dict) -> dict:
    return case["added_by_the_company"]["standing_by_item"]


def save(client, path, case, proposal, says=None, sources=None, **marks) -> int:
    """Save the draft an agent saves, one row for each measure, and give its version. `marks` changes the mark of a row,
    `says` its words and `sources` its source."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": (says or {}).get(m["item"], m["sentence"]),
             "source": (sources or {}).get(m["item"], m["source"]),
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in case["added_by_the_company"]["measures"]]
    r = client.post(path, headers=H, json={"rows": rows, "proposal": proposal, "drafted_by": "the test"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def call(client, path, body) -> tuple:
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    out = r.json()
    assert out["applied"] is (r.status_code == 200), r.text
    return r.status_code, out if out["applied"] else out["detail"]


def refused(client, store, path, body, status, end, *words) -> str:
    """The change is refused in these words, ends with its closing sentence and leaves every record as it was."""
    before = copy.deepcopy(store.data)
    got, said = call(client, path, body)
    assert got == status and all(w in said for w in words), (got, said)
    assert status == 422 or said.endswith(end), said
    assert store.data == before
    return said


def mcp(client, system, name, arguments) -> tuple:
    """(failed, text) of a call as an MCP tool."""
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    out = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(sent)).json()["result"]
    return bool(out.get("isError")), out["content"][0]["text"]


def back_to_the_start(client, store, system, day=TODAY):
    assert client.post(f"/admin/reset/{system}", headers=H).status_code == 200
    assert store.data == build_all(date.fromisoformat(day))


def answers(client) -> dict:
    """The answer of every case of every agent, by its agent and id, read as the agent reads it."""
    out = {}
    for path in sorted(SPECS.glob("*.yaml")):
        spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        for case in spec["cases"]:
            sent = {"answer": json.dumps({"picks": case["picks"]})} if case.get("picks") else {}
            out[path.stem, case["id"]] = read(client, f"/{spec['system']}" + spec["read_path"] % case["id"], **sent)
    return out


def without(store, records: dict) -> None:
    for name, ids in records.items():
        for ident in ids:
            del store.data[name][ident]


def odd_bodies(client, store, path, right, end, texts):
    """Every body out of form is refused with 422 and every id not held with 404."""
    for field in texts:
        for value in (*HALVES, None, 5, True, [], {}):
            refused(client, store, path, {**right, field: value}, 422, end, f"body.{field}")
    for value in (True, "1", 1.5, 0, -1, None, float("nan"), float("inf"), []):
        refused(client, store, path, {**right, "draft_version": value}, 422, end, "body.draft_version")
    refused(client, store, path, {**right, "draft_version": 10 ** 30}, 409, end, "has no saved")
    for body in ("[]", "null", "1", "", "{", {}, {**right, "role": "head"}, *({k: v for k, v in right.items() if k != gone} for gone in right)):
        refused(client, store, path, body, 422, end)
    refused(client, store, path, {**right, "decided_by": "EMP-9999"}, 404, end, "No employee with id EMP-9999.")


# ------------------------------------------------------------------ the two changes

def draft_request(client, rid, **marks) -> int:
    return save(client, f"/thirdparty/intake-requests/{rid}/prescreens", read(client, f"/thirdparty/intake-requests/{rid}/review"),
                thirdparty_intake.PROPOSALS[0], **marks)


def accept(by, tier, version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "decision": "accept", "tier": tier, **more}


def refuse(by, version=1, **more) -> dict:
    return {"decided_by": by, "draft_version": version, "decision": "refuse", "reason": "The work is no longer asked for.", **more}


def picks(store, fid, **other) -> list:
    """A pick for each point of a planted file, whose documents stand in the order of the points."""
    out = [{"item": i, "choice": p["label"], "quote": p["text"][:200]} for i, p in zip(ASKED, store.data["tp_diligence_files"][fid]["documents"])]
    return [{**p, **other.get(p["item"].replace(" ", "_"), {})} for p in out]


def review(client, fid, chosen) -> dict:
    return read(client, f"/thirdparty/diligence/{fid}/review", answer=json.dumps({"picks": chosen}))


def draft_file(client, store, fid, chosen=None, **marks) -> int:
    return save(client, f"/thirdparty/diligence/{fid}/summaries", review(client, fid, chosen or picks(store, fid)),
                thirdparty_diligence.PROPOSALS[0], **marks)


def rate(store, fid, by, rating="satisfactory", version=1, **more) -> dict:
    reason = {} if rating == "satisfactory" else {"reason": ACTIONS}
    return {"decided_by": by, "draft_version": version, "picks": picks(store, fid), "rating": rating, **reason, **more}


# ------------------------------------------------------------------ every case of the page, on any date

def every_case(client, store):
    """Each row of the two tables, in the order of the page."""
    for n in range(2106, 2111):
        draft_request(client, f"RXN-{n}")
    status, out = call(client, REQUEST % "RXN-2106", accept("EMP-3689", "tier 3"))
    assert status == 200 and out["third_party"]["id"] == "RXV-9" and out["service"]["id"] == "RXSV-7"
    refused(client, store, REQUEST % "RXN-2107", accept("EMP-3689", "tier 3"), 409, END_REQUEST, "Sedgeley Visit Diaries is never accepted at "
            "tier 3 (RX-AU-43): it holds or sees personal data (RX-TI-1), it has access to a system of the company (RX-TI-2) and it is "
            "expected to cost USD 50,000.00 a year, at or above USD 50,000 (RX-TI-4).")
    status, out = call(client, REQUEST % "RXN-2107", accept("EMP-3689", "tier 2"))
    assert status == 200 and out["third_party"]["id"] == "RXV-10" and out["third_party"]["tier"] == "tier 2"
    refused(client, store, REQUEST % "RXN-2108", accept("EMP-3689", "tier 3"), 409, END_REQUEST, "Kenwyn Rowe (EMP-3689) raised RXN-2108, and "
            "nobody decides on their own request or their own work (RX-AU-1).", "Hester Polgreen (EMP-3688)")
    status, out = call(client, REQUEST % "RXN-2108", accept("EMP-3688", "tier 3"))
    assert status == 200 and out["decision"]["rule_ids"] == ["RX-AU-41", "RX-AU-1", "RX-AU-43"]
    refused(client, store, REQUEST % "RXN-2109", accept("EMP-3689", "tier 3"), 409, END_REQUEST, "RXSV-5, office cleaning at Northgate, by RXV-5 "
            "Ostrey Office Cleaning, is in the same category as the request, cleaning. (RX-TI-8) To accept a possible duplicate needs a reason.")
    assert call(client, REQUEST % "RXN-2109", accept("EMP-3689", "tier 3", reason=WHY))[0] == 200
    refused(client, store, REQUEST % "RXN-2110", accept("EMP-3688", "tier 1"), 409, END_REQUEST, "The request does not say whether the third "
            "party will use subcontractors.", "(RX-TI-6) A third party is taken on once every question is answered.")

    lists = "/thirdparty/reassessment-lists/RXDL-7106/review"
    draft_file(client, store, "RXG-9106")
    draft_file(client, store, "RXG-9107")
    assert standings(read(client, lists)) == {"RXV-7": "overdue", "RXV-8": "due soon", "RXV-9": "overdue", "RXV-10": "overdue"}
    assert "It is 1 day overdue" in read(client, lists)["added_by_the_company"]["measures"][0]["sentence"]
    assert call(client, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689"))[0] == 200
    assert standings(read(client, lists))["RXV-7"] == "not due"
    refused(client, store, FILE % "RXG-9107", rate(store, "RXG-9107", "EMP-3689"), 409, END_FILE, "By RX-AU-45 it is held by the third-party risk "
            "manager, Hester Polgreen (EMP-3688).")
    refused(client, store, FILE % "RXG-9107", rate(store, "RXG-9107", "EMP-3688"), 409, END_FILE, "366 days before the review, more than the 365 "
            "days of RX-DD-3. (RX-DD-3) RXV-8 is rated satisfactory only where the file lacks nothing.")
    status, out = call(client, FILE % "RXG-9107", rate(store, "RXG-9107", "EMP-3688", "satisfactory with actions"))
    assert status == 200 and out["decision"]["reason"] == ACTIONS and standings(read(client, lists))["RXV-8"] == "not due"


@pytest.mark.parametrize("day", [TODAY, *DAYS])
def test_every_case_of_the_page_holds_on_any_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        every_case(client, app.state.ctx.store)
        back_to_the_start(client, app.state.ctx.store, "thirdparty", day)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    with_them = answers(client)
    assert len(with_them) > 170 and all("added_by_the_company" in a for a in with_them.values())
    without(store, {"tp_intake_requests": [f"RXN-{n}" for n in range(2106, 2111)], "tp_parties": ["RXV-7", "RXV-8"],
                    "tp_assessments": ["RXAS-7", "RXAS-8"], "tp_due_lists": ["RXDL-7106"], "tp_diligence_files": ["RXG-9106", "RXG-9107"]})
    assert answers(client) == with_them


# ------------------------------------------------------------------ decide_intake_request

def test_an_accepted_request_writes_the_third_party_and_its_service(client, store):
    draft_request(client, "RXN-2106")
    changed = ("tp_intake_requests", "tp_parties", "tp_services")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k not in changed})
    measured = read(client, "/thirdparty/intake-requests/RXN-2106/review")["added_by_the_company"]["measures"]
    status, out = call(client, REQUEST % "rxn-2106", accept("emp-3689", "Tier 3", note="Hired by the day."))
    made = {"decision": "accept", "decided_by": "EMP-3689", "decided_on": TODAY, "as": "third-party risk analyst",
            "rule_ids": ["RX-AU-41", "RX-AU-43"], "draft_version": 1, "reason": None, "note": "Hired by the day.", "tier": "tier 3",
            "third_party_id": "RXV-9", "service_id": "RXSV-7"}
    party = {"id": "RXV-9", "name": "Marram Access Platforms", "tier": "tier 3", "owner_id": "EMP-3050", "company_number": "70318845",
             "intake_request_id": "RXN-2106"}
    service = {"id": "RXSV-7", "third_party_id": "RXV-9", "service": "hire of access platforms for service visits", "category": "plant hire",
               "intake_request_id": "RXN-2106"}
    assert status == 200 and out["kind"] == "change" and out["decision"] == made
    assert out["third_party"] == party and out["service"] == service and out["intake_request"]["status"] == "accepted"
    assert out["intake_request"]["drafts_on_file"] == {"intake_prescreens": 1} and "prescreen_drafts" not in out["intake_request"]
    assert {k: v for k, v in store.data.items() if k not in changed} == before

    assert read(client, "/thirdparty/third-parties/RXV-9").items() >= party.items()
    assert party in read(client, "/thirdparty/third-parties")["items"] and service in read(client, "/thirdparty/services")["items"]
    assert client.get("/thirdparty/third-parties/RXV-999", headers=H).json()["detail"].endswith("The third parties are RXV-1 to RXV-9.")
    listed = {m["item"]: m for m in read(client, "/thirdparty/reassessment-lists/RXDL-7106/review")["added_by_the_company"]["measures"]}
    assert "has never been assessed, so it is overdue" in listed["RXV-9"]["sentence"]
    shown = read(client, "/thirdparty/intake-requests/RXN-2106/review")
    assert shown["decision"] == made and shown["added_by_the_company"]["measures"] == measured  # it does not find itself
    refused(client, store, REQUEST % "RXN-2106", refuse("EMP-3689"), 409, END_REQUEST,
            "A decision is already recorded on RXN-2106, by Kenwyn Rowe (EMP-3689) on 30 Nov 2026: accept.")
    back_to_the_start(client, store, "thirdparty")
    draft_request(client, "RXN-2107")
    assert call(client, REQUEST % "RXN-2107", accept("EMP-3689", "tier 2"))[1]["third_party"]["id"] == "RXV-9"


def test_a_refused_request_takes_nobody_on(client, store):
    draft_request(client, "RXN-2110")  # a request may be refused with a question not answered
    before = copy.deepcopy({k: v for k, v in store.data.items() if k != "tp_intake_requests"})
    refused(client, store, REQUEST % "RXN-2110", refuse("EMP-3688"), 409, END_REQUEST, "By RX-AU-41 it is held by the third-party risk analyst, "
            "Kenwyn Rowe (EMP-3689).")
    status, out = call(client, REQUEST % "RXN-2110", refuse("EMP-3689"))
    assert status == 200 and out["intake_request"]["status"] == "refused" and "third_party" not in out
    assert out["decision"]["rule_ids"] == ["RX-AU-41"] and out["decision"]["reason"] == "The work is no longer asked for."
    assert {k: v for k, v in store.data.items() if k != "tp_intake_requests"} == before
    assert read(client, "/thirdparty/intake-requests/RXN-2110/review")["decision"] == out["decision"]
    refused(client, store, REQUEST % "RXN-2110", accept("EMP-3688", "tier 1"), 409, END_REQUEST, "already recorded on RXN-2110", ": refuse.")
    back_to_the_start(client, store, "thirdparty")


def test_the_tier_says_who_accepts(client, store):
    draft_request(client, "RXN-2107")
    for by, tier, words in (("EMP-3689", "tier 1", "By RX-AU-42 it is held by the third-party risk manager, Hester Polgreen (EMP-3688)."),
                            ("EMP-3688", "tier 2", "By RX-AU-41 it is held by the third-party risk analyst, Kenwyn Rowe (EMP-3689)."),
                            ("EMP-3050", "tier 2", "Cormick Bale (EMP-3050), field maintenance manager, does not hold this decision.")):
        refused(client, store, REQUEST % "RXN-2107", accept(by, tier), 409, END_REQUEST, words)
    status, out = call(client, REQUEST % "RXN-2107", accept("EMP-3688", "tier 1"))  # stricter than the rule asks for
    assert status == 200 and out["decision"]["as"] == "third-party risk manager" and out["decision"]["rule_ids"] == ["RX-AU-42", "RX-AU-43"]


def test_the_manager_does_not_accept_a_request_of_their_own(client, store):
    store.data["tp_intake_requests"]["RXN-2107"]["requester_id"] = "EMP-3688"
    draft_request(client, "RXN-2107")
    refused(client, store, REQUEST % "RXN-2107", accept("EMP-3688", "tier 1"), 409, END_REQUEST, "raised RXN-2107", "Rosamund Carvosso (EMP-3680)")
    status, out = call(client, REQUEST % "RXN-2107", accept("EMP-3680", "tier 1"))
    assert status == 200 and out["decision"]["as"] == "line manager of the third-party risk manager"


def test_a_third_party_the_operations_stop_without_is_taken_on_at_tier_1(client, store):
    store.data["tp_intake_requests"]["RXN-2110"]["answers"]["subcontractors"] = "none"
    draft_request(client, "RXN-2110")
    for tier in ("tier 2", "tier 3"):
        refused(client, store, REQUEST % "RXN-2110", accept("EMP-3689", tier), 409, END_REQUEST, 'RXN-2110 answers "yes; final inspection stops"',
                "is accepted at tier 1 (RX-AU-43, RX-TI-3)")
    status, out = call(client, REQUEST % "RXN-2110", accept("EMP-3688", "tier 1"))
    assert status == 200 and out["third_party"]["tier"] == "tier 1"


@pytest.mark.parametrize("answer, value, rule", [("personal_data", "yes: the names of the drivers", "RX-TI-1"),
                                                 ("system_access", "yes: the planning system", "RX-TI-2"),
                                                 ("annual_spend_usd", 50000, "RX-TI-4")])
def test_each_reason_on_its_own_keeps_a_third_party_from_tier_3(client, store, answer, value, rule):
    store.data["tp_intake_requests"]["RXN-2106"]["answers"][answer] = value
    draft_request(client, "RXN-2106")
    said = refused(client, store, REQUEST % "RXN-2106", accept("EMP-3689", "tier 3"), 409, END_REQUEST, "is never accepted at tier 3", rule)
    assert said.count("RX-TI-") == 1
    assert call(client, REQUEST % "RXN-2106", accept("EMP-3689", "tier 2"))[0] == 200


def test_a_possible_duplicate_needs_a_reason_that_shows(client, store):
    draft_request(client, "RXN-2109")
    for reason in UNSEEN:
        refused(client, store, REQUEST % "RXN-2109", accept("EMP-3689", "tier 3", reason=reason), 409, END_REQUEST, "needs a reason")
    refused(client, store, REQUEST % "RXN-2109", accept("EMP-3689", "tier 3", reason="too short"), 422, "", "body.reason")
    draft_request(client, "RXN-2102")  # the same company number as RXV-4, and the category of its service
    store.data["tp_intake_requests"]["RXN-2102"]["answers"]["critical_operation"] = "no"
    refused(client, store, REQUEST % "RXN-2102", accept("EMP-3689", "tier 2"), 409, END_REQUEST, "(RX-TI-7)", "(RX-TI-8)")
    refused(client, store, REQUEST % "RXN-2102", accept("EMP-3689", "tier 3", reason=WHY), 409, END_REQUEST, "never accepted at tier 3")


def test_a_request_rests_on_a_draft_that_is_saved_and_agrees(client, store):
    path = REQUEST % "RXN-2101"
    refused(client, store, path, accept("EMP-3689", "tier 3"), 409, END_REQUEST, "RXN-2101 has no saved intake pre-screen with version 1. None is saved.")
    draft_request(client, "RXN-2101", RX_TI_6="not answered")
    refused(client, store, path, accept("EMP-3689", "tier 3"), 409, END_REQUEST, "Version 1 marks RX-TI-6 not answered, and the records now show pre-filled")
    draft_request(client, "RXN-2101")
    # the same vendor is taken on by another request, and the draft is no longer true
    assert client.post("/admin/simulate/intake-request", headers=H).status_code == 200
    draft_request(client, "RXN-2901")
    assert call(client, REQUEST % "RXN-2901", accept("EMP-3689", "tier 3"))[0] == 200
    for body in (accept("EMP-3689", "tier 3", 2, reason=WHY), refuse("EMP-3689", 2)):
        refused(client, store, path, body, 409, END_REQUEST, "Version 2 marks RX-TI-7 no match, and the records now show possible duplicate: RXV-9 Saltmarsh")
    draft_request(client, "RXN-2101")
    assert call(client, path, refuse("EMP-3689", 3))[0] == 200


def test_the_form_of_an_intake_decision(client, store):
    draft_request(client, "RXN-2106")
    path, right = REQUEST % "RXN-2106", accept("EMP-3689", "tier 3")
    for body, words in (({k: v for k, v in right.items() if k != "tier"}, "to accept needs a tier"), ({**right, "tier": None}, "to accept needs a tier"),
                        (refuse("EMP-3689", tier="tier 3"), "a request that is refused has no tier"),
                        *((refuse("EMP-3689", reason=x), "to refuse needs a reason") for x in UNSEEN),
                        *(({**right, "tier": x}, "body.tier") for x in ("tier 4", "", "3", 3, *HALVES)),
                        *(({**right, "decision": x}, "body.decision") for x in ("approve", "", None))):
        refused(client, store, path, body, 422, "", words)


# ------------------------------------------------------------------ rate_third_party

def test_a_rating_dates_the_assessment_and_the_cycle_starts_again(client, store):
    draft_file(client, store, "RXG-9106")
    changed = ("tp_diligence_files", "tp_assessments")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k not in changed})
    status, out = call(client, FILE % "rxg-9106", rate(store, "RXG-9106", "EMP-3689", note="Read twice."))
    made = {"decision": "satisfactory", "decided_by": "EMP-3689", "decided_on": TODAY, "as": "third-party risk analyst",
            "rule_ids": ["RX-AU-44"], "draft_version": 1, "reason": None, "note": "Read twice.", "assessment_id": "RXAS-7"}
    assert status == 200 and out["kind"] == "change" and out["decision"] == made and out["file"]["status"] == "rated satisfactory"
    assert out["assessment"] == store.data["tp_assessments"]["RXAS-7"] == {
        "id": "RXAS-7", "third_party_id": "RXV-7", "last_assessed_on": TODAY, "file_id": "RXG-9106", "rating": "satisfactory"}
    assert {k: v for k, v in store.data.items() if k not in changed} == before
    assert len(store.data["tp_assessments"]) == len(START["tp_assessments"])
    assert review(client, "RXG-9106", picks(store, "RXG-9106"))["decision"] == made
    assert read(client, "/thirdparty/diligence/RXG-9106/question")["decision"] == made
    listed = read(client, "/thirdparty/reassessment-lists/RXDL-7106/review")["added_by_the_company"]["measures"][0]
    assert listed["standing"] == "not due" and "It is not due for 730 days." in listed["sentence"]
    for by in ("EMP-3689", "EMP-3688"):
        refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", by, "not satisfactory"), 409, END_FILE,
                "A decision is already recorded on RXG-9106, by Kenwyn Rowe (EMP-3689) on 30 Nov 2026: satisfactory.")
    back_to_the_start(client, store, "thirdparty")


def test_a_document_one_day_older_than_the_limit_is_out_of_date(client, store):
    documents = store.data["tp_diligence_files"]["RXG-9106"]["documents"]
    for n, dated in ((1, "2025-05-30"), (2, "2025-11-29")):  # 549 days, and 366
        was, documents[n]["dated"] = documents[n]["dated"], dated
        version = draft_file(client, store, "RXG-9106")
        refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", version=version), 409, END_FILE, "more than the",
                "RXV-7 is rated satisfactory only where the file lacks nothing.")
        documents[n]["dated"] = was
    assert call(client, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", version=draft_file(client, store, "RXG-9106")))[0] == 200


def test_who_rates_a_third_party(client, store):
    draft_file(client, store, "RXG-9106")
    refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3688"), 409, END_FILE, "By RX-AU-44 it is held by the third-party risk "
            "analyst, Kenwyn Rowe (EMP-3689).")
    refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3050"), 409, END_FILE, "field maintenance manager, does not hold")
    store.data["tp_parties"]["RXV-7"]["owner_id"] = "EMP-3689"
    refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689"), 409, END_FILE, "is the relationship owner of RXV-7", "(RX-AU-1)")
    status, out = call(client, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3688"))
    assert status == 200 and out["decision"]["rule_ids"] == ["RX-AU-44", "RX-AU-1"]


def test_a_file_with_a_gap_is_not_satisfactory(client, store):
    none = picks(store, "RXG-9106", exit_clause={"choice": "none", "quote": ""})
    draft_file(client, store, "RXG-9106", none)
    refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", picks=none), 409, END_FILE, "a gap. (RX-DD-6)")
    for reason in UNSEEN:
        refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", "satisfactory with actions", picks=none, reason=reason), 422, "",
                "to rate satisfactory with actions needs a reason")
    status, out = call(client, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", "satisfactory with actions", picks=none))
    assert status == 200 and out["file"]["status"] == "rated satisfactory with actions"


def test_a_file_of_another_entity_is_only_rated_not_satisfactory(client, store):
    chosen = picks(store, "RXG-9104")
    draft_file(client, store, "RXG-9104", chosen)
    for rating in ("satisfactory", "satisfactory with actions"):
        refused(client, store, FILE % "RXG-9104", rate(store, "RXG-9104", "EMP-3689", rating), 409, END_FILE, "does not give company number 29934518",
                f"(RX-DD-1) The file is of another entity, so RXV-6 cannot be rated {rating} on it.")
    status, out = call(client, FILE % "RXG-9104", rate(store, "RXG-9104", "EMP-3689", "not satisfactory"))
    assert status == 200 and out["decision"]["decision"] == "not satisfactory"


@pytest.mark.parametrize("other, words", [({"choice": "D9"}, "which is not one of the 6 passages"), ({"quote": "words it does not hold"}, "does not hold those words"),
                                          ({"quote": ""}, "with no words of the passage")])
def test_a_pick_that_reads_nothing_carries_no_rating(client, store, other, words):
    bad = picks(store, "RXG-9106", audit_clause=other)
    draft_file(client, store, "RXG-9106", bad)
    for rating in ("satisfactory", "satisfactory with actions", "not satisfactory"):
        refused(client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", rating, picks=bad), 409, END_FILE, words,
                "(RX-DD-5) A third party is rated once every point of its file is read.")


def test_a_rating_rests_on_a_draft_that_is_saved_and_agrees_with_the_picks(client, store):
    path, right = FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689")
    refused(client, store, path, right, 409, END_FILE, "RXG-9106 has no saved due diligence summary with version 1.")
    draft_file(client, store, "RXG-9106", RX_DD_3="out of date")
    refused(client, store, path, right, 409, END_FILE, "Version 1 marks RX-DD-3 out of date, and the records now show cited")
    # a draft written from another document has the same mark, and is not the draft of these picks
    d6 = store.data["tp_diligence_files"]["RXG-9106"]["documents"][5]
    draft_file(client, store, "RXG-9106", picks(store, "RXG-9106", audit_clause={"choice": "D6", "quote": d6["text"]}))
    refused(client, store, path, {**right, "draft_version": 2}, 409, END_FILE, "Version 2 does not rest on the picks sent: its row on RX-DD-5 does not "
            "stand on D5 alone")
    draft_file(client, store, "RXG-9106")
    refused(client, store, path, {**right, "draft_version": 3, "picks": right["picks"][:5]}, 409, END_FILE, "The answer gives no pick for it.")
    twice = [*right["picks"], {**right["picks"][0], "item": " Ownership "}]
    refused(client, store, path, {**right, "draft_version": 3, "picks": twice}, 422, "", "body.picks")
    store.data["tp_parties"]["RXV-7"]["company_number"] = "55120385"
    refused(client, store, path, {**right, "draft_version": 3}, 409, END_FILE, "Version 3 marks RX-DD-1 cited, and the records now show check the entity")
    store.data["tp_parties"]["RXV-7"]["company_number"] = "55120384"
    assert call(client, path, {**right, "draft_version": 3})[0] == 200


def test_the_words_a_summary_quotes_stand_in_the_document(client, store):
    false = "nothing of the kind was ever seen here"
    for fid, by, label, mark in (("RXG-9106", "EMP-3689", "D2", "cited"), ("RXG-9107", "EMP-3688", "D3", "out of date")):
        rule = f"RX-DD-{label[1]}"
        assert standings(review(client, fid, picks(store, fid)))[rule] == mark
        for text in (f'{label}: "{false}".', f"{label}: \u201c{false}\u201d."):
            version = draft_file(client, store, fid, says={rule: text})
            for rating in ("satisfactory", "satisfactory with actions", "not satisfactory"):
                refused(client, store, FILE % fid, rate(store, fid, by, rating, version), 409, END_FILE,
                        f'quotes "{false}", and {label} does not hold those words.')
        assert call(client, FILE % fid, rate(store, fid, by, "satisfactory with actions", draft_file(client, store, fid)))[0] == 200


@pytest.mark.parametrize("source", ["D2 of RXG-9106", "RXG-9106 D2.", "RXG-9106 (D2)", "RXG-9106 D2, accounts", "RXG-9106"])
def test_a_true_row_is_taken_in_every_form_of_its_source_and_with_a_short_figure(client, store, source):
    says = {"RX-DD-2": 'D2: "revenue of USD 5.1 million", which is above "5.1".'}
    version = draft_file(client, store, "RXG-9106", says=says, sources={"RX-DD-2": source})
    assert call(client, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", version=version))[0] == 200


def test_a_long_row_of_quotation_marks_does_not_hold_up_a_rating(client, store):
    version = draft_file(client, store, "RXG-9106", says={"RX-DD-2": long_row("D2")})
    assert took(refused, client, store, FILE % "RXG-9106", rate(store, "RXG-9106", "EMP-3689", version=version), 409, END_FILE,
                "quotes no words of D2") < 5


# ------------------------------------------------------------------ the chain, and both changes

@pytest.mark.parametrize("day", [TODAY, "2027-01-01", "2028-02-29", "2028-12-31"])
def test_from_a_request_to_the_owners_due_list(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        draft_request(client, "RXN-2106")
        party = call(client, REQUEST % "RXN-2106", accept("EMP-3689", "tier 3"))[1]["third_party"]
        words = store.data["tp_diligence_files"]["RXG-9106"]["documents"]
        lists = "/thirdparty/reassessment-lists/RXDL-7106/review"
        assert standings(read(client, lists))[party["id"]] == "overdue"
        # its due diligence file is completed
        texts = [(p["label"], p["kind"], p["document"], 10, p["text"].replace("55120384", party["company_number"])) for p in words]
        store.data["tp_diligence_files"]["RXG-9950"] = file_record(date.fromisoformat(day), "RXG-9950", party["id"], 0, texts)
        draft_file(client, store, "RXG-9950")
        status, out = call(client, FILE % "RXG-9950", rate(store, "RXG-9950", "EMP-3689"))
        assert status == 200 and out["assessment"] == {"id": "RXAS-9", "third_party_id": "RXV-9", "last_assessed_on": day,
                                                       "file_id": "RXG-9950", "rating": "satisfactory"}
        row = next(m for m in read(client, lists)["added_by_the_company"]["measures"] if m["item"] == party["id"])
        assert row["standing"] == "not due" and "It is not due for 1095 days." in row["sentence"]
        back_to_the_start(client, store, "thirdparty", day)


def test_odd_input_is_refused_and_never_an_error(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        draft_request(client, "RXN-2106")
        draft_file(client, store, "RXG-9106")
        right = rate(store, "RXG-9106", "EMP-3689")
        odd_bodies(client, store, REQUEST % "RXN-2106", accept("EMP-3689", "tier 3"), END_REQUEST, ("decided_by", "decision", "reason", "note"))
        odd_bodies(client, store, FILE % "RXG-9106", right, END_FILE, ("decided_by", "rating", "reason", "note", "picks"))
        for pick in ({"item": HALVES[0]}, {"choice": HALVES[0]}, {"quote": HALVES[0]}, {"item": "\u3164"}, {"choice": ""}, {"quote": None}, {"sure": True}):
            refused(client, store, FILE % "RXG-9106", {**right, "picks": [{**right["picks"][0], **pick}]}, 422, "", "body.picks")
        for path, body, end in ((REQUEST, accept("EMP-3689", "tier 3"), END_REQUEST), (FILE, right, END_FILE)):
            for ident in ("RXN-0", "RXG-0", "RXN-2106x", "%20", "%F0%9F%98%80"):
                refused(client, store, path % ident, body, 404, end)
        assert call(client, REQUEST % "RXN-2106", {**accept("EMP-3689", "tier 3"), "draft_version": 1.0})[0] == 200


def test_the_changes_answer_over_mcp_as_over_http(client, store):
    for path, ident, key, name, right, wrong in (
            (REQUEST, "RXN-2106", "intake_request_id", "decide_intake_request", accept("EMP-3689", "tier 3"), accept("EMP-3688", "tier 3")),
            (FILE, "RXG-9106", "file_id", "rate_third_party", rate(store, "RXG-9106", "EMP-3689"), rate(store, "RXG-9106", "EMP-3688"))):
        over_http = []
        for door in ("http", "mcp"):
            draft_request(client, "RXN-2106")
            draft_file(client, store, "RXG-9106")
            if door == "http":
                over_http = [call(client, path % ident, wrong)[1], call(client, path % ident, right)[1]]
            else:
                failed, said = mcp(client, "thirdparty", name, {key: ident, **wrong})
                assert failed and said.startswith("HTTP 409") and over_http[0] in said
                failed, said = mcp(client, "thirdparty", name, {key: ident, **right})
                assert not failed and json.loads(said) == over_http[1]
            back_to_the_start(client, store, "thirdparty")
