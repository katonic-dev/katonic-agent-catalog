"""What every change made by a named member of staff stands on: a reset that puts back a nested record, the staff who
decide, the decision rules, and the shared functions of systems/decisions.py, tried on an operation made for the test."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import Field

from conftest import ALL_SYSTEMS, H, TODAY, make_env
from uni_demo.app import create_app
from uni_demo.common import ForgivingModel, make_subapp, reg
from uni_demo.seed import build_all
from uni_demo.seed_records import staff_of
from uni_demo.systems import decisions as dc

TODAY_D = date.fromisoformat(TODAY)
RULE_SETS = {"rc_decision_rules": ("RDR", 8), "fn_decision_rules": ("FDR", 6), "ad_decision_rules": ("ADR", 5),
             "tt_decision_rules": ("TDR", 7)}
OPERATIONS = {
    "decide_extension_request": ("rc_decision_rules", ("extensions officer",)),
    "decide_module_registration": ("rc_decision_rules", ("registry officer",)),
    "record_sponsor_report": ("rc_decision_rules", ("sponsor compliance officer",)),
    "post_bank_payment": ("fn_decision_rules", ("student finance officer",)),
    "credit_notified_award": ("fn_decision_rules", ("student finance officer",)),
    "send_finance_enquiry_reply": ("fn_decision_rules", ("student finance officer",)),
    "settle_withdrawal": ("fn_decision_rules", ("student finance officer", "student finance manager")),
    "reverse_account_entry": ("fn_decision_rules", ("student finance manager",)),
    "decide_conditional_offer": ("ad_decision_rules", ("admissions officer",)),
    "award_transfer_credit": ("ad_decision_rules", ("registrar",)),
    "move_timetable_event": ("tt_decision_rules", ("timetabling officer",)),
    "publish_timetable": ("tt_decision_rules", ("timetabling officer",)),
    "change_exam_booking": ("tt_decision_rules", ("exams officer",)),
}
BLANKS = ["", "   ", "\t\n", "\u00a0", "\u200b \ufeff", "\u3164", "\u2800 \u115f\u1160", "\uffa0", "\u0301 \ufe0f"]


# ------------------------------------------------------------------ the reset
def objects(value, found=None) -> dict:
    """Every list and dict inside a value, by identity."""
    found = {} if found is None else found
    if isinstance(value, (dict, list)) and id(value) not in found:
        found[id(value)] = value
        for child in (value.values() if isinstance(value, dict) else value):
            objects(child, found)
    return found


def spoil(data: dict) -> None:
    """Change every list and dict the data holds, at every depth."""
    for value in objects(data).values():
        if isinstance(value, list):
            value.append("changed by the test")
        else:
            value["changed by the test"] = True


def test_two_builds_share_no_object():
    first, second = build_all(TODAY_D), build_all(TODAY_D)
    assert not set(objects(first)) & set(objects(second))


def test_a_full_reset_puts_back_a_change_at_every_depth(client, store):
    spoil(store.data)
    assert client.post("/admin/reset", headers=H).json()["applied"] is True
    assert store.data == build_all(TODAY_D) and "changed by the test" not in json.dumps(store.data)
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_a_system_put_back_puts_back_its_nested_change_and_leaves_the_rest(client, store):
    store.data["tt_timetables"]["TTB-5602"]["events"][0]["room_id"] = "changed by the test"
    store.note_writes("timetabling")
    store.data["rc_module_history"][next(iter(store.data["rc_module_history"]))]["changed by the test"] = True
    store.note_writes("records")
    assert client.post("/admin/reset/timetabling", headers=H).json()["put_back"] == ["tt_timetables"]
    assert store.data["tt_timetables"] == build_all(TODAY_D)["tt_timetables"]
    assert "changed by the test" in json.dumps(store.data["rc_module_history"])


# ------------------------------------------------------------------ the staff and the rules
def test_each_office_that_decides_is_held_by_one_member_of_staff(client):
    for ident, role in (("STF-415", "registry officer"), ("STF-416", "sponsor compliance officer"),
                        ("STF-417", "exams officer"), ("STF-418", "registrar"), ("STF-419", "student finance manager")):
        items = client.get("/records/staff", params={"role": role}, headers=H).json()["items"]
        assert [x["id"] for x in items] == [ident], role


@pytest.mark.parametrize("name", RULE_SETS)
def test_the_decision_rules_are_whole_and_in_order(name):
    prefix, count = RULE_SETS[name]
    rules = build_all(TODAY_D)[name]
    assert list(rules) == [f"{prefix}-{n}" for n in range(1, count + 1)]
    assert all(r["id"] == i and r["title"] and r["words"].endswith(".") for i, r in rules.items())


@pytest.mark.parametrize("operation", OPERATIONS)
def test_the_rules_name_the_roles_of_each_operation_and_the_register_holds_them(operation):
    data = build_all(TODAY_D)
    rule_set, roles = OPERATIONS[operation]
    assert dc.roles_of(data, rule_set, operation) == roles
    held = {s["role"] for s in data["rc_staff"].values()}
    assert set(roles) <= held
    with pytest.raises(KeyError):
        dc.roles_of(data, rule_set, "no_such_operation")


@pytest.mark.parametrize("system, name", [("records", "rc_decision_rules"), ("finance", "fn_decision_rules"),
                                          ("admissions", "ad_decision_rules"), ("timetabling", "tt_decision_rules")])
def test_each_system_gives_its_decision_rules_and_its_page_carries_them(client, store, system, name):
    held = list(store.data[name].values())
    assert client.get(f"/{system}/decisions/rules", headers=H).json()["items"] == held
    page = (Path(__file__).resolve().parent.parent / "scenarios" / f"{system}.md").read_text(encoding="utf-8")
    for r in held:
        assert f"| {r['id']} | {r['title']} | {r['words']} |" in page, r["id"]


def test_the_student_finance_officer_has_a_limit_on_a_refund():
    assert build_all(TODAY_D)["fn_decision_rules"]["FDR-5"]["limits"] == {"student finance officer": 1000.0}


def test_a_granted_extension_request_is_not_an_open_one(client, store):
    def open_requests():
        measures = client.get("/records/advising/ADA-7904/review", headers=H).json()["added_by_the_university"]["measures"]
        return next(m for m in measures if m["item"] == "ADB-4")["sentence"]
    assert "EXR-5405" in open_requests()
    store.data["rc_extension_requests"]["EXR-5405"]["status"] = "granted"
    assert "EXR-5405" not in open_requests()


# ------------------------------------------------------------------ the shared functions
def refusal(call, *args, **kwargs) -> tuple[int, str]:
    with pytest.raises(HTTPException) as caught:
        call(*args, **kwargs)
    return caught.value.status_code, caught.value.detail


@pytest.mark.parametrize("blank", [None, *BLANKS])
def test_a_blank_is_no_text_and_no_member_of_staff(blank):
    assert dc.said(blank) == ""
    assert refusal(dc.named_staff, build_all(TODAY_D), blank, field="decided_by", act="decides an extension request") == (
        422, "decided_by is blank. Give the staff id of the person who decides an extension request. Nothing was changed.")


def test_text_keeps_its_words_and_loses_the_blanks_around_them():
    assert dc.said(" \u00a0two  words\n") == "two  words"
    for text in ("Jose\u0301", "\ud55c\uad6d", "\u0939\u093f", "-", "7", "\U0001f600"):
        assert dc.said(text) == text


# ------------------------------------------------------------------ text that cannot be stored
HALF = "ok \ud83d"  # half of a character pair: JSON can carry it, and no file or answer can


def text_fields(doc: dict, schema: dict):
    """The fields of a body that hold text or a list of texts."""
    props = doc["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]["properties"]
    return [(n, p["type"] == "array") for n, p in props.items()
            if p.get("type") == "string" or (p.get("type") == "array" and p["items"].get("type") == "string")]


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_text_that_cannot_be_stored_is_refused_in_every_field_of_every_save_and_change(client, store, system):
    doc, start, tried = client.get(f"/{system}/openapi.json").json(), json.dumps(store.data), set()
    for path, item in doc["paths"].items():
        for op in item.values():
            if op["x-effect"] == "read":
                continue
            for name, many in text_fields(doc, op["requestBody"]["content"]["application/json"]["schema"]):
                r = client.post(f"/{system}" + re.sub(r"{\w+}", "NONE-1", path),
                                headers={**H, "Content-Type": "application/json"},
                                content=json.dumps({name: [HALF] if many else HALF}))
                assert r.status_code == 422 and r.json()["applied"] is False, (path, name, r.text)
                assert f"{name} holds a character that cannot be stored" in r.json()["detail"], (path, r.text)
                assert r.json()["detail"].endswith("Nothing was changed.")
                tried.add(op["operationId"])
    held = {op["operationId"] for item in doc["paths"].values() for op in item.values() if op["x-effect"] != "read"}
    assert tried == held and json.dumps(store.data) == start


def test_a_row_of_a_draft_with_text_that_cannot_be_stored_is_refused(client, store):
    row = {"item": "EX-1", "what_the_records_show": HALF, "source": "-", "mark": "met"}
    r = client.post("/records/extensions/requests/EXR-5401/reviews", headers={**H, "Content-Type": "application/json"},
                    content=json.dumps({"rows": [row], "proposal": "for the extensions officer, every rule met"}))
    assert r.status_code == 422 and "what_the_records_show holds a character" in r.json()["detail"]
    assert "review_drafts" not in store.data["rc_extension_requests"]["EXR-5401"]


def test_a_member_of_staff_is_held_and_has_the_role():
    data = build_all(TODAY_D)
    ask = {"field": "approved_by", "act": "settles a withdrawal", "nothing": "Nothing was settled."}
    roles = ("student finance officer", "student finance manager")
    assert dc.named_staff(data, " stf-408 ", roles=roles, **ask) == staff_of(data, "STF-408")
    assert dc.named_staff(data, "STF-404", **ask)["id"] == "STF-404"
    assert refusal(dc.named_staff, data, "STF-499", roles=roles, **ask) == (
        404, "No member of staff with id STF-499. approved_by takes a staff id the register holds, for example STF-405. "
             "Nothing was settled.")
    assert refusal(dc.named_staff, data, "Cyrus Banfield", roles=roles, **ask)[0] == 404
    assert refusal(dc.named_staff, data, "STF-404", roles=roles, **ask) == (
        409, "STF-404 Garrick Lunde holds the role of student attendance officer. The student finance officer or the student "
             "finance manager settles a withdrawal. Nothing was settled.")


MEASURES = [{"item": "EX-1", "standing": "met"}, {"item": "EX-10", "standing": "not met"},
            {"item": "TIT 201", "standing": "missing"}]


def draft(*rows, version=1):
    return {"version": version, "rows": [{"item": i, "mark": m} for i, m in rows]}


def test_a_draft_agrees_when_every_row_carries_the_standing_of_its_measure():
    right = draft(("EX-1 In time", "met"), ("ex-10", "not met"), ("TIT  201: Statics", "missing"))
    assert dc.draft_agrees(right, MEASURES, "extension review") is None


@pytest.mark.parametrize("rows, words", [
    ([("EX-1", "met"), ("EX-10", "met"), ("TIT 201", "missing")],
     "Version 1 marks EX-10 met; the records show not met. Save a new extension review first. Nothing was changed."),
    ([("EX-1", "met"), ("EX-1", "not met"), ("EX-10", "not met"), ("TIT 201", "missing")],
     "Version 1 marks EX-1 not met; the records show met. Save a new extension review first. Nothing was changed."),
    ([("EX-1", "met")],
     "Version 1 has no row for EX-10 and TIT 201. Save a new extension review first. Nothing was changed."),
    ([("EX-1", "met"), ("EX-10", "met"), ("TIT 2011", "missing")],
     "Version 1 marks EX-10 met; the records show not met. It also has a row for TIT 2011, which the records do not "
     "measure. It also has no row for TIT 201. Save a new extension review first. Nothing was changed."),
])
def test_a_draft_that_does_not_agree_is_refused_with_every_fault(rows, words):
    assert refusal(dc.draft_agrees, draft(*rows), MEASURES, "extension review") == (409, words)


def test_a_mark_that_states_nothing_is_passed_over_and_its_row_still_counts():
    rows = draft(("EX-1", "met"), ("EX-10", "not asked"), ("TIT 201", "missing"), ("S2", "left for the officer"))
    assert dc.draft_agrees(rows, MEASURES, "reply", passed_over=("not asked", "left for the officer")) is None
    assert refusal(dc.draft_agrees, rows, MEASURES, "reply")[0] == 409


def test_a_saved_draft_is_found_by_its_version():
    held = {"id": "EXR-5401", "review_drafts": [draft(version=1), draft(version=2)]}
    assert dc.saved_draft(held, "review_drafts", 2, "extension review")["version"] == 2
    assert refusal(dc.saved_draft, held, "review_drafts", 10**30, "extension review") == (
        409, f"No version {10**30} of the extension review is saved on EXR-5401, which holds 2 versions: 1 and 2. "
             "Nothing was changed.")
    none = {"id": "EXR-5402"}
    assert refusal(dc.saved_draft, none, "review_drafts", 1, "extension review") == (
        409, "No extension review is saved on EXR-5402, so there is no version 1. Save one first. Nothing was changed.")
    assert none == {"id": "EXR-5402"}


def test_a_note_names_who_and_the_university_date_and_stops_a_second_decision(store):
    note = dc.signed(store, staff_of(store.data, "STF-405"), decision="grant")
    assert note == {"by": "STF-405", "name": "Wenna Thorley", "role": "extensions officer", "on": TODAY, "decision": "grant"}
    assert dc.only_once(None, "EXR-5401 was granted") is None
    assert refusal(dc.only_once, note, "EXR-5401 was granted") == (
        409, "EXR-5401 was granted by STF-405 Wenna Thorley on 30 Nov 2026, and that is done once. Nothing was changed.")


# ------------------------------------------------------------------ the functions behind a service
class Body(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version.")
    decided_by: str = Field(..., description="The staff id.")


@pytest.fixture()
def tried():
    """An operation made for this test, on the parts every change uses, with the read of the rules beside it."""
    ctx = create_app(make_env()).state.ctx
    st, sub = ctx.store, make_subapp(ctx, key="records", title="t", summary_line="t", description="t")
    dc.decision_rules_read(sub, st, path="/decisions/rules", op="get_test_rules", rule_set="rc_decision_rules",
                           of_what="student records")

    @reg(sub, "post", "/things/{ident}/decision", "decide_thing", "Decide a thing (change)", "Decide a thing.")
    def decide(ident: str, body: Body):
        with st.lock:
            r = st.data["rc_extension_requests"][ident]
            roles = dc.roles_of(st.data, "rc_decision_rules", "decide_extension_request")
            who = dc.named_staff(st.data, body.decided_by, field="decided_by", roles=roles,
                                 act="decides an extension request")
            dc.only_once(r.get("decided"), f"{ident} was decided")
            dc.saved_draft(r, "review_drafts", body.draft_version, "extension review")
            r["decided"] = dc.signed(st, who)
            st.save()
        return dc.applied(f"{ident} is decided.", id=ident)

    with TestClient(sub) as c:
        yield c, st


def test_a_change_is_made_once_and_a_refusal_changes_nothing(tried):
    client, st = tried
    path, start = "/things/EXR-5401/decision", json.dumps(st.data)
    good = {"draft_version": 1, "decided_by": "STF-405"}
    bodies = [({**good, "decided_by": b}, 422) for b in BLANKS] + [
        ({**good, "decided_by": "STF-499"}, 404), ({**good, "decided_by": "STF-404"}, 409), (good, 409),
        ({**good, "decided_by": None}, 422), ({"draft_version": 1}, 422), ({**good, "draft_version": 0}, 422),
        ({**good, "another": 1}, 422), ([good], 422), ("text", 422)]
    for body, status in bodies:
        r = client.post(path, headers=H, json=body)
        assert (r.status_code, r.json()["applied"]) == (status, False), body
        assert json.dumps(st.data) == start, body
    st.add_draft(st.data["rc_extension_requests"]["EXR-5401"], "review_drafts", {"rows": []}, "agent")
    r = client.post(path, headers=H, json=good).json()
    assert r["applied"] is True and r["kind"] == "change" and r["message"] == "EXR-5401 is decided."
    second = client.post(path, headers=H, json=good)
    assert second.status_code == 409 and "STF-405 Wenna Thorley on 30 Nov 2026" in second.json()["detail"]


def test_the_read_of_the_rules_gives_the_words_and_the_roles(tried):
    client, st = tried
    body = client.get("/decisions/rules", headers=H).json()
    assert body["count"] == 8 and body["sentence"] == "The student records decision rules are RDR-1 to RDR-8."
    assert body["items"][0]["roles"]["decide_extension_request"] == ["extensions officer"]
    st.data["rc_decision_rules"] = {}
    assert client.get("/decisions/rules", headers=H).json()["count"] == 0


# ------------------------------------------------------------------ what the descriptions say
def descriptions(client) -> dict:
    return {op["operationId"]: op["description"] for system in ALL_SYSTEMS
            for item in client.get(f"/{system}/openapi.json").json()["paths"].values() for op in item.values()}


def test_a_change_that_follows_a_draft_names_every_fault_that_stops_it(client):
    said = descriptions(client)
    for name in ("decide_extension_request", "decide_module_registration", "decide_conditional_offer",
                 "award_transfer_credit", "publish_timetable", "send_finance_enquiry_reply", "settle_withdrawal"):
        for words in ("a mark that differs", "with no row", "a row about no"):
            assert words in said[name], (name, words)


def test_the_two_finance_reads_name_what_a_change_leaves_on_the_record(client):
    said = descriptions(client)
    assert "carries reply_sent" in said["get_finance_enquiry_review"]
    assert "carries settlement" in said["get_withdrawal_fee_review"]


# ------------------------------------------------------------------ the names of the drafts
def test_the_operations_of_a_draft_name_it_in_correct_english(client):
    summaries = {op["operationId"]: op["summary"] for system in ALL_SYSTEMS
                 for item in client.get(f"/{system}/openapi.json").json()["paths"].values() for op in item.values()}
    assert summaries["save_attendance_review"].startswith("Save an attendance review for ")
    assert summaries["save_fee_account_review"].startswith("Save a fee account review for ")
    assert summaries["list_course_evaluation_summaries"] == "List the course evaluation summaries saved on a record"
    assert summaries["list_finance_enquiry_replies"] == "List the finance enquiry replies saved on a record"
    for words in summaries.values():
        assert not re.search(r"\ba [aeiou]|\ban [^aeiou]|[^aeiou]ys\b", words), words
