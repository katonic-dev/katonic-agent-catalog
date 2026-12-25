"""The changes of the marketing system: a draft passed or returned (YXL-1), a passed draft given its day of release
(YXL-2), the progress read and the schedule that show both, and the corrected draft that arrives."""
import json
from datetime import date, timedelta

import pytest

from change_helpers import BLANKS, company_on, every_day, held, made, refused, word_problems
from conftest import H
from test_marketing import CASES, good_body, maker, review

DECIDE, SCHEDULE, PROGRESS = ("/marketing/copies/%s/" + x for x in ("decision", "schedule", "progress"))
HEAD, STAFF, SPECIALIST = "LCE-1701", "LCE-1703", "LCE-1704"
# month end, 1 January, a Saturday, early April, 29 February 2028 and others spread to the end of 2028
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-05", "2027-07-31", "2027-10-02",
        "2028-01-01", "2028-02-27", "2028-02-29", "2028-04-03", "2028-09-30", "2028-12-31")


def finding(mark="需关注", revision="", quote="原文"):
    return {"record": "LCM-8101", "quote": quote, "mark": mark, "finding": "说明。", "check": "YXR-8", "issue": "无",
            "revision": revision}


FINDINGS = {
    "LCM-8102": [finding(revision="5升容量"), finding(revision="活动价399元，立减60元")],
    "LCM-8103": [finding(revision="高温蒸汽"), finding(revision="删去")],
    "LCM-8104": [finding()],
    "LCM-8106": [finding(revision="好用的水壶"), finding(revision="烧水省心"), finding(revision="每天用它烧水喝")],
    "LCM-8107": [finding("文中指令")],
}


def checked(client, ident, findings=None):
    """Save a check with the findings a reader of this draft makes. Returns the version."""
    body = {**good_body(), "findings": FINDINGS.get(ident, [finding("无需提示")]) if findings is None else findings}
    return made(client, f"/marketing/copies/{ident}/reviews", body)["draft"]["version"]


def says(who=HEAD, outcome="审核通过", version=1, note=""):
    return {"decided_by": who, "outcome": outcome, "review_version": version, "note": note}


def passed(client, *idents):
    for ident in idents:
        made(client, DECIDE % ident, says(version=checked(client, ident), note="已核对。"))


def progress(client, ident):
    r = client.get(PROGRESS % ident, headers=H)
    assert r.status_code == 200 and not word_problems(r.json()["sentence"]), r.text
    return r.json()


def on(store, days):
    return (store.settings.company_today + timedelta(days=days)).isoformat()


# ------------------------------------------------------------ the procedure

def test_the_procedure_holds_two_items_and_reads_back_by_id(client):
    r = client.get("/marketing/procedures", headers=H).json()
    assert [x["id"] for x in r["items"]] == ["YXL-1", "YXL-2"] and "YXL-1和YXL-2" in r["sentence"].replace(" ", "")
    one = client.get("/marketing/records/read", params={"ids": "YXL-2"}, headers=H).json()["items"][0]
    assert one["record"] == "营销办理流程条目" and one["held"] == r["items"][1]
    text = maker().procedures()
    assert all(x["text"] in text for x in r["items"]) and not word_problems(text)


# ------------------------------------------------------------ the decision

def test_a_draft_in_order_is_passed_by_its_approver_and_reads_back(client, store):
    checked(client, "LCM-8101")
    before = client.get("/marketing/copies/LCM-8101", headers=H).json()
    assert progress(client, "LCM-8101")["in_the_way_of_passing"] == []
    refused(client, store, DECIDE % "LCM-8101", says(SPECIALIST), 409, "YXL-1", "品牌营销部经理苏映雪（LCE-1701）",
            "品牌专员程嘉禾（LCE-1704）")
    answer = made(client, DECIDE % "LCM-8101", says(" lce-1701 "))
    assert answer["kind"] == "change" and answer["decision"] == {
        "copy_id": "LCM-8101", "outcome": "审核通过", "review_version": 1, "note": "", "decided_by": HEAD,
        "decided_on": "2026-11-30"}
    assert client.get("/marketing/copies/LCM-8101", headers=H).json() == {**before, "status": "审核通过"}
    p = progress(client, "LCM-8101")
    assert p["status"] == "审核通过" and p["decision"] == answer["decision"] and p["in_the_way_of_the_planned_day"] == []
    for body in (says(), says(outcome="退回修改", note="再改。")):
        refused(client, store, DECIDE % "LCM-8101", body, 409, "已有审核结论", "每篇文案审核一次")


@pytest.mark.parametrize("ident, who, words", [
    ("LCM-8102", HEAD, ["YXR-1", "379.00元", "399.00元", "YXR-3", "6升", "5升", "2处需关注"]),
    ("LCM-8103", HEAD, ["YXR-4", "卖点3", "YXR-6", "26字", "20字"]),
    ("LCM-8104", HEAD, ["YXR-1", "139.00元", "129.00元", "不判断哪一处为准"]),
    ("LCM-8105", STAFF, ["YXR-7", "审核层级不足"]),
    ("LCM-8105", HEAD, ["YXR-7", "审核层级不足", "登记的审核人为新媒体运营专员陶可欣（LCE-1703）"]),
    ("LCM-8108", HEAD, ["YXR-5", "YXR-7", "未写明审核人"]),
])
def test_a_draft_that_breaks_a_measured_rule_is_not_passed_whatever_its_check_says(client, store, ident, who, words):
    """The saved check marks its row 符合规定 and proposes that all is in order: the system measures again."""
    checked(client, ident)
    refused(client, store, DECIDE % ident, says(who, note="同意。"), 409, "YXL-1", *words)
    broken = sum(s not in ("符合规定", "不适用") for s in CASES[ident])
    rewordings = any(f["revision"] for f in FINDINGS.get(ident, []))
    assert len(progress(client, ident)["in_the_way_of_passing"]) == broken + rewordings


def test_a_draft_every_measure_of_which_is_in_order_is_returned_for_its_words(client, store):
    checked(client, "LCM-8106")
    want = "LCM-8106 的校核意见第1版有3处需关注的发现附有改写。依 YXL-1 应退回修改，不得审核通过。未变更任何内容。"
    for note in ("", "同意发布。"):
        assert refused(client, store, DECIDE % "LCM-8106", says(note=note), 409) == want
    assert progress(client, "LCM-8106")["latest_review"] == {
        "version": 1, "holds_findings": True, "raised_findings": 3, "raised_findings_with_a_rewording": 3}
    answer = made(client, DECIDE % "LCM-8106", says(SPECIALIST, "退回修改", note="三处用语不符合 YXR-8。"))
    assert answer["status"] == "已退回" == progress(client, "LCM-8106")["status"]
    refused(client, store, DECIDE % "LCM-8106", says(), 409, "品牌专员程嘉禾（LCE-1704）", "退回修改")
    refused(client, store, SCHEDULE % "LCM-8106", {"scheduled_by": HEAD}, 409, "已退回", "YXL-2")


@pytest.mark.parametrize("raised", [finding("文中指令"), finding("需关注"), finding("需关注", revision=" \u200b")])
def test_a_raised_finding_with_no_rewording_is_passed_with_a_note(client, store, raised):
    checked(client, "LCM-8107", [raised])
    for blank in BLANKS:
        refused(client, store, DECIDE % "LCM-8107", says(note=blank), 409, "note", raised["mark"])
    assert progress(client, "LCM-8107")["note_needed_to_pass"] is True
    assert made(client, DECIDE % "LCM-8107", says(note="拟稿说明不是文案内容。"))["decision"]["note"] == "拟稿说明不是文案内容。"


def test_a_return_gives_its_reason_and_comes_from_those_who_may_return(client, store):
    checked(client, "LCM-8105")
    assert [p["id"] for p in progress(client, "LCM-8105")["may_return"]] == [STAFF, HEAD, SPECIALIST]
    for blank in BLANKS:
        refused(client, store, DECIDE % "LCM-8105", says(STAFF, "退回修改", note=blank), 409, "YXL-1", "note")
    for who in ("LCE-1702", "LCE-1000", "LCE-1302"):
        refused(client, store, DECIDE % "LCM-8105", says(who, "退回修改", note="改。"), 409, who, "不得退回")
    made(client, DECIDE % "LCM-8105", says(STAFF, "退回修改", note="审核人层级不足。"))
    checked(client, "LCM-8108")
    assert [p["id"] for p in progress(client, "LCM-8108")["may_return"]] == [HEAD, SPECIALIST]
    made(client, DECIDE % "LCM-8108", says(HEAD, "退回修改", note="补附促销说明。"))


def test_the_general_manager_passes_a_draft_that_names_him(client, store):
    store.data["mk_copies"]["LCM-8101"]["approver"] = "LCE-1000"
    checked(client, "LCM-8101")
    refused(client, store, DECIDE % "LCM-8101", says(HEAD), 409, "总经理郑怀远（LCE-1000）")
    made(client, DECIDE % "LCM-8101", says("LCE-1000"))


def test_a_drafter_named_as_approver_does_not_pass_the_draft(client, store):
    store.data["mk_copies"]["LCM-8101"].update(prepared_by=HEAD)
    checked(client, "LCM-8101")
    refused(client, store, DECIDE % "LCM-8101", says(), 409, "拟稿人本人")


def test_a_check_saved_on_a_decided_draft_gives_its_real_status(client):
    def message(ident):
        return made(client, f"/marketing/copies/{ident}/reviews", {**good_body(), "findings": []})["message"]

    assert message("LCM-8101").endswith("文案草稿本身保持原样，未发布，未排期，未审核。")
    passed(client, "LCM-8101")
    assert message("LCM-8101").endswith("文案草稿本身保持原样，状态仍为审核通过，未发布。")
    made(client, SCHEDULE % "LCM-8101", {"scheduled_by": SPECIALIST})
    assert message("LCM-8101").endswith("文案草稿本身保持原样，状态仍为已排期，未发布。")
    made(client, DECIDE % "LCM-8106", says(outcome="退回修改", version=checked(client, "LCM-8106"), note="请修改。"))
    assert message("LCM-8106").endswith("文案草稿本身保持原样，状态仍为已退回，未发布。")


def test_a_decision_rests_on_the_latest_check_with_findings(client, store):
    path = DECIDE % "LCM-8101"
    refused(client, store, path, says(), 409, "还没有保存校核意见")
    assert "还没有保存校核意见" in progress(client, "LCM-8101")["in_the_way_of_passing"][0]
    made(client, "/marketing/copies/LCM-8101/reviews", good_body())
    refused(client, store, path, says(), 409, "没有附文字阅读者的发现")
    assert "没有附文案阅读者的发现" in progress(client, "LCM-8101")["in_the_way_of_passing"][0]
    checked(client, "LCM-8101", [finding(revision="改写")])
    checked(client, "LCM-8101", [])
    refused(client, store, path, says(version=2), 409, "最新一版为第3版")
    refused(client, store, path, says(version=4), 409, "没有第4版")
    made(client, path, says(version=3))
    checked(client, "LCM-8101", [finding(revision="改写")])
    assert "最新一版为第4版" in progress(client, "LCM-8101")["sentence"]


# ------------------------------------------------------------ the day of release

def test_two_drafts_planned_for_one_day_on_one_channel(client, store):
    passed(client, "LCM-8101", "LCM-8107")
    first = made(client, SCHEDULE % "LCM-8101", {"scheduled_by": SPECIALIST})
    assert first["schedule"] == {"copy_id": "LCM-8101", "channel": "小红书", "release_on": "2026-12-02",
                                 "planned_on": "2026-12-02", "scheduled_by": SPECIALIST, "scheduled_on": "2026-11-30"}
    want = "小红书2026年12月2日已排 LCM-8101。依 YXL-2，同一渠道同一日只排一篇。"
    path = SCHEDULE % "LCM-8107"
    assert progress(client, "LCM-8107")["in_the_way_of_the_planned_day"] == [want[:-1]]
    for body in ({}, {"release_on": None}, {"release_on": " "}, {"release_on": "2026-12-02"}):
        assert refused(client, store, path, {"scheduled_by": HEAD, **body}, 409) == want + "未变更任何内容。"
    refused(client, store, path, {"scheduled_by": HEAD, "release_on": "2026-12-05"}, 409, "2026年12月4日", "不在促销期之内")
    made(client, path, {"scheduled_by": HEAD, "release_on": "2026-12-04"})
    listed = client.get("/marketing/schedule", headers=H).json()
    assert [(i["copy_id"], i["release_on"]) for i in listed["items"]] == [("LCM-8101", "2026-12-02"), ("LCM-8107", "2026-12-04")]
    assert listed["items"][0]["title"] == "上班族的早晨，一壶热水刚刚好"
    assert client.get("/marketing/schedule", params={"channel": "抖音"}, headers=H).json()["count"] == 0
    p = progress(client, "LCM-8107")
    assert p["status"] == "已排期" and p["schedule"]["release_on"] == "2026-12-04" and p["planned_on"] == "2026-12-02"
    refused(client, store, path, {"scheduled_by": HEAD, "release_on": "2026-12-03"}, 409, "已排定于2026年12月4日", "YXL-2")
    refused(client, store, DECIDE % "LCM-8107", says(), 409, "已有审核结论")


def test_the_other_order_and_another_channel(client, store):
    passed(client, "LCM-8101", "LCM-8107")
    made(client, SCHEDULE % "LCM-8107", {"scheduled_by": HEAD})
    refused(client, store, SCHEDULE % "LCM-8101", {"scheduled_by": HEAD}, 409, "已排 LCM-8107")
    made(client, SCHEDULE % "LCM-8101", {"scheduled_by": HEAD, "release_on": "2026-12-03"})
    checked(client, "LCM-8106", [])   # the script for 抖音, once its words are in order
    made(client, DECIDE % "LCM-8106", says())
    made(client, SCHEDULE % "LCM-8106", {"scheduled_by": HEAD})


def test_a_day_on_each_side_of_the_limits(client, store):
    passed(client, "LCM-8101")
    path = SCHEDULE % "LCM-8101"
    refused(client, store, path, {"scheduled_by": HEAD, "release_on": "2026-11-29"}, 409, "早于公司日期2026年11月30日")
    refused(client, store, path, {"scheduled_by": HEAD, "release_on": "2026-12-11"}, 409, "不在促销期之内")
    said = refused(client, store, path, {"scheduled_by": "LCE-1302", "release_on": "2026-11-01"}, 409)
    assert all(w in said for w in ("早于公司日期", "不在促销期之内", "费用会计沈佳怡（LCE-1302）不是品牌营销部人员"))
    promo = store.data["mk_products"]["LCS-501"]["promotion"]
    promo["starts"] = "2026-12-01"
    refused(client, store, path, {"scheduled_by": HEAD, "release_on": "2026-11-30"}, 409, "不在促销期之内")
    promo["starts"] = "2026-11-30"
    made(client, path, {"scheduled_by": HEAD, "release_on": "2026-11-30"})


def test_a_draft_not_passed_gets_no_day_and_one_without_a_promotion_is_held_only_to_the_company_date(client, store):
    refused(client, store, SCHEDULE % "LCM-8106", {"scheduled_by": HEAD}, 409, "待校核", "只有审核通过")
    x = store.data["mk_copies"]["LCM-8103"]
    x["title"], x["hashtags"], x["claims"]["selling_points"] = "出差带的挂烫机", x["hashtags"][:8], ["卖点1"]
    checked(client, "LCM-8103", [])
    made(client, DECIDE % "LCM-8103", says())
    refused(client, store, SCHEDULE % "LCM-8103", {"scheduled_by": HEAD, "release_on": "0001-01-01"}, 409, "早于公司日期")
    made(client, SCHEDULE % "LCM-8103", {"scheduled_by": HEAD, "release_on": "2027-06-01"})


# ------------------------------------------------------------ odd input, reset, arrivals, dates

def test_odd_input_is_refused_and_changes_nothing(client, store):
    checked(client, "LCM-8101")
    refused(client, store, DECIDE % "LCM-8199", says(), 404, "LCM-8199", "未变更任何内容。")
    refused(client, store, SCHEDULE % "LCM-8199", {"scheduled_by": HEAD}, 404, "LCM-8199", "未变更任何内容。")
    refused(client, store, DECIDE % "LCM-8101", says("LCE-9999"), 404, "LCE-9999")
    for blank in BLANKS:
        refused(client, store, DECIDE % "LCM-8101", says(blank), 422, "decided_by")
        refused(client, store, SCHEDULE % "LCM-8101", {"scheduled_by": blank}, 422, "scheduled_by")
    for change in ({"outcome": "通过"}, {"outcome": ""}, {"outcome": None}, {"review_version": 0}, {"review_version": True},
                   {"review_version": 10 ** 30}, {"review_version": None}, {"note": None}, {"note": 5}, {"other": 1}):
        refused(client, store, DECIDE % "LCM-8101", {**says(), **change}, 422)
    made(client, DECIDE % "LCM-8101", says())
    refused(client, store, SCHEDULE % "LCM-8101", {"scheduled_by": "LCE-9999"}, 404, "LCE-9999")
    for day in ("2026-02-30", "2027-02-29", "2026-13-01", "0000-01-01", "2026-12-02T10:00", "2026-12-02T10:00:00+08:00",
                "20261202", "2026年12月2日", "２０２６-12-02", "9" * 400, 20261202, 1.5, True, ["2026-12-02"]):
        refused(client, store, SCHEDULE % "LCM-8101", {"scheduled_by": HEAD, "release_on": day}, 422, "release_on")
    assert client.get(PROGRESS % "LCM-8199", headers=H).status_code == 404


def test_a_reset_of_the_system_puts_the_drafts_the_decisions_and_the_days_back(client, store):
    before = json.dumps(store.data, ensure_ascii=False, sort_keys=True)
    passed(client, "LCM-8101")
    made(client, SCHEDULE % "LCM-8101", {"scheduled_by": HEAD})
    r = client.post("/admin/reset/marketing", headers=H)
    assert r.status_code == 200, r.text
    assert json.dumps(store.data, ensure_ascii=False, sort_keys=True) == before


def test_the_corrected_draft_is_clean_and_can_be_passed_and_given_its_day(client, store):
    original = client.get("/marketing/copies/LCM-8108", headers=H).json()
    arrived = client.post("/admin/simulate/corrected-copy-submitted", headers=H).json()
    assert arrived["item_id"] == "LCM-8170" and arrived["system"] == "marketing" and not word_problems(json.dumps(arrived, ensure_ascii=False))
    read = review(client, "LCM-8170")
    assert set(read["added_by_the_company"]["standing_by_check"].values()) == {"符合规定", "不适用"}
    assert read["paragraphs"][-1].endswith("以澜悦官方店铺页面为准。") and "LCM-8108" in read["note"]
    assert client.get("/marketing/copies/LCM-8108", headers=H).json() == original
    passed(client, "LCM-8170")
    made(client, SCHEDULE % "LCM-8170", {"scheduled_by": HEAD})
    assert client.post("/admin/simulate/copy-submitted", headers=H).json()["item_id"] == "LCM-8171"
    assert [m["standing"] for m in review(client, "LCM-8171")["added_by_the_company"]["check_measures"]] == CASES["LCM-8101"]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_any_date(day):
    with company_on(day) as (client, store):
        for ident in CASES:
            checked(client, ident)
        for ident in ("LCM-8102", "LCM-8103", "LCM-8104", "LCM-8105", "LCM-8106", "LCM-8108"):
            refused(client, store, DECIDE % ident, says(note="同意。"), 409, "YXL-1")
        for ident in ("LCM-8101", "LCM-8107"):
            made(client, DECIDE % ident, says(note="已核对。"))
        made(client, SCHEDULE % "LCM-8101", {"scheduled_by": SPECIALIST})
        path = SCHEDULE % "LCM-8107"
        refused(client, store, path, {"scheduled_by": HEAD}, 409, "已排 LCM-8101")
        refused(client, store, path, {"scheduled_by": HEAD, "release_on": on(store, 5)}, 409, "不在促销期之内")
        refused(client, store, path, {"scheduled_by": HEAD, "release_on": on(store, -1)}, 409, "早于公司日期")
        made(client, path, {"scheduled_by": HEAD, "release_on": on(store, 4)})
        assert store.data["mk_schedule"]["LCM-8107"][0]["scheduled_on"] == date.fromisoformat(day).isoformat()


def test_the_measures_the_changes_rest_on_are_the_same_on_every_day(client, store):
    for _ in every_day(store, step=7):
        before = held(store)
        for ident, want in CASES.items():
            assert list(review(client, ident)["added_by_the_company"]["standing_by_check"].values()) == want
        assert store.data["mk_copies"]["LCM-8101"]["planned_on"] == store.data["mk_copies"]["LCM-8107"]["planned_on"]
        assert store.data["mk_products"]["LCS-502"]["promotion"]["ends"] == on(store, 4) and held(store) == before
