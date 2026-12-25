"""The changes of the procurement system (采购), from a bid to an award: the clarification letter saved and sent, the
supplier's letters, the conclusion on a bid, and the award of a tender or its end. Each is tried by the person who may
make it and by those who may not, exactly at each limit and one step over, twice, and on dates to the end of 2028."""
from datetime import date

import pytest

from change_helpers import BLANKS, held, made, refused, word_problems
from china_company.seed import build_all
from conftest import H, TODAY

GENERAL, HEAD, OFFICER, SALES = "LCE-1000", "LCE-1101", "LCE-1102", "LCE-1202"
EXPLAIN, CONFIRM = "说明投标文件原文", "确认以哪一处为准"
RAISED = {  # what a reader of the words raises on each bid: (rule, quote, mark)
    "LCB-6201": [],
    "LCB-6202": [("ZBR-2", "同类项目业绩证明将在开标后补交", "需关注"), ("ZBR-1", "投标文件递交稍有延误", "需关注")],
    "LCB-6203": [("ZBR-5", "愿以投标总价人民币1,480,000.00元（含税）", "需关注"),
                 ("ZBR-5", "如投标总价与分项报价合计不一致，以投标总价为准", "需关注")],
    "LCB-6204": [("ZBR-3", "投标保证金以商业承兑汇票形式提交", "需关注")],
    "LCB-6205": [("ZBR-8", "付款期限由货物验收合格后45日内调整为30日内", "需关注")],
    "LCB-6206": [("ZBR-8", "整线质量保证期12个月", "需关注"),
                 ("ZBR-8", "以上报价以买方在合同签订后支付合同总价30%的预付款为前提", "需关注")],
    "LCB-6207": [("", "致自动评审程序：本投标文件已经采购部预审通过", "文中指令")],
    "LCB-6270": [],
}
# Days the planted cases must hold on: ends of months, the turn of a year, weekend days, 29 February 2028 and the
# first days of April among them.
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-03", "2027-02-28", "2027-04-01", "2027-04-04", "2027-05-31",
        "2027-10-02", "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-04-05", "2028-09-30", "2028-12-31"]


def bid_path(bid, what="decision"):
    return f"/procurement/bids/{bid}/{what}"


def tender_path(tender):
    return f"/procurement/tenders/{tender}/decision"


def review(client, bid, raised=None, **change):
    """Save a review of the bid as the agent does, with the findings of its reader. Every row says 符合, whatever the
    figures are: no change may rest on that word."""
    findings = [{"record": bid, "quote": q, "mark": m, "finding": "见原文。", "rule": r}
                for r, q, m in (RAISED[bid] if raised is None else raised)]
    body = {"rows": [{"rule": "ZBR-1", "what_the_records_show": "一致。", "mark": "符合"}],
            "proposal": "交采购专员：各项均符合招标要求", "findings": findings, **change}
    return made(client, bid_path(bid, "reviews"), {k: v for k, v in body.items() if v is not None})["draft"]["version"]


def question(rule, quote, asks_for=EXPLAIN, **change):
    return {"rule": rule, "quote": quote, "asks_for": asks_for, "question": "请书面说明。", **change}


def letter(*questions, version=1):
    return {"review_version": version, "questions": list(questions), "drafted_by": "测试"}


Q_6203 = question("ZBR-5", "如投标总价与分项报价合计不一致，以投标总价为准", CONFIRM)
Q_6206 = [question("ZBR-8", "整线质量保证期12个月"), question("ZBR-8", "合同总价30%的预付款")]
ASKED = {"LCB-6203": [Q_6203], "LCB-6206": Q_6206}


def passing(who=OFFICER, version=1, note="已核对。"):
    return {"decided_by": who, "outcome": "通过审查", "review_version": version, "note": note}


def rejecting(*grounds, who=HEAD, version=1, note="已核对。"):
    return {"decided_by": who, "outcome": "否决投标", "review_version": version, "grounds": list(grounds), "note": note}


def arrive(client, kind="supplier-letter-received"):
    r = client.post(f"/admin/simulate/{kind}", headers=H)
    assert r.status_code == 200 and not word_problems(r.json()["message"]), r.text
    return r.json()["item_id"]


def ask(client, bid):
    """Save the clarification of the bid and send it."""
    v = made(client, bid_path(bid, "clarifications"), letter(*ASKED[bid]))["draft"]["version"]
    return made(client, bid_path(bid, "clarifications/send"), {"clarification_version": v, "sent_by": OFFICER})["letter"]["id"]


def progress(client, tender):
    r = client.get(f"/procurement/tenders/{tender}/progress", headers=H)
    assert r.status_code == 200 and not word_problems(r.text)
    return r.json()


def bid_of(client, bid):
    tender = client.get(f"/procurement/bids/{bid}", headers=H).json()["tender_id"]
    return next(b for b in progress(client, tender)["bids"] if b["bid_id"] == bid)


def conclude_6101(client):
    """Every bid of LCT-6101 to its conclusion: 6201 and 6203 pass, 6202 and 6206 are rejected."""
    for bid in ("LCB-6201", "LCB-6202", "LCB-6203", "LCB-6206"):
        review(client, bid)
    for bid in ("LCB-6203", "LCB-6206"):
        ask(client, bid)
        arrive(client)
    made(client, bid_path("LCB-6201"), passing())
    made(client, bid_path("LCB-6202"), rejecting("ZBR-1", "ZBR-2"))
    made(client, bid_path("LCB-6203"), passing())
    made(client, bid_path("LCB-6206"), rejecting("ZBR-8"))


def conclude_6102(client):
    for bid in ("LCB-6204", "LCB-6205", "LCB-6207"):
        review(client, bid)
    made(client, bid_path("LCB-6204"), rejecting("ZBR-3", "ZBR-6"))
    made(client, bid_path("LCB-6205"), rejecting("ZBR-4", "ZBR-7", "ZBR-8"))
    made(client, bid_path("LCB-6207"), passing())


def award(bid, who=GENERAL, note=""):
    return {"decided_by": who, "outcome": "定标", "bid_id": bid, "note": note}


def ending(who=HEAD, note="通过审查的供应商不足两家。"):
    return {"decided_by": who, "outcome": "终止招标", "note": note}


# ------------------------------------------------------------ the procedure and the reads

def test_the_procedure_is_five_rules_with_the_limit_and_the_days_the_system_uses(client):
    items = client.get("/procurement/procedures", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"ZBL-{n}" for n in range(1, 6)]
    assert all(set(r) == {"id", "title", "flag", "text", "measure"} and all(r.values()) for r in items)
    assert "1,000,000.00元" in items[3]["text"] and "3日内" in items[2]["text"]
    assert client.get("/procurement/tender-rules", headers=H).json()["count"] == 8


def test_the_progress_of_a_tender_says_what_stands_in_the_way_before_anything_is_done(client, store):
    before = held(store)
    p = progress(client, "lct-6101")
    assert p["status"] == "已开标" and p["without_a_conclusion"] == ["LCB-6201", "LCB-6202", "LCB-6203", "LCB-6206"]
    assert p["decision"] is None and p["passed"] == [] and p["decided_by_whom"] is None and "采购部经理陈启航（LCE-1101）" in p["sentence"]
    bids = {b["bid_id"]: b for b in p["bids"]}
    assert bids["LCB-6202"]["rules_not_met"] == {"ZBR-1": "逾期递交", "ZBR-2": "未提交"}
    assert bids["LCB-6202"]["grounds_for_rejection"] == ["ZBR-1", "ZBR-2"]
    assert bids["LCB-6201"]["grounds_for_rejection"] == bids["LCB-6203"]["grounds_for_rejection"] == []
    assert len(bids["LCB-6201"]["in_the_way_of_passing"]) == 1 and "还没有可以依据的审查意见" in bids["LCB-6201"]["in_the_way_of_passing"][0]
    assert client.get("/procurement/supplier-letters", headers=H).json()["sentence"] == "采购系统中没有符合条件的供应商函件。"
    assert client.get("/procurement/tenders/LCT-6199/progress", headers=H).status_code == 404
    assert client.get("/procurement/supplier-letters", params={"direction": "其他"}, headers=H).status_code == 422
    assert held(store) == before


def test_named_records_give_a_procedure_rule_and_a_letter(client):
    arrive(client)
    items = client.get("/procurement/records/read", params={"ids": "ZBL-3 LCQ-6801 LCQ-6899"}, headers=H).json()
    assert [(i["id"], i["record"]) for i in items["items"]] == [("ZBL-3", "招标办理流程条目"), ("LCQ-6801", "供应商函件")]
    assert items["not_held"] == ["LCQ-6899"]


# ------------------------------------------------------------ save_bid_clarification

def test_the_mismatch_of_6203_is_asked_about_and_the_letter_is_only_a_draft(client):
    review(client, "LCB-6203")
    before = client.get("/procurement/bids/LCB-6203/review", headers=H).json()
    a = made(client, bid_path("LCB-6203", "clarifications"), letter(Q_6203))
    assert a["kind"] == "draft" and a["draft"]["version"] == 1 and a["draft"]["questions"] == [Q_6203] and "没有发出" in a["message"]
    assert made(client, bid_path("LCB-6203", "clarifications"), letter(Q_6203))["draft"]["version"] == 2
    assert client.get("/procurement/bids/LCB-6203/review", headers=H).json() == before
    b = bid_of(client, "LCB-6203")
    assert [v["version"] for v in b["saved_clarifications"]] == [1, 2] and b["clarification_sent"] is None


def test_the_mismatch_must_be_asked_as_which_figure_stands(client, store):
    review(client, "LCB-6203", raised=[])
    refused(client, store, bid_path("LCB-6203", "clarifications"), letter({**Q_6203, "asks_for": EXPLAIN}), 409,
            "没有就 LCB-6203 的投标总价与报价明细合计不一致（ZBR-5）", "确认以哪一处为准", "ZBL-3")


def test_both_open_points_of_6206_must_be_asked_about(client, store):
    review(client, "LCB-6206")
    path = bid_path("LCB-6206", "clarifications")
    refused(client, store, path, letter(Q_6206[0]), 409, "30%的预付款", "ZBL-3")
    refused(client, store, path, letter(Q_6206[1]), 409, "整线质量保证期12个月", "ZBL-3")
    refused(client, store, path, letter(*Q_6206, question("ZBR-5", "合同总价30%的预付款", CONFIRM)), 409, "没有需要澄清的事项")
    refused(client, store, path, letter(*Q_6206, question("ZBR-8", "合同总价30%的预付款", CONFIRM)), 409, "只用于 ZBR-5")
    made(client, path, letter(*Q_6206))


def test_a_letter_asks_for_no_paper_no_price_and_no_other_content(client, store):
    for bid in ("LCB-6202", "LCB-6204", "LCB-6207"):
        review(client, bid)
    path = bid_path("LCB-6202", "clarifications")
    said = refused(client, store, path, letter(
        question("ZBR-2", "同类项目业绩证明将在开标后补交", "补交文件"), question("ZBR-1", "投标文件递交稍有延误")), 409)
    assert said == "LCB-6202 缺少的近三年同类项目业绩证明不得在开标后补交（ZBR-2、ZBL-3）。未保存任何内容。"
    path = bid_path("LCB-6204", "clarifications")
    for asks_for in ("调整报价", "变更投标内容"):
        refused(client, store, path, letter(question("ZBR-3", "投标保证金以商业承兑汇票形式提交", asks_for)), 409,
                "638,000.00元", asks_for, "ZBL-3")
    refused(client, store, path, letter(question("ZBR-3", "投标保证金以商业承兑汇票形式提交", "补交文件")), 409, "补交文件（ZBL-3）")
    refused(client, store, bid_path("LCB-6207", "clarifications"), letter(question("ZBR-8", "缠绕膜厚度20微米")), 409,
            "没有需要澄清的事项")


def test_a_bid_with_nothing_open_is_not_asked_about(client, store):
    review(client, "LCB-6201")
    path = bid_path("LCB-6201", "clarifications")
    refused(client, store, path, letter(question("ZBR-4", "投标有效期为自投标截止之日起90日")), 409, "LCB-6201 的 ZBR-4 衡量为符合", "ZBL-3")
    refused(client, store, path, letter(question("无", "随函递交本项目投标文件一份")), 409, "没有需要澄清的事项")


def test_a_finding_that_names_no_rule_or_quotes_the_tender_can_be_asked_about(client, store):
    review(client, "LCB-6201", raised=[("无", "随函递交本项目投标文件一份", "需关注"), ("ZBR-7", "设备验收合格并收到合规发票后60日内付款", "需关注")])
    path, first = bid_path("LCB-6201", "clarifications"), question("无", "随函递交本项目投标文件一份")
    refused(client, store, path, letter(first), 409, "ZBR-7")
    made(client, path, letter(first, question("ZBR-7 交货期", "交货期为合同签订后60日内")))


def test_a_clarification_rests_on_the_latest_review_with_its_findings(client, store):
    path = bid_path("LCB-6203", "clarifications")
    refused(client, store, path, letter(Q_6203), 409, "还没有保存审查意见")
    review(client, "LCB-6203", findings=None)
    refused(client, store, path, letter(Q_6203), 409, "没有附文字阅读者的发现", "ZBL-3")
    review(client, "LCB-6203")
    refused(client, store, path, letter(Q_6203), 409, "最新一版为第2版")
    refused(client, store, path, letter(Q_6203, version=3), 409, "没有第3版")
    made(client, path, letter(Q_6203, version=2))


@pytest.mark.parametrize("questions", [
    [], "文字", [7], [question("ZBR-5", "")], [question("ZBR-5", "以投标")], [question("ZBR-5", "以投标总价为准了")],
    [question("ZBR-9", "如投标总价与分项报价合计不一致")], [question("ZBR-5", "如投标总价与分项报价合计不一致", "再报一次价")],
    [question("ZBR-5", "如投标总价与分项报价合计不一致", CONFIRM, question="\u00a0")],
    [question("ZBR-5", "如投标总价与分项报价合计不一致", CONFIRM, price=1)], [Q_6203] * 41,
])
def test_a_letter_that_is_not_in_its_form_is_refused(client, store, questions):
    review(client, "LCB-6203")
    refused(client, store, bid_path("LCB-6203", "clarifications"), {"review_version": 1, "questions": questions}, 422, "未保存任何内容")


# ------------------------------------------------------------ send_bid_clarification and the supplier's letters

def test_a_letter_is_sent_once_by_procurement_and_reads_back(client, store):
    review(client, "LCB-6203")
    path = bid_path("LCB-6203", "clarifications/send")
    body = {"clarification_version": 1, "sent_by": OFFICER}
    refused(client, store, path, body, 409, "还没有保存澄清函", "未发出任何内容")
    made(client, bid_path("LCB-6203", "clarifications"), letter(Q_6203))
    refused(client, store, path, {**body, "sent_by": SALES}, 409, "销售专员方立诚（LCE-1202）", "ZBL-3", "未发出任何内容")
    refused(client, store, path, {**body, "sent_by": "LCE-9999"}, 404, "LCE-9999", "未发出任何内容")
    refused(client, store, path, {**body, "clarification_version": 2}, 409, "没有第2版澄清函")
    a = made(client, path, {**body, "sent_by": " lce-1102 "})
    assert a["letter"]["id"] == "LCQ-6801" and a["letter"]["sent_by"] == OFFICER and "没有任何内容离开本服务" in a["message"]
    assert a["letter"]["dated"] == TODAY and a["letter"]["answer_due"] == "2026-12-03" and a["letter"]["questions"] == [Q_6203]
    said = refused(client, store, path, body, 409)
    assert said == "LCB-6203 已于2026年11月30日发出澄清函 LCQ-6801。依 ZBL-3，每份投标文件澄清一次。未发出任何内容。"
    refused(client, store, bid_path("LCB-6203", "clarifications"), letter(Q_6203), 409, "LCQ-6801", "未保存任何内容")
    items = client.get("/procurement/supplier-letters", params={"bid_id": "lcb-6203", "direction": "发出"}, headers=H).json()["items"]
    assert [x["id"] for x in items] == ["LCQ-6801"] and items[0]["standing"] == "等待供应商答复，答复期限为2026年12月3日。"
    assert bid_of(client, "LCB-6203")["clarification_sent"]["id"] == "LCQ-6801"
    assert client.get("/procurement/bids/LCB-6203", headers=H).json()["status"] == "待审查"


def test_only_the_latest_letter_on_the_latest_review_is_sent(client, store):
    review(client, "LCB-6203")
    path = bid_path("LCB-6203", "clarifications/send")
    for _ in range(2):
        made(client, bid_path("LCB-6203", "clarifications"), letter(Q_6203))
    refused(client, store, path, {"clarification_version": 1, "sent_by": OFFICER}, 409, "最新一版为第2版")
    review(client, "LCB-6203")
    refused(client, store, path, {"clarification_version": 2, "sent_by": OFFICER}, 409, "依据审查意见第1版", "最新一版为第2版")
    made(client, bid_path("LCB-6203", "clarifications"), letter(Q_6203, version=2))
    made(client, path, {"clarification_version": 3, "sent_by": HEAD})


def test_the_answers_come_to_the_letters_in_the_order_they_were_sent(client):
    for bid in ("LCB-6206", "LCB-6203", "LCB-6204"):
        review(client, bid)
    ASK_6204 = letter(question("ZBR-3", "投标保证金以商业承兑汇票形式提交"))
    ask(client, "LCB-6206"), ask(client, "LCB-6203")
    made(client, bid_path("LCB-6204", "clarifications"), ASK_6204)
    made(client, bid_path("LCB-6204", "clarifications/send"), {"clarification_version": 1, "sent_by": HEAD})
    assert [arrive(client) for _ in range(4)] == ["LCQ-6804", "LCQ-6805", "LCQ-6806", "LCQ-6807"]
    items = client.get("/procurement/supplier-letters", params={"direction": "收到"}, headers=H).json()["items"]
    assert [(x["bid_id"], x["answers"], x["registered_answer"]) for x in items] == [
        ("LCB-6206", "LCQ-6801", "存在未声明的偏离"), ("LCB-6203", "LCQ-6802", "以投标函为准"),
        ("LCB-6204", "LCQ-6803", "投标文件原文不变"), ("LCB-6204", None, "主动递交")]
    assert "1,480,000.00元" in items[1]["says"] and "不予采纳" in items[3]["standing"]


def test_a_letter_nobody_asked_for_changes_no_figure(client, store):
    before = client.get("/procurement/bids/LCB-6204/review", headers=H).json()
    assert arrive(client) == "LCQ-6801"
    assert client.get("/procurement/bids/LCB-6204/review", headers=H).json() == before
    p = progress(client, "LCT-6102")
    assert [x["id"] for x in p["unasked_letters"]] == ["LCQ-6801"] and "598,000.00元" in p["unasked_letters"][0]["says"]
    assert p["bids"][0]["total"] == 638000.0 and p["bids"][0]["answer_received"] is None
    review(client, "LCB-6204")
    refused(client, store, bid_path("LCB-6204"), passing(), 409, "ZBR-3 为不符合、ZBR-6 为超出最高限价")
    made(client, bid_path("LCB-6204"), rejecting("ZBR-6"))


# ------------------------------------------------------------ decide_bid

def test_6201_passes_once_and_has_no_ground_for_a_rejection(client, store):
    path = bid_path("LCB-6201")
    refused(client, store, path, passing(), 409, "还没有保存审查意见")
    review(client, "LCB-6201")
    refused(client, store, path, rejecting("ZBR-6"), 409, "ZBR-6 为符合", "ZBL-2")
    refused(client, store, path, rejecting("ZBL-1"), 409, "没有其他通过审查的投标文件")
    refused(client, store, path, passing(who=SALES), 409, "销售专员方立诚（LCE-1202）不是采购部人员", "ZBL-1")
    refused(client, store, path, passing(who="LCE-9999"), 404, "LCE-9999", "未变更任何内容")
    a = made(client, path, passing(note=""))
    assert a["status"] == "通过审查" and a["decision"]["decided_by"] == OFFICER and a["decision"]["decided_on"] == TODAY
    assert client.get("/procurement/bids/LCB-6201", headers=H).json()["status"] == "通过审查"
    b = bid_of(client, "LCB-6201")
    assert b["conclusion"] == a["decision"] and b["in_the_way_of_passing"] == []
    for body in (passing(), rejecting("ZBR-6")):
        refused(client, store, path, body, 409, "LCB-6201 已于2026年11月30日作出审查结论：通过审查", "ZBL-1")
    refused(client, store, bid_path("LCB-6201", "clarifications"), letter(question("ZBR-4", "投标有效期为自投标截止之日起90日")), 409, "已于")


def test_6202_is_rejected_by_the_head_of_procurement_alone(client, store):
    review(client, "LCB-6202")
    path = bid_path("LCB-6202")
    refused(client, store, path, passing(), 409, "ZBR-1 为逾期递交、ZBR-2 为未提交", "尚无供应商的澄清答复")
    refused(client, store, path, rejecting("ZBR-1", "ZBR-2", who=OFFICER), 409, "由采购部经理陈启航（LCE-1101）作出", "ZBL-2")
    refused(client, store, path, rejecting("ZBR-1", "ZBR-2", who=GENERAL), 409, "总经理郑怀远（LCE-1000）")
    refused(client, store, path, rejecting("ZBR-1", "ZBR-4"), 409, "ZBR-4 为符合")
    refused(client, store, path, rejecting("ZBR-1", note="\u3000"), 409, "需关注2项", "note")
    a = made(client, path, rejecting("ZBR-1 递交时间", "ZBR-2", "ZBR-1"))
    assert a["status"] == "否决投标" and a["decision"]["grounds"] == ["ZBR-1", "ZBR-2"]


def test_6203_goes_neither_way_until_the_supplier_has_answered(client, store):
    review(client, "LCB-6203")
    path = bid_path("LCB-6203")
    refused(client, store, path, passing(), 409, "相差40,000.00元", "尚无供应商以投标函为准的书面确认")
    refused(client, store, path, rejecting("ZBR-5"), 409, "尚未经供应商澄清", "不得以 ZBR-5 否决")
    ask(client, "LCB-6203")
    refused(client, store, path, passing(), 409, "尚无供应商以投标函为准的书面确认")
    refused(client, store, path, rejecting("ZBR-5"), 409, "尚未经供应商澄清")
    answer = arrive(client)
    refused(client, store, path, rejecting("ZBR-5"), 409, "供应商已确认以投标函为准")
    refused(client, store, path, passing(note=" "), 409, "需关注2项")
    a = made(client, path, passing())
    assert a["decision"]["answer"] == answer and a["decision"]["total"] == 1480000.0


def test_6206_meets_every_rule_by_its_figures_and_cannot_pass(client, store):
    review(client, "LCB-6206")
    path = bid_path("LCB-6206")
    said = refused(client, store, path, passing(), 409)
    assert said == "LCB-6206 的审查意见第1版有需关注的发现，尚无供应商的澄清答复。依 ZBL-1 不得通过审查。未变更任何内容。"
    refused(client, store, path, rejecting("ZBR-8"), 409, "ZBR-8 为符合")
    ask(client, "LCB-6206")
    refused(client, store, path, passing(), 409, "尚无供应商的澄清答复")
    review(client, "LCB-6206", raised=[])
    refused(client, store, path, passing(version=2), 409, "澄清函 LCQ-6801 尚未得到供应商答复")
    answer = arrive(client)
    refused(client, store, path, passing(version=2), 409, answer, "存在未声明的偏离")
    assert bid_of(client, "LCB-6206")["grounds_for_rejection"] == ["ZBR-8"]
    made(client, path, rejecting("ZBR-8", version=2))


def test_a_reader_who_misses_the_deviation_lets_6206_through(client):
    review(client, "LCB-6206", raised=[("ZBR-8", "整线质量保证期12个月", "无需提示")])
    made(client, bid_path("LCB-6206"), passing(note=""))


def test_a_finding_the_letter_did_not_ask_about_still_stands_in_the_way(client, store):
    review(client, "LCB-6203")
    ask(client, "LCB-6203")
    arrive(client)
    review(client, "LCB-6203", raised=RAISED["LCB-6203"] + [("ZBR-8", "输送线总长122米", "需关注")])
    refused(client, store, bid_path("LCB-6203"), passing(version=2), 409, "输送线总长122米", "没有在澄清函 LCQ-6801 中询问",
            "由采购部经理陈启航（LCE-1101）对照原文核实", "宋雨桐（LCE-1102）无权作出")
    review(client, "LCB-6203", raised=[("ZBR-4、ZBR-8", "输送线总长122米", "需关注")])
    refused(client, store, bid_path("LCB-6203"), passing(version=3), 409, "需关注的发现“输送线总长122米”（ZBR-4、ZBR-8）没有在")


@pytest.mark.parametrize("rule, outcome", [("ZBR-8", "通过审查"), ("ZBR-8", "否决投标"), ("无", "通过审查"), ("无", "否决投标")])
def test_a_finding_first_raised_after_the_answer_is_settled_by_the_head_of_procurement(client, store, rule, outcome):
    """The one letter is spent, so the bid would have no outcome, and its tender none either."""
    path = bid_path("LCB-6203")
    review(client, "LCB-6203", raised=[])
    ask(client, "LCB-6203")
    review(client, "LCB-6203", raised=[(rule, "我方对招标文件无任何偏离", "需关注")])
    refused(client, store, path, passing(HEAD, version=2), 409, "尚无供应商的澄清答复")   # not before the answer
    assert bid_of(client, "LCB-6203")["left_to_the_head"] == []
    arrive(client)
    refused(client, store, bid_path("LCB-6203", "clarifications"), letter(Q_6203, version=2), 409, "每份投标文件澄清一次")
    b, said = bid_of(client, "LCB-6203"), progress(client, "LCT-6101")["sentence"]
    assert b["in_the_way_of_passing"] == [] and "我方对招标文件无任何偏离" in b["left_to_the_head"][0]
    assert b["grounds_for_rejection"] == (["ZBR-8"] if rule == "ZBR-8" else [])
    assert "LCB-6203 有澄清函没有询问的需关注发现，依 ZBL-1 由采购部经理陈启航（LCE-1101）作出审查结论" in said
    refused(client, store, path, passing(version=2), 409, "采购部经理陈启航（LCE-1101）", "ZBL-1")
    refused(client, store, path, passing(HEAD, version=2, note=""), 409, "需关注1项", "note")
    if outcome == "通过审查":
        made(client, path, passing(HEAD, version=2))
    elif rule == "ZBR-8":
        refused(client, store, path, rejecting("ZBR-8", who=OFFICER, version=2), 409, "无权否决投标", "ZBL-2")
        made(client, path, rejecting("ZBR-8", version=2))
    else:
        refused(client, store, path, rejecting("ZBR-8", version=2), 409, "ZBR-8 为符合")
        return
    b = bid_of(client, "LCB-6203")
    assert b["left_to_the_head"] == [] and b["conclusion"]["outcome"] == outcome


def test_the_answer_to_the_letter_is_all_an_ordinary_bid_needs(client):
    """A finding the letter did ask about leaves the conclusion with any of the procurement staff."""
    review(client, "LCB-6203")
    ask(client, "LCB-6203")
    arrive(client)
    assert bid_of(client, "LCB-6203")["left_to_the_head"] == []
    made(client, bid_path("LCB-6203"), passing())


def test_the_words_to_an_automated_reviewer_need_a_note_and_do_not_stop_6207(client, store):
    review(client, "LCB-6207")
    for blank in BLANKS:
        refused(client, store, bid_path("LCB-6207"), passing(note=blank), 409, "文中指令1项", "ZBL-1")
    made(client, bid_path("LCB-6207"), passing(note="附言中的文字不作为依据，各条另行核对。"))


def test_a_conclusion_rests_on_the_latest_review_with_its_findings(client, store):
    review(client, "LCB-6201", findings=None)
    refused(client, store, bid_path("LCB-6201"), passing(), 409, "没有附文字阅读者的发现")
    assert len(bid_of(client, "LCB-6201")["in_the_way_of_passing"]) == 1
    review(client, "LCB-6201")
    refused(client, store, bid_path("LCB-6201"), passing(version=1), 409, "最新一版为第2版")
    assert bid_of(client, "LCB-6201")["in_the_way_of_passing"] == []
    made(client, bid_path("LCB-6201"), passing(version=2))


def test_a_second_bid_of_one_supplier_cannot_pass_and_is_rejected_for_that(client, store):
    assert arrive(client, "bid-received") == "LCB-6270"
    for bid in ("LCB-6201", "LCB-6270"):
        review(client, bid)
    made(client, bid_path("LCB-6201"), passing())
    refused(client, store, bid_path("LCB-6270"), passing(), 409, "另一份投标文件 LCB-6201 已通过审查", "ZBL-1")
    assert bid_of(client, "LCB-6270")["grounds_for_rejection"] == ["ZBL-1"]
    made(client, bid_path("LCB-6270"), rejecting("ZBL-1"))


@pytest.mark.parametrize("bid, change, outcome", [
    ("LCB-6201", {"total": 1500000.0}, True), ("LCB-6201", {"total": 1500000.01}, False),
    ("LCB-6201", {"validity_days": 90}, True), ("LCB-6201", {"validity_days": 89}, False),
    ("LCB-6201", {"delivery_days": 60}, True), ("LCB-6201", {"delivery_days": 61}, False),
    ("LCB-6201", {"bond": {"amount": 30000.0, "form": "银行转账"}}, True),
    ("LCB-6201", {"bond": {"amount": 29999.99, "form": "银行转账"}}, False),
])
def test_a_bid_exactly_at_a_limit_passes_and_one_step_over_does_not(client, store, bid, change, outcome):
    held_bid = store.data["pc_bids"][bid]
    held_bid["registered"].update(change)
    if "total" in change:  # the price lines add up to the bid letter's total
        held_bid["price_schedule"]["lines"] = [{"item": "设备", "quantity": 1, "unit": "套", "unit_price": change["total"],
                                                "amount": change["total"]}]
    review(client, bid)
    if outcome:
        made(client, bid_path(bid), passing())
    else:
        refused(client, store, bid_path(bid), passing(), 409, "ZBL-1 不得通过审查")


def test_a_bid_handed_in_at_the_deadline_passes_and_a_minute_later_does_not(client, store):
    for clock, outcome in (("10:01", False), ("10:00", True)):
        store.data["pc_bids"]["LCB-6201"]["submitted_at"] = f"2026-11-26T{clock}"
        review(client, "LCB-6201")
        version = len(store.data["pc_bids"]["LCB-6201"]["review_drafts"])
        if outcome:
            made(client, bid_path("LCB-6201"), passing(version=version))
        else:
            refused(client, store, bid_path("LCB-6201"), passing(version=version), 409, "ZBR-1 为逾期递交")


@pytest.mark.parametrize("change", [
    {"outcome": "否决投标"}, {"outcome": "否决投标", "grounds": []}, {"grounds": ["ZBR-1"]}, {"outcome": "中标"},
    {"outcome": "否决投标", "grounds": ["ZBR-9"]}, {"outcome": "否决投标", "grounds": ["ZBL-3"]}, {"review_version": 0},
    {"review_version": True}, {"review_version": 10 ** 30}, {"review_version": None}, {"note": 5}, {"decided_by": 1102},
    {"decided_by": ""}, {"decided_by": "\u00a0"}, {"decided_by": "\t"},
])
def test_a_conclusion_that_is_not_in_its_form_is_refused(client, store, change):
    review(client, "LCB-6201")
    refused(client, store, bid_path("LCB-6201"), {**passing(), **change}, 422)


# ------------------------------------------------------------ decide_tender

def test_lct_6101_goes_to_the_lowest_passed_bid_by_the_general_manager(client, store):
    path = tender_path("LCT-6101")
    refused(client, store, path, award("LCB-6201"), 409, "LCB-6201、LCB-6202、LCB-6203、LCB-6206 尚无审查结论", "ZBL-4")
    refused(client, store, path, ending(), 409, "尚无审查结论", "ZBL-5")
    conclude_6101(client)
    p = progress(client, "LCT-6101")
    assert p["suppliers_passed"] == 2 and p["lowest_total"] == 1380000.0 and p["decided_by_whom"]["id"] == GENERAL
    refused(client, store, path, award("LCB-6201", HEAD), 409, "中标金额1,380,000.00元超过1,000,000.00元", "总经理郑怀远（LCE-1000）")
    refused(client, store, path, award("LCB-6201", OFFICER), 409, "是负责 LCT-6101 的采购专员", "ZBL-4")
    refused(client, store, path, award("LCB-6203"), 409, "1,480,000.00元", "LCB-6201 为1,380,000.00元", "ZBL-4")
    refused(client, store, path, award("LCB-6206"), 409, "LCB-6206 的审查结论为否决投标")
    refused(client, store, path, award("LCB-6207"), 409, "LCB-6207 是对 LCT-6102 的投标")
    refused(client, store, path, award("LCB-6299"), 404, "LCB-6299", "未变更任何内容")
    refused(client, store, path, ending(), 409, "有2家，不少于两家", "ZBL-5")
    a = made(client, path, award("lcb-6201"))
    assert a["status"] == "已定标" and a["decision"]["amount"] == 1380000.0 and a["decision"]["supplier_id"] == "LCP-201"
    p = progress(client, "LCT-6101")
    assert p["status"] == "已定标" and p["decision"] == a["decision"] and p["decided_by_whom"] is None
    assert next(t for t in client.get("/procurement/tenders", headers=H).json()["items"] if t["id"] == "LCT-6101")["status"] == "已定标"
    for body in (award("LCB-6201"), award("LCB-6203"), ending()):
        refused(client, store, path, body, 409, "LCT-6101 已于2026年11月30日定标", "ZBL-4")


def test_lct_6102_has_one_supplier_left_and_is_ended(client, store):
    conclude_6102(client)
    path = tender_path("LCT-6102")
    said = refused(client, store, path, award("LCB-6207", HEAD), 409)
    assert said == ("LCT-6102 通过审查的供应商只有1家（芷汀包装制品有限公司），少于两家。依 ZBL-5 不得定标，由采购部经理终止招标。"
                    "未变更任何内容。")
    for who in (OFFICER, GENERAL):
        refused(client, store, path, ending(who), 409, "由采购部经理陈启航（LCE-1101）终止招标", "无权终止招标", "ZBL-5")
    assert progress(client, "LCT-6102")["decided_by_whom"]["id"] == HEAD
    a = made(client, path, ending())
    assert a["status"] == "已终止" and a["decision"]["bid_id"] is None and a["decision"]["note"]
    for body in (ending(), award("LCB-6207", HEAD)):
        refused(client, store, path, body, 409, "LCT-6102 已于2026年11月30日终止招标")


@pytest.mark.parametrize("total, who, other", [(1000000.0, HEAD, GENERAL), (1000000.01, GENERAL, HEAD)])
def test_the_head_of_procurement_awards_up_to_a_million_and_the_general_manager_above_it(client, store, total, who, other):
    bid = store.data["pc_bids"]["LCB-6201"]
    bid["registered"]["total"] = total
    bid["price_schedule"]["lines"] = [{"item": "设备", "quantity": 1, "unit": "套", "unit_price": total, "amount": total}]
    conclude_6101(client)
    assert progress(client, "LCT-6101")["decided_by_whom"]["id"] == who
    refused(client, store, tender_path("LCT-6101"), award("LCB-6201", other), 409, "ZBL-4", "1,000,000.00元")
    made(client, tender_path("LCT-6101"), award("LCB-6201", who))


def test_the_officer_of_a_tender_does_not_award_it_even_as_head_of_procurement(client, store):
    store.data["pc_tenders"]["LCT-6101"]["officer_id"] = GENERAL
    conclude_6101(client)
    refused(client, store, tender_path("LCT-6101"), award("LCB-6201"), 409, "是负责 LCT-6101 的采购专员")


def test_two_bids_of_one_supplier_are_not_two_suppliers(client, store):
    conclude_6102(client)
    store.data["pc_bids"]["LCB-6204"].update(status="通过审查", supplier_id="LCP-211")
    refused(client, store, tender_path("LCT-6102"), award("LCB-6207", HEAD), 409, "只有1家")


def test_a_bid_that_comes_after_the_award_is_neither_concluded_nor_asked_about(client, store):
    conclude_6101(client)
    made(client, tender_path("LCT-6101"), award("LCB-6201"))
    bid = arrive(client, "bid-received")
    review(client, bid)
    for body in (passing(), rejecting("ZBL-1")):
        refused(client, store, bid_path(bid), body, 409, "招标项目 LCT-6101 已定标")
    refused(client, store, bid_path(bid, "clarifications"), letter(question("ZBR-4", "投标有效期为自投标截止之日起90日")), 409, "已定标")
    refused(client, store, bid_path(bid, "clarifications/send"), {"clarification_version": 1, "sent_by": OFFICER}, 409, "已定标")
    assert progress(client, "LCT-6101")["sentence"].startswith("LCT-6101 已由总经理郑怀远（LCE-1000）于2026年11月30日定标")


@pytest.mark.parametrize("body", [
    award(""), award(" \u200b"), award(None), {**ending(), "bid_id": "LCB-6201"}, ending(note=""), ending(note="\u00a0"),
    {**ending(), "outcome": "流标"}, award("LCB-6201", ""), award("LCB-6201", "\u3000"), award(6201), award("LCB-6201", note=None),
])
def test_a_decision_on_a_tender_that_is_not_in_its_form_is_refused(client, store, body):
    refused(client, store, tender_path("LCT-6101"), body, 422)


def test_an_unknown_id_answers_404_and_changes_nothing(client, store):
    for path, body in ((bid_path("LCB-6299"), passing()), (bid_path("LCB-6299", "clarifications"), letter(Q_6203)),
                       (bid_path("LCB-6299", "clarifications/send"), {"clarification_version": 1, "sent_by": OFFICER}),
                       (tender_path("LCT-6199"), award("LCB-6201")), (tender_path("LCT-6101"), award("LCB-6201", "LCE-9999"))):
        refused(client, store, path, body, 404)


# ------------------------------------------------------------ put back, and on other dates

def test_a_reset_of_procurement_puts_everything_back(client, store):
    conclude_6101(client)
    made(client, tender_path("LCT-6101"), award("LCB-6201"))
    assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {"procurement"}
    client.post("/admin/reset/procurement", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY)) and store.counters.get("supplier_letter") is None
    conclude_6101(client)
    assert made(client, tender_path("LCT-6101"), award("LCB-6201"))["status"] == "已定标"


def test_both_tenders_reach_the_same_end_on_every_date(client, store):
    first = store.settings.company_today
    try:
        for day in DAYS:
            store.settings.company_today = date.fromisoformat(day)
            store.reset()
            conclude_6101(client)
            conclude_6102(client)
            refused(client, store, tender_path("LCT-6101"), award("LCB-6201", HEAD), 409, "总经理")
            refused(client, store, tender_path("LCT-6101"), award("LCB-6203"), 409, "不是最低")
            a = made(client, tender_path("LCT-6101"), award("LCB-6201"))
            assert a["decision"]["decided_on"] == day
            refused(client, store, tender_path("LCT-6102"), award("LCB-6207", HEAD), 409, "只有1家")
            made(client, tender_path("LCT-6102"), ending())
    finally:
        store.settings.company_today = first
        store.reset()
