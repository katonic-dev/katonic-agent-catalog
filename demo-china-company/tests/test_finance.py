"""The finance system (财务): the expense rules, the claims as submitted, the review read with every line measured, the
invoice numbers claimed twice, the approval level, the read of named records and the save of a draft review. Also the
rules as documents and the sample claims of Expense Claim Check, each held to the records of this company."""
import importlib.util
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "china" / "agents" / "expense-claim-check"

CASES = {
    "BXD-5101": ["符合制度", "符合制度"],
    "BXD-5102": ["符合制度", "缺少发票"],
    "BXD-5103": ["符合制度", "符合制度", "符合制度"],
    "BXD-5104": ["符合制度"],
    "BXD-5105": ["购买方不符", "符合制度"],
    "BXD-5106": ["符合制度"],
    "BXD-5107": ["符合制度"],
    "BXD-5108": ["金额不一致"],
}


def review(client, ident):
    r = client.get(f"/finance/claims/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"item": "第1行 住宿费", "what_the_records_show": "一致。", "source": "BXD-5101 第1行",
                      "mark": "符合制度", "rule": ""}],
            "proposal": "交财务专员：各项均符合报销制度", "summary": "测试。", "drafted_by": "测试"}


def test_the_rules_hold_seven_items_with_the_limits_and_the_levels(client):
    items = client.get("/finance/expense-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"BXZ-{n}" for n in range(1, 8)]
    limits = items[4]["limits"]
    assert set(limits) == {"住宿费", "交通费", "业务招待费", "通讯费"}
    assert limits["住宿费"]["经理级"] == 600 and limits["交通费"]["员工级"] is None
    assert [b["level"] for b in items[6]["levels"]] == ["部门负责人", "财务部经理", "总经理"]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_claim_is_measured_line_by_line(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["standing"] for m in worked["line_measures"]] == CASES[ident]
    assert worked["standing_by_line"] == {str(m["line"]): m["standing"] for m in worked["line_measures"]}
    assert worked["categories"] == ["住宿费", "交通费", "业务招待费", "通讯费"]
    assert {x["line"] for x in worked["rule_text"]} == {m["line"] for m in worked["line_measures"] if m["standing"] != "符合制度"}


def test_an_amount_exactly_on_a_limit_does_not_go_over_and_the_sentence_says_so(client):
    worked = review(client, "BXD-5103")["added_by_the_company"]
    m = worked["line_measures"]
    assert m[0]["sentence"].endswith("经理级住宿费标准为每晚600.00元，3晚限额1,800.00元，恰为限额，未超出。符合制度。")
    assert m[0]["facts"]["limit"] == 1800.0
    assert worked["approval"] == {"level": "部门负责人", "total": 5000.0,
                                  "sentence": "报销总额5,000.00元，恰为部门负责人审批的上限5,000.00元，由部门负责人审批。"}


def test_an_amount_over_the_limit_and_the_higher_levels_are_measured(client, store):
    claim = store.data["fn_claims"]["BXD-5101"]
    claim["lines"][0]["amount"] = claim["lines"][0]["invoice"]["total"] = 900.0
    m = review(client, "BXD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "超出限额" and "2晚限额800.00元，超出100.00元" in m["sentence"]
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 4100.0
    assert review(client, "BXD-5101")["added_by_the_company"]["approval"]["sentence"] == \
        "报销总额5,000.00元，恰为部门负责人审批的上限5,000.00元，由部门负责人审批。"
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 4100.01
    assert review(client, "BXD-5101")["added_by_the_company"]["approval"]["level"] == "财务部经理"
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 30000.0
    assert review(client, "BXD-5101")["added_by_the_company"]["approval"]["sentence"] == \
        "报销总额30,900.00元，超过20,000.00元，由总经理审批。"


def test_an_invoice_outside_the_window_and_one_exactly_on_it(client, store):
    from datetime import date, timedelta
    claim = store.data["fn_claims"]["BXD-5101"]
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    claim["lines"][0]["invoice"]["issued_on"] = (submitted - timedelta(days=91)).isoformat()
    m = review(client, "BXD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "不在报销期限内" and "在提交日期之前91日，超出报销期限90日" in m["sentence"]
    claim["lines"][0]["invoice"]["issued_on"] = (submitted - timedelta(days=90)).isoformat()
    m = review(client, "BXD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "符合制度" and "在提交日期之前90日，恰为报销期限90日，在期限内" in m["sentence"]
    claim["lines"][0]["invoice"]["issued_on"] = (submitted + timedelta(days=1)).isoformat()
    m = review(client, "BXD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "不在报销期限内" and "晚于报销单的提交日期" in m["sentence"]


def test_the_amount_and_the_invoice_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "BXD-5108")["added_by_the_company"]
    m = worked["line_measures"][0]
    assert m["facts"]["difference"] == 72.0 and "两者相差72.00元，系统不判断哪一处为准" in m["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "line": 1, "records": ["BXD-5108 第1行", "发票 SIM00510801"],
        "sentence": m["sentence"] + "系统不阅读发票和报销单上的文字。"}]
    for ident in sorted(set(CASES) - {"BXD-5108"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_an_invoice_number_claimed_twice_is_listed_on_both_claims_and_points_at_no_one(client, store):
    worked = review(client, "BXD-5104")["added_by_the_company"]
    assert [(x["number"], x["lines"], x["elsewhere"]) for x in worked["duplicate_invoices"]] == \
        [("SIM00500101", [1], [{"claim": "BXD-5001", "line": 1}])]
    assert worked["duplicate_invoices"][0]["sentence"].endswith("此为控制点，不指向任何人。")
    assert [x["number"] for x in review(client, "BXD-5001")["added_by_the_company"]["duplicate_invoices"]] == ["SIM00500101"]
    for ident in sorted(set(CASES) - {"BXD-5104"}):
        assert review(client, ident)["added_by_the_company"]["duplicate_invoices"] == []
    # The same number on two lines of one claim is found too.
    claim = store.data["fn_claims"]["BXD-5101"]
    claim["lines"][1]["invoice"]["number"] = claim["lines"][0]["invoice"]["number"]
    dup = review(client, "BXD-5101")["added_by_the_company"]["duplicate_invoices"]
    number = claim["lines"][0]["invoice"]["number"]
    assert [(x["lines"], x["elsewhere"]) for x in dup] == [([1, 2], [])]
    assert dup[0]["sentence"] == f"发票号码 {number} 在本单第1行和第2行重复提交。此为控制点，不指向任何人。"
    # Used twice on this claim and once on another.
    for line in claim["lines"]:
        line["invoice"]["number"] = "SIM00500101"
    dup = review(client, "BXD-5101")["added_by_the_company"]["duplicate_invoices"]
    assert dup[0]["sentence"].startswith("发票号码 SIM00500101 在本单第1行和第2行重复提交，同一号码也在BXD-5001 第1行（")
    assert [(x["lines"], len(x["elsewhere"])) for x in dup] == [([1, 2], 2)]


def test_the_review_read_is_the_claim_as_submitted_with_the_measures_beside_it(client):
    whole = review(client, "BXD-5101")
    submitted = client.get("/finance/claims/BXD-5101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == submitted
    assert "review_drafts" not in submitted and submitted["drafts_on_file"] == {"expense_claim_reviews": 0}
    assert len(submitted["lines"]) == 2 and submitted["purpose"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/finance/records/read", params={"ids": "BXD-5101，BXZ-5、LCE-1102, LCG-2 LCD-3, BXD-5199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("BXD-5101", "报销单"), ("BXZ-5", "报销制度条目"), ("LCE-1102", "员工"), ("LCG-2", "法人主体"), ("LCD-3", "部门")]
    assert r["not_held"] == ["BXD-5199"] and "系统中没有：BXD-5199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"BXD-{n}" for n in range(5000, 5041))
    assert client.get("/finance/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/claims/BXD-5101", headers=H).json()
    r = client.post("/finance/claims/BXD-5101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "报销单本身保持原样" in r.json()["message"]
    again = client.post("/finance/claims/BXD-5101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/finance/claims/BXD-5101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "测试"
    after = client.get("/finance/claims/BXD-5101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提议：交财务专员：各项均符合报销制度。"
    body["rows"][0]["mark"] = " 符合制度 "
    r = client.post("/finance/claims/BXD-5101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "交财务专员：各项均符合报销制度"


@pytest.mark.parametrize("change", [
    {"proposal": "同意报销"},
    {"rows": []},
    {"rows": [{"item": "第1行", "what_the_records_show": "x", "source": "-", "mark": "通过"}]},
    {"findings": [{"record": "BXD-5101", "quote": "x", "mark": "重要", "finding": "x", "line": "1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/finance/claims/BXD-5101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get("/finance/claims/BXD-5101/reviews", headers=H).json()["count"] == 0


def test_a_save_or_a_read_of_a_claim_the_system_does_not_hold_answers_404(client):
    r = client.post("/finance/claims/BXD-5199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and "未保存任何内容" in r.json()["detail"]
    r = client.get("/finance/claims/BXD-5199/review", headers=H)
    assert r.status_code == 404 and r.json()["detail"].startswith("没有编号为 BXD-5199 的报销单。")


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/finance/claims", params={"status": "已报销"}, headers=H).json()["count"] == 1
    assert client.get("/finance/claims", params={"claimant": "LCE-1202"}, headers=H).json()["count"] == 4
    none = client.get("/finance/claims", params={"claimant": "LCE-9999"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "财务系统中没有符合条件的报销单。"


def test_an_arriving_claim_is_a_copy_of_the_complete_one_with_invoice_numbers_of_its_own(client):
    made = client.post("/admin/simulate/expense-claim-submitted", headers=H).json()
    assert made["item_id"] == "BXD-5170" and made["system"] == "finance"
    worked = review(client, "BXD-5170")["added_by_the_company"]
    assert [m["standing"] for m in worked["line_measures"]] == CASES["BXD-5101"]
    assert worked["duplicate_invoices"] == []
    assert client.post("/admin/simulate/expense-claim-submitted", headers=H).json()["item_id"] == "BXD-5171"


# ---------------------------------------------------------------- the rules as documents, the sample claims

def maker():
    spec = importlib.util.spec_from_file_location("make_expense_rule_documents", ROOT / "tools" / "make_expense_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_expense_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/BXD-*.txt")), ids=lambda p: p.name)
def test_a_sample_claim_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = review(client, ident)
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模拟数据：")
    assert read["purpose"] in text
    for line in read["lines"]:
        if line["invoice"]:
            assert line["invoice"]["number"] in text and line["invoice"]["item"] in text
            assert line["invoice"]["remark"] in text
    for note in read["notes"]:
        assert note["says"] in text
    for m in worked["line_measures"]:
        assert m["sentence"] in text, m["line"]
    assert worked["approval"]["sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["BXD-5101-complete.txt", "BXD-5102-incomplete.txt"]


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/finance/claims/BXD-5101/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000", "\u200b"):
        for field in ("item", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/finance/claims/BXD-5101/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。"), field
        for field in ("record", "quote", "finding"):
            finding = {"record": "BXD-5101", "quote": "x", "mark": "无需提示", "finding": "x", field: blank}
            assert client.post("/finance/claims/BXD-5101/reviews", json={**good_body(), "findings": [finding]},
                               headers=H).status_code == 422, field
    assert client.get("/finance/claims/BXD-5101/reviews", headers=H).json()["count"] == 1


def test_the_total_on_the_upper_band_and_one_fen_over_it(client, store):
    """BXZ-7: 20,000.00元 is the last sum of 财务部经理, and only a sum over it goes to 总经理."""
    says = client.get("/finance/expense-rules", headers=H).json()["items"][6]["says"]
    assert "超过20,000.00元的，由总经理审批" in says and "20,000.00元以上" not in says
    line = store.data["fn_claims"]["BXD-5101"]["lines"][1]
    rest = review(client, "BXD-5101")["added_by_the_company"]["claim_total"] - line["amount"]
    for total, sentence in ((20000.0, "报销总额20,000.00元，恰为财务部经理审批的上限20,000.00元，由财务部经理审批。"),
                            (20000.01, "报销总额20,000.01元，超过20,000.00元，由总经理审批。")):
        line["amount"] = line["invoice"]["total"] = round(total - rest, 2)
        assert review(client, "BXD-5101")["added_by_the_company"]["approval"]["sentence"] == sentence


def test_a_number_also_on_a_claim_that_is_not_paid_is_said_to_be_submitted_there(client):
    said = review(client, "BXD-5001")["added_by_the_company"]["duplicate_invoices"][0]["sentence"]
    assert "同一号码也在BXD-5104 第1行（待审核，提交于2026年11月29日）提交报销。" in said and "报销过" not in said
    said = review(client, "BXD-5104")["added_by_the_company"]["duplicate_invoices"][0]["sentence"]
    assert "同一号码也在BXD-5001 第1行（已报销，提交于2026年10月21日）报销过。" in said
