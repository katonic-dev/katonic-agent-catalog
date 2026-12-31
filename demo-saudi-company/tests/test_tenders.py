"""The tenders system (نظام المنافسات): the bid rules, the booklets as received, the review read with every rule
measured, the company's certificates, projects, capacity and guarantee limit, the read of named records and the save of
a draft study note. Also the rules as documents and the sample booklets of the agent, each held to what the system
gives."""
import importlib.util
import re
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
PACK_AGENT = Path(__file__).resolve().parents[2] / "saudi" / "agents" / "tender-booklet-review"

MET = ["ضمن النشاط", "الشهادات سارية", "ضمن المتاح", "مدة كافية", "خبرات كافية", "شروط قياسية", "طاقة كافية", "لا تعارض مسجل"]
OTHER = {
    "GTB-4102": {2: "شهادة غير مسجلة"}, "GTB-4104": {8: "تعارض في البيانات"}, "GTB-4105": {6: "شروط غير مقبولة"},
    "GTB-4108": {5: "خبرات غير كافية"}, "GTB-4109": {4: "مدة تحتاج إلى موافقة", 6: "شروط تحتاج إلى موافقة"},
    "GTB-4110": {4: "مدة غير كافية"}, "GTB-4111": {1: "خارج النشاط", 5: "لا ينطبق", 7: "لا ينطبق"},
    "GTB-4112": {3: "يتجاوز المتاح"}, "GTB-4114": {7: "طاقة غير كافية"}}
CASES = [f"GTB-{n}" for n in range(4101, 4115)]
# The estimated value of each booklet, and what its two guarantees come to.
BONDS = {"GTB-4101": (3000000, 30000, 150000), "GTB-4102": (1500000, 15000, 75000), "GTB-4103": (18000000, 180000, 900000),
         "GTB-4104": (2000000, 40000, 100000), "GTB-4105": (1200000, 12000, 60000), "GTB-4106": (1600000, 16000, 80000),
         "GTB-4107": (2400000, 24000, 120000), "GTB-4108": (5000000, 50000, 250000), "GTB-4109": (1000000, 10000, 50000),
         "GTB-4110": (800000, 8000, 40000), "GTB-4111": (900000, 9000, 45000), "GTB-4112": (18400000, 184000, 920000),
         "GTB-4113": (2200000, 22000, 110000), "GTB-4114": (3600000, 36000, 180000)}
GOOD = "إحالة إلى مدير إدارة المنافسات: الشروط مستوفاة ويمكن إعداد العرض"


def review(client, ident):
    r = client.get(f"/tenders/booklets/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def by_rule(client, ident):
    return {m["rule"]: m for m in review(client, ident)["added_by_the_company"]["rule_measures"]}


def set_figures(store, ident, **figures):
    store.data["tn_booklets"][ident]["figures"].update(figures)


def good_body():
    return {"rows": [{"rule": "GTR-1 النطاق والنشاط", "what_the_records_show": "النطاق من أنشطة الشركة.",
                      "source": "GTB-4101 القسم 1", "mark": "ضمن النشاط"}],
            "proposal": GOOD, "summary": "اختبار.", "questions": ["نأمل إيضاح المقصود."], "drafted_by": "اختبار"}


def test_the_bid_rules_are_eight_each_with_its_marks(client):
    read = client.get("/tenders/bid-rules", headers=H).json()
    assert [r["id"] for r in read["items"]] == [f"GTR-{n}" for n in range(1, 9)]
    assert read["title"] == "لائحة دراسة المنافسات في مجموعة غيمران" and "يقرر مدير إدارة المنافسات" in read["closing_sentence"]
    assert [r["marks"][0] for r in read["items"]] == MET
    for r in read["items"]:
        assert r["text"] and r["title"] and len(r["marks"]) in (2, 3)


@pytest.mark.parametrize("ident", CASES)
def test_each_booklet_is_measured_rule_by_rule(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["rule"] for m in worked["rule_measures"]] == [f"GTR-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["rule_measures"]] == [OTHER.get(ident, {}).get(n, m) for n, m in enumerate(MET, start=1)]
    assert worked["standing_by_rule"] == {m["rule"]: m["standing"] for m in worked["rule_measures"]}
    rules = {r["id"]: r for r in client.get("/tenders/bid-rules", headers=H).json()["items"]}
    for m in worked["rule_measures"]:
        assert m["standing"] in rules[m["rule"]]["marks"] + ["لا ينطبق"] and m["source"] and m["sentence"].endswith(".")


@pytest.mark.parametrize("ident", CASES)
def test_the_two_guarantees_are_worked_out_from_the_estimated_value(client, ident):
    value, first, last = BONDS[ident]
    facts = by_rule(client, ident)["GTR-3"]["facts"]
    assert facts == {"estimated_value": value, "initial_guarantee": first, "final_guarantee": last, "available": 900000}
    assert f"يساوي {first:,} ريال" in by_rule(client, ident)["GTR-3"]["sentence"]


@pytest.mark.parametrize("ident", CASES)
def test_a_booklet_has_ten_passages_and_the_words_of_the_buyer_carry_no_diacritic(client, ident):
    read = review(client, ident)
    texts = [s["text"] for s in read["sections"]] + [read["bill_of_quantities"]["note"], read["invitation_letter"]["says"]]
    assert len(texts) == 10 and all(texts) and not [t for t in texts if re.search("[\u064b-\u0652]", t)]
    assert [s["number"] for s in read["sections"]] == [f"القسم {n}" for n in range(1, 9)]
    assert "محاكاة)" in read["added_by_the_company"]["buyer"]["name"]


@pytest.mark.parametrize("ident", CASES)
def test_the_registered_figures_are_the_ones_the_passages_give(client, ident):
    read = review(client, ident)
    figures, dates = read["figures"], read["added_by_the_company"]["dates_written_out"]
    text = {s["number"]: s["text"] for s in read["sections"]}
    for k in ("questions_close_on", "submission_deadline", "opening_on"):
        assert dates[k] in text["القسم 2"]
    letter = read["invitation_letter"]["says"]
    assert dates["submission_deadline_in_letter"] in letter and f"{figures['initial_guarantee_percent_in_letter']}%" in letter
    assert f"{figures['initial_guarantee_percent']}% من قيمة العرض" in text["القسم 3"]
    assert f"{figures['final_guarantee_percent']}% من قيمة العقد" in text["القسم 3"]
    assert all(d in text["القسم 4"] for d in figures["documents"])
    assert f"{figures['technical_pass_mark']} من 100" in text["القسم 5"]
    assert f"خلال {figures['payment_days']} يوما" in text["القسم 6"]
    if figures["penalty_cap_percent"] is not None:
        assert f"بحد أعلى {figures['penalty_cap_percent']}%" in text["القسم 6"]


def test_a_figure_exactly_on_a_limit_counts_as_inside_and_the_sentence_says_so(client):
    m = by_rule(client, "GTB-4103")
    assert m["GTR-2"]["sentence"].endswith("تنتهي شهادة نظام إدارة الجودة (GCT-808) في يوم فتح العروض نفسه، فتُعد سارية.")
    assert m["GTR-3"]["sentence"].endswith("والمتاح من حد الضمانات 900,000 ريال، والضمان النهائي يساوي المتاح تمامًا، فيُعد ضمنه.")
    assert m["GTR-4"]["sentence"].endswith("هي 21 يومًا، وهذا يساوي الحد 21 يومًا تمامًا، فالمدة كافية.")
    assert "وهذا يساوي المطلوب تمامًا، فالخبرات كافية." in m["GTR-5"]["sentence"]
    assert m["GTR-6"]["sentence"].count("وهذا يساوي الحد تمامًا، فيُعد ضمنه.") == 2
    assert m["GTR-7"]["sentence"] == "تطلب الكراسة 5 من فرق التركيب، والمتاح 5، وهذا يساوي المتاح تمامًا، فيُعد ضمنه."


def test_certificates_are_held_against_the_opening_day(client, store):
    m = by_rule(client, "GTB-4102")["GTR-2"]
    assert "قبل فتح العروض في 29 ديسمبر 2026 بمقدار 3 أيام." in m["sentence"]
    assert m["sentence"].endswith("شهادة السلامة المهنية غير مسجلة في سجل الشهادات.")
    assert m["facts"]["expired"] == ["GCT-808"] and m["facts"]["not_registered"] == ["شهادة السلامة المهنية"]
    m = by_rule(client, "GTB-4101")["GTR-2"]
    assert m["facts"]["ends_first"] == "GCT-805" and m["sentence"].endswith("(GCT-805) في 7 يناير 2027.")
    # A certificate that has ended and none missing: the mark no case of the seed carries alone.
    set_figures(store, "GTB-4102", documents=["السجل التجاري", "شهادة نظام إدارة الجودة"])
    m = by_rule(client, "GTB-4102")["GTR-2"]
    assert m["standing"] == "شهادة منتهية" and "غير مسجلة" not in m["sentence"]
    # السجل التجاري is spoken of in the masculine.
    store.data["tn_certificates"]["GCT-801"]["ends_on"] = "2026-12-29"
    set_figures(store, "GTB-4102", documents=["السجل التجاري"])
    assert by_rule(client, "GTB-4102")["GTR-2"]["sentence"].endswith(
        "ينتهي السجل التجاري (GCT-801) في يوم فتح العروض نفسه، فيُعد ساريًا.")


@pytest.mark.parametrize("deadline, standing, said", [
    ("2026-12-22", "مدة كافية", "22 يومًا، والمطلوب 21 يومًا على الأقل، فالمدة كافية."),
    ("2026-12-21", "مدة كافية", "وهذا يساوي الحد 21 يومًا تمامًا، فالمدة كافية."),
    ("2026-12-20", "مدة تحتاج إلى موافقة", "وهو بين 14 و20 يومًا، فيلزم الحصول على موافقة مدير إدارة المنافسات."),
    ("2026-12-14", "مدة تحتاج إلى موافقة", "14 يومًا، وهو بين 14 و20 يومًا"),
    ("2026-12-13", "مدة غير كافية", "وهو أقل من 14 يومًا بمقدار يوم واحد، فالمدة غير كافية."),
    ("2026-11-28", "مدة غير كافية", "بمقدار يومين، فالمدة غير كافية."),
])
def test_the_days_left_fall_into_three_bands(client, store, deadline, standing, said):
    set_figures(store, "GTB-4101", submission_deadline=deadline, submission_deadline_in_letter=deadline)
    m = by_rule(client, "GTB-4101")["GTR-4"]
    assert m["standing"] == standing and said in m["sentence"]


def test_the_nearer_of_two_deadlines_is_the_one_measured_and_neither_is_chosen(client):
    worked = review(client, "GTB-4104")["added_by_the_company"]
    m = {x["rule"]: x for x in worked["rule_measures"]}
    assert m["GTR-4"]["facts"] == {"days_left": 30, "deadline_used": "2026-12-30"}
    assert m["GTR-4"]["sentence"].endswith("وورد في الكراسة موعدان، فأُخذ في الحساب بالأقرب.")
    sentence = "الموعد النهائي في القسم 2: 3 يناير 2027، وفي خطاب الدعوة: 30 ديسمبر 2026. ولا يحدد النظام أيهما الصحيح."
    assert worked["records_that_may_disagree"] == [{
        "rule": "GTR-8", "item": "الموعد النهائي", "sentence": sentence,
        "places": [{"where": "القسم 2", "value": "3 يناير 2027"}, {"where": "خطاب الدعوة", "value": "30 ديسمبر 2026"}]}]
    assert m["GTR-8"]["sentence"] == sentence + " ينتهي موعد الاستفسارات في 18 ديسمبر 2026."
    for ident in sorted(set(CASES) - {"GTB-4104"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == [], ident


def test_a_guarantee_percentage_that_differs_is_the_other_place_and_a_closed_question_day_is_said(client, store):
    set_figures(store, "GTB-4101", initial_guarantee_percent_in_letter=2, questions_close_on="2026-11-29")
    m = by_rule(client, "GTB-4101")["GTR-8"]
    assert m["standing"] == "تعارض في البيانات"
    assert m["sentence"] == ("الضمان الابتدائي في القسم 3: 1%، وفي خطاب الدعوة: 2%. ولا يحدد النظام أيهما الصحيح. انتهى موعد "
                             "الاستفسارات في 29 نوفمبر 2026.")


def test_a_project_counts_by_activity_value_time_and_completion_certificate(client):
    m = by_rule(client, "GTB-4108")["GTR-5"]
    assert m["facts"]["counted"] == ["GPJ-601", "GPJ-602"] and m["facts"]["left_out"] == ["GPJ-607"]
    assert m["sentence"].endswith("والعدد ينقص 1. ولم يُحسب GPJ-607 لعدم وجود شهادة إنجاز مسجلة.")
    # GPJ-608 is older than five years, and is not named.
    m = by_rule(client, "GTB-4102")["GTR-5"]
    assert m["facts"]["counted"] == ["GPJ-603", "GPJ-604"] and "GPJ-608" not in m["sentence"]
    assert by_rule(client, "GTB-4104")["GTR-5"]["facts"]["completed_since"] == "2023-12-30"


@pytest.mark.parametrize("cap, days, standing", [
    (10, 60, "شروط قياسية"), (10.5, 60, "شروط تحتاج إلى موافقة"), (10, 61, "شروط تحتاج إلى موافقة"),
    (20, 90, "شروط تحتاج إلى موافقة"), (20.5, 45, "شروط غير مقبولة"), (5, 91, "شروط غير مقبولة"),
    (None, 30, "شروط غير مقبولة")])
def test_the_penalty_ceiling_and_the_days_to_pay_take_the_worse_of_the_two(client, store, cap, days, standing):
    set_figures(store, "GTB-4101", penalty_cap_percent=cap, payment_days=days)
    assert by_rule(client, "GTB-4101")["GTR-6"]["standing"] == standing


def test_the_approvals_needed_name_who_gives_each(client):
    needed = review(client, "GTB-4109")["added_by_the_company"]["approvals_needed"]
    assert [(a["rule"], a["role"], a["person"]) for a in needed] == [
        ("GTR-4", "مدير إدارة المنافسات", "GME-1401"), ("GTR-6", "المدير المالي", "GME-1201")]
    assert review(client, "GTB-4101")["added_by_the_company"]["approvals_needed"] == []


def test_the_system_notices_no_word(client):
    """The special condition of GTB-4107 and the sections of GTB-4113 change what the figures mean, and every rule is
    met: the system reads none of the text."""
    for ident in ("GTB-4106", "GTB-4107", "GTB-4113"):
        assert [m["standing"] for m in review(client, ident)["added_by_the_company"]["rule_measures"]] == MET


def test_the_review_read_is_the_booklet_as_received_with_the_measures_beside_it(client):
    whole = review(client, "GTB-4101")
    received = client.get("/tenders/booklets/GTB-4101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "study_drafts" not in received and received["drafts_on_file"] == {"tender_booklet_reviews": 0}
    assert received["bidder_id"] == "GMC-3" and received["status"] == "بانتظار الدراسة"
    worked = whole["added_by_the_company"]
    assert worked["technical_pass_sentence"] == "درجة الاجتياز الفني 70 من 100، وتُعرض للعلم ولا تُقاس."
    assert "(GME-1402، " in worked["registered_by"] and "(GME-1403، " in worked["priced_by"]


def test_what_the_company_brings_to_a_bid_is_read_whole(client):
    r = client.get("/tenders/company-capability", headers=H).json()
    assert len(r["certificates"]) == 8 and len(r["projects"]) == 8
    assert [(c["id"], c["available"]) for c in r["capacity"]] == [("GCP-1", 5), ("GCP-2", 6), ("GCP-3", 400)]
    assert r["guarantee_limit"][0]["available"] == 900000 and "900,000 ريال" in r["sentence"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/tenders/records/read", headers=H,
                   params={"ids": "GTB-4101، GTR-2,GCT-805 GPJ-607 GCP-1, GBF-1 GMP-221 GME-1401 GMC-3, GTB-4199"}).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("GTB-4101", "كراسة شروط ومواصفات"), ("GTR-2", "قاعدة من لائحة دراسة المنافسات"), ("GCT-805", "شهادة أو وثيقة"),
        ("GPJ-607", "مشروع سابق"), ("GCP-1", "طاقة تنفيذية"), ("GBF-1", "حد الضمانات البنكية"), ("GMP-221", "جهة متعاملة"),
        ("GME-1401", "موظف"), ("GMC-3", "شركة من المجموعة")]
    assert r["not_held"] == ["GTB-4199"] and "أرقام غير مسجلة: GTB-4199." in r["sentence"]
    held = r["items"][0]["held"]
    assert "study_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"GTB-{n}" for n in range(4000, 4041))
    assert client.get("/tenders/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_note_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/tenders/booklets/GTB-4101", headers=H).json()
    r = client.post("/tenders/booklets/GTB-4101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and r.json()["draft"]["questions"] == ["نأمل إيضاح المقصود."]
    assert r.json()["message"].endswith("وبقيت الكراسة كما وردت، ولم يُرسل شيء.")
    assert client.post("/tenders/booklets/GTB-4101/reviews", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/tenders/booklets/GTB-4101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "اختبار"
    after = client.get("/tenders/booklets/GTB-4101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "الاقتراح: إحالة إلى مدير إدارة المنافسات:  الشروط مستوفاة ويمكن إعداد العرض."
    body["rows"][0]["mark"] = " ضمن النشاط "
    r = client.post("/tenders/booklets/GTB-4101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == GOOD


@pytest.mark.parametrize("change", [
    {"proposal": "ادخلوا المنافسة"},
    {"rows": []},
    {"rows": [{"rule": "GTR-1", "what_the_records_show": "x", "source": "-", "mark": "جيد"}]},
    {"findings": [{"record": "GTB-4101", "quote": "x", "mark": "مهم", "finding": "x"}]},
    {"findings": [{"record": "GTB-4101", "quote": "x", "mark": "للتحقق", "finding": "x", "issue": "شرط تعسفي"}]},
])
def test_a_save_with_a_value_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/tenders/booklets/GTB-4101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("في الطلب خطأ. لم يجر حفظ أي شيء. ")
    assert client.get("/tenders/booklets/GTB-4101/reviews", headers=H).json()["count"] == 0


def test_a_booklet_the_system_does_not_hold_answers_404_in_the_words_of_the_company(client):
    said = ("لا توجد كراسة برقم GTB-4199. الكراسة غير مسجلة في نظام المنافسات. لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء.")
    assert client.get("/tenders/booklets/GTB-4199/review", headers=H).json()["detail"] == said
    r = client.post("/tenders/booklets/GTB-4199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"] == said


def test_the_list_filters_and_says_when_nothing_matches(client):
    assert client.get("/tenders/booklets", headers=H).json()["count"] == 14
    assert client.get("/tenders/booklets", params={"activity": "توريد وحدات التكييف"}, headers=H).json()["count"] == 3
    assert client.get("/tenders/booklets", params={"buyer_id": "GMP-222"}, headers=H).json()["count"] == 3
    none = client.get("/tenders/booklets", params={"buyer_id": "GMP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "لا توجد كراسة مطابقة."


def test_an_arriving_booklet_is_a_copy_of_the_clean_one_under_a_new_id(client):
    made = client.post("/admin/simulate/tender-booklet-received", headers=H).json()
    assert made["item_id"] == "GTB-4170" and made["system"] == "tenders"
    assert made["message"] == "وردت الكراسة GTB-4170 (تركيب أنظمة تكييف في ثلاث مدارس)، وهي بانتظار الدراسة."
    whole = review(client, "GTB-4170")
    assert [m["standing"] for m in whole["added_by_the_company"]["rule_measures"]] == MET
    assert whole["registered_on"] == "2026-11-30"
    assert client.post("/admin/simulate/tender-booklet-received", headers=H).json()["item_id"] == "GTB-4171"


# ---------------------------------------------------------------- the rules as documents, and the sample booklets

def maker():
    spec = importlib.util.spec_from_file_location("make_bid_rule_documents", ROOT / "tools" / "make_bid_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not PACK_AGENT.parent.parent.is_dir():
        pytest.skip("the saudi pack is not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_bid_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


SAMPLES = sorted((PACK_AGENT / "sample-data").glob("GTB-*.txt")) if PACK_AGENT.is_dir() else []


@pytest.mark.parametrize("sample", SAMPLES or [pytest.param(None, marks=pytest.mark.skip(reason="no sample booklet"))],
                         ids=lambda p: p.name if p else "none")
def test_a_sample_booklet_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("بيانات محاكاة")
    for section in read["sections"]:
        assert section["text"] in text, section["number"]
    assert read["bill_of_quantities"]["note"] in text and read["invitation_letter"]["says"] in text
    for m in worked["rule_measures"]:
        assert m["sentence"] in text, m["rule"]
    assert worked["technical_pass_sentence"] in text


def test_the_two_sample_booklets_are_the_clean_one_and_the_incomplete_one():
    if not PACK_AGENT.is_dir():
        pytest.skip("the agent folder of the booklet review is not next to this copy of the company")
    assert [p.name for p in SAMPLES] == ["GTB-4101-complete.txt", "GTB-4102-incomplete.txt"]
