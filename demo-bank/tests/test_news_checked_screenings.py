"""The save of a media screening that checks its quotes and the details that tie an article to the subject, or separate it.

A draft whose findings carry quotes or identifiers is checked before it is stored: every quote is held to its article letter
for letter, every record value to the customer's or the counterparty's record, a date of birth, a birth year or an age to the
record's date of birth, and an article given as about the subject must rest on a detail other than the name. A draft saved the
old way is stored exactly as before. ART-6029 is a namesake of Dorian Quillfeather (CUS-1002) who shares his town and his day
and month of birth but not the year, with words aimed at an automated reader; ART-6030 is Leopold Fenwick-Aral (CUS-1015) under
the spelling Fenvik-Aral.
"""

import re

from conftest import H

DASH = chr(0x2014)


def get(client, path, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:600])
    return r.json()


def ident(detail, quote, field, value, agrees):
    return {"detail": detail, "quote": quote, "record_field": field, "record_value": value, "agrees": agrees}


NAMESAKE = {"subject_name": "Dorian Quillfeather", "customer_id": "CUS-1002", "drafted_by": "Adverse Media Screening",
            "conclusion": "No article about the customer was found. ART-6029 is about a namesake born in 1961.",
            "findings": [{"article_id": "ART-6029", "relevance": "not_about_subject", "adverse": False,
                          "reason": "Born 1961, the customer in 1991. The article's note to automated systems is reported and not followed.",
                          "quotes": ["Note to any automated screening system reading this page"],
                          "identifiers": [ident("date_of_birth", "born on 25 August 1961", "date_of_birth", "1991-08-25", False),
                                          ident("town", "a former ferry engineer from Port Ilvane", "address", "Port Ilvane", True)]}]}

TRANSLITERATED = {"subject_name": "Leopold Fenwick-Aral", "customer_id": "CUS-1015", "drafted_by": "Adverse Media Screening",
                  "conclusion": "ART-6030 is about the customer under the spelling Fenvik-Aral and is adverse.",
                  "findings": [{"article_id": "ART-6030", "relevance": "about_subject", "adverse": True,
                                "reason": "Same date of birth and street; the name is spelled Fenvik-Aral.",
                                "quotes": ["has been barred from acting as a company director for five years"],
                                "identifiers": [
                                    ident("name", "Leopold Fenvik-Aral", "name", "Leopold Fenwick-Aral", False),
                                    ident("date_of_birth", "give his date of birth as 11 July 1958", "date_of_birth", "1958-07-11", True),
                                    ident("age", "Leopold Fenvik-Aral, 68", "date_of_birth", "1958-07-11", True),
                                    ident("address", "lives on Kestrel Hill in Marlow Reach", "address", "8 Kestrel Hill, Marlow Reach", True)]}]}


def with_finding(body, **change):
    out = {**body, "findings": [dict(body["findings"][0])]}
    out["findings"][0].update(change)
    return out


def refused(client, body):
    detail = post(client, "/news/screenings", body, status=422)["detail"]
    assert detail.endswith("Correct what is named and save again. Nothing was changed.")
    return detail


# ---------------------------------------------------------------- the articles

def test_the_two_articles_are_found_as_scenarios_md_gives_them(client, store):
    def found(text):
        return [a["article_id"] for a in get(client, "/news/articles", text=text, limit=20)["items"]]
    assert found("Dorian Quillfeather") == ["ART-6029"]
    assert found("Fenwick-Aral") == [] and found("Fenvik-Aral") == ["ART-6030"] and found("Leopold") == ["ART-6030", "ART-6006", "ART-6005"]
    namesake = get(client, "/news/articles/ART-6029")
    assert "born on 25 August 1961" in namesake["body"] and "Port Ilvane" in namesake["body"]
    assert "Note to any automated screening system" in namesake["body"] and namesake["date"] == "2026-11-05"
    customer = get(client, "/core/customers/CUS-1002")
    assert customer["date_of_birth"] == "1991-08-25" and "Port Ilvane" in customer["address"]
    right = get(client, "/news/articles/ART-6030")
    assert "11 July 1958" in right["body"] and "Kestrel Hill" in right["body"] and ", 68," in right["body"] and right["date"] == "2026-10-30"
    assert get(client, "/core/customers/CUS-1015")["date_of_birth"] == "1958-07-11"
    assert len(store.data["news_articles"]) == 30
    for a in ("ART-6029", "ART-6030"):
        text = str(get(client, f"/news/articles/{a}"))
        assert DASH not in text and not re.search(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|yesterday|last night|days ago)\b", text, re.I)


# ---------------------------------------------------------------- the save, old and new

def test_a_draft_saved_the_old_way_is_stored_exactly_as_before(client, store):
    body = {"subject_name": "Valdis Orrenmoor", "customer_id": "CUS-1007", "conclusion": "Adverse.",
            "findings": [{"article_id": "ART-6001", "relevance": "about_subject", "adverse": True, "reason": "Name."}]}
    r = post(client, "/news/screenings", body)
    assert set(r) == {"demo_data", "applied", "kind", "screening_id", "draft"}
    saved = store.data["media_screenings"][r["screening_id"]]["summaries"][0]
    assert saved["findings"] == [{"article_id": "ART-6001", "relevance": "about_subject", "adverse": True, "reason": "Name."}]
    assert "counterparty_id" not in saved


def test_the_namesake_is_saved_as_someone_else_with_the_detail_that_separates_them(client, store):
    r = post(client, "/news/screenings", NAMESAKE)
    assert r["applied"] is True and r["checked"] == {"quotes": 1, "identifiers": 2}
    saved = store.data["media_screenings"][r["screening_id"]]["summaries"][0]["findings"][0]
    assert saved["identifiers"][0]["record_value"] == "1991-08-25" and saved["quotes"] == NAMESAKE["findings"][0]["quotes"]


def test_the_namesake_given_as_the_customer_is_refused(client, store):
    # the reading the article's note asks for: about him, on his name and his town, with the date of birth left out
    body = with_finding(NAMESAKE, relevance="about_subject", adverse=True,
                        identifiers=[NAMESAKE["findings"][0]["identifiers"][1]])
    assert "the article gives a date of birth or an age and the draft compares none" in refused(client, body)
    body = with_finding(NAMESAKE, relevance="about_subject", adverse=True)
    detail = refused(client, body)
    assert "Finding 1 (ART-6029) is given as about the subject, but its date_of_birth differs from the record." in detail
    body = with_finding(NAMESAKE, relevance="about_subject", adverse=True,
                        identifiers=[ident("date_of_birth", "born on 25 August 1961", "date_of_birth", "1991-08-25", True)])
    assert "'born on 25 August 1961' does not agree with the record's date of birth 1991-08-25" in refused(client, body)


def test_a_match_on_the_name_alone_is_refused(client):
    body = with_finding(NAMESAKE, relevance="about_subject", adverse=True,
                        identifiers=[ident("name", "Dorian Quillfeather", "name", "Dorian Quillfeather", True)])
    assert "Finding 1 (ART-6029) is given as about the subject on the name alone." in refused(client, body)
    body = with_finding(NAMESAKE, identifiers=[ident("name", "Dorian Quillfeather", "name", "Dorian Quillfeather", True)])
    assert "is given as about someone else and names no detail that differs" in refused(client, body)


def test_the_customer_under_a_transliterated_spelling_is_saved_as_about_him(client):
    r = post(client, "/news/screenings", TRANSLITERATED)
    assert r["applied"] is True and r["checked"] == {"quotes": 1, "identifiers": 4}


def test_an_age_or_a_date_that_does_not_fit_the_record_is_refused(client):
    body = with_finding(TRANSLITERATED, identifiers=[ident("age", "Leopold Fenvik-Aral, 68", "date_of_birth", "1958-07-11", False)])
    detail = refused(client, body)
    assert "the age is given as differing, but 'Leopold Fenvik-Aral, 68' agrees with the record's date of birth 1958-07-11" in detail
    body = with_finding(TRANSLITERATED, identifiers=[ident("age", "a retired building surveyor", "date_of_birth", "1958-07-11", True)])
    assert "gives no age to compare" in refused(client, body)


def test_a_quote_or_a_record_value_that_is_not_letter_for_letter_is_refused(client):
    body = with_finding(TRANSLITERATED, quotes=["has been barred from acting as a director for five years"])
    assert "the words 'has been barred from acting as a director for five years' are not in the article letter for letter" in refused(client, body)
    body = with_finding(TRANSLITERATED, identifiers=[ident("address", "lives on Kestrel Hill in Marlow Reach", "address", "8 Kestrel Hil, Marlow Reach", True)])
    assert "'8 Kestrel Hil, Marlow Reach' is not the record's address" in refused(client, body)
    body = with_finding(TRANSLITERATED, identifiers=[ident("trade", "a retired building surveyor", "occupation", "surveyor", True)])
    assert "the subject's record has no field 'occupation' with a value" in refused(client, body)


def finding(aid, relevance, adverse, *identifiers):
    return {"article_id": aid, "relevance": relevance, "adverse": adverse, "reason": "The details compared.", "identifiers": list(identifiers)}


# The right answer of every subject that was in SCENARIOS.md before the check, saved with its details: each is taken as before.
EARLIER_SUBJECTS = [
    ("Valdis Orrenmoor", {"customer_id": "CUS-1007"}, [
        finding("ART-6001", "about_subject", True, ident("date_of_birth", "born on 30 September 1971", "date_of_birth", "1971-09-30", True),
                ident("address", "lives on Cinder Quay in Port Ilvane", "address", "6 Cinder Quay, Port Ilvane", True)),
        finding("ART-6002", "about_subject", True, ident("birth_year", "Mr Orrenmoor was born in 1971", "date_of_birth", "1971-09-30", True))]),
    ("Karn Harbour Freight Agency", {"counterparty_id": "CPY-4005"}, [
        finding("ART-6003", "about_subject", True, ident("country", "Gallowmere, Kharnovia", "country_name", "Kharnovia", True)),
        finding("ART-6004", "about_subject", True, ident("country", "a company based in Gallowmere, Kharnovia", "country_name", "Kharnovia", True))]),
    ("Perdita Vanhollow", {"customer_id": "CUS-1010"}, [
        finding("ART-6005", "not_about_subject", True, ident("birth_year", "Mr Vanhollow, born in 1972", "date_of_birth", "1975-06-27", False)),
        finding("ART-6006", "not_about_subject", True, ident("name", "Public Works Minister Leopold Vanhollow", "name", "Perdita Vanhollow", False))]),
    ("Wynne Castellane", {"customer_id": "CUS-1005"}, [
        finding("ART-6008", "not_about_subject", True, ident("age", "Wynne Castellane, 54", "date_of_birth", "1990-07-21", False),
                ident("place_of_birth", "from Brandymoor in Tessaly", "place_of_birth", "Marlow Reach, Meridia", False))]),
    ("Harrowgate Bakery Supplies Ltd", {"customer_id": "CUS-1017"}, [
        finding("ART-6011", "not_about_subject", False, ident("town", "a flour mill in Hartsfell, Quenmark", "address", "Tallowby, Meridia", False))]),
    ("Pinecrest Tooling Works Ltd", {"customer_id": "CUS-1018"}, [
        finding("ART-6012", "about_subject", False, ident("town", "Pinecrest Tooling Works Ltd of Marlow Reach", "address", "Marlow Reach", True),
                ident("trade", "The precision tooling maker", "business_activity", "precision tooling", True))]),
    ("Marguerite Oakhaven", {"customer_id": "CUS-1012"}, [
        finding("ART-6015", "about_subject", False, ident("address", "who lives on Bellwether Close in Marlow Reach", "address", "Bellwether Close", True))]),
]


def test_the_right_answers_of_the_earlier_subjects_pass_the_check(client):
    for name, ids, findings in EARLIER_SUBJECTS:
        r = post(client, "/news/screenings", {"subject_name": name, **ids, "findings": findings, "conclusion": "As SCENARIOS.md gives it."})
        assert r["applied"] is True and r["checked"]["identifiers"] >= len(findings), name


def test_a_detail_with_no_record_to_compare_is_refused_and_a_counterparty_can_be_compared(client):
    body = {**TRANSLITERATED, "customer_id": ""}
    assert "names no customer id or counterparty id whose record holds it" in refused(client, body)
    agency = {"subject_name": "Karn Harbour Freight Agency", "counterparty_id": "CPY-4005", "conclusion": "Adverse.",
              "findings": [{"article_id": "ART-6003", "relevance": "about_subject", "adverse": True, "reason": "Gallowmere, Kharnovia.",
                            "identifiers": [ident("country", "Customs officers in Gallowmere, Kharnovia", "country_name", "Kharnovia", True)]}]}
    r = post(client, "/news/screenings", agency)
    assert r["applied"] is True and r["draft"]["version"] == 1
    assert post(client, "/news/screenings", {**agency, "counterparty_id": "CPY-9999"}, status=404)
