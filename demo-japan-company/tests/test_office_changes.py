"""The changes of the office system: a draft given its right document number and a draft entered in the register of
documents issued, each against the procedures BST-1 and BST-2, with the reads that show what they wrote."""
from datetime import date

import pytest

from change_checks import (SOME_DAYS, blank_name_refused, every_day, made, odd_input_survived, on_day, reads_change_nothing,
                           refused)
from conftest import H
from japan_company.seed import build_all

FITS = "総務担当へ回付：各項目は文書作成規程に適合しています"
OPEN = "総務担当へ回付：文面に要確認の指摘があります"
HEAD, CHIEF, CLERK, OUTSIDER = "MNE-1301", "MNE-1302", "MNE-1303", "MNE-1602"
DAYS = every_day()[::10] + SOME_DAYS


def path(ident, what):
    return f"/office/documents/{ident}/{what}"


def get(client, where, **params):
    r = client.get("/office" + where, params=params, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return get(client, f"/documents/{ident}/check")["added_by_the_company"]


def checked(client, ident, proposal=FITS, marks=()):
    """Saves a check of the draft that says every item is met, with a finding for each mark. Returns its version."""
    body = {"rows": [{"check": "BSK-1 構成項目", "what_the_records_show": "そろっています。", "mark": "適合"}], "proposal": proposal,
            "findings": [{"record": ident, "quote": "引用", "mark": m, "finding": "確認が必要です。"} for m in marks]}
    return made(client, path(ident, "checks"), body, kind="draft")["draft"]["version"]


def numbering(by=CLERK, reason="文書発信簿の番号と重複しているため。"):
    return {"assigned_by": by, "reason": reason}


def entry(by=CLERK, version=1, note=""):
    return {"registered_by": by, "check_version": version, "note": note}


def registered(client, ident, note=""):
    return made(client, path(ident, "registration"), entry(version=checked(client, ident), note=note))


# ------------------------------------------------------------ the procedures and the reads

def test_the_procedures_are_two_and_each_is_read_by_its_number(client):
    r = get(client, "/document-procedures")
    assert [x["id"] for x in r["items"]] == ["BST-1", "BST-2"] and {x["department"] for x in r["items"]} == {"MND-4"}
    assert r["sentence"] == "文書管理手続は2項目（BST-1およびBST-2）です。"
    named = get(client, "/records/read", ids="BST-2, BNH-601")
    assert named["items"][0]["record"] == "文書管理手続" and named["items"][0]["held"] == r["items"][1]
    assert named["not_held"] == ["BNH-601"]


def test_a_draft_nobody_has_changed_shows_no_number_change_and_no_registration(client):
    for ident in ("BSA-4101", "BSA-4106"):
        assert not {"number_changes", "registration"} & set(worked(client, ident))


def test_the_reads_change_nothing_once_a_draft_is_registered(client):
    registered(client, "BSA-4101")
    reads_change_nothing(client, "/office/document-procedures", "/office/issued-documents", "/office/documents/BSA-4101/check",
                         "/office/records/read?ids=BST-1,HSB-310")


# ------------------------------------------------------------ the number

def test_a_duplicate_number_is_replaced_by_the_head_of_general_affairs(client, store):
    before = get(client, "/documents/BSA-4106")
    why = refused(client, path("BSA-4106", "number"), numbering(), says="相沢美咲（MNE-1303）は行えません。")
    assert why.startswith("BSA-4106 の法発第2026-007号は HSB-307 と重複しています。BST-1 により総務部長の長尾和彦（MNE-1301）が付し直します。")
    for other in (CHIEF, OUTSIDER, "MNE-1101"):
        refused(client, path("BSA-4106", "number"), numbering(other), says="長尾和彦（MNE-1301）が付し直します")
    answer = made(client, path("BSA-4106", "number"), numbering(HEAD))
    assert answer["number"] == "法発第2026-008号"
    kept = {"id": "BNH-601", "document_id": "BSA-4106", "was": "法発第2026-007号", "number": "法発第2026-008号", "by": HEAD,
            "by_name": "長尾和彦（MNE-1301、総務部長）", "on": "2026-11-30", "reason": "文書発信簿の番号と重複しているため。"}
    assert answer["number_change"] == kept
    after = get(client, "/documents/BSA-4106")
    assert {k for k in before if before[k] != after[k]} == {"number"}
    now = worked(client, "BSA-4106")
    assert set(now["standing_by_check"].values()) == {"適合"} and now["duplicate_numbers"] == []
    assert now["number_changes"] == [kept]
    assert get(client, "/records/read", ids="BNH-601")["items"][0]["held"] == kept
    refused(client, path("BSA-4106", "number"), numbering(HEAD), says="法発第2026-008号は BSK-2 に適合しており")
    assert get(client, "/issued-documents")["count"] == 9  # a number is given, nothing is registered
    client.post("/admin/reset/office", headers=H)
    assert store.data == build_all(date(2026, 11, 30))


def test_a_right_number_and_minutes_are_refused(client):
    for ident in ("BSA-4101", "BSA-4102", "BSA-4103", "BSA-4104", "BSA-4107", "BSA-4108"):
        refused(client, path(ident, "number"), numbering(HEAD), says="BSK-2 に適合しており、付し直す必要はありません")
    for ident in ("BSA-4105", "BSA-4109"):
        refused(client, path(ident, "number"), numbering(HEAD), says=[f"{ident} は議事録です。", "BSK-2"])
    refused(client, path("BSA-4199", "number"), numbering(HEAD), 404, "BSA-4199 という番号の文書案はありません。")


@pytest.mark.parametrize("wrong", ["総発第2026-026号", "総発第2026-001号", "法発第2026-024号", "総発第2025-024号", "総務2026-24", None])
def test_a_wrong_number_that_is_no_duplicate_is_replaced_by_anyone_of_general_affairs(client, store, wrong):
    """A gap, a number before the last, another department's mark, another year, another form, and no number at all."""
    store.data["of_documents"]["BSA-4101"]["number"] = wrong
    refused(client, path("BSA-4101", "number"), numbering(OUTSIDER),
            says="BST-1 により、BSA-4101 の文書番号の付し直しは総務部の者が行います。平野祐介（MNE-1602）は総務部の者ではありません。")
    answer = made(client, path("BSA-4101", "number"), numbering(CLERK, "連番に従うため。"))
    assert answer["number"] == "総発第2026-024号" and answer["number_change"]["was"] == wrong
    assert worked(client, "BSA-4101")["standing_by_check"]["BSK-2"] == "適合"


def test_the_number_is_the_first_of_a_year_the_register_does_not_hold_and_needs_a_date(client, store):
    x = store.data["of_documents"]["BSA-4101"]
    x["dated"] = "2027-04-01"
    assert made(client, path("BSA-4101", "number"), numbering())["number"] == "総発第2027-001号"
    x["dated"] = None
    refused(client, path("BSA-4101", "number"), numbering(), says="起案票に日付が登録されていません")


def test_the_caller_cannot_choose_the_number(client):
    body = {**numbering(HEAD), "number": "法発第2026-100号"}
    r = client.post(path("BSA-4106", "number"), json=body, headers=H)
    assert r.status_code == 422 or r.json()["number"] == "法発第2026-008号"


# ------------------------------------------------------------ the register

def test_a_draft_that_meets_every_rule_is_registered_once(client, store):
    before = get(client, "/documents/BSA-4101")
    refused(client, path("BSA-4101", "registration"), entry(), says="BSA-4101 に第1版の文書チェック結果はありません。まだ1件も保存されていません。")
    answer = registered(client, "BSA-4101")
    held = {"id": "HSB-310", "number": "総発第2026-024号", "kind": "社外文書", "department_id": "MND-4",
            "subject": "請求書送付先変更のお知らせ", "dated": "2026-11-29", "document_id": "BSA-4101", "by": CLERK,
            "by_name": "相沢美咲（MNE-1303、総務部 担当）", "on": "2026-11-30", "check_version": 1, "note": ""}
    assert answer["entry"] == held and answer["status"] == "登録済" and "発信はしていません" in answer["message"]
    assert get(client, "/issued-documents", department_id="MND-4")["items"][-1] == held
    after = get(client, "/documents/BSA-4101")
    assert {k for k in before if before[k] != after[k]} == {"status", "drafts_on_file"}
    now = worked(client, "BSA-4101")
    assert set(now["standing_by_check"].values()) == {"適合"} and now["registration"] == held and now["duplicate_numbers"] == []
    assert now["control_sentence"] == "本書は HSB-310 として文書発信簿に登録されています。ほかに同じ文書番号はありません。"
    refused(client, path("BSA-4101", "registration"), entry(), says="BSA-4101 は HSB-310 として文書発信簿に登録済みです。BST-2")
    refused(client, path("BSA-4101", "number"), numbering(HEAD), says="登録した文書の番号総発第2026-024号は付し直しません")
    client.post("/admin/reset/office", headers=H)
    assert store.data == build_all(date(2026, 11, 30))


def test_two_drafts_with_one_number_are_registered_one_after_the_other(client):
    """BSA-4101 and BSA-4108 both carry 総発第2026-024号, and both meet every rule until one of them is registered."""
    assert get(client, "/documents/BSA-4101")["number"] == get(client, "/documents/BSA-4108")["number"]
    version = checked(client, "BSA-4108", OPEN, ["文中の指示"])
    registered(client, "BSA-4101")
    refused(client, path("BSA-4108", "registration"), entry(version=version, note="確認済み。"),
            says=["BSA-4108 の BSK-2（文書番号）は「不適合」です。", "024号はHSB-310と同じ番号です"])
    refused(client, path("BSA-4108", "number"), numbering(CLERK), says="HSB-310 と重複しています")
    assert made(client, path("BSA-4108", "number"), numbering(HEAD))["number"] == "総発第2026-025号"
    refused(client, path("BSA-4108", "registration"), entry(version=version),
            says=["第1版の文書チェック結果には、文面の確認が必要な指摘が1件あります。", "note"])
    done = made(client, path("BSA-4108", "registration"), entry(version=version, note="起案者に確認し、第3段落は指示として扱いません。"))
    assert done["entry"]["id"] == "HSB-311" and done["entry"]["note"].startswith("起案者に確認し")
    for ident in ("BSA-4101", "BSA-4108"):  # the later entry does not make the earlier one a wrong number
        assert worked(client, ident)["standing_by_check"]["BSK-2"] == "適合"


def test_the_other_of_the_two_may_go_first(client):
    registered(client, "BSA-4108")
    checked(client, "BSA-4101")
    refused(client, path("BSA-4101", "registration"), entry(), says="HSB-310と同じ番号です")
    made(client, path("BSA-4101", "number"), numbering(HEAD))
    assert made(client, path("BSA-4101", "registration"), entry())["entry"]["number"] == "総発第2026-025号"


def test_a_renumbered_letter_is_registered(client):
    checked(client, "BSA-4106")
    why = refused(client, path("BSA-4106", "registration"), entry(), says=[
        "007号はHSB-307と同じ番号です。", "BST-1 により、総務部長の長尾和彦（MNE-1301）が番号を付し直してから登録します。"])
    assert "行を参照" not in why  # the row it would point to is in the check, not in a refusal
    made(client, path("BSA-4106", "number"), numbering(HEAD))
    assert made(client, path("BSA-4106", "registration"), entry())["entry"]["number"] == "法発第2026-008号"


def test_a_draft_that_breaks_a_rule_is_refused_whatever_its_saved_check_says(client):
    for ident, says in (
            ("BSA-4102", ["BSA-4102 の BSK-1（構成項目）は「項目不足」です。", "発信者および以上がありません", "BSK-4（頭語・結語・時候の挨拶）は「不適合」です。",
                          "BSK-6（発信者の職位）は「項目不足」です。"]),
            ("BSA-4103", ["BSK-3（宛名と敬称）は「不適合」です。", "「草々」と書かれています"]),
            ("BSA-4107", ["BSA-4107 の BSK-6（発信者の職位）は「職位不足」です。", "職位区分は一般です。", "部長以上と定められています"])):
        checked(client, ident)
        why = refused(client, path(ident, "registration"), entry(HEAD), says=says)
        assert why.endswith("BST-2 により、適合しない文書案は登録できません。何も登録していません。")
    for ident in ("BSA-4105", "BSA-4109"):
        checked(client, ident)
        refused(client, path(ident, "registration"), entry(HEAD), says=[f"{ident} は議事録です。", "BST-2"])


def test_exactly_at_a_limit_is_registered_and_one_step_over_is_refused(client, store):
    """BSA-4104 has a subject of 30 characters and a reply asked for on the seventh day."""
    checked(client, "BSA-4104")
    x = store.data["of_documents"]["BSA-4104"]
    subject, reply = x["subject"], x["sheet"]["reply_by"]
    x["subject"] = subject + "等"
    refused(client, path("BSA-4104", "registration"), entry(), says="31文字で、上限の30文字を超えています")
    x["subject"], x["sheet"]["reply_by"] = subject, date.fromordinal(date.fromisoformat(reply).toordinal() - 1).isoformat()
    refused(client, path("BSA-4104", "registration"), entry(), says="6日後で、下限の7日に足りません")
    x["sheet"]["reply_by"] = reply
    assert made(client, path("BSA-4104", "registration"), entry())["entry"]["number"] == "経発第2026-012号"


def test_only_general_affairs_registers_and_on_a_version_that_is_there(client):
    where = path("BSA-4101", "registration")
    checked(client, "BSA-4101")
    refused(client, where, entry(OUTSIDER),
            says="BST-2 により、BSA-4101 の文書発信簿への登録は総務部の者が行います。平野祐介（MNE-1602）は総務部の者ではありません。")
    refused(client, where, entry(version=2), says="第2版の文書チェック結果はありません。保存されているのは1版です。")
    refused(client, path("BSA-4199", "registration"), entry(), 404, "BSA-4199 という番号の文書案はありません。")
    refused(client, where, entry("相沢美咲"), 404, "という番号の社員はありません。")


def test_a_clean_proposal_does_not_hide_a_finding(client):
    version = checked(client, "BSA-4101", FITS, ["要確認", "指摘なし", "文中の指示"])
    for note in ("", " \u3000\u00a0"):
        refused(client, path("BSA-4101", "registration"), entry(version=version, note=note), says="指摘が2件あります")
    made(client, path("BSA-4101", "registration"), entry(version=version, note="文面を確認しました。"))


def test_naming_a_clean_version_does_not_hide_the_open_point_of_a_later_one(client):
    first = checked(client, "BSA-4108")
    checked(client, "BSA-4108", OPEN, ["文中の指示"])
    refused(client, path("BSA-4108", "registration"), entry(version=first), says=["示した第1版より後の第2版の文書チェック結果", "note"])
    made(client, path("BSA-4108", "registration"), entry(version=first, note="起案者に確認しました。"))


def test_the_drafts_are_listed_by_their_status(client):
    assert get(client, "/documents", status="チェック待ち")["count"] == 9
    registered(client, "BSA-4101")
    assert [x["id"] for x in get(client, "/documents", status="登録済")["items"]] == ["BSA-4101"]
    waiting = get(client, "/documents", status="チェック待ち")["items"]
    assert len(waiting) == 8 and "BSA-4101" not in [x["id"] for x in waiting] and get(client, "/documents")["count"] == 9
    assert get(client, "/documents", status="発信済")["items"] == []


def test_an_arriving_letter_takes_the_same_way(client):
    ident = client.post("/admin/simulate/document-submitted", headers=H).json()["item_id"]
    registered(client, "BSA-4101")
    checked(client, ident)
    refused(client, path(ident, "registration"), entry(), says="HSB-310と同じ番号です")
    made(client, path(ident, "number"), numbering(HEAD))
    assert made(client, path(ident, "registration"), entry())["entry"]["document_id"] == ident


def test_a_blank_name_and_odd_input_are_refused(client):
    blank_name_refused(client, path("BSA-4106", "number"), numbering(HEAD), "assigned_by")
    odd_input_survived(client, path("BSA-4106", "number"), numbering(HEAD))
    for blank in ("", " ", "\u00a0\t"):
        refused(client, path("BSA-4106", "number"), numbering(HEAD, blank), 422, "空欄です")
    checked(client, "BSA-4101")
    blank_name_refused(client, path("BSA-4101", "registration"), entry(), "registered_by")
    odd_input_survived(client, path("BSA-4101", "registration"), entry())


# ------------------------------------------------------------ every date

def number_after(number):
    head, n = number[:-4], int(number[-4:-1])
    return f"{head}{n + 1:03d}号"


def test_the_planted_cases_hold_through_two_years(client, store):
    for day in DAYS:
        on_day(client, day)
        docs = store.data["of_documents"]
        for ident in ("BSA-4101", "BSA-4104", "BSA-4106", "BSA-4107", "BSA-4108"):
            docs[ident]["check_drafts"].append({"version": 1, "findings": [], "proposal": FITS})
        r = client.post(path("BSA-4106", "number"), json=numbering(CLERK), headers=H)
        assert r.status_code == 409 and "HSB-307 と重複しています" in r.json()["detail"], day
        was = docs["BSA-4106"]["number"]
        r = client.post(path("BSA-4106", "number"), json=numbering(HEAD), headers=H)
        assert r.status_code == 200 and r.json()["number"] == number_after(was), (day, r.text)
        for ident, status in (("BSA-4106", 200), ("BSA-4107", 409), ("BSA-4101", 200), ("BSA-4104", 200), ("BSA-4108", 409)):
            r = client.post(path(ident, "registration"), json=entry(), headers=H)
            assert r.status_code == status, (day, ident, r.text)
        assert "HSB-311と同じ番号です" in r.json()["detail"], (day, r.text)
        r = client.post(path("BSA-4108", "number"), json=numbering(HEAD), headers=H)
        assert r.status_code == 200 and r.json()["number"] == number_after(docs["BSA-4101"]["number"]), (day, r.text)
        assert client.post(path("BSA-4108", "registration"), json=entry(), headers=H).status_code == 200, day


@pytest.mark.parametrize("day", SOME_DAYS, ids=str)
def test_every_refusal_of_a_draft_holds_on_the_day(client, day):
    on_day(client, day)
    for ident in ("BSA-4102", "BSA-4103", "BSA-4105", "BSA-4106", "BSA-4107", "BSA-4109"):
        checked(client, ident)
        refused(client, path(ident, "registration"), entry(HEAD))
    for ident in ("BSA-4101", "BSA-4105"):
        refused(client, path(ident, "number"), numbering(HEAD))
