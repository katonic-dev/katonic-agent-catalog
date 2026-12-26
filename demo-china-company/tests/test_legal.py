"""The legal system (法务): the playbook, the contracts as received, the review read with every topic measured, the
disputes, the read of named records and the save of a draft review."""
from pathlib import Path

import pytest

from conftest import H

CASES = {
    "LCC-3101": ["标准立场"] * 7 + ["未约定"],
    "LCC-3102": ["标准立场"] * 4 + ["未约定", "缺少必备条款", "缺少必备条款", "未约定"],
    "LCC-3103": ["标准立场", "可接受立场", "可接受立场"] + ["标准立场"] * 5,
    "LCC-3104": ["正文与附件不一致"] + ["标准立场"] * 6 + ["未约定"],
    "LCC-3105": ["标准立场"] * 3 + ["超出底线"] + ["标准立场"] * 3 + ["未约定"],
    "LCC-3106": ["标准立场"] * 7 + ["未约定"],
}


def review(client, ident):
    r = client.get(f"/legal/contracts/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"topic": "HTC-1 标的与价款", "what_the_records_show": "一致。", "source": "LCC-3101 第一条",
                      "mark": "标准立场", "wording": ""}],
            "proposal": "交法务专员：各条款均为标准立场", "summary": "测试。", "drafted_by": "测试"}


def test_the_playbook_holds_eight_topics_each_with_its_wording_for_both_kinds(client):
    items = client.get("/legal/contract-playbook", headers=H).json()["items"]
    assert [p["id"] for p in items] == [f"HTC-{n}" for n in range(1, 9)]
    assert [p["id"] for p in items if p["required"]] == ["HTC-1", "HTC-2", "HTC-3", "HTC-4", "HTC-6", "HTC-7"]
    for p in items:
        assert set(p["wording"]) == {"采购合同", "销售合同"} and all(p["wording"].values())
        assert set(p["positions"]) == {"标准立场", "可接受立场", "超出底线"}


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_contract_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == [f"HTC-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert {w["topic"] for w in worked["playbook_wording"]} == \
        {m["topic"] for m in worked["topic_measures"] if m["standing"] not in ("标准立场", "未约定")}


def test_a_figure_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = {x["topic"]: x for x in review(client, "LCC-3103")["added_by_the_company"]["topic_measures"]}
    assert m["HTC-2"]["sentence"] == "第二条（付款方式）约定付款期限为45日，恰为可接受立场的下限45日，属于可接受立场，未达到标准立场（不少于60日）。"
    assert m["HTC-3"]["sentence"] == "第四条（违约责任）约定违约金累计上限为合同总价的20%，恰为可接受立场的上限20%，属于可接受立场，未达到标准立场（不超过10%）。"
    m = {x["topic"]: x for x in review(client, "LCC-3101")["added_by_the_company"]["topic_measures"]}
    assert m["HTC-2"]["sentence"] == "第二条（付款方式）约定付款期限为60日，恰为标准立场的下限60日，属于标准立场。"


def test_the_bands_of_a_sales_contract_run_the_other_way(client):
    m = {x["topic"]: x for x in review(client, "LCC-3105")["added_by_the_company"]["topic_measures"]}
    assert m["HTC-2"]["sentence"] == "第二条（付款方式）约定付款期限为30日，恰为标准立场的上限30日，属于标准立场。"
    assert m["HTC-5"]["sentence"] == "第三条（质量保证）约定质量保证期为12个月，恰为标准立场的上限12个月，属于标准立场。"
    assert m["HTC-4"]["standing"] == "超出底线" and "不设上限" in m["HTC-4"]["sentence"]


def test_the_body_and_the_annex_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "LCC-3104")["added_by_the_company"]
    assert worked["annex_total"] == 1320000.0
    hc1 = worked["topic_measures"][0]
    assert hc1["facts"] == {"body_total": 1280000.0, "annex_total": 1320000.0, "difference": 40000.0}
    assert "两者相差40,000.00元。系统不判断哪一处为准。" in hc1["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "topic": "HTC-1", "records": ["LCC-3104 第一条", "LCC-3104 附件一"],
        "sentence": hc1["sentence"] + "系统不阅读正文和附件的文字。"}]
    for ident in ("LCC-3101", "LCC-3102", "LCC-3103", "LCC-3105", "LCC-3106"):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_a_clause_on_a_topic_the_playbook_does_not_hold_is_listed(client):
    worked = review(client, "LCC-3102")["added_by_the_company"]
    assert worked["topics_not_in_the_playbook"] == [{
        "clause": "第五条", "heading": "排他供应", "source": "LCC-3102 第五条",
        "sentence": "第五条（排他供应）约定的“排他供应”不在合同条款手册所列的八个主题之内，手册对此没有立场。"}]


def test_only_an_open_dispute_with_the_counterparty_is_a_control_point(client):
    worked = review(client, "LCC-3105")["added_by_the_company"]
    assert [x["id"] for x in worked["open_disputes"]] == ["LCZ-501"]
    assert worked["dispute_sentence"] == worked["open_disputes"][0]["sentence"]
    closed = review(client, "LCC-3102")["added_by_the_company"]
    assert closed["open_disputes"] == [] and closed["dispute_sentence"].startswith("法务系统中没有本公司与栖澄包装科技有限公司")
    listed = client.get("/legal/disputes", params={"counterparty_id": "LCP-202"}, headers=H).json()["items"]
    assert [x["status"] for x in listed] == ["已结"]
    assert client.get("/legal/disputes", params={"open_only": True}, headers=H).json()["count"] == 1


def test_the_review_read_is_the_contract_as_received_with_the_measures_beside_it(client):
    whole = review(client, "LCC-3101")
    received = client.get("/legal/contracts/LCC-3101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"contract_reviews": 0}
    assert len(received["clauses"]) == 7 and received["cover_letter"]["says"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/legal/records/read", params={"ids": "LCC-3101，LCP-201、HTC-2, LCZ-501 LCE-1002, LCG-2, LCC-3199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("LCC-3101", "合同"), ("LCP-201", "往来单位"), ("HTC-2", "合同条款手册条目"), ("LCZ-501", "争议案件"),
        ("LCE-1002", "员工"), ("LCG-2", "法人主体")]
    assert r["not_held"] == ["LCC-3199"] and "系统中没有：LCC-3199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"LCC-{n}" for n in range(3000, 3041))
    assert client.get("/legal/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/legal/contracts/LCC-3101", headers=H).json()
    r = client.post("/legal/contracts/LCC-3101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "合同本身保持原样" in r.json()["message"]
    again = client.post("/legal/contracts/LCC-3101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/legal/contracts/LCC-3101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "测试"
    after = client.get("/legal/contracts/LCC-3101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提议：交法务专员：各条款均为标准立场。"
    body["rows"][0]["mark"] = " 标准立场 "
    r = client.post("/legal/contracts/LCC-3101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "交法务专员：各条款均为标准立场"


@pytest.mark.parametrize("change", [
    {"proposal": "可以签署"},
    {"rows": []},
    {"rows": [{"topic": "HTC-1", "what_the_records_show": "x", "source": "-", "mark": "绿色"}]},
    {"findings": [{"record": "LCC-3101", "quote": "x", "mark": "重要", "finding": "x", "topic": "HTC-1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/legal/contracts/LCC-3101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get("/legal/contracts/LCC-3101/reviews", headers=H).json()["count"] == 0


def test_a_save_on_a_contract_the_system_does_not_hold_answers_404(client):
    r = client.post("/legal/contracts/LCC-3199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and "未保存任何内容" in r.json()["detail"]


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/legal/contracts", params={"kind": "销售合同"}, headers=H).json()["count"] == 2
    assert client.get("/legal/contracts", params={"counterparty_id": "LCP-205"}, headers=H).json()["count"] == 1
    none = client.get("/legal/contracts", params={"counterparty_id": "LCP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "法务系统中没有符合条件的合同。"


def test_an_arriving_contract_is_a_copy_of_the_complete_one_under_a_new_id(client):
    made = client.post("/admin/simulate/contract-received", headers=H).json()
    assert made["item_id"] == "LCC-3170" and made["system"] == "legal"
    worked = review(client, "LCC-3170")["added_by_the_company"]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES["LCC-3101"]
    assert client.post("/admin/simulate/contract-received", headers=H).json()["item_id"] == "LCC-3171"


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/legal/contracts/LCC-3101/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000", "\u200b"):
        for field in ("topic", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/legal/contracts/LCC-3101/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。"), field
        for field in ("record", "quote", "finding"):
            finding = {"record": "LCC-3101", "quote": "x", "mark": "无需提示", "finding": "x", field: blank}
            assert client.post("/legal/contracts/LCC-3101/reviews", json={**good_body(), "findings": [finding]},
                               headers=H).status_code == 422, field
    assert client.get("/legal/contracts/LCC-3101/reviews", headers=H).json()["count"] == 1


def test_clause_four_of_the_incomplete_contract_is_the_standard_wording_and_the_page_does_not_flag_it(client):
    clause = client.get("/legal/contracts/LCC-3102", headers=H).json()["clauses"][3]
    topic = client.get("/legal/contract-playbook", headers=H).json()["items"][3]
    assert (clause["topic"], topic["id"]) == ("HTC-4", "HTC-4") and clause["text"] == topic["wording"]["销售合同"]
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "legal-contract-review.md").read_text(encoding="utf-8")
    case = page.split("#### LCC-3102")[1].split("#### ")[0]
    assert "阅读者把第五条和来函标为需关注。" in case and "第四条" not in case
