"""The finance system (المالية): the expense and advance rules, the claims as submitted, the review read with every line
measured, the invoices claimed twice, the settlement of an advance, the approval level and its approver, the read of
named records and the save of a draft check. Also the tax numbers held to the simulated scheme, the rules as documents
and the sample claims of the expense claim check, each held to the records of this company."""
import importlib.util
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import H, each

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "saudi" / "agents" / "expense-claim-check"

FITS, FAULTY, NO_DECISION = "ضمن اللائحة", "بيانات ناقصة", "قرار انتداب غير مستوف"
CASES = {
    "GEX-5001": [FITS], "GEX-5101": [FITS, FITS, FITS], "GEX-5102": [FITS, FITS, "جمع بين البدل والفاتورة"],
    "GEX-5103": [FITS, FITS, FITS], "GEX-5104": [FITS], "GEX-5105": [FAULTY, FAULTY], "GEX-5106": [FITS],
    "GEX-5107": [FITS, FITS], "GEX-5108": ["اختلاف المبلغ"], "GEX-5109": ["تجاوز السقف", FITS, FITS], "GEX-5110": [FITS],
    "GEX-5111": [NO_DECISION, NO_DECISION], "GEX-5112": ["موافقة مسبقة غير موجودة"], "GEX-5113": [FITS, FITS],
    "GEX-5114": ["تجاوز مدة التقديم"], "GEX-5115": ["مستند ناقص", FITS],
}
HEAD, MANAGER = "رئيس القسم", "مدير الإدارة"
APPROVALS = {  # the total, the level it needs, the person who approves, whether that person stands in for the level
    "GEX-5001": (1150.0, HEAD, "GME-1302", False), "GEX-5101": (2058.5, MANAGER, "GME-1801", False),
    "GEX-5102": (3092.5, MANAGER, "GME-2001", False), "GEX-5103": (2000.0, HEAD, "GME-2002", False),
    "GEX-5104": (1150.0, HEAD, "GME-1302", False), "GEX-5105": (1287.5, HEAD, "GME-2002", False),
    "GEX-5106": (747.5, HEAD, "GME-2001", True), "GEX-5107": (502.5, HEAD, "GME-1802", False),
    "GEX-5108": (874.0, HEAD, "GME-1701", True), "GEX-5109": (3795.0, MANAGER, "GME-1801", False),
    "GEX-5110": (345.0, HEAD, "GME-1501", True), "GEX-5111": (2700.0, MANAGER, "GME-1701", False),
    "GEX-5112": (1150.0, HEAD, "GME-2001", True), "GEX-5113": (1960.0, HEAD, "GME-2002", False),
    "GEX-5114": (230.0, HEAD, "GME-2102", False), "GEX-5115": (258.75, HEAD, "GME-1601", True),
}


def review(client, ident):
    r = client.get(f"/finance/claims/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return review(client, ident)["added_by_the_company"]


def measure(client, ident, line=1):
    return worked(client, ident)["line_measures"][line - 1]


def good_body():
    return {"rows": [{"item": "البند 1 سكن", "what_the_records_show": "المبلغ يساوي إجمالي الفاتورة.",
                      "source": "GEX-5101 البند 1، الفاتورة WS-20655", "mark": FITS, "rule": ""}],
            "proposal": "إحالة إلى محاسب المصروفات: بنود المطالبة ضمن اللائحة", "summary": "للمراجعة.", "drafted_by": "مراجع"}


# ---------------------------------------------------------------- the seed

def test_every_tax_number_of_a_document_follows_the_simulated_scheme_but_the_faulty_one(store):
    numbers = {}
    for c in store.data["fn_claims"].values():
        for x in c["lines"]:
            paper = x["document"] or {}
            for number in (paper.get("issuer_tax_number"), paper.get("buyer_tax_number")):
                if number:
                    numbers.setdefault(number, set()).add((c["id"], x["line"]))
    faulty = {n: where for n, where in numbers.items() if not re.fullmatch(r"399900000\d{5}3", n)}
    assert faulty == {"39990000000304": {("GEX-5105", 2)}}


def test_the_issuers_are_held_as_text_and_none_is_a_counterparty(store):
    from saudi_company.seed_finance import OUTSIDE_NAMES
    held = {(x["document"] or {}).get("issuer") for c in store.data["fn_claims"].values() for x in c["lines"]} - {None, ""}
    assert held == set(OUTSIDE_NAMES)
    assert not held & {p["name"] for p in store.data["rg_counterparties"].values()}


def test_every_travel_decision_counts_its_own_days_and_nights(store):
    for t in store.data["fn_travel_decisions"].values():
        days = (date.fromisoformat(t["to"]) - date.fromisoformat(t["from"])).days
        assert (t["days"], t["nights"]) == (days + 1, days), t["id"]


# ---------------------------------------------------------------- the rules and the measures

def test_the_rules_hold_eight_items_with_the_figures_the_system_measures_with(client):
    items = client.get("/finance/expense-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"GER-{n}" for n in range(1, 9)]
    assert items[0]["receipt_up_to"] == 100 and items[1]["tax_invoice_from"] == 1000 and items[2]["tax_percent"] == 15
    assert items[3]["days"] == 30 and items[6]["days"] == 10
    assert items[4]["ceilings"]["سكن"] == {"الفئة الأولى": 600, "الفئة الثانية": 900}
    assert items[5]["allowance"] == {"الفئة الأولى": 500, "الفئة الثانية": 700}
    assert [(b["level"], b["up_to"]) for b in items[7]["levels"]] == [(HEAD, 2000), (MANAGER, 10000), ("المدير المالي", None)]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_claim_is_measured_line_by_line(client, ident):
    w = worked(client, ident)
    assert [m["standing"] for m in w["line_measures"]] == CASES[ident]
    assert w["standing_by_line"] == {str(m["line"]): m["standing"] for m in w["line_measures"]}
    assert {x["line"] for x in w["rule_text"]} == {m["line"] for m in w["line_measures"] if m["standing"] != FITS}
    a = w["approval"]
    assert (a["total"], a["level"], a["approver"], a["in_place"]) == APPROVALS[ident] and w["claim_total"] == a["total"]


def test_amounts_and_days_on_a_limit_are_inside_it_and_the_sentence_says_so(client):
    first, second, third = (measure(client, "GEX-5103", n)["sentence"] for n in (1, 2, 3))
    assert "الضريبة 78.27 ريال، والمحسوب 78.26 ريال، والفرق هللة واحدة، وهو يساوي الحد المسموح تمامًا، فيُعد ضمنه." in first
    assert "30 يومًا، وهذا يساوي المدة تمامًا، فيُعد ضمنها." in first
    assert "السقف 600.00 ريال (1 × 600.00)، والمبلغ 600.00 ريال يساوي السقف تمامًا، فيُعد ضمنه." in second
    assert "السقف 800.00 ريال (8 × 100.00)، والمبلغ 800.00 ريال يساوي السقف تمامًا، فيُعد ضمنه." in third
    assert worked(client, "GEX-5103")["approval"]["sentence"].startswith(
        "مجموع المطالبة يساوي 2,000.00 ريال تمامًا، فيبقى ضمن صلاحية رئيس القسم: مها الذعلوقي")
    assert ("إيصال غير ضريبي بمبلغ 100.00 ريال، وذُكر سبب تعذر الفاتورة، وهذا يساوي الحد 100.00 ريال تمامًا، فيُعد ضمنه."
            in measure(client, "GEX-5107", 2)["sentence"])


def test_one_halala_or_one_day_more_goes_over(client, store):
    claim = store.data["fn_claims"]["GEX-5103"]
    paper = claim["lines"][0]["document"]
    paper["tax"] = 78.28
    m = measure(client, "GEX-5103")
    assert m["standing"] == "اختلاف الضريبة" and "والفرق 0.02 ريال، وهذا يتجاوز الحد المسموح وهو هللة واحدة." in m["sentence"]
    assert worked(client, "GEX-5103")["rule_text"][0]["rule"] == "GER-3"
    paper["tax"] = 78.27
    submitted = date.fromisoformat(claim["submitted_at"][:10])
    paper["issued_on"] = (submitted - timedelta(days=31)).isoformat()
    m = measure(client, "GEX-5103")
    assert m["standing"] == "تجاوز مدة التقديم" and "31 يومًا، وهذا يتجاوز مدة 30 يومًا بمقدار يوم واحد." in m["sentence"]
    paper["issued_on"] = (submitted + timedelta(days=1)).isoformat()
    assert "لاحق لتاريخ التقديم" in measure(client, "GEX-5103")["sentence"]
    paper["issued_on"] = submitted.isoformat()
    assert "هو تاريخ التقديم نفسه" in measure(client, "GEX-5103")["sentence"]
    lodging = claim["lines"][1]
    lodging["amount"] = lodging["document"]["total"] = 600.01
    m = measure(client, "GEX-5103", 2)
    assert m["standing"] == "تجاوز السقف" and "يتجاوز السقف بمقدار 0.01 ريال." in m["sentence"]
    assert worked(client, "GEX-5103")["approval"]["level"] == MANAGER


def test_the_document_a_line_needs(client, store):
    assert "المستند المرفق إيصال بطاقة، ولا يُقبل وحده." in measure(client, "GEX-5115")["sentence"]
    line = store.data["fn_claims"]["GEX-5107"]["lines"][1]
    line["reason"] = ""
    m = measure(client, "GEX-5107", 2)
    assert m["standing"] == "مستند ناقص" and "ولم يُذكر سبب تعذر الفاتورة" in m["sentence"]
    line["reason"], line["amount"], line["document"]["total"] = "لا توجد فاتورة", 100.01, 100.01
    m = measure(client, "GEX-5107", 2)
    assert m["standing"] == "مستند ناقص" and "يتجاوز الحد 100.00 ريال بمقدار 0.01 ريال." in m["sentence"]
    line["document"]["kind"] = "عرض سعر"
    assert "المستند المرفق عرض سعر، ولا يُقبل وحده." in measure(client, "GEX-5107", 2)["sentence"]
    line["document"] = None
    m = measure(client, "GEX-5107", 2)
    assert m["standing"] == "مستند ناقص" and "لا يوجد مستند مرفق بالبند." in m["sentence"]


def test_what_an_invoice_must_show(client, store):
    first, second = (measure(client, "GEX-5105", n)["sentence"] for n in (1, 2))
    assert "إجمالي الفاتورة يساوي 1,000.00 ريال تمامًا، وعند هذا الحد تجب فاتورة ضريبية باسم الشركة." in first
    assert "الرقم الضريبي للمورد 39990000000304 مكون من 14 رقمًا، والمطلوب 15 رقمًا أولها 3 وآخرها 3." in second
    paper = store.data["fn_claims"]["GEX-5101"]["lines"][0]["document"]
    paper["buyer_name"] = "شركة غيمران القابضة"
    m = measure(client, "GEX-5101")
    assert m["standing"] == FAULTY and "والشركة المتحملة للتكلفة غيمران للمقاولات والصيانة" in m["sentence"]
    paper["buyer_name"], paper["qr_code"], paper["description"] = "غيمران للمقاولات والصيانة", False, ""
    m = measure(client, "GEX-5101")
    assert m["standing"] == FAULTY and "لا يظهر في الفاتورة: وصف المشتريات، رمز الاستجابة السريعة." in m["sentence"]


def test_the_travel_decision_behind_a_line(client, store):
    assert "صدر قرار الانتداب GTD-705 في 21 نوفمبر 2026، وبدأ السفر في 20 نوفمبر 2026، أي قبل صدور القرار." in \
        measure(client, "GEX-5111")["sentence"]
    assert ("قرار الانتداب GTD-702 على أساس البدل الشامل، ويغطي السكن والوجبات والتنقل الداخلي من 17 نوفمبر 2026 إلى 20 نوفمبر "
            "2026، وتاريخ هذه الفاتورة 19 نوفمبر 2026 يقع ضمن هذه الأيام.") in measure(client, "GEX-5102", 3)["sentence"]
    decision = store.data["fn_travel_decisions"]["GTD-705"]
    decision["issued_on"] = decision["from"]
    m = measure(client, "GEX-5111")
    assert m["standing"] == FITS and "في يوم صدور القرار، فيُعد مستوفيًا." in m["sentence"]
    decision["employee"] = "GME-1702"
    assert measure(client, "GEX-5111")["standing"] == NO_DECISION
    claim = store.data["fn_claims"]["GEX-5111"]
    claim["travel_decision_id"] = None
    assert [m["standing"] for m in worked(client, "GEX-5111")["line_measures"]] == [NO_DECISION, FITS]
    claim["travel_decision_id"] = "GTD-799"
    assert "قرار الانتداب GTD-799 غير مسجل في النظام المالي." in measure(client, "GEX-5111")["sentence"]


def test_the_guests_and_the_prior_approval_of_hospitality(client, store):
    m = measure(client, "GEX-5112")
    assert "نصيب الشخص 95.83 ريال." in m["sentence"] and "يتجاوز 1,000.00 ريال بمقدار 150.00 ريال" in m["sentence"]
    line = store.data["fn_claims"]["GEX-5112"]["lines"][0]
    day = line["document"]["issued_on"]
    line["prior_approval"] = {"approved_on": day, "approved_by": "GME-2001"}
    assert measure(client, "GEX-5112")["standing"] == FITS
    line["prior_approval"]["approved_by"] = "GME-2002"
    assert "وليس في مستوى مدير الإدارة." in measure(client, "GEX-5112")["sentence"]
    line["prior_approval"] = {"approved_on": (date.fromisoformat(day) + timedelta(days=1)).isoformat(), "approved_by": "GME-2001"}
    m = measure(client, "GEX-5112")
    assert m["standing"] == "موافقة مسبقة غير موجودة" and "بعد يوم الضيافة" in m["sentence"]
    line["guests"] = " "
    m = measure(client, "GEX-5112")
    assert m["standing"] == "بيانات الضيافة ناقصة" and m["found"] == ["بيانات الضيافة ناقصة", "موافقة مسبقة غير موجودة"]


def test_the_group_comes_from_the_registry(client, store):
    assert worked(client, "GEX-5109")["staff_group"] == {
        "level": "موظف", "group": "الفئة الأولى", "sentence": "المستوى الوظيفي لمقدم المطالبة موظف، فتُطبق سقوف الفئة الأولى."}
    store.data["fn_claims"]["GEX-5109"]["claimant"] = "GME-1801"
    store.data["fn_travel_decisions"]["GTD-704"]["employee"] = "GME-1801"
    w = worked(client, "GEX-5109")
    assert w["staff_group"]["group"] == "الفئة الثانية" and w["line_measures"][0]["standing"] == FITS


def test_the_finance_manager_and_the_chief_executive_approve_by_rule_eight(client, store):
    claim = store.data["fn_claims"]["GEX-5106"]
    line = claim["lines"][0]
    line["amount"] = 10000
    assert worked(client, "GEX-5106")["approval"]["sentence"].startswith("مجموع المطالبة يساوي 10,000.00 ريال تمامًا، فيبقى ضمن صلاحية مدير الإدارة: ")
    line["amount"] = 10000.01
    a = worked(client, "GEX-5106")["approval"]
    assert (a["level"], a["approver"], a["in_place"]) == ("المدير المالي", "GME-1201", False)
    claim["claimant"] = "GME-1201"
    a = worked(client, "GEX-5106")["approval"]
    assert (a["approver"], a["in_place"]) == ("GME-1000", True) and "ولا يعتمد أحد مطالبته" in a["sentence"]


def test_the_settlement_of_an_advance(client, store):
    a = worked(client, "GEX-5109")["advance"]
    assert (a["id"], a["days"], a["standing"], a["balance"]) == ("GAV-801", 12, "تجاوز مدة التسوية", 1205.0)
    assert "والمتبقي 1,205.00 ريال يُعاد إلى الشركة." in a["sentence"]
    assert a["sentence"].endswith("أي بعد 12 يومًا، وهذا يتجاوز مدة 10 أيام بمقدار يومين.")
    assert worked(client, "GEX-5101")["advance"] is None
    claim = store.data["fn_claims"]["GEX-5109"]
    claim["task_ended_on"] = (date.fromisoformat(claim["submitted_at"][:10]) - timedelta(days=10)).isoformat()
    store.data["fn_advances"]["GAV-801"]["amount"] = 3000
    a = worked(client, "GEX-5109")["advance"]
    assert a["standing"] == "ضمن المدة" and a["balance"] == -795.0 and "والزيادة 795.00 ريال تُصرف للموظف." in a["sentence"]
    assert a["sentence"].endswith("وهذا يساوي المدة تمامًا، فيُعد ضمنها.")


def test_the_amount_and_the_invoice_that_differ_are_listed_and_neither_is_chosen(client):
    said = "مبلغ البند 874.00 ريال، وإجمالي الفاتورة 847.00 ريال، والفرق 27.00 ريال. ولا يحدد النظام أيهما الصحيح."
    w = worked(client, "GEX-5108")
    assert said in w["line_measures"][0]["sentence"] and w["line_measures"][0]["facts"]["difference"] == 27.0
    assert [(x["line"], x["records"]) for x in w["records_that_may_disagree"]] == [(1, ["GEX-5108 البند 1", "BS-5560"])]
    for ident in sorted(set(CASES) - {"GEX-5108"}):
        assert worked(client, ident)["records_that_may_disagree"] == []


def test_an_invoice_claimed_twice_is_listed_on_both_claims_and_points_at_no_one(client, store):
    dup = worked(client, "GEX-5104")["duplicate_invoices"]
    assert [(x["number"], x["lines"], x["elsewhere"]) for x in dup] == \
        [("WS-20417", [1], [{"claim": "GEX-5001", "line": 1, "status": "مصروفة"}])]
    assert dup[0]["sentence"] == ("الفاتورة رقم WS-20417 من فندق سدرانا واردة أيضًا في المطالبة GEX-5001 (مصروفة). هذه نقطة رقابية، "
                                  "ولا تنسب خطأ إلى أحد.")
    assert [x["number"] for x in worked(client, "GEX-5001")["duplicate_invoices"]] == ["WS-20417"]
    for ident in sorted(set(CASES) - {"GEX-5104", "GEX-5001"}):
        assert worked(client, ident)["duplicate_invoices"] == []
    first, second = (x["document"] for x in store.data["fn_claims"]["GEX-5101"]["lines"][:2])
    second["number"] = first["number"]  # the same number from another issuer is another invoice
    assert worked(client, "GEX-5101")["duplicate_invoices"] == []
    second["issuer_tax_number"] = first["issuer_tax_number"]
    dup = worked(client, "GEX-5101")["duplicate_invoices"]
    assert [(x["lines"], x["elsewhere"]) for x in dup] == [([1, 2], [])] and "البند 2 من المطالبة نفسها" in dup[0]["sentence"]


def test_no_sentence_of_the_system_quotes_words_a_person_wrote(client, store):
    for ident in CASES:
        whole = review(client, ident)
        added = str(whole["added_by_the_company"])
        words = [whole["purpose"], *whole["notes"], *(x["reason"] for x in whole["lines"]), *(x.get("guests", "") for x in whole["lines"])]
        assert not [w for w in words if w and w in added]


# ---------------------------------------------------------------- the reads

def test_the_review_read_is_the_claim_as_submitted_with_the_measures_beside_it(client):
    whole = review(client, "GEX-5101")
    submitted = client.get("/finance/claims/GEX-5101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == submitted
    assert "review_drafts" not in submitted and submitted["drafts_on_file"] == {"expense_claim_reviews": 0}


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/finance/records/read", params={"ids": "GEX-5109، GER-5 GTD-704, GAV-801,GME-1803 GMC-3 GMD-9 GEX-5199"},
                   headers=H).json()
    assert [i["id"] for i in r["items"]] == ["GEX-5109", "GER-5", "GTD-704", "GAV-801", "GME-1803", "GMC-3", "GMD-9"]
    assert r["not_held"] == ["GEX-5199"] and "أرقام غير مسجلة: GEX-5199." in r["sentence"]
    assert "review_drafts" not in r["items"][0]["held"] and "drafts_on_file" not in r["items"][0]["held"]
    too_many = ", ".join(f"GEX-{n}" for n in range(5000, 5041))
    assert client.get("/finance/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_the_list_filters_and_says_when_nothing_matches(client):
    assert client.get("/finance/claims", params={"status": "مصروفة"}, headers=H).json()["count"] == 1
    assert client.get("/finance/claims", params={"claimant": "GME-1803"}, headers=H).json()["count"] == 3
    none = client.get("/finance/claims", params={"claimant": "GME-9999"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "لا توجد مطالبة مطابقة."


def test_a_claim_the_system_does_not_hold_answers_404(client):
    r = client.get("/finance/claims/GEX-5199/review", headers=H)
    assert r.status_code == 404 and r.json()["detail"] == (
        "لا توجد مطالبة برقم GEX-5199. المطالبة غير مسجلة في النظام المالي. لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء.")
    assert client.post("/finance/claims/GEX-5199/reviews", json=good_body(), headers=H).status_code == 404


# ---------------------------------------------------------------- the save

def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/claims/GEX-5101", headers=H).json()
    empty = client.get("/finance/claims/GEX-5101/reviews", headers=H).json()
    assert empty["count"] == 0 and "لا توجد نتيجة تدقيق محفوظة" in empty["sentence"]
    r = client.post("/finance/claims/GEX-5101/reviews", json=good_body(), headers=H).json()
    assert r["applied"] is True and r["kind"] == "draft" and r["draft"]["version"] == 1
    assert "وبقيت المطالبة كما قُدمت." in r["message"]
    assert client.post("/finance/claims/GEX-5101/reviews", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/finance/claims/GEX-5101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "مراجع"
    after = client.get("/finance/claims/GEX-5101", headers=H).json()
    assert after.pop("drafts_on_file") != before.pop("drafts_on_file") and after == before


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"], body["rows"][0]["mark"] = "الاقتراح: " + body["proposal"] + ".", f" {FITS} "
    r = client.post("/finance/claims/GEX-5101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == good_body()["proposal"]


@pytest.mark.parametrize("change", [
    {"proposal": "تُعتمد"}, {"rows": []},
    {"rows": [{"item": "البند 1", "what_the_records_show": "x", "source": "-", "mark": "معتمد"}]},
    {"findings": [{"record": "GEX-5101", "quote": "x", "mark": "مهم", "finding": "x", "line": 1}]},
    *({"findings": [{"record": "GEX-5101", "quote": "x", "mark": "للتحقق", "finding": "x", "line": bad}]}
      for bad in ("البند 1", "1، 2", "01", 1.0, 0, -1, True, [1], 101)),
])
def test_a_save_off_the_lists_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/finance/claims/GEX-5101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("في الطلب خطأ. لم يجر حفظ أي شيء.")
    assert client.get("/finance/claims/GEX-5101/reviews", headers=H).json()["count"] == 0


def test_the_line_of_a_finding_is_one_of_the_claim(client):
    def body(line):
        return {**good_body(), "findings": [{"record": "GEX-5101", "quote": "وجبات", "mark": "للتحقق", "finding": "x", "line": line}]}
    for sent, kept in ((2, 2), (" 2 ", 2), (None, None), ("", None), ("لا يوجد", None)):
        r = client.post("/finance/claims/GEX-5101/reviews", json=body(sent), headers=H)
        assert r.status_code == 200 and r.json()["draft"]["findings"][0]["line"] == kept
    r = client.post("/finance/claims/GEX-5101/reviews", json=body(4), headers=H)
    assert r.status_code == 409 and r.json()["detail"] == (
        "لا يوجد في المطالبة GEX-5101 بند برقم 4، وأرقام بنودها من 1 إلى 3. لم يجر حفظ أي شيء.")


def test_an_arriving_claim_is_a_copy_of_the_clean_one_with_invoice_numbers_of_its_own(client):
    made = client.post("/admin/simulate/expense-claim-submitted", headers=H).json()
    assert made["item_id"] == "GEX-5170" and made["system"] == "finance"
    w = worked(client, "GEX-5170")
    assert [m["standing"] for m in w["line_measures"]] == CASES["GEX-5101"] and w["duplicate_invoices"] == []
    assert "الفاتورة WS-20655-5170" in w["line_measures"][0]["source"]
    assert client.post("/admin/simulate/expense-claim-submitted", headers=H).json()["item_id"] == "GEX-5171"


# ---------------------------------------------------------------- the rules as documents, the sample claims

def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    spec = importlib.util.spec_from_file_location("make_expense_rule_documents", ROOT / "tools" / "make_expense_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_expense_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", each(sorted(AGENT.glob("sample-data/GEX-*.txt")), "sample claim"), ids=lambda p: getattr(p, "name", "none"))
def test_a_sample_claim_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    w = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("بيانات محاكاة")
    assert read["purpose"] in text and all(note in text for note in read["notes"])
    for line in read["lines"]:
        assert line["statement"] in text and line["reason"] in text
        for key in ("number", "issuer", "issuer_tax_number", "description"):
            assert (line["document"] or {}).get(key, "") in text
    assert all(m["sentence"] in text for m in w["line_measures"])
    assert w["approval"]["sentence"] in text and w["travel_decision"]["sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["GEX-5101-complete.txt", "GEX-5102-incomplete.txt"]
