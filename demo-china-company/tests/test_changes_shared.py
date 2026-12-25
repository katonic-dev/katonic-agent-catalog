"""What every change shares: the helper of systems/action_shared.py, and the rules that hold for every operation of the
company, whichever system it is in. An operation is found in its system's OpenAPI document, so no list names it here."""
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi import HTTPException

from change_helpers import BLANKS, FIRST_DAY, LAST_DAY, company_on, every_day, held, made, refused, space_problems, word_problems
from china_company.systems import action_shared as act
from china_company.systems.text_shared import TrimmedModel
from conftest import ALL_SYSTEMS, H, TODAY

AGENTS = Path(__file__).resolve().parents[2] / "china" / "agents"
CLAIM = "/finance/claims/BXD-5101/reviews"
REVIEW = {"rows": [{"item": "第1行 住宿费", "what_the_records_show": "一致。", "mark": "符合制度"}],
          "proposal": "交财务专员：各项均符合报销制度"}


class Body(TrimmedModel):
    decided_by: act.StaffId
    reason: act.Required = "x"
    version: act.Version = 1
    note: act.Note = ""


class Part(act.StrictPart):
    line: int


# ------------------------------------------------------------ the text of a body

@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_is_no_name_no_reason_and_no_note(blank):
    for field in ("decided_by", "reason"):
        with pytest.raises(ValueError):
            Body(**{"decided_by": "LCE-1001", field: blank})
    assert Body(decided_by=f"{blank}LCE-1001{blank}", note=blank).model_dump() == {
        "decided_by": "LCE-1001", "reason": "x", "version": 1, "note": ""}
    assert act.visible(f"{blank}甲 乙{blank}") == "甲 乙"


def test_a_text_too_long_for_an_employee_id_is_refused():
    with pytest.raises(ValueError):
        Body(decided_by="LCE-" + "1" * 100)


@pytest.mark.parametrize("version", [0, -1, True, 1.5, 10 ** 30, "一", None])
def test_a_version_is_a_whole_number_from_one(version):
    with pytest.raises(ValueError):
        Body(decided_by="LCE-1001", version=version)


def test_a_part_of_a_body_refuses_a_name_it_does_not_have():
    assert Part(line=1).line == 1
    with pytest.raises(ValueError):
        Part(line=1, amont=3)


# ------------------------------------------------------------ the person who acts

def test_a_person_is_read_from_the_registry_with_the_head_of_the_department(store):
    d = store.data
    clerk = act.staff_or_404(d, " lce-1302 ")
    assert clerk["name"] == "沈佳怡" and act.is_of(clerk, "LCD-5") and not act.is_of(clerk, "LCD-2")
    assert act.called(act.head_of(d, "LCD-6")) == "综合办公室主任罗文博（LCE-1401）"
    assert act.called(act.head_of(d, act.GENERAL_OFFICE)) == "总经理郑怀远（LCE-1000）"


@pytest.mark.parametrize("ident", ["LCE-9999", "周婉清", "LCD-2", None])
def test_a_person_the_registry_does_not_hold_answers_404(store, ident):
    with pytest.raises(HTTPException) as e:
        act.staff_or_404(store.data, ident, act.NOTHING_SENT)
    assert e.value.status_code == 404
    assert e.value.detail == f"没有编号为 {ident or ''} 的员工。员工编号以 LCE- 开头。未发出任何内容。"


# ------------------------------------------------------------ a refusal and the version a change rests on

def test_a_refusal_lists_every_reason_and_ends_by_saying_that_nothing_was_done():
    act.refuse_if([])
    with pytest.raises(HTTPException) as e:
        act.refuse_if(["第一项不符", "第二项不符。"], act.NOTHING_SAVED)
    assert e.value.status_code == 409 and e.value.detail == "第一项不符。第二项不符。未保存任何内容。"
    assert act.refusal("尚未审批").detail == "尚未审批。未变更任何内容。"


def test_only_the_latest_version_with_findings_can_be_rested_on():
    def answer(versions, number, **more):
        with pytest.raises(HTTPException) as e:
            act.latest_or_409("BXD-5101", versions, number, "审核意见", **more)
        assert e.value.status_code == 409 and not word_problems(e.value.detail)
        return e.value.detail

    read, unread = {"version": 1, "findings": []}, {"version": 2}
    assert act.latest_or_409("BXD-5101", [read], 1, "审核意见") is read
    assert act.latest_or_409("BXD-5101", [read, unread], 2, "澄清函", needs_findings=False) is unread
    assert answer([], 1) == "BXD-5101 上还没有保存审核意见。未变更任何内容。"
    assert answer([read], 2) == "BXD-5101 上没有第2版审核意见，最新一版为第1版。未变更任何内容。"
    assert answer([read, unread], 1, rule="BXL-1", ending=act.NOTHING_SENT) == \
        "BXD-5101 的审核意见最新一版为第2版，依 BXL-1，不能以第1版作为依据。未发出任何内容。"
    for version in (unread, {"version": 2, "findings": None}):
        assert answer([read, version], 2, rule="BXL-1") == (
            "BXD-5101 的审核意见第2版没有附文字阅读者的发现，依 BXL-1，不能作为依据。请先保存附有发现的审核意见。未变更任何内容。")


def test_a_raised_finding_needs_a_note_and_the_others_do_not():
    version = {"version": 2, "findings": [{"mark": m} for m in ("需关注", "无需提示", "文中指令", "需关注")]}
    assert len(act.raised(version)) == 3
    assert act.note_reasons("BXD-5107", version, "\u00a0", "审核意见", "BXL-1") == [
        "BXD-5107 的审核意见第2版的发现中有需关注2项、文中指令1项。依 BXL-1，应在 note 中写明对这些发现的处理理由"]
    assert act.note_reasons("BXD-5107", version, "已核对。", "审核意见", "BXL-1") == []
    for findings in ({}, {"findings": None}, {"findings": [{"mark": "无需提示"}]}):
        assert act.note_reasons("BXD-5107", {"version": 1, **findings}, "", "审核意见") == []


# ------------------------------------------------------------ the record of who did what and when

def test_an_entry_names_the_person_and_the_company_date_and_keeps_a_copy(store):
    with pytest.raises(KeyError):  # a record set the starting data does not hold could not be put back by a reset
        act.keep(store.data, "xx_entries", "X-1", {})
    store.data["xx_entries"] = {}
    person, before = act.staff_or_404(store.data, "LCE-1001"), held(store)
    assert act.entries(store.data, "xx_entries", "X-1") == [] and held(store) == before
    record = {"lines": [1]}
    act.keep(store.data, "xx_entries", "X-1", {**act.done_by(store, "decided", person), "earlier": record})
    record["lines"].append(2)
    assert act.entries(store.data, "xx_entries", "X-1") == [
        {"decided_by": "LCE-1001", "decided_on": TODAY, "earlier": {"lines": [1]}}]
    answer = act.applied(store, "已批准。", claim=record)
    assert answer == {"applied": True, "kind": "change", "claim": {"lines": [1, 2]}, "message": "已批准。"}
    assert answer["claim"] is not record


# ------------------------------------------------------------ the helpers of the tests

def test_the_helpers_of_the_tests_see_a_call_that_writes_and_one_that_is_refused(client, store):
    refused(client, store, "/finance/claims/BXD-5199/reviews", REVIEW, 404, "BXD-5199")
    refused(client, store, CLAIM, {**REVIEW, "rows": []}, 422, "rows")
    before = held(store)
    assert made(client, CLAIM, REVIEW)["draft"]["version"] == 1 and held(store) != before
    with pytest.raises(AssertionError):
        refused(client, store, CLAIM, REVIEW, 409)


def test_one_company_is_moved_through_the_days_and_put_back(client, store):
    before, days = held(store), []
    for day in every_day(store, step=245):
        days.append(day)
        with company_on(day.isoformat()) as (_, other):
            assert held(other) == held(store)
        assert client.get("/health").json()["company_date"] == day.isoformat()
    assert days[0] == FIRST_DAY and days[-1] <= LAST_DAY and len(days) == 4
    assert held(store) == before and store.settings.company_today.isoformat() == TODAY


def test_the_word_check_catches_what_it_is_for(store):
    assert word_problems("請先核對") and word_problems("截止日前") and word_problems("星期一开会")
    assert word_problems("第五条第二款")
    assert not word_problems("请先核对，截止日期之前。")
    assert not word_problems(json.dumps(store.data, ensure_ascii=False))


# ------------------------------------------------------------ every operation

def operations(client) -> list:
    """(system, path, the operation, its OpenAPI document) of every operation of the company."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        out += [(system, path, op, doc) for path, item in doc["paths"].items() for op in item.values()]
    return out


def writes(client) -> list:
    """(path with ids no system holds, the operation, the fields of its body) of every operation that is not a read."""
    out = []
    for system, path, op, doc in operations(client):
        if op["x-effect"] == "read":
            continue
        schema = op["requestBody"]["content"]["application/json"]["schema"]
        schema = doc["components"]["schemas"][schema["$ref"].split("/")[-1]] if "$ref" in schema else schema
        out.append((f"/{system}" + re.sub(r"\{[^}]*\}", "ZZZ-0", path), op, schema))
    assert out
    return out


def test_a_read_changes_no_record(client, store):
    """Each read is called with the record its own description gives as the example."""
    before = held(store)
    for system, path, op, _ in operations(client):
        if op["x-effect"] != "read":
            continue
        query = {}
        for p in op.get("parameters", []):
            found = re.findall(r"[A-Z]{2,4}-\d+", p.get("description", ""))
            if p["in"] == "path":
                assert found, f"{op['operationId']}: the description of {p['name']} gives an example"
                path = path.replace("{%s}" % p["name"], found[0])
            elif p.get("required"):
                query[p["name"]] = ", ".join(found)
        r = client.get(f"/{system}{path}", params=query, headers=H)
        assert r.status_code == 200, (op["operationId"], r.text)
        assert held(store) == before, op["operationId"]


def test_a_body_that_is_not_what_the_operation_takes_is_refused_and_changes_nothing(client, store):
    before = held(store)
    for path, op, schema in writes(client):
        fields = schema["properties"]
        for body in ([], "文字", 7, None, {}, {"no_such_field": 1}, {k: [] for k in fields}, {k: {} for k in fields},
                     {k: 10 ** 40 for k in fields}):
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


def test_an_operation_is_described_in_the_words_of_the_company(client):
    for _, _, op, _ in operations(client):
        text = json.dumps(op, ensure_ascii=False)
        assert not word_problems(text), (op["operationId"], word_problems(text))


def test_a_change_says_what_it_refuses(client):
    for _, op, _ in writes(client):
        if op["x-effect"] == "change":
            for words in ("404", "409", "422"):
                assert words in op["description"], f"{op['operationId']}: the description says {words}"
            assert "未变更任何内容" in op["description"] or "未发出任何内容" in op["description"], op["operationId"]


def test_a_change_that_rests_on_a_saved_version_says_there_may_be_none(client):
    """The refusal for a record with nothing saved on it is named beside the one for a version that is not the latest."""
    found = 0
    for _, op, schema in writes(client):
        if any(k.endswith("_version") for k in schema["properties"]):
            found += 1
            assert re.search("还没有保存(审查意见|审核意见|校核意见|处理意见|澄清函|回复)", op["description"]), op["operationId"]
    assert found == 10


def test_the_422_of_a_change_names_its_causes(client):
    said = {op["operationId"]: op["description"] for _, op, _ in writes(client)}
    for name, causes in {
        "save_bid_clarification": ("没有写问题", "引文少于4个字", "条目不是 ZBR-1 至 ZBR-8 或“无”"),
        "decide_bid": ("所列依据不是 ZBR-1 至 ZBR-8 或 ZBL-1",),
        "decide_ticket_request": ("金额不大于零", "超过两位小数"),
        "decide_tender": ("决定不在上述用语之内",),
        "send_bid_clarification": ("版本号不是正整数",),
    }.items():
        for words in causes:
            assert words in said[name], (name, words)


def test_a_list_that_keeps_finished_records_does_not_call_them_waiting(client):
    said = {op["operationId"]: (op["summary"], op["description"]) for _, _, op, _ in operations(client)}
    for name, single, summary, statuses in (("list_contracts", "get_contract", "列出合同", ("待审查", "已回复")),
                                            ("list_documents", "get_document", "列出公文草稿", ("待校核", "已签发", "已登记"))):
        assert said[name][0] == summary
        for status in statuses:
            assert status in said[name][1] and status in said[single][1], (name, status)
    assert "成文日期为签发之日" in said["get_document"][1] and "登记时所编的字号" in said["get_document"][1]
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    for page in (client.get("/").text, readme):
        assert "合同审查意见" in page and "待审查的合同、" not in page and "待审查的合同（LCC-）" not in page
        assert "公文校核意见" in page and "待校核的公文草稿，" not in page and "待校核的公文草稿（GWD-）" not in page


def test_the_sentence_of_a_procedure_read_keeps_the_space_beside_an_id(client):
    found = 0
    for system, path, op, _ in operations(client):
        if path == "/procedures":
            found += 1
            sentence = client.get(f"/{system}{path}", headers=H).json()["sentence"]
            assert not space_problems(sentence), (op["operationId"], sentence)
    assert found == 6


def test_no_agent_of_the_pack_holds_a_change(client):
    if not AGENTS.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    effect = {op["operationId"]: op["x-effect"] for _, _, op, _ in operations(client)}
    for path in sorted(AGENTS.glob("*/agent.yaml")):
        for need in yaml.safe_load(path.read_text(encoding="utf-8")).get("needs") or []:
            for name in need.get("operations") or []:
                assert effect[name] != "change", f"{path.parent.name}: {name} is a change for a named person"
