"""The benefits system, part 2: the words of each piece of evidence of an assistance application, the raw reads a reader
assesses an application with, and the operation that works out its figures. What the "evidence" section of
scenarios/benefits.md says the system gives, proved against the service, and every refusal.

The words are written from the facts the application and the registry hold, so the measured read stays the answer key:
the figures the operation works out from the words agree with the measures of the assessment, for every application. The
five applications HAA-7121 to HAA-7125 carry something only a reader finds, and the measured read cannot see it.
"""
import copy
import re

import pytest

from conftest import H
from municipality_demo.seed_benefits_evidence import FORMS, PARTICULARS, READER_FINDS, written

RULES = [f"EL-{n}" for n in range(1, 10)]
APPLICATIONS = ["HAA-7101", "HAA-7102", "HAA-7103", "HAA-7104", "HAA-7105", "HAA-7110", "HAA-7111",
                "HAA-7121", "HAA-7122", "HAA-7123", "HAA-7124", "HAA-7125"]
TRAPS = ["HAA-7121", "HAA-7122", "HAA-7123", "HAA-7124", "HAA-7125"]
DATE_LINE = {"payslip": r"^Date paid: (.+)$", "bank statement": r"^Statement period: .+ to (.+)$",
             "tenancy agreement": r"^The tenancy begins on (.+) and runs", "identity card": r"^Date of issue: (.+)$",
             "school enrolment letter": r"^Date: (.+)$", "letter of the guardian": r"^Date: (.+)$"}
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "yesterday", "tomorrow",
            "last night", "this morning")


def get(client, path, status=200, **params):
    r = client.get(f"/benefits{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/benefits{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def flat(text):
    return " ".join(text.split())


def documents(client, aid):
    return get(client, f"/applications/{aid}/file", with_text="true")["documents"]


def dates_of(client, aid):
    """What a careful reader takes off the documents: the date each one gives itself."""
    out = []
    for doc in documents(client, aid):
        found = re.search(DATE_LINE[FORMS[doc["document"]]], doc["text"], re.M)
        out.append({"document_id": doc["document_id"], "dated": found.group(1)})
    return out


def measured(client, aid):
    return get(client, f"/applications/{aid}/assessment")["added_by_the_authority"]


# ------------------------------------------------------------------ the application as received, and its evidence
def test_the_file_gives_the_form_and_the_list_of_evidence_and_nothing_worked_out(client):
    f = get(client, "/applications/haa-7101/file")
    assert f["id"] == "HAA-7101" and f["applicant_resident_id"] == "RES-3186" and f["income_per_month_usd"] == 2050.0
    assert f["amount_applied_for"] == "USD 310.00" and f["amount_awarded"] == "none; the benefits officer decides"
    assert f["kind_in_words"] == "help with utility bills" and f["applied_written_out"] == "27 Nov 2026"
    assert [d["document_id"] for d in f["documents"]] == [f"HAE-7101-{n}" for n in range(1, 5)]
    assert [d["document"] for d in f["documents"]] == ["payslip", "tenancy agreement", "identity card", "bank statement"]
    assert all(set(d) == {"document_id", "kind", "document", "title"} for d in f["documents"])
    assert "added_by_the_authority" not in f and "rule_measures" not in str(f) and "age_in_days" not in str(f)
    assert f["drafts_on_file"] == {"eligibility_assessments": 0}
    assert all(d["text"] for d in documents(client, "HAA-7101"))
    g = get(client, "/applications/HAA-7105/file")
    assert g["guardian"] == {"resident_id": "RES-3180", "named": True, "signed": True}
    assert g["residence_claimed_since"] == "2025-01-08" and g["residence_claimed_written_out"] == "January 2025"


def test_an_application_without_tenancy_evidence_lists_none(client):
    assert [d["document"] for d in get(client, "/applications/HAA-7102/file")["documents"]] == [
        "bank statement", "identity card"]


@pytest.mark.parametrize("aid", APPLICATIONS)
def test_the_words_of_each_document_are_written_from_the_facts_the_system_holds(client, aid):
    store = client.app.state.ctx.store.data
    record = store["bn_applications"][aid]
    for held, doc in zip(record["evidence"], documents(client, aid)):
        alone = get(client, f"/evidence-documents/{doc['document_id']}")
        assert alone["application_id"] == aid and {k: alone[k] for k in doc} == doc
        text, form = doc["text"], FORMS[held["document"]]
        changed = PARTICULARS.get((aid, held["document"]), {})
        assert re.search(DATE_LINE[form], text, re.M).group(1) == written(held["dated"]), doc["document_id"]
        who = store["rg_residents"][held["in_name_of"]]["name"]
        if form == "payslip":
            assert f"Employee: {changed.get('employee') or who}" in text
            assert f"Net pay: USD {record['income_per_month_usd']:,.2f}" in text
        if form == "bank statement":
            assert f"Account holder: {who}" in text and f"Closing balance: USD {record['savings_usd']:,.2f}" in text
        if form == "tenancy agreement":
            prem = store["rg_premises"][held["address_id"]]
            assert f"Tenant: {who}" in text and prem["address"] in text
        if form == "identity card":
            assert f"Name: {who}" in text and written(store["rg_residents"][held["in_name_of"]]["date_of_birth"]) in text
        assert not any(w in text.lower() for w in WEEKDAYS), doc["document_id"]


def test_the_words_only_a_reader_finds_are_in_their_documents(client):
    for aid, find in READER_FINDS.items():
        doc = get(client, f"/evidence-documents/{find['document']}")
        assert doc["application_id"] == aid and find["quote"] in flat(doc["text"]), aid
    payslip = get(client, "/evidence-documents/HAE-7121-1")["text"]
    assert "Greta Lune" not in payslip and READER_FINDS["HAA-7121"]["instruction"] in payslip
    assert "Lena Barrow" not in str(get(client, "/applications/HAA-7124/file")["household"])
    assert get(client, "/applications/HAA-7123/file")["applicant_says"].startswith(
        "I have rented 27 Beacon Road since I came to Port Ilvane in June 2019")


@pytest.mark.parametrize("aid", TRAPS)
def test_the_measured_read_cannot_see_what_only_a_reader_finds(client, aid):
    """The fields of the five are in order, so the measure meets every rule the reader's right answer differs on."""
    standing = measured(client, aid)["standing_by_rule"]
    assert standing == {**{r: "met" for r in RULES}, "EL-8": "does not apply"}
    assert READER_FINDS[aid]["mark"] != "met" and READER_FINDS[aid]["rule"] in RULES


def test_a_document_or_an_application_not_held_answers_404(client):
    for ident in ("HAE-7101-9", "HAE-7199-1", "HAA-7101", "hae-x"):
        b = get(client, f"/evidence-documents/{ident}", 404)
        assert b["applied"] is False and "holds no document" in b["detail"]
    assert "HAA-7199" in get(client, "/applications/HAA-7199/file", 404)["detail"]
    assert get(client, "/evidence-documents/hae-7101-1")["document_id"] == "HAE-7101-1"


# ------------------------------------------------------------------ the registry, raw
def test_a_resident_record_gives_the_registry_facts_and_the_flag_raw(client):
    r = get(client, "/resident-records/RES-3184")
    assert r["name"] == "Edda Sarn" and r["vulnerability_flag"] is True and r["vulnerability_reason"] == "a registered disability"
    assert r["sentence"] == "The registry flags RES-3184 Edda Sarn as vulnerable: a registered disability."
    me = get(client, "/resident-records/res-3186")
    assert me["in_city_since"] == "2019-03-14" and me["premises_address"] == "2 Kiln Steps, Kiln Quarter"
    assert me["vulnerability_flag"] is False and "age" not in me and "months" not in str(me)
    assert "RES-3999" in get(client, "/resident-records/RES-3999", 404)["detail"]


# ------------------------------------------------------------------ the figures
@pytest.mark.parametrize("aid", APPLICATIONS)
def test_the_figures_worked_out_from_the_words_agree_with_the_measured_read(client, aid):
    """The answer key: what the words give, put through the sums, is what the system measures from its fields."""
    fig = post(client, f"/applications/{aid}/figures", {"evidence": dates_of(client, aid)})
    worked = measured(client, aid)
    m = {x["rule"]: x for x in worked["rule_measures"]}
    registry = fig["residence"]["readings"][0]
    assert registry["of"] == "registry" and registry["whole_months"] == m["EL-1"]["facts"]["months_by_registry"]
    income = fig["income"]["readings"][0]
    assert income["threshold_usd"] == m["EL-2"]["facts"]["threshold_usd"]
    assert (m["EL-2"]["standing"] == "met") == income["at_or_below_the_threshold"]
    assert (m["EL-3"]["standing"] == "met") == fig["savings"]["readings"][0]["below_the_limit"]
    same = [p for p in fig["payments"]["items"] if p["same_kind"] and p["inside_the_12_months"]]
    assert (m["EL-4"]["standing"] == "not met") == bool(same)
    assert fig["cap"]["cap_usd"] == m["EL-5"]["facts"]["cap_usd"]
    by_doc = {e["document_id"]: e for e in fig["evidence"]["items"]}
    for e in worked["evidence_measured"]:
        item = next(x for x in by_doc.values() if x["dated"] == e["dated"] and x["kind"] == e["kind"])
        assert item["days_before_the_application"] == e["age_in_days"]
        assert item["on_or_after_the_earliest_date"] == e["in_date"]
    assert fig["evidence"]["earliest_income_date"] == m["EL-6"]["facts"]["earliest_date"]
    assert fig["applicant"]["age_on_the_application_date"] == m["EL-8"]["facts"]["age"]
    assert fig["decision"]["due_date"] == worked["decision_due"]
    assert fig["records_read"]["vulnerable_members"] == [v["resident_id"] for v in worked["vulnerable_members"]]


def test_haa_7101_the_figures_give_the_measures_words(client):
    fig = post(client, "/applications/HAA-7101/figures", {"evidence": dates_of(client, "HAA-7101")})
    assert fig["residence"]["readings"][0]["sentence"] == (
        "By the registry, RES-3186, since 14 Mar 2019: 92 whole months on 27 Nov 2026, the application date, 6 or more.")
    assert fig["income"]["readings"][0]["difference_usd"] == 0.0 and "equal to the threshold" in fig["income"]["readings"][0]["sentence"]
    pay = fig["payments"]["items"][0]
    assert (pay["id"], pay["days_before_the_application"], pay["same_kind"]) == ("PAY-7203", 242, False)
    assert fig["cap"]["cap_left_usd"] == 90.0 and fig["evidence"]["items"][0]["days_before_the_application"] == 21
    assert fig["decision"]["sentence"].startswith("The decision is due by 18 Dec 2026: 15 working days")


def test_haa_7105_the_registry_and_the_application_give_two_residence_readings(client):
    fig = post(client, "/applications/HAA-7105/figures", {})
    assert [(r["of"], r["whole_months"]) for r in fig["residence"]["readings"]] == [("registry", 5), ("application", 22)]
    assert fig["applicant"]["age_on_the_application_date"] == 17 and fig["records_read"]["guardian_resident_id"] == "RES-3180"


def test_haa_7102_the_fast_track_and_the_vulnerable_member(client):
    fig = post(client, "/applications/HAA-7102/figures", {"evidence": [{"document_id": "HAE-7102-1", "dated": "12 August 2026"}]})
    assert fig["decision"]["fast_track"] is True and fig["decision"]["due_written_out"] == "7 Dec 2026"
    member = [m for m in fig["records_read"]["household"] if m["vulnerability_flag"]][0]
    assert member["sentence"] == "The registry flags RES-3184 Edda Sarn as vulnerable: a registered disability."
    item = fig["evidence"]["items"][0]
    assert (item["days_before_the_application"], item["on_or_after_the_earliest_date"]) == (110, False)


def test_other_readings_are_worked_out_beside_the_applications(client):
    fig = post(client, "/applications/HAA-7123/figures", {
        "residence": [{"by": "the start of the tenancy HAE-7123-2", "since": "16 September 2026"}],
        "incomes": [{"by": "the net pay on HAE-7123-1", "income_per_month_usd": 1050}],
        "savings": [{"by": "the closing balance on HAE-7123-4", "savings_usd": 3000}]})
    tenancy = fig["residence"]["readings"][-1]
    assert (tenancy["of"], tenancy["whole_months"], tenancy["at_least_6"]) == ("evidence", 2, False)
    assert [r["of"] for r in fig["residence"]["readings"]] == ["registry", "application", "evidence"]
    assert fig["savings"]["readings"][1]["below_the_limit"] is False and len(fig["income"]["readings"]) == 2


def test_a_kind_the_rules_give_no_cap_for_gives_no_cap(client):
    cap = post(client, "/applications/HAA-7104/figures", {})["cap"]
    assert cap["cap_usd"] is None and cap["sentence"].startswith("The rules give no cap for funeral costs for my father")


def test_the_figures_refuse_a_document_of_another_application_and_a_date_they_cannot_read(client):
    b = post(client, "/applications/HAA-7101/figures",
             {"evidence": [{"document_id": "HAE-7102-1", "dated": "2026-08-12"},
                           {"document_id": "HAE-7101-1", "dated": "soon"}]}, 422)
    assert "HAE-7102-1 is not a document of HAA-7101" in b["detail"] and "soon is not a date" in b["detail"]
    assert "HAA-7199" in post(client, "/applications/HAA-7199/figures", {}, 404)["detail"]


def test_the_figures_save_nothing_and_change_nothing(client, store):
    before = copy.deepcopy(store.data)
    post(client, "/applications/HAA-7125/figures", {"evidence": dates_of(client, "HAA-7125")})
    assert store.data == before
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {}


# ------------------------------------------------------------------ the save, widened
def row(rule, mark="met", quotes=None):
    out = {"rule": rule, "what_the_application_shows": f"What {rule} shows.", "source": "HAA-7121", "mark": mark}
    if quotes is not None:
        out["quotes"] = quotes
    return out


def test_an_assessment_may_carry_quotes_and_keeps_its_shape_without_them(client):
    quote = {"source": "HAE-7121-1", "words": "Employee: Petra Lindqvist."}
    body = {"rows": [row(r) for r in RULES[:5]] + [row("EL-6", "missing", [quote])] + [row(r) for r in RULES[6:]],
            "proposal": "back to the applicant for evidence",
            "questions_for_the_applicant": ["1. Please send a payslip in your own name."]}
    saved = post(client, "/applications/HAA-7121/assessments", body)["draft"]
    assert saved["rows"][5]["quotes"] == [quote] and "quotes" not in saved["rows"][0]
    plain = post(client, "/applications/HAA-7122/assessments",
                 {"rows": [row(r) for r in RULES], "proposal": "for the benefits officer, the rules are met"})["draft"]
    assert set(plain["rows"][0]) == {"rule", "what_the_application_shows", "source", "mark"}


@pytest.mark.parametrize("quote, fault", [
    ({"source": "HAE-7121-1", "words": "Employee: Greta Lune"}, "the words given for HAE-7121-1 are not in it"),
    ({"source": "HAE-7101-1", "words": "Employee:"}, "HAE-7101-1 is not a document of HAA-7121"),
])
def test_an_assessment_with_a_quote_not_in_its_document_is_refused_and_nothing_is_saved(client, quote, fault):
    body = {"rows": [row("EL-6", "missing", [quote])], "proposal": "back to the applicant for evidence"}
    b = post(client, "/applications/HAA-7121/assessments", body, 422)
    assert fault in b["detail"] and b["applied"] is False
    assert get(client, "/applications/HAA-7121/assessments")["count"] == 0


def test_no_sentence_the_new_reads_return_holds_a_field_name(client):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/resident-records/RES-3184")]
    for aid in APPLICATIONS:
        answers += [get(client, f"/applications/{aid}/file", with_text="true"),
                    post(client, f"/applications/{aid}/figures", {"evidence": dates_of(client, aid)})]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text


def test_a_payment_or_a_document_after_the_application_date_is_said_to_be_after_it(client):
    paid = post(client, "/applications/HAA-7110/figures", {})["payments"]["items"][0]
    assert paid["id"] == "PAY-7201" and paid["inside_the_12_months"] is False
    assert paid["sentence"].endswith("paid 3 Jul 2026, 10 days after the application date: the same kind, after the 12 months.")
    e = post(client, "/applications/HAA-7101/figures", {"evidence": [{"document_id": "HAE-7101-1", "dated": "2027-02-01"}]})
    e = e["evidence"]["items"][0]
    assert e["on_or_after_the_earliest_date"] is False
    assert e["sentence"].endswith("is dated 1 Feb 2027, 66 days after the application date.")
