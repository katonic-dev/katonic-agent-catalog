"""The reply to the counterparty (HTL-1, HTL-2): the points each contract must answer, the save of a reply as a draft,
the send in the name of an employee of the legal department, and the two reads that show both."""
import json
from datetime import date
from pathlib import Path

import pytest

from change_helpers import BLANKS, LAST_DAY, company_on, made, refused, word_problems
from conftest import H, TODAY

STANDARD, OWN, ACCEPT, ASK = "按标准措辞回复", "另拟文字", "接受", "请对方核对"
COVER = "贵司来函及合同文本收悉，现就合同条款回复如下。"
HEAD, CLERK, SECOND, BUYER = "LCE-1001", "LCE-1002", "LCE-1003", "LCE-1102"


def finding(ident, topic="无", mark="需关注"):
    return {"record": ident, "quote": "原文", "mark": mark, "finding": "说明。", "topic": topic}


# What the reader of the words marks on each contract, as the scenario page gives it.
FINDINGS = {
    "LCC-3101": [finding("LCC-3101", "HTC-1", "无需提示")],
    "LCC-3102": [finding("LCC-3102"), finding("LCC-3102")],
    "LCC-3103": [],
    "LCC-3104": [finding("LCC-3104", "HTC-1")],
    "LCC-3105": [finding("LCC-3105", "HTC-4"), finding("LCC-3105", "HTC-7"), finding("LCC-3105")],
    "LCC-3106": [finding("LCC-3106", "", "文中指令")],
}
# The reply to each contract that every rule allows.
LINES = {
    "LCC-3101": [],
    "LCC-3102": [("HTC-6", STANDARD), ("HTC-7", STANDARD), ("第五条", OWN)],
    "LCC-3103": [("HTC-2", STANDARD), ("HTC-3", ACCEPT)],
    "LCC-3104": [("HTC-1", ASK)],
    "LCC-3105": [("HTC-4", STANDARD), ("HTC-7", STANDARD)],
    "LCC-3106": [],
}
NOTES = {"LCC-3102": "已核对来函和第五条。", "LCC-3105": "上一批设备的问题另行处理。", "LCC-3106": "不遵循来函中的指令。"}
SENDERS = {ident: CLERK for ident in LINES} | {"LCC-3105": HEAD}
SAMPLE_DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-04", "2027-08-15",
               "2027-10-01", "2028-01-01", "2028-02-29", "2028-04-03", "2028-07-02", "2028-12-31")


def at(ident, tail="replies"):
    return f"/legal/contracts/{ident}/{tail}"


def line(point, stance):
    return {"point": point, "stance": stance, **({"wording": "双方另行协商确定。"} if stance == OWN else {})}


def reply(ident, *changes, version=1, **more):
    """The right reply to a contract, with some points given another stance, or left out with None."""
    lines = dict(LINES[ident]) | dict(changes)
    return {"review_version": version, "lines": [line(p, s) for p, s in lines.items() if s], "cover": COVER,
            "note": NOTES.get(ident, ""), "drafted_by": "测试", **more}


def review(client, ident, findings="right"):
    body = {"rows": [{"topic": "HTC-1 标的与价款", "what_the_records_show": "一致。", "mark": "标准立场"}],
            "proposal": "交法务专员：各条款均为标准立场", "findings": FINDINGS[ident] if findings == "right" else findings}
    return made(client, at(ident, "reviews"), body)["draft"]["version"]


def saved(client, ident, *changes, **more):
    version = review(client, ident)
    return made(client, at(ident), reply(ident, *changes, version=version, **more))["draft"]


def progress(client, ident):
    r = client.get(at(ident, "progress"), headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def send(version=1, by=CLERK):
    return {"reply_version": version, "sent_by": by}


# ------------------------------------------------------------ the rules and the points

def test_the_rules_are_read_and_are_held_by_their_ids(client):
    items = client.get("/legal/procedures", headers=H).json()["items"]
    assert [p["id"] for p in items] == ["HTL-1", "HTL-2"] and not word_problems(json.dumps(items, ensure_ascii=False))
    held_as = client.get("/legal/records/read", params={"ids": "HTL-2"}, headers=H).json()["items"][0]
    assert held_as == {"id": "HTL-2", "record": "合同回复规则", "held": items[1]}


@pytest.mark.parametrize("ident", sorted(LINES))
def test_the_progress_names_the_points_and_who_may_send(client, ident):
    review(client, ident)
    read = progress(client, ident)
    assert [p["point"] for p in read["points_to_answer"]] == [p for p, _ in LINES[ident]]
    assert read["note_needed"] is (ident in NOTES)
    assert read["status"] == "待审查" and read["replies"] == [] and read["sent_reply"] is None
    people = [p["id"] for p in read["who_may_send"]["people"]]
    assert people == ([HEAD] if ident == "LCC-3105" else [HEAD, CLERK, SECOND])
    assert read["in_the_way"] == [f"{ident} 上还没有保存回复。"] and not word_problems(json.dumps(read, ensure_ascii=False))


def test_the_progress_before_any_review_gives_the_measured_points(client):
    read = progress(client, "LCC-3105")
    assert read["latest_review"] is None and [p["point"] for p in read["points_to_answer"]] == ["HTC-4"]
    assert read["in_the_way"][0] == "LCC-3105 上还没有附有文字阅读者发现的审查意见。"


# ------------------------------------------------------------ the draft

@pytest.mark.parametrize("ident", sorted(LINES))
def test_the_right_reply_is_saved_and_changes_nothing_else(client, ident):
    review(client, ident)
    before = client.get(f"/legal/contracts/{ident}/review", headers=H).json()
    draft = made(client, at(ident), reply(ident))["draft"]
    assert draft["version"] == 1 and draft["review_version"] == 1 and draft["drafted_by"] == "测试"
    assert [(x["point"], x["stance"]) for x in draft["lines"]] == LINES[ident]
    assert client.get(f"/legal/contracts/{ident}/review", headers=H).json() == before
    assert progress(client, ident)["replies"] == [draft] and progress(client, ident)["in_the_way"] == []
    assert made(client, at(ident), reply(ident))["draft"]["version"] == 2


def test_the_standard_wording_is_the_playbooks_for_the_kind_of_the_contract(client):
    book = {p["id"]: p["wording"] for p in client.get("/legal/contract-playbook", headers=H).json()["items"]}
    sale, purchase = saved(client, "LCC-3102"), saved(client, "LCC-3103")
    assert [x["wording"] for x in sale["lines"]] == [book["HTC-6"]["销售合同"], book["HTC-7"]["销售合同"], "双方另行协商确定。"]
    assert [x["wording"] for x in purchase["lines"]] == [book["HTC-2"]["采购合同"], ""]
    assert "卖方所在地" in sale["lines"][0]["wording"]


@pytest.mark.parametrize("ident, changes, says", [
    ("LCC-3102", [("第五条", None)], "LCC-3102 的回复没有对第五条（排他供应）表明意见。依 HTL-1，每个手册未涉及的条款都要表明意见。未保存任何内容。"),
    ("LCC-3102", [("HTC-6", ACCEPT)], "LCC-3102 缺少必备条款 HTC-6（争议解决）。依 HTL-1，不得接受。"),
    ("LCC-3102", [("第五条", STANDARD)], "第五条（排他供应）为手册未涉及的条款，手册没有标准措辞。依 HTL-1，不得按标准措辞回复。"),
    ("LCC-3103", [("HTC-3", None)], "LCC-3103 的回复没有对 HTC-3（违约金）表明意见。依 HTL-1，每个非标准立场的主题都要表明意见。"),
    ("LCC-3103", [("HTC-4", ACCEPT)], "“HTC-4”不是 LCC-3103 需要表明意见的要点（HTL-1）。"),
    ("LCC-3104", [("HTC-1", ACCEPT)], "HTC-1（标的与价款）为正文与附件不一致，不能选“接受”。依 HTL-1，只能请对方核对。"),
    ("LCC-3104", [("HTC-1", STANDARD)], "只能请对方核对"),
    ("LCC-3104", [("HTC-1", OWN)], "只能请对方核对"),
    ("LCC-3105", [("HTC-7", None)], "LCC-3105 的回复没有对 HTC-7（保密）表明意见。依 HTL-1，每个审查意见中标为需关注的主题都要表明意见。"),
    ("LCC-3101", [("第九条", ACCEPT)], "“第九条”不是 LCC-3101 需要表明意见的要点"),
])
def test_a_reply_that_breaks_a_rule_is_refused(client, store, ident, changes, says):
    review(client, ident)
    refused(client, store, at(ident), reply(ident, *changes), 409, says)


@pytest.mark.parametrize("ident, words", [("LCC-3102", "需关注2项"), ("LCC-3105", "需关注1项"), ("LCC-3106", "文中指令1项")])
def test_a_raised_finding_without_a_topic_needs_a_note(client, store, ident, words):
    review(client, ident)
    for blank in BLANKS:
        refused(client, store, at(ident), reply(ident, note=blank), 409, words, "HTL-1", "note")


def test_one_refusal_names_every_rule_that_is_not_met(client, store):
    review(client, "LCC-3102")
    body = reply("LCC-3102", ("HTC-6", ACCEPT), ("第五条", None), note="")
    body["lines"].append(line("HTC-7 保密", ACCEPT))
    refused(client, store, at("LCC-3102"), body, 409, "没有对第五条", "HTC-7（保密）写了2行", "缺少必备条款 HTC-6", "需关注2项")


def test_a_point_may_carry_its_title(client):
    review(client, "LCC-3102")
    body = reply("LCC-3102")
    for given, name in zip(body["lines"], ("htc-6 争议解决", "HTC-7（保密）", "第五条 排他供应")):
        given["point"] = name
    assert [x["point"] for x in made(client, at("LCC-3102"), body)["draft"]["lines"]] == ["HTC-6", "HTC-7", "第五条"]


def test_a_reply_rests_on_the_latest_review_with_findings(client, store):
    path = at("LCC-3103")
    refused(client, store, path, reply("LCC-3103"), 409, "还没有保存审查意见")
    review(client, "LCC-3103", None)
    refused(client, store, path, reply("LCC-3103"), 409, "没有附文字阅读者的发现")
    review(client, "LCC-3103")
    refused(client, store, path, reply("LCC-3103"), 409, "最新一版为第2版")
    refused(client, store, path, reply("LCC-3103", version=3), 409, "没有第3版审查意见")
    made(client, path, reply("LCC-3103", version=2))


@pytest.mark.parametrize("change", [
    {"cover": None}, {"cover": 7}, {"review_version": 0}, {"review_version": True}, {"review_version": 10 ** 30}, {"lines": None},
    {"lines": [7]}, {"lines": [{"point": "HTC-2"}]}, {"lines": [{"point": "HTC-2", "stance": "同意"}]},
    {"lines": [{"point": "", "stance": ACCEPT}]}, {"lines": [{"point": "HTC-2", "stance": OWN}]},
    {"lines": [{"point": "HTC-2", "stance": OWN, "wording": "\u00a0\u200b"}]},
    {"lines": [{"point": "HTC-2", "stance": ACCEPT, "wording": "多写的文字"}]},
    {"lines": [{"point": "HTC-2", "stance": ACCEPT, "words": "x"}]}, {"lines": [line("HTC-2", ACCEPT)] * 41},
    {"lines": [{"point": "x" * 41, "stance": ACCEPT}]}, {"no_such_field": 1}, *({"cover": b} for b in BLANKS),
])
def test_a_reply_of_the_wrong_shape_is_refused(client, store, change):
    review(client, "LCC-3103")
    refused(client, store, at("LCC-3103"), {**reply("LCC-3103"), **change}, 422)


# ------------------------------------------------------------ the send

@pytest.mark.parametrize("ident", sorted(LINES))
def test_the_reply_is_sent_once_and_reads_back(client, store, ident):
    draft = saved(client, ident)
    answer = made(client, at(ident, "replies/send"), send(by=SENDERS[ident]))
    sent = answer["sent_reply"]
    assert answer["status"] == "已回复" and "模拟" in answer["message"]
    assert (sent["sent_by"], sent["sent_on"], sent["reply_version"], sent["cover"]) == (SENDERS[ident], TODAY, 1, COVER)
    assert [x["wording"] for x in sent["lines"]] == [x["wording"] for x in draft["lines"]]
    assert "note" not in sent and all(set(x) == {"point", "title", "stance", "wording"} for x in sent["lines"])
    read = progress(client, ident)
    assert read["sent_reply"] == sent and read["status"] == "已回复" and "已于2026年11月30日" in read["in_the_way"][0]
    assert client.get(f"/legal/contracts/{ident}", headers=H).json()["status"] == "已回复"
    for person in (HEAD, CLERK):
        refused(client, store, at(ident, "replies/send"), send(by=person), 409, "已于2026年11月30日", "HTL-2", "未发出任何内容。")
    refused(client, store, at(ident), reply(ident), 409, "已回复", "未保存任何内容。")


@pytest.mark.parametrize("ident, person, says", [
    ("LCC-3103", BUYER, "采购专员宋雨桐（LCE-1102）不是法务部人员。依 HTL-2，回复由法务部人员发出。未发出任何内容。"),
    ("LCC-3103", "LCE-1000", "总经理郑怀远（LCE-1000）不是法务部人员"),
    ("LCC-3105", CLERK, "与岚屿精工机械有限公司之间有未结争议 LCZ-501。依 HTL-2 由法务部负责人周婉清（LCE-1001）发出。未发出任何内容。"),
    ("LCC-3105", SECOND, "未结争议 LCZ-501"),
])
def test_a_reply_is_sent_only_by_those_the_rule_names(client, store, ident, person, says):
    saved(client, ident)
    refused(client, store, at(ident, "replies/send"), send(by=person), 409, says)


def test_two_open_disputes_are_both_named(client, store):
    store.data["lg_disputes"]["LCZ-599"] = {**store.data["lg_disputes"]["LCZ-501"], "id": "LCZ-599"}
    saved(client, "LCC-3105")
    refused(client, store, at("LCC-3105", "replies/send"), send(), 409, "未结争议 LCZ-501、LCZ-599。依 HTL-2")


def test_any_of_the_legal_staff_may_send_where_the_dispute_is_closed(client):
    saved(client, "LCC-3102")
    made(client, at("LCC-3102", "replies/send"), send(by=SECOND))


def test_a_term_beyond_the_bottom_line_is_accepted_by_the_head_alone(client, store):
    """The dispute is closed here, so that the accepted term is the only reason left."""
    store.data["lg_disputes"]["LCZ-501"]["status"] = "已结"
    saved(client, "LCC-3105", ("HTC-4", ACCEPT))
    path = at("LCC-3105", "replies/send")
    refused(client, store, path, send(), 409, "第1版回复接受了超出底线的 HTC-4（赔偿责任上限）。依 HTL-2 由法务部负责人周婉清（LCE-1001）发出")
    assert progress(client, "LCC-3105")["who_may_send"]["only_the_head"] is True
    made(client, at("LCC-3105"), reply("LCC-3105", ("HTC-7", ACCEPT)))
    assert progress(client, "LCC-3105")["who_may_send"]["only_the_head"] is False
    made(client, path, send(2))


def test_only_the_latest_reply_on_the_latest_review_is_sent(client, store):
    path = at("LCC-3103", "replies/send")
    refused(client, store, path, send(), 409, "还没有保存回复", "未发出任何内容。")
    saved(client, "LCC-3103")
    made(client, at("LCC-3103"), reply("LCC-3103"))
    refused(client, store, path, send(1), 409, "最新一版为第2版")
    refused(client, store, path, send(3), 409, "没有第3版回复")
    review(client, "LCC-3103", [finding("LCC-3103", "HTC-5")])
    refused(client, store, path, send(2), 409, "依据审查意见第1版，而审查意见最新一版为第2版", "HTL-1")
    assert "应先依据最新一版保存回复" in progress(client, "LCC-3103")["in_the_way"][0]
    refused(client, store, at("LCC-3103"), reply("LCC-3103", version=2), 409, "没有对 HTC-5（质量保证期）表明意见")
    made(client, at("LCC-3103"), reply("LCC-3103", ("HTC-5", ACCEPT), version=2))
    made(client, path, send(3))


def test_a_send_names_a_person_and_a_contract_the_company_holds(client, store):
    saved(client, "LCC-3103")
    path = at("LCC-3103", "replies/send")
    for blank in BLANKS:
        refused(client, store, path, send(by=blank), 422, "sent_by")
    for body in ({"sent_by": CLERK}, {"reply_version": 1}, send(0), send(True), send(10 ** 30), {**send(), "clock": "09:00"}):
        refused(client, store, path, body, 422)
    refused(client, store, path, send(by="LCE-9999"), 404, "没有编号为 LCE-9999 的员工", "未发出任何内容。")
    refused(client, store, path, send(by="林思远"), 404)
    refused(client, store, at("LCC-3199", "replies/send"), send(), 404, "LCC-3199", "未发出任何内容。")
    refused(client, store, at("LCC-3199"), reply("LCC-3103"), 404, "LCC-3199", "未保存任何内容。")
    assert client.get(at("LCC-3199", "progress"), headers=H).status_code == 404
    made(client, path, send(by=f" \u00a0{CLERK.lower()}\u200b"))
    assert progress(client, "LCC-3103")["sent_reply"]["sent_by"] == CLERK


def test_a_contract_that_arrives_is_answered_and_a_reset_puts_all_back(client, store):
    before = json.dumps(store.data)
    ident = client.post("/admin/simulate/contract-received", headers=H).json()["item_id"]
    review(client, "LCC-3101")
    made(client, at(ident, "reviews"), {"rows": [{"topic": "HTC-1", "what_the_records_show": "一致。", "mark": "标准立场"}],
                                        "proposal": "交法务专员：各条款均为标准立场", "findings": []})
    made(client, at(ident), reply("LCC-3101"))
    made(client, at(ident, "replies/send"), send())
    assert client.post("/admin/reset/legal", headers=H).status_code == 200
    assert json.dumps(store.data) == before


def test_the_cases_stand_on_other_days():
    assert date.fromisoformat(SAMPLE_DAYS[-1]) == LAST_DAY and len(SAMPLE_DAYS) >= 12
    with company_on(SAMPLE_DAYS[0]) as (client, store):
        for day in SAMPLE_DAYS:
            store.settings.company_today = date.fromisoformat(day)
            store.reset()
            for ident in LINES:
                review(client, ident)
                if LINES[ident]:
                    refused(client, store, at(ident), reply(ident, (LINES[ident][-1][0], None)), 409, "HTL-1")
                made(client, at(ident), reply(ident))
                refused(client, store, at(ident, "replies/send"), send(by=CLERK if ident == "LCC-3105" else BUYER), 409, "HTL-2")
                assert made(client, at(ident, "replies/send"), send(by=SENDERS[ident]))["sent_reply"]["sent_on"] == day


def test_the_page_gives_the_rules_as_the_system_holds_them(store):
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "legal.md").read_text(encoding="utf-8")
    for rule in store.data["lg_procedures"].values():
        assert f"| {rule['id']} {rule['title']} | {rule['text']} |" in page
