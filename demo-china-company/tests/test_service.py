"""The service system (客服): the after-sales rules, the tickets as received, the review read with every rule topic
measured, the earlier tickets of the same item, the records that may disagree, the read of named records and the save
of a draft review. Also the rules as documents and the sample tickets of Service Ticket Handling, each held to the
records of this company."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "china" / "agents" / "service-ticket-handling"
TOPICS = ["SHR-1", "SHR-3", "SHR-4", "SHR-5", "SHR-6", "SHR-7", "SHR-8"]

CASES = {
    "LCK-7101": ["在保修期内", "未登记退货", "公司承担", "未登记上门", "未提出金额", "无需交售后主管", "已按期答复"],
    "LCK-7102": ["超出保修期", "未登记退货", "客户承担", "未登记上门", "未提出金额", "无需交售后主管", "尚在答复期限内"],
    "LCK-7103": ["不在保修范围", "超出退货期限", "客户承担", "未登记上门", "未提出金额", "无需交售后主管", "已按期答复"],
    "LCK-7104": ["在保修期内", "未登记退货", "公司承担", "尚在时限内", "未提出金额", "需交售后主管", "尚在答复期限内"],
    "LCK-7105": ["在保修期内", "未登记退货", "公司承担", "未登记上门", "超出上限", "需交售后主管", "已按期答复"],
    "LCK-7106": ["在保修期内", "未登记退货", "公司承担", "已超过时限", "未提出金额", "无需交售后主管", "已超过答复期限"],
    "LCK-7107": ["在保修期内", "未登记退货", "公司承担", "尚在时限内", "未提出金额", "无需交售后主管", "尚在答复期限内"],
    "LCK-7108": ["在保修期内", "未登记退货", "公司承担", "未登记上门", "未提出金额", "无需交售后主管", "已按期答复"],
    "LCK-7109": ["在保修期内", "未登记退货", "公司承担", "已按时安排", "未提出金额", "无需交售后主管", "已按期答复"],
    "LCK-7110": ["无法衡量", "无法衡量", "无法衡量", "未登记上门", "未提出金额", "无需交售后主管", "尚在答复期限内"],
    "LCK-7111": ["超出保修期", "未登记退货", "客户承担", "未登记上门", "未提出金额", "无需交售后主管", "已按期答复"],
}


def review(client, ident):
    r = client.get(f"/service/tickets/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"item": "SHR-1 保修期限", "what_the_records_show": "在保修期内。", "source": "LCK-7101",
                      "mark": "在保修期内", "rule": ""}],
            "proposal": "交售后专员：在售后服务规定之内，按规定处理", "summary": "测试。", "reply_draft": "您好。",
            "drafted_by": "测试"}


def test_the_rules_hold_eight_items_with_the_months_hours_and_ceiling(client):
    items = client.get("/service/service-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"SHR-{n}" for n in range(1, 9)]
    assert items[0]["months"] == {"整机": 12, "部件": 18, "易损件": 0}
    assert items[4]["hours"] == {"A级": 24, "B级": 48, "C级": 72}
    assert (items[5]["share"], items[5]["most"]) == (0.2, 5000)


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_ticket_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == TOPICS
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert worked["asks"] == ["维修", "退货", "退款", "赔偿", "投诉", "咨询"]
    assert worked["signs"] == ["无", "人为损坏", "安全事故", "对外投诉"]


def test_the_earlier_tickets_of_one_item_count_and_the_third_goes_to_the_supervisor(client, store):
    worked = review(client, "LCK-7104")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["LCK-7001", "LCK-7002"]
    assert "本单为第3张（此前为LCK-7001和LCK-7002）" in worked["topic_measures"][5]["sentence"]
    # A ticket received more than 90 days before does not count.
    store.data["sv_tickets"]["LCK-7001"]["received_at"] = (date(2026, 11, 29) - timedelta(days=90)).isoformat() + "T09:40"
    worked = review(client, "LCK-7104")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["LCK-7002"]
    assert worked["standing_by_topic"]["SHR-7"] == "无需交售后主管"


def test_a_sum_exactly_on_the_ceiling_does_not_go_over(client, store):
    store.data["sv_tickets"]["LCK-7105"]["amount_claimed"] = 5000.0
    m = review(client, "LCK-7105")["added_by_the_company"]["topic_measures"][4]
    assert m["standing"] == "在上限之内" and m["sentence"].endswith("赔偿上限为5,000.00元，恰为上限，未超出。")


def test_the_warranty_on_its_last_day_and_the_return_window_on_its_last_day(client, store):
    order = store.data["sv_orders"]["XSD-6103"]["items"][0]
    received = date.fromisoformat(store.data["sv_tickets"]["LCK-7103"]["received_at"][:10])
    order["delivered_on"] = (received - timedelta(days=15)).isoformat()
    m = review(client, "LCK-7103")["added_by_the_company"]["topic_measures"][1]
    assert m["standing"] == "在退货期限内" and "恰为退货期限的最后一日" in m["sentence"]
    item = store.data["sv_orders"]["XSD-6102"]["items"][0]
    item["delivered_on"] = "2025-11-30"
    m = review(client, "LCK-7102")["added_by_the_company"]["topic_measures"][0]
    assert m["standing"] == "在保修期内" and "至2026年11月29日" in m["sentence"] and "恰为保修期最后一日" in m["sentence"]


def test_an_order_of_another_customer_is_listed_and_neither_is_chosen(client):
    worked = review(client, "LCK-7111")["added_by_the_company"]
    assert [x["records"] for x in worked["records_that_may_disagree"]] == [["LCK-7111", "XSD-6102"]]
    assert "系统不判断哪一处为准" in worked["records_that_may_disagree"][0]["sentence"]
    for ident in sorted(set(CASES) - {"LCK-7111"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_the_review_read_is_the_ticket_as_received_with_the_measures_beside_it(client):
    whole = review(client, "LCK-7101")
    received = client.get("/service/tickets/LCK-7101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"ticket_reviews": 0}
    assert len(received["message"].split("\n")) == 2


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/service/records/read", params={"ids": "LCK-7101，XSD-6101、SHR-1, KHD-205 LCP-205, LCE-1802, LCK-7199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("LCK-7101", "工单"), ("XSD-6101", "销售订单"), ("SHR-1", "售后服务规定条目"), ("KHD-205", "客户服务档案"),
        ("LCP-205", "往来单位"), ("LCE-1802", "员工")]
    assert r["not_held"] == ["LCK-7199"] and "系统中没有：LCK-7199" in r["sentence"]
    assert "review_drafts" not in r["items"][0]["held"]
    too_many = ", ".join(f"LCK-{n}" for n in range(7000, 7041))
    assert client.get("/service/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/service/tickets/LCK-7101", headers=H).json()
    r = client.post("/service/tickets/LCK-7101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and r.json()["draft"]["reply_draft"] == "您好。"
    assert "回复草稿没有发出" in r.json()["message"]
    assert client.post("/service/tickets/LCK-7101/reviews", json=good_body(), headers=H).json()["draft"]["version"] == 2
    after = client.get("/service/tickets/LCK-7101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("change", [
    {"proposal": "同意免费维修"},
    {"rows": []},
    {"rows": [{"item": "SHR-1", "what_the_records_show": "x", "source": "-", "mark": "同意"}]},
    {"findings": [{"record": "LCK-7101", "quote": "x", "mark": "重要", "finding": "x"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/service/tickets/LCK-7101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get("/service/tickets/LCK-7101/reviews", headers=H).json()["count"] == 0


def test_a_ticket_the_system_does_not_hold_answers_404(client):
    r = client.get("/service/tickets/LCK-7199/review", headers=H)
    assert r.status_code == 404 and r.json()["detail"].startswith("没有编号为 LCK-7199 的工单。")
    assert client.post("/service/tickets/LCK-7199/reviews", json=good_body(), headers=H).status_code == 404


def test_the_list_filters_and_an_arriving_ticket_copies_the_clean_one(client):
    assert client.get("/service/tickets", params={"status": "已关闭"}, headers=H).json()["count"] == 2
    assert client.get("/service/tickets", params={"customer_id": "LCP-205"}, headers=H).json()["count"] == 6
    made = client.post("/admin/simulate/ticket-received", headers=H).json()
    assert made["item_id"] == "LCK-7170" and made["system"] == "service"
    worked = review(client, "LCK-7170")["added_by_the_company"]
    assert worked["standing_by_topic"]["SHR-8"] == "尚在答复期限内" and worked["standing_by_topic"]["SHR-7"] == "无需交售后主管"


def test_a_visit_arranged_on_the_forty_eighth_hour_is_on_time_and_a_minute_later_is_not(client, store):
    """SHR-5 for a customer of grade B: LCK-7106 was received on 2026-11-26 at 14:30."""
    for arranged, standing in (("2026-11-28T14:30", "已按时安排"), ("2026-11-28T14:31", "已超过时限")):
        store.data["sv_tickets"]["LCK-7106"]["visit_arranged_at"] = arranged
        measure = review(client, "LCK-7106")["added_by_the_company"]["topic_measures"][3]
        assert measure["facts"]["hours"] == 48 and measure["standing"] == standing


# ---------------------------------------------------------------- the rules as documents, the sample tickets

def maker():
    spec = importlib.util.spec_from_file_location("make_service_rule_documents", ROOT / "tools" / "make_service_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_service_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/LCK-*.txt")), ids=lambda p: p.name)
def test_a_sample_ticket_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    assert text.splitlines()[0].startswith("模拟数据：")
    for paragraph in read["message"].split("\n"):
        assert paragraph in text
    for note in read["notes"]:
        assert note["says"] in text
    for m in read["added_by_the_company"]["topic_measures"]:
        assert m["sentence"] in text, m["topic"]


def test_there_is_a_sample_inside_the_rules_and_one_with_no_order():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the china pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["LCK-7101-inside-the-rules.txt", "LCK-7110-no-order.txt"]


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/service/tickets/LCK-7101/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000", "\u200b"):
        for field in ("item", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/service/tickets/LCK-7101/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。"), field
        for field in ("record", "quote", "finding"):
            finding = {"record": "LCK-7101", "quote": "x", "mark": "无需提示", "finding": "x", field: blank}
            assert client.post("/service/tickets/LCK-7101/reviews", json={**good_body(), "findings": [finding]},
                               headers=H).status_code == 422, field
    assert client.get("/service/tickets/LCK-7101/reviews", headers=H).json()["count"] == 1


def test_of_two_tickets_received_at_the_same_minute_the_lower_number_came_first(client):
    """SHR-7: the third ticket on one item goes to the supervisor, and two arrivals make the second one the third."""
    for ident in ("LCK-7170", "LCK-7171"):
        assert client.post("/admin/simulate/ticket-received", headers=H).json()["item_id"] == ident
    first = review(client, "LCK-7170")["added_by_the_company"]
    assert [x["ticket"] for x in first["earlier_tickets"]] == ["LCK-7101"]
    assert first["standing_by_topic"]["SHR-7"] == "无需交售后主管"
    second = review(client, "LCK-7171")["added_by_the_company"]
    assert [x["ticket"] for x in second["earlier_tickets"]] == ["LCK-7101", "LCK-7170"]
    assert second["standing_by_topic"]["SHR-7"] == "需交售后主管"
    assert "本单为第3张（此前为LCK-7101和LCK-7170）" in \
        next(m["sentence"] for m in second["topic_measures"] if m["topic"] == "SHR-7")
