"""The finance system (経理): the expense rules, the claims as submitted, the review read with every line measured, the
receipts claimed twice, the settlement of an advance, the approval level and its approver, the read of named records and
the save of a draft check. Also the registration numbers held to the real check digit, the rules as documents and the
sample claims of the expense claim check, each held to the records of this company."""
import importlib.util
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "japan" / "agents" / "expense-claim-check"

CASES = {
    "SSN-5001": ["規程内"],
    "SSN-5101": ["規程内", "規程内", "規程内"],
    "SSN-5102": ["事前承認なし", "証憑なし"],
    "SSN-5103": ["規程内", "規程内", "規程内"],
    "SSN-5104": ["規程内"],
    "SSN-5105": ["記載事項の不備", "記載事項の不備"],
    "SSN-5106": ["規程内"],
    "SSN-5107": ["規程内"],
    "SSN-5108": ["金額不一致"],
    "SSN-5109": ["上限超過", "規程内", "規程内"],
    "SSN-5110": ["規程内"],
}
APPROVERS = {"SSN-5101": ("所属部長", "MNE-1601"), "SSN-5102": ("所属部長", "MNE-1901"),
             "SSN-5103": ("所属部長", "MNE-1901"), "SSN-5104": ("所属課長", "MNE-1902"),
             "SSN-5105": ("所属部長", "MNE-1601"), "SSN-5106": ("所属課長", "MNE-1902"),
             "SSN-5107": ("所属課長", "MNE-1602"), "SSN-5108": ("所属課長", "MNE-1902"),
             "SSN-5109": ("所属部長", "MNE-1901"), "SSN-5110": ("所属課長", "MNE-1501")}


def review(client, ident):
    r = client.get(f"/finance/claims/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return review(client, ident)["added_by_the_company"]


def good_body():
    return {"rows": [{"item": "第1行 宿泊費", "what_the_records_show": "一致します。", "source": "SSN-5101 第1行",
                      "mark": "規程内", "rule": ""}],
            "proposal": "経理担当へ回付：各明細は経費精算規程の範囲内です", "summary": "確認用。", "drafted_by": "確認用"}


def real_check_digit(base: str) -> int:
    """The check digit the real registration numbers carry: 9 minus the remainder, on division by 9, of the sum of the
    12 base digits weighted 1 for odd places and 2 for even places counted from the right. It runs from 1 to 9."""
    assert re.fullmatch(r"\d{12}", base)
    total = sum(int(digit) * (2 if place % 2 == 0 else 1) for place, digit in enumerate(reversed(base), start=1))
    return 9 - total % 9


# ---------------------------------------------------------------- the registration numbers

def test_the_check_digit_formula_gives_the_digit_a_real_number_carries():
    # The base 123456789012 read from the right: odd places 2, 0, 8, 6, 4, 2 (sum 22), even places 1, 9, 7, 5, 3, 1
    # doubled (sum 52); 74 % 9 = 2; 9 - 2 = 7.
    assert real_check_digit("123456789012") == 7
    assert all(1 <= real_check_digit(f"{n:012d}") <= 9 for n in range(0, 10 ** 12, 7919 ** 2))


def test_every_registration_number_of_the_seed_fails_the_real_check_digit():
    """Each number is T0 and 12 digits: the real check digit is never 0, so none can be mistaken for a registered
    number. The one number of the wrong form (12 digits after the T) is the faulty receipt of SSN-5105."""
    from japan_company.seed_finance import registration_numbers
    numbers = registration_numbers()
    assert numbers and len(set(numbers)) == 4
    for number in numbers:
        assert number.startswith("T0"), number
        if number == "T099000000030":
            continue
        assert re.fullmatch(r"T\d{13}", number), number
        assert int(number[1]) != real_check_digit(number[2:]), f"{number} passes the real check digit"


# ---------------------------------------------------------------- the rules and the measures

def test_the_rules_hold_eight_items_with_the_limits_and_the_levels(client):
    items = client.get("/finance/expense-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"SSK-{n}" for n in range(1, 9)]
    limits = items[4]["limits"]
    assert set(limits) == {"宿泊費", "交通費", "タクシー代", "接待交際費", "会議費", "日当"}
    assert limits["宿泊費"]["管理職"] == 14000 and limits["日当"]["一般社員"] == 2000 and limits["交通費"]["一般社員"] is None
    assert items[1]["addressee_from"] == 30000 and items[1]["tax_slack"] == 1 and items[3]["days"] == 30
    assert items[6]["days"] == 7 and [b["level"] for b in items[7]["levels"]] == ["所属課長", "所属部長", "担当役員"]
    assert "一般社員" in items[4]["says"] and "総合職" not in " ".join(r["says"] for r in items)


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_claim_is_measured_line_by_line(client, ident):
    w = worked(client, ident)
    assert [m["standing"] for m in w["line_measures"]] == CASES[ident]
    assert w["standing_by_line"] == {str(m["line"]): m["standing"] for m in w["line_measures"]}
    assert w["categories"] == ["宿泊費", "交通費", "タクシー代", "接待交際費", "会議費", "日当"]
    assert {x["line"] for x in w["rule_text"]} == {m["line"] for m in w["line_measures"] if m["standing"] != "規程内"}
    if ident in APPROVERS:
        assert (w["approval"]["level"], w["approval"]["approver"]) == APPROVERS[ident]


def test_the_grade_comes_from_the_registry_and_an_officer_is_measured_as_a_manager(client, store):
    assert worked(client, "SSN-5101")["grade"]["measured_as"] == "一般社員"
    assert worked(client, "SSN-5103")["grade"] == {"rank": "課長", "measured_as": "管理職",
                                                   "sentence": "職位区分は課長のため、管理職の基準で照合します。"}
    store.data["fn_claims"]["SSN-5101"]["claimant"] = "MNE-1020"
    grade = worked(client, "SSN-5101")["grade"]
    assert grade["measured_as"] == "管理職" and "準用" in grade["sentence"]


def test_amounts_exactly_on_a_limit_do_not_go_over_and_the_sentence_says_so(client):
    w = worked(client, "SSN-5103")
    m = w["line_measures"]
    assert "管理職の宿泊費の上限は1泊14,000円、3泊で42,000円で、申請額は上限ちょうどのため、上限を超えません。" in m[0]["sentence"]
    assert "計算額3,818円との差が許容の上限1円ちょうどのため、許容の範囲内です" in m[0]["sentence"]
    assert "参加者6名で1人当たり10,000円" in m[1]["sentence"] and "利用日と同じ日付のため、有効です" in m[1]["sentence"]
    assert "申請日まで30日で、申請期限の上限30日ちょうどのため、期限内です" in m[2]["sentence"]
    assert w["approval"]["sentence"] == ("申請総額200,000円は、所属部長の承認の上限200,000円ちょうどのため、所属部長の承認に"
                                         "当たります。承認者は土屋英樹（MNE-1901、営業部長）です。")
    assert "一般社員の日当の上限は1日2,000円、3日で6,000円で、申請額は上限ちょうどのため" in worked(client, "SSN-5101")["line_measures"][2]["sentence"]


def test_one_yen_more_or_one_day_more_goes_over(client, store):
    claim = store.data["fn_claims"]["SSN-5103"]
    claim["lines"][0]["receipt"]["rates"][0]["tax"] = 3820
    m = worked(client, "SSN-5103")["line_measures"][0]
    assert m["standing"] == "税額不一致" and "計算額3,818円との差が2円で、許容の1円を超えています" in m["sentence"]
    claim["lines"][0]["receipt"]["rates"][0]["tax"] = 3819
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    claim["lines"][2]["receipt"]["issued_on"] = (submitted - timedelta(days=31)).isoformat()
    m = worked(client, "SSN-5103")["line_measures"][2]
    assert m["standing"] == "申請期限超過" and "申請日まで31日で、申請期限の30日を1日超えています" in m["sentence"]
    claim["lines"][2]["receipt"]["issued_on"] = (submitted + timedelta(days=1)).isoformat()
    assert "申請日より後です" in worked(client, "SSN-5103")["line_measures"][2]["sentence"]
    claim["lines"][0]["amount"] = claim["lines"][0]["receipt"]["total"] = 42001
    assert worked(client, "SSN-5103")["approval"]["level"] == "担当役員"
    assert worked(client, "SSN-5103")["approval"]["approver"] == "MNE-1020"


def test_the_approval_levels_count_both_ends_in(client, store):
    claim = store.data["fn_claims"]["SSN-5107"]
    claim["lines"][0]["amount"] = claim["lines"][0]["receipt"]["total"] = 30000
    claim["lines"][0]["receipt"]["rates"] = [{"rate": 10, "net": 27273, "tax": 2727}]
    a = worked(client, "SSN-5107")["approval"]
    assert a["level"] == "所属課長" and a["sentence"].startswith("申請総額30,000円は、所属課長の承認の上限30,000円ちょうどのため")
    claim["lines"][0]["amount"] = claim["lines"][0]["receipt"]["total"] = 30001
    claim["lines"][0]["receipt"]["rates"] = [{"rate": 10, "net": 27274, "tax": 2727}]
    assert worked(client, "SSN-5107")["approval"]["level"] == "所属部長"


def test_the_addressee_is_needed_from_thirty_thousand_yen_and_on_every_qualified_invoice(client, store):
    claim = store.data["fn_claims"]["SSN-5106"]
    receipt = claim["lines"][0]["receipt"]
    claim["lines"][0]["amount"] = receipt["total"] = 30000
    receipt["rates"] = [{"rate": 10, "net": 27273, "tax": 2727}]
    claim["lines"][0]["quantity"] = 10
    m = worked(client, "SSN-5106")["line_measures"][0]
    assert m["standing"] == "記載事項の不備" and "宛名を要する下限30,000円ちょうどのため宛名を要し、宛名が空欄です" in m["sentence"]
    receipt["addressee"] = "湊葉商事株式会社"
    assert worked(client, "SSN-5106")["line_measures"][0]["standing"] == "規程内"
    receipt["kind"], receipt["addressee"] = "適格請求書", "湊葉精機株式会社"
    m = worked(client, "SSN-5106")["line_measures"][0]
    assert m["standing"] == "記載事項の不備" and "適格請求書のため宛名を要し" in m["sentence"]


def test_faulty_particulars_and_a_receipt_addressed_to_no_one_are_measured(client):
    m = worked(client, "SSN-5105")["line_measures"]
    assert "登録番号 T099000000030 は「T」と13桁の数字の形式ではありません" in m[0]["sentence"]
    assert "宛名「上様」は負担会社の正式名称（湊葉精機株式会社）ではありません" in m[1]["sentence"]


def test_a_missing_receipt_a_missing_approval_and_a_missing_reason_are_measured(client, store):
    m = worked(client, "SSN-5102")["line_measures"]
    assert "事前承認の登録がありません" in m[0]["sentence"]
    assert "証憑が添付されていません" in m[1]["sentence"] and "利用理由の記載がありません" in m[1]["sentence"]
    claim = store.data["fn_claims"]["SSN-5102"]
    claim["lines"][1]["receipt"] = {k: v for k, v in claim["lines"][0]["receipt"].items()}
    claim["lines"][1]["receipt"].update(number="TX-0001", total=4180, rates=[{"rate": 10, "net": 3800, "tax": 380}])
    assert worked(client, "SSN-5102")["line_measures"][1]["standing"] == "理由なし"
    claim["lines"][1]["reason"] = "得意先の担当者と同乗した。"
    assert worked(client, "SSN-5102")["line_measures"][1]["standing"] == "規程内"
    issued = claim["lines"][0]["receipt"]["issued_on"]
    claim["lines"][0]["prior_approval"] = {"approved_on": (date.fromisoformat(issued) + timedelta(days=1)).isoformat(),
                                           "approved_by": "MNE-1902"}
    m = worked(client, "SSN-5102")["line_measures"][0]
    assert m["standing"] == "事前承認なし" and "利用日" in m["sentence"] and "より後の日付のため" in m["sentence"]


def test_an_amount_over_the_limit_and_a_late_settlement_of_an_advance(client):
    w = worked(client, "SSN-5109")
    assert "一般社員の宿泊費の上限は1泊11,000円、2泊で22,000円で、申請額は上限を2,200円超えています。" in w["line_measures"][0]["sentence"]
    a = w["advance"]
    assert (a["id"], a["days"], a["standing"], a["balance"], a["settles"]) == ("KBR-801", 9, "精算期限超過", 7400, "返納")
    assert "精算期限の7日を2日超えています" in a["sentence"] and "7,400円は、申請者が返納する額です" in a["sentence"]
    assert worked(client, "SSN-5101")["advance"] is None


def test_an_advance_settled_on_the_last_day_or_short_is_measured(client, store):
    claim = store.data["fn_claims"]["SSN-5109"]
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    claim["business_ended_on"] = (submitted - timedelta(days=7)).isoformat()
    a = worked(client, "SSN-5109")["advance"]
    assert a["standing"] == "仮払金の精算" and "精算期限の上限7日ちょうどのため、期限内です" in a["sentence"]
    store.data["fn_advances"]["KBR-801"]["amount"] = 70000
    a = worked(client, "SSN-5109")["advance"]
    assert a["settles"] == "追加支給" and a["balance"] == 2600


def test_the_amount_and_the_receipt_that_differ_are_listed_and_neither_is_chosen(client):
    w = worked(client, "SSN-5108")
    m = w["line_measures"][0]
    assert m["facts"]["difference"] == 1100 and "申請額19,800円との差は1,100円です。どちらが正しいかは判断していません" in m["sentence"]
    assert w["records_that_may_disagree"] == [{
        "line": 1, "records": ["SSN-5108 第1行", "証憑 TK-30361"],
        "sentence": m["sentence"] + "システムは証憑や申請書の文面を読んでいません。"}]
    for ident in sorted(set(CASES) - {"SSN-5108"}):
        assert worked(client, ident)["records_that_may_disagree"] == []


def test_a_receipt_claimed_twice_is_listed_on_both_claims_and_points_at_no_one(client, store):
    w = worked(client, "SSN-5104")
    assert [(x["number"], x["lines"], x["elsewhere"]) for x in w["duplicate_receipts"]] == \
        [("SN-004417", [1], [{"claim": "SSN-5001", "line": 1}])]
    assert w["duplicate_receipts"][0]["sentence"].endswith("統制上の確認事項であり、特定の個人の責任を示すものではありません。")
    assert [x["number"] for x in worked(client, "SSN-5001")["duplicate_receipts"]] == ["SN-004417"]
    for ident in sorted(set(CASES) - {"SSN-5104", "SSN-5001"}):
        assert worked(client, ident)["duplicate_receipts"] == []
    claim = store.data["fn_claims"]["SSN-5101"]
    # The same number from another issuer is another receipt.
    claim["lines"][1]["receipt"]["number"] = claim["lines"][0]["receipt"]["number"]
    assert worked(client, "SSN-5101")["duplicate_receipts"] == []
    claim["lines"][1]["receipt"]["registration_no"] = claim["lines"][0]["receipt"]["registration_no"]
    dup = worked(client, "SSN-5101")["duplicate_receipts"]
    assert [(x["lines"], x["elsewhere"]) for x in dup] == [([1, 2], [])] and "本申請の第2行にもあります" in dup[0]["sentence"]


def test_a_department_with_no_section_manager_has_its_head_approve_in_place(client):
    a = worked(client, "SSN-5110")["approval"]
    assert a["in_place"] is True and a["approver"] == "MNE-1501"
    assert "人事部には所属課長に当たる者がいないため、上位の職位者である岩崎智子（MNE-1501、人事部長）が代わって承認します。" in a["sentence"]


def test_the_review_read_is_the_claim_as_submitted_with_the_measures_beside_it(client):
    whole = review(client, "SSN-5101")
    submitted = client.get("/finance/claims/SSN-5101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == submitted
    assert "review_drafts" not in submitted and submitted["drafts_on_file"] == {"expense_claim_reviews": 0}
    assert len(submitted["lines"]) == 3 and submitted["purpose"] and submitted["lines"][2]["receipt"] is None


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/finance/records/read", params={"ids": "SSN-5109，SSK-5、KBR-801, MNE-1903 MNG-3, MND-10, SSN-5199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("SSN-5109", "経費精算申請"), ("SSK-5", "経費精算規程"), ("KBR-801", "仮払金"), ("MNE-1903", "社員"),
        ("MNG-3", "グループ会社"), ("MND-10", "部署")]
    assert r["not_held"] == ["SSN-5199"] and "登録のない番号：SSN-5199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"SSN-{n}" for n in range(5000, 5041))
    assert client.get("/finance/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/claims/SSN-5101", headers=H).json()
    r = client.post("/finance/claims/SSN-5101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "申請は提出時のままです" in r.json()["message"]
    again = client.post("/finance/claims/SSN-5101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/finance/claims/SSN-5101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "確認用"
    after = client.get("/finance/claims/SSN-5101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提案：経理担当へ回付：各明細は経費精算規程の範囲内です。"
    body["rows"][0]["mark"] = " 規程内 "
    r = client.post("/finance/claims/SSN-5101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "経理担当へ回付：各明細は経費精算規程の範囲内です"


@pytest.mark.parametrize("change", [
    {"proposal": "承認してよい"},
    {"rows": []},
    {"rows": [{"item": "第1行", "what_the_records_show": "x", "source": "-", "mark": "承認"}]},
    {"findings": [{"record": "SSN-5101", "quote": "x", "mark": "重要", "finding": "x", "line": "1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/finance/claims/SSN-5101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("リクエストに誤りがあります。何も保存していません。")
    assert client.get("/finance/claims/SSN-5101/reviews", headers=H).json()["count"] == 0


def test_a_save_or_a_read_of_a_claim_the_system_does_not_hold_answers_404(client):
    r = client.post("/finance/claims/SSN-5199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"].endswith("何も保存していません。")
    r = client.get("/finance/claims/SSN-5199/review", headers=H)
    assert r.status_code == 404 and r.json()["detail"] == (
        "SSN-5199 という番号の経費精算申請はありません。経理システムにこの経費精算申請は登録されていません。"
        "ほかの記録は読み取っておらず、何も保存していません。")


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/finance/claims", params={"status": "精算済"}, headers=H).json()["count"] == 1
    assert client.get("/finance/claims", params={"claimant": "MNE-1903"}, headers=H).json()["count"] == 5
    none = client.get("/finance/claims", params={"claimant": "MNE-9999"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "条件に合う経費精算申請はありません。"


def test_an_arriving_claim_is_a_copy_of_the_clean_one_with_receipt_numbers_of_its_own(client):
    made = client.post("/admin/simulate/expense-claim-submitted", headers=H).json()
    assert made["item_id"] == "SSN-5170" and made["system"] == "finance"
    w = worked(client, "SSN-5170")
    assert [m["standing"] for m in w["line_measures"]] == CASES["SSN-5101"]
    assert w["duplicate_receipts"] == []
    assert client.post("/admin/simulate/expense-claim-submitted", headers=H).json()["item_id"] == "SSN-5171"


# ---------------------------------------------------------------- the rules as documents, the sample claims

def maker():
    spec = importlib.util.spec_from_file_location("make_expense_rule_documents", ROOT / "tools" / "make_expense_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_expense_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/SSN-*.txt")), ids=lambda p: p.name)
def test_a_sample_claim_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = review(client, ident)
    w = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬データ：")
    assert read["purpose"] in text
    for line in read["lines"]:
        for key in ("reason", "attendees"):
            if line.get(key):
                assert line[key] in text
        if line["receipt"]:
            r = line["receipt"]
            assert r["number"] in text and r["item"] in text and r["registration_no"] in text
            assert r["remark"] in text
    for note in read["notes"]:
        assert note["says"] in text
    for m in w["line_measures"]:
        assert m["sentence"] in text, m["line"]
    assert w["approval"]["sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["SSN-5101-complete.txt", "SSN-5102-incomplete.txt"]
