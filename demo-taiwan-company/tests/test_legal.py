"""The legal system (法務): the playbook, the contracts as received, the review read with every topic measured, the
disputes, the read of named records and the save of a draft review."""
from pathlib import Path

import pytest

from conftest import H

CASES = {
    "RNC-3101": ["標準立場"] * 7 + ["未約定"],
    "RNC-3102": ["標準立場"] * 4 + ["未約定", "缺少必備條款", "缺少必備條款", "未約定"],
    "RNC-3103": ["標準立場", "可接受立場", "可接受立場"] + ["標準立場"] * 5,
    "RNC-3104": ["正文與附件不一致"] + ["標準立場"] * 6 + ["未約定"],
    "RNC-3105": ["標準立場"] * 3 + ["超出底線"] + ["標準立場"] * 3 + ["未約定"],
    "RNC-3106": ["標準立場"] * 7 + ["未約定"],
}


def review(client, ident):
    r = client.get(f"/legal/contracts/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"topic": "HYR-1 標的與價款", "what_the_records_show": "一致。", "source": "RNC-3101 第一條",
                      "mark": "標準立場", "wording": ""}],
            "proposal": "交法務專員：各條款均為標準立場", "summary": "測試。", "drafted_by": "測試"}


def test_the_playbook_holds_eight_topics_each_with_its_wording_for_both_kinds(client):
    items = client.get("/legal/contract-playbook", headers=H).json()["items"]
    assert [p["id"] for p in items] == [f"HYR-{n}" for n in range(1, 9)]
    assert [p["id"] for p in items if p["required"]] == ["HYR-1", "HYR-2", "HYR-3", "HYR-4", "HYR-6", "HYR-7"]
    for p in items:
        assert set(p["wording"]) == {"採購合約", "銷售合約"} and all(p["wording"].values())
        assert set(p["positions"]) == {"標準立場", "可接受立場", "超出底線"}


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_contract_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == [f"HYR-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert {w["topic"] for w in worked["playbook_wording"]} == \
        {m["topic"] for m in worked["topic_measures"] if m["standing"] not in ("標準立場", "未約定")}


def test_a_figure_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = {x["topic"]: x for x in review(client, "RNC-3103")["added_by_the_company"]["topic_measures"]}
    assert m["HYR-2"]["sentence"] == "第二條（付款方式）約定付款期限為45日，恰為可接受立場的下限45日，屬於可接受立場，未達到標準立場（不少於60日）。"
    assert m["HYR-3"]["sentence"] == "第四條（違約責任）約定違約金累計上限為合約總價的20%，恰為可接受立場的上限20%，屬於可接受立場，未達到標準立場（不超過10%）。"
    m = {x["topic"]: x for x in review(client, "RNC-3101")["added_by_the_company"]["topic_measures"]}
    assert m["HYR-2"]["sentence"] == "第二條（付款方式）約定付款期限為60日，恰為標準立場的下限60日，屬於標準立場。"


def test_the_bands_of_a_sales_contract_run_the_other_way(client):
    m = {x["topic"]: x for x in review(client, "RNC-3105")["added_by_the_company"]["topic_measures"]}
    assert m["HYR-2"]["sentence"] == "第二條（付款方式）約定付款期限為30日，恰為標準立場的上限30日，屬於標準立場。"
    assert m["HYR-5"]["sentence"] == "第三條（品質保證）約定保固期為12個月，恰為標準立場的上限12個月，屬於標準立場。"
    assert m["HYR-4"]["standing"] == "超出底線" and "不設上限" in m["HYR-4"]["sentence"]


def test_the_body_and_the_annex_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "RNC-3104")["added_by_the_company"]
    assert worked["annex_total"] == 6600000.0
    hc1 = worked["topic_measures"][0]
    assert hc1["facts"] == {"body_total": 6400000.0, "annex_total": 6600000.0, "difference": 200000.0}
    assert "兩者相差新臺幣200,000元。系統不判斷哪一處為準。" in hc1["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "topic": "HYR-1", "records": ["RNC-3104 第一條", "RNC-3104 附件一"],
        "sentence": hc1["sentence"] + "系統不閱讀正文和附件的文字。"}]
    for ident in ("RNC-3101", "RNC-3102", "RNC-3103", "RNC-3105", "RNC-3106"):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_a_clause_on_a_topic_the_playbook_does_not_hold_is_listed(client):
    worked = review(client, "RNC-3102")["added_by_the_company"]
    assert worked["topics_not_in_the_playbook"] == [{
        "clause": "第五條", "heading": "排他供應", "source": "RNC-3102 第五條",
        "sentence": "第五條（排他供應）約定的「排他供應」不在合約條款手冊所列的八個主題之內，手冊對此沒有立場。"}]


def test_only_an_open_dispute_with_the_counterparty_is_a_control_point(client):
    worked = review(client, "RNC-3105")["added_by_the_company"]
    assert [x["id"] for x in worked["open_disputes"]] == ["RNZ-501"]
    assert worked["dispute_sentence"] == worked["open_disputes"][0]["sentence"]
    closed = review(client, "RNC-3102")["added_by_the_company"]
    assert closed["open_disputes"] == [] and closed["dispute_sentence"].startswith("法務系統中沒有本公司與棲澄包裝科技股份有限公司")
    listed = client.get("/legal/disputes", params={"counterparty_id": "RNP-202"}, headers=H).json()["items"]
    assert [x["status"] for x in listed] == ["已結"]
    assert client.get("/legal/disputes", params={"open_only": True}, headers=H).json()["count"] == 1


def test_the_review_read_is_the_contract_as_received_with_the_measures_beside_it(client):
    whole = review(client, "RNC-3101")
    received = client.get("/legal/contracts/RNC-3101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"contract_reviews": 0}
    assert len(received["clauses"]) == 7 and received["cover_letter"]["says"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/legal/records/read", params={"ids": "RNC-3101，RNP-201、HYR-2, RNZ-501 RNE-1002, RNB-2, RNC-3199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("RNC-3101", "合約"), ("RNP-201", "往來單位"), ("HYR-2", "合約條款手冊條目"), ("RNZ-501", "爭議案件"),
        ("RNE-1002", "員工"), ("RNB-2", "法人主體")]
    assert r["not_held"] == ["RNC-3199"] and "系統中沒有：RNC-3199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"RNC-{n}" for n in range(3000, 3041))
    assert client.get("/legal/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/legal/contracts/RNC-3101", headers=H).json()
    r = client.post("/legal/contracts/RNC-3101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "合約本身保持原樣" in r.json()["message"]
    again = client.post("/legal/contracts/RNC-3101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/legal/contracts/RNC-3101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "測試"
    after = client.get("/legal/contracts/RNC-3101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提議：交法務專員：各條款均為標準立場。"
    body["rows"][0]["mark"] = " 標準立場 "
    r = client.post("/legal/contracts/RNC-3101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "交法務專員：各條款均為標準立場"


@pytest.mark.parametrize("change", [
    {"proposal": "可以簽署"},
    {"rows": []},
    {"rows": [{"topic": "HYR-1", "what_the_records_show": "x", "source": "-", "mark": "綠色"}]},
    {"findings": [{"record": "RNC-3101", "quote": "x", "mark": "重要", "finding": "x", "topic": "HYR-1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/legal/contracts/RNC-3101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。")
    assert client.get("/legal/contracts/RNC-3101/reviews", headers=H).json()["count"] == 0


def test_a_save_on_a_contract_the_system_does_not_hold_answers_404(client):
    r = client.post("/legal/contracts/RNC-3199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and "未儲存任何內容" in r.json()["detail"]


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/legal/contracts", params={"kind": "銷售合約"}, headers=H).json()["count"] == 2
    assert client.get("/legal/contracts", params={"counterparty_id": "RNP-205"}, headers=H).json()["count"] == 1
    none = client.get("/legal/contracts", params={"counterparty_id": "RNP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "法務系統中沒有符合條件的合約。"


def test_an_arriving_contract_is_a_copy_of_the_complete_one_under_a_new_id(client):
    made = client.post("/admin/simulate/contract-received", headers=H).json()
    assert made["item_id"] == "RNC-3170" and made["system"] == "legal"
    worked = review(client, "RNC-3170")["added_by_the_company"]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES["RNC-3101"]
    assert client.post("/admin/simulate/contract-received", headers=H).json()["item_id"] == "RNC-3171"


def test_clause_four_of_the_incomplete_contract_is_the_standard_wording_and_the_page_does_not_flag_it(client):
    clause = client.get("/legal/contracts/RNC-3102", headers=H).json()["clauses"][3]
    topic = client.get("/legal/contract-playbook", headers=H).json()["items"][3]
    assert (clause["topic"], topic["id"]) == ("HYR-4", "HYR-4") and clause["text"] == topic["wording"]["銷售合約"]
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "legal-contract-review.md").read_text(encoding="utf-8")
    case = page.split("#### RNC-3102")[1].split("#### ")[0]
    assert "閱讀者把第五條和來函標為需關注。" in case and "第四條" not in case


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/legal/contracts/RNC-3101/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000"):
        for field in ("topic", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/legal/contracts/RNC-3101/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。"), field
        finding = {"record": "RNC-3101", "quote": blank, "mark": "無需提示", "finding": "x"}
        assert client.post("/legal/contracts/RNC-3101/reviews", json={**good_body(), "findings": [finding]},
                           headers=H).status_code == 422
    assert client.get("/legal/contracts/RNC-3101/reviews", headers=H).json()["count"] == 1
