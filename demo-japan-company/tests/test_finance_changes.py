"""The three changes of the finance system: an expense claim approved or returned, an approved claim booked and marked
settled, and a settlement reversed with a contra entry. Each planted case with its right answer, each refusal with its
figure and the unchanged data, the limits, a second call, the journal that adds up, the advance, and the same cases on
other company dates. The line of a finding in a saved check: each form it takes, each it refuses, and the decision,
which reads none."""
import json
from pathlib import Path

import pytest

from change_checks import (BLANKS, SOME_DAYS, blank_name_refused, every_day, held, made, odd_input_survived, on_day, put_back,
                           reads_change_nothing, refused, store_of)
from conftest import H

CLEAN = "経理担当へ回付：各明細は経費精算規程の範囲内です"
TO_SETTLE = "経理担当へ回付：文面に要確認の指摘があります"
# Who approves each claim that can be approved, and whether its saved check leaves a point to settle in words.
APPROVABLE = {"SSN-5101": ("MNE-1601", False), "SSN-5103": ("MNE-1901", False), "SSN-5106": ("MNE-1902", True),
              "SSN-5107": ("MNE-1602", True), "SSN-5110": ("MNE-1501", True)}
# The claims nobody can approve: who SSK-8 names, and the figures the refusal gives.
NOT_APPROVABLE = {
    "SSN-5102": ("MNE-1901", ("事前承認なし（SSK-5）", "証憑なし（SSK-1）", "理由なし（SSK-5）")),
    "SSN-5104": ("MNE-1902", ("SN-004417", "SSN-5001 第1行", "（SSK-6）")),
    "SSN-5105": ("MNE-1601", ("SN-004610", "TK-30297", "記載事項の不備（SSK-2）")),
    "SSN-5108": ("MNE-1902", ("申請額19,800円と証憑の合計18,700円の差は1,100円です", "金額不一致（SSK-3）")),
    "SSN-5109": ("MNE-1901", ("上限22,000円を2,200円超えています", "精算期限の7日を2日超えています", "（SSK-7）")),
}
READS = ("/finance/expense-procedures", "/finance/journal", "/finance/claims", "/finance/claims/SSN-5101/review",
         "/finance/records/read?ids=SST-1,SNK-601,SWK-701,SSN-5101")


def path(ident, act="decision"):
    return f"/finance/claims/{ident}/{act}"


def get(client, where):
    r = client.get("/finance" + where, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def status(client, ident):
    return get(client, f"/claims/{ident}")["status"]


def worked(client, ident):
    return get(client, f"/claims/{ident}/review")["added_by_the_company"]


def checked(client, ident, open_point=False, proposal=None):
    """Saves a check of the claim, as an agent does, and returns its version."""
    body = {"rows": [{"item": "第1行", "what_the_records_show": "照合の結果。", "source": ident, "mark": "規程内"}],
            "proposal": proposal or (TO_SETTLE if open_point else CLEAN),
            "findings": [{"record": ident, "quote": "引用", "mark": "要確認" if open_point else "指摘なし", "finding": "説明。"}]}
    return made(client, path(ident, "reviews"), body, kind="draft")["draft"]["version"]


def decision(by, version, outcome="承認", note=""):
    return {"decided_by": by, "outcome": outcome, "review_version": version, "note": note}


def approved(client, ident="SSN-5101", by="MNE-1601"):
    return made(client, path(ident), decision(by, checked(client, ident)))


def settled(client, ident="SSN-5101", by="MNE-1601"):
    approved(client, ident, by)
    return made(client, path(ident, "settlement"), {"settled_by": "MNE-1203"})["entry"]


REVERSE = {"reversed_by": "MNE-1201", "reason": "費目の誤りを確認したため。"}


def arrived(client, kind="advance-claim-submitted"):
    return client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"]


def the_journal_adds_up(client):
    """Every entry balances, and the totals the read gives are those of its rows."""
    read = get(client, "/journal")
    for e in read["items"]:
        for side, total in (("借方", "debit_total"), ("貸方", "credit_total")):
            assert e[total] == sum(x["amount"] for x in e["lines"] if x["side"] == side)
        assert e["debit_total"] == e["credit_total"] and all(x["amount"] > 0 for x in e["lines"])
    rows = [x for e in read["items"] for x in e["lines"]]
    for t in read["totals"]:
        assert t["debit"] == sum(x["amount"] for x in rows if x["account"] == t["account"] and x["side"] == "借方")
        assert t["credit"] == sum(x["amount"] for x in rows if x["account"] == t["account"] and x["side"] == "貸方")
        assert t["balance"] == t["debit"] - t["credit"]
    assert read["debit_total"] == read["credit_total"] == sum(e["debit_total"] for e in read["items"])
    return {t["account"]: t["balance"] for t in read["totals"]}


# ---------------------------------------------------------------- the procedures and the reads

def test_the_procedures_are_a_set_of_their_own_and_read_by_number(client):
    read = get(client, "/expense-procedures")
    assert [r["id"] for r in read["items"]] == ["SST-1", "SST-2", "SST-3", "SST-4"]
    assert read["sentence"] == "経費精算手続は4条で、SST-1 から SST-4 です。"
    assert get(client, "/journal") == {"demo_data": True, "count": 0, "items": [], "totals": [], "debit_total": 0,
                                       "credit_total": 0, "sentence": "条件に合う仕訳はありません。"}
    settled(client)
    named = get(client, "/records/read?ids=SST-3, SNK-601, SWK-701, SWK-799")
    assert [(x["id"], x["record"]) for x in named["items"]] == [
        ("SST-3", "経費精算手続"), ("SNK-601", "承認記録"), ("SWK-701", "仕訳")]
    assert named["not_held"] == ["SWK-799"]
    reads_change_nothing(client, *READS)


# ---------------------------------------------------------------- approve or return

@pytest.mark.parametrize("ident", sorted(APPROVABLE))
def test_a_claim_within_the_rules_is_approved_by_the_one_person_the_rules_name(client, ident):
    by, open_point = APPROVABLE[ident]
    version = checked(client, ident, open_point)
    if open_point:
        refused(client, path(ident), decision(by, version), says=("確認が必要な指摘が1件", "note"))
    note = "申請者に参加者と取引内容を確認した。" if open_point else ""
    answer = made(client, path(ident), decision(by, version, note=note))
    assert answer["status"] == status(client, ident) == "承認済" and by in answer["message"]
    record = worked(client, ident)["decision"]
    assert record == answer["decision"] and record["id"] == "SNK-601"
    assert (record["claim_id"], record["outcome"], record["by"], record["on"], record["review_version"], record["note"]) == (
        ident, "承認", by, "2026-11-30", version, note)
    refused(client, path(ident), decision(by, version, note=note), says=f"{ident} は承認済です")
    refused(client, path(ident), decision(by, version, "差戻し", "理由。"), says=f"{ident} は承認済です")
    assert [c["id"] for c in get(client, "/claims?status=承認済")["items"]] == [ident]


def test_the_claim_itself_is_kept_as_submitted_but_for_its_status(client):
    before = get(client, "/claims/SSN-5101")
    settled(client)
    after = get(client, "/claims/SSN-5101")
    assert after["status"] == "精算済"
    assert {**after, "status": 0, "drafts_on_file": 0} == {**before, "status": 0, "drafts_on_file": 0}


@pytest.mark.parametrize("ident, wrong, right", [
    ("SSN-5101", "MNE-1602", "大西正樹（MNE-1601）"), ("SSN-5101", "MNE-1603", "大西正樹（MNE-1601）"),
    ("SSN-5101", "MNE-1201", "大西正樹（MNE-1601）"), ("SSN-5101", "MNE-1000", "大西正樹（MNE-1601）"),
    ("SSN-5103", "MNE-1902", "土屋英樹（MNE-1901）"), ("SSN-5110", "MNE-1502", "岩崎智子（MNE-1501）")])
def test_nobody_else_approves_not_the_claimant_nor_a_higher_rank(client, ident, wrong, right):
    says = refused(client, path(ident), decision(wrong, checked(client, ident)), says=(right, wrong, "SSK-8", "SST-1"))
    if (ident, wrong) == ("SSN-5101", "MNE-1602"):
        assert says == ("SSN-5101 の申請総額55,500円は所属部長の承認に当たり（SSK-8）、承認者は大西正樹（MNE-1601）です。SST-1 により、"
                        "平野祐介（MNE-1602）は承認できません。何も変更していません。")


@pytest.mark.parametrize("ident", sorted(NOT_APPROVABLE))
def test_a_claim_outside_the_rules_is_approved_by_nobody_even_with_a_clean_check(client, ident):
    by, says = NOT_APPROVABLE[ident]
    refused(client, path(ident), decision(by, checked(client, ident), note="確認した。"), says=says + ("SST-1",))


@pytest.mark.parametrize("ident", sorted(NOT_APPROVABLE) + sorted(APPROVABLE))
def test_every_waiting_claim_can_be_returned_with_a_reason(client, ident):
    by = "MNE-1201" if ident == "SSN-5104" else {**APPROVABLE, **NOT_APPROVABLE}[ident][0]
    version = checked(client, ident)
    refused(client, path(ident), decision(by, version, "差戻し", " \u3000"), says=("理由がありません", "SST-2"))
    answer = made(client, path(ident), decision(by, version, "差戻し", "証憑を確認のうえ再提出してください。"))
    assert answer["status"] == status(client, ident) == "差戻し"
    assert answer["decision"]["note"] == "証憑を確認のうえ再提出してください。"
    for outcome in ("承認", "差戻し"):
        refused(client, path(ident), decision(by, version, outcome, "再度。"), says=f"{ident} は差戻しです")
    refused(client, path(ident, "settlement"), {"settled_by": "MNE-1203"}, says=(f"{ident} は差戻しです", "SST-3"))


def test_who_may_return_a_claim(client):
    version = checked(client, "SSN-5102")
    was = held(client)
    for ident in ("MNE-1901", "MNE-1201", "MNE-1202", "MNE-1203"):
        made(client, path("SSN-5102"), decision(ident, version, "差戻し", "領収書がありません。"))
        put_back(client, was)
    for ident in ("MNE-1903", "MNE-1902", "MNE-1301", "MNE-1000"):
        refused(client, path("SSN-5102"), decision(ident, version, "差戻し", "領収書がありません。"),
                says=("土屋英樹（MNE-1901）又は経理部の者", ident, "SST-2"))


def test_a_duplicate_receipt_is_returned_by_the_head_of_finance_alone(client):
    version = checked(client, "SSN-5104")
    for ident in ("MNE-1902", "MNE-1202", "MNE-1203", "MNE-1903"):
        refused(client, path("SSN-5104"), decision(ident, version, "差戻し", "証憑が重複しています。"),
                says=("SN-004417", "古川雅則（MNE-1201）", ident, "SST-2"))
    made(client, path("SSN-5104"), decision("MNE-1201", version, "差戻し", "証憑が重複しています。"))


def test_a_returned_claim_no_longer_counts_as_a_duplicate_so_the_corrected_one_passes(client, store):
    first, second = arrived(client, "expense-claim-submitted"), arrived(client, "expense-claim-submitted")
    receipts = store.data["fn_claims"]
    receipts[second]["lines"][0]["receipt"]["number"] = receipts[first]["lines"][0]["receipt"]["number"]
    versions = {x: checked(client, x) for x in (first, second)}
    for x, other in ((first, second), (second, first)):
        refused(client, path(x), decision("MNE-1601", versions[x]), says=(f"{other} 第1行", "SSK-6"))
    made(client, path(first), decision("MNE-1201", versions[first], "差戻し", "内容を訂正して再提出してください。"))
    assert worked(client, second)["duplicate_receipts"] == []
    assert [x["elsewhere"] for x in worked(client, first)["duplicate_receipts"]] == [[{"claim": second, "line": 1}]]
    made(client, path(second), decision("MNE-1601", versions[second]))


def test_a_receipt_twice_in_one_claim_keeps_it_from_approval(client, store):
    lines = store.data["fn_claims"]["SSN-5101"]["lines"]
    for field in ("number", "registration_no"):
        lines[1]["receipt"][field] = lines[0]["receipt"][field]
    refused(client, path("SSN-5101"), decision("MNE-1601", checked(client, "SSN-5101")), says="本申請の第2行")


@pytest.mark.parametrize("ident, by", [("SSN-5106", "MNE-1902"), ("SSN-5107", "MNE-1602")])
def test_naming_a_clean_version_does_not_hide_the_open_point_of_a_later_one(client, ident, by):
    first = checked(client, ident)
    checked(client, ident, open_point=True)
    refused(client, path(ident), decision(by, first), says=("示した第1版より後の第2版のチェック結果", "確認が必要な指摘が1件", "note"))
    made(client, path(ident), decision(by, first, note="申請者に確認した。"))


def test_the_refusal_of_a_duplicate_receipt_says_it_once_and_names_the_rule_on_the_fact(client):
    assert refused(client, path("SSN-5104"), decision("MNE-1902", checked(client, "SSN-5104"))) == (
        "SST-1 により、SSN-5104 は承認できません。証憑 SN-004417（株式会社汐杜イン、登録番号 T0990000000301）は本申請の第1行にあり、"
        "同じ証憑がSSN-5001 第1行（精算済、2026年11月16日申請）にもあります（SSK-6）。何も変更していません。")


def test_a_version_that_is_not_saved_is_refused(client):
    body = decision("MNE-1601", 1)
    refused(client, path("SSN-5101"), body, says="まだ1件も保存されていません")
    checked(client, "SSN-5101")
    refused(client, path("SSN-5101"), {**body, "review_version": 2}, says="第2版のチェック結果はありません。保存されているのは1版です")


def test_a_settled_or_an_unknown_claim_is_not_decided(client):
    refused(client, path("SSN-5001"), decision("MNE-1902", 1), says="SSN-5001 は精算済です")
    refused(client, path("SSN-5199"), decision("MNE-1902", 1), 404, "SSN-5199 という番号の経費精算申請はありません。")


@pytest.mark.parametrize("amount, by, wrong", [
    (30000, "MNE-1602", "MNE-1601"), (30001, "MNE-1601", "MNE-1602"),
    (200000, "MNE-1601", "MNE-1020"), (200001, "MNE-1020", "MNE-1601")])
def test_the_level_changes_one_yen_over_the_limit_and_not_on_it(client, store, amount, by, wrong):
    line = store.data["fn_claims"]["SSN-5107"]["lines"][0]
    net = -(-amount * 10 // 11)
    line["amount"] = line["receipt"]["total"] = amount
    line["receipt"]["rates"] = [{"rate": 10, "net": net, "tax": amount - net}]
    version = checked(client, "SSN-5107")
    refused(client, path("SSN-5107"), decision(wrong, version), says=(f"{amount:,}円", by))
    made(client, path("SSN-5107"), decision(by, version))
    entry = made(client, path("SSN-5107", "settlement"), {"settled_by": "MNE-1203"})["entry"]
    assert entry["debit_total"] == amount
    the_journal_adds_up(client)


def test_a_limit_met_exactly_is_approved_and_one_yen_over_is_not(client, store):
    line = store.data["fn_claims"]["SSN-5101"]["lines"][2]
    version = checked(client, "SSN-5101")
    line["amount"] = 6001
    refused(client, path("SSN-5101"), decision("MNE-1601", version), says="上限6,000円を1円超えています")
    line["amount"] = 6000
    made(client, path("SSN-5101"), decision("MNE-1601", version))


def test_an_advance_settled_on_the_last_day_is_approved_and_a_day_later_is_not(client, store):
    ident = arrived(client)
    claim, version = store.data["fn_claims"][ident], checked(client, ident)
    claim["business_ended_on"] = "2026-11-22"
    refused(client, path(ident), decision("MNE-1601", version), says="精算期限の7日を1日超えています")
    claim["business_ended_on"] = "2026-11-23"
    made(client, path(ident), decision("MNE-1601", version))


def test_the_president_does_not_approve_a_claim_of_his_own(client, store):
    store.data["fn_claims"]["SSN-5107"]["claimant"] = "MNE-1000"
    refused(client, path("SSN-5107"), decision("MNE-1000", checked(client, "SSN-5107")), says=("申請者本人", "SST-1"))


# ---------------------------------------------------------------- the line of a finding

def check_body(ident, *lines, category="", mark="指摘なし"):
    """A check with one finding for each line given. A line of ... is left out."""
    findings = [{"record": ident, "quote": "引用", "mark": mark, "finding": "説明。", "category": category,
                 **({} if line is ... else {"line": line})} for line in lines]
    return {"rows": [{"item": "第1行", "what_the_records_show": "照合の結果。", "source": ident, "mark": "規程内"}],
            "proposal": CLEAN, "findings": findings}


def lines_held(client, ident):
    return [f["line"] for f in get(client, f"/claims/{ident}/reviews")["items"][-1]["findings"]]


@pytest.mark.parametrize("line, kept", [
    (1, 1), (3, 3), ("1", 1), (" 2\u00a0", 2), ("\u30001\n", 1), (None, None), (..., None), ("なし", None), (" なし\u3000", None),
    *((blank, None) for blank in BLANKS)])
def test_the_line_of_a_finding_is_kept_as_a_number_or_as_nothing(client, line, kept):
    draft = made(client, path("SSN-5101", "reviews"), check_body("SSN-5101", line), kind="draft")["draft"]
    for held_line in (draft["findings"][0]["line"], *lines_held(client, "SSN-5101")):
        assert held_line == kept and type(held_line) is type(kept)


@pytest.mark.parametrize("line", [
    "第1行", "第一行", "一", "1行", "1、2", "1-2", "1,2", "1 2", "（1）", "1 宿泊費", "行なし", "無", "無し", "null", "１", "01", "+1", "1.0", "1.5",
    "0", "-1", "101", "9" * 5000, "\ud800", 0, -1, 1.0, 1.5, 101, 10 ** 40, True, False, [1], [], {"line": 1}, {}, float("nan"),
    float("inf")])
def test_any_other_line_is_refused_and_nothing_is_saved(client, line):
    was = held(client)
    r = client.post(path("SSN-5101", "reviews"), content=json.dumps(check_body("SSN-5101", 1, line)),
                    headers={**H, "Content-Type": "application/json"})
    detail = r.json()["detail"]
    assert r.status_code == 422 and r.json()["applied"] is False, r.text
    assert detail.startswith("リクエストに誤りがあります。何も保存していません。") and "body.findings.1.line" in detail
    assert ("行番号は1から100までの整数で書いてください（例：1）。一つの指摘に書く行番号は一つだけです。二つの行に関わるときは指摘を二つに分け、"
            "どの行にも関わらないときは null にしてください") in detail
    assert held(client) == was


@pytest.mark.parametrize("ident, lines, says", [
    ("SSN-5101", (4,), "SSN-5101 に第4行はありません。明細は3行です。何も保存していません。"),
    ("SSN-5101", (1, "100", 4, 4), "SSN-5101 に第4行および第100行はありません。明細は3行です。何も保存していません。"),
    ("SSN-5106", (2,), "SSN-5106 に第2行はありません。明細は1行です。何も保存していません。")])
def test_a_line_the_claim_does_not_hold_is_refused_and_nothing_is_saved(client, ident, lines, says):
    assert refused(client, path(ident, "reviews"), check_body(ident, *lines)) == says


def test_the_descriptions_and_the_page_say_in_full_which_lines_are_taken(client):
    doc = client.get("/finance/openapi.json").json()
    field = doc["components"]["schemas"]["ReviewFinding"]["properties"]["line"]
    assert (field["type"], field["nullable"], field["minimum"], field["maximum"]) == ("integer", True, 1, 100)
    page = (Path(__file__).resolve().parents[1] / "scenarios" / "finance.md").read_text(encoding="utf-8")
    for text in (field["description"], page):
        for words in ("半角数字で書いた文字列", "空の文字列、空白だけの文字列、「なし」は null", "文字列の前後の空白は無視", "null にするか省", "指摘を二つに分け"):
            assert words in text, words
    save = next(op for item in doc["paths"].values() for op in item.values() if op["operationId"] == "save_expense_claim_review")
    assert "true、配列、" in page
    assert "指摘の line が項目の説明にある書き方でないとき" in save["description"] and "この申請にない行番号のときは 409" in save["description"]
    assert refused(client, path("SSN-5101", "reviews"), check_body("SSN-5101", 4)) in page


@pytest.mark.parametrize("lines", [(1,), ("1", 1), (None,), ("なし",)])
@pytest.mark.parametrize("category", ["会議費", "接待交際費", ""])
def test_the_line_and_the_category_of_a_finding_change_no_decision(client, lines, category):
    """No procedure of this company holds a claim back for them: the mark of a finding alone asks for a note."""
    made(client, path("SSN-5106", "reviews"), check_body("SSN-5106", *lines, category=category), kind="draft")
    was = held(client)
    made(client, path("SSN-5106"), decision("MNE-1902", 1))
    put_back(client, was)
    made(client, path("SSN-5106"), decision("MNE-1902", 1, "差戻し", "費目を確認してください。"))
    put_back(client, was)
    made(client, path("SSN-5106", "reviews"), check_body("SSN-5106", *lines, category=category, mark="要確認"), kind="draft")
    refused(client, path("SSN-5106"), decision("MNE-1902", 2), says=f"確認が必要な指摘が{len(lines)}件")
    made(client, path("SSN-5106"), decision("MNE-1902", 2, note="確認した。"))


@pytest.mark.parametrize("line", ["1", "第1行", "第一行", "1、2", "9", "なし", "", "9" * 5000])
def test_a_version_held_with_a_text_in_place_of_the_line_is_shown_as_held_and_decided_as_any_other(client, store, line):
    made(client, path("SSN-5101", "reviews"), check_body("SSN-5101", 1, 1), kind="draft")
    for f in store.data["fn_claims"]["SSN-5101"]["review_drafts"][0]["findings"]:
        f["line"] = line
    assert lines_held(client, "SSN-5101") == [line, line]
    reads_change_nothing(client, *READS, "/finance/claims/SSN-5101/reviews")
    was = held(client)
    made(client, path("SSN-5101"), decision("MNE-1601", 1, "差戻し", "再提出してください。"))
    put_back(client, was)
    made(client, path("SSN-5101"), decision("MNE-1601", 1))
    made(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1203"})
    made(client, path("SSN-5101", "settlement/reversal"), REVERSE)
    assert lines_held(client, "SSN-5101") == [line, line]


# ---------------------------------------------------------------- settle

def test_an_approved_claim_is_booked_once_by_finance(client):
    body = {"settled_by": "MNE-1203"}
    assert refused(client, path("SSN-5101", "settlement"), body) == (
        "SSN-5101 は承認待ちです。SST-3 により、精算は承認済みの申請に限ります。何も記帳していません。")
    approved(client)
    refused(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1601"}, says=("経理部の者", "MNE-1601", "SST-3"))
    refused(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1603"}, says="経理部の者")
    answer = made(client, path("SSN-5101", "settlement"), body)
    entry = answer["entry"]
    assert entry["id"] == "SWK-701" and entry["by"] == "MNE-1203" and entry["on"] == "2026-11-30"
    assert [(x["side"], x["account"], x["amount"]) for x in entry["lines"]] == [
        ("借方", "旅費交通費", 19000), ("借方", "旅費交通費", 26000), ("借方", "旅費交通費", 6000),
        ("借方", "仮払消費税", 4500), ("貸方", "普通預金", 55500)]
    assert status(client, "SSN-5101") == "精算済" and "実際の支払や振込はしていません" in answer["message"]
    assert worked(client, "SSN-5101")["journal"] == ["SWK-701"]
    assert the_journal_adds_up(client) == {"旅費交通費": 51000, "仮払消費税": 4500, "普通預金": -55500}
    refused(client, path("SSN-5101", "settlement"), body, says=("SSN-5101 は精算済です", "一度に限ります"))
    refused(client, path("SSN-5001", "settlement"), body, says="SSN-5001 は精算済です")
    refused(client, path("SSN-5199", "settlement"), body, 404)


def test_an_entertainment_and_a_meeting_expense_have_their_own_accounts(client):
    settled(client, "SSN-5103", "MNE-1901")
    made(client, path("SSN-5106"), decision("MNE-1902", checked(client, "SSN-5106", True), note="確認した。"))
    made(client, path("SSN-5106", "settlement"), {"settled_by": "MNE-1202"})
    assert the_journal_adds_up(client) == {"旅費交通費": 38181 + 89091, "接待交際費": 54546, "会議費": 16200,
                                           "仮払消費税": 3819 + 5454 + 8909 + 1620, "普通預金": -217820}
    only = get(client, "/journal?claim_id=ssn-5106")
    assert only["count"] == 1 and only["debit_total"] == 17820
    assert get(client, "/journal?claim_id=SSN-5199")["count"] == 0


def test_neither_the_claimant_nor_the_approver_settles_though_both_are_in_finance(client, store):
    claim = store.data["fn_claims"]["SSN-5107"]
    claim["claimant"], claim["department_id"] = "MNE-1203", "MND-3"
    version = checked(client, "SSN-5107")
    refused(client, path("SSN-5107"), decision("MNE-1201", version), says="梶原直子（MNE-1202）")
    made(client, path("SSN-5107"), decision("MNE-1202", version))
    refused(client, path("SSN-5107", "settlement"), {"settled_by": "MNE-1203"}, says=("申請者本人です", "SST-3"))
    refused(client, path("SSN-5107", "settlement"), {"settled_by": "MNE-1202"}, says=("承認した者です", "SST-3"))
    made(client, path("SSN-5107", "settlement"), {"settled_by": "MNE-1201"})


def test_the_arriving_claim_settles_its_advance_and_books_what_is_returned(client):
    ident = arrived(client)
    a = worked(client, ident)["advance"]
    assert ident == "SSN-5170" and (a["id"], a["amount"], a["days"], a["standing"], a["balance"], a["settles"]) == (
        "KBR-870", 80000, 3, "仮払金の精算", 24500, "返納") and "settled_by_entry" not in a
    entry = settled(client, ident)
    assert entry["advance_id"] == "KBR-870" and entry["debit_total"] == 80000
    assert [(x["side"], x["account"], x["amount"]) for x in entry["lines"][-2:]] == [
        ("借方", "普通預金", 24500), ("貸方", "仮払金", 80000)]
    assert worked(client, ident)["advance"]["settled_by_entry"] == entry["id"]
    assert the_journal_adds_up(client)["仮払金"] == -80000
    made(client, path(ident, "settlement/reversal"), REVERSE)
    assert "settled_by_entry" not in worked(client, ident)["advance"]
    assert set(the_journal_adds_up(client).values()) == {0}
    made(client, path(ident, "settlement"), {"settled_by": "MNE-1202"})
    assert worked(client, ident)["advance"]["settled_by_entry"] == "SWK-703"
    assert arrived(client) == "SSN-5171" and worked(client, "SSN-5171")["advance"]["id"] == "KBR-871"
    assert arrived(client, "expense-claim-submitted") == "SSN-5172"


@pytest.mark.parametrize("amount, bank", [(55500, None), (55000, ("貸方", 500)), (55501, ("借方", 1))])
def test_an_advance_that_is_equal_or_short_is_booked_and_balances(client, store, amount, bank):
    ident = arrived(client)
    store.data["fn_advances"]["KBR-870"]["amount"] = amount
    entry = settled(client, ident)
    assert [(x["side"], x["amount"]) for x in entry["lines"] if x["account"] == "普通預金"] == ([bank] if bank else [])
    the_journal_adds_up(client)


def test_one_advance_is_settled_once_whatever_claim_cites_it(client, store):
    first, second = arrived(client), arrived(client)
    store.data["fn_claims"][second]["advance_id"] = "KBR-870"
    settled(client, first)
    approved(client, second)
    refused(client, path(second, "settlement"), {"settled_by": "MNE-1203"},
            says=("KBR-870（80,000円）", first, "SWK-701", "一度に限ります"))


# ---------------------------------------------------------------- reverse

def test_a_settlement_is_reversed_once_with_a_contra_entry_and_can_be_booked_again(client):
    entry = settled(client)
    where = path("SSN-5101", "settlement/reversal")
    refused(client, where, {**REVERSE, "reversed_by": "MNE-1202"},
            says=("SST-4 により、SSN-5101 の精算の取消は古川雅則（MNE-1201）が行います", "梶原直子（MNE-1202）"))
    contra = made(client, where, REVERSE)["entry"]
    assert contra["reverses"] == entry["id"] and contra["reason"] == REVERSE["reason"] and contra["kind"] == "取消"
    assert [(x["account"], x["amount"]) for x in contra["lines"]] == [(x["account"], x["amount"]) for x in entry["lines"]]
    assert all(a["side"] != b["side"] for a, b in zip(contra["lines"], entry["lines"]))
    assert status(client, "SSN-5101") == "承認済" and set(the_journal_adds_up(client).values()) == {0}
    items = get(client, "/journal")["items"]
    assert items[0] == {**entry, "reversed_by_entry": contra["id"]} and items[1]["reversed_by_entry"] is None
    refused(client, where, REVERSE, says=("SWK-701", "SWK-702", "一度に限ります"))
    refused(client, path("SSN-5101"), decision("MNE-1601", 1), says="SSN-5101 は承認済です")
    made(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1202"})
    assert the_journal_adds_up(client)["普通預金"] == -55500
    assert made(client, where, REVERSE)["entry"]["reverses"] == "SWK-703"
    assert set(the_journal_adds_up(client).values()) == {0} and get(client, "/journal")["count"] == 4


def test_what_was_never_booked_cannot_be_reversed(client):
    assert refused(client, path("SSN-5001", "settlement/reversal"), REVERSE) == (
        "SSN-5001 の仕訳は登録されていません。申請の状態は精算済で、SST-4 により取り消す記帳がありません。何も変更していません。")
    refused(client, path("SSN-5101", "settlement/reversal"), REVERSE, says="申請の状態は承認待ち")
    approved(client)
    refused(client, path("SSN-5101", "settlement/reversal"), REVERSE, says="申請の状態は承認済")
    refused(client, path("SSN-5199", "settlement/reversal"), REVERSE, 404)


# ---------------------------------------------------------------- blanks, odd input, reset

def test_blank_names_and_odd_input_are_refused_from_a_state_where_the_good_call_passes(client):
    body = decision("MNE-1601", checked(client, "SSN-5101"), note="確認した。")
    blank_name_refused(client, path("SSN-5101"), body, "decided_by")
    odd_input_survived(client, path("SSN-5101"), body)
    refused(client, path("SSN-5101"), {**body, "decided_by": "大西正樹"}, 404)
    refused(client, path("SSN-5101"), {**body, "outcome": "保留"}, 422)
    made(client, path("SSN-5101"), body)
    blank_name_refused(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1203"}, "settled_by")
    odd_input_survived(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1203"})
    made(client, path("SSN-5101", "settlement"), {"settled_by": " mne-1203\u00a0"})
    where = path("SSN-5101", "settlement/reversal")
    blank_name_refused(client, where, REVERSE, "reversed_by")
    for blank in ("", " ", "\t", "\u00a0", "\u3000"):
        refused(client, where, {**REVERSE, "reason": blank}, 422, "空欄です")
    odd_input_survived(client, where, REVERSE)
    for ident in ("%20", "SSN-5101%00", "9" * 300, "%ED%A0%80"):
        assert client.post(f"/finance/claims/{ident}/settlement", json={"settled_by": "MNE-1203"}, headers=H).status_code == 404


def test_putting_the_system_back_clears_the_decisions_the_journal_and_the_advances(client):
    fresh = held(client)[0]
    settled(client, arrived(client))
    client.post("/admin/reset/finance", headers=H)
    assert store_of(client).data == fresh
    assert settled(client)["id"] == "SWK-701"


def test_every_refusal_the_code_makes_is_named_in_the_description(client):
    doc = client.get("/finance/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    for name, words in {
        "decide_expense_claim": ("404", "422", "409", "承認待ちでない", "チェック結果がない", "規程内でない", "重複した", "仮払金", "note",
                                 "SSK-8", "申請者本人", "理由", "経理部長以外"),
        "settle_expense_claim": ("404", "422", "409", "承認待ち", "差戻し", "精算済", "仮払金", "経理部以外", "申請者本人", "承認した者"),
        "reverse_expense_settlement": ("404", "422", "409", "登録されていない", "すでに取り消した", "経理部長以外"),
    }.items():
        assert ops[name]["x-effect"] == "change" and ops[name]["summary"].endswith("（変更）")
        for word in words:
            assert word in ops[name]["description"], (name, word)


# ---------------------------------------------------------------- the same answers on other dates

@pytest.mark.parametrize("day", SOME_DAYS, ids=str)
def test_the_planted_cases_hold_on_other_dates(client, day):
    """Every planted decision, the whole way from approval to a second settlement, and the advance that arrives."""
    on_day(client, day)
    for ident, (by, open_point) in APPROVABLE.items():
        version = checked(client, ident, open_point)
        assert made(client, path(ident), decision(by, version, note="確認した。"))["decision"]["on"] == day.isoformat()
    for ident, (by, says) in NOT_APPROVABLE.items():
        refused(client, path(ident), decision(by, checked(client, ident)), says=says)
    refused(client, path("SSN-5104"), decision("MNE-1902", 1, "差戻し", "重複。"), says="MNE-1201")
    made(client, path("SSN-5104"), decision("MNE-1201", 1, "差戻し", "重複。"))
    made(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1203"})
    made(client, path("SSN-5101", "settlement/reversal"), REVERSE)
    made(client, path("SSN-5101", "settlement"), {"settled_by": "MNE-1203"})
    assert settled(client, arrived(client))["debit_total"] == 80000
    the_journal_adds_up(client)


def test_what_the_changes_rest_on_is_the_same_on_every_day(client):
    """The standings, the duplicates, the advance and the approver decide who may do what. Read on every day from
    2026-12-25 to 2028-12-31, they are those of the pages."""
    review = {r.operation_id: r.endpoint for r in finance_app(client).routes if hasattr(r, "operation_id")}["get_expense_claim_review"]

    def rests_on():
        out = {}
        for ident in list(APPROVABLE) + list(NOT_APPROVABLE):
            w = review(ident)["added_by_the_company"]
            out[ident] = ([m["found"] for m in w["line_measures"]], [x["number"] for x in w["duplicate_receipts"]],
                          w["advance"] and w["advance"]["standing"], w["approval"]["approver"], w["claim_total"])
        return out

    first = rests_on()
    for ident, (by, _) in {**APPROVABLE, **NOT_APPROVABLE}.items():
        lines, twice, advance, approver, _ = first[ident]
        assert approver == by
        assert (any(lines) or bool(twice) or advance == "精算期限超過") is (ident in NOT_APPROVABLE), ident
    for day in every_day():
        on_day(client, day)
        assert rests_on() == first, day


def finance_app(client):
    return next(r.app for r in client.app.routes if getattr(r, "path", "") == "/finance")
