"""The legal system (نظام العقود): the contract review standard, the contracts as received, the review read with every
topic measured, the disputes, the read of named records and the save of a draft contract review note. Also the standard
as documents and the sample contracts of the agent, each held to what the system gives."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
PACK_AGENT = Path(__file__).resolve().parents[2] / "saudi" / "agents" / "contract-review"

S, A, B, MISSING, NONE, DIFFER = "قياسي", "مقبول", "خارج المعيار", "بند إلزامي غير موجود", "لا يوجد نص", "اختلاف بين العقد والملحق"
USUAL = [S, S, NONE, S, S, S, S, S]
CASES = {
    "GLC-3101": USUAL,
    "GLC-3102": [S, S, NONE, S, S, NONE, MISSING, MISSING],
    "GLC-3103": [A] * 8,
    "GLC-3104": [DIFFER, S, S, S, S, S, S, S],
    "GLC-3105": [S, S, S, B, S, NONE, S, S],
    "GLC-3106": USUAL,
    "GLC-3107": USUAL,
    "GLC-3108": [B, S, NONE, S, S, S, S, B],
    "GLC-3109": USUAL,
    "GLC-3110": USUAL,
    "GLC-3111": [S, S, MISSING, S, S, S, S, S],
    "GLC-3112": USUAL,
    "GLC-3113": [B, A, NONE, S, S, S, S, S],
}
UNHELD = {"GLC-3102": ["البند 5"], "GLC-3112": ["البند 8"]}


def review(client, ident):
    r = client.get(f"/legal/contracts/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def by_topic(client, ident):
    return {m["topic"]: m for m in review(client, ident)["added_by_the_company"]["topic_measures"]}


def good_body():
    return {"rows": [{"topic": "GCS-1 قيمة العقد وشروط الدفع", "what_the_records_show": "القيمة مطابقة.",
                      "source": "GLC-3101 البند 1", "mark": "قياسي", "wording": ""}],
            "proposal": "إحالة إلى أخصائي العقود: بنود العقد قياسية", "summary": "اختبار.", "drafted_by": "اختبار"}


def test_the_standard_holds_eight_topics_each_with_its_wording_for_both_kinds(client):
    read = client.get("/legal/contract-playbook", headers=H).json()
    items = read["items"]
    assert [p["id"] for p in items] == [f"GCS-{n}" for n in range(1, 9)]
    assert [p["id"] for p in items if p["required"]] == ["GCS-1", "GCS-2", "GCS-4", "GCS-5", "GCS-7", "GCS-8"]
    for p in items:
        assert set(p["wording"]) == {"عقد شراء", "عقد بيع"} and all(p["wording"].values())
        assert p["text"] and p["requirement"]
    assert read["title"] == "معيار مراجعة العقود في مجموعة غيمران" and "يقرر أخصائي العقود" in read["closing_sentence"]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_contract_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == [f"GCS-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert {w["topic"] for w in worked["playbook_wording"]} == \
        {m["topic"] for m in worked["topic_measures"] if m["standing"] not in (S, NONE)}
    assert [x["clause"] for x in worked["topics_not_in_the_playbook"]] == UNHELD.get(ident, [])


@pytest.mark.parametrize("ident", sorted(CASES))
def test_the_words_of_the_other_party_and_the_standard_wording_carry_no_diacritic(client, ident):
    read = review(client, ident)
    texts = [c["text"] for c in read["clauses"]] + [read["annex"]["note"], read["cover_letter"]["says"]]
    texts += [w["wording"] for w in read["added_by_the_company"]["playbook_wording"]]
    assert not [t for t in texts if re.search("[\u064b-\u0652]", t)]


def test_a_figure_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = by_topic(client, "GLC-3101")
    assert m["GCS-1"]["sentence"] == (
        "البند 1 (القيمة وشروط الدفع): قيمة العقد 414,000 ريال شاملة ضريبة القيمة المضافة، وتطابق مجموع ملحق الأسعار. مدة السداد "
        "45 يومًا من استلام الفاتورة، وهذا يساوي الحد الأدنى للنطاق القياسي تمامًا، فالتصنيف: قياسي.")
    m = by_topic(client, "GLC-3103")
    lower, upper = "وهذا يساوي الحد الأدنى للنطاق المقبول تمامًا، فالتصنيف: مقبول.", "وهذا يساوي الحد الأعلى للنطاق المقبول تمامًا، فالتصنيف: مقبول."
    assert m["GCS-1"]["sentence"].endswith(f"مدة السداد 30 يومًا من استلام الفاتورة، {lower}")
    assert m["GCS-2"]["sentence"] == (
        "البند 2 (غرامة التأخير): غرامة التأخير 0.5% أسبوعيًا بحد أعلى 5% من قيمة العقد. النسبة الأسبوعية 0.5%، " + lower
        + " نسبة الحد الأعلى للغرامة 5%، " + lower + " والتصنيف الأقل بينهما: مقبول.")
    assert m["GCS-4"]["sentence"].endswith(upper) and m["GCS-6"]["sentence"].endswith(upper)
    assert m["GCS-5"]["sentence"].endswith(lower) and "12 شهرًا" in m["GCS-5"]["sentence"]
    assert m["GCS-7"]["sentence"] == ("البند 7 (السرية والبيانات الشخصية): يبقى الالتزام بالسرية 3 سنوات بعد انتهاء العقد، " + lower)


def test_a_figure_inside_a_band_or_outside_both_names_the_bands(client):
    assert by_topic(client, "GLC-3111")["GCS-1"]["sentence"].endswith(
        "مدة السداد 60 يومًا من استلام الفاتورة، وهذا ضمن النطاق القياسي (45 يومًا فأكثر)، فالتصنيف: قياسي.")
    assert by_topic(client, "GLC-3113")["GCS-1"]["sentence"].endswith(
        "مدة السداد 61 يومًا من استلام الفاتورة، وهذا خارج النطاق القياسي (حتى 30 يومًا) والنطاق المقبول (من 31 إلى 60 يومًا)، "
        "فالتصنيف: خارج المعيار.")


def set_figures(store, ident, topic, **figures):
    clause = next(c for c in store.data["lg_contracts"][ident]["clauses"] if c["topic"] == topic)
    clause["figures"] = figures


@pytest.mark.parametrize("kind_of, rate, cap, standing", [
    ("GLC-3101", 1, 10, S), ("GLC-3101", 0.9, 10, A), ("GLC-3101", 1, 9.5, A), ("GLC-3101", 0.4, 10, B),
    ("GLC-3101", 1.5, 10, B), ("GLC-3101", 1, 12, B), ("GLC-3101", 1, 4, B),
    ("GLC-3102", 0.4, 5, S), ("GLC-3102", 0.6, 5, A), ("GLC-3102", 0.5, 6, A), ("GLC-3102", 1.1, 5, B),
    ("GLC-3102", 0.5, 11, B)])
def test_the_penalty_takes_the_lower_standing_of_its_rate_and_its_ceiling(client, store, kind_of, rate, cap, standing):
    set_figures(store, kind_of, "GCS-2", penalty_rate=rate, penalty_cap=cap)
    m = by_topic(client, kind_of)["GCS-2"]
    assert m["standing"] == standing and m["sentence"].endswith(f"والتصنيف الأقل بينهما: {standing}.")


@pytest.mark.parametrize("ident, topic, flag, said", [
    ("GLC-3101", "GCS-2", "no_cap", "لا حد أعلى لغرامة التأخير"),
    ("GLC-3101", "GCS-4", "unlimited", "لا حد أعلى لمسؤولية شركتنا"),
    ("GLC-3101", "GCS-6", "no_exit", "لا يحق لشركتنا إنهاء العقد"),
    ("GLC-3101", "GCS-7", "no_term", "لم تُحدد مدة للالتزام بالسرية")])
def test_a_registered_mark_puts_a_clause_beyond_the_standard(client, store, ident, topic, flag, said):
    set_figures(store, ident, topic, **{flag: True})
    m = by_topic(client, ident)[topic]
    assert m["standing"] == B and m["sentence"].endswith(f"{said}، فالتصنيف: خارج المعيار.")


def test_the_bands_of_a_sale_run_the_other_way_and_the_side_of_the_group_is_said(client):
    m = by_topic(client, "GLC-3105")
    assert m["GCS-1"]["sentence"].endswith("30 يومًا من استلام الفاتورة، وهذا يساوي الحد الأعلى للنطاق القياسي تمامًا، فالتصنيف: قياسي.")
    assert m["GCS-4"]["sentence"] == "البند 4 (حد المسؤولية): لا حد أعلى لمسؤولية شركتنا، فالتصنيف: خارج المعيار."
    assert review(client, "GLC-3105")["added_by_the_company"]["our_side"] == "الطرف الثاني (البائع)"
    assert review(client, "GLC-3101")["added_by_the_company"]["our_side"] == "الطرف الأول (المشتري)"


def test_the_guarantee_is_required_from_the_limit_on_and_the_sentence_says_why(client):
    assert by_topic(client, "GLC-3103")["GCS-3"]["sentence"].endswith(
        "فالتصنيف: مقبول. وهذا البند إلزامي لأن قيمة عقد الشراء تساوي 500,000 ريال تمامًا، وهو الحد الذي يصبح عنده الضمان إلزاميًا.")
    assert by_topic(client, "GLC-3111")["GCS-3"]["sentence"] == (
        "لا يوجد في العقد بند عن الضمان البنكي لحسن التنفيذ، وهو بند إلزامي في معيار مراجعة العقود، لأن قيمة عقد الشراء 1,035,000 "
        "ريال تبلغ 500,000 ريال فأكثر.")
    assert by_topic(client, "GLC-3101")["GCS-3"]["sentence"] == \
        "لا يوجد في العقد بند عن الضمان البنكي لحسن التنفيذ، وهو بند اختياري."
    assert "إلزامي" not in by_topic(client, "GLC-3105")["GCS-3"]["sentence"]  # a sale of more than the limit


def test_a_choice_names_its_standing_and_a_missing_topic_says_whether_it_is_required(client):
    m = by_topic(client, "GLC-3108")
    assert m["GCS-8"]["sentence"] == ("البند 7 (اللغة وتسوية النزاعات): تُعتمد لغة أخرى أو يُعقد الاختصاص لجهة خارج المملكة، فالتصنيف: "
                                      "خارج المعيار.")
    assert m["GCS-8"]["facts"] == {"forum": "لغة أخرى أو اختصاص خارج المملكة"}
    assert m["GCS-1"]["sentence"].endswith("وتطابق مجموع ملحق الأسعار. يشترط العقد دفع القيمة كاملة مقدمًا، فالتصنيف: خارج المعيار.")
    m = by_topic(client, "GLC-3102")
    assert m["GCS-8"]["sentence"] == "لا يوجد في العقد بند عن اللغة وتسوية النزاعات، وهو بند إلزامي في معيار مراجعة العقود."
    assert m["GCS-6"]["sentence"] == "لا يوجد في العقد بند عن المدة والإنهاء والتنازل، وهو بند اختياري."


def test_the_contract_and_the_annex_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "GLC-3104")["added_by_the_company"]
    assert worked["annex_total"] == 897000
    first = worked["topic_measures"][0]
    assert first["facts"] == {"body_amount": 862500, "annex_total": 897000, "difference": 34500}
    assert first["sentence"] == ("البند 1 (القيمة وشروط الدفع): قيمة العقد في هذا البند 862,500 ريال، ومجموع ملحق الأسعار 897,000 ريال، "
                                 "والفرق 34,500 ريال. ولا يحدد النظام أيهما الصحيح.")
    assert worked["records_that_may_disagree"] == [{
        "topic": "GCS-1", "records": ["GLC-3104 البند 1", "GLC-3104 ملحق الأسعار"],
        "sentence": first["sentence"] + " ولم يقرأ النظام نص العقد ولا نص الملحق."}]
    for ident in sorted(set(CASES) - {"GLC-3104"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == [], ident


def test_the_system_does_not_notice_an_amount_in_words_that_differs_from_its_figures(client):
    read = review(client, "GLC-3109")
    assert "253,000 ريال" in read["clauses"][0]["text"] and "مائتان وخمسة وثلاثون ألف ريال" in read["clauses"][0]["text"]
    assert "235" not in json.dumps(read, ensure_ascii=False)


def test_a_clause_on_a_topic_the_standard_does_not_hold_is_listed(client):
    worked = review(client, "GLC-3102")["added_by_the_company"]
    assert worked["topics_not_in_the_playbook"] == [{
        "clause": "البند 5", "heading": "حصرية التوريد", "source": "GLC-3102 البند 5",
        "sentence": "البند 5 (حصرية التوريد) لا يندرج تحت أي من البنود الثمانية في معيار مراجعة العقود."}]


def test_only_an_open_dispute_with_the_counterparty_is_a_control_line(client):
    worked = review(client, "GLC-3105")["added_by_the_company"]
    assert [x["id"] for x in worked["open_disputes"]] == ["GLD-501"]
    sentence = worked["dispute_sentence"]
    assert sentence == worked["open_disputes"][0]["sentence"]
    assert sentence.startswith("GLD-501: نزاع مفتوح بين المجموعة وشركة ركنوفا العقارية (GMP-213) بشأن تأخر سداد دفعة من عقد سابق، فُتح في "
                               "11 سبتمبر 2026، والمتابعة لدى ")
    assert "(GME-1101، " in sentence and sentence.endswith(". هذه نقطة رقابية، ولا تنسب خطأ إلى أحد.")
    closed = review(client, "GLC-3102")["added_by_the_company"]
    assert closed["open_disputes"] == [] and closed["dispute_sentence"] == \
        "لا يوجد في نظام العقود نزاع مفتوح مع شركة طيفران للفنادق (GMP-205)."
    listed = client.get("/legal/disputes", params={"counterparty_id": "GMP-205"}, headers=H).json()["items"]
    assert [x["status"] for x in listed] == ["مغلق"]
    assert client.get("/legal/disputes", params={"open_only": True}, headers=H).json()["count"] == 1


def test_the_review_read_is_the_contract_as_received_with_the_measures_beside_it(client):
    whole = review(client, "GLC-3101")
    received = client.get("/legal/contracts/GLC-3101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"contract_reviews": 0}
    assert len(received["clauses"]) == 7 and received["cover_letter"]["says"] and received["status"] == "بانتظار المراجعة"
    worked = whole["added_by_the_company"]
    assert "(GME-1703، " in worked["requested_by"] and worked["day_of_the_review"] == "30 نوفمبر 2026"
    assert worked["received_written_out"] == "28 نوفمبر 2026 الساعة 10:20"


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/legal/records/read", params={"ids": "GLC-3101، GMP-201,GCS-2 GLD-501 GME-1102, GMC-2, GLC-3199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("GLC-3101", "عقد"), ("GMP-201", "جهة متعاملة"), ("GCS-2", "بند من معيار مراجعة العقود"), ("GLD-501", "نزاع"),
        ("GME-1102", "موظف"), ("GMC-2", "شركة من المجموعة")]
    assert r["not_held"] == ["GLC-3199"] and "أرقام غير مسجلة: GLC-3199." in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"GLC-{n}" for n in range(3000, 3041))
    assert client.get("/legal/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/legal/contracts/GLC-3101", headers=H).json()
    r = client.post("/legal/contracts/GLC-3101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "وبقي العقد كما ورد، ولم يُرسل شيء." in r.json()["message"]
    again = client.post("/legal/contracts/GLC-3101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/legal/contracts/GLC-3101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "اختبار"
    after = client.get("/legal/contracts/GLC-3101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "الاقتراح: إحالة إلى أخصائي العقود:  بنود العقد قياسية."
    body["rows"][0]["mark"] = " قياسي "
    r = client.post("/legal/contracts/GLC-3101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "إحالة إلى أخصائي العقود: بنود العقد قياسية"


@pytest.mark.parametrize("change", [
    {"proposal": "العقد صالح للتوقيع"},
    {"rows": []},
    {"rows": [{"topic": "GCS-1", "what_the_records_show": "x", "source": "-", "mark": "جيد"}]},
    {"findings": [{"record": "GLC-3101", "quote": "x", "mark": "مهم", "finding": "x", "topic": "GCS-1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/legal/contracts/GLC-3101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("في الطلب خطأ. لم يجر حفظ أي شيء. ")
    assert client.get("/legal/contracts/GLC-3101/reviews", headers=H).json()["count"] == 0


def test_a_contract_the_system_does_not_hold_answers_404_in_the_words_of_the_company(client):
    said = ("لا يوجد عقد برقم GLC-3199. العقد غير مسجل في نظام العقود. لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء.")
    assert client.get("/legal/contracts/GLC-3199/review", headers=H).json()["detail"] == said
    r = client.post("/legal/contracts/GLC-3199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"] == said


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/legal/contracts", params={"kind": "عقد بيع"}, headers=H).json()["count"] == 5
    assert client.get("/legal/contracts", params={"counterparty_id": "GMP-203"}, headers=H).json()["count"] == 2
    none = client.get("/legal/contracts", params={"counterparty_id": "GMP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "لا يوجد عقد مطابق."


def test_an_arriving_contract_is_a_copy_of_the_clean_one_under_a_new_id(client):
    made = client.post("/admin/simulate/contract-received", headers=H).json()
    assert made["item_id"] == "GLC-3170" and made["system"] == "legal"
    assert made["message"] == "ورد العقد GLC-3170 (عقد توريد ضواغط تبريد)، وهو بانتظار مراجعة الإدارة القانونية."
    whole = review(client, "GLC-3170")
    assert [m["standing"] for m in whole["added_by_the_company"]["topic_measures"]] == CASES["GLC-3101"]
    assert whole["received_at"].startswith("2026-11-30")
    assert client.post("/admin/simulate/contract-received", headers=H).json()["item_id"] == "GLC-3171"


# ---------------------------------------------------------------- the standard as documents, and the sample contracts

def maker():
    spec = importlib.util.spec_from_file_location("make_playbook_documents", ROOT / "tools" / "make_playbook_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_standard_documents_are_what_the_script_writes():
    if not PACK_AGENT.parent.parent.is_dir():
        pytest.skip("the saudi pack is not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_playbook_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


SAMPLES = sorted((PACK_AGENT / "sample-data").glob("GLC-*.txt")) if PACK_AGENT.is_dir() else []


@pytest.mark.parametrize("sample", SAMPLES or [pytest.param(None, marks=pytest.mark.skip(reason="no sample contract"))],
                         ids=lambda p: p.name if p else "none")
def test_a_sample_contract_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("بيانات محاكاة")
    for clause in read["clauses"]:
        assert clause["text"] in text, clause["number"]
    assert read["annex"]["note"] in text and read["cover_letter"]["says"] in text
    for m in worked["topic_measures"]:
        assert m["sentence"] in text, m["topic"]
    for x in worked["topics_not_in_the_playbook"]:
        assert x["sentence"] in text
    assert worked["dispute_sentence"] in text
    for w in worked["playbook_wording"]:
        assert w["wording"] in text, w["topic"]


def test_the_two_sample_contracts_are_the_clean_one_and_the_incomplete_one():
    if not PACK_AGENT.is_dir():
        pytest.skip("the agent folder of the contract review is not next to this copy of the company")
    assert [p.name for p in SAMPLES] == ["GLC-3101-complete.txt", "GLC-3102-incomplete.txt"]
