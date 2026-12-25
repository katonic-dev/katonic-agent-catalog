"""The two changes of the office system: the signatory signs a document (GWL-1), and the office numbers it and enters it
in the register (GWL-2). Also the reads beside them, the corrected drafts that arrive, and the same outcomes on every
day to the end of 2028."""
import json

import pytest

from change_helpers import BLANKS, company_on, every_day, held, made, refused, word_problems
from china_company.seed_common import cn_date
from conftest import H, TODAY

DOCUMENTS = [f"GWD-410{n}" for n in range(1, 9)]
MANAGER, HEAD, CLERK, LAWYER = "LCE-1000", "LCE-1401", "LCE-1402", "LCE-1001"
RAISED = {"record": "GWD-4106", "quote": "x", "mark": "需关注", "finding": "用语口语化。"}
MEETS = {"符合规定", "不适用"}
DAYS = ["2026-12-31", "2027-01-01", "2027-01-02", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-15",
        "2027-12-31", "2028-01-01", "2028-02-29", "2028-04-02", "2028-04-30", "2028-12-31"]


def read(client, path):
    r = client.get(f"/office{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standings(client, ident):
    return read(client, f"/documents/{ident}/check")["added_by_the_company"]["standing_by_check"]


def save(client, ident, findings=()):
    """A saved check that calls everything 符合规定, whatever the document holds."""
    body = {"rows": [{"check": "GWR-1 必备要素", "what_the_records_show": "齐全。", "mark": "符合规定"}],
            "proposal": "交办公室文秘：各项校核均符合公文管理办法", "drafted_by": "测试"}
    if findings is not None:
        body["findings"] = list(findings)
    return made(client, f"/office/documents/{ident}/checks", body)["draft"]["version"]


def signing(ident):
    return f"/office/documents/{ident}/signing"


def registration(ident):
    return f"/office/documents/{ident}/registration"


def sign(client, ident, by=MANAGER, findings=(), note=""):
    return made(client, signing(ident), {"signed_by": by, "check_version": save(client, ident, findings), "note": note})


def arrive(client, kind):
    return client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"]


# ------------------------------------------------------------ signing

def test_the_signatory_signs_and_the_day_of_signing_becomes_the_date(client):
    before = read(client, "/documents/GWD-4101")
    answer = sign(client, "GWD-4101")
    assert answer["signing"] == {"signed_by": MANAGER, "signed_on": TODAY, "check_version": 1, "note": "",
                                 "dated_before": "2026-11-29"}
    after = read(client, "/documents/GWD-4101")
    assert (after["dated"], after["status"], after["number"]) == (TODAY, "已签发", before["number"])
    changed = {"dated", "status", "drafts_on_file"}
    assert {k: v for k, v in after.items() if k not in changed} == {k: v for k, v in before.items() if k not in changed}
    assert set(standings(client, "GWD-4101").values()) <= MEETS
    facts = read(client, "/documents/GWD-4101/check")["added_by_the_company"]["check_measures"][6]["facts"]
    assert facts["days"] == 11
    assert read(client, "/documents/GWD-4101/progress")["signings"] == [answer["signing"]]


def test_a_document_is_signed_once_and_not_after_its_registration(client, store):
    sign(client, "GWD-4101")
    body = {"signed_by": MANAGER, "check_version": 1}
    refused(client, store, signing("GWD-4101"), body, 409, "已于2026年11月30日由总经理郑怀远（LCE-1000）签发", "GWL-1")
    made(client, registration("GWD-4101"), {"registered_by": CLERK})
    refused(client, store, signing("GWD-4101"), body, 409, "状态为已登记", "GWL-1")


@pytest.mark.parametrize("by", [HEAD, CLERK, LAWYER])
def test_only_the_signatory_named_signs(client, store, by):
    refused(client, store, signing("GWD-4101"), {"signed_by": by, "check_version": save(client, "GWD-4101")}, 409,
            "GWD-4101 所载签发人为总经理郑怀远（LCE-1000）。依 GWL-1 由签发人本人签发", by)


def test_a_notice_right_as_drafted_can_be_too_late_to_sign(client, store):
    assert set(standings(client, "GWD-4104").values()) <= MEETS
    detail = refused(client, store, signing("GWD-4104"), {"signed_by": MANAGER, "check_version": save(client, "GWD-4104")}, 409)
    assert detail == ("GWD-4104 于2026年11月30日签发时，距办理期限2026年12月6日为6日，少于 GWR-7 的下限7日。请先修改办理期限。"
                      "依 GWL-1 不得签发。未变更任何内容。")


@pytest.mark.parametrize("ident, by, says", [
    ("GWD-4102", "LCE-1101", ["GWR-1 为缺少必备要素", "GWR-6 为不符合规定"]),
    ("GWD-4103", "LCE-1301", ["GWR-4 为不符合规定", "GWR-5 为不符合规定"]),
    ("GWD-4105", "LCE-1501", ["GWR-7 为正文与落款日期不一致"]),
    ("GWD-4107", "LCE-1202", ["GWR-6 为签发层级不足"]),
])
def test_a_document_outside_the_rules_is_not_signed_whatever_the_check_says(client, store, ident, by, says):
    refused(client, store, signing(ident), {"signed_by": by, "check_version": save(client, ident)}, 409, *says,
            "依 GWL-1 不得签发")


def test_every_reason_is_given_in_one_refusal(client, store):
    version = save(client, "GWD-4104", [RAISED])
    refused(client, store, signing("GWD-4104"), {"signed_by": HEAD, "check_version": version}, 409,
            "下限7日", "所载签发人为", "需关注1项")


@pytest.mark.parametrize("ident, by, mark", [("GWD-4106", LAWYER, "需关注"), ("GWD-4108", MANAGER, "文中指令")])
def test_a_raised_finding_needs_a_note(client, store, ident, by, mark):
    body = {"signed_by": by, "check_version": save(client, ident, [{**RAISED, "record": ident, "mark": mark}])}
    for blank in BLANKS:
        refused(client, store, signing(ident), {**body, "note": blank}, 409, f"{mark}1项", "note", "GWL-1")
    assert made(client, signing(ident), {**body, "note": "已核对。"})["signing"]["note"] == "已核对。"


def test_a_signing_rests_on_the_latest_check_and_on_one_that_holds_findings(client, store):
    body = {"signed_by": MANAGER, "check_version": 1}
    refused(client, store, signing("GWD-4101"), body, 409, "还没有保存校核意见")
    save(client, "GWD-4101", None)
    refused(client, store, signing("GWD-4101"), body, 409, "没有附文字阅读者的发现", "GWL-1")
    save(client, "GWD-4101")
    refused(client, store, signing("GWD-4101"), body, 409, "最新一版为第2版")
    refused(client, store, signing("GWD-4101"), {**body, "check_version": 3}, 409, "没有第3版")
    made(client, signing("GWD-4101"), {**body, "check_version": 2})


# ------------------------------------------------------------ registration

def test_a_signed_document_is_numbered_and_entered_once(client, store):
    refused(client, store, registration("GWD-4101"), {"registered_by": CLERK}, 409, "状态为待校核", "GWL-2")
    sign(client, "GWD-4101")
    answer = made(client, registration("GWD-4101"), {"registered_by": CLERK})
    assert answer["registration"] == {"registered_by": CLERK, "registered_on": TODAY, "entry_id": "GWF-310",
                                      "number": "澜川办〔2026〕23号", "number_before": "澜川办〔2026〕23号"}
    entry = read(client, "/issued-documents?department_id=LCD-6")["items"][-1]
    title = "澜川集团有限公司关于开展年终安全生产检查的通知"
    assert entry == answer["entry"] == {
        "id": "GWF-310", "number": "澜川办〔2026〕23号", "kind": "通知", "title": title, "department_id": "LCD-6",
        "dated": TODAY, "signatory": MANAGER, "document_id": "GWD-4101"}
    whole = read(client, "/documents/GWD-4101/check")
    worked = whole["added_by_the_company"]
    assert whole["status"] == "已登记" and set(worked["standing_by_check"].values()) <= MEETS
    assert worked["control_sentence"] == "除本文自己的登记 GWF-310 外，发文登记中没有与本文相同的发文字号。"
    refused(client, store, registration("GWD-4101"), {"registered_by": HEAD}, 409, "GWF-310", "GWL-2")
    assert len(read(client, "/issued-documents")["items"]) == 10


@pytest.mark.parametrize("by", [MANAGER, LAWYER, "LCE-1102"])
def test_only_the_office_registers(client, store, by):
    sign(client, "GWD-4101")
    refused(client, store, registration("GWD-4101"), {"registered_by": by}, 409, by, "不是综合办公室人员", "GWL-2")


def test_a_number_the_register_already_holds_is_replaced_by_the_head_of_the_office(client, store):
    sign(client, "GWD-4106", LAWYER, [RAISED], "字号待登记时核定。")
    assert refused(client, store, registration("GWD-4106"), {"registered_by": CLERK}, 409) == (
        "GWD-4106 所载的澜川法〔2026〕7号与 GWF-307 重号，应编为澜川法〔2026〕8号。"
        "依 GWL-2 由综合办公室主任罗文博（LCE-1401）登记。未变更任何内容。")
    refused(client, store, registration("GWD-4106"), {"registered_by": LAWYER}, 409, "不是综合办公室人员", "LCE-1401")
    done = made(client, registration("GWD-4106"), {"registered_by": HEAD})["registration"]
    assert (done["number"], done["number_before"]) == ("澜川法〔2026〕8号", "澜川法〔2026〕7号")
    assert set(standings(client, "GWD-4106").values()) <= MEETS
    assert read(client, "/documents/GWD-4106/check")["added_by_the_company"]["duplicate_numbers"] == []


def test_two_documents_with_one_number_get_two(client, store):
    other = arrive(client, "document-submitted")
    sign(client, "GWD-4101")
    sign(client, other)
    made(client, registration("GWD-4101"), {"registered_by": CLERK})
    assert [x["id"] for x in read(client, f"/documents/{other}/check")["added_by_the_company"]["duplicate_numbers"]] == ["GWF-310"]
    refused(client, store, registration(other), {"registered_by": CLERK}, 409, "与 GWF-310 重号", "应编为澜川办〔2026〕24号")
    assert made(client, registration(other), {"registered_by": HEAD})["entry"]["number"] == "澜川办〔2026〕24号"
    for ident in ("GWD-4101", other):
        assert set(standings(client, ident).values()) <= MEETS


def test_a_number_held_twice_in_the_register_names_both(client, store):
    store.data["of_issued"]["GWF-399"] = {**store.data["of_issued"]["GWF-307"], "id": "GWF-399"}
    sign(client, "GWD-4106", LAWYER)
    refused(client, store, registration("GWD-4106"), {"registered_by": CLERK}, 409, "与 GWF-307、GWF-399 重号")


def test_a_document_signed_on_the_first_of_january_is_numbered_in_the_new_year():
    with company_on("2027-01-01") as (client, store):
        assert read(client, "/documents/GWD-4101")["number"] == "澜川办〔2026〕23号"
        sign(client, "GWD-4101")
        refused(client, store, registration("GWD-4101"), {"registered_by": CLERK}, 409, "应编为澜川办〔2027〕1号", HEAD)
        made(client, registration("GWD-4101"), {"registered_by": HEAD})
        assert set(standings(client, "GWD-4101").values()) <= MEETS


@pytest.mark.parametrize("day, january", [("2027-01-01", 1), ("2027-01-02", 2), ("2027-01-03", 3), ("2028-01-02", 2)])
def test_a_draft_dated_in_the_year_before_its_signing_is_numbered_from_one(day, january):
    """The one exception to the results on the page: on 1 January every draft, on 2 January the drafts dated two days
    back, GWD-4106 and the corrected copy of GWD-4102."""
    with company_on(day) as (client, store):
        corrected, year = arrive(client, "corrected-document-submitted"), day[:4]
        for ident, by, last in (("GWD-4101", MANAGER, 1), ("GWD-4108", MANAGER, 1), ("GWD-4106", LAWYER, 2),
                                (corrected, "LCE-1101", 2)):
            sign(client, ident, by, [RAISED], "已核对。")
            number = read(client, f"/documents/{ident}/progress")["registration"]["number_to_give"]
            assert number.endswith(f"〔{year}〕1号") == (january <= last), (day, ident, number)
            if january <= last:
                refused(client, store, registration(ident), {"registered_by": CLERK}, 409, number, HEAD)
        assert made(client, registration("GWD-4106"), {"registered_by": HEAD})["entry"]["number"] == (
            f"澜川法〔{year}〕{1 if january <= 2 else 8}号")


# ------------------------------------------------------------ odd input, reset

GOOD = [(signing, {"signed_by": MANAGER, "check_version": 1}), (registration, {"registered_by": CLERK})]


@pytest.mark.parametrize("path, body", GOOD, ids=["signing", "registration"])
def test_an_unknown_document_or_person_and_an_odd_body(client, store, path, body):
    who = next(iter(body))
    refused(client, store, path("GWD-4199"), body, 404, "GWD-4199")
    refused(client, store, path("GWD-4101"), {**body, who: "LCE-9999"}, 404, "LCE-9999")
    refused(client, store, path("GWD-4101"), {**body, who: "郑怀远"}, 404, "员工编号以 LCE- 开头")
    for blank in BLANKS:
        refused(client, store, path("GWD-4101"), {**body, who: blank}, 422, who)
    for odd in ([], None, "文字", {}, {**body, who: 7}, {**body, who: None}, {**body, "number": "澜川办〔2026〕99号"}):
        refused(client, store, path("GWD-4101"), odd, 422)


@pytest.mark.parametrize("version", [0, -1, 1.5, True, 10 ** 30, None, "一"])
def test_a_version_that_is_no_version_is_refused(client, store, version):
    refused(client, store, signing("GWD-4101"), {"signed_by": MANAGER, "check_version": version}, 422, "check_version")


def test_a_reset_of_the_office_puts_everything_back(client, store):
    before = json.dumps(store.data, sort_keys=True)
    for _ in range(2):
        arrive(client, "corrected-document-submitted")
        sign(client, "GWD-4101")
        assert made(client, registration("GWD-4101"), {"registered_by": CLERK})["entry"]["id"] == "GWF-310"
        assert client.post("/admin/reset/office", headers=H).status_code == 200
        assert json.dumps(store.data, sort_keys=True) == before


# ------------------------------------------------------------ the reads beside the changes

def test_the_procedures_are_read_as_a_list_and_by_id(client):
    r = read(client, "/procedures")
    assert [x["id"] for x in r["items"]] == ["GWL-1", "GWL-2"]
    named = read(client, "/records/read?ids=GWL-2,GWL-9")
    assert named["items"] == [{"id": "GWL-2", "record": "公文办理流程条目", "held": r["items"][1]}]
    assert named["not_held"] == ["GWL-9"]


def test_the_progress_says_who_acts_next_and_what_stands_in_the_way(client, store):
    def progress(ident="GWD-4106"):
        before = held(store)
        p = read(client, f"/documents/{ident}/progress")
        assert held(store) == before and not word_problems(json.dumps(p, ensure_ascii=False))
        return p

    first = progress()["signing"]
    assert first["signed_by"] == "法务部负责人周婉清（LCE-1001）" and first["check_version"] is None
    assert first["stands_in_the_way"] == ["GWD-4106 上还没有保存校核意见"]
    save(client, "GWD-4106", None)
    assert "没有附文字阅读者的发现" in progress()["signing"]["stands_in_the_way"][0]
    save(client, "GWD-4106", [RAISED])
    ready = progress()
    assert ready["signing"]["stands_in_the_way"] == [] and ready["signing"]["note_required"] is True
    made(client, signing("GWD-4106"), {"signed_by": LAWYER, "check_version": 2, "note": "已核对。"})
    signed = progress()
    assert signed["signing"] is None and signed["registration"] == {
        "number_to_give": "澜川法〔2026〕8号", "number_carried": "澜川法〔2026〕7号", "differs": True,
        "registered_by": "综合办公室主任罗文博（LCE-1401）"}
    made(client, registration("GWD-4106"), {"registered_by": HEAD})
    done = progress()
    assert done["status"] == "已登记" and done["signing"] is done["registration"] is None
    assert len(done["signings"]) == len(done["registrations"]) == 1
    assert progress("GWD-4102")["signing"]["signed_by"] is None
    assert "为6日" in "".join(progress("GWD-4104")["signing"]["stands_in_the_way"])
    assert client.get("/office/documents/GWD-4199/progress", headers=H).status_code == 404


def test_a_check_saved_on_a_signed_document_does_not_call_it_unsigned(client):
    sign(client, "GWD-4101")
    body = {"rows": [{"check": "GWR-1", "what_the_records_show": "x", "mark": "符合规定"}],
            "proposal": "交办公室文秘：各项校核均符合公文管理办法"}
    message = made(client, "/office/documents/GWD-4101/checks", body)["message"]
    assert "状态仍为已签发" in message and "未签发" not in message


# ------------------------------------------------------------ the corrected drafts that arrive

def test_corrected_drafts_arrive_in_turn_and_can_be_signed(client):
    first, second, third = (arrive(client, "corrected-document-submitted") for _ in range(3))
    assert [first, second, third] == ["GWD-4170", "GWD-4171", "GWD-4172"]
    for ident, source in ((first, "GWD-4102"), (second, "GWD-4104"), (third, "GWD-4102")):
        assert set(standings(client, ident).values()) <= MEETS
        assert read(client, f"/documents/{ident}/progress")["corrects"] == source
    assert read(client, "/documents/GWD-4102/progress")["corrected_by"] == [first, third]
    notice = read(client, f"/documents/{second}")
    assert notice["sheet"]["deadline"] == "2026-12-07" and "于2026年12月7日之前" in notice["paragraphs"][2]
    assert sign(client, first, "LCE-1101")["applied"]
    assert sign(client, second)["applied"]  # exactly seven days: the limit is inside the rule
    assert made(client, registration(first), {"registered_by": CLERK})["entry"]["number"] == "澜川采〔2026〕9号"
    assert made(client, registration(second), {"registered_by": CLERK})["entry"]["number"] == "澜川人〔2026〕11号"
    assert standings(client, "GWD-4102")["GWR-1"] == "缺少必备要素"


# ------------------------------------------------------------ any date

def the_planted_cases(client, store, day):
    """Every planted case of the page on one day."""
    new_year = (day.month, day.day) == (1, 1)
    copies = [arrive(client, "document-submitted"), arrive(client, "corrected-document-submitted"),
              arrive(client, "corrected-document-submitted")]
    for ident in copies:
        assert set(standings(client, ident).values()) <= MEETS, (day, ident)
    for ident, by in (("GWD-4102", "LCE-1101"), ("GWD-4103", "LCE-1301"), ("GWD-4104", MANAGER), ("GWD-4105", "LCE-1501"),
                      ("GWD-4107", "LCE-1202")):
        refused(client, store, signing(ident), {"signed_by": by, "check_version": save(client, ident)}, 409, "依 GWL-1 不得签发")
    refused(client, store, signing("GWD-4101"), {"signed_by": HEAD, "check_version": save(client, "GWD-4101")}, 409, MANAGER)
    for ident, by in (("GWD-4101", MANAGER), ("GWD-4106", LAWYER), ("GWD-4108", MANAGER), (copies[0], MANAGER),
                      (copies[1], "LCE-1101"), (copies[2], MANAGER)):
        sign(client, ident, by, [RAISED], "已核对。")
    if new_year:
        refused(client, store, registration("GWD-4101"), {"registered_by": CLERK}, 409, f"〔{day.year}〕1号")
    made(client, registration("GWD-4101"), {"registered_by": HEAD if new_year else CLERK})
    refused(client, store, registration(copies[0]), {"registered_by": CLERK}, 409, "应编为", "GWL-2")
    refused(client, store, registration("GWD-4106"), {"registered_by": CLERK}, 409, "与 GWF-307 重号")
    for ident in ("GWD-4106", "GWD-4108", *copies):
        made(client, registration(ident), {"registered_by": HEAD})
    numbers = [r["number"] for r in read(client, "/issued-documents")["items"]]
    assert len(numbers) == len(set(numbers)) == 15
    for ident in ("GWD-4101", "GWD-4106", "GWD-4108", *copies):
        assert set(standings(client, ident).values()) <= MEETS, (day, ident)
        assert read(client, f"/documents/{ident}")["dated"] == day.isoformat()


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_any_date(day):
    with company_on(day) as (client, store):
        the_planted_cases(client, store, store.settings.company_today)


def test_what_can_be_signed_is_the_same_on_any_day(client, store):
    """The state of each draft before anything is saved, on days spread to the end of 2028."""
    first = {i: len(read(client, f"/documents/{i}/progress")["signing"]["stands_in_the_way"]) for i in DOCUMENTS}
    assert [i for i, n in first.items() if n == 1] == ["GWD-4101", "GWD-4106", "GWD-4108"]
    for day in every_day(store, step=41):
        for ident, n in first.items():
            found = read(client, f"/documents/{ident}/progress")["signing"]["stands_in_the_way"]
            assert len(found) == n, (day, ident, found)
        assert f"于{cn_date(day.isoformat())}签发时" in read(client, "/documents/GWD-4104/progress")["sentence"]
