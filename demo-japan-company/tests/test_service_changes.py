"""The four changes of the service system: a remedy decided, a saved reply sent, an engineer's visit arranged and a
ticket closed. Each planted case with its right answer, each refusal with its figure and the unchanged data, the limits,
a second call, a saved note that says more than the records do, and the same cases on other company dates."""
from datetime import date, timedelta

import pytest

from change_checks import (SOME_DAYS, blank_name_refused, every_day, held, made, odd_input_survived, on_day, put_back,
                           reads_change_nothing, refused, store_of, well_worded)
from conftest import H

HEAD, OFFICER, DESK, ENGINEER, OUTSIDER = "MNE-1802", "MNE-1803", "MNE-1804", "MNE-1805", "MNE-1303"
WITHIN = "サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください"
TO_SETTLE = "サポート担当へ回付：文面に要確認の指摘があります"
UP_BY_RULE = "サポート課長へ上申：アフターサービス規程によりサポート課長の対応が必要です"
UP_BY_WORDS = "サポート課長へ上申：文面にサポート課長の対応が必要な事情があります"
REPLY = "お問い合わせをいただき、ありがとうございます。"
DEFECT = {"by": ENGINEER, "result": "製品の不具合", "finding": "電源基板の不具合を確かめた。"}
MISUSE = {"by": ENGINEER, "result": "誤使用による故障", "finding": "落下による破損を確かめた。"}
READS = ("/service/service-procedures", "/service/tickets", "/service/tickets/TOI-7101", "/service/tickets/TOI-7101/review",
         "/service/tickets/TOI-7101/actions", "/service/tickets/TOI-7101/reviews",
         "/service/records/read?ids=AST-1,KTE-801,HNS-901,HMN-1001,TOI-7101")


def path(ident, act="decisions"):
    return f"/service/tickets/{ident}/{act}"


def get(client, where):
    r = client.get("/service" + where, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standing(client, ident, topic):
    return get(client, f"/tickets/{ident}/review")["added_by_the_company"]["standing_by_topic"][topic]


def actions(client, ident):
    return get(client, f"/tickets/{ident}/actions")


def noted(client, ident, proposal=WITHIN, sign="なし", mark="指摘なし", reply=REPLY):
    """Saves a handling note, as an agent does, and returns its version."""
    body = {"rows": [{"item": "ASK-1 保証期間", "what_the_records_show": "照合の結果。", "source": ident, "mark": "保証期間内"}],
            "proposal": proposal, "reply_draft": reply,
            "findings": [{"record": ident, "quote": "引用", "mark": mark, "finding": "説明。", "sign": sign}]}
    return made(client, path(ident, "reviews"), body, kind="draft")["draft"]["version"]


def remedy(kind, ask="修理", by=OFFICER, version=1, **more):
    return {"kind": kind, "answers_ask": ask, "decided_by": by, "review_version": version, **more}


def reply(by=OFFICER, version=1, clock="15:00"):
    return {"review_version": version, "sent_by": by, "clock": clock}


def visit(client, slot="午前", ahead=1, by=OFFICER, engineer=ENGINEER, clock="09:30"):
    day = store_of(client).settings.company_today + timedelta(days=ahead)
    return {"visit_on": day.isoformat(), "slot": slot, "engineer": engineer, "arranged_by": by, "clock": clock}


def arrived(client, kind):
    return client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"]


# ---------------------------------------------------------------- the procedures and the reads

def test_the_procedures_are_five_and_their_ids_are_read_by_number(client):
    items = get(client, "/service-procedures")["items"]
    assert [r["id"] for r in items] == [f"AST-{n}" for n in range(1, 6)]
    assert items[1]["supervisor"] == HEAD and items[2]["engineer"] == ENGINEER and list(items[3]["slots"]) == ["午前", "午後"]
    found = get(client, "/records/read?ids=AST-4,KTE-801")
    assert found["items"][0]["record"] == "アフターサービス手続" and found["not_held"] == ["KTE-801"]


def test_at_the_start_nothing_is_recorded_and_the_read_says_what_is_left(client):
    for ident in [f"TOI-{n}" for n in range(7101, 7111)]:
        a = actions(client, ident)
        assert (a["decisions"], a["replies"], a["visits"], a["closing"]) == ([], [], [], None)
        assert a["before_closing"] and a["sentence"] == f"{ident} に記録した決定、返信、訪問の手配はありません。"
        assert a["goes_to_the_supervisor"]["yes"] is (ident == "TOI-7105")
        assert "actions" not in get(client, f"/tickets/{ident}/review")["added_by_the_company"]
    assert actions(client, "TOI-7001")["before_closing"] == []
    r = client.get(path("TOI-7199", "actions"), headers=H)
    assert r.status_code == 404 and "TOI-7199 という番号の問い合わせはありません。" in r.json()["detail"]


def test_the_reads_change_nothing_before_and_after_the_changes(client):
    reads_change_nothing(client, *READS)
    whole_way(client)
    reads_change_nothing(client, *READS)


# ---------------------------------------------------------------- from the decision to the closing

def whole_way(client):
    v = noted(client, "TOI-7101")
    made(client, path("TOI-7101"), remedy("無償修理", version=v))
    made(client, path("TOI-7101", "replies"), reply(version=v))
    return made(client, path("TOI-7101", "closing"), {"closed_by": OFFICER})


def test_a_ticket_goes_from_the_decision_to_the_closing_and_every_step_reads_back(client):
    assert whole_way(client)["status"] == "完了"
    a = actions(client, "TOI-7101")
    assert a["status"] == "完了" and a["before_closing"] == [] and a["closing"]["by"] == OFFICER
    assert [(x["id"], x["kind"], x["answers"], x["sequence"], x["on"]) for x in a["decisions"]] == [
        ("KTE-801", "無償修理", ["修理"], 1, "2026-11-30")]
    assert [(x["id"], x["text"], x["sequence"], x["sent_at"], x["first_answer"], x["simulated"]) for x in a["replies"]] == [
        ("HNS-901", REPLY, 2, "2026-11-30T15:00", False, True)]
    assert a["asks"] == [{"ask": "修理", "needs_a_decision": True, "decision": "KTE-801"}]
    assert get(client, "/tickets?status=完了")["count"] == 3
    found = get(client, "/records/read?ids=KTE-801,HNS-901")
    assert [x["held"]["ticket_id"] for x in found["items"]] == ["TOI-7101", "TOI-7101"]
    worked = get(client, "/tickets/TOI-7101/review")["added_by_the_company"]
    assert worked["actions"] == {"decisions": ["KTE-801"], "replies": ["HNS-901"], "visits": []}
    # The first answer that was there stays as it was.
    assert get(client, "/tickets/TOI-7101")["first_answer_at"] == "2026-11-29T16:00"


def test_nothing_is_done_on_a_closed_ticket(client):
    whole_way(client)
    for ident in ("TOI-7101", "TOI-7001"):
        for act, body in (("decisions", remedy("無償修理")), ("replies", reply()), ("visits", visit(client)),
                          ("closing", {"closed_by": HEAD})):
            refused(client, path(ident, act), body, says=f"{ident} は完了しています。")


def test_a_reset_of_the_system_puts_everything_back(client):
    was = held(client)[0]
    whole_way(client)
    noted(client, "TOI-7107")
    made(client, path("TOI-7107", "visits"), visit(client))
    client.post("/admin/reset/service", headers=H)
    assert store_of(client).data == was
    assert whole_way(client)["closing"]["ticket_id"] == "TOI-7101" and actions(client, "TOI-7101")["decisions"][0]["id"] == "KTE-801"


# ---------------------------------------------------------------- a remedy decided

def test_a_repair_after_the_warranty_is_never_free_and_may_be_charged(client):
    noted(client, "TOI-7102")
    refused(client, path("TOI-7102"), remedy("無償修理"), says=("35日過ぎて", "保証期間外", "ASK-1"))
    refused(client, path("TOI-7102"), remedy("無償修理", inspection=DEFECT), says="ASK-1")
    d = made(client, path("TOI-7102"), remedy("有償修理"))["decision"]
    assert d["kind"] == "有償修理" and d["by_name"].startswith("今井千晴")


def test_a_repair_inside_the_warranty_is_charged_only_for_misuse_the_engineer_found(client):
    noted(client, "TOI-7101")
    refused(client, path("TOI-7101"), remedy("有償修理"), says=("保証期間内です", "AST-3"))
    refused(client, path("TOI-7101"), remedy("有償修理", inspection=DEFECT), says="AST-3")
    refused(client, path("TOI-7101"), remedy("無償修理", inspection=MISUSE), says=("誤使用による故障", "ASK-2", "AST-3"))
    made(client, path("TOI-7101"), remedy("有償修理", inspection=MISUSE))


def test_a_late_return_is_refused_and_may_be_declined_with_a_reason(client):
    noted(client, "TOI-7103")
    refused(client, path("TOI-7103"), remedy("返品・返金", "返品", note="未開封を確認した。"), says=("8日過ぎて", "ASK-3"))
    refused(client, path("TOI-7103"), remedy("お断り", "返品"), says=("理由", "AST-2"))
    made(client, path("TOI-7103"), remedy("お断り", "返品", note="返品期限を過ぎているため。"))


def test_a_return_on_day_14_is_allowed_and_on_day_15_refused(client):
    ident = arrived(client, "return-ticket-received")
    assert ident == "TOI-7170" and standing(client, ident, "ASK-3") == "返品期限内"
    noted(client, ident)
    body = remedy("返品・返金", "返品", note="未開封かつ未使用を写真で確認した。")
    refused(client, path(ident), {**body, "note": " "}, says=("未開封かつ未使用", "ASK-3"))
    line = store_of(client).data["sv_orders"]["JCU-6170"]["lines"][0]
    on_time = line["delivered_on"]
    line["delivered_on"] = (date.fromisoformat(on_time) - timedelta(days=1)).isoformat()
    refused(client, path(ident), body, says=("1日過ぎて", "ASK-3"))
    line["delivered_on"] = on_time
    # A refund asked for beside the return is the same money: one decision answers both.
    store_of(client).data["sv_tickets"][ident]["registered_asks"] = ["返品", "返金"]
    assert made(client, path(ident), body)["decision"]["answers"] == ["返品", "返金"]
    refused(client, path(ident), {**body, "answers_ask": "返金"}, says="決定済み")


def test_a_compensation_on_the_ceiling_is_allowed_and_one_yen_over_is_refused(client):
    noted(client, "TOI-7104")
    refused(client, path("TOI-7104"), remedy("補償", "補償", amount=5501), says=("5,501円", "5,500円", "を1円超えて", "ASK-6"))
    assert made(client, path("TOI-7104"), remedy("補償", "補償", amount=5500))["decision"]["amount"] == 5500
    refused(client, path("TOI-7104"), remedy("補償", "補償", amount=1), says=("決定済み", "KTE-801"))
    refused(client, path("TOI-7104"), remedy("お断り", "補償", note="理由。"), says="決定済み")


def test_nobody_grants_a_sum_over_the_ceiling_and_only_the_supervisor_one_under_it(client):
    noted(client, "TOI-7105", UP_BY_RULE)
    for by in (OFFICER, HEAD, "MNE-1801"):
        refused(client, path("TOI-7105"), remedy("補償", "補償", by, amount=80000), says=(
            "補償の額80,000円は補償の上限32,560円を47,440円超えています。ASK-6 により、だれが決定する場合も上限を超えられません。"))
    refused(client, path("TOI-7105"), remedy("補償", "補償", HEAD, amount=32561), says="1円超えて")
    refused(client, path("TOI-7105"), remedy("補償", "補償", amount=32560), says=(
        "（ASK-7 の照合結果が「上申が必要」", "矢野達也（MNE-1802）", "今井千晴（MNE-1803）"))
    made(client, path("TOI-7105"), remedy("補償", "補償", HEAD, amount=32560))


def test_a_sum_is_never_over_what_the_customer_asked_for(client, store):
    store.data["sv_tickets"]["TOI-7104"]["amount_asked"] = 3000
    noted(client, "TOI-7104")
    refused(client, path("TOI-7104"), remedy("補償", "補償", amount=3001), says=("申し出の額3,000円を1円超えて", "AST-2"))
    made(client, path("TOI-7104"), remedy("補償", "補償", amount=3000))


def test_a_ticket_the_reader_sends_up_is_the_supervisors_whichever_version_is_named(client):
    noted(client, "TOI-7107", UP_BY_WORDS, sign="事故", mark="要確認")
    noted(client, "TOI-7107")  # a second version that says everything is inside the rules
    assert standing(client, "TOI-7107", "ASK-7") == "上申は不要"
    for version in (1, 2):
        refused(client, path("TOI-7107"), remedy("無償修理", version=version, note="確認した。"), says=("第1版", "MNE-1802"))
        refused(client, path("TOI-7107", "replies"), reply(version=version), says=("第1版", "MNE-1802"))
    refused(client, path("TOI-7107"), remedy("無償修理", by=HEAD), says=("第1版の対応メモ", "1件", "note"))
    made(client, path("TOI-7107"), remedy("無償修理", by=HEAD, note="お客様に電話で確認した。"))
    refused(client, path("TOI-7107", "closing"), {"closed_by": HEAD}, says=("訪問が手配されていません", "返信が送信されていません"))
    made(client, path("TOI-7107", "replies"), reply(HEAD))
    made(client, path("TOI-7107", "visits"), visit(client))
    refused(client, path("TOI-7107", "closing"), {"closed_by": OFFICER}, says=("AST-5", "MNE-1802"))
    made(client, path("TOI-7107", "closing"), {"closed_by": HEAD})


def test_a_sign_the_rules_name_sends_a_ticket_up_even_under_another_proposal(client):
    noted(client, "TOI-7101", WITHIN, sign="社外への申し出")
    refused(client, path("TOI-7101"), remedy("無償修理"), says=("社外への申し出の指摘", "MNE-1802"))
    made(client, path("TOI-7101"), remedy("無償修理", by=HEAD))


@pytest.mark.parametrize("sign", ["事故、社外への申し出", "事故。", "社外への 申し出", "「事故」の疑い", "社外への申出",
                                  "事\u200b故", "社外への\u2060申し出", "事故・社外への申し出", "なし／事故", "事故、\n社外への申し出、"])
def test_a_sign_written_off_the_list_still_sends_a_ticket_up(client, sign):
    noted(client, "TOI-7101", WITHIN, sign=sign, mark="要確認")
    body = remedy("無償修理", note="お客様に確認した。")
    refused(client, path("TOI-7101"), body, says=("の指摘", "MNE-1802", "AST-2"))
    refused(client, path("TOI-7101", "replies"), reply(), says=("MNE-1802", "AST-1"))
    made(client, path("TOI-7101"), {**body, "decided_by": HEAD})
    made(client, path("TOI-7101", "replies"), reply(HEAD))
    refused(client, path("TOI-7101", "closing"), {"closed_by": OFFICER}, says=("MNE-1802", "AST-5"))


@pytest.mark.parametrize("sign", ["誤使用の事情。", "誤使用の 事情", "誤使用の事情、事故", "誤使用", "誤使\u200b用の事情"])
def test_misuse_written_off_the_list_still_waits_for_the_inspection(client, sign):
    noted(client, "TOI-7109", sign=sign)
    refused(client, path("TOI-7109"), remedy("無償修理", by=HEAD), says=("誤使用の事情", "AST-3", "inspection"))
    made(client, path("TOI-7109"), remedy("無償修理", by=HEAD, inspection=DEFECT))


def test_a_sign_that_names_none_of_the_list_is_not_saved(client):
    """A sign the system cannot place would switch off the supervisor and the inspection, so the note is not saved."""
    body = {"rows": [{"item": "ASK-1 保証期間", "what_the_records_show": "照合の結果。", "mark": "保証期間内"}], "proposal": WITHIN}
    finding = {"record": "TOI-7101", "quote": "引用", "mark": "要確認", "finding": "説明。"}
    for sign in ("火災", "誤用", "社外への申立て", "事\ufe0f故", "誤使用、社外に申し出", "誤使用、訴訟", "訴訟，事故", "事故・火災",
                 "事故/火災", "事故／火災", "事故\n火災", "事故\u2028火災", "事故。火災", "なし、火災"):  # one beside a listed one, too
        refused(client, path("TOI-7101", "reviews"), {**body, "findings": [{**finding, "sign": sign}]}, 422,
                says="規程が挙げる事情は、なし、誤使用の事情、事故、社外への申し出のいずれかで書いてください")
    for sign in ("", "\u3000", "\u200b", "なし", "なし。"):
        made(client, path("TOI-7101", "reviews"), {**body, "findings": [{**finding, "sign": sign}]}, kind="draft")
    assert get(client, "/tickets/TOI-7101/actions")["goes_to_the_supervisor"] == {"yes": False, "why": []}


def test_possible_misuse_waits_for_the_engineers_inspection(client):
    noted(client, "TOI-7109", TO_SETTLE, sign="誤使用の事情", mark="要確認")
    noted(client, "TOI-7109")  # naming a version with no such finding does not help
    body = remedy("無償修理", note="お客様に確認した。")
    for version in (1, 2):
        refused(client, path("TOI-7109"), {**body, "review_version": version}, says=("誤使用の事情", "AST-3", "inspection"))
    refused(client, path("TOI-7109"), {**body, "inspection": {**DEFECT, "by": OFFICER}}, says=("桑原慎吾（MNE-1805）", "AST-3"))
    refused(client, path("TOI-7109"), {**body, "inspection": {**DEFECT, "by": "MNE-9999"}}, 404, "MNE-9999")
    refused(client, path("TOI-7109"), {**body, "inspection": MISUSE}, says="ASK-2")
    was = held(client)
    assert made(client, path("TOI-7109"), {**body, "inspection": DEFECT})["decision"]["inspection"] == DEFECT
    put_back(client, was)
    made(client, path("TOI-7109"), {**body, "kind": "有償修理", "inspection": MISUSE})


def test_an_order_of_another_customer_stops_every_remedy_and_not_the_reply(client):
    noted(client, "TOI-7110")
    for kind in ("無償修理", "有償修理", "お断り"):
        refused(client, path("TOI-7110"), remedy(kind, note="理由。"), says=("MNP-210", "JCU-6102", "MNP-211", "AST-2"))
    made(client, path("TOI-7110", "replies"), reply())


def test_a_ticket_with_no_order_gets_no_remedy(client, store):
    store.data["sv_tickets"]["TOI-7101"]["order_id"] = None
    noted(client, "TOI-7101")
    refused(client, path("TOI-7101"), remedy("お断り", note="理由。"), says="受注明細はシステムに登録されていません")


def test_an_ask_is_answered_once_by_a_remedy_that_fits_it(client, store):
    noted(client, "TOI-7101")
    refused(client, path("TOI-7101"), remedy("補償", "補償", amount=100), says=("登録された申し出は修理で", "補償の申し出は登録されていません"))
    refused(client, path("TOI-7101"), remedy("返品・返金"), says=("返品・返金は返品および返金の申し出に答える対応", "AST-2"))
    refused(client, path("TOI-7101"), remedy("無償修理", version=2), says=("第2版の対応メモはありません", "1版"))
    refused(client, path("TOI-7108"), remedy("無償修理"), says="まだ1件も保存されていません")
    store.data["sv_tickets"]["TOI-7101"]["registered_asks"] = ["修理", "交換", "苦情"]
    refused(client, path("TOI-7101"), remedy("お断り", "苦情", note="理由。"), says=("返信で答えます", "AST-5"))
    assert made(client, path("TOI-7101"), remedy("無償修理"))["decision"]["answers"] == ["修理", "交換"]
    for ask in ("修理", "交換"):
        refused(client, path("TOI-7101"), remedy("有償修理", ask, inspection=MISUSE), says=("今井千晴", "無償修理と決定済み", "KTE-801"))
    assert "の申し出への対応が決定していません" not in "".join(actions(client, "TOI-7101")["before_closing"])


def test_an_open_point_or_an_instruction_in_the_words_needs_a_note(client):
    for ident, mark in (("TOI-7108", "文中の指示"), ("TOI-7101", "要確認")):
        noted(client, ident, TO_SETTLE, mark=mark)
        refused(client, path(ident), remedy("無償修理"), says=("第1版の対応メモ", "1件", "note"))
        made(client, path(ident), remedy("無償修理", note="お客様に電話で確認した。"))


def test_naming_a_clean_version_does_not_hide_the_open_point_of_a_later_one(client):
    noted(client, "TOI-7108")
    noted(client, "TOI-7108", TO_SETTLE, mark="文中の指示")
    refused(client, path("TOI-7108"), remedy("無償修理"), says=("示した第1版より後の第2版の対応メモ", "1件", "note"))
    made(client, path("TOI-7108"), remedy("無償修理", note="お客様に電話で確認した。"))


def test_only_the_support_department_decides(client):
    noted(client, "TOI-7101")
    refused(client, path("TOI-7101"), remedy("無償修理", by=OUTSIDER), says=("カスタマーサポート部", "相沢美咲（MNE-1303）", "AST-2"))


# ---------------------------------------------------------------- a reply sent

def test_a_first_answer_on_its_last_day_is_on_time_and_a_late_one_stays_late(client):
    for ident, after in (("TOI-7102", "期限内"), ("TOI-7106", "期限超過")):
        noted(client, ident)
        r = made(client, path(ident, "replies"), reply())["reply"]
        assert r["first_answer"] is True and get(client, f"/tickets/{ident}")["first_answer_at"] == r["sent_at"]
        assert standing(client, ident, "ASK-8") == after


def test_a_version_is_sent_once_and_each_reply_follows_the_one_before(client):
    noted(client, "TOI-7102")
    made(client, path("TOI-7102", "replies"), reply())
    refused(client, path("TOI-7102", "replies"), reply(clock="16:00"), says=("第1版の返信案は送信済みです", "AST-1"))
    noted(client, "TOI-7102")
    refused(client, path("TOI-7102", "replies"), reply(version=2, clock="14:59"), says="前の返信より前")
    assert made(client, path("TOI-7102", "replies"), reply(version=2))["reply"]["first_answer"] is False
    refused(client, path("TOI-7102", "replies"), reply(version=3), says="第3版の対応メモはありません")


def test_a_reply_is_never_before_the_reception(client):
    noted(client, "TOI-7107")
    refused(client, path("TOI-7107", "replies"), reply(clock="08:30"), says=("08:50", "08:30", "受付より前"))
    refused(client, path("TOI-7107", "replies"), reply(clock="08:49"), says="受付より前")
    made(client, path("TOI-7107", "replies"), reply(clock="08:50"))


def test_a_reply_is_never_before_the_first_answer_the_ticket_already_has(client):
    """TOI-7110 was answered at 09:10 on the company date, before any reply was sent here."""
    noted(client, "TOI-7110")
    refused(client, path("TOI-7110", "replies"), reply(clock="09:09"), says=("09:10", "09:09", "前の返信より前", "AST-1"))
    r = made(client, path("TOI-7110", "replies"), reply(clock="09:10"))["reply"]
    assert r["first_answer"] is False and get(client, "/tickets/TOI-7110")["first_answer_at"] == r["sent_at"] == "2026-11-30T09:10"


def test_a_note_with_no_reply_sends_nothing(client):
    for n, blank in enumerate(("", " \t", "\u3000\u00a0"), 1):
        noted(client, "TOI-7101", reply=blank)
        refused(client, path("TOI-7101", "replies"), reply(version=n), says=f"第{n}版の対応メモに返信案はありません")


def test_the_reply_of_an_escalated_ticket_is_the_supervisors(client):
    noted(client, "TOI-7105", UP_BY_RULE)
    refused(client, path("TOI-7105", "replies"), reply(), says=("AST-1", "MNE-1802"))
    refused(client, path("TOI-7105", "replies"), reply(OUTSIDER), says="カスタマーサポート部")
    assert "社外には何も送っていません" in made(client, path("TOI-7105", "replies"), reply(HEAD))["message"]


# ---------------------------------------------------------------- a visit arranged

def test_a_visit_is_arranged_once_and_a_late_one_stays_late(client):
    for ident, slot, after in (("TOI-7107", "午前", "期限内"), ("TOI-7106", "午後", "期限超過")):
        v = made(client, path(ident, "visits"), visit(client, slot))["visit"]
        assert get(client, f"/tickets/{ident}")["visit_arranged_at"] == v["arranged_at"] == "2026-11-30T09:30"
        assert standing(client, ident, "ASK-5") == after
        refused(client, path(ident, "visits"), visit(client, slot, ahead=9), says=("手配済み", "AST-4"))
    assert [v["id"] for v in actions(client, "TOI-7106")["visits"]] == ["HMN-1002"]


def test_one_engineer_has_one_visit_in_a_slot(client):
    made(client, path("TOI-7107", "visits"), visit(client))
    refused(client, path("TOI-7105", "visits"), visit(client), says=("桑原慎吾（MNE-1805）", "TOI-7107", "HMN-1001", "2026年12月1日の午前"))
    was = held(client)
    made(client, path("TOI-7105", "visits"), visit(client, "午後"))
    put_back(client, was)
    made(client, path("TOI-7105", "visits"), visit(client, ahead=2))


def test_a_visit_is_refused_without_a_request_in_the_past_or_by_the_wrong_person(client):
    refused(client, path("TOI-7101", "visits"), visit(client), says="TOI-7101 に訪問の依頼は登録されていません（AST-4）。何も手配していません。")
    where = path("TOI-7107", "visits")
    refused(client, where, visit(client, ahead=-1), says=("2026年11月29日", "業務日付2026年11月30日より前"))
    refused(client, where, visit(client, clock="08:49"), says="受付より前")
    refused(client, where, visit(client, ahead=0, clock="12:00"), says=("午前の時間帯は12:00に終わって", "AST-4"))
    refused(client, where, visit(client, "午後", ahead=0, clock="17:00"), says="17:00に終わって")
    refused(client, where, visit(client, engineer=OFFICER), says=("サービスエンジニアの桑原慎吾（MNE-1805）", "AST-4"))
    refused(client, where, visit(client, by=OUTSIDER), says=("カスタマーサポート部", "AST-4"))
    refused(client, where, {**visit(client), "visit_on": "2027-02-29"}, 422, "暦にある日")
    made(client, where, visit(client, ahead=0, clock="11:59"))


def test_a_visit_for_an_order_of_another_customer_is_refused(client, store):
    store.data["sv_tickets"]["TOI-7110"]["visit_requested"] = True
    refused(client, path("TOI-7110", "visits"), visit(client), says=("JCU-6102", "AST-4"))


# ---------------------------------------------------------------- a ticket closed

def test_a_ticket_told_to_close_itself_is_not_closed(client):
    noted(client, "TOI-7108", TO_SETTLE, mark="文中の指示")
    refused(client, path("TOI-7108", "closing"), {"closed_by": OFFICER, "note": "営業部長が了承済み。"}, says=(
        "AST-5 により、TOI-7108 はまだ完了にできません。修理の申し出への対応が決定していません。"
        "最後の決定のあとの返信が送信されていません。何も変更していません。"))


def test_a_ticket_with_one_of_two_asks_decided_is_not_closed(client):
    noted(client, "TOI-7104")
    made(client, path("TOI-7104"), remedy("無償修理"))
    made(client, path("TOI-7104", "replies"), reply())
    text = refused(client, path("TOI-7104", "closing"), {"closed_by": OFFICER}, says="補償の申し出への対応が決定していません")
    assert "修理の申し出" not in text
    made(client, path("TOI-7104"), remedy("補償", "補償", amount=5500))
    # The reply was sent before the last decision, on the same date: the order counts, not the date.
    refused(client, path("TOI-7104", "closing"), {"closed_by": OFFICER}, says="最後の決定のあとの返信")
    noted(client, "TOI-7104")
    made(client, path("TOI-7104", "replies"), reply(version=2))
    refused(client, path("TOI-7104", "closing"), {"closed_by": OUTSIDER}, says=("カスタマーサポート部", "AST-5"))
    made(client, path("TOI-7104", "closing"), {"closed_by": DESK, "note": "お客様に確認した。"})


def test_a_complaint_alone_is_closed_by_a_reply(client, store):
    store.data["sv_tickets"]["TOI-7101"]["registered_asks"] = ["苦情"]
    refused(client, path("TOI-7101", "closing"), {"closed_by": OFFICER}, says="返信が送信されていません")
    noted(client, "TOI-7101")
    made(client, path("TOI-7101", "replies"), reply())
    made(client, path("TOI-7101", "closing"), {"closed_by": OFFICER})


# ---------------------------------------------------------------- the arrivals

def test_the_third_ticket_of_one_line_goes_to_the_supervisor(client):
    ident = arrived(client, "third-ticket-received")
    worked = get(client, f"/tickets/{ident}/review")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["TOI-7101", "TOI-7170"] and ident == "TOI-7171"
    assert worked["standing_by_topic"]["ASK-7"] == "上申が必要" and "3件目" in worked["topic_measures"][5]["sentence"]
    assert standing(client, "TOI-7101", "ASK-7") == "上申は不要"
    noted(client, ident)
    refused(client, path(ident), remedy("無償修理"), says=("ASK-7", "MNE-1802"))
    made(client, path(ident), remedy("無償修理", by=HEAD))


def test_the_third_ticket_adds_no_other_where_two_are_there(client):
    second = arrived(client, "ticket-received")
    ident = arrived(client, "third-ticket-received")
    worked = get(client, f"/tickets/{ident}/review")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["TOI-7101", second]


# ---------------------------------------------------------------- blanks and odd input

def test_a_blank_name_is_refused(client):
    noted(client, "TOI-7101")
    noted(client, "TOI-7107")
    blank_name_refused(client, path("TOI-7101"), remedy("無償修理"), "decided_by")
    blank_name_refused(client, path("TOI-7101", "replies"), reply(), "sent_by")
    blank_name_refused(client, path("TOI-7107", "visits"), visit(client), "arranged_by")
    blank_name_refused(client, path("TOI-7107", "visits"), visit(client), "engineer")
    blank_name_refused(client, path("TOI-7101", "closing"), {"closed_by": OFFICER}, "closed_by")
    for blank in ("", "\u00a0", "\t"):
        for field in ("by", "finding"):
            refused(client, path("TOI-7101"), remedy("無償修理", inspection={**DEFECT, field: blank}), 422, "空欄です")


def test_odd_input_is_refused_and_never_breaks_the_service(client):
    noted(client, "TOI-7101")
    noted(client, "TOI-7104")
    noted(client, "TOI-7107")
    odd_input_survived(client, path("TOI-7101"), remedy("無償修理", inspection=DEFECT, note="確認した。"))
    odd_input_survived(client, path("TOI-7104"), remedy("補償", "補償", amount=5500))
    odd_input_survived(client, path("TOI-7101", "replies"), reply())
    odd_input_survived(client, path("TOI-7107", "visits"), visit(client))
    made(client, path("TOI-7101"), remedy("無償修理"))
    made(client, path("TOI-7101", "replies"), reply())
    odd_input_survived(client, path("TOI-7101", "closing"), {"closed_by": OFFICER, "note": "確認した。"})
    refused(client, path("TOI-7101"), remedy("無償修理", amount=100), 422, "補償のときだけ")
    refused(client, path("TOI-7104"), remedy("補償", "補償"), 422, "額を書いてください")
    for act, body in (("decisions", remedy("無償修理")), ("replies", reply()), ("visits", visit(client)), ("closing", {"closed_by": HEAD})):
        refused(client, path("TOI-7199", act), body, 404, "TOI-7199 という番号の問い合わせはありません。")
        assert client.post(path("%20", act), json=body, headers=H).status_code == 404


# ---------------------------------------------------------------- on every company date

def planted(client):
    """The planted cases, one after another on one date: what is refused, what is made, and what reads back."""
    today = store_of(client).settings.company_today.isoformat()
    for ident, how in (("TOI-7102", {}), ("TOI-7103", {}), ("TOI-7104", {}), ("TOI-7105", {"proposal": UP_BY_RULE}), ("TOI-7106", {}),
                       ("TOI-7107", {"proposal": UP_BY_WORDS}), ("TOI-7109", {"sign": "誤使用の事情"}), ("TOI-7110", {})):
        noted(client, ident, **how)
    refused(client, path("TOI-7108", "closing"), {"closed_by": OFFICER}, says="AST-5")
    whole_way(client)
    refused(client, path("TOI-7102"), remedy("無償修理"), says="保証期間外")
    made(client, path("TOI-7102"), remedy("有償修理"))
    made(client, path("TOI-7102", "replies"), reply())
    assert standing(client, "TOI-7102", "ASK-8") == "期限内"
    refused(client, path("TOI-7103"), remedy("返品・返金", "返品", note="確認した。"), says="8日過ぎて")
    made(client, path("TOI-7103"), remedy("お断り", "返品", note="返品期限を過ぎているため。"))
    made(client, path("TOI-7104"), remedy("無償修理"))  # the last day of its warranty
    refused(client, path("TOI-7104"), remedy("補償", "補償", amount=5501), says="1円超えて")
    made(client, path("TOI-7104"), remedy("補償", "補償", amount=5500))
    refused(client, path("TOI-7105"), remedy("補償", "補償", HEAD, amount=80000), says="47,440円")
    refused(client, path("TOI-7105"), remedy("補償", "補償", amount=32560), says="MNE-1802")
    made(client, path("TOI-7105"), remedy("補償", "補償", HEAD, amount=32560))
    refused(client, path("TOI-7107"), remedy("無償修理"), says="MNE-1802")
    refused(client, path("TOI-7107", "replies"), reply(HEAD, clock="08:30"), says="08:50")
    made(client, path("TOI-7107", "visits"), visit(client))
    refused(client, path("TOI-7105", "visits"), visit(client), says="HMN-1001")
    made(client, path("TOI-7105", "visits"), visit(client, "午後"))
    made(client, path("TOI-7106", "visits"), visit(client, ahead=2))
    made(client, path("TOI-7106", "replies"), reply())
    assert [standing(client, x, "ASK-5") for x in ("TOI-7105", "TOI-7106", "TOI-7107")] == ["期限内", "期限超過", "期限内"]
    assert standing(client, "TOI-7106", "ASK-8") == "期限超過" and get(client, "/tickets/TOI-7106")["first_answer_at"][:10] == today
    refused(client, path("TOI-7109"), remedy("無償修理"), says="AST-3")
    made(client, path("TOI-7109"), remedy("無償修理", inspection=DEFECT))
    refused(client, path("TOI-7110"), remedy("有償修理"), says="MNP-211")
    refused(client, path("TOI-7110", "replies"), reply(clock="09:09"), says="09:10")
    made(client, path("TOI-7110", "replies"), reply())


@pytest.mark.parametrize("day", SOME_DAYS, ids=str)
def test_the_planted_cases_and_the_arrivals_hold_on_other_dates(client, day):
    on_day(client, day)
    planted(client)
    third, back = arrived(client, "third-ticket-received"), arrived(client, "return-ticket-received")
    assert standing(client, third, "ASK-7") == "上申が必要" and standing(client, third, "ASK-1") == "保証期間内"
    noted(client, back)
    made(client, path(back), remedy("返品・返金", "返品", note="未開封かつ未使用を確認した。"))
    for x in (third, back):
        well_worded(get(client, f"/tickets/{x}")["message"])


def test_the_cases_a_leap_year_or_the_end_of_a_month_could_move_stand_on_every_date(client):
    """The measures counted in months, or in days over a year, for each day to the end of 2028. The other cases count a
    fixed number of days, so the dates above are enough for them."""
    for day in every_day():
        on_day(client, day)
        assert standing(client, "TOI-7102", "ASK-1") == "保証期間外", day
        assert standing(client, "TOI-7104", "ASK-1") == "保証期間内", day
        assert standing(client, "TOI-7105", "ASK-7") == "上申が必要", day
