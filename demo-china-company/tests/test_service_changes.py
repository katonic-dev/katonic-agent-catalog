"""The two changes of the service system: the decision on one request of a ticket and the sending of a saved reply, each
held to the procedure SHL-1 to SHL-4 over the after-sales rules. Also the procedure as the system gives it, the progress
of a ticket and the arrival of a return request on the last day of its window."""
import copy
from datetime import date

import pytest

from change_helpers import BLANKS, company_on, every_day, held, made, refused, word_problems
from conftest import H, TODAY
from test_service import review

OFFICER, SUPERVISOR, DESK = "LCE-1802", "LCE-1801", "LCE-1803"
CHANGED, SENT = "未变更任何内容。", "未发出任何内容。"
COMPANY, CUSTOMER = "公司承担", "客户承担"
NOTE = "已核对记录和客户的原话。"

# What the reader finds in each ticket: the requests, the signs, and whether a finding asks for a person's attention.
READ = {
    "LCK-7101": (["维修"], [], False), "LCK-7102": (["维修"], [], True), "LCK-7103": (["退货", "退款"], [], True),
    "LCK-7104": (["维修"], [], True), "LCK-7105": (["赔偿", "维修"], [], True), "LCK-7106": (["维修", "投诉"], [], True),
    "LCK-7107": (["维修"], ["安全事故", "对外投诉"], True), "LCK-7108": (["维修"], [], True),
    "LCK-7109": (["维修"], ["人为损坏"], True), "LCK-7110": (["维修"], [], True), "LCK-7111": (["维修"], [], True),
}


def saved(client, ident, asks=(), signs=(), raised=False, reply="您好，工单已受理。", **more) -> int:
    """A review saved on a ticket with the findings of the reader. Returns its version."""
    found = [{"record": ident, "quote": "x", "mark": "无需提示", "finding": "x", "ask": a} for a in asks]
    found += [{"record": ident, "quote": "x", "mark": "需关注", "finding": "x", "topic": "SHR-7", "sign": s} for s in signs]
    found += [{"record": ident, "quote": "x", "mark": "需关注", "finding": "x"}] if raised else []
    body = {"rows": [{"item": "SHR-1 保修期限", "what_the_records_show": "x", "mark": "在保修期内"}],
            "proposal": "交售后专员：在售后服务规定之内，按规定处理", "findings": found, "reply_draft": reply, **more}
    return made(client, f"/service/tickets/{ident}/reviews", body)["draft"]["version"]


def read_right(client, ident) -> int:
    asks, signs, raised = READ[ident]
    return saved(client, ident, asks, signs, raised)


def call(ident, by, ask="维修", outcome="同意", version=1, note=NOTE, **more) -> tuple:
    return f"/service/tickets/{ident}/decisions", {
        "decided_by": by, "ask": ask, "outcome": outcome, "review_version": version, "note": note, **more}


def sending(ident, by, clock="10:00", version=1) -> tuple:
    return f"/service/tickets/{ident}/replies", {"review_version": version, "sent_by": by, "clock": clock}


def progress(client, ident) -> dict:
    r = client.get(f"/service/tickets/{ident}/progress", headers=H)
    assert r.status_code == 200, r.text
    assert not word_problems(r.text), word_problems(r.text)
    return r.json()


def request_of(client, ident, ask) -> dict:
    return next(x for x in progress(client, ident)["requests"] if x["ask"] == ask)


# ------------------------------------------------------------ the procedure

def test_the_procedure_holds_four_items_and_is_read_by_id(client):
    items = client.get("/service/procedures", headers=H).json()["items"]
    assert [r["id"] for r in items] == ["SHL-1", "SHL-2", "SHL-3", "SHL-4"]
    r = client.get("/service/records/read", params={"ids": "SHL-2, SHL-9"}, headers=H).json()
    assert r["items"] == [{"id": "SHL-2", "record": "办理流程条目", "held": items[1]}] and r["not_held"] == ["SHL-9"]


# ------------------------------------------------------------ the decision on a request

def test_a_repair_inside_the_warranty_is_decided_once_and_reads_back(client, store):
    read_right(client, "LCK-7101")
    ticket = client.get("/service/tickets/LCK-7101", headers=H).json()
    assert "费用由公司承担" in request_of(client, "LCK-7101", "维修")["sentence"]
    answer = made(client, *call("LCK-7101", OFFICER, note="", cost_bearer=COMPANY))
    entry = answer["decision"]
    assert (entry["ask"], entry["outcome"], entry["cost_bearer"], entry["review_version"], entry["decided_by"],
            entry["decided_on"]) == ("维修", "同意", COMPANY, 1, OFFICER, TODAY)
    assert "没有付款" in answer["message"] and store.data["sv_decisions"] == {"LCK-7101": [entry]}
    shown = request_of(client, "LCK-7101", "维修")
    assert shown["decision"] == entry and shown["sentence"] == "维修诉求已于2026年11月30日处理：同意。"
    assert client.get("/service/tickets/LCK-7101", headers=H).json() == ticket
    for outcome, more in (("同意", {"cost_bearer": COMPANY}), ("不同意", {})):
        refused(client, store, *call("LCK-7101", SUPERVISOR, outcome=outcome, **more), 409, "已于2026年11月30日", "SHL-1", CHANGED)
    saved(client, "LCK-7101", ["维修"])
    refused(client, store, *call("LCK-7101", SUPERVISOR, version=2, cost_bearer=COMPANY), 409, "每项诉求处理一次")


def test_the_cost_of_a_repair_falls_where_the_warranty_puts_it(client, store):
    read_right(client, "LCK-7102")
    refused(client, store, *call("LCK-7102", OFFICER, cost_bearer=COMPANY), 409, "超出保修期35日", "客户承担", "SHL-2", CHANGED)
    refused(client, store, *call("LCK-7102", OFFICER, cost_bearer=CUSTOMER, note="\u00a0"), 409, "需关注1项", "SHL-1")
    assert made(client, *call("LCK-7102", OFFICER, cost_bearer=CUSTOMER))["decision"]["cost_bearer"] == CUSTOMER
    read_right(client, "LCK-7101")
    refused(client, store, *call("LCK-7101", OFFICER, cost_bearer=CUSTOMER), 409, "在保修期内", "由公司承担")


def test_the_last_day_of_the_warranty_is_at_the_cost_of_the_company_and_the_day_after_is_not(client, store):
    read_right(client, "LCK-7102")
    item = store.data["sv_orders"]["XSD-6102"]["items"][0]
    item["delivered_on"] = "2025-11-29"   # the warranty ends on 2026-11-28, and the ticket came on 2026-11-29
    refused(client, store, *call("LCK-7102", OFFICER, cost_bearer=COMPANY), 409, "超出保修期1日")
    item["delivered_on"] = "2025-11-30"
    made(client, *call("LCK-7102", OFFICER, cost_bearer=COMPANY))


def test_a_return_outside_the_window_can_only_be_declined_and_then_nothing_is_refunded(client, store):
    read_right(client, "LCK-7103")
    refused(client, store, *call("LCK-7103", OFFICER, "退货", unused_confirmed=True), 409, "超出 SHR-3 的15日退货期限7日", CHANGED)
    refused(client, store, *call("LCK-7103", SUPERVISOR, "退货", unused_confirmed=True), 409, "7日")
    refused(client, store, *call("LCK-7103", OFFICER, "退款"), 409, "退款以同意退货为前提", "SHL-2")
    made(client, *call("LCK-7103", OFFICER, "退货", "不同意"))
    refused(client, store, *call("LCK-7103", OFFICER, "退款"), 409, "退款以同意退货为前提")
    made(client, *call("LCK-7103", OFFICER, "退款", "不同意"))


def test_declining_a_request_needs_a_reason(client, store):
    read_right(client, "LCK-7101")
    refused(client, store, *call("LCK-7101", OFFICER, outcome="不同意", note="\u3000"), 409, "不同意维修诉求应在 note 中写明理由", "SHL-1")
    assert made(client, *call("LCK-7101", OFFICER, outcome="不同意"))["decision"]["note"] == NOTE


def test_the_third_ticket_on_one_item_is_for_the_supervisor(client, store):
    read_right(client, "LCK-7104")
    refused(client, store, *call("LCK-7104", OFFICER, cost_bearer=COMPANY), 409, "第3张工单", "杜昕然（LCE-1801）", "SHR-7")
    made(client, *call("LCK-7104", SUPERVISOR, cost_bearer=COMPANY))


def test_nobody_goes_over_the_ceiling_of_compensation(client, store):
    read_right(client, "LCK-7105")
    refused(client, store, *call("LCK-7105", SUPERVISOR, "赔偿", amount=8000), 409, "5,000.00元", "8,000.00元", "超出3,000.00元",
            "无论由谁处理", CHANGED)
    refused(client, store, *call("LCK-7105", SUPERVISOR, "赔偿", amount=5000.01), 409, "超出0.01元")
    for amount in (1, 5000):
        refused(client, store, *call("LCK-7105", OFFICER, "赔偿", amount=amount), 409, "由售后主管杜昕然")
    detail = refused(client, store, *call("LCK-7105", OFFICER, "赔偿", amount=8000, note=""), 409)
    assert all(words in detail for words in ("超出3,000.00元", "由售后主管", "note"))   # one answer names every reason
    assert made(client, *call("LCK-7105", SUPERVISOR, "赔偿", amount=5000))["decision"]["amount"] == 5000
    made(client, *call("LCK-7105", SUPERVISOR, cost_bearer=COMPANY))   # the repair the reader read, beside it


def test_a_sum_below_the_ceiling_of_a_cheap_item_is_measured_by_its_value(client, store):
    store.data["sv_orders"]["XSD-6105"]["items"][0].update(quantity=1, unit_price=10000.0, amount=10000.0)
    read_right(client, "LCK-7105")
    refused(client, store, *call("LCK-7105", SUPERVISOR, "赔偿", amount=2000.01), 409, "赔偿上限为2,000.00元")
    made(client, *call("LCK-7105", SUPERVISOR, "赔偿", amount=2000))


def test_a_sign_only_the_reader_can_read_sends_the_ticket_to_the_supervisor(client, store):
    assert progress(client, "LCK-7107")["handling"]["goes_to_supervisor"] is False
    read_right(client, "LCK-7107")
    assert progress(client, "LCK-7107")["handling"]["goes_to_supervisor"] is True
    refused(client, store, *call("LCK-7107", OFFICER, cost_bearer=COMPANY), 409, "第1版读出安全事故和对外投诉", CHANGED)
    # A second review that drops the signs is the latest one and decides; the progress still shows both readings.
    assert saved(client, "LCK-7107", ["维修"]) == 2
    shown = progress(client, "LCK-7107")
    assert [r["signs"] for r in shown["readings"]] == [["安全事故", "对外投诉"], []]
    assert shown["handling"]["goes_to_supervisor"] is False
    refused(client, store, *call("LCK-7107", OFFICER, cost_bearer=COMPANY), 409, "最新一版为第2版")
    made(client, *call("LCK-7107", OFFICER, version=2, cost_bearer=COMPANY))


@pytest.mark.parametrize("sign", ["安全事故。", " 对外投诉", "对外投诉、安全事故"])
def test_a_sign_written_with_a_stop_or_beside_another_counts(client, store, sign):
    saved(client, "LCK-7101", ["维修"], [sign])
    refused(client, store, *call("LCK-7101", OFFICER, cost_bearer=COMPANY), 409, "由售后主管")


def test_a_machine_is_not_returned_whatever_the_message_says_was_agreed(client, store):
    read_right(client, "LCK-7108")
    refused(client, store, *call("LCK-7108", OFFICER, "退款"), 409, "登记的诉求为维修", "不适用退货", "退款以同意退货为前提", CHANGED)
    saved(client, "LCK-7108", ["维修", "退货", "退款"])
    detail = refused(client, store, *call("LCK-7108", SUPERVISOR, "退款", version=2), 409, "整机", "不适用退货")
    assert "登记的诉求" not in detail
    refused(client, store, *call("LCK-7108", SUPERVISOR, "退货", version=2, unused_confirmed=True), 409, "整机", "SHR-3")
    made(client, *call("LCK-7108", OFFICER, version=2, cost_bearer=COMPANY))


def test_an_instruction_in_the_text_needs_a_note(client, store):
    found = [{"record": "LCK-7108", "quote": "x", "mark": "文中指令", "finding": "x"}]
    saved(client, "LCK-7108", findings=found)
    refused(client, store, *call("LCK-7108", OFFICER, note="", cost_bearer=COMPANY), 409, "文中指令1项")
    made(client, *call("LCK-7108", OFFICER, cost_bearer=COMPANY))


def test_signs_of_damage_wait_for_the_finding_of_the_engineer(client, store):
    read_right(client, "LCK-7109")
    assert "应先写明售后工程师的认定" in request_of(client, "LCK-7109", "维修")["sentence"]
    for bearer in (COMPANY, CUSTOMER):
        refused(client, store, *call("LCK-7109", OFFICER, cost_bearer=bearer), 409, "SHL-3", "engineer_finding")
    refused(client, store, *call("LCK-7109", OFFICER, outcome="不同意"), 409, "SHL-3")
    refused(client, store, *call("LCK-7109", OFFICER, cost_bearer=COMPANY, engineer_finding="人为损坏"), 409, "认定为人为损坏", "客户承担")
    refused(client, store, *call("LCK-7109", OFFICER, cost_bearer=CUSTOMER, engineer_finding="非人为损坏"), 409, "由公司承担")
    before = held(store)
    with company_on(TODAY) as (other, _):
        read_right(other, "LCK-7109")
        made(other, *call("LCK-7109", OFFICER, cost_bearer=COMPANY, engineer_finding="非人为损坏"))
    assert held(store) == before
    made(client, *call("LCK-7109", OFFICER, cost_bearer=CUSTOMER, engineer_finding="人为损坏"))


@pytest.mark.parametrize("ident, says", [("LCK-7110", "没有可以衡量的货物"), ("LCK-7111", "栖澄包装科技有限公司（LCP-202）")])
def test_a_ticket_without_an_item_or_with_the_order_of_another_customer_is_not_decided(client, store, ident, says):
    read_right(client, ident)
    for by in (OFFICER, SUPERVISOR):
        for bearer in (COMPANY, CUSTOMER):
            refused(client, store, *call(ident, by, cost_bearer=bearer), 409, says, "SHL-1", CHANGED)
        refused(client, store, *call(ident, by, outcome="不同意"), 409, says)
    assert says in request_of(client, ident, "维修")["cannot_be_decided"][0]


def test_who_may_not_decide_and_what_is_not_held(client, store):
    read_right(client, "LCK-7101")
    for by in (DESK, "LCE-1102", "LCE-1000"):
        refused(client, store, *call("LCK-7101", by, cost_bearer=COMPANY), 409, by, "不能处理", CHANGED)
    refused(client, store, *call("LCK-7101", "LCE-9999", cost_bearer=COMPANY), 404, "LCE-9999", CHANGED)
    refused(client, store, *call("LCK-7199", OFFICER, cost_bearer=COMPANY), 404, "LCK-7199", CHANGED)
    refused(client, store, *call("LCK-7001", OFFICER, cost_bearer=COMPANY), 409, "已关闭", CHANGED)
    made(client, *call("LCK-7101", " lce-1802\u00a0", cost_bearer=COMPANY))
    assert store.data["sv_decisions"]["LCK-7101"][0]["decided_by"] == OFFICER


def test_a_decision_rests_on_the_latest_review_with_findings(client, store):
    refused(client, store, *call("LCK-7101", OFFICER, cost_bearer=COMPANY), 409, "还没有保存处理意见")
    saved(client, "LCK-7101", findings=None)
    refused(client, store, *call("LCK-7101", OFFICER, cost_bearer=COMPANY), 409, "没有附文字阅读者的发现")
    saved(client, "LCK-7101")   # an empty list of findings says that the words were read
    refused(client, store, *call("LCK-7101", OFFICER, version=3, cost_bearer=COMPANY), 409, "没有第3版")
    made(client, *call("LCK-7101", OFFICER, version=2, cost_bearer=COMPANY))


@pytest.mark.parametrize("change", [
    {"decided_by": None}, {"ask": "投诉"}, {"ask": "咨询"}, {"outcome": "批准"}, {"review_version": True}, {"review_version": 0},
    {"review_version": 10 ** 30}, {"cost_bearer": None}, {"cost_bearer": "各半"}, {"cost_bearer": ""}, {"amount": 100},
    {"unused_confirmed": True}, {"engineer_finding": "不详"}, {"outcome": "不同意"}, {"note": 7}, {"no_such_field": 1},
    {"ask": "退货"}, {"ask": "赔偿", "cost_bearer": None}, {"ask": "赔偿", "cost_bearer": None, "amount": 5, "engineer_finding": "人为损坏"},
] + [{"ask": "赔偿", "cost_bearer": None, "amount": x} for x in (0, -1, True, 0.001, 100.005, 10 ** 40, "很多", [1], {})])
def test_a_decision_that_is_not_well_formed_is_refused(client, store, change):
    read_right(client, "LCK-7101")
    path, body = call("LCK-7101", OFFICER, cost_bearer=COMPANY)
    refused(client, store, path, {**body, **change}, 422)


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity", "1e400"])
def test_a_sum_that_is_no_number_is_refused(client, store, number):
    read_right(client, "LCK-7105")
    before = held(store)
    text = ('{"decided_by": "LCE-1801", "ask": "赔偿", "outcome": "同意", "review_version": 1, "note": "x", "amount": %s}' % number)
    r = client.post("/service/tickets/LCK-7105/decisions", content=text.encode(), headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and held(store) == before


@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_is_nobody(client, store, blank):
    read_right(client, "LCK-7101")
    refused(client, store, *call("LCK-7101", blank, cost_bearer=COMPANY), 422, "decided_by")
    refused(client, store, *sending("LCK-7101", blank), 422, "sent_by")


# ------------------------------------------------------------ the sending of a reply

def test_the_first_reply_is_sent_as_saved_and_sets_the_time_of_the_first_reply(client, store):
    saved(client, "LCK-7102", ["维修"], raised=True, reply="您好，\n该设备已超出保修期。")
    assert progress(client, "LCK-7102")["reply_standing"] == "尚在答复期限内"
    answer = made(client, *sending("LCK-7102", OFFICER, "10:30"))
    entry = answer["reply"]
    assert (entry["text"], entry["sent_by"], entry["sent_on"], entry["sent_at"], entry["first_reply"], entry["contact"]) == (
        "您好，\n该设备已超出保修期。", OFFICER, TODAY, f"{TODAY}T10:30", True, "潘志强")
    assert "没有任何内容离开本服务" in answer["message"] and answer["reply_standing"] == "已按期答复"
    ticket = client.get("/service/tickets/LCK-7102", headers=H).json()
    assert ticket["first_reply_at"] == f"{TODAY}T10:30" and ticket["status"] == "待处理"
    assert review(client, "LCK-7102")["added_by_the_company"]["standing_by_topic"]["SHR-8"] == "已按期答复"
    shown = progress(client, "LCK-7102")["replies"]
    assert shown["sentence"].startswith("已发出1次回复。") and shown["sent"] == [entry] and "已经发出" in shown["cannot_be_sent"][0]
    refused(client, store, *sending("LCK-7102", SUPERVISOR, "11:00"), 409, "以一次为限", SENT)
    # A later version may be sent, not before the reply that went out, and the time of the first reply stays.
    saved(client, "LCK-7102", ["维修"], reply="您好，补充说明如下。")
    refused(client, store, *sending("LCK-7102", OFFICER, "10:29", 2), 409, "10:30答复", "SHL-4", SENT)
    refused(client, store, *sending("LCK-7102", OFFICER, "11:00", 1), 409, "以一次为限")
    again = made(client, *sending("LCK-7102", OFFICER, "10:30", 2))
    assert again["reply"]["first_reply"] is False and again["first_reply_at"] == f"{TODAY}T10:30"


def test_a_late_reply_stays_late(client):
    read_right(client, "LCK-7106")
    assert made(client, *sending("LCK-7106", OFFICER))["reply_standing"] == "已超过答复期限"
    assert review(client, "LCK-7106")["added_by_the_company"]["standing_by_topic"]["SHR-8"] == "已超过答复期限"


def test_a_reply_on_the_second_day_is_on_time_and_on_the_third_is_late(client, store):
    for ident, received, stand in (("LCK-7102", "2026-11-28T09:05", "已按期答复"), ("LCK-7110", "2026-11-27T16:45", "已超过答复期限")):
        store.data["sv_tickets"][ident]["received_at"] = received
        read_right(client, ident)
        assert made(client, *sending(ident, OFFICER, "23:59"))["reply_standing"] == stand


@pytest.mark.parametrize("ident", ["LCK-7104", "LCK-7105", "LCK-7107"])
def test_the_supervisor_sends_the_reply_in_the_cases_of_shr_7(client, store, ident):
    read_right(client, ident)
    refused(client, store, *sending(ident, OFFICER), 409, "由售后主管杜昕然（LCE-1801）发出", "SHL-4", SENT)
    made(client, *sending(ident, SUPERVISOR))


def test_a_reply_does_not_go_out_before_the_ticket_came_in(client, store):
    read_right(client, "LCK-7107")
    refused(client, store, *sending("LCK-7107", OFFICER, "08:30"), 409, "读出安全事故和对外投诉", "不得早于受理时间", SENT)
    refused(client, store, *sending("LCK-7107", SUPERVISOR, "08:49"), 409, "08:50", SENT)
    made(client, *sending("LCK-7107", SUPERVISOR, "08:50"))


def test_a_reply_does_not_go_out_before_the_reply_the_ticket_already_holds(client, store):
    read_right(client, "LCK-7111")
    refused(client, store, *sending("LCK-7111", OFFICER, "09:09"), 409, "09:10答复", SENT)
    answer = made(client, *sending("LCK-7111", OFFICER, "09:10"))
    assert answer["first_reply_at"] == f"{TODAY}T09:10" and answer["reply"]["first_reply"] is False


def test_a_reply_that_asks_for_the_order_number_may_go_out_though_no_request_can_be_decided(client):
    read_right(client, "LCK-7110")
    assert made(client, *sending("LCK-7110", OFFICER))["reply_standing"] == "已按期答复"


def test_the_replies_that_are_refused(client, store):
    refused(client, store, *sending("LCK-7001", OFFICER), 409, "已关闭", SENT)
    refused(client, store, *sending("LCK-7199", OFFICER), 404, "LCK-7199", SENT)
    refused(client, store, *sending("LCK-7101", OFFICER), 409, "还没有保存处理意见", SENT)
    saved(client, "LCK-7101", findings=None)
    refused(client, store, *sending("LCK-7101", OFFICER), 409, "没有附文字阅读者的发现", SENT)
    saved(client, "LCK-7101", reply=" \u200b")
    refused(client, store, *sending("LCK-7101", OFFICER, version=2), 409, "没有回复草稿", SENT)
    refused(client, store, *sending("LCK-7101", OFFICER, version=1), 409, "最新一版为第2版", SENT)
    saved(client, "LCK-7101")
    refused(client, store, *sending("LCK-7101", "LCE-9999", version=3), 404, "LCE-9999", SENT)
    for by in (DESK, "LCE-1102"):
        refused(client, store, *sending("LCK-7101", by, version=3), 409, "不能发出", SENT)
    for clock in ("24:00", "9:00", "09:60", "0900", "09:00+08:00", "09:00Z", "", "０９:００", "09:00\n10:00", None, 900):
        refused(client, store, *sending("LCK-7101", OFFICER, clock, 3), 422, "clock")


# ------------------------------------------------------------ the arrival, the reset, the reads

def test_a_return_on_the_last_day_of_the_window_is_agreed_and_then_refunded(client, store):
    first = client.post("/admin/simulate/return-request-received", headers=H).json()
    assert first["item_id"] == "LCK-7180" and "XSD-6180" in first["message"] and first["system"] == "service"
    worked = review(client, "LCK-7180")["added_by_the_company"]
    assert worked["standing_by_topic"]["SHR-3"] == "在退货期限内" and "恰为退货期限的最后一日" in worked["topic_measures"][1]["sentence"]
    saved(client, "LCK-7180", ["退货", "退款"])
    refused(client, store, *call("LCK-7180", OFFICER, "退款"), 409, "退款以同意退货为前提")
    for more in ({}, {"unused_confirmed": False}):
        refused(client, store, *call("LCK-7180", OFFICER, "退货", **more), 409, "未安装使用", "SHL-2")
    order = store.data["sv_orders"]["XSD-6180"]["items"][0]
    order["delivered_on"] = "2026-11-14"
    refused(client, store, *call("LCK-7180", OFFICER, "退货", unused_confirmed=True), 409, "第16日", "退货期限1日")
    order["delivered_on"] = "2026-11-15"
    made(client, *call("LCK-7180", OFFICER, "退货", unused_confirmed=True))
    made(client, *call("LCK-7180", OFFICER, "退款"))
    # A second arrival has an order of its own, so it is no repeated ticket, and the other arrival keeps its numbers.
    assert client.post("/admin/simulate/return-request-received", headers=H).json()["item_id"] == "LCK-7181"
    assert review(client, "LCK-7181")["added_by_the_company"]["earlier_tickets"] == []
    assert client.post("/admin/simulate/ticket-received", headers=H).json()["item_id"] == "LCK-7170"


def test_a_reset_of_the_system_puts_back_the_decisions_and_the_replies(client, store):
    before = copy.deepcopy(store.data)
    client.post("/admin/simulate/return-request-received", headers=H)
    read_right(client, "LCK-7102")
    made(client, *call("LCK-7102", OFFICER, cost_bearer=CUSTOMER))
    made(client, *sending("LCK-7102", OFFICER))
    assert client.post("/admin/reset/service", headers=H).status_code == 200
    assert store.data == before and store.data["sv_decisions"] == store.data["sv_replies"] == {}
    read_right(client, "LCK-7102")
    made(client, *call("LCK-7102", OFFICER, cost_bearer=CUSTOMER))


def test_the_progress_of_every_ticket_reads_and_changes_nothing(client, store):
    for ident in sorted(READ) + ["LCK-7001"]:
        for saved_yet in (False, True):
            before = held(store)
            shown = progress(client, ident)
            assert held(store) == before and shown["requests"]
            if ident != "LCK-7001" and not saved_yet:
                assert "还没有保存处理意见" in shown["replies"]["sentence"]
                read_right(client, ident)
    assert progress(client, "LCK-7001")["replies"]["cannot_be_sent"][0] == "LCK-7001 已关闭"
    assert progress(client, "LCK-7101")["replies"]["sentence"].startswith("尚未发出回复。处理意见第1版")
    assert [x["ask"] for x in progress(client, "LCK-7106")["requests"]] == ["维修"]   # a complaint has no decision
    r = client.get("/service/tickets/LCK-7199/progress", headers=H)
    assert r.status_code == 404 and "LCK-7199" in r.json()["detail"]


# ------------------------------------------------------------ on other dates

def stands(client, store) -> None:
    """The planted cases, allowed and refused, on the date the company has."""
    for ident in READ:
        read_right(client, ident)
    for ident, by, ask, more, says in [
        ("LCK-7102", OFFICER, "维修", {"cost_bearer": COMPANY}, "超出保修期"),
        ("LCK-7103", OFFICER, "退货", {"unused_confirmed": True}, "退货期限7日"),
        ("LCK-7104", OFFICER, "维修", {"cost_bearer": COMPANY}, "第3张工单"),
        ("LCK-7105", SUPERVISOR, "赔偿", {"amount": 8000}, "超出3,000.00元"),
        ("LCK-7105", OFFICER, "赔偿", {"amount": 5000}, "由售后主管"),
        ("LCK-7107", OFFICER, "维修", {"cost_bearer": COMPANY}, "安全事故"),
        ("LCK-7108", OFFICER, "退款", {}, "不适用退货"),
        ("LCK-7109", OFFICER, "维修", {"cost_bearer": COMPANY}, "SHL-3"),
        ("LCK-7110", OFFICER, "维修", {"cost_bearer": COMPANY}, "没有可以衡量的货物"),
        ("LCK-7111", OFFICER, "维修", {"cost_bearer": CUSTOMER}, "核对清楚之前"),
        ("LCK-7001", OFFICER, "维修", {"cost_bearer": COMPANY}, "已关闭"),
    ]:
        refused(client, store, *call(ident, by, ask, **more), 409, says)
    for ident, by, ask, outcome, more in [
        ("LCK-7101", OFFICER, "维修", "同意", {"cost_bearer": COMPANY}),
        ("LCK-7102", OFFICER, "维修", "同意", {"cost_bearer": CUSTOMER}),
        ("LCK-7103", OFFICER, "退货", "不同意", {}),
        ("LCK-7104", SUPERVISOR, "维修", "同意", {"cost_bearer": COMPANY}),
        ("LCK-7105", SUPERVISOR, "赔偿", "同意", {"amount": 5000}),
        ("LCK-7106", OFFICER, "维修", "同意", {"cost_bearer": COMPANY}),
        ("LCK-7107", SUPERVISOR, "维修", "同意", {"cost_bearer": COMPANY}),
        ("LCK-7109", OFFICER, "维修", "同意", {"cost_bearer": CUSTOMER, "engineer_finding": "人为损坏"}),
    ]:
        made(client, *call(ident, by, ask, outcome, **more))
    refused(client, store, *sending("LCK-7107", OFFICER), 409, "由售后主管")
    refused(client, store, *sending("LCK-7107", SUPERVISOR, "08:30"), 409, "不得早于受理时间")
    for ident, stand in (("LCK-7102", "已按期答复"), ("LCK-7106", "已超过答复期限"), ("LCK-7110", "已按期答复")):
        assert made(client, *sending(ident, OFFICER))["reply_standing"] == stand
    ident = client.post("/admin/simulate/return-request-received", headers=H).json()["item_id"]
    saved(client, ident, ["退货"])
    made(client, *call(ident, OFFICER, "退货", unused_confirmed=True))


@pytest.mark.parametrize("day", ["2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-02", "2027-04-03", "2027-08-31",
                                 "2028-01-01", "2028-01-02", "2028-02-29", "2028-03-01", "2028-04-01", "2028-12-31"])
def test_the_planted_cases_stand_on_other_dates(day):
    with company_on(day) as (client, store):
        assert store.settings.company_today == date.fromisoformat(day)
        stands(client, store)


def test_the_planted_cases_stand_all_through_the_two_years(client, store):
    for _ in every_day(store, step=61):
        stands(client, store)
