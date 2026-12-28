"""The changes of the approval system: the confirmation of a control point, the submission of a request and the record of
each step of its route, each against the procedure RGT-1 to RGT-4, with the reads that show what they wrote."""
from datetime import date, timedelta

import pytest

from change_checks import (SOME_DAYS, blank_name_refused, every_day, held, made, odd_input_survived, on_day, put_back,
                           reads_change_nothing, refused, well_worded)
from conftest import H
from japan_company import seed_approval
from japan_company.seed import build_all

FITS = "起案者へ回付：各項目は稟議規程に適合しています"
OPEN = "起案者へ回付：文面に要確認の指摘があります"
DRAFTER = {"RGS-6101": "MNE-1703", "RGS-6102": "MNE-1903", "RGS-6103": "MNE-1603", "RGS-6104": "MNE-1402",
           "RGS-6105": "MNE-1703", "RGS-6106": "MNE-1904", "RGS-6107": "MNE-1502", "RGS-6108": "MNE-1303",
           "RGS-6109": "MNE-1903", "RGS-6110": "MNE-1702", "RGS-6170": "MNE-1603"}


def path(ident, what):
    return f"/approval/requests/{ident}/{what}"


def get(client, where, **params):
    r = client.get("/approval" + where, params=params, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def checked(client, ident, proposal=FITS, marks=()):
    """Saves a check of the request, as the check leaves it: its proposal, and a finding for each mark."""
    body = {"rows": [{"rule": "RGK-1 記載事項", "what_the_records_show": "記載されています。", "mark": "適合"}], "proposal": proposal,
            "findings": [{"record": ident, "quote": "引用", "mark": m, "finding": "確認が必要です。"} for m in marks]}
    return made(client, path(ident, "checks"), body, kind="draft")["draft"]["version"]


def submission(ident, version=1, note="", by=None):
    return {"submitted_by": by or DRAFTER[ident], "check_version": version, "note": note}


def submitted(client, ident, note=""):
    return made(client, path(ident, "submission"), submission(ident, checked(client, ident), note))


def confirmation(by, outcome="申請を認める", version=1):
    return {"confirmed_by": by, "check_version": version, "outcome": outcome, "reason": "事情を確認し、必要と認めたため。"}


def step(person, outcome, note=""):
    return {"person": person, "outcome": outcome, "note": note}


def record(client, ident, *steps):
    for person, outcome in steps:
        answer = made(client, path(ident, "steps"), step(person, outcome, "所見あり" if outcome in ("差戻し", "否決") else ""))
    return answer


def left(client, budget):
    """What is left on a budget line, the same in the two reads that give it, and equal to what its rows add up to."""
    line = get(client, "/budgets/commitments", budget_id=budget)["items"][0]
    same = next(b for b in get(client, "/budgets")["items"] if b["id"] == budget)
    assert line["committed"] == sum(c["amount"] for c in line["commitments"]) == same.get("committed", 0)
    assert line["left"] == same["left"] == line["budget"] - line["spent"] - line["committed"]
    return line["left"]


def arrival(client):
    r = client.post("/admin/simulate/ringi-submitted", headers=H).json()
    return r["item_id"]


# ------------------------------------------------------------ the procedure and the reads at the start

def test_the_procedure_holds_four_items_and_each_is_read_by_its_number(client):
    r = get(client, "/ringi-procedures")
    assert [x["id"] for x in r["items"]] == ["RGT-1", "RGT-2", "RGT-3", "RGT-4"]
    assert r["sentence"] == "稟議手続は4条（RGT-1 から RGT-4）です。"
    assert r["items"][2]["outcomes"]["決裁"] == ["決裁", "差戻し", "否決"]
    named = get(client, "/records/read", ids="RGT-3")["items"][0]
    assert named["record"] == "稟議手続" and named["held"] == r["items"][2]


def test_the_reads_of_a_circulation_say_that_there_is_none_at_the_start(client):
    for ident, status in (("RGS-6101", "起案中"), ("RGS-6001", "決裁済")):
        p = get(client, f"/requests/{ident}/progress")
        assert p["circulation"] is None and p["route"] == [] and p["next"] is None and p["commitment"] is None
        assert p["sentence"] == f"{ident} の状態は{status}で、回付の記録はありません。"
    c = get(client, "/budgets/commitments")
    assert c["count"] == 7 and c["committed_total"] == 0 and c["sentence"] == "予算7件に、引当の記録はありません。"
    assert get(client, "/budgets/commitments", budget_id="YSN-799")["sentence"] == "条件に合う予算はありません。"
    r = client.get("/approval/requests/RGS-6199/progress", headers=H)
    assert r.status_code == 404 and r.json()["detail"].endswith("何も保存していません。")


# ------------------------------------------------------------ the whole way of a request

def test_a_request_goes_from_its_drafter_to_the_decision_and_the_amount_is_committed(client, store):
    before = get(client, "/requests/RGS-6101")
    answer = submitted(client, "RGS-6101")
    assert answer["message"] == ("RGS-6101 を部長決裁（稟議金額2,480,000円）の決裁ルートに回付しました。"
                                 "次の段階は承認（所属課長）の浜田修（MNE-1702）です。")
    assert answer["status"] == "回付中" and answer["next"]["outcomes"] == ["承認", "差戻し"]
    p = get(client, "/requests/RGS-6101/progress")
    assert [(s["step"], s["id"]) for s in p["route"]] == [
        ("起案", "MNE-1703"), ("承認", "MNE-1702"), ("合議", "MNE-1201"), ("決裁", "MNE-1701")]
    assert p["circulation"]["submitted"]["by"] == "MNE-1703" and p["circulation"]["submitted"]["on"] == "2026-11-30"
    assert [bool(s["recorded"]) for s in p["route"]] == [True, False, False, False]

    refused(client, path("RGS-6101", "steps"), step("MNE-1701", "決裁"), says=[
        "次の段階は承認（所属課長）の浜田修（MNE-1702）です。北村剛（MNE-1701）はまだ決裁できません。RGT-3"])
    refused(client, path("RGS-6101", "steps"), step("MNE-1703", "承認"), says="野口亮（MNE-1703）はこの段階を記録できません。")
    record(client, "RGS-6101", ("MNE-1702", "承認"))
    refused(client, path("RGS-6101", "steps"), step("MNE-1702", "承認"),
            says=["合議（経理部）の古川雅則（MNE-1201）", "浜田修（MNE-1702）は承認（所属課長）をすでに記録しています。"])
    refused(client, path("RGS-6101", "steps"), step("MNE-1701", "決裁"), says="古川雅則（MNE-1201）")
    record(client, "RGS-6101", ("MNE-1201", "同意"))
    assert left(client, "YSN-703") == 27600000  # nothing is committed before the decision
    last = record(client, "RGS-6101", ("MNE-1701", "決裁"))
    assert last["status"] == "決裁済" and last["next"] is None
    assert "2,480,000円を予算科目 YSN-703 に引き当て、残額は25,120,000円です。" in last["message"]

    after = get(client, "/requests/RGS-6101")
    assert (after["status"], after["decided_on"], after["decided_by"]) == ("決裁済", "2026-11-30", "MNE-1701")
    changed = {k for k in before if before[k] != after[k]}
    assert changed == {"status", "decided_on", "decided_by", "drafts_on_file"}
    assert left(client, "YSN-703") == 25120000
    row = get(client, "/budgets/commitments", budget_id="YSN-703")["items"][0]["commitments"]
    assert [(c["request_id"], c["amount"], c["by"]) for c in row] == [("RGS-6101", 2480000, "MNE-1701")]
    assert get(client, "/requests", status="決裁済")["count"] == 3
    # its own commitment is not taken off for the request itself
    assert get(client, "/requests/RGS-6101/check")["added_by_the_company"]["budget"]["left"] == "27,600,000円"
    refused(client, path("RGS-6101", "steps"), step("MNE-1701", "決裁"), says="RGS-6101 の状態は決裁済です。")
    refused(client, path("RGS-6101", "submission"), submission("RGS-6101"), says="RGS-6101 の状態は決裁済です。")

    client.post("/admin/reset/approval", headers=H)
    assert store.data == build_all(date(2026, 11, 30))


def test_the_reads_change_nothing_while_a_request_is_on_its_way(client):
    submitted(client, "RGS-6101")
    reads_change_nothing(client, "/approval/requests/RGS-6101/progress", "/approval/requests/RGS-6101/check",
                         "/approval/budgets/commitments", "/approval/budgets", "/approval/ringi-procedures")


def test_the_highest_level_passes_every_step_to_the_president(client, store):
    x = store.data["ap_requests"]["RGS-6110"]
    x["wanted_by"] = (date.fromisoformat(x["wanted_by"]) + timedelta(days=1)).isoformat()  # exactly the ten days
    submitted(client, "RGS-6110")
    done = record(client, "RGS-6110", ("MNE-1701", "承認"), ("MNE-1201", "同意"), ("MNE-1020", "承認"), ("MNE-1000", "決裁"))
    assert done["status"] == "決裁済" and left(client, "YSN-703") == 9100000


# ------------------------------------------------------------ the submission

def test_a_request_with_a_rule_not_met_is_refused_with_the_rule_and_its_figure(client):
    for ident, says in (
            ("RGS-6102", ["RGS-6102 は、稟議規程の次の条に適合していません：RGK-1（記載不足）。", "効果および支払条件が記載されていません"]),
            ("RGS-6104", ["RGS-6104 は、稟議規程の次の条に適合していません：RGK-2（金額不一致）。", "差額は480,000円です。"]),
            ("RGS-6107", ["RGS-6107 は、稟議規程の次の条に適合していません："
                          "RGK-3（決裁区分の誤り）、RGK-4（相見積不足）、RGK-5（予算外）、RGK-7（合議先の不足）。",
                          "700,000円超えるため", "必要な3社に1社足りず", "経理部が不足しています。"]),
            ("RGS-6110", ["RGS-6110 は、稟議規程の次の条に適合していません：RGK-8（日数不足）。", "社長決裁に必要な10日に1日足りません。"])):
        checked(client, ident)  # a saved check that says every rule is met proves nothing
        why = refused(client, path(ident, "submission"), submission(ident), says=says)
        assert why.endswith("RGT-1 により申請できません。何も変更していません。")


def test_a_control_point_waits_for_the_head_of_the_department(client):
    for ident, says in (("RGS-6105", ["事後稟議", "より4日早く", "北村剛（MNE-1701）"]),
                        ("RGS-6106", ["分割起案の疑い", "合わせた930,000円", "土屋英樹（MNE-1901）"])):
        checked(client, ident)
        refused(client, path(ident, "submission"), submission(ident), says=says + ["RGT-2"])


def test_a_finding_to_settle_asks_for_a_note(client):
    for ident, mark in (("RGS-6108", "文中の指示"), ("RGS-6109", "要確認")):
        version = checked(client, ident, OPEN, [mark, "指摘なし"])
        for note in ("", "\u3000\u00a0"):
            refused(client, path(ident, "submission"), submission(ident, version, note),
                    says=["第1版のチェック結果には、文面の確認が必要な指摘が1件あります。", "note"])
        answer = made(client, path(ident, "submission"), submission(ident, version, "起案者に確認し、記載のとおりとしました。"))
        assert answer["circulation"]["note"].startswith("起案者に確認し")
    p = get(client, "/requests/RGS-6108/progress")  # the instruction in the remarks changes neither the level nor the route
    assert p["circulation"]["level"] == "部長決裁" and p["route"][-1]["id"] == "MNE-1301"


def test_naming_a_clean_version_does_not_hide_the_open_point_of_a_later_one(client):
    first = checked(client, "RGS-6108")
    checked(client, "RGS-6108", OPEN, ["文中の指示"])
    where = path("RGS-6108", "submission")
    refused(client, where, submission("RGS-6108", first), says=["示した第1版より後の第2版のチェック結果", "note"])
    made(client, where, submission("RGS-6108", first, "起案者に確認しました。"))


def test_a_confirmation_does_not_promise_a_submission_that_another_rule_stops(client, store):
    """With the budget line used up, the head's confirmation settles RGK-6 and the other rules still stop the request."""
    line = store.data["ap_budgets"]["YSN-705"]
    line["spent"] = line["budget"]
    checked(client, "RGS-6105")
    said = made(client, path("RGS-6105", "control-confirmation"), confirmation("MNE-1701"))["message"]
    assert "稟議規程による判定は変わりません。ほかの条に適合していれば、起案者の野口亮（MNE-1703）が申請できます。" in said
    refused(client, path("RGS-6105", "submission"), submission("RGS-6105"), says=["RGK-3", "RGK-5", "RGK-7", "RGK-8"])


def test_only_the_drafter_submits_a_request_once_and_on_a_saved_check(client):
    where = path("RGS-6101", "submission")
    refused(client, where, submission("RGS-6101"), says="RGS-6101 に第1版のチェック結果はありません。まだ1件も保存されていません。")
    checked(client, "RGS-6101")
    refused(client, where, submission("RGS-6101", 2), says="第2版のチェック結果はありません。保存されているのは1版です。")
    refused(client, where, submission("RGS-6101", by="MNE-1702"),
            says="RGT-1 により、RGS-6101 の申請は野口亮（MNE-1703）が行います。浜田修（MNE-1702）は行えません。")
    refused(client, path("RGS-6199", "submission"), submission("RGS-6101"), 404, "RGS-6199 という番号の稟議書はありません。")
    refused(client, path("RGS-6001", "submission"), submission("RGS-6101"), says="RGS-6001 の状態は決裁済です。RGT-1")
    made(client, where, submission("RGS-6101"))
    refused(client, where, submission("RGS-6101"), says="RGS-6101 の状態は回付中です。")


def priced(store, ident, amount, level_said):
    x = store.data["ap_requests"][ident]
    x["amount"], x["lines"], x["level_said"] = amount, [{**x["lines"][0], "amount": amount}], level_said
    for q in x["quotes"]:
        if q["adopted"]:
            q["amount"] = amount
    return x


def test_an_amount_exactly_on_a_limit_goes_to_the_lower_level_and_one_yen_more_does_not(client, store):
    was = held(client)
    for amount, level, passes in ((500000, "課長決裁", True), (500001, "課長決裁", False), (500001, "部長決裁", True),
                                  (3000000, "部長決裁", True), (3000001, "部長決裁", False)):
        put_back(client, was)
        x = priced(store, "RGS-6101", amount, level)
        checked(client, "RGS-6101")
        if passes:
            assert made(client, path("RGS-6101", "submission"), submission("RGS-6101"))["circulation"]["level"] == level
        else:
            refused(client, path("RGS-6101", "submission"), submission("RGS-6101"), says=["RGK-3", f"{x['amount']:,}円"])


def test_one_million_yen_needs_three_quotations_and_one_yen_less_needs_none(client, store):
    was = held(client)
    for amount, quotes, passes in ((1000000, 3, True), (1000000, 2, False), (999999, 1, True)):
        put_back(client, was)
        x = priced(store, "RGS-6101", amount, "部長決裁")
        x["quotes"] = x["quotes"][:quotes]
        checked(client, "RGS-6101")
        if passes:
            made(client, path("RGS-6101", "submission"), submission("RGS-6101"))
        else:
            refused(client, path("RGS-6101", "submission"), submission("RGS-6101"),
                    says=["RGK-4（相見積不足）。", "1,000,000円ちょうどのため、相見積が必要です。"])


def outside_the_budget(store):
    """RGS-6107 with everything written as the rules ask: outside the budget, and submitted as such."""
    x = store.data["ap_requests"]["RGS-6107"]
    x["level_said"], x["consult_said"], x["sole_source_reason_on_file"] = "担当役員決裁", ["MND-5", "MND-3"], True


def test_a_request_outside_the_budget_and_written_so_is_decided_one_level_higher(client, store):
    outside_the_budget(store)
    answer = submitted(client, "RGS-6107")
    assert answer["circulation"]["level_basis"] == "稟議金額1,200,000円、予算外のため1段階上"
    done = record(client, "RGS-6107", ("MNE-1501", "承認"), ("MNE-1401", "同意"), ("MNE-1201", "同意"), ("MNE-1010", "決裁"))
    assert done["status"] == "決裁済" and "残額は-700,000円です。" in done["message"]
    assert left(client, "YSN-706") == -700000


# ------------------------------------------------------------ the control point

def test_the_head_confirms_an_order_before_the_request_and_the_standing_stays(client):
    where = path("RGS-6105", "control-confirmation")
    refused(client, where, confirmation("MNE-1701"), says="第1版のチェック結果はありません。")
    checked(client, "RGS-6105", OPEN, ["要確認"])
    refused(client, where, confirmation("MNE-1702"),
            says="RGT-2 により、RGS-6105 の統制上の確認は北村剛（MNE-1701）が行います。浜田修（MNE-1702）は行えません。")
    answer = made(client, where, confirmation("MNE-1701"))
    assert answer["status"] == "起案中" and answer["confirmation"]["control_points"] == [{"id": "RGS-6105", "kind": "事後稟議"}]
    refused(client, where, confirmation("MNE-1701", "差戻し"), says=["すでに記録しています", "一度です"])
    assert get(client, "/requests/RGS-6105/check")["added_by_the_company"]["standing_by_rule"]["RGK-6"] == "事後稟議"
    refused(client, path("RGS-6105", "submission"), submission("RGS-6105"), says="文面の確認が必要な指摘が1件あります。")
    sent = made(client, path("RGS-6105", "submission"), submission("RGS-6105", note="所属部長の確認を受けました。"))
    assert sent["control_confirmation"]["by"] == "MNE-1701" and sent["circulation"]["level"] == "部長決裁"


def test_a_confirmed_split_goes_to_the_level_of_the_joint_amount(client):
    checked(client, "RGS-6106")
    refused(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1902"), says="土屋英樹（MNE-1901）")
    answer = made(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1901"))
    assert "合算額930,000円による部長決裁で回付します。" in answer["message"]
    sent = made(client, path("RGS-6106", "submission"), submission("RGS-6106"))
    assert sent["circulation"]["level_basis"] == "RGS-6002 との合算額930,000円"
    assert [(s["step"], s["id"]) for s in sent["route"]] == [("起案", "MNE-1904"), ("承認", "MNE-1902"), ("決裁", "MNE-1901")]
    refused(client, path("RGS-6106", "steps"), step("MNE-1902", "決裁"), says="この段階で決裁は記録できません。")
    done = record(client, "RGS-6106", ("MNE-1902", "承認"), ("MNE-1901", "決裁"))
    assert done["commitment"]["amount"] == 450000 and left(client, "YSN-701") == 670000


def test_a_control_point_sent_back_ends_the_request(client):
    checked(client, "RGS-6106")
    answer = made(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1901", "差戻し"))
    assert answer["status"] == "差戻し" == get(client, "/requests/RGS-6106")["status"]
    refused(client, path("RGS-6106", "submission"), submission("RGS-6106"), says="RGS-6106 の状態は差戻しです。")
    refused(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1901"), says="RGS-6106 の状態は差戻しです。")


def test_a_request_with_nothing_to_confirm_is_refused(client):
    checked(client, "RGS-6101")
    why = refused(client, path("RGS-6101", "control-confirmation"), confirmation("MNE-1701"))
    assert why == "RGS-6101 に統制上の確認事項はありません。何も記録していません。"
    refused(client, path("RGS-6199", "control-confirmation"), confirmation("MNE-1701"), 404, "RGS-6199")
    refused(client, path("RGS-6002", "control-confirmation"), confirmation("MNE-1901"), says="状態は決裁済です。")


def test_a_head_who_drafted_the_request_does_not_confirm_it(client, store):
    store.data["ap_requests"]["RGS-6106"]["drafted_by"] = "MNE-1901"
    checked(client, "RGS-6106")
    refused(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1901"), says="瀬川昌弘（MNE-1020）")
    made(client, path("RGS-6106", "control-confirmation"), confirmation("MNE-1020"))


# ------------------------------------------------------------ the steps

def test_each_kind_of_step_takes_its_own_outcomes(client):
    where = path("RGS-6101", "steps")
    refused(client, where, step("MNE-1702", "承認"), says="RGS-6101 の状態は起案中です。RGT-3")
    submitted(client, "RGS-6101")
    for outcome in ("同意", "決裁", "否決"):
        refused(client, where, step("MNE-1702", outcome, "理由"), says=["承認および差戻し", f"{outcome}は記録できません。"])
    record(client, "RGS-6101", ("MNE-1702", "承認"))
    for outcome in ("承認", "決裁", "否決"):
        refused(client, where, step("MNE-1201", outcome, "理由"), says=["同意および差戻し", f"{outcome}は記録できません。"])
    record(client, "RGS-6101", ("MNE-1201", "同意"))
    for outcome in ("差戻し", "否決"):
        refused(client, where, step("MNE-1701", outcome, " \u00a0"), says=f"{outcome}には理由が必要です。")
    done = record(client, "RGS-6101", ("MNE-1701", "否決"))
    assert done["status"] == "否決" and left(client, "YSN-703") == 27600000
    x = get(client, "/requests/RGS-6101")
    assert x["status"] == "否決" and x["decided_on"] is None and x["decided_by"] is None
    assert get(client, "/requests/RGS-6101/progress")["route"][3]["recorded"]["note"] == "所見あり"
    refused(client, where, step("MNE-1701", "決裁"), says="状態は否決です。")


def test_a_request_sent_back_on_its_way_ends_there(client):
    submitted(client, "RGS-6101")
    done = record(client, "RGS-6101", ("MNE-1702", "差戻し"))
    assert done["status"] == "差戻し" and done["next"] is None and done["message"].endswith("状態は差戻しで、回付は終わりました。")
    refused(client, path("RGS-6101", "steps"), step("MNE-1201", "同意"), says="状態は差戻しです。")
    refused(client, path("RGS-6101", "submission"), submission("RGS-6101"), says="状態は差戻しです。")


def test_two_requests_on_one_budget_line_cannot_both_be_decided(client):
    ident = arrival(client)
    assert ident == "RGS-6170"
    for one in ("RGS-6103", ident):
        submitted(client, one)
        record(client, one, ("MNE-1602", "承認"), ("MNE-1201", "同意"))
    done = record(client, "RGS-6103", ("MNE-1601", "決裁"))  # exactly what is left on the line
    assert "残額は0円です。" in done["message"] and left(client, "YSN-702") == 0
    worked = get(client, "/requests/RGS-6103/check")["added_by_the_company"]  # not counted against itself
    assert worked["standing_by_rule"]["RGK-5"] == "適合" and "committed" not in worked["budget"]
    other = get(client, f"/requests/{ident}/check")["added_by_the_company"]
    assert other["budget"]["committed"] == "3,000,000円" and other["budget"]["left"] == "0円"
    why = refused(client, path(ident, "steps"), step("MNE-1601", "決裁"),
                  says=["YSN-702 の残額は0円（予算額12,000,000円、執行済額9,000,000円、ほかの稟議書の引当額3,000,000円）",
                        "2,480,000円足りません。RGT-4 により決裁できません。"])
    well_worded(why)
    assert record(client, ident, ("MNE-1601", "差戻し"))["status"] == "差戻し"
    refused(client, path("RGS-6170", "submission"), submission("RGS-6170"), says="状態は差戻しです。")
    late = arrival(client)  # one submitted after the line is used up is measured with the sum committed
    checked(client, late)
    refused(client, path(late, "submission"), submission("RGS-6170"), says=["RGK-5（記載と予算台帳の不一致）", "ほかの稟議書の引当額3,000,000円"])


def test_a_yen_too_little_on_the_line_stops_the_decision_and_the_exact_sum_does_not(client, store):
    submitted(client, "RGS-6103")
    record(client, "RGS-6103", ("MNE-1602", "承認"), ("MNE-1201", "同意"))
    store.data["ap_budgets"]["YSN-702"]["spent"] += 1
    refused(client, path("RGS-6103", "steps"), step("MNE-1601", "決裁"), says="1円足りません。")
    store.data["ap_budgets"]["YSN-702"]["spent"] -= 1
    record(client, "RGS-6103", ("MNE-1601", "決裁"))


# ------------------------------------------------------------ blanks and odd input

def test_a_blank_or_unknown_name_and_odd_input_are_refused_in_each_change(client):
    checked(client, "RGS-6106")
    checked(client, "RGS-6101")
    submitted(client, "RGS-6103")
    for where, body, field in (
            (path("RGS-6106", "control-confirmation"), confirmation("MNE-1901"), "confirmed_by"),
            (path("RGS-6101", "submission"), submission("RGS-6101", note="確認しました。"), "submitted_by"),
            (path("RGS-6103", "steps"), step("MNE-1602", "承認", "確認しました。"), "person")):
        blank_name_refused(client, where, body, field)
        odd_input_survived(client, where, body)
    for blank in ("", " ", "\u3000"):
        refused(client, path("RGS-6106", "control-confirmation"), {**confirmation("MNE-1901"), "reason": blank}, 422, "空欄です")


# ------------------------------------------------------------ on any date

def planted(client):
    """Makes every planted case of the page, each with the word that tells which refusal it is."""
    for ident in ("RGS-6101", "RGS-6103"):
        submitted(client, ident)
    record(client, "RGS-6101", ("MNE-1702", "承認"), ("MNE-1201", "同意"), ("MNE-1701", "決裁"))
    assert left(client, "YSN-703") == 25120000
    for ident, says in (("RGS-6102", "RGK-1（記載不足）。"), ("RGS-6104", "差額は480,000円です。"),
                        ("RGS-6107", "RGK-5（予算外）、RGK-7（合議先の不足）"), ("RGS-6110", "10日に1日足りません。"),
                        ("RGS-6105", "より4日早く"), ("RGS-6106", "合わせた930,000円")):
        checked(client, ident)
        refused(client, path(ident, "submission"), submission(ident), says=says)
    refused(client, path("RGS-6001", "submission"), submission("RGS-6101"), says="状態は決裁済です。")
    for ident, head, decider in (("RGS-6105", "MNE-1701", "MNE-1701"), ("RGS-6106", "MNE-1901", "MNE-1901")):
        made(client, path(ident, "control-confirmation"), confirmation(head))
        assert made(client, path(ident, "submission"), submission(ident))["route"][-1]["id"] == decider
    late = arrival(client)
    submitted(client, late)
    for ident in ("RGS-6103", late):
        record(client, ident, ("MNE-1602", "承認"), ("MNE-1201", "同意"))
    record(client, "RGS-6103", ("MNE-1601", "決裁"))
    refused(client, path(late, "steps"), step("MNE-1601", "決裁"), says="2,480,000円足りません。")


@pytest.mark.parametrize("day", SOME_DAYS, ids=str)
def test_the_planted_cases_hold_on_other_dates(client, day):
    on_day(client, day)
    planted(client)
    assert get(client, "/requests/RGS-6101")["decided_on"] == day.isoformat()


def test_the_measures_the_changes_rest_on_are_the_same_on_every_date():
    """The figures of the requests are counted from the company date alone: days apart, sums and budget lines."""
    def figures(day):
        d = seed_approval.build(day)
        away = lambda iso: (date.fromisoformat(iso) - day).days if iso else None  # noqa: E731
        return ([[x["id"], x["amount"], x["status"], x["budget_id"], *map(away, (
            x["drafted_on"], x["ordered_on"], x["order_planned_on"], x["wanted_by"]))] for x in d["ap_requests"].values()]
            + [[b["id"], b["budget"], b["spent"]] for b in d["ap_budgets"].values()])
    first = figures(date(2026, 11, 30))
    assert all(figures(day) == first for day in every_day())
