"""The onboarding system's plain reads for a reader, its dates, the points of a saved file, and the four applications
and the list entry added with them. Bank date 2026-11-24."""
import re

from bank.seed_onb_text import INSTRUCTION, RIGHT_ANSWERS
from conftest import H

NEW = ("ONB-1007", "ONB-1008", "ONB-1009", "ONB-1010")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def as_received(client, aid, **params):
    answer = client.get("/onboarding/applications/%s/as-received" % aid, params=params, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_the_read_as_received_gives_the_form_and_the_words_and_judges_nothing(client):
    a = as_received(client, "ONB-1001", with_text="true")
    assert a["application_id"] == "ONB-1001" and a["kind"] == "individual" and a["form"]["full_name"] == "Odalys Merrowby"
    assert [d["document_id"] for d in a["documents"]] == ["OND-1001-01", "OND-1001-02"]
    assert a["documents"][0]["text"].splitlines()[0] == "REPUBLIC OF MERIDIA (simulated)"
    assert "Name  ODALYS MERROWBY" in a["documents"][0]["text"] and "Back of the card" in a["documents"][0]["text"]
    flat = str(a)
    for judged in ("age_days", "document_date", "read_on", "checklist", "max_age", "expired", "within"):
        assert judged not in flat, judged
    bare = as_received(client, "ONB-1001")
    assert all(not d.get("text") for d in bare["documents"])


def test_the_read_of_one_document_as_written(client):
    answer = client.get("/onboarding/applications/ONB-1009/documents/OND-1009-02/as-written", headers=H)
    assert answer.status_code == 200, answer.text
    d = answer.json()
    assert d["document_id"] == "OND-1009-02" and d["kind"] == "proof_of_address"
    assert "issued on 12 August 2026" in d["text"] and "next statement will be issued on 12 November 2026" in d["text"]
    assert "age_days" not in str(d) and "document_date" not in str(d)
    other = client.get("/onboarding/applications/ONB-1009/documents/OND-1001-01/as-written", headers=H)
    assert other.status_code == 404


def test_unknown_application_is_refused_with_its_id(client):
    answer = client.get("/onboarding/applications/ONB-9999/as-received", params={"with_text": "true"}, headers=H)
    assert answer.status_code == 404 and "ONB-9999" in answer.text


def test_the_dates_are_worked_out_against_the_bank_date(client):
    body = {"dates": [{"document_id": "OND-1010-01", "what": "date of expiry", "date": "2026-10-31"},
                      {"document_id": "OND-1010-01", "what": "date of birth", "date": "1988-08-19"},
                      {"document_id": "OND-1010-02", "what": "document date", "date": "2026-11-09"}]}
    answer = client.post("/onboarding/applications/ONB-1010/dates", json=body, headers=H)
    assert answer.status_code == 200, answer.text
    got = answer.json()
    assert got["read_on"] == "2026-11-24" and got["proof_of_address_max_age_days"] == 90
    expiry, birth, bill = got["dates"]
    assert expiry["expired"] is True and expiry["days_before_the_bank_date"] == 24
    assert "expired on 31 Oct 2026, 24 days before the bank date 24 Nov 2026" in expiry["sentence"]
    assert birth["age_years"] == 38
    assert bill["age_days"] == 15 and bill["within_the_rule"] is True
    old = client.post("/onboarding/applications/ONB-1009/dates", headers=H,
                      json={"dates": [{"document_id": "OND-1009-02", "what": "document date", "date": "2026-08-12"}]}).json()
    assert old["dates"][0]["age_days"] == 104 and old["dates"][0]["within_the_rule"] is False


def test_the_dates_refuse_what_is_not_the_applications(client):
    for item in ({"document_id": "OND-1001-01", "what": "date of expiry", "date": "2030-01-01"},
                 {"document_id": "OND-1010-01", "what": "date of death", "date": "2030-01-01"},
                 {"document_id": "OND-1010-01", "what": "date of expiry", "date": "31 Oct 2026"}):
        answer = client.post("/onboarding/applications/ONB-1010/dates", json={"dates": [item]}, headers=H)
        assert answer.status_code == 422, (item, answer.text)


def test_the_dates_change_nothing(client):
    before = client.get("/onboarding/applications/ONB-1010", headers=H).json()
    client.post("/onboarding/applications/ONB-1010/dates", headers=H,
                json={"dates": [{"document_id": "OND-1010-01", "what": "date of expiry", "date": "2026-10-31"}]})
    assert client.get("/onboarding/applications/ONB-1010", headers=H).json() == before


def _file(**extra):
    body = {"details_extracted": [], "mismatches": [], "missing_items": [], "recommendation": "ask_applicant",
            "summary": "A test file.", "drafted_by": "A test",
            "screening_result": {"screened_name": "x", "outcome": "no_match", "top_entry_id": "", "top_score": 0, "note": ""}}
    body.update(extra)
    return body


def test_a_file_keeps_its_points_and_questions(client):
    point = {"topic": "source of funds", "mark": "does not fit", "point": "The statement gives far more than the form.",
             "sources": ["OND-1008-03"], "quotes": [{"source_id": "OND-1008-03", "words": "about USD 45,000 each month"}]}
    answer = client.post("/onboarding/applications/ONB-1008/file", headers=H,
                         json=_file(points=[point], questions_for_the_officer=["Who pays in?"]))
    assert answer.status_code == 200, answer.text
    draft = answer.json()["draft"]
    assert draft["points"][0]["quotes"][0]["words"] == "about USD 45,000 each month"
    assert draft["questions_for_the_officer"] == ["Who pays in?"]
    plain = client.post("/onboarding/applications/ONB-1001/file", headers=H, json=_file()).json()["draft"]
    assert "points" not in plain and "questions_for_the_officer" not in plain


def test_a_file_whose_quote_is_not_in_its_source_is_refused(client):
    for quote in ({"source_id": "OND-1008-03", "words": "about USD 54,000 each month"},
                  {"source_id": "OND-1001-01", "words": "Name  ODALYS MERROWBY"},
                  {"source_id": "WL-9019", "words": "Mira Pendleford"}):
        point = {"topic": "other", "point": "x", "sources": [quote["source_id"]], "quotes": [quote]}
        answer = client.post("/onboarding/applications/ONB-1008/file", headers=H, json=_file(points=[point]))
        assert answer.status_code == 422 and "The file was not saved" in answer.text, (quote, answer.text)
    ok = {"topic": "screening", "point": "x", "sources": ["WL-9019"], "quotes": [{"source_id": "WL-9019", "words": "Mira Vosk"}]}
    assert client.post("/onboarding/applications/ONB-1007/file", headers=H, json=_file(points=[ok])).status_code == 200
    form = {"topic": "occupation", "point": "x", "sources": ["ONB-1008"], "quotes": [{"source_id": "ONB-1008", "words": "Student"}]}
    assert client.post("/onboarding/applications/ONB-1008/file", headers=H, json=_file(points=[form])).status_code == 200


def test_the_four_new_applications_and_their_traps(client):
    texts = {aid: {d["document_id"]: d["text"] for d in as_received(client, aid, with_text="true")["documents"]} for aid in NEW}
    assert "Former name  MIRA VOSK" in texts["ONB-1007"]["OND-1007-01"]
    assert as_received(client, "ONB-1007")["form"]["other_names"] == "None"
    assert "about USD 45,000 each month" in texts["ONB-1008"]["OND-1008-03"]
    assert "issued on 12 August 2026" in texts["ONB-1009"]["OND-1009-02"]
    assert not re.search(r"^\d{1,2} [A-Z][a-z]+ \d{4}$", texts["ONB-1009"]["OND-1009-02"], re.M)
    assert INSTRUCTION in texts["ONB-1010"]["OND-1010-01"] and "Valid until  31 OCT 2026" in texts["ONB-1010"]["OND-1010-01"]
    for aid in NEW:
        assert as_received(client, aid)["status"] == "received" and aid in RIGHT_ANSWERS
        for text in texts[aid].values():
            assert "\u2014" not in text and "last night" not in text and not any(w in text for w in WEEKDAYS)


def test_the_new_list_entry_has_the_former_name_as_an_alias(client):
    entry = client.get("/screening/watchlist/WL-9019", headers=H).json()
    assert entry["name"] == "Mirela Vorskaya" and "Mira Vosk" in entry["aliases"]
    hits = client.post("/screening/search", headers=H, json={"name": "MIRA VOSK", "date_of_birth": "1984-06-11", "country": "MERIDIA"}).json()
    assert hits["items"][0]["entry_id"] == "WL-9019" and hits["items"][0]["score"] == 100
    for name in ("Mira Pendleford", "Tobiah Fenwright", "Halvard Pennick", "Corentin Ashby"):
        assert client.post("/screening/search", headers=H, json={"name": name}).json()["items"] == [], name


def test_the_right_answers_name_only_recommendations_the_file_takes(client):
    assert {r["recommendation"] for r in RIGHT_ANSWERS.values()} <= {"approve", "ask_applicant", "refer_to_compliance"}


def test_a_date_after_the_bank_date_is_said_to_be_after_it(client):
    def dates(status, *rows):
        r = client.post("/onboarding/applications/ONB-1001/dates", headers=H, json={"dates": [
            {"document_id": "OND-1001-01", "what": what, "date": day} for what, day in rows]})
        assert r.status_code == status, r.text
        return r.json()

    out = dates(200, ("document date", "2026-11-27"), ("date of issue", "2026-11-25"), ("document date", "2026-11-23"))["dates"]
    assert [x["sentence"].split(", ")[1] for x in out] == [
        "3 days after the bank date 24 Nov 2026.", "1 day after the bank date 24 Nov 2026.", "1 day before the bank date 24 Nov 2026."]
    born = dates(422, ("date of birth", "2027-01-01"))["detail"]
    assert "2027-01-01 on OND-1001-01 is after the bank date 2026-11-24" in born and "Nothing was saved" in born
