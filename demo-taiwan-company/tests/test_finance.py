"""The finance system (財務): the expense rules, the claims as submitted, the review read with every line measured, the
invoice numbers claimed twice, the approval level, the read of named records and the save of a draft review. Also the
rules as documents and the sample claims of Expense Claim Check, each held to the records of this company."""
import importlib.util
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "taiwan" / "agents" / "expense-claim-check"

CASES = {
    "FYD-5101": ["符合制度", "符合制度"],
    "FYD-5102": ["符合制度", "缺少發票"],
    "FYD-5103": ["符合制度", "符合制度", "符合制度"],
    "FYD-5104": ["符合制度"],
    "FYD-5105": ["買受人不符", "符合制度"],
    "FYD-5106": ["符合制度"],
    "FYD-5107": ["符合制度"],
    "FYD-5108": ["金額不一致"],
}


def review(client, ident):
    r = client.get(f"/finance/claims/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"item": "第1行 住宿費", "what_the_records_show": "一致。", "source": "FYD-5101 第1行",
                      "mark": "符合制度", "rule": ""}],
            "proposal": "交財務專員：各項均符合費用報銷辦法", "summary": "測試。", "drafted_by": "測試"}


def test_the_rules_hold_seven_items_with_the_limits_and_the_levels(client):
    items = client.get("/finance/expense-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"FYR-{n}" for n in range(1, 8)]
    limits = items[4]["limits"]
    assert set(limits) == {"住宿費", "交通費", "交際費", "通訊費"}
    assert limits["住宿費"]["主管級"] == 3000 and limits["交通費"]["一般職員"] is None
    assert [b["level"] for b in items[6]["levels"]] == ["部門主管", "財務部經理", "總經理"]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_claim_is_measured_line_by_line(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["standing"] for m in worked["line_measures"]] == CASES[ident]
    assert worked["standing_by_line"] == {str(m["line"]): m["standing"] for m in worked["line_measures"]}
    assert worked["categories"] == ["住宿費", "交通費", "交際費", "通訊費"]
    assert {x["line"] for x in worked["rule_text"]} == {m["line"] for m in worked["line_measures"] if m["standing"] != "符合制度"}


def test_an_amount_exactly_on_a_limit_does_not_go_over_and_the_sentence_says_so(client):
    worked = review(client, "FYD-5103")["added_by_the_company"]
    m = worked["line_measures"]
    assert m[0]["sentence"].endswith("主管級住宿費標準為每晚新臺幣3,000元，3晚限額新臺幣9,000元，恰為限額，未超出。符合制度。")
    assert m[0]["facts"]["limit"] == 9000.0
    assert worked["approval"] == {"level": "部門主管", "total": 25000.0,
                                  "sentence": "報銷總額新臺幣25,000元，恰為部門主管核准的上限新臺幣25,000元，由部門主管核准。"}


def test_an_amount_over_the_limit_and_the_higher_levels_are_measured(client, store):
    claim = store.data["fn_claims"]["FYD-5101"]
    claim["lines"][0]["amount"] = claim["lines"][0]["invoice"]["total"] = 4500.0
    m = review(client, "FYD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "超出限額" and "2晚限額新臺幣4,000元，超出新臺幣500元" in m["sentence"]
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 20500.0
    assert review(client, "FYD-5101")["added_by_the_company"]["approval"]["sentence"] == \
        "報銷總額新臺幣25,000元，恰為部門主管核准的上限新臺幣25,000元，由部門主管核准。"
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 20501.0
    assert review(client, "FYD-5101")["added_by_the_company"]["approval"]["level"] == "財務部經理"
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = 150000.0
    assert review(client, "FYD-5101")["added_by_the_company"]["approval"]["sentence"] == \
        "報銷總額新臺幣154,500元，超過新臺幣100,000元，由總經理核准。"


def test_an_invoice_outside_the_window_and_one_exactly_on_it(client, store):
    from datetime import date, timedelta
    claim = store.data["fn_claims"]["FYD-5101"]
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    claim["lines"][0]["invoice"]["issued_on"] = (submitted - timedelta(days=91)).isoformat()
    m = review(client, "FYD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "不在報銷期限內" and "在提交日期之前91日，超出報銷期限90日" in m["sentence"]
    claim["lines"][0]["invoice"]["issued_on"] = (submitted - timedelta(days=90)).isoformat()
    m = review(client, "FYD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "符合制度" and "在提交日期之前90日，恰為報銷期限90日，在期限內" in m["sentence"]
    claim["lines"][0]["invoice"]["issued_on"] = (submitted + timedelta(days=1)).isoformat()
    m = review(client, "FYD-5101")["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "不在報銷期限內" and "晚於報銷單的提交日期" in m["sentence"]


def test_the_amount_and_the_invoice_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "FYD-5108")["added_by_the_company"]
    m = worked["line_measures"][0]
    assert m["facts"]["difference"] == 360.0 and "兩者相差新臺幣360元，系統不判斷哪一處為準" in m["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "line": 1, "records": ["FYD-5108 第1行", "發票 SM00510801"],
        "sentence": m["sentence"] + "系統不閱讀發票和報銷單上的文字。"}]
    for ident in sorted(set(CASES) - {"FYD-5108"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_an_invoice_number_claimed_twice_is_listed_on_both_claims_and_points_at_no_one(client, store):
    worked = review(client, "FYD-5104")["added_by_the_company"]
    assert [(x["number"], x["lines"], x["elsewhere"]) for x in worked["duplicate_invoices"]] == \
        [("SM00500101", [1], [{"claim": "FYD-5001", "line": 1}])]
    assert worked["duplicate_invoices"][0]["sentence"].endswith("此為控制點，不指向任何人。")
    assert [x["number"] for x in review(client, "FYD-5001")["added_by_the_company"]["duplicate_invoices"]] == ["SM00500101"]
    for ident in sorted(set(CASES) - {"FYD-5104"}):
        assert review(client, ident)["added_by_the_company"]["duplicate_invoices"] == []
    # The same number on two lines of one claim is found too.
    claim = store.data["fn_claims"]["FYD-5101"]
    claim["lines"][1]["invoice"]["number"] = claim["lines"][0]["invoice"]["number"]
    dup = review(client, "FYD-5101")["added_by_the_company"]["duplicate_invoices"]
    assert [(x["lines"], x["elsewhere"]) for x in dup] == [([1, 2], [])] and "也在本單第2行報銷過" in dup[0]["sentence"]


def test_the_review_read_is_the_claim_as_submitted_with_the_measures_beside_it(client):
    whole = review(client, "FYD-5101")
    submitted = client.get("/finance/claims/FYD-5101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == submitted
    assert "review_drafts" not in submitted and submitted["drafts_on_file"] == {"expense_claim_reviews": 0}
    assert len(submitted["lines"]) == 2 and submitted["purpose"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/finance/records/read", params={"ids": "FYD-5101，FYR-5、RNE-1102, RNB-2 RND-3, FYD-5199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("FYD-5101", "報銷單"), ("FYR-5", "費用報銷辦法條目"), ("RNE-1102", "員工"), ("RNB-2", "法人主體"), ("RND-3", "部門")]
    assert r["not_held"] == ["FYD-5199"] and "系統中沒有：FYD-5199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"FYD-{n}" for n in range(5000, 5041))
    assert client.get("/finance/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/claims/FYD-5101", headers=H).json()
    r = client.post("/finance/claims/FYD-5101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "報銷單本身保持原樣" in r.json()["message"]
    again = client.post("/finance/claims/FYD-5101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/finance/claims/FYD-5101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "測試"
    after = client.get("/finance/claims/FYD-5101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提議：交財務專員：各項均符合費用報銷辦法。"
    body["rows"][0]["mark"] = " 符合制度 "
    r = client.post("/finance/claims/FYD-5101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "交財務專員：各項均符合費用報銷辦法"


@pytest.mark.parametrize("change", [
    {"proposal": "同意報銷"},
    {"rows": []},
    {"rows": [{"item": "第1行", "what_the_records_show": "x", "source": "-", "mark": "通過"}]},
    {"findings": [{"record": "FYD-5101", "quote": "x", "mark": "重要", "finding": "x", "line": "1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/finance/claims/FYD-5101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。")
    assert client.get("/finance/claims/FYD-5101/reviews", headers=H).json()["count"] == 0


def test_a_save_or_a_read_of_a_claim_the_system_does_not_hold_answers_404(client):
    r = client.post("/finance/claims/FYD-5199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and "未儲存任何內容" in r.json()["detail"]
    r = client.get("/finance/claims/FYD-5199/review", headers=H)
    assert r.status_code == 404 and r.json()["detail"].startswith("沒有編號為 FYD-5199 的報銷單。")


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/finance/claims", params={"status": "已報銷"}, headers=H).json()["count"] == 1
    assert client.get("/finance/claims", params={"claimant": "RNE-1202"}, headers=H).json()["count"] == 4
    none = client.get("/finance/claims", params={"claimant": "RNE-9999"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "財務系統中沒有符合條件的報銷單。"


def test_an_arriving_claim_is_a_copy_of_the_complete_one_with_invoice_numbers_of_its_own(client):
    made = client.post("/admin/simulate/expense-claim-submitted", headers=H).json()
    assert made["item_id"] == "FYD-5170" and made["system"] == "finance"
    worked = review(client, "FYD-5170")["added_by_the_company"]
    assert [m["standing"] for m in worked["line_measures"]] == CASES["FYD-5101"]
    assert worked["duplicate_invoices"] == []
    assert client.post("/admin/simulate/expense-claim-submitted", headers=H).json()["item_id"] == "FYD-5171"


# ---------------------------------------------------------------- the rules as documents, the sample claims

def maker():
    spec = importlib.util.spec_from_file_location("make_expense_rule_documents", ROOT / "tools" / "make_expense_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the taiwan pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_expense_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/FYD-*.txt")), ids=lambda p: p.name)
def test_a_sample_claim_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = review(client, ident)
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬資料：")
    assert read["purpose"] in text
    for line in read["lines"]:
        if line["invoice"]:
            assert line["invoice"]["number"] in text and line["invoice"]["item"] in text
            assert line["invoice"]["remark"] in text
    for note in read["notes"]:
        assert note["says"] in text
    for m in worked["line_measures"]:
        assert m["sentence"] in text, m["line"]
    assert worked["approval"]["sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the taiwan pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["FYD-5101-complete.txt", "FYD-5102-incomplete.txt"]


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/finance/claims/FYD-5101/reviews", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000"):
        for field in ("item", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/finance/claims/FYD-5101/reviews", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。"), field
        finding = {"record": "FYD-5101", "quote": blank, "mark": "無需提示", "finding": "x"}
        assert client.post("/finance/claims/FYD-5101/reviews", json={**good_body(), "findings": [finding]},
                           headers=H).status_code == 422
    assert client.get("/finance/claims/FYD-5101/reviews", headers=H).json()["count"] == 1


def test_the_descriptions_name_every_figure_of_an_invoice(client):
    invoice = client.get("/finance/claims/FYD-5101", headers=H).json()["lines"][0]["invoice"]
    assert {"item", "untaxed", "business_tax", "total", "remark"} <= set(invoice)
    document = client.get("/finance/openapi.json").json()
    for text in (document["info"]["description"], document["paths"]["/claims/{claim_id}"]["get"]["description"]):
        assert "品名、銷售額、營業稅、總計和備註" in text
