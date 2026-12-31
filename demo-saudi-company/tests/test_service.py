"""The service system (خدمة العملاء): the after-sales rules, the customer accounts, the products, the sales invoices and
the tickets as received; the review read with every rule measured, held to a warranty and a compensation on the limit,
the return period, the last days of a visit and of a first answer, the third ticket and an invoice of another account;
the read of named records and the save of a draft handling note. Also the rules as documents and the sample tickets of
the ticket agent, each held to the records of this company."""
import importlib.util
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import H, each, make_env
from saudi_company.app import create_app
from saudi_company.seed_common import add_months, days_between
from saudi_company.seed_service import w_after, warranty_end

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "saudi" / "agents" / "customer-ticket-handling"

IN, COMPRESSOR, OUT, NOT_COVERED = "ضمن الضمان", "ضمان الضاغط فقط", "خارج الضمان", "غير مشمول بالضمان"
NOT_HELD, OTHER = "الفاتورة غير مسجلة", "الفاتورة لا تطابق العميل"
REPORT, NO, FREE, LABOUR, CHARGED = "يحدده تقرير الفني", "لا ينطبق", "على الشركة", "أجور اليد على العميل", "على العميل"
RETURN_OUT, RETURN_IN, RETURN_NO = "خارج مدة الاسترجاع", "ضمن مدة الاسترجاع", "غير قابل للاسترجاع"
ON, LATE, UNDER, OVER = "ضمن الموعد", "متجاوز للموعد", "ضمن الحد", "يتجاوز الحد"
CLEAR, RAISED = "لا تنطبق حالة مسجلة", "تنطبق حالة تصعيد"
PLAIN = [IN, REPORT, NO, FREE, ON, NO, CLEAR, ON]
CASES = {  # the marks of GSR-1 to GSR-8
    "GST-7001": PLAIN, "GST-7002": PLAIN, "GST-7101": PLAIN,
    "GST-7102": [OUT, REPORT, NO, CHARGED, ON, NO, CLEAR, ON],
    "GST-7103": [IN, NO, RETURN_OUT, NO, NO, NO, CLEAR, ON],
    "GST-7104": [IN, REPORT, NO, FREE, ON, UNDER, CLEAR, ON],
    "GST-7105": [IN, NO, NO, NO, NO, OVER, RAISED, ON],
    "GST-7106": [IN, REPORT, NO, FREE, LATE, NO, CLEAR, LATE],
    "GST-7107": PLAIN, "GST-7108": PLAIN, "GST-7109": PLAIN,
    "GST-7110": [OTHER, REPORT, NO, NO, ON, NO, CLEAR, ON],
    "GST-7111": [COMPRESSOR, REPORT, NO, LABOUR, ON, NO, CLEAR, ON],
    "GST-7112": [IN, NO, NO, NO, NO, NO, CLEAR, ON],
    "GST-7113": PLAIN,
}


def review(client, ident):
    r = client.get(f"/service/tickets/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return review(client, ident)["added_by_the_company"]


def marks(client, ident):
    return [m["standing"] for m in worked(client, ident)["rule_measures"]]


def measure(client, ident, number):
    return worked(client, ident)["rule_measures"][number - 1]


def good_body():
    return {"rows": [{"rule": "GSR-1 مدة الضمان", "what_the_records_show": "فالبلاغ ضمن الضمان.", "source": "GST-7101، GSO-6101",
                      "mark": IN}], "kinds": ["صيانة"],
            "proposal": "إحالة إلى مسؤول خدمة العملاء: البلاغ ضمن لائحة خدمات ما بعد البيع", "summary": "للمراجعة.",
            "customer_reply": "السلام عليكم ورحمة الله وبركاته،", "drafted_by": "مراجع"}


# ---------------------------------------------------------------- the seed

def test_every_ticket_names_an_account_and_a_product_the_company_holds(store):
    d = store.data
    for t in d["sv_tickets"].values():
        assert t["account_id"] in d["sv_accounts"] and t["product_id"] in d["sv_products"], t["id"]
        invoice = d["sv_orders"][t["invoice_id"]]
        assert invoice["product_id"] == t["product_id"], t["id"]
        assert (invoice["account_id"] == t["account_id"]) == (t["id"] != "GST-7110")
        assert t["received_at"][:10] >= invoice["received_on"] >= invoice["invoiced_on"], t["id"]


def test_a_company_customer_is_the_counterparty_of_the_registry_and_a_person_is_none(store):
    for a in store.data["sv_accounts"].values():
        if a["category"] == "أفراد":
            assert a["counterparty_id"] is None and a["email"].endswith("@example.com")
        else:
            assert store.data["rg_counterparties"][a["counterparty_id"]]["name"] == a["name"] and a["email"].endswith(".example.sa")
        assert a["salutation"].endswith(a["name"])


def test_a_price_holds_the_tax_of_fifteen_percent(store):
    for p in store.data["sv_products"].values():
        assert round(p["net"] * 1.15, 2) == p["price"], p["id"]


@pytest.mark.parametrize("today", ["2026-11-30", "2026-12-31", "2027-03-01", "2027-03-31", "2028-02-29", "2028-03-01", "2028-03-31",
                                   "2028-04-02", "2027-08-29", "2030-02-28", "2030-03-01", "2026-02-28", "2026-03-01"])
def test_the_dates_that_hang_on_a_limit_hold_on_any_company_date(today):
    """The warranty that ended thirty days before the ticket, the one that ends on its day, the sixtieth day of a part,
    and every other mark, on a company date at the end of a short month or on a day off as on any other."""
    client = TestClient(create_app(make_env(SAUDI_TODAY=today)))
    over, last = worked(client, "GST-7102"), review(client, "GST-7104")
    assert over["rule_measures"][0]["facts"]["days_after_the_end"] == 30
    assert last["added_by_the_company"]["rule_measures"][0]["facts"]["warranty_end"] == last["received_at"][:10]
    assert "وهو اليوم الأخير من الضمان، فيُعد ضمنه." in measure(client, "GST-7113", 1)["sentence"]
    for ident, wanted in CASES.items():
        assert marks(client, ident) == wanted, ident


def test_the_last_day_of_a_warranty_is_the_day_before_the_same_day():
    assert warranty_end("2024-11-30", 24) == "2026-11-29" and warranty_end("2026-09-28", 0, 60) == "2026-11-26"
    assert add_months("2024-01-31", 1) == "2024-02-29" and warranty_end("2024-08-31", 6) == "2025-02-27"


def test_a_working_day_is_counted_from_the_day_after(store):
    assert w_after("2026-11-26", 1) == "2026-11-29" and w_after("2026-11-29", 3) == "2026-12-02"
    assert w_after("2026-11-27", 1) == "2026-11-29" and w_after("2026-11-25", 1) == "2026-11-26"


# ---------------------------------------------------------------- the rules and the measures

def test_the_rules_hold_eight_items_with_the_figures_the_system_measures_with(client):
    items = client.get("/service/service-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"GSR-{n}" for n in range(1, 9)]
    assert items[0]["months"] == {"وحدة تكييف": 24, "جهاز متنقل": 12} and items[0]["days"] == {"قطعة غيار": 60}
    assert items[0]["compressor_months"] == 60 and items[0]["no_warranty"] == ["مادة استهلاكية"]
    assert items[2]["days"] == {"توصيل": 14, "من المعرض": 7} and items[3]["inspection_fee"] == 150
    assert items[4]["working_days"] == {"عقد صيانة": 1, "منشآت": 2, "أفراد": 3}
    assert (items[5]["percent"], items[5]["most"], items[6]["tickets"], items[6]["days"], items[7]["working_days"]) == (10, 500, 3, 90, 1)


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_ticket_is_measured_rule_by_rule(client, ident):
    w = worked(client, ident)
    assert [m["standing"] for m in w["rule_measures"]] == CASES[ident]
    assert w["standing_by_rule"] == {m["rule"]: m["standing"] for m in w["rule_measures"]}
    assert list(w["standing_by_rule"]) == [f"GSR-{n}" for n in range(1, 9)]
    assert all(m["source"].split("، ")[0] == ident and m["sentence"].endswith(".") for m in w["rule_measures"])


def test_a_figure_on_a_limit_is_inside_it_and_one_more_is_not(client, store):
    assert measure(client, "GST-7104", 1)["sentence"].endswith(
        "بتاريخ 30 نوفمبر 2024، وينتهي ضمانه (24 شهرًا) في 29 نوفمبر 2026، واستُلم البلاغ في 29 نوفمبر 2026، وهو اليوم الأخير من "
        "الضمان، فيُعد ضمنه.")
    assert measure(client, "GST-7104", 6)["sentence"] == (
        "المبلغ المطلوب 368.00 ريال، و10% من سعر المنتج 368.00 ريال، فالحد 368.00 ريال، والمبلغ يساوي الحد تمامًا، فيُعد ضمنه.")
    ticket, invoice = store.data["sv_tickets"]["GST-7104"], store.data["sv_orders"]["GSO-6104"]
    ticket["amount_asked"] = 368.01
    assert measure(client, "GST-7104", 6)["sentence"].endswith("والمبلغ يتجاوز الحد بمقدار 0.01 ريال.")
    assert marks(client, "GST-7104")[5:7] == [OVER, RAISED]
    invoice["invoiced_on"] = "2024-11-29"
    m = measure(client, "GST-7104", 1)
    assert m["standing"] == OUT and m["sentence"].endswith("بعد انتهاء الضمان بمقدار يوم واحد.")


def test_the_lower_of_the_share_and_the_most_is_the_limit(client, store):
    assert measure(client, "GST-7105", 6)["sentence"] == (
        "المبلغ المطلوب 2,500.00 ريال، و10% من سعر المنتج 1,380.00 ريال، فالحد 500.00 ريال، والمبلغ يتجاوز الحد بمقدار 2,000.00 "
        "ريال.")
    store.data["sv_tickets"]["GST-7105"]["amount_asked"] = 499.99
    assert measure(client, "GST-7105", 6)["sentence"].endswith("فالحد 500.00 ريال، والمبلغ ضمن الحد.")


def test_the_compressor_outlives_the_unit_and_then_ends_too(client, store):
    assert measure(client, "GST-7111", 1)["sentence"].endswith(
        "والقطعة المسجلة هي الضاغط، وينتهي ضمانه (60 شهرًا) في 12 يونيو 2029، فالقطعة ضمن الضمان.")
    store.data["sv_tickets"]["GST-7111"]["part"] = None
    assert marks(client, "GST-7111")[0:4:3] == [OUT, CHARGED]
    store.data["sv_tickets"]["GST-7111"]["part"] = "الضاغط"
    store.data["sv_orders"]["GSO-6111"]["invoiced_on"] = "2021-11-29"
    m = measure(client, "GST-7111", 1)
    assert m["standing"] == OUT and "وينتهي ضمانه (60 شهرًا) في 28 نوفمبر 2026، بعد انتهاء الضمان" in m["sentence"]


def test_a_consumable_has_no_warranty_and_a_contract_customer_pays_no_inspection(client, store):
    store.data["sv_tickets"]["GST-7101"]["product_id"] = "GSM-8"
    first, cost = measure(client, "GST-7101", 1), measure(client, "GST-7101", 4)
    assert first["standing"] == NOT_COVERED and first["sentence"].endswith("من فئة «مادة استهلاكية»، ولا ضمان لهذه الفئة.")
    assert cost["standing"] == CHARGED and "لا تُحسب رسوم معاينة على عملاء عقود الصيانة" in cost["sentence"]
    assert "150" not in cost["sentence"] and "رسوم المعاينة 150 ريالًا" in measure(client, "GST-7102", 4)["sentence"]


def test_the_return_period_by_the_way_the_product_was_received(client, store):
    assert measure(client, "GST-7103", 3)["sentence"] == (
        "استلم العميل المنتج من المعرض في 20 نوفمبر 2026، ومدة الاسترجاع 7 أيام، واستُلم البلاغ بعد 9 أيام، وهذا يتجاوز المدة "
        "بمقدار يومين.")
    invoice, ticket = store.data["sv_orders"]["GSO-6103"], store.data["sv_tickets"]["GST-7103"]
    invoice["received_on"] = "2026-11-22"
    m = measure(client, "GST-7103", 3)
    assert m["standing"] == RETURN_IN and m["sentence"].endswith("بعد 7 أيام، وهذا يساوي المدة تمامًا، فيُعد ضمنها.")
    invoice["received_on"], invoice["delivery"] = "2026-11-20", "توصيل"
    m = measure(client, "GST-7103", 3)
    assert m["standing"] == RETURN_IN and "بالتوصيل" in m["sentence"] and m["sentence"].endswith("بعد 9 أيام، ضمن المدة.")
    ticket["unit_state"] = "مستخدم"
    m = measure(client, "GST-7103", 3)
    assert m["standing"] == RETURN_NO and m["sentence"].endswith("«مستخدم»، ويُشترط أن يكون غير مستخدم وغير مركب.")


def test_a_last_day_passes_only_when_it_is_over(client, store):
    assert measure(client, "GST-7106", 5)["sentence"] == (
        "الموعد الأخير للزيارة 26 نوفمبر 2026، ولم يُسجل موعد زيارة، وانقضى الموعد منذ يومي عمل.")
    assert measure(client, "GST-7106", 8)["sentence"] == (
        "الموعد الأخير للرد الأول 25 نوفمبر 2026، ولم يُسجل رد، وانقضى الموعد منذ 3 أيام عمل.")
    assert measure(client, "GST-7101", 5)["sentence"] == (
        "الموعد الأخير للزيارة 30 نوفمبر 2026، ولم يُسجل موعد زيارة، والموعد لم ينقض.")
    assert measure(client, "GST-7113", 8)["sentence"] == (
        "الموعد الأخير للرد الأول 29 نوفمبر 2026، وأُرسل الرد في 29 نوفمبر 2026، ضمن الموعد.")
    ticket = store.data["sv_tickets"]["GST-7106"]
    ticket["first_answer_at"], ticket["visit_on"] = "2026-11-26T09:00", "2026-11-26"
    assert (measure(client, "GST-7106", 8)["standing"], measure(client, "GST-7106", 5)["standing"]) == (LATE, ON)
    assert measure(client, "GST-7106", 8)["sentence"].endswith("وأُرسل الرد في 26 نوفمبر 2026، بعد انقضاء الموعد.")


def test_the_third_ticket_of_one_invoice_and_product_within_ninety_days(client, store):
    m = measure(client, "GST-7105", 7)
    assert m["sentence"] == ("هذا هو البلاغ الثالث عن المنتج نفسه خلال 90 يومًا، بعد GST-7001 وGST-7002. المبلغ المطلوب يتجاوز حد "
                             "التعويض.")
    assert [t["ticket"] for t in worked(client, "GST-7105")["earlier_tickets"]] == ["GST-7001", "GST-7002"]
    first, day = store.data["sv_tickets"]["GST-7001"], date.fromisoformat(review(client, "GST-7105")["received_at"][:10])
    first["received_at"] = (day - timedelta(days=89)).isoformat() + "T09:00"
    assert "البلاغ الثالث" in measure(client, "GST-7105", 7)["sentence"]
    first["received_at"] = (day - timedelta(days=90)).isoformat() + "T09:00"
    assert "البلاغ الثالث" not in measure(client, "GST-7105", 7)["sentence"]
    store.data["sv_tickets"]["GST-7105"]["amount_asked"] = None
    assert measure(client, "GST-7105", 7)["standing"] == CLEAR


def test_an_invoice_of_another_account_is_reported_and_that_account_is_not_named(client, store):
    body = client.get("/service/tickets/GST-7110/review", headers=H).text
    assert measure(client, "GST-7110", 1)["sentence"] == "الفاتورة GSO-6110 مسجلة باسم عميل آخر."
    assert "علمار" not in body and "GSC-212" not in body and worked(client, "GST-7110")["invoice"] is None
    store.data["sv_tickets"]["GST-7110"]["invoice_id"] = "GSO-6199"
    m = measure(client, "GST-7110", 1)
    assert m["standing"] == NOT_HELD and m["sentence"] == "الفاتورة GSO-6199 غير مسجلة في نظام خدمة العملاء."
    store.data["sv_tickets"]["GST-7110"].update(invoice_id=None, kind="استرجاع")
    assert marks(client, "GST-7110")[:4] == [NOT_HELD, NO, NO, NO]


def test_the_kinds_the_registered_one_covers(client):
    def held(ident):
        return worked(client, ident)["kinds_the_registered_one_covers"]
    assert held("GST-7101") == ["استفسار", "صيانة", "شكوى"] and held("GST-7112") == ["استفسار", "شكوى"]
    assert "استرداد المبلغ" in held("GST-7103") and "استبدال" in held("GST-7111") and "تعويض" in held("GST-7104")
    assert "صيانة" not in held("GST-7105")


def test_no_sentence_of_the_system_quotes_words_a_person_wrote(client, store):
    for t in store.data["sv_tickets"].values():
        said = " ".join(m["sentence"] for m in worked(client, t["id"])["rule_measures"])
        for part in re.split(r"[.؟،]", t["message"]):
            part = part.strip()
            assert len(part) < 8 or part not in said, (t["id"], part)


# ---------------------------------------------------------------- the reads

def test_the_review_read_is_the_ticket_as_received_with_the_measures_beside_it(client):
    whole = review(client, "GST-7101")
    added = whole.pop("added_by_the_company")
    plain = client.get("/service/tickets/GST-7101", headers=H).json()
    assert whole == plain and "added_by_the_company" not in plain
    assert added["account"]["salutation"] == "السادة شركة طيفران للفنادق" and added["received_written_out"].startswith("29 نوفمبر 2026")


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/service/records/read", params={"ids": "gst-7105، GSO-6105 GSR-6,GSC-211, GSM-4, GMP-206, GST-7199"}, headers=H).json()
    assert [i["id"] for i in r["items"]] == ["GST-7105", "GSO-6105", "GSR-6", "GSC-211", "GSM-4", "GMP-206"]
    assert r["not_held"] == ["GST-7199"] and "أرقام غير مسجلة: GST-7199." in r["sentence"]
    assert client.get("/service/records/read", params={"ids": "،"}, headers=H).status_code == 422
    many = " ".join(f"GST-{n}" for n in range(41))
    assert client.get("/service/records/read", params={"ids": many}, headers=H).status_code == 422


def test_the_lists_filter_and_say_when_nothing_matches(client):
    def tickets(**query):
        return client.get("/service/tickets", params=query, headers=H).json()
    assert tickets()["count"] == 15 and tickets(status="مغلق")["count"] == 2
    assert {t["id"] for t in tickets(account_id="gsc-211", status="مفتوح")["items"]} == {"GST-7105", "GST-7111"}
    assert tickets(account_id="GSC-999")["sentence"] == "لا يوجد بلاغ مطابق."
    assert client.get("/service/service-products", headers=H).json()["count"] == 8


def test_a_ticket_the_system_does_not_hold_answers_404(client):
    for path in ("GST-7199", "GST-7199/review", "GST-7199/reviews"):
        r = client.get(f"/service/tickets/{path}", headers=H)
        assert r.status_code == 404 and r.json()["detail"] == (
            "لا يوجد بلاغ برقم GST-7199. البلاغ غير مسجل في نظام خدمة العملاء. لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء.")


# ---------------------------------------------------------------- the save

def test_a_note_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/service/tickets/GST-7101", headers=H).json()
    assert client.get("/service/tickets/GST-7101/reviews", headers=H).json()["sentence"] == "لا توجد مذكرة معالجة محفوظة للبلاغ GST-7101."
    for n in (1, 2):
        r = client.post("/service/tickets/GST-7101/reviews", json=good_body(), headers=H)
        assert r.status_code == 200 and r.json()["draft"]["version"] == n and r.json()["kind"] == "draft"
    saved = client.get("/service/tickets/GST-7101/reviews", headers=H).json()
    assert saved["count"] == 2 and saved["items"][0]["customer_reply"] == good_body()["customer_reply"]
    assert "findings" not in saved["items"][0] and saved["items"][0]["kinds"] == ["صيانة"]
    after = client.get("/service/tickets/GST-7101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "الاقتراح: " + body["proposal"] + "."
    body["rows"][0]["mark"] = f" {IN} "
    body["findings"] = [{"record": "GST-7101", "quote": "الفلتر نظيف", "mark": "للتحقق", "finding": "ذكر العميل ذلك."}]
    r = client.post("/service/tickets/GST-7101/reviews", json=body, headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["draft"]["proposal"] == good_body()["proposal"] and r.json()["draft"]["findings"][0]["issue"] == "بلا ملاحظات"


@pytest.mark.parametrize("change", [
    {"proposal": "يُقبل الطلب"}, {"rows": []}, {"kinds": ["إلغاء"]},
    {"rows": [{"rule": "GSR-1", "what_the_records_show": "x", "source": "-", "mark": "مقبول"}]},
    {"findings": [{"record": "GST-7101", "quote": "x", "mark": "مهم", "finding": "x"}]},
    {"findings": [{"record": "GST-7101", "quote": "x", "mark": "للتحقق", "finding": "x", "issue": "سبب آخر"}]},
])
def test_a_save_off_the_lists_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/service/tickets/GST-7101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("في الطلب خطأ. لم يجر حفظ أي شيء.")
    assert client.get("/service/tickets/GST-7101/reviews", headers=H).json()["count"] == 0


def test_an_arriving_ticket_is_a_copy_of_the_clean_one_and_the_second_is_the_third_ticket(client):
    made = client.post("/admin/simulate/ticket-received", headers=H).json()
    assert made["item_id"] == "GST-7170" and made["system"] == "service"
    assert made["message"] == "ورد البلاغ GST-7170 من شركة طيفران للفنادق، وهو بانتظار المعالجة."
    assert marks(client, "GST-7170") == PLAIN
    ticket = review(client, "GST-7170")
    assert ticket["received_at"].startswith("2026-11-30") and days_between(
        ticket["received_at"], ticket["added_by_the_company"]["rule_measures"][7]["facts"]["due"]) == 1
    assert client.post("/admin/simulate/ticket-received", headers=H).json()["item_id"] == "GST-7171"
    assert marks(client, "GST-7171")[6] == RAISED


# ---------------------------------------------------------------- the rules as documents, the sample tickets

def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    spec = importlib.util.spec_from_file_location("make_service_rule_documents", ROOT / "tools" / "make_service_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_service_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", each(sorted(AGENT.glob("sample-data/GST-*.txt")), "sample ticket"), ids=lambda p: getattr(p, "name", "none"))
def test_a_sample_ticket_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    w = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("بيانات محاكاة")
    assert read["message"] in text and w["received_written_out"] in text
    for value in (w["account"]["name"], w["account"]["category"], read["channel"], read["kind"], read["unit_state"], w["product"]["name"]):
        assert value in text
    assert all(m["sentence"] in text and m["title"] in text for m in w["rule_measures"])


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["GST-7101-complete.txt", "GST-7110-incomplete.txt"]
