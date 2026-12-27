"""The pieces every change made by a named member of staff shares (systems/action_shared.py), and the checks the tests of
those changes share (change_checks.py)."""
import copy

import pytest
from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from change_checks import BLANKS, SOME_DAYS, held, on_day, put_back, refused, every_day, well_worded
from conftest import H
from japan_company.seed import build_all
from japan_company.systems.action_shared import (Note, StaffId, VersionNumber, Words, acted, applied, head_of, nothing,
                                                 note_for_open_points, only_department, only_person, open_points,
                                                 refuse, saved_version, staff_or_404, tidy, who)

WORDS_FOR_NOTHING = ("変更", "記録", "決定", "送信", "記帳", "手配", "登録", "保存")


class Body(BaseModel):
    by: StaffId = "MNE-1601"
    reason: Words = "理由"
    note: Note = ""
    version: VersionNumber = 1


def refusal(call, *args) -> HTTPException:
    with pytest.raises(HTTPException) as caught:
        call(*args)
    well_worded(caught.value.detail)
    return caught.value


@pytest.mark.parametrize("blank", BLANKS + ("\u200b \u3164", "\x00"))
def test_a_blank_is_no_name_and_no_reason_and_an_empty_note(blank):
    for field in ("by", "reason"):
        with pytest.raises(ValidationError, match="空欄です"):
            Body(**{field: blank})
    assert Body(note=blank).note == "" and tidy(blank) == ""


def test_half_of_a_surrogate_pair_is_refused_in_every_text():
    for field in ("by", "reason", "note"):
        with pytest.raises(ValidationError, match="文字として読めない"):
            Body(**{field: "MNE-1601\ud800"})


def test_a_number_is_read_with_spaces_around_it_or_in_small_letters():
    assert Body(by="\u3000mne-1601\u00a0").by == "MNE-1601"
    assert Body(reason=" 二行の\n理由 ").reason == "二行の\n理由" and tidy(None) == ""


@pytest.mark.parametrize("version", [0, -1, True, "1", 1.5, None, 10000, 10 ** 30])
def test_a_version_is_a_whole_number_from_one(version):
    with pytest.raises(ValidationError):
        Body(version=version)


def test_a_refusal_gives_the_reason_and_ends_by_saying_that_nothing_was_done():
    for done in WORDS_FOR_NOTHING:
        for reason in ("期限を過ぎています", "期限を過ぎています。"):
            e = refuse(reason, done)
            assert e.status_code == 409 and e.detail == f"期限を過ぎています。何も{done}していません。"
    assert nothing("記帳") == "何も記帳していません。"


def test_a_member_of_staff_is_found_by_number_and_not_by_name(store):
    person = staff_or_404(store.data, " mne-1601 ", "変更")
    assert who(person) == "大西正樹（MNE-1601）"
    for ident in ("MNE-9999", "大西正樹", "MND-7", "\u00a0"):
        e = refusal(staff_or_404, store.data, ident, "変更")
        assert e.status_code == 404 and "という番号の社員はありません。" in e.detail and e.detail.endswith("何も変更していません。")


def test_only_the_person_or_the_department_a_rule_names_may_act(store):
    d = store.data
    head, clerk, buyer = head_of(d, "MND-3"), staff_or_404(d, "MNE-1203", "記帳"), staff_or_404(d, "MNE-1602", "記帳")
    assert head["id"] == "MNE-1201"
    assert only_person(head, head, "SSN-5101 の精算の取消", "SST-4", "変更") is None
    assert refusal(only_person, clerk, head, "SSN-5101 の精算の取消", "SST-4", "変更").detail == (
        "SST-4 により、SSN-5101 の精算の取消は古川雅則（MNE-1201）が行います。村瀬健太（MNE-1203）は行えません。"
        "何も変更していません。")
    assert only_department(d, clerk, "MND-3", "精算", "SST-3", "記帳") is None
    assert refusal(only_department, d, buyer, "MND-3", "精算", "SST-3", "記帳").detail == (
        "SST-3 により、精算は経理部の者が行います。平野祐介（MNE-1602）は経理部の者ではありません。何も記帳していません。")


def test_every_department_has_a_head_the_registry_holds(store):
    for ident in store.data["rg_departments"]:
        assert head_of(store.data, ident)["department_id"] == ident


def test_a_change_names_a_version_that_is_saved():
    record = {"id": "RGS-6101", "drafts": [{"version": 1}, {"version": 2}]}
    assert saved_version(record, "drafts", 2, "チェック結果", "変更") is record["drafts"][1]
    e = refusal(saved_version, record, "drafts", 3, "チェック結果", "変更")
    assert e.status_code == 409 and e.detail == (
        "RGS-6101 に第3版のチェック結果はありません。保存されているのは2版です。何も変更していません。")
    assert "まだ1件も保存されていません。" in refusal(saved_version, {"id": "RGS-6101"}, "drafts", 1, "チェック結果", "変更").detail


def test_a_version_or_a_later_one_with_a_finding_to_settle_needs_a_note():
    clean = {"version": 1, "proposal": "起案者へ回付：各項目は稟議規程に適合しています", "findings": [{"mark": "指摘なし"}]}
    said = {"version": 1, "proposal": "起案者へ回付：文面に要確認の指摘があります"}
    marked = {**clean, "findings": [{"mark": "要確認"}, {"mark": "文中の指示"}, {"mark": "指摘なし"}]}
    assert [open_points(v) for v in (clean, said, marked, {"version": 1, "findings": None})] == [0, 1, 2, 0]
    def asked(*versions, named=1, note=""):
        record = {"id": "RGS-6101", "drafts": [{**v, "version": n} for n, v in enumerate(versions, 1)]}
        return record, "drafts", record["drafts"][named - 1], note, "チェック結果", "変更"

    assert note_for_open_points(*asked(clean)) is None
    assert note_for_open_points(*asked(marked, note="起案者に確認した。")) is None
    assert note_for_open_points(*asked(clean, marked, note="起案者に確認した。")) is None
    assert note_for_open_points(*asked(marked, clean, named=2)) is None  # a check made after the finding
    for versions, says in (((said,), "第1版のチェック結果には、文面の確認が必要な指摘が1件あります。"),
                           ((marked, clean), "第1版のチェック結果には、文面の確認が必要な指摘が2件あります。"),
                           ((clean, clean, marked), "示した第1版より後の第3版のチェック結果には、文面の確認が必要な指摘が2件あります。"),
                           ((said, clean, marked), "第1版および第3版のチェック結果には、文面の確認が必要な指摘が3件あります。")):
        e = refusal(note_for_open_points, *asked(*versions, note="\u3000"))
        assert e.status_code == 409 and e.detail.startswith(says)
        assert e.detail.endswith("note に書いてください。何も変更していません。")


def test_an_act_is_recorded_with_the_person_and_the_company_date(client, store):
    before = copy.deepcopy(store.data)
    person = staff_or_404(store.data, "MNE-1601", "記録")
    assert acted(store, person) == {"by": "MNE-1601", "by_name": "大西正樹（MNE-1601、購買部長）", "on": "2026-11-30"}
    on_day(client, "2028-02-29")
    assert acted(store, person)["on"] == "2028-02-29"
    on_day(client, "2026-11-30")
    assert store.data == before


def test_the_answer_of_a_change_says_that_it_was_made():
    assert applied("記録しました。", request_id="RGS-6101") == {
        "applied": True, "kind": "change", "request_id": "RGS-6101", "message": "記録しました。"}


# ---------------------------------------------------------------- the checks the tests share

def test_the_days_a_case_is_held_to():
    days = every_day()
    assert len(days) == 738 and (days[0].isoformat(), days[-1].isoformat()) == ("2026-12-25", "2028-12-31")
    assert len(set(SOME_DAYS)) == len(SOME_DAYS)


def test_the_company_can_be_given_another_date_and_its_records_put_back(client, store):
    on_day(client, SOME_DAYS[-1])
    assert store.data == build_all(SOME_DAYS[-1])
    was = held(client)
    store.data["ap_requests"].clear()
    store.counters["ringi"] = 1
    put_back(client, was)
    assert store.data == build_all(SOME_DAYS[-1]) and "ringi" not in store.counters


def test_the_check_of_a_refusal_catches_one_that_is_not_refused(client):
    refused(client, "/approval/requests/RGS-6199/checks", {"rows": [
        {"rule": "RGK-1", "what_the_records_show": "x", "mark": "適合"}],
        "proposal": "起案者へ回付：各項目は稟議規程に適合しています"}, 404, "RGS-6199")
    body = {"rows": [{"rule": "RGK-1", "what_the_records_show": "x", "mark": "適合"}],
            "proposal": "起案者へ回付：各項目は稟議規程に適合しています"}
    with pytest.raises(AssertionError):
        refused(client, "/approval/requests/RGS-6101/checks", body)
    assert client.get("/approval/requests/RGS-6101/checks", headers=H).json()["count"] == 1
