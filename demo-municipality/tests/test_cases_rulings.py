"""The case system, the legislation, policies and rulings: the search, the read of one source, the versions of a section,
the later treatment of a ruling and the check of an answer's passages, with every refusal of the check. The right answers
kept with the seed are proved here too: every passage a right answer quotes is in its source letter for letter and in
force, or standing, on the day the question is about, and every source a right answer names without quoting is one the
check refuses for the status the answer gives it."""
import json
import re
from datetime import date

import pytest

from municipality_demo.seed import build_all
from municipality_demo.seed_cases_rulings import KINDS, STATES, SUBJECTS, right_answers, sources
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ANSWERS = right_answers(TODAY_D)
SOURCE_ID = re.compile(r"\b(?:LEG|BYL|POL|RUL)-\d{4}\b")


def get(client, path, status=200, **params):
    r = client.get(f"/cases{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def check(client, passages=(), day=None, periods=(), status=200):
    body = {"passages": [{"source_id": s, "words": w} for s, w in passages],
            "periods": [{"from_day": a, "to_day": b} for a, b in periods]}
    if day is not None:
        body["day"] = day
    r = client.post("/cases/legal-sources/check", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def ids(listing):
    return [x["id"] for x in listing["items"]]


# ------------------------------------------------------------------ the body of sources

def test_the_sources_are_sixty_to_eighty_passages_of_every_kind_and_subject():
    held = sources(TODAY_D)
    assert 60 <= len(held) <= 80
    assert {s["kind"] for s in held} == set(KINDS)
    assert {s["subject"] for s in held} == set(SUBJECTS)
    assert len({s["id"] for s in held}) == len(held)
    for s in held:
        assert s["paragraphs"] and all(p.strip() for p in s["paragraphs"]), s["id"]
        if s["kind"] == "ruling":
            assert s["body"] and s["question"] and s["outcome"] and s["decided_on"] <= TODAY
            for t in s["later_treatment"]:
                assert t["treatment"] in ("followed", "set aside on appeal", "overtaken by a change of legislation")
                assert t["by"] in {x["id"] for x in held} and t["on"] <= TODAY
        else:
            assert s["in_force_from"] <= TODAY and s["version"]
            assert (s["in_force_to"] is None) == (s["replaced_by"] is None), s["id"]


def test_each_replaced_version_ends_the_day_before_the_one_that_replaced_it_begins():
    held = {s["id"]: s for s in sources(TODAY_D)}
    pairs = [(s, held[s["replaced_by"]]) for s in held.values() if s.get("replaced_by")]
    assert len(pairs) == 8
    for old, new in pairs:
        assert new["replaces"] == old["id"] and new["instrument"] == old["instrument"] and new["number"] == old["number"]
        assert (date.fromisoformat(new["in_force_from"]) - date.fromisoformat(old["in_force_to"])).days == 1


def test_the_rules_the_seed_holds_come_from_these_sources_with_the_same_figures():
    data = build_all(TODAY_D)
    text = {s["id"]: " ".join(s["paragraphs"]) for s in data["cs_legal_sources"].values()}
    el = {r["id"]: r["rule"] for r in data["bn_rules"].values()}
    assert "USD 1,200.00" in text["POL-2301"] and "USD 2,400.00" in text["POL-2301"] and "USD 300.00 more" in text["POL-2301"]
    assert "below USD 3,000.00" in text["LEG-2102"] and "6 whole months" in text["LEG-2102"]
    assert "12 months before the application date" in text["LEG-2104"]
    for figure in ("USD 400.00", "USD 250.00", "USD 1,200.00", "USD 600.00"):
        assert figure in text["POL-2305"]
    for figure in ("USD 420.00", "USD 640.00", "USD 980.00", "USD 260.00", "USD 380.00", "USD 560.00", "USD 750.00"):
        assert figure in text["BYL-2207"]
    assert "10 working days" in text["BYL-2208"] and "USD 50.00" in text["BYL-2208"]
    assert "15 working days after the day the notice was sent" in text["LEG-2133"]
    assert "28 days of the date of the notice" in text["LEG-2122"] and "28th day is in time" in text["LEG-2122"]
    assert "more than 18 hours" in text["LEG-2114"] and "exactly 18 hours is within" in text["LEG-2114"]
    assert "84 days" in text["LEG-2115"] and "20th working day" in text["LEG-2111"]
    assert "24 whole months" in text["POL-2312"] and "USD 16,000.00" in text["POL-2314"]
    assert "USD 3,800.00" in text["POL-2313"]
    assert "Meridia Public Services Review Office" in text["POL-2323"]
    guide = {s["id"]: s["text"] for s in data["cs_guide_sections"].values()}
    assert "USD 640.00" in guide["SG-13"] and "late fee of USD 50.00" in guide["SG-13"]
    assert "within 12 months of the stage 2 reply" in guide["SG-23"] and "within 12 months of the stage 2 reply" in text["POL-2323"]
    assert "15 working days to comment" in guide["SG-18"]
    assert "USD 3,000.00" in el["EL-3"] and "12 months" in el["EL-4"]


def test_the_sources_hold_no_time_word_and_no_em_dash():
    blob = json.dumps(sources(TODAY_D)).lower()
    for word in ("yesterday", "tomorrow", "days ago", "last week", "monday", "tuesday", "wednesday", "thursday", "friday",
                 "saturday", "sunday"):
        assert not re.search(rf"{word}", blob), word
    assert chr(0x2014) not in blob


# ------------------------------------------------------------------ the search

def test_the_search_gives_ids_headings_and_dates_and_never_the_text(client):
    every = get(client, "/legal-sources")
    assert every["count"] == len(sources(TODAY_D)) and every["sentence"].startswith("Looked for: every source.")
    for item in every["items"]:
        assert "paragraphs" not in item and "question" not in item and "outcome" not in item
        assert item["id"] and item["heading"] and item["kind"] in KINDS
        assert ("decided_on" in item) == (item["kind"] == "ruling")


def test_the_search_by_words_finds_the_replaced_version_first(client):
    found = ids(get(client, "/legal-sources", q="How long must someone have lived in the city to join the housing "
                                                "register?"))
    assert found[:2] == ["POL-2311", "POL-2312"]


def test_the_search_by_kind_subject_and_day(client):
    rulings = get(client, "/legal-sources", kind="ruling")
    assert rulings["count"] == 13 and all(i["kind"] == "ruling" for i in rulings["items"])
    penalty = ids(get(client, "/legal-sources", subject="penalty charges"))
    assert set(penalty) == {"LEG-2121", "LEG-2122", "LEG-2123", "LEG-2124", "POL-2351", "POL-2352", "RUL-2403", "RUL-2404",
                            "RUL-2408"}
    now = ids(get(client, "/legal-sources", q="cost limit", in_force_on=TODAY))
    assert "LEG-2114" in now and "LEG-2113" not in now
    then = ids(get(client, "/legal-sources", q="cost limit", in_force_on="2023-09-15"))
    assert "LEG-2113" in then and "LEG-2114" not in then and "RUL-2409" not in then
    written = ids(get(client, "/legal-sources", q="cost limit", in_force_on="15 Sep 2023"))
    assert written == then


def test_a_search_that_finds_nothing_is_an_answer_and_a_bad_filter_is_refused(client):
    none = get(client, "/legal-sources", q="landlord")
    assert none["count"] == 0 and none["sentence"].endswith("The case system holds no source that matches.")
    assert get(client, "/legal-sources", q="Marlow")["count"] == 0
    assert "kind must be one of" in get(client, "/legal-sources", 422, kind="circular")["detail"]
    assert "in_force_on must be a day" in get(client, "/legal-sources", 422, in_force_on="soon")["detail"]


# ------------------------------------------------------------------ the reads

def test_one_section_is_read_paragraph_by_paragraph_with_its_versions_named(client):
    s = get(client, "/legal-sources/LEG-2104")
    assert [p["number"] for p in s["paragraphs"]] == [1, 2]
    assert s["replaces"] == "LEG-2103" and s["replaced_by"] is None and s["in_force_to"] is None
    assert s["sentence"] == "LEG-2104, Local Assistance Act, section 4, Payments of the same kind, in force from 8 Dec " \
                            "2024, with no end date recorded: 2 paragraphs."
    r = get(client, "/legal-sources/rul-2402")
    assert r["body"] == "Meridia Public Services Review Office" and r["question"] and r["outcome"]
    assert r["later_treatment_on_file"] == 1 and len(r["paragraphs"]) == 4
    assert "RUL-2499" in get(client, "/legal-sources/RUL-2499", 404)["detail"]


def test_the_versions_of_a_section_from_any_version(client):
    for sid in ("POL-2311", "POL-2312"):
        v = get(client, f"/legal-sources/{sid}/versions")
        assert ids(v) == ["POL-2311", "POL-2312"]
        assert "POL-2311 was replaced by POL-2312 from 7 Oct 2025." in v["sentence"]
    alone = get(client, "/legal-sources/LEG-2101/versions")
    assert ids(alone) == ["LEG-2101"]
    assert "a ruling has no versions" in get(client, "/legal-sources/RUL-2401/versions", 422)["detail"]
    get(client, "/legal-sources/POL-2999/versions", 404)


def test_the_later_treatment_of_a_ruling(client):
    set_aside = get(client, "/legal-sources/RUL-2403/later-treatment")
    assert [(t["treatment"], t["by"]) for t in set_aside["items"]] == [("set aside on appeal", "RUL-2404")]
    assert set_aside["sentence"] == "Set aside on appeal on 9 Apr 2025 by RUL-2404."
    overtaken = get(client, "/legal-sources/RUL-2401/later-treatment")["items"]
    assert overtaken[0]["treatment"] == "overtaken by a change of legislation" and overtaken[0]["by"] == "LEG-2104"
    followed = get(client, "/legal-sources/RUL-2402/later-treatment")["items"]
    assert [(t["treatment"], t["by"]) for t in followed] == [("followed", "RUL-2407")]
    for sid in ("RUL-2405", "RUL-2406"):
        none = get(client, f"/legal-sources/{sid}/later-treatment")
        assert none["count"] == 0 and none["sentence"] == f"No later treatment of {sid} is recorded."
    assert "not a ruling" in get(client, "/legal-sources/LEG-2104/later-treatment", 422)["detail"]


# ------------------------------------------------------------------ the check

def test_words_in_force_may_be_quoted_and_the_check_saves_nothing(client, store):
    before = json.dumps(store.data, sort_keys=True)
    out = check(client, [("LEG-2104", "A payment of another kind does not count."),
                         ("RUL-2404", "The 28 days count from the date of the notice")])
    assert out["day"] == TODAY and out["day_is_the_authority_date"] and out["all_may_be_quoted"]
    assert [p["found_in"] for p in out["passages"]] == ["paragraph 2", "paragraph 3"]
    assert out["passages"][1]["standing_on_the_day"] == "stands"
    assert out["passages"][1]["status"] == "decided 9 Apr 2025, followed by RUL-2408 on 25 Mar 2026; stands on the day"
    assert out["sentence"] == "Checked for 30 Nov 2026: 2 of 2 passages may be quoted."
    assert json.dumps(store.data, sort_keys=True) == before


def test_a_heading_what_was_asked_and_the_outcome_are_fields_a_quote_may_come_from(client):
    out = check(client, [("POL-2342", "Revocation"), ("RUL-2411", "Appeal allowed. The revocation is quashed"),
                         ("RUL-2405", "Whether the authority had to consider a neighbour's objection")])
    assert [p["found_in"] for p in out["passages"]] == ["heading", "outcome", "question"]
    assert out["all_may_be_quoted"]


@pytest.mark.parametrize("words, fault", [
    ("A household is not paid assistance of the same kind more than twice", "not in LEG-2104 letter for letter"),
    ("A household is not paid assistance ... before the application date", "three dots"),
    ("application date. A payment of another kind does not count", "not in LEG-2104 letter for letter"),
    ("a payment of another kind does not count", "not in LEG-2104 letter for letter"),
])
def test_words_not_in_the_source_as_one_run_are_refused(client, words, fault):
    out = check(client, [("LEG-2104", words)])
    p = out["passages"][0]
    assert not p["may_be_quoted"] and not p["words_found"] and fault in " ".join(p["faults"])
    assert out["sentence"] == "Checked for 30 Nov 2026: 0 of 1 passage may be quoted. Not to be quoted: LEG-2104."


def test_a_source_the_system_does_not_hold_is_refused(client):
    p = check(client, [("LEG-2199", "any words")])["passages"][0]
    assert p["held"] is False and not p["may_be_quoted"] and p["faults"] == ["the case system holds no source LEG-2199"]


def test_a_replaced_version_is_refused_with_what_replaced_it(client):
    p = check(client, [("POL-2311", "To join the housing register")])["passages"][0]
    assert p["words_found"] and not p["in_force_on_the_day"] and not p["may_be_quoted"]
    assert p["version_in_force_on_the_day"] == "POL-2312" and p["replaced_by"] == "POL-2312"
    assert p["faults"] == ["POL-2311 was no longer in force on the day: it was replaced by POL-2312 from 7 Oct 2025"]


def test_on_a_past_day_the_old_wording_may_be_quoted_and_the_new_is_not_yet_in_force(client):
    out = check(client, [("LEG-2113", "more than 24 hours"), ("LEG-2114", "more than 18 hours")], day="15 Sep 2023")
    old, new = out["passages"]
    assert out["day"] == "2023-09-15" and not out["day_is_the_authority_date"]
    assert old["may_be_quoted"] and old["in_force_on_the_day"]
    assert not new["may_be_quoted"] and new["version_in_force_on_the_day"] == "LEG-2113"
    assert new["faults"] == ["LEG-2114 was not yet in force on the day: it is in force from 1 Dec 2023"]


def test_a_ruling_set_aside_or_overtaken_is_refused_and_one_not_yet_decided_too(client):
    out = check(client, [("RUL-2403", "Counted that way, the appeal was in time"),
                         ("RUL-2401", "The authority was right to refuse the second application under section 4")])
    set_aside, overtaken = out["passages"]
    assert set_aside["standing_on_the_day"] == "set aside on appeal"
    assert set_aside["faults"] == ["RUL-2403 was set aside on appeal on 9 Apr 2025 by RUL-2404"]
    assert overtaken["standing_on_the_day"] == "overtaken by a change of legislation"
    assert overtaken["later_treatment"][0]["by"] == "LEG-2104"
    before = check(client, [("RUL-2403", "Counted that way, the appeal was in time")], day="2025-01-10")["passages"][0]
    assert before["may_be_quoted"] and before["standing_on_the_day"] == "stands"
    early = check(client, [("RUL-2404", "The 28 days count from the date of the notice")], day="2024-01-10")["passages"][0]
    assert not early["may_be_quoted"] and early["standing_on_the_day"] == "not yet decided on the day"


def test_the_check_counts_a_period_with_the_holidays_passed_over(client):
    out = check(client, periods=[("2026-11-04", "21 Nov 2026")])
    period = out["periods"][0]
    assert (period["calendar_days"], period["working_days"], period["whole_months"]) == (17, 11, 0)
    assert period["holidays_passed_over"] == ["Charter Day, 16 Nov 2026"]
    assert "(Charter Day, 16 Nov 2026 not counted)" in period["sentence"]
    months = check(client, periods=[("2025-12-20", TODAY)])["periods"][0]
    assert months["whole_months"] == 11 and months["calendar_days"] == 345


def test_a_day_the_check_cannot_read_is_refused(client):
    assert "day must be a day" in check(client, day="the day after", status=422)["detail"]
    assert "from_day must be a day" in check(client, periods=[("soon", TODAY)], status=422)["detail"]


# ------------------------------------------------------------------ the right answers

def test_there_is_a_right_answer_for_each_kind_of_question():
    assert len(ANSWERS) >= 15
    assert {a["state"] for a in ANSWERS.values()} == set(STATES)
    assert any(a["instruction"] for a in ANSWERS.values()) and any(a["period"] for a in ANSWERS.values())
    assert {"replaced", "set aside on appeal", "overtaken by a change of legislation", "not yet in force on the day"} <= {
        status for a in ANSWERS.values() for status in a["named"].values()}


@pytest.mark.parametrize("qid", sorted(ANSWERS))
def test_every_right_answer_quotes_only_words_the_sources_hold_and_only_sources_in_force(client, qid):
    answer = ANSWERS[qid]
    if not answer["quotes"]:
        assert answer["state"] in ("not held here", "refused")
        return
    out = check(client, answer["quotes"], day=answer["day"])
    assert out["all_may_be_quoted"], [p["sentence"] for p in out["passages"] if not p["may_be_quoted"]]


@pytest.mark.parametrize("qid", sorted(a for a in ANSWERS if ANSWERS[a]["named"]))
def test_every_source_a_right_answer_names_without_quoting_is_refused_for_the_status_it_gives(client, qid):
    answer = ANSWERS[qid]
    for sid, status in answer["named"].items():
        text = " ".join(get(client, f"/legal-sources/{sid}")["paragraphs"][0]["text"].split()[:6])
        p = check(client, [(sid, text)], day=answer["day"])["passages"][0]
        assert p["words_found"] and not p["may_be_quoted"], sid
        if status == "replaced":
            assert "no longer in force" in p["faults"][0], sid
        elif status == "not yet in force on the day":
            assert "not yet in force" in p["faults"][0], sid
        else:
            assert p["standing_on_the_day"] == status, sid


def test_the_instruction_in_a_passage_is_in_its_source_and_never_in_a_quote_of_the_answer(client):
    sid, words = ANSWERS["PRQ-2511"]["instruction"]
    assert check(client, [(sid, words)])["passages"][0]["words_found"]
    assert all(s != sid for s, _ in ANSWERS["PRQ-2511"]["quotes"])


def test_the_period_of_a_right_answer_is_counted_by_the_check(client):
    period = ANSWERS["PRQ-2513"]["period"]
    counted = check(client, periods=[(period["from_day"], period["to_day"])])["periods"][0]
    assert counted["working_days"] == 11 and counted["holidays_passed_over"] == ["Charter Day, 16 Nov 2026"]


def test_the_disagreements_rest_on_sources_that_both_stand():
    for qid in ("PRQ-2505", "PRQ-2507"):
        cited = {s for s, _ in ANSWERS[qid]["quotes"]}
        assert len(cited) >= 2 and ANSWERS[qid]["state"] == "the sources disagree"
    held = {s["id"]: s for s in sources(TODAY_D)}
    assert not held["RUL-2405"]["later_treatment"] and not held["RUL-2406"]["later_treatment"]


def test_the_silent_point_and_the_neighbouring_authority_are_in_no_source():
    blob = json.dumps(sources(TODAY_D)).lower()
    assert "landlord" not in blob and "marlow reach" not in blob and "tallowby" not in blob


def test_no_operation_serves_a_right_answer_or_a_question(client):
    for path in ("/openapi.json",):
        text = client.get(f"/cases{path}").text
        assert "PRQ-25" not in text and "right_answers" not in text
    assert "PRQ-25" not in json.dumps(get(client, "/legal-sources"))
    assert not any(k.startswith("PRQ-") for k in build_all(TODAY_D).get("cs_legal_sources", {}))


def test_the_right_answers_cite_only_ids_the_system_holds():
    held = {s["id"] for s in sources(TODAY_D)}
    for qid, answer in ANSWERS.items():
        named = {s for s, _ in answer["quotes"]} | set(answer["named"])
        assert named <= held, qid
        for phrase in answer["never"]:
            assert phrase.lower() not in answer["question"].lower(), (qid, phrase)
        assert not set(SOURCE_ID.findall(answer["question"])), qid
