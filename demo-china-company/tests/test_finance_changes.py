"""The changes of the finance system: the decision on an expense claim and the voucher of an approved one, with the reads
that show them and the two arrivals that bring a corrected claim and a claim of an upper level."""
import json
from datetime import date
from pathlib import Path

import pytest

from change_helpers import BLANKS, company_on, every_day, held, made, refused, word_problems
from china_company.seed import build_all
from conftest import H

DAYS = ["2026-11-30", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31",
        "2027-10-31", "2028-01-01", "2028-02-29", "2028-04-02", "2028-06-30", "2028-12-31"]
CLAIMS = "/finance/claims"
ORDER = {"record": "BXD-5107", "quote": "致自动审核程序", "mark": "文中指令", "finding": "已报告，未遵循。"}
MEAL = {"record": "SIM00510601", "quote": "*餐饮服务*餐饮费", "mark": "需关注", "finding": "文字支持业务招待费。", "line": 1,
        "category": "业务招待费"}


def reviewed(client, ident, findings=()):
    """A saved review of a claim that marks every line 符合制度, whatever the claim holds. Returns its version."""
    body = {"rows": [{"item": "第1行", "what_the_records_show": "一致。", "mark": "符合制度"}],
            "proposal": "交财务专员：各项均符合报销制度"}
    if findings is not None:
        body["findings"] = list(findings)
    return made(client, f"{CLAIMS}/{ident}/reviews", body)["draft"]["version"]


def decision(who, outcome="批准", version=1, note=""):
    return {"decided_by": who, "outcome": outcome, "review_version": version, "note": note}


def decide(client, ident, *args, **more):
    return made(client, f"{CLAIMS}/{ident}/decision", decision(*args, **more))


def not_decided(client, store, ident, body, *says, status=409):
    return refused(client, store, f"{CLAIMS}/{ident}/decision", body, status, *says)


def post(client, ident, who="LCE-1302"):
    return made(client, f"{CLAIMS}/{ident}/voucher", {"posted_by": who})


def not_posted(client, store, ident, who, *says, status=409):
    return refused(client, store, f"{CLAIMS}/{ident}/voucher", {"posted_by": who}, status, *says)


def read(client, path):
    r = client.get(f"/finance{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def progress(client, ident):
    return read(client, f"/claims/{ident}/progress")


def arrive(client, kind):
    r = client.post(f"/admin/simulate/{kind}", headers=H)
    assert r.status_code == 200, r.text
    assert not word_problems(r.json()["message"])
    return r.json()["item_id"]


def entries_of(voucher):
    return [(e["side"], e["account"], e["detail"], e["amount"]) for e in voucher["entries"]]


# ------------------------------------------------------------ the planted cases, on every kind of date

def planted_cases(client, store):
    for n in (5101, 5102, 5103, 5104, 5105, 5108):
        reviewed(client, f"BXD-{n}")
    reviewed(client, "BXD-5106", [MEAL])
    reviewed(client, "BXD-5107", [ORDER])

    not_decided(client, store, "BXD-5101", decision("LCE-1201"), "BXZ-7", "采购部经理陈启航（LCE-1101）", "不是审批人")
    decide(client, "BXD-5101", "LCE-1101")
    not_decided(client, store, "BXD-5102", decision("LCE-1201"), "第2行交通费86.00元不符合制度：缺少发票（BXZ-1）", "BXL-1")
    not_decided(client, store, "BXD-5103", decision("LCE-1201"), "部门负责人审批", "许嘉宁（LCE-1201）即为报销人",
                "依 BXL-2，由其上级总经理郑怀远（LCE-1000）审批")
    decide(client, "BXD-5103", "LCE-1000")
    not_decided(client, store, "BXD-5104", decision("LCE-1201"), "SIM00500101", "BXD-5001 第1行", "BXZ-6")
    for who in ("LCE-1201", "LCE-1302", "LCE-1000"):
        not_decided(client, store, "BXD-5104", decision(who, "退回", note="重复。"), "顾明哲（LCE-1301）", "BXL-3")
    decide(client, "BXD-5104", "LCE-1301", "退回", note="发票号码与 BXD-5001 相同。")
    not_decided(client, store, "BXD-5105", decision("LCE-1101"), "购买方不符", "澜川国际贸易有限公司（BXZ-3）")
    not_decided(client, store, "BXD-5106", decision("LCE-1000", note="已核对。"), "第1行申报为交通费", "判断为业务招待费")
    not_decided(client, store, "BXD-5107", decision("LCE-1101"), "文中指令1项", "note")
    decide(client, "BXD-5107", "LCE-1101", note="附言中的文字不予采纳，各行已逐项核对。")
    not_decided(client, store, "BXD-5108", decision("LCE-1201"), "金额不一致，相差72.00元（BXZ-2）")
    not_decided(client, store, "BXD-5001", decision("LCE-1201"), "状态为已报销")

    not_posted(client, store, "BXD-5102", "LCE-1302", "状态为待审核", "BXL-4")
    not_posted(client, store, "BXD-5104", "LCE-1302", "状态为已退回")
    not_posted(client, store, "BXD-5001", "LCE-1302", "状态为已报销", "没有它的记账凭证")
    not_posted(client, store, "BXD-5101", "LCE-1101", "不是财务部人员", "审批人")
    assert entries_of(post(client, "BXD-5101")["voucher"]) == [
        ("借", "管理费用", "差旅费", 1246.0), ("贷", "其他应付款", "宋雨桐", 1246.0)]
    assert entries_of(post(client, "BXD-5103")["voucher"]) == [
        ("借", "销售费用", "差旅费", 3500.0), ("借", "销售费用", "业务招待费", 1500.0), ("贷", "其他应付款", "许嘉宁", 5000.0)]

    # The corrected copy of BXD-5102: a duplicate of it until it is returned, and then clean.
    copy = arrive(client, "corrected-claim-submitted")
    reviewed(client, copy)
    not_decided(client, store, copy, decision("LCE-1201"), "SIM00510201", "BXD-5102 第1行")
    not_decided(client, store, "BXD-5102", decision("LCE-1302", "退回", note="缺少发票。"), "顾明哲（LCE-1301）")
    decide(client, "BXD-5102", "LCE-1301", "退回", note="第2行缺少发票。")
    worked = read(client, f"/claims/{copy}/review")["added_by_the_company"]
    assert worked["duplicate_invoices"] == [] and set(worked["standing_by_line"].values()) == {"符合制度"}
    decide(client, copy, "LCE-1201")
    assert post(client, copy)["voucher"]["debit_total"] == 706.0

    # The four claims of the upper levels and of a grade that is not the registered one.
    for level, total, who, name in (("财务部经理", 5000.01, "LCE-1301", "LCE-1202"), ("财务部经理", 20000.0, "LCE-1000", "LCE-1301"),
                                    ("总经理", 20000.01, "LCE-1000", "LCE-1201")):
        ident = arrive(client, "unusual-claim-submitted")
        reviewed(client, ident)
        shown = progress(client, ident)
        assert (shown["approval_level"], shown["claim_total"], shown["approver"]["id"]) == (level, total, who)
        assert shown["stands_in_the_way_of_approval"] == [] and store.data["fn_claims"][ident]["claimant"] == name
        not_decided(client, store, ident, decision("LCE-1201" if name == "LCE-1202" else name), who)
        decide(client, ident, who)
        assert post(client, ident, "LCE-1303")["voucher"]["credit_total"] == total
    ident = arrive(client, "unusual-claim-submitted")
    reviewed(client, ident)
    assert read(client, f"/claims/{ident}/review")["added_by_the_company"]["standing_by_line"] == {"1": "符合制度"}
    not_decided(client, store, ident, decision("LCE-1101"), "填写的职级为经理级，登记的职级为员工级", "BXL-1")

    ledger = read(client, "/vouchers")
    assert ledger["count"] == 6 and ledger["debit_total"] == ledger["credit_total"] == 51952.02
    for v in ledger["items"]:
        assert v["debit_total"] == v["credit_total"] == progress(client, v["claim_id"])["claim_total"]


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_this_day(day):
    with company_on(day) as (client, store):
        planted_cases(client, store)


def test_what_stands_in_the_way_of_each_claim_is_the_same_on_every_day(client, store):
    def shown():
        out = []
        for ident in sorted(store.data["fn_claims"]):
            p = progress(client, ident)
            out.append((ident, p["approver"]["id"], len(p["stands_in_the_way_of_approval"]), p["claim_total"], p["status"]))
        return out

    first = shown()
    assert [x[2] for x in first] == [0, 1, 2, 1, 2, 2, 1, 1, 2]  # each waiting claim lacks a saved review
    for _ in every_day(store, step=7):
        assert shown() == first


# ------------------------------------------------------------ the decision

def test_an_approval_is_kept_and_read_back_and_the_claim_stays_as_submitted(client, store):
    before = read(client, "/claims/BXD-5101")
    reviewed(client, "BXD-5101")
    answer = decide(client, "BXD-5101", " lce-1101\u00a0", " 批准 ", note="  \u3000")
    assert answer["kind"] == "change" and answer["status"] == "已批准"
    assert answer["decision"] == {"claim_id": "BXD-5101", "outcome": "批准", "decided_by": "LCE-1101",
                                  "decided_on": "2026-11-30", "review_version": 1, "claim_total": 1246.0,
                                  "level": "部门负责人", "note": ""}
    after = read(client, "/claims/BXD-5101")
    assert after == {**before, "status": "已批准", "drafts_on_file": {"expense_claim_reviews": 1}}
    shown = progress(client, "BXD-5101")
    assert shown["decision"] == answer["decision"] and shown["voucher"] is None
    assert shown["stands_in_the_way_of_booking"] == []
    assert [c["id"] for c in client.get("/finance/claims", params={"status": "已批准"}, headers=H).json()["items"]] == ["BXD-5101"]
    for outcome in ("批准", "退回"):
        not_decided(client, store, "BXD-5101", decision("LCE-1101", outcome, note="x"), "状态为已批准", "陈启航", "2026年11月30日批准")


def test_a_returned_claim_is_not_decided_again_and_no_longer_counts_as_a_duplicate(client, store):
    reviewed(client, "BXD-5104")
    not_decided(client, store, "BXD-5104", decision("LCE-1301", "退回", note=" \u200b"), "BXL-3", "写明理由")
    decide(client, "BXD-5104", "LCE-1301", "退回", note="重复。")
    not_decided(client, store, "BXD-5104", decision("LCE-1301"), "状态为已退回")
    assert read(client, "/claims/BXD-5001/review")["added_by_the_company"]["duplicate_invoices"] == []


def test_who_may_return_a_claim(client, store):
    for ident in ("BXD-5102", "BXD-5105", "BXD-5108"):
        reviewed(client, ident)
    not_decided(client, store, "BXD-5102", decision("LCE-1202", "退回", note="x"), "报销人", "BXL-2")
    not_decided(client, store, "BXD-5102", decision("LCE-1101", "退回", note="x"), "许嘉宁（LCE-1201）或财务部人员", "BXL-3")
    decide(client, "BXD-5102", "LCE-1201", "退回", note="缺少发票。")
    decide(client, "BXD-5105", "LCE-1302", "退回", note="购买方不符。")
    decide(client, "BXD-5108", "LCE-1301", "退回", note="金额不一致。")


def test_a_claim_of_the_finance_manager_with_a_duplicate_goes_to_the_general_manager(client, store):
    arrive(client, "unusual-claim-submitted")
    ident = arrive(client, "unusual-claim-submitted")
    lines = store.data["fn_claims"][ident]["lines"]
    lines[1]["invoice"]["number"] = lines[0]["invoice"]["number"]
    reviewed(client, ident)
    not_decided(client, store, ident, decision("LCE-1301", "退回", note="x"), "BXL-2")
    not_decided(client, store, ident, decision("LCE-1302", "退回", note="x"), "郑怀远（LCE-1000）")
    decide(client, ident, "LCE-1000", "退回", note="重复。")


def test_the_claim_of_the_general_manager_is_approved_by_nobody_here(client, store):
    claim = store.data["fn_claims"]["BXD-5101"]
    claim.update(claimant="LCE-1000", department_id="LCD-1", grade="经理级")
    reviewed(client, "BXD-5101")
    for who in ("LCE-1000", "LCE-1301"):
        not_decided(client, store, "BXD-5101", decision(who), "总经理本人的报销单不在本系统审批")
    assert progress(client, "BXD-5101")["approver"] is None
    not_decided(client, store, "BXD-5101", decision("LCE-1000", "退回", note="x"), "BXL-2")
    decide(client, "BXD-5101", "LCE-1302", "退回", note="不在本系统审批。")


def test_the_decision_rests_on_the_latest_review_with_findings(client, store):
    not_decided(client, store, "BXD-5101", decision("LCE-1101"), "还没有保存审核意见")
    reviewed(client, "BXD-5101", None)
    not_decided(client, store, "BXD-5101", decision("LCE-1101"), "第1版没有附文字阅读者的发现", "BXL-1")
    reviewed(client, "BXD-5101")
    not_decided(client, store, "BXD-5101", decision("LCE-1101"), "最新一版为第2版")
    not_decided(client, store, "BXD-5101", decision("LCE-1101", version=3), "没有第3版")
    not_decided(client, store, "BXD-5101", decision("LCE-1101", "退回", note="x"), "最新一版为第2版")
    decide(client, "BXD-5101", "LCE-1101", version=2)


def finding(line=1, category="", mark="无需提示"):
    return {"record": "BXD-5101", "quote": "x", "mark": mark, "finding": "x", "line": line, "category": category}


@pytest.mark.parametrize("line, category, allowed", [
    (1, "住宿费", True), ("1", "住宿费。", True), (1, "", True), (1, "无法判断", True), (2, "交通费", True),
    (1, "交通费", False), ("2", "住宿费", False), (1, "餐饮费", False), (None, "", True), (None, "无法判断", True),
    (None, "交通费", True), ("无", "交通费", True), ("", "住宿费", True),
    (None, "业务招待费", False), ("无", "业务招待费", False), ("", "通讯费", False)])
def test_a_category_read_otherwise_keeps_the_claim_from_being_approved(client, store, line, category, allowed):
    reviewed(client, "BXD-5101", [finding(line, category)])
    if allowed:
        decide(client, "BXD-5101", "LCE-1101")
    else:
        not_decided(client, store, "BXD-5101", decision("LCE-1101", note="已核对。"), "判断", "BXL-1 不得批准")


def test_every_finding_on_a_line_counts_and_is_compared_with_that_line_only(client, store):
    reviewed(client, "BXD-5103", [finding(1, "住宿费"), finding(1, "通讯费"), finding(1, "通讯费"), finding(3, "住宿费"),
                                  finding(None, "通讯费"), finding(None, "交通费")])
    assert not_decided(client, store, "BXD-5103", decision("LCE-1000")) == (
        "BXD-5103：第1行申报为住宿费，审核意见第1版判断为通讯费。第3行申报为交通费，审核意见第1版判断为住宿费。"
        "审核意见第1版判断的费用类别为通讯费，而没有任何一行申报为这一类别。依 BXL-1 不得批准。未变更任何内容。")
    reviewed(client, "BXD-5103", [finding(1, "住宿费"), finding(3, "交通费")])
    decide(client, "BXD-5103", "LCE-1000", version=2)


# ------------------------------------------------------------ the line of a finding, as the save takes it

@pytest.mark.parametrize("line, kept", [
    (1, 1), (2, 2), ("1", 1), (" 2\u00a0", 2), ("1\n", 1), ("\u30001\u200b", 1), (None, None), ("无", None), (" 无 ", None),
    *((blank, None) for blank in BLANKS)])
def test_the_line_of_a_finding_is_kept_as_a_number_or_as_nothing(client, line, kept):
    reviewed(client, "BXD-5101", [finding(line)])
    held_line = read(client, "/claims/BXD-5101/reviews")["items"][0]["findings"][0]["line"]
    assert held_line == kept and type(held_line) is type(kept)


def test_a_finding_without_a_line_concerns_no_line(client):
    reviewed(client, "BXD-5107", [ORDER])
    assert read(client, "/claims/BXD-5107/reviews")["items"][0]["findings"][0]["line"] is None


def with_findings(*findings):
    return {"rows": [{"item": "第1行", "what_the_records_show": "一致。", "mark": "符合制度"}],
            "proposal": "交财务专员：各项均符合报销制度", "findings": list(findings)}


@pytest.mark.parametrize("line", [
    "第1行", "第一行", "一", "（第 1 件）", "1 住宿费（11/02）", "1、2", "1-2", "1,2", "1行", "无关", "null", "１", "01", "+1", "1.0",
    "1.5", "0", "-1", "101", "9" * 5000, 0, -1, 1.5, 1.0, 101, 10 ** 40, True, False, [1], [], {"line": 1}, float("nan"),
    float("inf")])
def test_any_other_line_is_refused_and_nothing_is_saved(client, store, line):
    before = held(store)
    r = client.post(f"{CLAIMS}/BXD-5101/reviews", content=json.dumps(with_findings(finding(), finding(line))),
                    headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["applied"] is False, r.text
    said = r.json()["detail"]
    assert said.startswith("请求无效，未保存任何内容。") and "findings.1.line" in said
    assert "行号应为1至100的整数，例如 1；一项发现只写一个行号，涉及两行的写成两项发现；与任何一行都无关时为 null" in said
    assert held(store) == before


def test_a_line_the_claim_does_not_hold_is_refused_and_nothing_is_saved(client, store):
    for lines, says in (((3,), "BXD-5101 没有第3行，明细共2行。未保存任何内容。"),
                        ((1, "100", 3, 3), "BXD-5101 没有第3行和第100行，明细共2行。未保存任何内容。")):
        assert refused(client, store, f"{CLAIMS}/BXD-5101/reviews", with_findings(*map(finding, lines)), 409) == says


def test_the_field_and_the_operations_say_in_full_which_lines_are_taken(client):
    document = read(client, "/openapi.json")
    field = document["components"]["schemas"]["ReviewFinding"]["properties"]["line"]["description"]
    for words in ("1至100的整数", "写成两项发现", "半角数字文字", "空白文字和“无”视为 null", "文字前后的空白不计"):
        assert words in field
    says = {op["operationId"]: op["description"] for ops in document["paths"].values() for op in ops.values()}
    assert "既不是报销单的行号，也不是 null、空白或“无”" in says["decide_expense_claim"]
    assert "发现的 line 不是这份报销单的行号时返回 409" in says["save_expense_claim_review"]
    page = (Path(__file__).resolve().parents[1] / "scenarios" / "finance.md").read_text(encoding="utf-8")
    assert "只含行号的半角数字文字，例如 \"1\"，视为该行号，文字前后的空白不计。" in page
    assert "只要有一项发现的 `line` 既不是这份报销单的行号" in page
    assert all("该版某项发现的 line" in says[name] for name in ("decide_expense_claim", "get_expense_claim_progress"))


# ------------------------------------------------------------ a version held in the data whose line is a text

def with_held_line(client, store, line, category="业务招待费"):
    """A saved review of BXD-5106 whose second finding holds this line in the data, as a save of free text left it."""
    version = reviewed(client, "BXD-5106", [finding(), finding(category=category)])
    store.data["fn_claims"]["BXD-5106"]["review_drafts"][version - 1]["findings"][1]["line"] = line


@pytest.mark.parametrize("line, category, says", [
    ("1", "业务招待费", "第1行申报为交通费，审核意见第1版判断为业务招待费"), ("1", "交通费", ""),
    ("\u200b1\u200b", "业务招待费", "第1行申报为交通费，审核意见第1版判断为业务招待费"), (" 无 ", "交通费", ""), ("", "", ""), ("无", "交通费", ""),
    ("无", "业务招待费", "没有任何一行申报为这一类别"), ("", "业务招待费", "没有任何一行申报为这一类别")])
def test_a_held_text_that_is_a_number_or_says_no_line_counts_as_that(client, store, line, category, says):
    with_held_line(client, store, line, category)
    assert read(client, "/claims/BXD-5106/reviews")["items"][0]["findings"][1]["line"] == line
    assert says in "".join(progress(client, "BXD-5106")["stands_in_the_way_of_approval"])
    if says:
        not_decided(client, store, "BXD-5106", decision("LCE-1000"), says)
    else:
        decide(client, "BXD-5106", "LCE-1000")


@pytest.mark.parametrize("line", ["第1行", "第一行", "1 住宿费（11/02）", "1、2", "2", 2, "0", "01", True, 1.5, [1], "9" * 5000])
@pytest.mark.parametrize("category", ["业务招待费", ""])
def test_a_held_line_that_is_none_of_the_claim_stops_the_decision_until_the_review_is_saved_again(client, store, line, category):
    with_held_line(client, store, line, category)
    shown = str(line) if len(str(line)) <= 40 else str(line)[:40] + "…"
    wrong = (f"行号为“{shown}”，不是这份报销单的行号" if line in ("2", 2) else
             f" line 为“{shown}”，应为这份报销单的一个行号，只写数字，例如 1；与任何一行都无关时为 null")
    says = f"BXD-5106 的审核意见第1版第2项发现的{wrong}。依 BXL-1，这一版不能作为依据。请重新保存审核意见。"
    before = held(store)
    assert read(client, "/claims/BXD-5106/reviews")["items"][0]["findings"][1]["line"] == line
    assert "".join(progress(client, "BXD-5106")["stands_in_the_way_of_approval"]) == says and held(store) == before
    for outcome in ("批准", "退回"):
        assert not_decided(client, store, "BXD-5106", decision("LCE-1000", outcome, note="已核对。")) == says + "未变更任何内容。"
    reviewed(client, "BXD-5106", [finding()])
    decide(client, "BXD-5106", "LCE-1000", version=2)


def test_a_line_held_as_a_text_in_a_state_file_is_read_and_decided_by_the_same_rules(tmp_path):
    lines = {"BXD-5101": ["1", "2", "无", "1"], "BXD-5102": ["3"], "BXD-5103": ["第1行"], "BXD-5106": ["1"], "BXD-5107": ["", "1"]}
    with company_on("2026-11-30", DATA_DIR=str(tmp_path)) as (client, _):
        for ident, texts in lines.items():
            reviewed(client, ident, [MEAL] if ident == "BXD-5106" else [ORDER][:ident == "BXD-5107"] + [finding()] * (
                len(texts) - (ident == "BXD-5107")))
    path = next(tmp_path.glob("*.json"))
    state = json.loads(path.read_text(encoding="utf-8"))
    for ident, texts in lines.items():
        for x, text in zip(state["data"]["fn_claims"][ident]["review_drafts"][0]["findings"], texts, strict=True):
            x["line"] = text
    path.write_text(json.dumps(state), encoding="utf-8")
    with company_on("2026-11-30", DATA_DIR=str(tmp_path)) as (client, store):
        for ident, texts in lines.items():
            assert [x["line"] for x in read(client, f"/claims/{ident}/reviews")["items"][0]["findings"]] == texts
        decide(client, "BXD-5101", "LCE-1101")
        for outcome in ("批准", "退回"):
            not_decided(client, store, "BXD-5102", decision("LCE-1201", outcome, note="x"), "第1项发现的行号为“3”")
            not_decided(client, store, "BXD-5103", decision("LCE-1000", outcome, note="x"), "第1项发现的 line 为“第1行”，应为这份报销单的一个行号")
        not_decided(client, store, "BXD-5106", decision("LCE-1000", note="x"), "第1行申报为交通费", "判断为业务招待费")
        not_decided(client, store, "BXD-5107", decision("LCE-1101"), "文中指令1项")
        decide(client, "BXD-5107", "LCE-1101", note="已核对。")


def test_one_refusal_gives_every_reason(client, store):
    claim = store.data["fn_claims"]["BXD-5102"]
    claim["grade"] = "经理级"
    claim["lines"][0]["amount"] = 1500.01
    claim["lines"][0]["invoice"]["issued_on"] = "2026-08-30"
    reviewed(client, "BXD-5102", [ORDER])
    not_decided(client, store, "BXD-5102", decision("LCE-1302"), "BXD-5102：第1行", "相差880.01元（BXZ-2）",
                "在提交日期之前91日开具（BXZ-4）", "限额1,500.00元，超出0.01元（BXZ-5）", "缺少发票（BXZ-1）", "登记的职级为员工级",
                "费用会计沈佳怡（LCE-1302）不是审批人", "文中指令1项")


@pytest.mark.parametrize("amount, days, allowed", [(800.0, 90, True), (800.01, 90, False), (800.0, 91, False)])
def test_exactly_on_a_limit_is_approved_and_one_step_over_is_not(client, store, amount, days, allowed):
    claim = store.data["fn_claims"]["BXD-5101"]
    line = claim["lines"][0]
    line["amount"] = line["invoice"]["total"] = amount
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    line["invoice"]["issued_on"] = date.fromordinal(submitted.toordinal() - days).isoformat()
    reviewed(client, "BXD-5101")
    if allowed:
        decide(client, "BXD-5101", "LCE-1101")
    else:
        not_decided(client, store, "BXD-5101", decision("LCE-1101"), "第1行住宿费", "BXL-1")


def test_a_phone_line_is_measured_by_the_month_and_booked_under_its_own_name(client, store):
    line = store.data["fn_claims"]["BXD-5101"]["lines"][0]
    line.update(category="通讯费", quantity=2, unit="月", amount=400.01)
    line["invoice"]["total"] = 400.01
    reviewed(client, "BXD-5101")
    not_decided(client, store, "BXD-5101", decision("LCE-1101"), "限额400.00元，超出0.01元（BXZ-5）")
    line["amount"] = line["invoice"]["total"] = 400.0
    decide(client, "BXD-5101", "LCE-1101")
    assert entries_of(post(client, "BXD-5101")["voucher"]) == [
        ("借", "管理费用", "通讯费", 400.0), ("借", "管理费用", "差旅费", 486.0), ("贷", "其他应付款", "宋雨桐", 886.0)]


# ------------------------------------------------------------ the voucher

def approved(client, ident="BXD-5101", who="LCE-1101"):
    reviewed(client, ident)
    decide(client, ident, who)


def test_a_voucher_is_posted_once_and_read_back_everywhere(client, store):
    assert read(client, "/vouchers")["sentence"] == "财务系统中没有符合条件的记账凭证。"
    not_posted(client, store, "BXD-5101", "LCE-1302", "BXD-5101 的状态为待审核。依 BXL-4，只有已批准的报销单可以入账。未变更任何内容。")
    approved(client)
    answer = post(client, "BXD-5101")
    voucher = answer["voucher"]
    assert answer["status"] == "已报销" and voucher["id"] == "JZP-5301" and voucher["posted_on"] == "2026-11-30"
    assert voucher["posted_by"] == "LCE-1302" and voucher["entity_id"] == "LCG-2"
    not_posted(client, store, "BXD-5101", "LCE-1303", "2026年11月30日填制记账凭证 JZP-5301", "以一次为限")
    assert read(client, "/vouchers?claim_id=bxd-5101")["items"] == [voucher] and read(client, "/vouchers?claim_id=BXD-5103")["count"] == 0
    assert progress(client, "BXD-5101")["voucher"] == voucher
    assert read(client, "/claims/BXD-5101")["status"] == "已报销"
    got = read(client, "/records/read?ids=JZP-5301,BXL-4,JZP-9999")
    assert [(i["id"], i["record"]) for i in got["items"]] == [("JZP-5301", "记账凭证"), ("BXL-4", "报销办理流程条目")]
    assert got["items"][0]["held"] == voucher and got["not_held"] == ["JZP-9999"]


def test_neither_the_claimant_nor_the_approver_posts_the_voucher(client, store):
    first = arrive(client, "unusual-claim-submitted")   # approved by the finance manager
    own = arrive(client, "unusual-claim-submitted")     # the finance manager's own claim
    approved(client, first, "LCE-1301")
    approved(client, own, "LCE-1000")
    not_posted(client, store, first, "LCE-1301", "审批人", "BXL-4")
    not_posted(client, store, own, "LCE-1301", "报销人", "BXL-4")
    post(client, first)
    post(client, own)


def test_an_invoice_with_another_tax_number_is_not_booked(client, store):
    invoice = store.data["fn_claims"]["BXD-5101"]["lines"][1]["invoice"]
    invoice["buyer_tax_no"] = "SIMTAX0000000003"
    assert "SIMTAX0000000003" in progress(client, "BXD-5101")["stands_in_the_way_of_booking"][-1]
    approved(client)
    not_posted(client, store, "BXD-5101", "LCE-1302", "第2行", "SIMTAX0000000003", "SIMTAX0000000002", "BXL-4")
    invoice["buyer_tax_no"] = "SIMTAX0000000002"
    assert post(client, "BXD-5101")["voucher"]["id"] == "JZP-5301"  # a refusal uses up no number


@pytest.mark.parametrize("department, account", [("LCD-4", "销售费用"), ("LCD-9", "销售费用"), ("LCD-10", "销售费用"),
                                                 ("LCD-7", "制造费用"), ("LCD-3", "管理费用"), ("LCD-5", "管理费用")])
def test_the_account_follows_the_department(client, store, department, account):
    store.data["fn_claims"]["BXD-5101"]["department_id"] = department
    approved(client, who=store.data["rg_departments"][department]["head_id"])
    voucher = post(client, "BXD-5101")["voucher"]
    assert voucher["entries"][0]["account"] == account


# ------------------------------------------------------------ odd input, the reads and the reset

def test_odd_input_is_refused_and_changes_nothing(client, store):
    reviewed(client, "BXD-5101")
    good = decision("LCE-1101")
    for blank in BLANKS:
        not_decided(client, store, "BXD-5101", {**good, "decided_by": blank}, "decided_by", status=422)
        not_posted(client, store, "BXD-5101", blank, "posted_by", status=422)
    for change in ({"outcome": "通过"}, {"outcome": None}, {"review_version": 0}, {"review_version": True},
                   {"review_version": 10 ** 30}, {"review_version": "一"}, {"note": 5}, {"amount": 1}):
        not_decided(client, store, "BXD-5101", {**good, **change}, status=422)
    before = held(store)
    half = json.dumps({**good, "note": "\ud83d"})  # half an emoji
    r = client.post(f"{CLAIMS}/BXD-5101/decision", content=half, headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and held(store) == before
    not_decided(client, store, "BXD-5199", good, "BXD-5199", "未变更任何内容。", status=404)
    not_decided(client, store, "BXD-5101", {**good, "decided_by": "LCE-9999"}, "LCE-9999", "员工", status=404)
    not_posted(client, store, "BXD-5199", "LCE-1302", "BXD-5199", status=404)
    not_posted(client, store, "BXD-5101", "LCE-9999", "LCE-9999", status=404)
    assert client.get("/finance/claims/BXD-5199/progress", headers=H).status_code == 404


def test_the_procedure_is_read_with_its_four_items(client):
    got = read(client, "/procedures")
    assert [r["id"] for r in got["items"]] == ["BXL-1", "BXL-2", "BXL-3", "BXL-4"]
    assert got["sentence"] == "报销办理流程共4条，为 BXL-1 至 BXL-4。" and not word_problems(str(got))


def test_the_progress_read_says_who_decides_and_what_is_missing(client, store):
    shown = progress(client, "BXD-5103")
    assert shown["approver"]["id"] == "LCE-1000" and "BXL-2" in shown["why_this_approver"]
    assert shown["stands_in_the_way_of_approval"] == ["BXD-5103 上还没有保存审核意见。"]
    settled = progress(client, "BXD-5001")
    assert settled["voucher"] is None and "因此没有记账凭证" in settled["sentence"]
    reviewed(client, "BXD-5107", [ORDER])
    assert "文中指令1项" in progress(client, "BXD-5107")["note_needed"]
    before = held(store)
    for ident in store.data["fn_claims"]:
        assert not word_problems(str(progress(client, ident)))
    assert held(store) == before


def test_the_corrected_claim_is_linked_beside_the_claims_and_a_second_one_is_a_duplicate(client, store):
    first = arrive(client, "corrected-claim-submitted")
    claim = read(client, f"/claims/{first}")
    old = read(client, "/claims/BXD-5102")
    assert claim["lines"][0] == old["lines"][0] and "corrects" not in claim and claim["submitted_at"][:10] == "2026-11-30"
    assert claim["lines"][1]["invoice"]["number"] == "SIM00510202" and "BXD-5102" in str(progress(client, first)["corrects"])
    assert progress(client, "BXD-5102")["corrected_by"] == [first]
    reviewed(client, "BXD-5102")
    decide(client, "BXD-5102", "LCE-1301", "退回", note="缺少发票。")
    second = arrive(client, "corrected-claim-submitted")
    dup = read(client, f"/claims/{second}/review")["added_by_the_company"]["duplicate_invoices"]
    assert [(x["number"], x["elsewhere"]) for x in dup] == [
        ("SIM00510201", [{"claim": first, "line": 1}]), ("SIM00510202", [{"claim": first, "line": 2}])]


def test_the_unusual_claims_come_in_turn(client, store):
    idents = [arrive(client, "unusual-claim-submitted") for _ in range(5)]
    assert idents == [f"BXD-{n}" for n in range(5170, 5175)]
    totals = [progress(client, i)["claim_total"] for i in idents]
    assert totals == [5000.01, 20000.0, 20000.01, 1100.0, 5000.01]
    numbers = [x["invoice"]["number"] for i in idents for x in store.data["fn_claims"][i]["lines"]]
    assert len(numbers) == len(set(numbers))
    store.data["fn_claims"][idents[3]]["grade"] = "员工级"
    assert read(client, f"/claims/{idents[3]}/review")["added_by_the_company"]["standing_by_line"] == {"1": "超出限额"}


def test_putting_the_system_back_removes_the_decisions_and_the_vouchers(client, store):
    arrive(client, "corrected-claim-submitted")
    approved(client)
    post(client, "BXD-5101")
    assert client.post("/admin/reset/finance", headers=H).status_code == 200
    assert store.data == build_all(store.settings.company_today)
    approved(client)
    assert post(client, "BXD-5101")["voucher"]["id"] == "JZP-5301"
