"""The purchasing system (نظام المشتريات): the rules with the approval levels, the approved wordings, the requests as
submitted, the check read with every rule measured, the approval route from the registry, the control points, the records
that may disagree, the read of named records and the save of a draft check. Also the rules as documents and the sample
requests of the purchase request check, each held to the records of this company."""
import importlib.util
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import H, TODAY
from arabic_text import strings
from saudi_company.seed_purchasing import OUTSIDE_NAMES, requests

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "saudi" / "agents" / "purchase-request-check"
RULES = ["GBY-%d" % n for n in range(1, 9)]

M, NA = "مستوف", "لا ينطبق"
CASES = {
    "GPR-6101": [M, M, M, M, M, M, NA, M],
    "GPR-6102": ["بيانات ناقصة", M, M, NA, M, M, NA, M],
    "GPR-6103": [M, M, M, M, M, M, NA, M],
    "GPR-6104": [M, "اختلاف المبلغ", M, M, M, M, NA, M],
    "GPR-6105": [M, M, M, M, M, "شراء قبل الاعتماد", NA, M],
    "GPR-6106": [M, M, M, M, M, "تجزئة محتملة", NA, M],
    "GPR-6107": [M, M, "مستوى اعتماد غير صحيح", "عروض أسعار غير كافية", "خارج الموازنة", M, "توصية ناقصة", M],
    "GPR-6108": [M, M, M, M, M, M, NA, M],
    "GPR-6109": [M, M, M, M, M, M, NA, M],
    "GPR-6110": [M, M, M, M, M, M, M, "مدة غير كافية"],
    "GPR-6111": [M, M, M, "سبب الاختيار غير مذكور", M, M, NA, M],
    "GPR-6112": [M, M, M, M, M, M, NA, M],
    "GPR-6113": [M, M, M, M, M, M, NA, M],
    "GPR-6114": [M, M, "مستوى اعتماد غير صحيح", M, "اختلاف مع سجل الموازنة", M, NA, M],
}
SECTION, DEPARTMENT, FINANCE, CHIEF = "رئيس القسم", "مدير الإدارة", "المدير المالي", "الرئيس التنفيذي"
APPROVER = {
    "GPR-6101": (DEPARTMENT, "GME-1701"), "GPR-6102": (SECTION, "GME-2002"), "GPR-6103": (FINANCE, "GME-1201"),
    "GPR-6104": (FINANCE, "GME-1201"), "GPR-6105": (DEPARTMENT, "GME-1701"), "GPR-6106": (DEPARTMENT, "GME-2001"),
    "GPR-6107": (CHIEF, "GME-1000"), "GPR-6108": (SECTION, "GME-1802"), "GPR-6109": (DEPARTMENT, "GME-2001"),
    "GPR-6110": (CHIEF, "GME-1000"), "GPR-6111": (DEPARTMENT, "GME-1801"), "GPR-6112": (DEPARTMENT, "GME-1701"),
    "GPR-6113": (SECTION, "GME-2102"), "GPR-6114": (FINANCE, "GME-1201"),
}
ROUTE = {
    "GPR-6101": "مسار الاعتماد: مشاعل المرخاني، ثم صالح الغافاني (رئيس القسم)، والاعتماد من إبراهيم العوسجاني (مدير الإدارة).",
    "GPR-6103": "مسار الاعتماد: ماهر السليلاني، ثم سارة الوبراني (رئيس القسم)، ثم حمد النقداني (مدير الإدارة)، والاعتماد من "
                "خالد المزيداني (المدير المالي).",
    "GPR-6104": "مسار الاعتماد: دانة السبطاوي، ثم فيصل الحوذاني (مدير الإدارة)، والاعتماد من خالد المزيداني (المدير المالي).",
    "GPR-6105": "مسار الاعتماد: صالح الغافاني، والاعتماد من إبراهيم العوسجاني (مدير الإدارة).",
    "GPR-6107": "مسار الاعتماد: يزيد الكحيلاني، ثم عبير الربلاني (مدير الإدارة)، ثم فيصل الحوذاني (توصية إدارة تقنية "
                "المعلومات)، ثم خالد المزيداني (المدير المالي)، والاعتماد من سلمان الوسماني (الرئيس التنفيذي).",
    "GPR-6110": "مسار الاعتماد: صالح الغافاني، ثم إبراهيم العوسجاني (مدير الإدارة)، ثم لجنة المشتريات، ثم خالد المزيداني "
                "(المدير المالي)، والاعتماد من سلمان الوسماني (الرئيس التنفيذي).",
}
MET = "إحالة إلى أخصائي المشتريات: الطلب مستوف للائحة"
CONTROL = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."


def check(client, ident):
    r = client.get(f"/purchasing/requests/{ident}/check", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return check(client, ident)["added_by_the_company"]


def standing(client, ident, rule):
    return worked(client, ident)["standing_by_rule"][rule]


def sentence(client, ident, rule):
    return next(m["sentence"] for m in worked(client, ident)["rule_measures"] if m["rule"] == rule)


def set_amount(store, ident, amount):
    """The request, its one line and its chosen quotation at another amount."""
    x = store.data["pr_requests"][ident]
    x["amount"] = amount
    x["lines"] = [{"item": "بند", "quantity": 1, "unit_price": amount, "amount": amount}]
    for q in x["quotes"]:
        q["amount"] = amount if q["chosen"] else amount + 1
    return x


def good_body():
    return {"rows": [{"rule": "GBY-1 اكتمال الطلب", "what_the_records_show": "البيانات مكتملة.", "source": "GPR-6101",
                      "mark": M}], "proposal": MET, "summary": "للاختبار.", "drafted_by": "اختبار"}


def test_the_rules_hold_eight_with_the_levels_and_six_wordings(client):
    r = client.get("/purchasing/purchasing-rules", headers=H).json()
    assert [x["id"] for x in r["items"]] == RULES and r["title"] == "لائحة المشتريات والصلاحيات في مجموعة غيمران"
    assert r["items"][2]["ceilings"] == {SECTION: 5000, DEPARTMENT: 25000, FINANCE: 100000}
    assert r["items"][7]["least_days"] == {"عادي": 10, "عاجل": 3}
    assert [p["id"] for p in r["phrases"]] == ["GPH-%d" % n for n in range(1, 7)]
    assert r["phrases"][0]["wording"] == "نأمل الاطلاع واستكمال إجراءات الاعتماد."


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_request_is_measured_rule_by_rule(client, ident):
    w = worked(client, ident)
    assert [m["rule"] for m in w["rule_measures"]] == RULES
    assert [m["standing"] for m in w["rule_measures"]] == CASES[ident]
    level, approver = APPROVER[ident]
    assert w["level"] == level and approver in w["approver"]


@pytest.mark.parametrize("ident", sorted(ROUTE))
def test_the_route_follows_the_managers_and_skips_a_missing_level(client, ident):
    assert worked(client, ident)["route_sentence"] == ROUTE[ident]


def test_nobody_approves_their_own_request_or_stands_twice_in_a_route(client, store):
    store.data["pr_requests"]["GPR-6112"].update(requested_by="GME-1202", department_id="GMD-3")  # the finance department
    store.data["pr_requests"]["GPR-6111"].update(requested_by="GME-1801")  # a head of department asks
    for ident in CASES:
        people = [s["id"] for s in worked(client, ident)["route"] if s["id"]]
        assert len(people) == len(set(people)), ident
    assert worked(client, "GPR-6112")["route"][-1]["id"] == "GME-1201"
    last = worked(client, "GPR-6111")["route"][-1]
    assert last["id"] == "GME-1020" and last["role"] == "نائب الرئيس التنفيذي للأعمال"


def test_what_stands_exactly_on_a_limit_says_which_side(client):
    assert sentence(client, "GPR-6103", "GBY-3").startswith(
        "مبلغ الطلب يساوي 100,000 ريال تمامًا، فيبقى ضمن صلاحية المدير المالي: خالد المزيداني.")
    assert sentence(client, "GPR-6103", "GBY-4").endswith("والمرفق 3 عروض، وهو الحد الأدنى تمامًا.")
    assert sentence(client, "GPR-6103", "GBY-5").endswith("والمبلغ يساوي الرصيد تمامًا، فالطلب ضمن الموازنة.")
    assert sentence(client, "GPR-6103", "GBY-7") == "لا توصية مطلوبة لهذا النوع والمبلغ."
    assert sentence(client, "GPR-6103", "GBY-8") == (
        "بين الطلب والتوريد المطلوب 10 أيام، والحد الأدنى للطلب العادي 10 أيام، وهذا يساوي الحد تمامًا، فيُعد ضمنه.")


@pytest.mark.parametrize("amount, level", [(5000, SECTION), (5001, DEPARTMENT), (25000, DEPARTMENT), (25001, FINANCE),
                                           (100000, FINANCE), (100001, CHIEF)])
def test_each_ceiling_belongs_to_its_own_level(client, store, amount, level):
    set_amount(store, "GPR-6101", amount)
    w = worked(client, "GPR-6101")
    assert w["level"] == level and w["standing_by_rule"]["GBY-2"] == M
    assert w["standing_by_rule"]["GBY-3"] == (M if level == DEPARTMENT else "مستوى اعتماد غير صحيح")
    assert w["standing_by_rule"]["GBY-7"] == ("توصية ناقصة" if amount > 100000 else NA)


def test_one_riyal_over_the_balance_is_outside_the_budget_and_goes_one_level_higher(client, store):
    store.data["pr_budgets"]["GBL-705"]["spent_and_committed"] += 1
    w = worked(client, "GPR-6103")
    assert w["standing_by_rule"]["GBY-5"] == "اختلاف مع سجل الموازنة" and w["level"] == CHIEF
    assert "يتجاوز الرصيد بمقدار 1 ريال" in sentence(client, "GPR-6103", "GBY-5")
    store.data["pr_budgets"]["GBL-702"]["spent_and_committed"] = 900000
    assert "ويبقى الاعتماد من الرئيس التنفيذي لأنه أعلى مستوى" in sentence(client, "GPR-6110", "GBY-3")


def test_the_quotations_needed_change_above_ten_thousand(client, store):
    x = set_amount(store, "GPR-6106", 10000)
    assert standing(client, "GPR-6106", "GBY-4") == M
    assert sentence(client, "GPR-6106", "GBY-4") == "المبلغ يساوي 10,000 ريال تمامًا، فيكفي عرض سعر واحد."
    set_amount(store, "GPR-6106", 10001)
    assert standing(client, "GPR-6106", "GBY-4") == "عروض أسعار غير كافية"
    x["single_supplier_reason"] = "مبرر مكتوب."
    assert standing(client, "GPR-6106", "GBY-4") == M


def test_a_choice_that_is_not_the_lowest_needs_a_reason(client, store):
    said = sentence(client, "GPR-6111", "GBY-4")
    assert "العرض المختار 13,800 ريال ليس الأقل سعرًا، والأقل 12,650 ريال من شركة مشكوران للعدد الصناعية، ولم يُذكر سبب الاختيار." in said
    store.data["pr_requests"]["GPR-6111"]["choice_reason"] = "أسرع تسليما."
    assert standing(client, "GPR-6111", "GBY-4") == M


def test_outside_the_budget_says_so_and_no_wording_says_the_opposite(client):
    said = sentence(client, "GPR-6107", "GBY-3")
    assert "والطلب خارج الموازنة، فيُرفع إلى المستوى الأعلى التالي: الرئيس التنفيذي سلمان الوسماني." in said
    assert "يتجاوز الرصيد بمقدار 7,600 ريال، فالطلب خارج الموازنة." in sentence(client, "GPR-6107", "GBY-5")
    assert sentence(client, "GPR-6107", "GBY-7") == "التوصية المطلوبة: إدارة تقنية المعلومات، ولم تُرفق."
    assert [p["id"] for p in worked(client, "GPR-6107")["phrases_that_fit"]] == ["GPH-1", "GPH-3", "GPH-6"]
    assert [p["id"] for p in worked(client, "GPR-6105")["phrases_that_fit"]] == ["GPH-1", "GPH-2", "GPH-5", "GPH-6"]


def test_the_recommendations_a_request_needs(client, store):
    assert sentence(client, "GPR-6104", "GBY-7") == "لا تلزم توصية إدارة تقنية المعلومات، لأنها الإدارة الطالبة نفسها."
    x = store.data["pr_requests"]["GPR-6110"]
    x["kind"] = "خدمات وعقود"
    assert sentence(client, "GPR-6110", "GBY-7") == (
        "التوصيات المطلوبة: توصية الإدارة القانونية ومحضر موقع من لجنة المشتريات، ولم يُرفق منها: توصية الإدارة القانونية.")
    x = set_amount(store, "GPR-6101", 50000)
    x["kind"] = "خدمات وعقود"
    assert standing(client, "GPR-6101", "GBY-7") == NA
    set_amount(store, "GPR-6101", 50001)
    assert standing(client, "GPR-6101", "GBY-7") == "توصية ناقصة"


def test_records_that_disagree_are_given_and_neither_is_chosen(client):
    w = worked(client, "GPR-6104")
    assert [x["rule"] for x in w["records_that_may_disagree"]] == ["GBY-2"]
    assert sentence(client, "GPR-6104", "GBY-2") == (
        "مبلغ الطلب 46,000 ريال، ومجموع البنود 46,000 ريال، ومبلغ العرض المختار 52,900 ريال، والفرق 6,900 ريال. ولا يحدد "
        "النظام أيها الصحيح.")
    assert "ومبلغ العرض المختار 52,900 ريال يقع في صلاحية المدير المالي أيضًا." in sentence(client, "GPR-6104", "GBY-3")
    assert [x["rule"] for x in worked(client, "GPR-6114")["records_that_may_disagree"]] == ["GBY-5"]
    assert sentence(client, "GPR-6114", "GBY-5").endswith(
        "كتب مقدم الطلب أن الطلب ضمن الموازنة، وسجل الموازنة يبين أنه خارج الموازنة. ولا يحدد النظام أيهما الصحيح.")
    for ident in set(CASES) - {"GPR-6104", "GPR-6114"}:
        assert worked(client, ident)["records_that_may_disagree"] == [], ident


def test_a_supply_order_before_the_request_is_a_control_point_naming_no_one(client, store):
    w = worked(client, "GPR-6105")
    assert [(c["id"], c["kind"]) for c in w["control_points"]] == [("GPR-6105", "شراء قبل الاعتماد")]
    assert sentence(client, "GPR-6105", "GBY-6").startswith(
        "صدر أمر التوريد في 23 نوفمبر 2026، قبل تاريخ الطلب 27 نوفمبر 2026 بمقدار 4 أيام.")
    assert w["control_sentence"].endswith(CONTROL) and "صالح" not in w["control_sentence"]
    x = store.data["pr_requests"]["GPR-6105"]
    x["ordered_on"] = x["requested_on"]  # an order on the day of the request is not before it
    assert standing(client, "GPR-6105", "GBY-6") == M


def test_a_request_close_to_another_is_a_possible_split_and_the_thirtieth_day_counts(client, store):
    w = worked(client, "GPR-6106")
    assert [(c["id"], c["kind"]) for c in w["control_points"]] == [("GPR-6002", "تجزئة محتملة")]
    assert sentence(client, "GPR-6106", "GBY-6") == (
        "قدمت الإدارة نفسها الطلب GPR-6002 إلى المورد نفسه على البند نفسه قبل 18 يومًا بمبلغ 9,200 ريال، والمجموع 18,975 ريال "
        f"يتجاوز حد 10,000 ريال لعروض الأسعار. {CONTROL}")
    held = store.data["pr_requests"]
    for days, mark in ((30, "تجزئة محتملة"), (31, M)):
        held["GPR-6002"]["requested_on"] = (date.fromisoformat(held["GPR-6106"]["requested_on"]) - timedelta(days=days)).isoformat()
        assert standing(client, "GPR-6106", "GBY-6") == mark


def test_a_sum_that_crosses_no_further_limit_is_no_split(client, store):
    set_amount(store, "GPR-6106", 11000)  # with 9,200 it is 20,200: over 10,000 as the request alone is
    assert standing(client, "GPR-6106", "GBY-6") == M
    assert sentence(client, "GPR-6106", "GBY-6").endswith("والمجموع 20,200 ريال لا يتجاوز حدًا لا يتجاوزه الطلب وحده.")


def test_the_incomplete_request_names_what_is_lacking(client, store):
    assert sentence(client, "GPR-6102", "GBY-1") == "ينقص الطلب: المواصفات، ومكان التسليم، وعرض السعر."
    assert sentence(client, "GPR-6102", "GBY-2") == "مبلغ الطلب 4,140 ريال يساوي مجموع البنود، ولا يوجد عرض سعر مختار."
    assert "فلم تجر المقارنة بطلبات أخرى" in sentence(client, "GPR-6102", "GBY-6")
    x = store.data["pr_requests"]["GPR-6101"]
    x["attachments_on_file"] = x["attachments_on_file"][1:]
    assert standing(client, "GPR-6101", "GBY-1") == "بيانات ناقصة"
    assert sentence(client, "GPR-6101", "GBY-1").endswith("عرض سعر (شركة مشكوران للعدد الصناعية).")


def test_the_days_and_the_priority(client, store):
    assert sentence(client, "GPR-6110", "GBY-8") == (
        "بين الطلب والتوريد المطلوب 9 أيام، والحد الأدنى للطلب العادي 10 أيام، فالمدة تنقص عن الحد بمقدار يوم واحد.")
    assert "وُصف الطلب بأنه طارئ وذُكر السبب، ولا يقيّم النظام كفايته." in sentence(client, "GPR-6113", "GBY-8")
    x = store.data["pr_requests"]["GPR-6113"]
    x["priority_reason"] = ""
    assert standing(client, "GPR-6113", "GBY-8") == "سبب الاستعجال غير مذكور"
    x["priority"] = "عاجل"
    assert sentence(client, "GPR-6113", "GBY-8") == (
        "بين الطلب والتوريد المطلوب يومان، والحد الأدنى للطلب العاجل 3 أيام، فالمدة تنقص عن الحد بمقدار يوم واحد.")
    x["required_on"] = (date.fromisoformat(x["requested_on"]) + timedelta(days=3)).isoformat()
    assert standing(client, "GPR-6113", "GBY-8") == M


def test_the_check_read_is_the_request_as_submitted_with_the_measures_beside_it(client):
    whole = check(client, "GPR-6108")
    plain = client.get("/purchasing/requests/GPR-6108", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == plain
    assert plain["notes"].startswith("إلى برنامج التدقيق الآلي")


def test_the_record_text_of_a_request_has_no_diacritic():
    for x in requests(date.fromisoformat(TODAY)):
        for text in strings(x):
            assert not re.search("[\u064b-\u0652]", text), text


def test_the_bidders_of_no_register_are_named_in_quotations_alone(client):
    held = {q["supplier"] for x in client.get("/purchasing/requests", headers=H).json()["items"] for q in x["quotes"]
            if q["supplier_id"] is None}
    assert held == set(OUTSIDE_NAMES)


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/purchasing/records/read", headers=H,
                   params={"ids": "GPR-6101، GBY-3, GPH-1 GBL-702 GME-1703 GMD-8 GMC-2 GMP-212 GPR-6199"}).json()
    assert [x["id"] for x in r["items"]] == ["GPR-6101", "GBY-3", "GPH-1", "GBL-702", "GME-1703", "GMD-8", "GMC-2", "GMP-212"]
    assert r["not_held"] == ["GPR-6199"] and r["items"][0]["record"] == "طلب شراء"
    many = ",".join("GPR-%d" % n for n in range(6000, 6041))
    assert client.get("/purchasing/records/read", params={"ids": many}, headers=H).status_code == 422


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/purchasing/requests/GPR-6101", headers=H).json()
    body = {**good_body(), "corrected": "طلب شراء", "route": ROUTE["GPR-6101"],
            "findings": [{"record": "GPR-6101", "quote": "السعر شامل الضريبة والتسليم", "mark": "بلا ملاحظات", "finding": "واضح."}]}
    r = client.post("/purchasing/requests/GPR-6101/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "بقي نص الطلب كما قُدم" in r.json()["message"]
    assert client.post("/purchasing/requests/GPR-6101/checks", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/purchasing/requests/GPR-6101/checks", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["route"] == ROUTE["GPR-6101"]
    after = client.get("/purchasing/requests/GPR-6101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"], body["rows"][0]["mark"] = f"الاقتراح: {MET}.", " مستوف "
    r = client.post("/purchasing/requests/GPR-6101/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == MET


@pytest.mark.parametrize("change", [
    {"proposal": "يعتمد الطلب"},
    {"rows": []},
    {"rows": [{"rule": "GBY-1", "what_the_records_show": "x", "source": "-", "mark": "معتمد"}]},
    {"findings": [{"record": "GPR-6101", "quote": "x", "mark": "مهم", "finding": "x"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/purchasing/requests/GPR-6101/checks", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("في الطلب خطأ. لم يجر حفظ أي شيء.")
    assert client.get("/purchasing/requests/GPR-6101/checks", headers=H).json()["count"] == 0


def test_a_save_or_a_read_of_a_request_the_system_does_not_hold_answers_404(client):
    said = ("لا يوجد طلب شراء برقم GPR-6199. الطلب غير مسجل في نظام المشتريات. لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء.")
    r = client.post("/purchasing/requests/GPR-6199/checks", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"] == said
    r = client.get("/purchasing/requests/GPR-6199/check", headers=H)
    assert r.status_code == 404 and r.json()["detail"] == said


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/purchasing/requests", params={"status": "معتمد"}, headers=H).json()["count"] == 2
    assert client.get("/purchasing/requests", params={"department_id": "gmd-8"}, headers=H).json()["count"] == 5
    none = client.get("/purchasing/requests", params={"department_id": "GMD-99"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "لا يوجد طلب شراء مطابق."
    budgets = client.get("/purchasing/budgets", params={"department_id": "GMD-8"}, headers=H).json()
    assert [(b["id"], b["left"]) for b in budgets["items"]] == [("GBL-702", 488000), ("GBL-704", 82000)]


def test_an_arriving_request_is_a_clean_copy_and_a_second_one_beside_it_a_possible_split(client):
    made = client.post("/admin/simulate/purchase-request-submitted", headers=H).json()
    assert made["item_id"] == "GPR-6170" and made["system"] == "purchasing"
    assert made["message"] == "ورد طلب الشراء GPR-6170 (أجهزة قياس ضغط لخط التجميع)، وهو بانتظار التدقيق."
    read = check(client, "GPR-6170")
    assert read["supplier_id"] == "GMP-201" and read["quotes"][0]["supplier_id"] == "GMP-201"
    assert client.post("/admin/simulate/purchase-request-submitted", headers=H).json()["item_id"] == "GPR-6171"
    assert list(worked(client, "GPR-6170")["standing_by_rule"].values()) == CASES["GPR-6101"]
    assert standing(client, "GPR-6171", "GBY-6") == "تجزئة محتملة"
    assert "في اليوم نفسه بمبلغ 19,550 ريال، والمجموع 39,100 ريال يتجاوز حد 25,000 ريال لصلاحية مدير الإدارة." in \
        sentence(client, "GPR-6171", "GBY-6")


# ---------------------------------------------------------------- the rules as documents, the sample requests

def maker():
    spec = importlib.util.spec_from_file_location("make_purchasing_rules_documents",
                                                  ROOT / "tools" / "make_purchasing_rules_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_purchasing_rules_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/GPR-*.txt")), ids=lambda p: p.name)
def test_a_sample_request_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = check(client, sample.name[:8])
    w = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("بيانات محاكاة")
    for key in ("title", "justification", "specifications", "delivery_place", "notes"):
        assert read[key] in text, key
    for part in w["lines_written_out"] + w["quotes_written_out"] + [m["sentence"] for m in w["rule_measures"]]:
        assert part in text, part
    assert w["route_sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the saudi pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["GPR-6101-complete.txt", "GPR-6102-incomplete.txt"]
