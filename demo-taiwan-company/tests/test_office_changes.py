"""The changes of the office system: a draft is revised, given the right number, signed by its signatory and entered in
the register, and a released contract is entered in the seal register. Every planted case, allowed and refused, each
limit from both sides, the second call, the reads after it, and the cases on dates to the end of 2028."""
import json
from datetime import date, timedelta

import pytest

from change_helpers import BLANKS, company_on, held, made, refused, release_for_seal, word_problems
from conftest import H
from taiwan_company.seed import build_all

HEAD, CLERK, GENERAL = "RNE-1401", "RNE-1402", "RNE-1000"
CLEAN = ("符合規定", "不適用")
DATES = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-31", "2027-02-28", "2027-04-01",
         "2027-04-04", "2027-08-31", "2028-01-01", "2028-02-29", "2028-04-02", "2028-09-30", "2028-12-31")


def path(ident, what):
    return f"/office/documents/{ident}/{what}"


def get(client, address):
    r = client.get(f"/office{address}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standings(client, ident):
    return get(client, f"/documents/{ident}/check")["added_by_the_company"]["standing_by_check"]


def clean(client, ident):
    return all(s in CLEAN for s in standings(client, ident).values())


def save_check(client, ident, *marks):
    """Save a check that says all is well, with a finding for each mark. Returns its version."""
    body = {"rows": [{"check": "WSR-1 必備要素", "what_the_records_show": "齊全。", "mark": "符合規定"}],
            "proposal": "交行政部文書專員：各項校核均符合公文處理規定",
            "findings": [{"record": ident, "quote": "原文", "mark": m, "finding": "說明"} for m in marks]}
    return made(client, path(ident, "checks"), body)["draft"]["version"]


def sign(client, ident, by, note=""):
    return made(client, path(ident, "signing"), {"signed_by": by, "check_version": save_check(client, ident), "note": note})


def revise(client, ident, by=CLERK, **fields):
    return made(client, path(ident, "revisions"), {"revised_by": by, "reason": "按校核稿補正。", **fields})


def assign(client, ident, by):
    return made(client, path(ident, "number"), {"assigned_by": by, "reason": "發文字號不符合規定。"})


def day(client, ahead=0):
    return (date.fromisoformat(client.get("/health").json()["company_date"]) + timedelta(days=ahead)).isoformat()


# ------------------------------------------------------------ the procedures and the reads

def test_the_procedures_are_read_with_the_figure_the_seal_rests_on(client):
    items = get(client, "/document-procedures")["items"]
    assert [p["id"] for p in items] == [f"WSC-{n}" for n in range(1, 6)]
    assert all(set(p) == {"id", "title", "says", "figures"} and not word_problems(p["says"]) for p in items)
    assert items[4]["figures"] == {"most_for_contract_seal": 5000000} and "新臺幣5,000,000元以下（含）" in items[4]["says"]


def test_the_seal_register_starts_with_two_entries_the_legal_system_does_not_hold(client):
    read = get(client, "/contract-seals")
    assert [(s["id"], s["contract_id"], s["seal"]) for s in read["items"]] == [
        ("WSS-601", None, "合約專用章"), ("WSS-602", None, "公司大小章")]
    assert [s["id"] for s in get(client, "/contract-seals?department_id=rnd-3")["items"]] == ["WSS-602"]
    assert get(client, "/contract-seals?department_id=RND-8")["sentence"] == "沒有符合條件的用印登記。"


def test_the_records_of_the_procedures_and_the_seals_are_read_by_id(client):
    read = get(client, "/records/read?ids=WSC-3,WSS-601,WSC-9,WSS-699")
    assert [(i["id"], i["record"]) for i in read["items"]] == [("WSC-3", "公文作業程序條目"), ("WSS-601", "用印登記")]
    assert read["not_held"] == ["WSC-9", "WSS-699"]


def test_the_progress_of_an_untouched_draft_is_empty_and_the_reads_write_nothing(client, store):
    before = held(store)
    read = get(client, "/documents/WSD-4101/progress")
    assert (read["status"], read["checks_on_file"], read["checks_that_count"]) == ("待校核", 0, [])
    assert read["revisions"] == read["number_changes"] == [] and read["signing"] is None and read["registration"] is None
    assert read["sentence"] == "WSD-4101 的狀態為待校核，已修改0次，已改編字號0次，尚未決行，尚未登入發文登記。"
    get(client, "/contract-seals"), get(client, "/document-procedures"), get(client, "/documents/WSD-4101/check")
    assert held(store) == before
    r = client.get("/office/documents/WSD-4199/progress", headers=H)
    assert r.status_code == 404 and "WSD-4199" in r.json()["detail"]


# ------------------------------------------------------------ sign_document

def test_a_clean_notice_is_signed_by_its_signatory_and_the_day_of_signing_becomes_its_date(client):
    answer = sign(client, "WSD-4101", GENERAL)
    assert "發文日期為決行之日115年11月30日，草稿原載115年11月29日。" in answer["message"] and "未送達受文者" in answer["message"]
    read = get(client, "/documents/WSD-4101")
    assert (read["status"], read["dated"]) == ("已決行", "2026-11-30") and clean(client, "WSD-4101")
    worked = get(client, "/documents/WSD-4101/check")["added_by_the_company"]["check_measures"]
    assert worked[6]["facts"]["days"] == 11
    assert get(client, "/documents/WSD-4101/progress")["signing"] == {
        "signed_by": GENERAL, "signed_on": "2026-11-30", "check_version": 1, "note": "", "earlier_dated": "2026-11-29"}


def test_only_the_signatory_signs_and_only_once(client, store):
    version = save_check(client, "WSD-4101")
    detail = refused(client, store, path("WSD-4101", "signing"), {"signed_by": HEAD, "check_version": version}, 409)
    assert detail == ("WSD-4101 所載的決行人為總經理黃柏翰（RNE-1000）。依 WSC-3 由決行人本人決行，行政部經理鄭文彥（RNE-1401）"
                      "不得代為決行。未決行，未變更任何內容。")
    body = {"signed_by": GENERAL, "check_version": version}
    made(client, path("WSD-4101", "signing"), body)
    refused(client, store, path("WSD-4101", "signing"), body, 409, "狀態為已決行", "總經理黃柏翰（RNE-1000）決行", "WSC-3")


def test_a_notice_that_is_right_as_it_stands_is_one_day_short_on_the_day_of_signing(client, store):
    """WSD-4104: exactly 7 days as drafted, 6 on the day of signing. With the deadline a day later it is exactly 7."""
    assert clean(client, "WSD-4104")
    body = {"signed_by": GENERAL, "check_version": save_check(client, "WSD-4104")}
    assert refused(client, store, path("WSD-4104", "signing"), body, 409) == (
        "WSD-4104 於115年11月30日決行時，距辦理期限115年12月6日為6日，少於 WSR-7 的下限7日。請先修改辦理期限及說明。"
        "未決行，未變更任何內容。")
    paragraphs = get(client, "/documents/WSD-4104")["paragraphs"]
    revise(client, "WSD-4104", deadline="2026-12-07",
           paragraphs=[p.replace("115年12月6日", "115年12月7日") for p in paragraphs])
    refused(client, store, path("WSD-4104", "signing"), body, 409, "第1版校核意見儲存於修改之前", "WSC-1", "未決行")
    sign(client, "WSD-4104", GENERAL)
    assert "恰為下限7日" in get(client, "/documents/WSD-4104/check")["added_by_the_company"]["check_measures"][6]["sentence"]


def test_a_deadline_that_has_passed_is_said_as_such(client, store):
    paragraphs = get(client, "/documents/WSD-4101")["paragraphs"]
    revise(client, "WSD-4101", dated="2026-11-10", deadline="2026-11-20", paragraphs=paragraphs + ["五、期限已改寫。"])
    refused(client, store, path("WSD-4101", "signing"), {"signed_by": GENERAL, "check_version": save_check(client, "WSD-4101")},
            409, "已逾辦理期限115年11月20日10日，不符合 WSR-7 的下限7日")


@pytest.mark.parametrize("ident, by, says", [
    ("WSD-4102", "RNE-1101", ("WSR-1", "決行人和承辦人", "WSR-6")), ("WSD-4103", "RNE-1301", ("WSR-4", "WSR-5")),
    ("WSD-4105", "RNE-1501", ("WSR-7", "系統不判斷哪一處為準")), ("WSD-4106", "RNE-1001", ("重號", "WSF-307", "WSC-2")),
    ("WSD-4107", "RNE-1202", ("WSR-6", "決行層級不足"))])
def test_a_document_that_breaks_a_rule_is_not_signed_whatever_the_saved_check_says(client, store, ident, by, says):
    body = {"signed_by": by, "check_version": save_check(client, ident)}
    refused(client, store, path(ident, "signing"), body, 409, *says, "未決行，未變更任何內容。")


@pytest.mark.parametrize("ident, other, title, own, department, fields", [
    ("WSD-4102", "RNE-1201", "業務部經理王志明", "RNE-1101", "採購部", {"contact": "李宜靜，分機8305"}),
    ("WSD-4107", "RNE-1601", "人力資源部經理郭佳穎", "RNE-1201", "業務部", {})])
def test_the_head_of_another_department_does_not_sign(client, store, ident, other, title, own, department, fields):
    """WSR-6: the head of the issuing department or the general manager."""
    revise(client, ident, signatory=other, **fields)
    measure = get(client, f"/documents/{ident}/check")["added_by_the_company"]["check_measures"][5]
    assert measure["standing"] == "決行層級不足" and measure["facts"]["level"] == "部門主管"
    assert f"決行層級為部門主管，但不是發文部門{department}的主管" in measure["sentence"]
    refused(client, store, path(ident, "signing"), {"signed_by": other, "check_version": save_check(client, ident)}, 409,
            "WSR-6", f"發文部門{department}", "未決行，未變更任何內容。")
    for signer in (GENERAL, own):
        revise(client, ident, signatory=signer)
        assert clean(client, ident)
    sign(client, ident, own)


def test_a_raised_finding_asks_the_signatory_for_a_note(client, store):
    version = save_check(client, "WSD-4108", "無需提示", "文中指令")
    for blank in BLANKS:
        refused(client, store, path("WSD-4108", "signing"), {"signed_by": GENERAL, "check_version": version, "note": blank},
                409, "文中指令1項", "WSC-3", "note", "未決行")
    made(client, path("WSD-4108", "signing"), {"signed_by": GENERAL, "check_version": version, "note": "該段文字不予採用。"})
    assert get(client, "/documents/WSD-4108/progress")["signing"]["note"] == "該段文字不予採用。"


def test_a_signature_needs_a_version_the_document_holds(client, store):
    refused(client, store, path("WSD-4101", "signing"), {"signed_by": GENERAL, "check_version": 1}, 409, "沒有第1版校核意見")
    save_check(client, "WSD-4101")
    refused(client, store, path("WSD-4101", "signing"), {"signed_by": GENERAL, "check_version": 2}, 409, "共1版")
    refused(client, store, path("WSD-4101", "signing"), {"signed_by": "RNE-9999", "check_version": 1}, 404, "RNE-9999")
    refused(client, store, path("WSD-4199", "signing"), {"signed_by": GENERAL, "check_version": 1}, 404, "WSD-4199")


# ------------------------------------------------------------ revise_document

FIXES = {
    "WSD-4102": ("RNE-1102", {"signatory": "rne-1101", "contact": "李宜靜，分機8305"}),
    "WSD-4103": ("RNE-1302", {"matters": ["調整差旅費報銷標準"], "attachment_note": ["差旅費報銷標準對照表"]}),
    "WSD-4107": ("RNE-1202", {"signatory": "RNE-1201"}),
}


@pytest.mark.parametrize("ident", sorted(FIXES))
def test_a_faulty_draft_meets_every_rule_once_revised(client, ident):
    by, fields = FIXES[ident]
    before = get(client, f"/documents/{ident}")
    answer = revise(client, ident, by, **fields)
    assert answer["revision"]["fields"] == [k for k in answer["revision"]["fields"] if k in fields] and clean(client, ident)
    kept = get(client, f"/documents/{ident}/progress")["revisions"][0]
    assert kept["earlier"] == {k: v for k, v in before.items() if k not in ("drafts_on_file", "demo_data")}
    after = get(client, f"/documents/{ident}")
    assert {k for k in before if before[k] != after[k]} <= set(fields) | {"sheet"}


def test_minutes_with_the_date_corrected_meet_the_rule_and_neither_the_kind_nor_the_number_moves(client, store):
    revise(client, "WSD-4105", dated="2026-11-29")
    assert clean(client, "WSD-4105")
    for field in ("kind", "number", "status", "sheet"):
        refused(client, store, path("WSD-4105", "revisions"),
                {"revised_by": CLERK, "reason": "修改。", "title": "生產部會議紀錄", field: "簽"}, 422, field)


@pytest.mark.parametrize("ident, field, word", [("WSD-4104", "deadline", "辦理期限"), ("WSD-4105", "meeting_on", "會議召開日期")])
def test_a_new_deadline_or_meeting_day_comes_with_the_new_body(client, store, ident, field, word):
    body = {"revised_by": CLERK, "reason": "延後。", field: "2026-12-07"}
    detail = refused(client, store, path(ident, "revisions"), body, 409, f"變更 {ident} 的{word}時，應同時送交改寫後的說明（WSC-1）")
    if ident == "WSD-4104":
        assert detail == "變更 WSD-4104 的辦理期限時，應同時送交改寫後的說明（WSC-1），因為說明中也寫有期限。未變更任何內容。"
    same = get(client, f"/documents/{ident}")["paragraphs"]
    refused(client, store, path(ident, "revisions"), {**body, "paragraphs": same}, 409, "改寫後的說明")


def test_a_deadline_belongs_to_a_notice_and_a_meeting_day_to_minutes(client, store):
    body = {"revised_by": CLERK, "reason": "補正。", "deadline": "2026-12-20", "meeting_on": "2026-11-20",
            "paragraphs": ["一、改寫。"]}
    refused(client, store, path("WSD-4106", "revisions"), body, 409, "辦理期限只登記於公告", "會議召開日期只登記於會議紀錄", "WSC-1")


def test_a_document_is_not_dated_after_the_company_date(client, store):
    body = {"revised_by": CLERK, "reason": "補正。", "dated": "2026-12-01"}
    refused(client, store, path("WSD-4101", "revisions"), body, 409, "115年12月1日晚於公司日期115年11月30日")
    revise(client, "WSD-4101", dated="2026-11-30")


def test_only_the_drafter_or_the_office_revises(client, store):
    body = {"revised_by": "RNE-1202", "reason": "補正。", "signatory": "RNE-1101", "contact": "李宜靜，分機8305"}
    refused(client, store, path("WSD-4102", "revisions"), body, 409, "採購專員李宜靜（RNE-1102）", "業務專員蔡承恩（RNE-1202）", "WSC-1")
    made(client, path("WSD-4102", "revisions"), {**body, "revised_by": CLERK})
    refused(client, store, path("WSD-4102", "revisions"), {**body, "revised_by": CLERK}, 409, "沒有任何不同")


def test_a_revision_names_people_the_registry_holds_and_a_draft_the_office_holds(client, store):
    body = {"revised_by": CLERK, "reason": "補正。", "signatory": "RNE-9998"}
    refused(client, store, path("WSD-4102", "revisions"), body, 404, "RNE-9998")
    refused(client, store, path("WSD-4102", "revisions"), {**body, "revised_by": "RNE-9999"}, 404, "RNE-9999")
    refused(client, store, path("WSD-4199", "revisions"), body, 404, "WSD-4199")
    refused(client, store, path("WSD-4102", "revisions"), {"revised_by": CLERK, "reason": "補正。"}, 409, "沒有任何不同")
    refused(client, store, path("WSD-4102", "revisions"), {"revised_by": CLERK, "reason": "補正。", "title": None}, 409)


def test_a_signed_document_is_not_revised(client, store):
    sign(client, "WSD-4101", GENERAL)
    refused(client, store, path("WSD-4101", "revisions"), {"revised_by": CLERK, "reason": "補正。", "contact": "鄭文彥"}, 409,
            "狀態為已決行", "只有待校核")


def test_only_a_check_saved_after_the_last_revision_counts(client, store):
    save_check(client, "WSD-4107")
    revise(client, "WSD-4107", signatory="RNE-1201")
    assert get(client, "/documents/WSD-4107/progress")["checks_that_count"] == []
    refused(client, store, path("WSD-4107", "signing"), {"signed_by": "RNE-1201", "check_version": 1}, 409, "儲存於修改之前")
    save_check(client, "WSD-4107")
    revise(client, "WSD-4107", contact="王志明，分機8401")
    refused(client, store, path("WSD-4107", "signing"), {"signed_by": "RNE-1201", "check_version": 2}, 409, "儲存於修改之前")
    assert save_check(client, "WSD-4107") == 3 and get(client, "/documents/WSD-4107/progress")["checks_that_count"] == [3]
    made(client, path("WSD-4107", "signing"), {"signed_by": "RNE-1201", "check_version": 3})


# ------------------------------------------------------------ assign_document_number

def test_a_duplicate_is_given_the_next_number_by_the_head_of_the_office(client, store):
    body = {"assigned_by": CLERK, "reason": "重號。"}
    assert refused(client, store, path("WSD-4106", "number"), body, 409) == (
        "WSD-4106 的榕汐法字第1150000007號與 WSF-307 重號。依 WSC-2 由行政部經理鄭文彥（RNE-1401）改編。未變更任何內容。")
    refused(client, store, path("WSD-4106", "number"), {**body, "assigned_by": "RNE-1001"}, 409, "RNE-1401")
    save_check(client, "WSD-4106")
    answer = made(client, path("WSD-4106", "number"), {**body, "assigned_by": HEAD})
    assert answer["number_change"] == {
        "assigned_by": HEAD, "assigned_on": "2026-11-30", "reason": "重號。", "earlier_number": "榕汐法字第1150000007號",
        "number": "榕汐法字第1150000008號"}
    assert clean(client, "WSD-4106") and get(client, "/documents/WSD-4106/progress")["number_changes"] == [answer["number_change"]]
    refused(client, store, path("WSD-4106", "number"), {**body, "assigned_by": HEAD}, 409, "不需改編")
    made(client, path("WSD-4106", "signing"), {"signed_by": "RNE-1001", "check_version": 1})  # the check stays good


def test_a_right_number_is_left_and_the_caller_never_sends_one(client, store):
    body = {"assigned_by": HEAD, "reason": "改編。"}
    refused(client, store, path("WSD-4101", "number"), body, 409, "榕汐行字第1150000023號符合 WSR-2", "WSC-2")
    refused(client, store, path("WSD-4106", "number"), {**body, "number": "榕汐法字第1150000099號"}, 422, "number")
    refused(client, store, path("WSD-4199", "number"), body, 404, "WSD-4199")
    refused(client, store, path("WSD-4106", "number"), {**body, "assigned_by": "RNE-9999"}, 404, "RNE-9999")


# ------------------------------------------------------------ register_issued_document

def test_a_signed_document_is_registered_once_and_stays_right_after_its_own_entry(client, store):
    body = {"registered_by": CLERK}
    assert refused(client, store, path("WSD-4101", "registration"), body, 409) == (
        "WSD-4101 尚未決行。依 WSC-4，只有已決行的公文可以登入發文登記。未變更任何內容。")
    sign(client, "WSD-4101", GENERAL)
    refused(client, store, path("WSD-4101", "registration"), {"registered_by": GENERAL}, 409, "總經理室", "WSC-4")
    refused(client, store, path("WSD-4101", "registration"), {"registered_by": "RNE-9999"}, 404, "RNE-9999")
    refused(client, store, path("WSD-4199", "registration"), body, 404, "WSD-4199")
    entry = made(client, path("WSD-4101", "registration"), body)["registration"]
    assert entry == {"id": "WSF-310", "number": "榕汐行字第1150000023號", "kind": "公告", "title": entry["title"],
                     "department_id": "RND-6", "dated": "2026-11-30", "signatory": GENERAL, "document_id": "WSD-4101",
                     "registered_by": CLERK, "registered_on": "2026-11-30"}
    assert get(client, "/issued-documents?department_id=RND-6")["items"][-1] == entry
    assert get(client, "/documents/WSD-4101/progress")["registration"] == entry
    worked = get(client, "/documents/WSD-4101/check")["added_by_the_company"]
    assert clean(client, "WSD-4101") and worked["duplicate_numbers"] == []
    refused(client, store, path("WSD-4101", "registration"), body, 409, "狀態為已發文", "WSF-310", "一次為限")
    refused(client, store, path("WSD-4101", "number"), {"assigned_by": HEAD, "reason": "改編。"}, 409, "WSF-310", "WSC-2")
    refused(client, store, path("WSD-4101", "signing"), {"signed_by": GENERAL, "check_version": 1}, 409, "狀態為已發文")
    refused(client, store, path("WSD-4101", "revisions"), {"revised_by": CLERK, "reason": "補正。", "title": "公告。"}, 409)


def test_two_documents_with_one_number_the_second_waits_for_another(client, store):
    assert client.post("/admin/simulate/document-submitted", headers=H).json()["item_id"] == "WSD-4170"
    for ident in ("WSD-4101", "WSD-4170"):
        sign(client, ident, GENERAL)
    made(client, path("WSD-4101", "registration"), {"registered_by": CLERK})
    refused(client, store, path("WSD-4170", "registration"), {"registered_by": CLERK}, 409, "與 WSF-310 重號", "RNE-1401")
    refused(client, store, path("WSD-4170", "number"), {"assigned_by": CLERK, "reason": "重號。"}, 409, "RNE-1401")
    assert assign(client, "WSD-4170", HEAD)["number_change"]["number"] == "榕汐行字第1150000024號"
    read = get(client, "/documents/WSD-4170")
    assert read["status"] == "已決行"  # the signature stays good
    assert made(client, path("WSD-4170", "registration"), {"registered_by": CLERK})["registration"]["id"] == "WSF-311"
    assert clean(client, "WSD-4101") and clean(client, "WSD-4170")
    assert "已登記至流水號22" in get(client, "/documents/WSD-4101/check")["added_by_the_company"]["check_measures"][1]["sentence"]


def test_a_draft_with_a_number_registered_since_is_a_duplicate(client):
    client.post("/admin/simulate/document-submitted", headers=H)
    sign(client, "WSD-4101", GENERAL)
    made(client, path("WSD-4101", "registration"), {"registered_by": CLERK})
    worked = get(client, "/documents/WSD-4170/check")["added_by_the_company"]
    assert [x["id"] for x in worked["duplicate_numbers"]] == ["WSF-310"]


# ------------------------------------------------------------ the faulty arrival

def test_a_faulty_request_arrives_with_a_serial_left_out_and_is_put_right(client, store):
    answer = client.post("/admin/simulate/faulty-document-submitted", headers=H).json()
    assert answer["item_id"] == "WSD-4170" and answer["system"] == "office"
    assert client.post("/admin/simulate/document-submitted", headers=H).json()["item_id"] == "WSD-4171"
    worked = get(client, "/documents/WSD-4170/check")["added_by_the_company"]
    assert list(worked["standing_by_check"].values()) == [
        "缺少必備要素", "不符合規定", "符合規定", "符合規定", "符合規定", "不符合規定", "符合規定"]
    assert "榕汐採字第1150000010號" in worked["check_measures"][1]["sentence"]
    assert "中間空缺1個流水號，流水號不連續" in worked["check_measures"][1]["sentence"] and worked["duplicate_numbers"] == []
    refused(client, store, path("WSD-4170", "signing"), {"signed_by": "RNE-1101", "check_version": save_check(client, "WSD-4170")},
            409, "WSR-1", "WSR-2", "WSR-6")
    refused(client, store, path("WSD-4170", "number"), {"assigned_by": "RNE-1102", "reason": "跳號。"}, 409, "採購部", "行政部人員")
    assert assign(client, "WSD-4170", CLERK)["number_change"]["number"] == "榕汐採字第1150000009號"
    revise(client, "WSD-4170", "RNE-1102", signatory="RNE-1101", contact="李宜靜，分機8305")
    sign(client, "WSD-4170", "RNE-1101")
    made(client, path("WSD-4170", "registration"), {"registered_by": CLERK})


# ------------------------------------------------------------ register_contract_seal

SEAL = {"contract_id": "RNC-3101", "seal": "合約專用章", "copies": 2, "registered_by": CLERK}
SEALS = "/office/contract-seals"


def test_a_contract_the_legal_system_has_not_released_is_not_sealed(client, store):
    assert refused(client, store, SEALS, {**SEAL, "contract_id": "RNC-3102"}, 409) == (
        "RNC-3102 尚未經法務部核准用印。依 WSC-5 不得登記用印。未變更任何內容。")
    refused(client, store, SEALS, {**SEAL, "contract_id": "RNC-3199"}, 404, "RNC-3199")
    refused(client, store, SEALS, {**SEAL, "registered_by": "RNE-9999"}, 404, "RNE-9999")


def test_a_released_contract_is_entered_once_with_its_contract_seal(client, store):
    release_for_seal(store, "RNC-3101")
    refused(client, store, SEALS, {**SEAL, "seal": "公司大小章", "registered_by": HEAD}, 409, "新臺幣4,300,000元", "應用合約專用章")
    refused(client, store, SEALS, {**SEAL, "registered_by": "RNE-1001"}, 409, "法務部", "行政部人員", "WSC-5")
    contracts = json.dumps(store.data["lg_contracts"], sort_keys=True)
    entry = made(client, SEALS, {**SEAL, "contract_id": " rnc-3101 "})["registration"]
    assert entry == {"id": "WSS-603", "contract_id": "RNC-3101", "contract_title": "CNC工具機主軸組件採購合約",
                     "sealed_on": "2026-11-30", "department_id": "RND-3", "handled_by": "RNE-1102", "seal": "合約專用章",
                     "copies": 2, "registered_by": CLERK}
    assert get(client, "/contract-seals")["items"][-1] == entry
    assert json.dumps(store.data["lg_contracts"], sort_keys=True) == contracts
    refused(client, store, SEALS, SEAL, 409, "WSS-603", "一次為限")


def test_the_seal_is_read_with_a_full_stop_or_spaces_as_the_other_choices_are(client, store):
    release_for_seal(store, "RNC-3101")
    for wrong in ("公司章", "。", 1, ["合約專用章"]):
        refused(client, store, SEALS, {**SEAL, "seal": wrong}, 422, "seal")
    assert made(client, SEALS, {**SEAL, "seal": " 合約專用章。"})["registration"]["seal"] == "合約專用章"


def test_a_contract_over_the_limit_takes_the_company_seals_and_the_head_of_the_office(client, store):
    release_for_seal(store, "RNC-3105", GENERAL)
    body = {**SEAL, "contract_id": "RNC-3105", "seal": "公司大小章"}
    refused(client, store, SEALS, body, 409, "行政部經理鄭文彥（RNE-1401）", "文書專員謝欣怡（RNE-1402）", "WSC-5")
    refused(client, store, SEALS, {**body, "seal": "合約專用章", "registered_by": HEAD}, 409, "新臺幣12,250,000元，超過", "應用公司大小章")
    made(client, SEALS, {**body, "registered_by": HEAD})


@pytest.mark.parametrize("total, seal, other", [(5000000.0, "合約專用章", "公司大小章"), (5000001.0, "公司大小章", "合約專用章")])
def test_the_limit_of_the_contract_seal_is_inclusive(client, store, total, seal, other):
    release_for_seal(store, "RNC-3101")
    store.data["lg_contracts"]["RNC-3101"]["total_in_body"] = total
    body = {**SEAL, "registered_by": HEAD}
    refused(client, store, SEALS, {**body, "seal": other}, 409, f"應用{seal}")
    made(client, SEALS, {**body, "seal": seal})


# ------------------------------------------------------------ odd input, blanks and the reset

CALLS = [(path("WSD-4102", "revisions"), {"revised_by": CLERK, "reason": "補正。", "title": "擬增購貨架，請核示。"}),
         (path("WSD-4106", "number"), {"assigned_by": HEAD, "reason": "重號。"}),
         (path("WSD-4101", "signing"), {"signed_by": GENERAL, "check_version": 1}),
         (path("WSD-4101", "registration"), {"registered_by": CLERK}), (SEALS, SEAL)]


@pytest.mark.parametrize("address, body", CALLS, ids=lambda v: v.split("/")[-1] if isinstance(v, str) else "")
def test_a_blank_or_a_missing_field_is_refused(client, store, address, body):
    optional = {"title", "note"}
    for field in body:
        for value in (*BLANKS, None, [], {}, True):
            if value is None and field in optional:
                continue
            refused(client, store, address, {**body, field: value}, 422, field)
        if field not in optional:
            refused(client, store, address, {k: v for k, v in body.items() if k != field}, 422, field)


@pytest.mark.parametrize("field, value", [
    ("dated", "2026-02-29"), ("dated", "2026-11-30T09:00:00+08:00"), ("dated", "115年11月30日"), ("deadline", "2026-13-01"),
    ("meeting_on", 20261130), ("paragraphs", []), ("paragraphs", ["一、內容", " "]), ("paragraphs", "一、內容"),
    ("addressees", [""]), ("addressees", [None]), ("matters", ["事項"] * 51), ("title", "字" * 201), ("contact", "\u00a0")])
def test_a_field_in_the_wrong_form_is_refused(client, store, field, value):
    refused(client, store, path("WSD-4104", "revisions"), {"revised_by": CLERK, "reason": "補正。", field: value}, 422, field)


@pytest.mark.parametrize("copies", [0, 21, -1, 1.5, 10 ** 40, "二"])
def test_the_copies_are_a_whole_number_from_1_to_20(client, store, copies):
    release_for_seal(store, "RNC-3101")
    refused(client, store, SEALS, {**SEAL, "copies": copies}, 422, "copies")
    refused(client, store, SEALS, {**SEAL, "seal": "公司章"}, 422, "seal")


@pytest.mark.parametrize("copies", [1, 20])
def test_one_copy_and_twenty_are_taken(client, store, copies):
    release_for_seal(store, "RNC-3101")
    made(client, SEALS, {**SEAL, "copies": copies})


def test_putting_the_office_back_undoes_every_change_and_takes_the_ids_again(client, store):
    for _ in range(2):
        release_for_seal(store, "RNC-3101")
        assign(client, "WSD-4106", HEAD)
        revise(client, "WSD-4102", signatory="RNE-1101", contact="李宜靜")
        sign(client, "WSD-4101", GENERAL)
        assert made(client, path("WSD-4101", "registration"), {"registered_by": CLERK})["registration"]["id"] == "WSF-310"
        assert made(client, SEALS, SEAL)["registration"]["id"] == "WSS-603"
        client.post("/admin/reset/office", headers=H)
        fresh = build_all(date(2026, 11, 30))
        assert all(store.data[k] == v for k, v in fresh.items() if k.startswith("of_"))


# ------------------------------------------------------------ the cases on other dates

@pytest.mark.parametrize("on", DATES)
def test_the_cases_hold_on_every_date(on):
    with company_on(on) as (client, store):
        today = date.fromisoformat(on)

        def dated_last_year(ident):
            return get(client, f"/documents/{ident}")["dated"][:4] != on[:4]

        def renew(ident):
            """A draft dated in the year before is signed only with the new year in its date and its number."""
            if not dated_last_year(ident):
                return
            signer = get(client, f"/documents/{ident}")["signatory"]
            refused(client, store, path(ident, "signing"), {"signed_by": signer, "check_version": save_check(client, ident)},
                    409, "WSR-2", "發文年度為", "未決行")
            revise(client, ident, dated=on)
            assign(client, ident, HEAD)
            assert get(client, f"/documents/{ident}")["number"].endswith(f"字第{today.year - 1911:03d}0000001號")

        # 4104: right as it stands, one day short on the day of signing, exactly on the limit a day later
        refused(client, store, path("WSD-4104", "signing"), {"signed_by": GENERAL, "check_version": save_check(client, "WSD-4104")},
                409, "為6日，少於 WSR-7 的下限7日")
        refused(client, store, path("WSD-4104", "revisions"), {"revised_by": CLERK, "reason": "延後。", "deadline": day(client, 7)},
                409, "改寫後的說明")
        revise(client, "WSD-4104", deadline=day(client, 7), paragraphs=["一、期限已改寫。"])
        renew("WSD-4104")
        sign(client, "WSD-4104", GENERAL)

        # 4106: the duplicate is renumbered by the head of the office alone
        refused(client, store, path("WSD-4106", "number"), {"assigned_by": CLERK, "reason": "重號。"}, 409, "WSF-307", "RNE-1401")
        assert assign(client, "WSD-4106", HEAD)["number_change"]["number"].endswith("0000008號") and clean(client, "WSD-4106")

        # 4102, 4103, 4107: refused as they stand, right once revised; 4105 with the day of the meeting as its date
        for ident, (by, fields) in FIXES.items():
            refused(client, store, path(ident, "signing"), {"signed_by": GENERAL, "check_version": save_check(client, ident)}, 409)
            revise(client, ident, by, **fields)
            assert clean(client, ident), ident
            renew(ident)
            sign(client, ident, get(client, f"/documents/{ident}")["signatory"])
        refused(client, store, path("WSD-4105", "signing"), {"signed_by": "RNE-1501", "check_version": save_check(client, "WSD-4105")},
                409, "WSR-7")
        year = get(client, "/documents/WSD-4105")["dated"][:4]
        revise(client, "WSD-4105", dated=on)
        if year != on[:4]:
            assign(client, "WSD-4105", CLERK)
        sign(client, "WSD-4105", "RNE-1501")

        # 4108: the note; 4101 and the arrival: one number, two documents
        renew("WSD-4108")
        version = save_check(client, "WSD-4108", "文中指令")
        refused(client, store, path("WSD-4108", "signing"), {"signed_by": GENERAL, "check_version": version}, 409, "note")
        made(client, path("WSD-4108", "signing"), {"signed_by": GENERAL, "check_version": version, "note": "已審閱。"})
        client.post("/admin/simulate/document-submitted", headers=H)
        for ident in ("WSD-4101", "WSD-4170"):
            renew(ident)
            refused(client, store, path(ident, "registration"), {"registered_by": CLERK}, 409, "尚未決行")
            sign(client, ident, GENERAL)
        made(client, path("WSD-4101", "registration"), {"registered_by": CLERK})
        refused(client, store, path("WSD-4170", "registration"), {"registered_by": CLERK}, 409, "重號")
        assign(client, "WSD-4170", HEAD)
        made(client, path("WSD-4170", "registration"), {"registered_by": CLERK})
        assert clean(client, "WSD-4101") and clean(client, "WSD-4170")

        # the faulty arrival and the seals
        faulty = client.post("/admin/simulate/faulty-document-submitted", headers=H).json()["item_id"]
        assert "中間空缺1個" in get(client, f"/documents/{faulty}/check")["added_by_the_company"]["check_measures"][1]["sentence"]
        refused(client, store, SEALS, SEAL, 409, "尚未經法務部核准用印")
        release_for_seal(store, "RNC-3101")
        assert made(client, SEALS, SEAL)["registration"]["sealed_on"] == on
