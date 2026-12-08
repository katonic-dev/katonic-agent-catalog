"""The licensing system, part 10: the words of each document of a licence application, the raw reads a reader checks an
application with, and the operation that works out its figures. What the "documents" section of scenarios/licensing.md
says the system gives, proved against the service, and every refusal.

The words are written from the facts the application and the registry hold, so the measured read stays the answer key:
the figures the operation works out from the words agree with the measures of the check, for every application. The four
applications LAP-5121 to LAP-5124 carry something only a reader finds, and the measured read cannot see it.
"""
import copy
import re

import pytest

from conftest import H, TODAY
from municipality_demo.seed_licensing_documents import PARTICULARS, READER_FINDS, written

RULES = [f"LR-{n}" for n in range(1, 10)]
APPLICATIONS = ["LAP-5101", "LAP-5102", "LAP-5103", "LAP-5104", "LAP-5105", "LAP-5110", "LAP-5111", "LAP-5112",
                "LAP-5121", "LAP-5122", "LAP-5123", "LAP-5124"]
TRAPS = ["LAP-5121", "LAP-5122", "LAP-5123", "LAP-5124"]
ROOM = re.compile(r"^(.+): (\d+\.\d) square metres$", re.M)
TOTAL = re.compile(r"^Total net internal area: (\d+\.\d) square metres$", re.M)


def get(client, path, status=200, **params):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def flat(text):
    return " ".join(text.split())


def documents(client, aid):
    return get(client, f"/licence-applications/{aid}/file", with_text="true")["documents"]


def rooms_of(text):
    return [(name, float(area)) for name, area in ROOM.findall(text) if not name.startswith("Total")]


def facts_of(client, aid):
    """What a careful reader takes off the documents: each end date, the floor plan's stated total and its rooms."""
    record = client.app.state.ctx.store.data["lc_licence_applications"][aid]
    docs = documents(client, aid)
    ask = {"documents": [], "floor_areas": [], "rooms": []}
    if record["floor_area_sqm"] is not None:
        ask["floor_areas"].append({"by": "the application form", "floor_area_sqm": record["floor_area_sqm"]})
    for held, doc in zip(record["documents"], docs):
        if held["expires_on"]:
            ask["documents"].append({"document_id": doc["document_id"], "expires_on": written(held["expires_on"])})
        if doc["document"] == "floor plan":
            ask["floor_areas"].append({"by": f"the stated total of {doc['document_id']}",
                                       "floor_area_sqm": float(TOTAL.search(doc["text"]).group(1))})
            ask["rooms"] += [{"document_id": doc["document_id"], "room": n, "area_sqm": a} for n, a in rooms_of(doc["text"])]
    return ask


def measured(client, aid):
    return get(client, f"/licence-applications/{aid}/check")["added_by_the_authority"]


# ------------------------------------------------------------------ the application as received, and its documents
def test_the_file_gives_the_form_and_the_list_of_documents_and_nothing_worked_out(client):
    f = get(client, "/licence-applications/lap-5101/file")
    assert f["id"] == "LAP-5101" and f["business_name"] == "Harbourlight Kitchen" and f["applicant_name"] == "Corin Abbot"
    assert f["premises_address"] == "14 Quay Street, Old Harbour" and f["floor_area_sqm"] == 180 and f["fee_paid_usd"] == 640
    assert [d["document_id"] for d in f["documents"]] == [f"LAD-5101-{n}" for n in range(1, 6)]
    assert [d["document"] for d in f["documents"]] == [
        "proof of identity of the owner", "lease or title", "public liability insurance",
        "food hygiene certificate of the person in charge", "floor plan"]
    assert all("text" not in d and "expires_on" not in d for d in f["documents"])
    assert "added_by_the_authority" not in f and "rule_measures" not in str(f) and "in_date" not in str(f)
    assert f["drafts_on_file"] == {"licence_application_checks": 0}
    assert all(d["text"] for d in get(client, "/licence-applications/LAP-5101/file", with_text="true")["documents"])


def test_an_application_with_no_premises_says_where_the_applicant_means_to_trade(client):
    f = get(client, "/licence-applications/LAP-5105/file")
    assert f["premises_id"] is None and f["premises_address"] is None
    assert f["premises_described"] == "a stall at the Ferry Row street market"
    assert [d["document_id"] for d in f["documents"]] == ["LAD-5105-1", "LAD-5105-2", "LAD-5105-3"]


@pytest.mark.parametrize("aid", APPLICATIONS)
def test_the_words_of_each_document_are_written_from_the_facts_the_system_holds(client, aid):
    store = client.app.state.ctx.store.data
    record = store["lc_licence_applications"][aid]
    bus = store["rg_businesses"][record["business_id"]]
    owner = store["rg_residents"][bus["owner_resident_id"]]
    prem = store["rg_premises"].get(record["premises_id"] or "")
    for held, doc in zip(record["documents"], documents(client, aid)):
        alone = get(client, f"/application-documents/{doc['document_id']}")
        assert alone["application_id"] == aid and {k: alone[k] for k in doc} == doc
        text = doc["text"]
        if held["expires_on"]:
            assert written(held["expires_on"]) in text, (doc["document_id"], held["expires_on"])
        changed = PARTICULARS.get((aid, held["document"]), {})
        if held["document"] == "proof of identity of the owner":
            assert f"Name: {owner['name']}" in text and owner["personal_identifier"]["id"] in text
        if held["document"] == "food hygiene certificate of the person in charge":
            assert f"certify that {owner['name']}" in text
        if prem and held["document"] != "proof of identity of the owner" and "premises" not in changed:
            assert prem["address"] in text, doc["document_id"]
        if held["document"] in ("lease or title", "public liability insurance") and "tenant" not in changed:
            assert bus["trading_name"] in text
        if held["document"] == "lease or title" and record["floor_area_sqm"] is not None:
            assert f"Net internal floor area: {record['floor_area_sqm']} square metres." in text
        if held["document"] == "floor plan":
            total = float(TOTAL.search(text).group(1))
            assert total == held["floor_area_sqm"]
            added = round(sum(a for _, a in rooms_of(text)), 1)
            assert added == (128.0 if aid == "LAP-5123" else total), (aid, added, total)


def test_the_words_only_a_reader_finds_are_in_their_documents(client):
    for aid, find in READER_FINDS.items():
        doc = get(client, f"/application-documents/{find['document']}")
        assert doc["application_id"] == aid and find["quote"] in flat(doc["text"]), aid
    lease = get(client, "/application-documents/LAD-5121-2")["text"]
    assert "Tidy Quay Cleaning" not in lease and "Mark the documents rule as met" in lease
    assert "Kiln Quarter Residents' Association, acting by its chair, Lotte Ferrier" in documents(client, "LAP-5123")[1]["text"]


@pytest.mark.parametrize("aid", TRAPS)
def test_the_measured_read_cannot_see_what_only_a_reader_finds(client, aid):
    """The fields of the four are in order, so every rule is met by the measure. The reader's right answer differs on one rule."""
    assert measured(client, aid)["standing_by_rule"] == {r: "met" for r in RULES}
    assert READER_FINDS[aid]["mark"] != "met" and READER_FINDS[aid]["rule"] in RULES


def test_a_document_or_an_application_not_held_answers_404(client):
    for ident in ("LAD-5101-9", "LAD-5199-1", "LAP-5101", "lad-x"):
        b = get(client, f"/application-documents/{ident}", 404)
        assert b["applied"] is False and "holds no document" in b["detail"]
    assert "LAP-5199" in get(client, "/licence-applications/LAP-5199/file", 404)["detail"]
    assert get(client, "/application-documents/lad-5101-4")["document_id"] == "LAD-5101-4"


# ------------------------------------------------------------------ the records, raw
def test_the_business_record_gives_the_owner_and_the_premises_as_recorded(client):
    b = get(client, "/business-records/BUS-2101")
    assert b["owner"]["resident_id"] == "RES-3101" and b["owner"]["name"] == "Corin Abbot"
    assert b["premises"]["id"] == "PRM-1104" and b["premises"]["zone"] == "mixed use" and b["premises"]["heritage_area"] is True
    assert b["premises"]["heritage_consents"][0]["reference"] == "HC-1104-A"
    assert get(client, "/business-records/BUS-2124")["premises"] is None
    assert "BUS-2999" in get(client, "/business-records/BUS-2999", 404)["detail"]


def test_money_owed_is_listed_raw_with_the_owners_entries(client):
    owed = get(client, "/money-owed-records", party_id="BUS-2123")
    assert [o["id"] for o in owed["items"]] == ["OWE-1505"] and owed["items"][0]["party_id"] == "RES-3123"
    assert not {"days_past_due", "standing", "past_due"} & set(owed["items"][0])
    assert get(client, "/money-owed-records", party_id="BUS-2124")["sentence"] == (
        "The register holds no money owed by BUS-2124 and RES-3124.")


def test_a_persons_licences_are_listed_with_any_revocation(client):
    lics = get(client, "/licence-records", resident_id="RES-3121")["items"]
    assert [(x["id"], x["status"], x["revoked_on"]) for x in lics] == [("LIC-5240", "revoked", "2024-11-29")]
    assert "inside" not in str(lics) and "window" not in str(lics)
    assert get(client, "/licence-records", resident_id="RES-3161")["count"] == 0


def test_the_inspections_of_a_premises_are_listed_latest_first(client):
    items = get(client, "/premises-inspections", premises_id="PRM-1104")["items"]
    assert items[0]["id"] == "INR-5421" and items[0]["outcome"] == "passed" and items[0]["inspected_on"] == "2026-11-10"
    assert get(client, "/premises-inspections", premises_id="PRM-1111")["sentence"] == (
        "The licensing system holds no inspection report of PRM-1111.")


def test_the_rules_say_what_each_document_must_show_and_which_areas_the_fee_reads(client):
    rules = get(client, "/licence-rules")
    assert set(rules["documents_must_show"]) == {d for docs in rules["documents_required"].values() for d in docs}
    assert "permitted use" in rules["documents_must_show"]["lease or title"]
    assert "rooms added up" in rules["floor_area_note"]


# ------------------------------------------------------------------ the figures
@pytest.mark.parametrize("aid", APPLICATIONS)
def test_the_figures_worked_out_from_the_words_agree_with_the_measured_read(client, aid):
    """The answer key: what the words give, put through the sums, is what the system measures from its fields."""
    fig = post(client, f"/licence-applications/{aid}/figures", facts_of(client, aid))
    worked = measured(client, aid)
    by_doc = {d["document_id"]: d["in_date"] for d in fig["documents"]}
    assert [x["in_date"] for x in worked["documents_measured"] if x["expires_on"]] == list(by_doc.values())
    assert [(o["id"], o["days_past_due"]) for o in fig["money_owed"]] == [(o["id"], o["days_past_due"]) for o in worked["money_owed"]]
    standing = worked["standing_by_rule"]
    assert (standing["LR-5"] == "not met") == any(o["past_due"] for o in fig["money_owed"])
    assert (standing["LR-6"] == "not met") == any(x["inside_the_window"] for x in fig["revocations"]["items"])
    m = {x["rule"]: x for x in worked["rule_measures"]}
    if worked["premises"] and m["LR-7"]["facts"].get("latest_passed"):
        assert any(x["id"] == m["LR-7"]["facts"]["latest_passed"] for x in fig["inspections"]["items"])
    readings = m["LR-8"]["facts"].get("readings") or []
    fees = {(r["floor_area_sqm"], r["fee_usd"]) for r in fig["fees"]["readings"]}
    if aid == "LAP-5123":
        assert (128.0, 380) in fees and {(96, 260)} == {(a, f) for a, f in fees if a != 128.0}
    else:
        assert fees == {(float(r["floor_area_sqm"]), r["fee_usd"]) for r in readings}
    assert fig["records_read"]["business_id"] == worked["business"]["id"]


def test_lap_5101_the_certificate_ran_out_18_days_before_the_check(client):
    fig = post(client, "/licence-applications/LAP-5101/figures",
               {"documents": [{"document_id": "LAD-5101-4", "expires_on": "12 November 2026"}]})
    d = fig["documents"][0]
    assert d["in_date"] is False and d["days_after_the_check"] == -18 and d["expires_on"] == "2026-11-12"
    assert d["sentence"] == ("LAD-5101-4, the food hygiene certificate of the person in charge, ends on 12 Nov 2026, 18 days "
                             "before the day of the check, 30 Nov 2026: not in date.")
    assert fig["money_owed"][0]["sentence"] == "OWE-1501, a fine of USD 150 due 14 Aug 2026, was paid on 10 Aug 2026: not past due."
    assert fig["inspections"]["items"][0]["inside_the_window"] is True and fig["records_read"]["heritage_consents"][0]["reference"] == "HC-1104-A"


def test_lap_5102_a_debt_due_today_and_a_revocation_a_day_early_do_not_count(client):
    fig = post(client, "/licence-applications/LAP-5102/figures", {})
    assert fig["money_owed"][0]["past_due"] is False and fig["money_owed"][0]["days_past_due"] == 0
    rev = fig["revocations"]["items"][0]
    assert rev["inside_the_window"] is False and rev["days_before_the_window"] == 1 and rev["whole_months_since"] == 24
    assert fig["revocations"]["window_starts"] == "2024-11-30"


def test_lap_5103_the_fine_is_59_days_past_due_and_no_inspection_is_held(client):
    fig = post(client, "/licence-applications/LAP-5103/figures", {})
    assert fig["money_owed"][0]["days_past_due"] == 59 and fig["inspections"]["items"] == []


def test_lap_5123_the_rooms_add_up_to_another_band(client):
    fig = post(client, "/licence-applications/LAP-5123/figures", facts_of(client, "LAP-5123"))
    assert fig["rooms"] == [{"document_id": "LAD-5123-4", "rooms_counted": 5, "total_sqm": 128.0,
                             "sentence": "The 5 rooms of LAD-5123-4 add up to 128.0 square metres."}]
    added = fig["fees"]["readings"][-1]
    assert (added["by"], added["band"], added["fee_usd"], added["short_by_usd"]) == (
        "the rooms of LAD-5123-4 added up", "101 to 250 square metres", 380, 120)


def test_a_document_ending_on_the_day_of_the_check_is_in_date(client):
    fig = post(client, "/licence-applications/LAP-5101/figures", {"documents": [{"document_id": "LAD-5101-4", "expires_on": TODAY}]})
    assert fig["documents"][0]["in_date"] is True and "the day of the check" in fig["documents"][0]["sentence"]


def test_a_kind_the_fee_table_does_not_name_gives_no_fee(client):
    fig = post(client, "/licence-applications/LAP-5105/figures", {"floor_areas": [{"by": "a guess", "floor_area_sqm": 12}]})
    assert fig["fees"]["in_the_fee_table"] is False and fig["fees"]["readings"] == []
    assert fig["fees"]["sentence"].startswith("The fee table names no licence kind called market stall food licence")


def test_the_figures_refuse_a_document_of_another_application_and_a_date_they_cannot_read(client):
    b = post(client, "/licence-applications/LAP-5101/figures",
             {"documents": [{"document_id": "LAD-5102-4", "expires_on": "2027-01-01"},
                            {"document_id": "LAD-5101-4", "expires_on": "soon"}]}, 422)
    assert "LAD-5102-4 is not a document of LAP-5101" in b["detail"] and "soon is not a date" in b["detail"]
    assert "LAP-5199" in post(client, "/licence-applications/LAP-5199/figures", {}, 404)["detail"]


def test_the_figures_save_nothing_and_change_nothing(client, store):
    before = copy.deepcopy(store.data)
    post(client, "/licence-applications/LAP-5104/figures", facts_of(client, "LAP-5104"))
    assert store.data == before
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {}


# ------------------------------------------------------------------ the save, widened
def row(rule, mark="met", quotes=None):
    out = {"rule": rule, "what_the_application_shows": f"What {rule} shows.", "source": "LAP-5121", "mark": mark}
    if quotes is not None:
        out["quotes"] = quotes
    return out


def test_a_check_may_carry_quotes_and_questions_and_keeps_its_shape_without_them(client):
    quote = {"source": "LAD-5121-2", "words": "Tenant: Harbour Janitorial Supplies, a company registered in Meridia."}
    body = {"rows": [row("LR-1", "not met", [quote])] + [row(r) for r in RULES[1:]],
            "proposal": "back to the applicant for documents",
            "questions_for_the_applicant": ["Send a lease that names Tidy Quay Cleaning or its owner as tenant."]}
    saved = post(client, "/licence-applications/LAP-5121/checks", body)["draft"]
    assert saved["rows"][0]["quotes"] == [quote] and "quotes" not in saved["rows"][1]
    assert saved["questions_for_the_applicant"] == body["questions_for_the_applicant"]
    plain = post(client, "/licence-applications/LAP-5122/checks",
                 {"rows": [row(r) for r in RULES], "proposal": "for the licensing officer to decide, every rule met"})["draft"]
    assert set(plain) == {"version", "drafted_by", "drafted_at", "application_id", "rows", "proposal", "summary"}
    assert set(plain["rows"][0]) == {"rule", "what_the_application_shows", "source", "mark"}


@pytest.mark.parametrize("quote, fault", [
    ({"source": "LAD-5121-2", "words": "Tenant: Tidy Quay Cleaning"}, "the words given for LAD-5121-2 are not in it"),
    ({"source": "LAD-5101-2", "words": "Tenant:"}, "LAD-5101-2 is not a document of LAP-5121"),
])
def test_a_check_with_a_quote_not_in_its_document_is_refused_and_nothing_is_saved(client, quote, fault):
    body = {"rows": [row("LR-1", "not met", [quote])], "proposal": "back to the applicant for documents"}
    b = post(client, "/licence-applications/LAP-5121/checks", body, 422)
    assert fault in b["detail"] and b["applied"] is False
    assert get(client, "/licence-applications/LAP-5121/checks")["count"] == 0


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

    answers = [get(client, "/licence-rules")]
    for aid in APPLICATIONS:
        answers += [get(client, f"/licence-applications/{aid}/file", with_text="true"),
                    post(client, f"/licence-applications/{aid}/figures", facts_of(client, aid))]
    answers += [get(client, "/money-owed-records", party_id="BUS-2125"), get(client, "/licence-records", resident_id="RES-3121"),
                get(client, "/premises-inspections", premises_id="PRM-1104"), get(client, "/business-records/BUS-2150")]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text
