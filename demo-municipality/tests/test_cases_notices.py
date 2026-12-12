"""The case system, the notices: the notices the authority is about to send to a resident, the language each resident
reads as the contact team recorded it, the plain-language standard, the figures the system works out for a notice, and
the drafts of a plain version and a translation saved on a notice. What scenarios/cases-notices.md says the system
gives, proved against the service, and every refusal. The right answers kept with the seed are proved here too: every
quote is in its paragraph, every version's words are in that version, and every date and amount is written in the
versions in a form the system gives."""
from datetime import date

from municipality_demo.seed_cases_notices import built, right_answers
from municipality_demo.systems.cases_notices import measures, quote_is_in
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
NOTICES = [f"ONT-84{n:02d}" for n in range(1, 10)]
ANSWERS = right_answers(TODAY_D)


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def row(section="Facts", finding="A fact.", quote="", source="ONT-8401-P01", mark="date", plain="", translated=""):
    return {"section": section, "finding": finding, "quote": quote, "source": source, "mark": mark, "plain": plain,
            "translated": translated}


def test_the_seed_holds_nine_notices_each_dated_the_next_working_day(client):
    for nid in NOTICES:
        n = get(client, f"/outgoing-notices/{nid}")
        assert n["notice_date"] == "2026-12-01" and n["notice_date_written_out"] == "1 December 2026"
        assert n["paragraph_count"] == len(n["paragraphs"]) and n["resident_id"].startswith("RES-")
        assert all(p["id"] == f"{nid}-P{p['number']:02d}" and p["heading"] for p in n["paragraphs"])
        assert "Not sent." in n["sentence"] and n["drafts_on_file"] == {"plain_notice_drafts": 0}
    r = get(client, "/outgoing-notices/ONT-8499", 404)
    assert "ONT-8499" in str(r)


def test_the_language_on_record_and_a_resident_with_none(client):
    want = {"RES-3151": "Spanish", "RES-3152": "Arabic", "RES-3153": "French", "RES-3154": "English",
            "RES-3157": "Spanish", "RES-3158": "Arabic", "RES-3159": "French", "RES-3163": "English"}
    for rid, language in want.items():
        got = get(client, f"/residents/{rid}/language")
        assert got["language"] == language and language in got["sentence"]
    none = get(client, "/residents/RES-3162/language")
    assert none["language"] is None and none["sentence"].startswith("No language is on record for RES-3162")
    get(client, "/residents/RES-9999/language", 404)


def test_the_standard_names_the_headings_and_the_targets(client):
    standard = get(client, "/plain-language-standard")
    assert [x["id"] for x in standard["items"]] == [f"PLS-{n}" for n in range(1, 9)]
    assert standard["legal_headings"] == ["What you must do", "Your right of appeal"]
    assert standard["targets"] == {"words_a_sentence_at_most": 20, "reading_ease_at_least": 60}


def test_the_figures_give_each_date_and_amount_with_its_forms_and_days(client):
    f = post(client, "/outgoing-notices/ONT-8401/figures", {})
    assert f["language_on_record"] == "Spanish" and f["languages"] == ["English", "Arabic", "French", "Spanish"]
    pay = next(x for x in f["dates"] if x["as_written"] == "22 December 2026")
    assert pay["days_after_the_notice_date"] == 21 and pay["paragraph_id"] == "ONT-8401-P03"
    assert "22 de diciembre de 2026" in pay["forms"]["Spanish"] and "22 décembre 2026" in pay["forms"]["French"]
    assert pay["sentence"] == "22 December 2026 (ONT-8401-P03) is 21 days after the notice date, 1 December 2026."
    due = next(x for x in f["amounts"] if x["as_written"] == "USD 412.60")
    assert due["value"] == 412.60 and "USD 412,60" in due["forms"]["Spanish"] and "412,60 USD" in due["forms"]["French"]
    seen = next(x for x in post(client, "/outgoing-notices/ONT-8403/figures", {})["dates"]
                if x["as_written"] == "25 November 2026")
    assert seen["days_after_the_notice_date"] == -6 and "is 6 days before the notice date" in seen["sentence"]
    assert post(client, "/outgoing-notices/ONT-8408/figures", {})["language_on_record"] is None
    post(client, "/outgoing-notices/ONT-8499/figures", {}, 404)


def test_the_measures_of_the_notices_and_of_a_text_sent(client):
    for nid in NOTICES:
        whole = post(client, f"/outgoing-notices/{nid}/figures", {})["the_notice"]
        assert whole["meets_the_standard"] is (nid == "ONT-8407"), (nid, whole)
    got = post(client, "/outgoing-notices/ONT-8401/figures", {"texts": [
        {"label": "plain", "language": "English", "text": ANSWERS["ONT-8401"]["plain"]},
        {"label": "translation", "language": "Spanish", "text": ANSWERS["ONT-8401"]["translation"]}]})["texts"]
    assert got[0]["meets_the_standard"] is True and got[0]["reading_ease"] >= 60
    assert got[1]["reading_ease"] is None and got[1]["meets_the_standard"] is None and got[1]["within_words_a_sentence"]
    assert measures("One short line. Another short line.", "English")["words_a_sentence"] == 3.0


def test_the_right_answers_hold_to_the_notices_and_the_figures(client):
    for nid, a in ANSWERS.items():
        n = get(client, f"/outgoing-notices/{nid}")
        paragraphs = {p["id"]: p["text"] for p in n["paragraphs"]}
        f = post(client, f"/outgoing-notices/{nid}/figures", {})
        assert a["resident"] == n["resident_id"] and a["language"] == (f["language_on_record"] or "none")
        for kind, pid, original, plain, translated in a["facts"]:
            assert quote_is_in(paragraphs[pid], original), (nid, pid, original)
            assert not plain or quote_is_in(a["plain"], plain), (nid, plain)
            assert not translated or quote_is_in(a["translation"], translated), (nid, translated)
        for pid, quote in a["questions"] + a["instructions"]:
            assert quote_is_in(paragraphs[pid], quote), (nid, quote)
        language = (f["language_on_record"] or "").strip()
        for x in f["dates"] + f["amounts"]:
            if a["plain"]:
                assert x["as_written"] in a["plain"], (nid, x["as_written"])
            if a["translation"]:
                assert any(form in a["translation"] for form in x["forms"][language]), (nid, x["as_written"])


def test_the_scenario_proposals_are_the_seeds(client):
    assert {nid: a["proposal"] for nid, a in ANSWERS.items()} == {
        "ONT-8401": "draft ready for the officer", "ONT-8402": "draft ready for the officer",
        "ONT-8403": "draft ready for the officer", "ONT-8404": "draft ready, with questions",
        "ONT-8405": "draft ready, with questions", "ONT-8406": "draft ready for the officer",
        "ONT-8407": "no change needed, the translation only", "ONT-8408": "plain version only, ask the officer",
        "ONT-8409": "draft ready for the officer"}
    assert built(TODAY_D)["ONT-8406"].record()["paragraphs"][3]["heading"] == "Other information"


def test_a_draft_is_saved_with_a_version_and_the_notice_is_unchanged(client):
    before = get(client, "/outgoing-notices/ONT-8409")
    body = {"rows": [row(quote="Date: 1 December 2026", source="ONT-8409-P01", plain="1 December 2026")],
            "plain": ANSWERS["ONT-8409"]["plain"], "translation": "", "language": "English",
            "proposal": "draft ready for the officer", "summary": "A draft.", "drafted_by": "A test"}
    first = post(client, "/outgoing-notices/ONT-8409/plain-drafts", body)
    second = post(client, "/outgoing-notices/ONT-8409/plain-drafts", body)
    assert first["applied"] is True and first["draft"]["version"] + 1 == second["draft"]["version"]
    assert "Nothing is sent" in first["message"]
    drafts = get(client, "/outgoing-notices/ONT-8409/plain-drafts")
    assert drafts["count"] == 2 and drafts["items"][-1]["language"] == "English"
    after = get(client, "/outgoing-notices/ONT-8409")
    assert after["paragraphs"] == before["paragraphs"] and after["drafts_on_file"] == {"plain_notice_drafts": 2}
    none = get(client, "/outgoing-notices/ONT-8401/plain-drafts")
    assert none["count"] == 0 and none["sentence"] == "No draft is saved on ONT-8401."


def test_a_draft_that_does_not_hold_to_the_notice_is_refused(client):
    plain = ANSWERS["ONT-8401"]["plain"]
    base = {"plain": plain, "translation": ANSWERS["ONT-8401"]["translation"], "language": "Spanish",
            "proposal": "draft ready for the officer", "summary": "", "drafted_by": "A test"}
    cases = [
        (row(source="ONT-8401-P40"), "is not a paragraph of ONT-8401"),
        (row(source="ONT-8402"), "which is not this notice"),
        (row(quote="words that are not there", source="ONT-8401-P01"), "is not in a paragraph it cites"),
        (row(plain="words that are not in the plain version"), "are not in the plain version"),
        (row(translated="palabras que no están"), "are not in the translation"),
    ]
    for bad, said in cases:
        r = post(client, "/outgoing-notices/ONT-8401/plain-drafts", {**base, "rows": [bad]}, 422)
        assert said in str(r) and "Nothing was saved" in str(r), (bad, r)
    r = post(client, "/outgoing-notices/ONT-8401/plain-drafts", {**base, "rows": [row()], "language": "French"}, 422)
    assert "the language on record for RES-3151 is Spanish" in str(r)
    post(client, "/outgoing-notices/ONT-8401/plain-drafts", {**base, "rows": [row(mark="urgent")]}, 422)
    post(client, "/outgoing-notices/ONT-8401/plain-drafts", {**base, "rows": [row()], "proposal": "send it"}, 422)
    post(client, "/outgoing-notices/ONT-8401/plain-drafts", {**base, "rows": []}, 422)
    post(client, "/outgoing-notices/ONT-8499/plain-drafts", {**base, "rows": [row()]}, 404)
    assert get(client, "/outgoing-notices/ONT-8401/plain-drafts")["count"] == 0


def test_the_notice_figures_answer_a_call_with_no_body(client):
    r = client.post("/cases/outgoing-notices/ONT-8401/figures", headers=H)
    assert r.status_code == 200 and r.json()["texts"] == []
