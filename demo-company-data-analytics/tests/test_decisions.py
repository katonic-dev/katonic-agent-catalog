"""The ground every change stands on: the helper systems/decisions.py, the rules of who decides with their reads, and what
every change of every system must refuse. The cases of each system's changes are in its own test file."""
import json
import re
from datetime import date
from typing import Annotated, ClassVar, Literal

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import AfterValidator, Field

from company_data_analytics import events
from company_data_analytics.common import make_subapp, reg
from company_data_analytics.seed import build_all
from company_data_analytics.seed_register import employee_of, management_line
from company_data_analytics.systems import decisions as D
from conftest import ALL_SYSTEMS, H, TODAY

END = "Nothing was granted."
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\u2800", "\ufeff", "\u00ad", " \u200b\t"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
NOT_WHOLE = [True, False, "1", 1.5, float("inf"), float("nan"), None, [1], {}]
NOT_A_FIGURE = [True, False, "1", float("inf"), float("-inf"), float("nan"), 10 ** 400, None, [1], {}]
NOT_AN_OBJECT = ["[]", "null", "1", '"x"', "", "{", "[{}]"]
SENT = {**H, "Content-Type": "application/json"}
# The set that holds the record a rule's holder is found on, for each change with a holder that depends on the record.
RECORDS = {"decide_access_request": "wh_access_requests", "decide_recertified_grant": "wh_recertifications",
           "confirm_field_classification": "wh_field_scans", "send_change_notice": "pi_change_notices",
           "decide_check_proposal": "pi_profiles", "close_quality_incident": "pi_quality_incidents",
           "decide_dashboard_retirement": "rp_dashboards", "sign_model_record": "mo_record_requests",
           "decide_match_pair": "ma_match_reviews", "decide_code_list_version": "ma_code_reviews",
           "publish_table_description": "ca_doc_requests"}


def refused(call, *args, **kwargs) -> str:
    """The reason of a refusal of 409, which ends with the closing sentence."""
    with pytest.raises(HTTPException) as stop:
        call(*args, **kwargs)
    assert stop.value.status_code == 409 and stop.value.detail.endswith(" " + END)
    return stop.value.detail


# ------------------------------------------------------------------ the rules of who decides, and their reads

def test_every_rule_names_people_of_the_register(store):
    d = store.data
    rules = D.authority_rules(d)
    assert D.own_request_rule(d)["id"] == "DT-AU-1" and D.own_request_rule(d)["held_by"] == []
    for i, rule in rules.items():
        assert i == rule["id"] and rule["title"] and rule["words"].rstrip(")").rstrip("0123456789").strip()
        if rule["operation_id"] is None:
            continue
        assert rule["decision"] and rule["held_by"], i
        for h in rule["held_by"]:
            fixed = h["who"].startswith(("EMP-", "title "))
            records = [{}] if fixed else d[RECORDS[rule["operation_id"]]].values()
            assert records, i
            for record in records:
                people = D.found(d, h["who"], record)
                assert people or RECORDS[rule["operation_id"]] in ("rp_dashboards", "mo_record_requests"), (i, h, record.get("id"))
                assert all(employee_of(d, e) for e in people), (i, h, record.get("id"))


def test_the_words_of_a_rule_name_rules_that_the_system_holds(store):
    d = store.data
    held = {i for records in d.values() if isinstance(records, dict) for i in records}
    for i, rule in D.authority_rules(d).items():
        assert not re.search(r"\b[A-Z]+- ", rule["words"]), i
        named_here = re.findall(r"\b[A-Z]+-[A-Z0-9-]*[0-9]", rule["words"])
        assert set(named_here) <= held and (named_here or rule["operation_id"] is None), (i, named_here)


def test_every_change_is_named_by_a_rule_and_decides_in_its_words(client, store):
    rules = D.authority_rules(store.data).values()
    for _, _, op, body, _ in changes(client):
        mine = [r for r in rules if r["operation_id"] == op["operationId"]]
        assert mine, f"{op['operationId']}: no rule says who decides"
        assert "decided_by" in body["required"], op["operationId"]
        words = body["properties"].get("decision", {}).get("enum")
        if words:
            assert set(words) == {w for r in mine for w in r["decision"]}, op["operationId"]


@pytest.mark.parametrize("system, ids", [
    ("warehouse", [11, 12, 13, 14, 15]), ("pipelines", [21, 22, 23, 24]), ("reporting", [31]), ("models", [41]),
    ("masterdata", [51, 52]), ("catalogue", [61, 62])])
def test_each_system_reads_its_rules_after_the_one_for_every_change(client, store, system, ids):
    r = client.get(f"/{system}/authority-rules", headers=H)
    body = r.json()
    assert r.status_code == 200 and [x["id"] for x in body["items"]] == [f"DT-AU-{n}" for n in [1, *ids]]
    assert body["count"] == len(ids) + 1 and "DT-AU-1 stands for every change." in body["sentence"]
    for item in body["items"]:
        assert {k: v for k, v in item.items() if k != "held_now"} == D.authority_rules(store.data)[item["id"]]
        assert [h["employee_id"] for h in item["held_now"]] == [h["who"] for h in item["held_by"] if h["who"].startswith("EMP-")]
        assert all(h["title"] == employee_of(store.data, h["employee_id"])["title"] for h in item["held_now"])
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": f"get_{system}_authority_rules", "arguments": {}}}
    said = client.post(f"/{system}/mcp", headers=H, json=call).json()["result"]
    assert not said.get("isError") and json.loads(said["content"][0]["text"])["items"] == body["items"]
    assert client.get(f"/{system}/authority-rules").status_code == 401
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_the_rules_on_access_name_the_approvers_of_the_access_policy(store):
    d = store.data
    for policy in d["wh_access_policy"].values():
        beyond = [e for h in d["wh_authority_rules"]["DT-AU-12"]["held_by"] if h["when"] == f"the table is {policy['classification']}"
                  for e in D.found(d, h["who"], {})]
        assert beyond == policy["approvers"], policy["id"]


# ------------------------------------------------------------------ the records the changes of several systems stand on

def test_the_two_tables_of_customer_service_and_the_check_on_one_of_them(client):
    for table, described, checks in (("DTT-24", True, ["DTN-5"]), ("DTT-25", False, [])):
        held = client.get(f"/catalogue/tables/{table}", headers=H).json()
        assert bool(held["description"]) is bool(held["described_on"]) is described and held["certified"] is False
        assert (held["owner_id"], held["steward_id"]) == ("EMP-3043", "EMP-3737")
        monitors = client.get("/pipelines/monitors", headers=H).json()["items"]
        assert [m["id"] for m in monitors if m["table_id"] == table] == checks


COPIED = {"access-recertification": ("wh_recertifications", "DTRT-501"), "field-scan": ("wh_field_scans", "DTPF-401"),
          "change-notice": ("pi_change_notices", "DTCN-701"), "column-profile": ("pi_profiles", "DTQ-501"),
          "retirement-review": ("rp_retirement_reviews", "DTRV-301"), "model-record": ("mo_record_requests", "DTMD-701"),
          "code-list-review": ("ma_code_reviews", "DTRL-601"), "match-review": ("ma_match_reviews", "DTMB-301"),
          "table-to-document": ("ca_doc_requests", "DTDR-401")}


@pytest.mark.parametrize("kind", COPIED)
def test_an_arrival_that_copies_a_record_carries_no_decision_of_it(store, kind):
    name, source = COPIED[kind]
    records = store.data[name]
    start = build_all(date.fromisoformat(TODAY))[name][source]
    same = dict(decided_by="EMP-3723", held_as="data governance lead", rule_ids=["DT-AU-21"])
    D.decide(store, records[source], decision="keep", **same)
    D.decide(store, records[source], decision="keep", field="item_decisions", item="ITEM-1", items=["ITEM-1"], **same)
    assert records[source]["status"] == "decided"
    first = records[events.simulate(store, kind)["item_id"]]
    assert first.keys() == start.keys() and first["status"] == start["status"] != "decided"
    for value in first.values():
        if isinstance(value, list):
            value.append("changed by the test")
    second = records[events.simulate(store, kind)["item_id"]]
    assert "changed by the test" not in json.dumps(second) + json.dumps(records[source])


def test_an_arrival_leaves_out_what_is_merged_or_retired_and_gives_the_description_held_now(store):
    d = store.data
    d["ma_records"]["DTMR-2"]["merged_into"] = "DTMR-1"
    d["rp_dashboards"]["DTB-9"]["retired_on"] = TODAY
    d["ca_tables"]["DTT-14"].update(description="One row for each day, region and channel.", described_on=TODAY)
    review = events.simulate(store, "match-review")["item_id"]
    assert [p["id"] for p in d["ma_match_pairs"].values() if p["review_id"] == review] == ["DTMP-2-901", "DTMP-3-901"]
    assert d["rp_retirement_reviews"][events.simulate(store, "retirement-review")["item_id"]]["dashboards"] == ["DTB-1", "DTB-5", "DTB-8", "DTB-10"]
    request = d["ca_doc_requests"][events.simulate(store, "table-to-document")["item_id"]]
    assert (request["description"], request["described_on"]) == ("One row for each day, region and channel.", TODAY)


# ------------------------------------------------------------------ the helper

def test_a_holder_is_found_by_id_by_title_by_a_field_and_by_a_field_of_a_named_record(store):
    d = store.data
    request, incident = d["wh_access_requests"]["DTY-801"], d["pi_quality_incidents"]["DTI-401"]
    assert D.found(d, "EMP-3018", {}) == ["EMP-3018"]
    assert D.found(d, "title data scientist", {}) == ["EMP-3730", "EMP-3736"]
    assert D.found(d, "requested_by", request) == ["EMP-3039"]
    assert D.found(d, "owner_id of ca_tables of table_id", request) == ["EMP-3350"]
    assert D.found(d, "owner_id of pi_pipelines of pipeline_id of pi_monitors of monitor_id", incident) == ["EMP-3726"]
    assert D.found(d, "owner_id of ca_tables of table_id", {}) == [] == D.found(d, "owner_id of ca_tables of table_id", {"table_id": "DTT-99"})


def test_the_role_is_held_or_the_refusal_names_who_holds_it(store):
    d = store.data
    request = d["wh_access_requests"]["DTY-801"]
    assert D.must_hold(d, "DT-AU-11", request, "EMP-3350", END) == "data owner"
    assert D.must_hold(d, "DT-AU-12", request, "EMP-3731", END, roles=("privacy steward",)) == "privacy steward"
    said = refused(D.must_hold, d, "DT-AU-11", request, "EMP-3723", END)
    assert said == ("Sidony Polwhele (EMP-3723), data governance lead, does not hold this decision. By DT-AU-11 it is held by the "
                    f"data owner, Wilhelmina Corrow (EMP-3350). {END}")
    assert "held by nobody the records name" in refused(D.must_hold, d, "DT-AU-31", d["rp_dashboards"]["DTB-6"], "EMP-3728", END, roles=("dashboard owner",))


def test_nobody_decides_on_their_own_request(store):
    d, words = store.data, {"requested_by": "asked for DTY-801"}
    request = d["wh_access_requests"]["DTY-801"]
    D.not_own(d, request, words, "EMP-3018", END)
    said = refused(D.not_own, d, request, words, "EMP-3039", END, "The line manager decides.")
    assert "(EMP-3039) asked for DTY-801, and nobody decides on their own request (DT-AU-1). The line manager decides. " in said


PERSONAL = {"DT-AU-11": None, "DT-AU-12": ("privacy steward",)}


def seats(held) -> list:
    return [(s["employee_id"], s["as"], s["rule_ids"]) for s in held]


def test_every_approval_a_case_needs_is_listed_with_the_person_who_gives_it(store):
    d = store.data
    request = {"id": "DTY-1", "table_id": "DTT-24"}
    owner, steward = ("EMP-3043", "data owner", ["DT-AU-11"]), ("EMP-3731", "privacy steward", ["DT-AU-12"])
    assert seats(D.deciders(d, request, PERSONAL)) == [owner, steward]
    assert seats(D.deciders(d, request, {**PERSONAL, "DT-AU-13": None})) == [owner, steward, ("EMP-3723", "data governance lead", ["DT-AU-13"])]
    # one person named by two rules decides once, for both
    ledger = {"id": "DTY-2", "table_id": "DTT-15"}
    assert seats(D.deciders(d, ledger, {"DT-AU-11": None, "DT-AU-12": ("data governance lead",), "DT-AU-13": None}))[1:] == [
        ("EMP-3723", "data governance lead", ["DT-AU-12", "DT-AU-13"])]
    # a role nobody holds stays, and is never taken as decided
    held = D.deciders(d, {"id": "DTY-3", "table_id": "DTT-99"}, PERSONAL)
    assert held[0]["employee_id"] is None and D.still_to_decide(held, {"approvals": [{"decided_by": "EMP-3731"}]}) == held[:1]
    assert "held by the data owner, whom the records do not name and the privacy steward, Delen" in refused(D.must_decide, d, held, "EMP-3018", END)
    assert "held by nobody the records name" in refused(D.must_decide, d, [], "EMP-3018", END)


def test_the_line_manager_stands_in_for_a_person_on_their_own_request(store):
    d = store.data
    request = {"id": "DTY-1", "table_id": "DTT-24"}
    held = D.deciders(d, request, PERSONAL, own=("EMP-3731",))
    assert seats(held)[1] == ("EMP-3723", "line manager of the privacy steward", ["DT-AU-12", "DT-AU-1"])
    assert D.must_decide(d, held, "EMP-3723", END)["stands_in_for"] == "EMP-3731"
    assert refused(D.must_decide, d, held, "EMP-3731", END) == (
        "Delen Trezise (EMP-3731) would decide on their own request, and nobody does (DT-AU-1). It is decided by the line manager "
        f"of the privacy steward, Sidony Polwhele (EMP-3723). {END}")
    # the line manager decides in another role already: two approvals are never one person's
    held = D.deciders(d, request, {**PERSONAL, "DT-AU-13": None}, own=("EMP-3731",))
    assert [s["employee_id"] for s in held] == ["EMP-3043", "EMP-3720", "EMP-3723"]
    # nobody is above the head of the company
    top = management_line(d, "EMP-3731")[-1]["id"]
    held = D.deciders(d, {"id": "X-1", "owner_id": top}, {"DT-AU-14": None}, own=(top,))
    assert held[0]["employee_id"] is None
    assert "whom the records do not name" in refused(D.must_decide, d, held, top, END)
    # the rules themselves are as they were
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_person_gives_one_approval_and_the_others_are_still_to_come(store):
    d = store.data
    record = d["wh_access_requests"]["DTY-803"]
    held = D.deciders(d, record, PERSONAL)
    D.given_once(d, record, "EMP-3350", END)
    D.decide(store, record, decision="approve", decided_by="EMP-3350", held_as="data owner", rule_ids=["DT-AU-11"], field="approvals", one_of_several=True)
    assert [s["employee_id"] for s in D.still_to_decide(held, record)] == ["EMP-3731"]
    assert refused(D.given_once, d, record, "EMP-3350", END) == f"Wilhelmina Corrow (EMP-3350) already decided on DTY-803, on 30 Nov 2026: approve. {END}"
    D.given_once(d, record, "EMP-3731", END)
    D.given_once(d, record, "EMP-3350", END, item="DTB-9")
    D.decide(store, record, decision="retire", decided_by="EMP-3350", held_as="BI lead", rule_ids=["DT-AU-31"], field="approvals", item="DTB-9")
    assert "already decided on DTB-9 in DTY-803" in refused(D.given_once, d, record, "EMP-3350", END, item="DTB-9")
    assert len(D.still_to_decide(held, record, item="DTB-9")) == 1


def test_the_record_is_decided_once_every_item_has_a_decision(store):
    record = store.data["wh_recertifications"]["DTRT-501"]
    was, same = record["status"], dict(decided_by="EMP-3151", held_as="data owner", rule_ids=["DT-AU-14"], field="grant_decisions", items=["DTGR-1", "DTGR-2"])
    D.decide(store, record, decision="keep", item="DTGR-1", **same)
    assert record["status"] == was
    D.decide(store, record, decision="revoke", item="DTGR-2", **same)
    assert record["status"] == "decided"


def test_a_record_whose_last_open_item_is_closed_elsewhere_is_decided():
    records = [{"id": "DTRT-1", "status": "open", "left": []}, {"id": "DTRT-2", "status": "open", "left": ["DTGR-1"]},
               {"id": "DTRT-3", "status": "decided", "left": []}, {"id": "DTRT-4", "status": "open", "left": []}]
    said = D.decided_elsewhere(records, lambda r: r["left"])
    assert said == " DTRT-1 and DTRT-4 have nothing left to decide, so the status of each is decided."
    assert [r["status"] for r in records] == ["decided", "open", "decided", "decided"]
    assert D.decided_elsewhere(records, lambda r: r["left"]) == ""


def test_a_decision_is_written_in_one_shape_and_made_once(store):
    d = store.data
    record = d["wh_access_requests"]["DTY-801"]
    D.once(d, record, END)
    made = D.decide(store, record, decision="decline", decided_by="EMP-3350", held_as="data owner", rule_ids=["DT-AU-11"], reason="No need for it.")
    assert record["decision"] == made == {"decision": "decline", "decided_by": "EMP-3350", "decided_on": TODAY, "as": "data owner",
                                          "rule_ids": ["DT-AU-11"], "draft_version": None, "reason": "No need for it.", "note": None}
    assert re.fullmatch(r"A decision is already recorded on DTY-801, by .+ \(EMP-3350\) on 30 Nov 2026: decline\. " + re.escape(END),
                        refused(D.once, d, record, END))
    same = dict(decided_by="EMP-3151", held_as="data owner", rule_ids=["DT-AU-14"], field="grant_decisions")
    D.decide(store, record, decision="keep", item="DTGR-10", **same)
    D.once(d, record, END, field="grant_decisions", item="DTGR-1")
    assert "recorded on DTGR-10 in DTY-801" in refused(D.once, d, record, END, field="grant_decisions", item="DTGR-10")
    D.decide(store, record, decision="keep", item="DTGR-1", **same)
    D.decide(store, record, decision="approve", decided_by="EMP-3723", held_as="data governance lead", rule_ids=["DT-AU-13"], field="signed", one_of_several=True)
    assert [x["item"] for x in record["grant_decisions"]] == ["DTGR-10", "DTGR-1"] and "item" not in record["signed"][0]


def measure(item, standing):
    return {"item": item, "title": "Title", "standing": standing, "sentence": f"The sentence on {item}.", "source": "-"}


def draft(*rows, version=2):
    return {"version": version, "rows": [{"item": i, "mark": m, "what_the_records_show": t, "source": s} for i, m, t, s in rows]}


def test_a_draft_is_found_by_its_version(store):
    record = {"id": "DTY-801", "preparation_drafts": [draft(version=1), draft(version=2)]}
    assert D.saved_draft(record, "preparation_drafts", 2, "preparation", END)["version"] == 2
    assert "DTY-801 has no saved preparation with version 3. The saved versions are 1 and 2." in refused(
        D.saved_draft, record, "preparation_drafts", 3, "preparation", END)
    assert "None is saved." in refused(D.saved_draft, {"id": "DTY-801"}, "preparation_drafts", 1, "preparation", END)


def test_a_draft_agrees_only_when_every_row_shows_the_present_standing():
    measures = [measure("R-1", "met"), measure("R-10", "missing"), measure("R-1.2", "met"), measure("Untagged", "met")]
    rows = [("R-1 Title", "met", "x", "-"), ("r-10", "missing", "x", "-"), ("R-1.2: Title", "met", "x", "-"), ("Untagged  cost", "met", "x", "-")]
    D.draft_agrees(draft(*rows), measures, END)
    said = refused(D.draft_agrees, draft(rows[0], ("R-10 Title", "met", "x", "-"), *rows[2:]), measures, END)
    assert said == f"Version 2 marks R-10 met, and the records now show missing: The sentence on R-10. {END}"
    assert "has no row on R-10, and the records now show missing" in refused(D.draft_agrees, draft(rows[0], *rows[2:]), measures, END)
    assert 'has a row on "R-11 Title", which the system does not measure here' in refused(
        D.draft_agrees, draft(*rows, ("R-11 Title", "met", "x", "-")), measures, END)
    assert "marks R-1 missing" in refused(D.draft_agrees, draft(*rows, ("R-1 again", "missing", "x", "-")), measures, END)
    stale = draft(rows[0], ("R-10", "met", "x", "-"))
    D.draft_agrees(stale, measures, END, item="R-1")
    refused(D.draft_agrees, stale, measures, END, item="R-10")
    refused(D.draft_agrees, stale, measures, END, item="R-1.2")


def test_the_words_a_draft_quotes_stand_in_the_note_it_names():
    def fault(quote, text, missing):
        return None if quote in text else missing

    entries = {"N1": 'The client says "expired".', "N2": "Renewed it."}
    good = ("DT-RS-1 Cause", "proposed", 'N1 of 28 Nov 2026 at 09:00: "client says "expired"".', "ZZT-1 n1")
    assert D.quotes_hold(draft(good, ("DT-RS-4", "met", "In time.", "ZZT-1")), entries, END, fault) == {
        "DT-RS-1 Cause": {"note": "N1", "quote": 'client says "expired"'}}
    for text, source, said in (('N2: "Replaced it"', "ZZT-1 N2", 'quotes "Replaced it", and N2 does not hold those words.'),
                               ('N7: "Renewed it"', "ZZT-1 N7", 'rests on "ZZT-1 N7", which is not one of the 2 notes'),
                               ("Renewed it", "ZZT-1 N2", "quotes no words of N2"), ('"Renewed it"', "-", 'rests on "-"')):
        assert said in refused(D.quotes_hold, draft(("DT-RS-2", "proposed", text, source)), entries, END, fault)


def test_a_read_called_through_its_route_measures_as_over_http(app, client):
    subs = {r.path: r.app for r in app.routes if getattr(r, "path", "") in ("/warehouse", "/catalogue")}
    over_http = client.get("/warehouse/access-requests/DTY-801/review", headers=H).json()
    assert {"demo_data": True, **D.measured(subs["/warehouse"], "get_access_request_review", "DTY-801")} == over_http
    with pytest.raises(HTTPException) as stop:
        D.measured(subs["/warehouse"], "get_access_request_review", "DTY-9999")
    assert stop.value.status_code == 404
    picks = [D.Pick(item="grain", choice="one row per Day, Region and Channel", quote="GROUP BY OrderDate, Region, Channel")]
    over_http = client.get("/catalogue/doc-requests/DTDR-401/doc-review", headers=H, params={"answer": D.answer_of(picks)}).json()
    assert {"demo_data": True, **D.measured(subs["/catalogue"], "get_table_doc_review", "DTDR-401", answer=D.answer_of(picks))} == over_http
    assert over_http["added_by_the_company"]["standing_by_item"]["DT-TD-2"] == "proposed"


# ------------------------------------------------------------------ the fields of a change, on a change of the test's own

class OwnerRow(D.RowBody):
    asset_id: D.RecordId = Field(..., description="The asset.")
    owner_id: D.StaffId


class TrialBody(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    decision: Literal["approve", "send back"] = Field(..., description="The decision.")
    title: D.Text = Field(..., description="A title.")
    draft_version: D.Version
    ends_on: D.Day = Field("2026-12-31", description="The last day.")
    sent_at: D.Minute = Field("2026-11-30T10:00", description="The time.")
    seats: D.Whole = Field(1, description="The seats.")
    at: D.Clock = Field("09:00", description="The time of the day.")
    limit: D.Figure = Field(1.0, ge=0, le=100, description="The limit.")
    owners: Annotated[list[OwnerRow], AfterValidator(D.each_once("asset_id"))] = Field(default_factory=list, description="The owners.")
    picks: D.Picks = Field(default_factory=list)
    reason: D.Reason = ""
    note: D.Note = ""


@pytest.fixture()
def trial(app) -> TestClient:
    """A system with one change, built from the helper, on the access requests of the store."""
    ctx = app.state.ctx
    sub: FastAPI = make_subapp(ctx, key="trial", title="Trial", summary_line="Trial", description="A trial.")

    def decide_trial(request_id: str, body: TrialBody):
        d = ctx.store.data
        record = D.record_or_404(d["wh_access_requests"], "access request", request_id, END)
        D.person_or_404(d, body.decided_by, END)
        return {"applied": True, "decision": D.decide(ctx.store, record, decision=body.decision, decided_by=body.decided_by,
                held_as="", rule_ids=[], reason=body.reason, note=body.note, sent=body.model_dump())}

    reg(sub, "post", "/requests/{request_id}/decision", "decide_trial", "Decide a trial (change)", "A trial.")(decide_trial)
    return TestClient(sub, raise_server_exceptions=False)


RIGHT = {"decided_by": "EMP-3018", "decision": "approve", "title": "A title", "draft_version": 1}
PATH = "/requests/DTY-801/decision"


def send(client, path, body) -> tuple:
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    assert r.json()["applied"] is (r.status_code == 200), r.text
    return r.status_code, r.json().get("detail") or r.json()["decision"]


def test_the_fields_take_what_they_say(trial):
    for extra, field, kept in (({"decided_by": " emp-3018 "}, "decided_by", "EMP-3018"), ({"draft_version": 1.0}, "draft_version", 1),
                               ({"decision": "Send Back", "reason": "No way back out."}, "decision", "send back"),
                               ({"ends_on": "2028-02-29"}, "ends_on", "2028-02-29"), ({"reason": "ten chars."}, "reason", "ten chars."),
                               # a year below 1000 is written with its zeros, and is taken as written on every system
                               ({"ends_on": "0001-01-01"}, "ends_on", "0001-01-01"), ({"ends_on": "0999-12-31"}, "ends_on", "0999-12-31"),
                               ({"ends_on": "9999-12-31"}, "ends_on", "9999-12-31"),
                               ({"sent_at": "0001-01-01T00:00"}, "sent_at", "0001-01-01T00:00"),
                               ({"title": "caf\u00e9 \U0001f600"}, "title", "caf\u00e9 \U0001f600"), ({"seats": 2.0}, "seats", 2),
                               ({"at": "23:59"}, "at", "23:59"), ({"limit": 5}, "limit", 5.0), ({"limit": 100}, "limit", 100.0),
                               ({"owners": [{"asset_id": " dtb-6 ", "owner_id": "emp-3018"}]}, "owners", [{"asset_id": "DTB-6", "owner_id": "EMP-3018"}]),
                               ({"picks": [{"item": "grain", "choice": "none"}]}, "picks", [{"item": "grain", "choice": "none", "quote": ""}]),
                               *(({"note": b, "reason": b}, "note", "") for b in BLANKS)):
        status, made = send(trial, PATH, {**RIGHT, **extra})
        assert status == 200 and made["sent"][field] == kept, (extra, made)
    assert made["note"] is None and made["reason"] is None


def test_the_fields_refuse_what_they_do_not_take_and_change_nothing(trial, store):
    bad = [("title", x) for x in BLANKS + HALVES + [None, 5]] + [("note", x) for x in HALVES] + [("reason", x) for x in HALVES]
    bad += [("reason", x) for x in ("ok", "too short", "a         b", "short\u200b\u200b\u200b\u200b\u200b\u200b", "a\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164")]
    bad += [("decided_by", x) for x in (*BLANKS, *HALVES, "Kit Sandercock", "EMP-301", "EMP-30188", "EMP-\u0663\u0660\u0661\u0668", "EMP-3018\nx", 3018, None)]
    bad += [(f, x) for f in ("draft_version", "seats") for x in (*NOT_WHOLE, 0, -1)] + [("decision", x) for x in ("refuse", "", None, 1)]
    bad += [("ends_on", x) for x in ("2026-02-29", "2026-13-01", "2026-1-5", "30 Nov 2026", "2026-11-30T10:00", "", 5, None, "\u0662026-11-30", *HALVES)]
    bad += [("ends_on", x) for x in ("0000-01-01", "02026-11-30", "2026-11-30 ", " 2026-11-30", "2026-11-30\n", "\uff12026-11-30", "2026/11/30",
                                     "20261130", "1-01-01", "999-12-31")]
    bad += [("sent_at", x) for x in ("2026-11-30T24:00", "2026-11-30T10:60", "2026-11-30 10:00", "2026-11-30T10:00:00", "10:00", "")]
    bad += [("sent_at", x) for x in ("2026-11-30t10:00", "2026-11-30T1:00", "0000-01-01T00:00", "2026-11-30T10:00 ", "1-01-01T00:00")]
    bad += [("at", x) for x in ("24:00", "10:60", "9:30", "0930", "10:00:00", "", 930, None, *HALVES)]
    bad += [("limit", x) for x in (*NOT_A_FIGURE, -0.1, 100.1)]
    row, pick = {"asset_id": "DTB-6", "owner_id": "EMP-3018"}, {"item": "grain", "choice": "none", "quote": "x"}
    bad += [("owners", x) for x in ([row, {**row, "asset_id": "dtb-6 "}], [{**row, "name": "x"}], [{"asset_id": "DTB-6"}], [None], None, "DTB-6", row)]
    bad += [("picks", x) for x in ([pick, {**pick, "item": "Grain"}], [{**pick, "mark": "x"}], [[]], {}, None)]
    bad += [("owners", [{**row, f: x}]) for f in row for x in (*BLANKS, *HALVES, None, 5)] + [("picks", [{**pick, f: x}]) for f in pick for x in HALVES]
    for field, value in bad:
        status, said = send(trial, PATH, {**RIGHT, field: value})
        assert status == 422 and f"body.{field}" in said, (field, ascii(value), said)
    status, said = send(trial, PATH, {**RIGHT, "decision": "send back"})
    assert status == 422 and "to send back needs a reason. Nothing was changed." in said
    assert send(trial, PATH, {**RIGHT, "decision": "send back", "reason": "\u3164"})[0] == 422
    assert send(trial, PATH, {**RIGHT, "role": "data governance lead"})[0] == 422
    for body in NOT_AN_OBJECT:
        assert send(trial, PATH, body)[0] == 422, body
    assert send(trial, "/requests/DTY-9999/decision", RIGHT) == (
        404, f"No access request with id DTY-9999. The system holds no access request with that id. {END}")
    assert send(trial, PATH, {**RIGHT, "decided_by": "EMP-9999"}) == (
        404, f"No employee with id EMP-9999. The register holds no person with that id. {END}")
    assert store.data == build_all(date.fromisoformat(TODAY))


# ------------------------------------------------------------------ every change of every system

def changes(client) -> list:
    """Every change served: its system, its path with the example ids of its description, the operation, its body with
    every form written out, and the example of each argument of the path."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()

        def written_out(form):
            if isinstance(form, list):
                return [written_out(x) for x in form]
            if not isinstance(form, dict):
                return form
            if "$ref" in form:
                return written_out(doc["components"]["schemas"][form["$ref"].split("/")[-1]])
            form = {k: written_out(v) for k, v in form.items()}
            return {**form.pop("allOf")[0], **form} if len(form.get("allOf", [])) == 1 else form

        for path, item in doc["paths"].items():
            for op in item.values():
                if op["x-effect"] != "change":
                    continue
                ids = {p["name"]: re.search(r"for example ([\w-]+)", p["description"]).group(1) for p in op["parameters"]}
                for name, example in ids.items():
                    path = path.replace("{" + name + "}", example)
                body = written_out(op["requestBody"]["content"]["application/json"]["schema"])
                out.append((system, f"/{system}" + path.removeprefix(f"/{system}"), op, body, ids))
    return out


def a_value(form: dict):
    if "enum" in form:
        return form["enum"][0]
    if form["type"] == "array":
        return [a_value(form["items"])]
    if form["type"] == "object":
        return {f: a_value(x) for f, x in form["properties"].items()}
    if "EMP-" in form.get("pattern", ""):
        return "EMP-3018"
    return {"integer": 1, "number": 1.0, "string": form.get("example") or "A text of some length"}[form["type"]]


def out_of_form(form: dict, required: bool) -> list:
    """Values a field of this form must refuse."""
    if form["type"] == "string":
        return HALVES + [None, [], {}] + (BLANKS if required and "enum" not in form else [])
    if form["type"] == "array":
        row = a_value(form["items"])
        rows = [[row, row], [None], None, "x", {}]
        if isinstance(row, dict):
            rows += [[{**row, "unknown": "x"}]] + [[{**row, f: bad}] for f, x in form["items"]["properties"].items()
                                                   for bad in out_of_form(x, f in form["items"].get("required", []))]
        return rows
    return {"integer": NOT_WHOLE, "number": NOT_A_FIGURE}[form["type"]]


def right_form(body: dict) -> dict:
    """A body whose every field has its form. Whether the rules allow it is another question."""
    return {**{f: a_value(form) for f, form in body["properties"].items()}, "decided_by": "EMP-3018"}


def test_every_change_refuses_a_body_out_of_form_and_changes_nothing(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body, ids in changes(client):
            name, right = op["operationId"], right_form(body)
            for sent in NOT_AN_OBJECT + [{}, {**right, "role": "data governance lead"}]:
                assert send(client, path, sent)[0] == 422, (name, sent)
            for field, form in body["properties"].items():
                assert form.get("description"), (name, field)
                for value in out_of_form(form, field in body["required"]):
                    status, said = send(client, path, {**right, field: value})
                    assert status == 422 and f"body.{field}" in said, (name, field, ascii(value), said)
                if form["type"] == "integer":
                    r = client.post(path, headers=SENT, content=json.dumps({**right, field: 10 ** 400}))
                    assert r.status_code < 500 and r.json()["applied"] is False, (name, field, r.text[:200])
                if form["type"] == "string":
                    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": {**ids, **right, field: HALVES[0]}}}
                    r = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(call)).json()["result"]
                    assert r["isError"] and r["content"][0]["text"].startswith("HTTP 422"), (name, field, r)
            assert store.data == start, name


def test_every_change_refuses_a_record_and_a_person_that_are_not_held(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body, _ in changes(client):
            right = right_form(body)
            first = re.search(r"[A-Z]{2,4}-[0-9A-Z-]+", path).group(0)
            for wrong, sent, named in ((path.replace(first, "ZZZ-0"), right, "ZZZ-0"), (path, {**right, "decided_by": "EMP-9999"}, "EMP-9999")):
                status, said = send(client, wrong, sent)
                assert status == 404 and named in said, (op["operationId"], status, said)
                assert re.search(r"Nothing was \w+\.$", said), (op["operationId"], said)
            assert store.data == start, op["operationId"]


def test_the_description_of_every_change_names_its_refusals(client):
    for _, _, op, _, _ in changes(client):
        assert all(code in op["description"] for code in ("422", "404", "409")), op["operationId"]
        assert re.search(r"Nothing was \w+\.$", op["description"]), op["operationId"]
