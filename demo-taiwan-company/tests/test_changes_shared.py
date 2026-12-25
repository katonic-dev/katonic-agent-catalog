"""What every change shares: the helper of systems/action_shared.py, the two seal records, and the rules that hold for
every operation that is not a read, whichever system it is in."""
import json

import pytest
from fastapi import HTTPException

from change_helpers import BLANKS, company_on, held, made, refused, release_for_seal, word_problems
from conftest import ALL_SYSTEMS, H
from taiwan_company import seal_records as seals
from taiwan_company.systems import action_shared as act
from taiwan_company.systems.text_shared import TrimmedModel


class Body(TrimmedModel):
    decided_by: act.Required
    version: act.Version = 1
    note: act.Note = ""
    day: act.Day = "2026-11-30"


class Part(act.StrictPart):
    line: int


# ------------------------------------------------------------ the text of a body

@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_is_no_name_and_no_note(blank):
    with pytest.raises(ValueError):
        Body(decided_by=blank)
    assert Body(decided_by=f"{blank}RNE-1001{blank}", note=blank).model_dump() == {
        "decided_by": "RNE-1001", "version": 1, "note": "", "day": "2026-11-30"}
    assert act.visible(f"{blank}甲 乙{blank}") == "甲 乙"


@pytest.mark.parametrize("day", ["2026-02-29", "2026-11-31", "20261130", "2026-W48-1", "2026-11-30T09:00", "1999-12-31",
                                 "2026-11-30T09:00:00+08:00", "115-11-30", "２０２６-11-30", "2100-01-01", ""])
def test_a_day_the_calendar_does_not_have_or_a_time_is_refused(day):
    with pytest.raises(ValueError):
        Body(decided_by="RNE-1001", day=day)
    assert Body(decided_by="RNE-1001", day=" 2028-02-29 ").day == "2028-02-29"


@pytest.mark.parametrize("version", [0, -1, True, 1.5, 10 ** 30, "一", None])
def test_a_version_is_a_whole_number_from_one(version):
    with pytest.raises(ValueError):
        Body(decided_by="RNE-1001", version=version)


def test_a_part_of_a_body_refuses_a_name_it_does_not_have():
    assert Part(line=1).line == 1
    with pytest.raises(ValueError):
        Part(line=1, amont=3)


# ------------------------------------------------------------ the person who acts

def test_a_person_is_read_from_the_registry_with_the_head_and_the_manager(store):
    d = store.data
    clerk = act.staff_or_404(d, " rne-1302 ")
    assert clerk["name"] == "楊雅婷" and act.is_of(clerk, act.FINANCE) and not act.is_of(clerk, act.LEGAL)
    assert act.manager_of(d, clerk) == act.head_of(d, act.FINANCE)
    assert act.called(act.head_of(d, act.OFFICE)) == "行政部經理鄭文彥（RNE-1401）"
    assert act.called(act.head_of(d, act.LEGAL)) == "法務部主管陳怡蓁（RNE-1001）"
    general = act.head_of(d, act.GENERAL_OFFICE)
    assert act.called(general) == "總經理黃柏翰（RNE-1000）" and act.manager_of(d, general) is None


@pytest.mark.parametrize("ident", ["RNE-9999", "陳怡蓁", "RND-2", None])
def test_a_person_the_registry_does_not_hold_answers_404(store, ident):
    with pytest.raises(HTTPException) as e:
        act.staff_or_404(store.data, ident)
    assert e.value.status_code == 404
    assert e.value.detail == f"沒有編號為 {ident or ''} 的員工。員工編號以 RNE- 開頭。未變更任何內容。"


# ------------------------------------------------------------ a refusal and the version a change rests on

def test_a_refusal_lists_every_reason_and_ends_by_saying_that_nothing_was_done():
    act.refuse_if([])
    with pytest.raises(HTTPException) as e:
        act.refuse_if(["第一項不符", "第二項不符。"], act.NOTHING_SAVED)
    assert e.value.status_code == 409 and e.value.detail == "第一項不符。第二項不符。未儲存任何內容。"
    assert act.refusal("尚未決行").detail == "尚未決行。未變更任何內容。"


def test_a_version_must_be_held_and_saved_after_the_last_correction():
    versions = [{"version": 1}, {"version": 2}, {"version": 3}]
    corrections = [{"versions_before": 1}, {"versions_before": 2}]
    assert act.version_or_409("FYD-5102", versions, 1, "審核意見") is versions[0]
    assert act.version_or_409("FYD-5102", versions, 3, "審核意見", corrections=corrections) is versions[2]
    with pytest.raises(HTTPException) as e:
        act.version_or_409("FYD-5102", versions, 4, "審核意見")
    assert e.value.status_code == 409
    assert e.value.detail == "FYD-5102 上沒有第4版審核意見，已儲存的審核意見共3版。未變更任何內容。"
    with pytest.raises(HTTPException) as e:
        act.version_or_409("FYD-5102", versions, 2, "審核意見", corrections=corrections, correction="重新提交", rule="FYC-4")
    assert e.value.status_code == 409 and e.value.detail == (
        "FYD-5102 的第2版審核意見儲存於重新提交之前，不能作為依據（FYC-4）。請先儲存重新提交之後的審核意見。未變更任何內容。")
    assert not word_problems(e.value.detail)


def test_a_raised_finding_needs_a_note_and_the_others_do_not():
    marks = ("需關注", "無需提示", "文中指令", "需關注")
    version = {"version": 2, "findings": [{"mark": m} for m in marks]}
    assert len(act.raised(version)) == 3
    assert act.note_reasons(version, "\u00a0", "審核意見", "FYC-1") == [
        "第2版審核意見的發現中有需關注2項、文中指令1項。依 FYC-1 應在 note 寫明理由"]
    assert act.note_reasons(version, "已核對。", "審核意見", "FYC-1") == []
    for findings in ({}, {"findings": None}, {"findings": [{"mark": "無需提示"}]}):
        assert act.note_reasons({"version": 1, **findings}, "", "審核意見", "FYC-1") == []


# ------------------------------------------------------------ the record of who did what and when

def test_an_entry_names_the_person_and_the_company_date_and_keeps_a_copy(store):
    person, before = act.staff_or_404(store.data, "RNE-1001"), held(store)
    assert act.entries(store.data, "xx_entries", "X-1") == [] and held(store) == before
    record = {"lines": [1]}
    act.keep(store.data, "xx_entries", "X-1", {**act.done_by(store, "approved", person), "earlier": record})
    record["lines"].append(2)
    assert act.entries(store.data, "xx_entries", "X-1") == [
        {"approved_by": "RNE-1001", "approved_on": "2026-11-30", "earlier": {"lines": [1]}}]
    answer = act.applied(store, "已核准。", contract=record)
    assert answer == {"applied": True, "kind": "change", "contract": {"lines": [1, 2]}, "message": "已核准。"}
    assert answer["contract"] is not record


# ------------------------------------------------------------ the seal records two systems read

def test_a_release_and_an_entry_of_the_seal_register_are_found_by_the_contract():
    with company_on("2027-01-01") as (_, store):
        d = store.data
        assert d[seals.APPROVALS] == {} and seals.SEALS in d
        assert seals.seal_approval_of(d, "RNC-3101") is None and seals.seal_entry_of(d, "RNC-3101") is None
        d[seals.APPROVALS]["RNC-3101"] = seals.seal_approval("RNC-3101", "RNE-1001", "2027-01-01", 2)
        assert seals.seal_approval_of(d, "RNC-3101") == {
            "contract_id": "RNC-3101", "approved_by": "RNE-1001", "approved_on": "2027-01-01", "reply_version": 2, "note": ""}
        for ident, contract in (("WSS-8001", None), ("WSS-8002", "RNC-3101")):
            d[seals.SEALS][ident] = seals.seal_entry(ident, "2027-01-01", "合約", "RND-3", "RNE-1102",
                                                     seals.CONTRACT_SEAL, 2, "RNE-1402", contract)
        assert seals.seal_entry_of(d, "RNC-3101")["id"] == "WSS-8002" and seals.seal_entry_of(d, "RNC-3102") is None


def test_the_helpers_of_the_tests_see_a_call_that_writes_and_one_that_is_refused(client, store):
    body = {"rows": [{"item": "第1行 住宿費", "what_the_records_show": "一致。", "mark": "符合制度"}],
            "proposal": "交財務專員：各項均符合費用報銷辦法"}
    refused(client, store, "/finance/claims/FYD-5199/reviews", body, 404, "FYD-5199")
    refused(client, store, "/finance/claims/FYD-5101/reviews", {**body, "rows": []}, 422, "rows")
    before = held(store)
    assert made(client, "/finance/claims/FYD-5101/reviews", body)["draft"]["version"] == 1 and held(store) != before
    with pytest.raises(AssertionError):
        refused(client, store, "/finance/claims/FYD-5101/reviews", body, 409)
    release_for_seal(store, "RNC-3101")
    assert seals.seal_approval_of(store.data, "RNC-3101")["approved_on"] == "2026-11-30"


# ------------------------------------------------------------ every operation that is not a read

def writes(client) -> list:
    """(path with ids no system holds, the operation, the fields of its body) of every POST that is not a read."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            for method, op in item.items():
                if op["x-effect"] == "read":
                    continue
                schema = op["requestBody"]["content"]["application/json"]["schema"]
                schema = doc["components"]["schemas"][schema["$ref"].split("/")[-1]] if "$ref" in schema else schema
                address = f"/{system}" + "/".join("ZZZ-0" if part.startswith("{") else part for part in path.split("/"))
                out.append((address, op, schema))
    assert out
    return out


def test_a_body_that_is_not_what_the_operation_takes_is_refused_and_changes_nothing(client, store):
    before = held(store)
    for path, op, schema in writes(client):
        for body in ([], "文字", 7, None, {}, {"no_such_field": 1}, {k: [] for k in schema["properties"]},
                     {k: {} for k in schema["properties"]}, {k: 10 ** 40 for k in schema["properties"]}):
            r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
            assert r.status_code == 422 and r.json()["applied"] is False, (op["operationId"], body, r.text)
    assert held(store) == before


def test_a_change_refuses_a_blank_in_place_of_the_person(client, store):
    before = held(store)
    for path, op, schema in writes(client):
        if op["x-effect"] != "change":
            continue
        people = [k for k in schema["properties"] if k.endswith("_by")]
        assert len(people) == 1 and people[0] in schema["required"], f"{op['operationId']} names one person who acts"
        for blank in BLANKS:
            r = client.post(path, json={people[0]: blank}, headers=H)
            assert r.status_code == 422 and f"body.{people[0]}:" in r.json()["detail"], (op["operationId"], repr(blank))
    assert held(store) == before


def test_a_change_says_what_it_refuses_in_the_words_of_the_company(client):
    for _, op, _ in writes(client):
        assert not word_problems(op["summary"] + op["description"]), (op["operationId"], word_problems(op["description"]))
        if op["x-effect"] == "change":
            for words in ("404", "409", "422", "未變更任何內容"):
                assert words in op["description"], f"{op['operationId']}: the description says {words}"


def test_the_word_check_catches_what_it_is_for(store):
    assert word_problems("请先核对") and word_problems("提交日前") and word_problems("星期一開會")
    assert not word_problems("請先核對，提交日之前。")
    assert not word_problems(json.dumps(store.data, ensure_ascii=False))
