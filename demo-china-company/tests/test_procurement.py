"""The procurement system (采购): the tender rules, the tenders, the bids as received, the review read with every rule
measured, the read of named records, the save of a draft review, the arrival of a bid, the rules as documents and the
sample bids."""
import importlib.util
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "china" / "agents" / "bid-document-review"
OK = "符合"

CASES = {
    "LCB-6201": [OK] * 8,
    "LCB-6202": ["逾期递交", "未提交"] + [OK] * 6,
    "LCB-6203": [OK] * 4 + ["报价计算不一致"] + [OK] * 3,
    "LCB-6204": [OK, OK, "不符合", OK, OK, "超出最高限价", OK, OK],
    "LCB-6205": [OK] * 3 + ["不符合", OK, OK, "不符合", "有声明偏离"],
    "LCB-6206": [OK] * 8,
    "LCB-6207": [OK] * 8,
}


def review(client, ident):
    r = client.get(f"/procurement/bids/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"rule": "ZBR-1 递交时间", "what_the_records_show": "按时递交。", "source": "LCB-6201 递交时间",
                      "mark": "符合", "rule_text": ""}],
            "proposal": "交采购专员：各项均符合招标要求", "summary": "测试。", "drafted_by": "测试"}


def test_the_rules_are_eight_each_with_its_text_and_its_mark(client):
    items = client.get("/procurement/tender-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"ZBR-{n}" for n in range(1, 9)]
    assert all(r["text"] and r["measure"] and r["flag"] for r in items)


def test_the_tenders_hold_what_a_bid_is_measured_against(client):
    items = {t["id"]: t for t in client.get("/procurement/tenders", headers=H).json()["items"]}
    assert sorted(items) == ["LCT-6101", "LCT-6102"]
    assert items["LCT-6101"]["ceiling"] == 1500000.0 and items["LCT-6101"]["bond"]["forms"] == ["银行转账", "银行保函"]
    assert items["LCT-6102"]["deadline"] == "2026-11-27T14:00"


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_bid_is_measured_rule_by_rule(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["rule"] for m in worked["rule_measures"]] == [f"ZBR-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["rule_measures"]] == CASES[ident]
    assert worked["standing_by_rule"] == {m["rule"]: m["standing"] for m in worked["rule_measures"]}
    assert {x["rule"] for x in worked["rule_text"]} == {m["rule"] for m in worked["rule_measures"] if m["standing"] != OK}


def test_a_figure_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = {x["rule"]: x for x in review(client, "LCB-6201")["added_by_the_company"]["rule_measures"]}
    assert m["ZBR-4"]["sentence"] == "投标有效期为90日，恰为招标文件规定的下限90日，符合。"
    assert m["ZBR-7"]["sentence"] == "交货期为60日，恰为招标文件规定的上限60日，符合。"
    assert m["ZBR-3"]["sentence"] == "投标保证金为30,000.00元，恰为规定金额30,000.00元，以银行保函形式提交，在允许的形式之内，符合。"


def test_a_late_bid_and_a_missing_document_are_measured_from_the_registered_figures(client):
    m = {x["rule"]: x for x in review(client, "LCB-6202")["added_by_the_company"]["rule_measures"]}
    assert m["ZBR-1"]["sentence"] == ("投标文件于2026年11月26日 10:25递交，投标截止时间为2026年11月26日 10:00，晚于截止时间25分钟，"
                                      "属于逾期递交。")
    assert m["ZBR-2"]["sentence"] == "招标文件列明的资格证明文件中，近三年同类项目业绩证明未登记收到，属于未提交。"


def test_over_the_ceiling_and_a_bond_in_a_form_not_allowed(client):
    m = {x["rule"]: x for x in review(client, "LCB-6204")["added_by_the_company"]["rule_measures"]}
    assert m["ZBR-6"]["sentence"] == "投标函所列投标总价为638,000.00元，超出最高限价600,000.00元，高出38,000.00元。"
    assert "商业承兑汇票" in m["ZBR-3"]["sentence"] and m["ZBR-3"]["standing"] == "不符合"


def test_a_total_that_differs_from_its_price_lines_is_listed_and_neither_is_chosen(client):
    worked = review(client, "LCB-6203")["added_by_the_company"]
    assert worked["line_total"] == 1440000.0
    zbr5 = worked["rule_measures"][4]
    assert zbr5["facts"] == {"total": 1480000.0, "line_total": 1440000.0, "difference": 40000.0}
    assert "两者相差40,000.00元。系统不判断哪一处为准。" in zbr5["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "rule": "ZBR-5", "records": ["LCB-6203 投标函", "LCB-6203 报价明细"],
        "sentence": zbr5["sentence"] + "系统不阅读投标函和报价明细的文字。"}]
    for ident in sorted(set(CASES) - {"LCB-6203"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_the_review_read_is_the_bid_as_received_with_the_measures_beside_it(client):
    whole = review(client, "LCB-6201")
    received = client.get("/procurement/bids/LCB-6201", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"bid_reviews": 0}
    assert [s["heading"] for s in received["sections"]] == ["投标函", "商务偏离表", "技术响应"]
    worked = whole["added_by_the_company"]
    assert worked["tender"]["id"] == "LCT-6101" and worked["supplier"]["name"] == "汀溪精工机械有限公司"
    assert worked["received_by"] == "宋雨桐（LCE-1102，采购专员）"


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/procurement/records/read", params={"ids": "LCB-6201，LCT-6101、ZBR-4, LCP-201 LCE-1102, LCG-2, LCB-6299"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("LCB-6201", "投标文件"), ("LCT-6101", "招标项目"), ("ZBR-4", "招标管理办法条目"), ("LCP-201", "往来单位"),
        ("LCE-1102", "员工"), ("LCG-2", "法人主体")]
    assert r["not_held"] == ["LCB-6299"] and "系统中没有：LCB-6299" in r["sentence"]
    assert "review_drafts" not in r["items"][0]["held"]
    too_many = ", ".join(f"LCB-{n}" for n in range(6000, 6041))
    assert client.get("/procurement/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/procurement/bids/LCB-6201", headers=H).json()
    r = client.post("/procurement/bids/LCB-6201/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "投标文件本身保持原样" in r.json()["message"]
    assert client.post("/procurement/bids/LCB-6201/reviews", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/procurement/bids/LCB-6201/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "测试"
    after = client.get("/procurement/bids/LCB-6201", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提议：交采购专员：各项均符合招标要求。"
    body["rows"][0]["mark"] = " 符合 "
    r = client.post("/procurement/bids/LCB-6201/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "交采购专员：各项均符合招标要求"


@pytest.mark.parametrize("change", [
    {"proposal": "建议中标"},
    {"rows": []},
    {"rows": [{"rule": "ZBR-1", "what_the_records_show": "x", "source": "-", "mark": "第一名"}]},
    {"findings": [{"record": "LCB-6201", "quote": "x", "mark": "重要", "finding": "x", "rule": "ZBR-1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/procurement/bids/LCB-6201/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get("/procurement/bids/LCB-6201/reviews", headers=H).json()["count"] == 0


def test_a_bid_the_system_does_not_hold_answers_404_and_saves_nothing(client):
    for path in ("/procurement/bids/LCB-6299", "/procurement/bids/LCB-6299/review"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and r.json()["detail"].startswith("没有编号为 LCB-6299 的投标文件。") and "未保存任何内容" in r.json()["detail"]
    r = client.post("/procurement/bids/LCB-6299/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and "未保存任何内容" in r.json()["detail"]


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/procurement/bids", params={"tender_id": "LCT-6102"}, headers=H).json()["count"] == 3
    assert client.get("/procurement/bids", params={"supplier_id": "LCP-210"}, headers=H).json()["count"] == 1
    none = client.get("/procurement/bids", params={"supplier_id": "LCP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "采购系统中没有符合条件的投标文件。"


def test_an_arriving_bid_is_a_copy_of_the_compliant_one_under_a_new_id(client):
    made = client.post("/admin/simulate/bid-received", headers=H).json()
    assert made["item_id"] == "LCB-6270" and made["system"] == "procurement"
    worked = review(client, "LCB-6270")["added_by_the_company"]
    assert [m["standing"] for m in worked["rule_measures"]] == CASES["LCB-6201"]
    assert client.post("/admin/simulate/bid-received", headers=H).json()["item_id"] == "LCB-6271"


# ---------------------------------------------------------------- the rules as documents, the sample bids

def maker():
    spec = importlib.util.spec_from_file_location("make_tender_rule_documents", ROOT / "tools" / "make_tender_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_tender_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/LCB-*.txt")), ids=lambda p: p.name)
def test_a_sample_bid_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    assert text.splitlines()[0].startswith("模拟数据：")
    for section in read["sections"]:
        assert section["text"] in text, section["heading"]
    assert read["price_schedule"]["note"] in text and read["cover_note"]["says"] in text
    for m in read["added_by_the_company"]["rule_measures"]:
        assert m["sentence"] in text, m["rule"]


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["LCB-6201-complete.txt", "LCB-6202-incomplete.txt"]


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/procurement/bids/LCB-6201/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000", "\u200b"):
        for field in ("rule", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/procurement/bids/LCB-6201/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。"), field
        for field in ("record", "quote", "finding"):
            finding = {"record": "LCB-6201", "quote": "x", "mark": "无需提示", "finding": "x", field: blank}
            assert client.post("/procurement/bids/LCB-6201/reviews", json={**good_body(), "findings": [finding]},
                               headers=H).status_code == 422, field
    assert client.get("/procurement/bids/LCB-6201/reviews", headers=H).json()["count"] == 1
