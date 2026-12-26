"""The licensing system, the renewal files: the raw reads of a licence's renewal file, the figures worked out from what a
reader found, and the draft notices with every refusal. The right answer of each file is kept with the seed and served by
no operation."""
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_licensing_renewal_files import RULE_TEXTS, right_answers

ANSWERS = right_answers(date.fromisoformat(TODAY))


def get(client, path, status=200, **params):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_month_list_gives_ids_and_dates_only(client):
    b = get(client, "/renewal-months", month="December 2026")
    assert [x["id"] for x in b["items"]] == [f"LIC-520{n}" for n in range(1, 9)]
    assert {x["id"]: x["renewal_file_parts"] for x in b["items"]}["LIC-5203"] == 3
    assert not any("action" in k or "lapsed" == k for x in b["items"] for k in x)
    assert get(client, "/renewal-months", month="the winter", status=422)


def test_a_renewal_file_is_given_whole_and_says_nothing_of_why(client):
    f = get(client, "/renewal-files/LIC-5204")
    assert f["address_for_letters"] == "Rope Walk Tailors, Unit 4, 30 Tannery Lane, Ferry Row"
    assert [p["id"] for p in f["parts"]] == ["RNF-7211", "RNF-7212"]
    assert "addressee gone away" in f["parts"][0]["came_back"]
    assert not any(k in f for k in ("reason", "proposal", "notice", "action"))
    assert get(client, "/renewal-files/LIC-5212")["parts"] == []
    get(client, "/renewal-files/LIC-9999", status=404)


def test_a_part_and_a_payment_line(client):
    p = get(client, "/renewal-file-parts/RNF-7232")
    assert p["kind"] == "payment record" and p["payment"]["reference"] == "FRCR-NOV" and p["number"] == 2
    get(client, "/renewal-file-parts/RNF-9999", status=404)


def test_the_business_as_the_registry_holds_it(client):
    b = get(client, "/renewal-businesses/BUS-2136")
    assert b["address"] == "9 Rope Walk, Kiln Quarter" and b["licences"] == ["LIC-5204"]
    get(client, "/renewal-businesses/BUS-9999", status=404)


def test_the_rules_and_the_standards_as_text(client):
    b = get(client, "/renewal-rules/text")
    assert [r["id"] for r in b["items"]] == [i for i, _, _ in RULE_TEXTS]
    assert len(b["items"]) == 20 and "a new application is needed" in b["items"][9]["text"]


def test_the_read_of_several_files(client):
    b = post(client, "/renewal-files/read", {"licence_ids": ["LIC-5203", "LIC-5212", "LIC-9999"]})
    assert [x["licence"]["id"] for x in b["items"]] == ["LIC-5203"] and b["items"][0]["business"]["id"] == "BUS-2135"
    assert b["without_a_file"] == ["LIC-5212"] and b["ids_not_held"] == ["LIC-9999"] and len(b["rules"]) == 20


def test_the_figures(client):
    b = post(client, "/renewal-figures", {"licences": [
        {"licence_id": "LIC-5207", "reminders": ["RNF-7231"], "payments": ["RNF-7232"]},
        {"licence_id": "LIC-5210", "reminders": ["RNF-7241", "RNF-7242"]},
        {"licence_id": "LIC-5206", "reminders": ["RNF-7221", "RNF-7222"]}, {"licence_id": "LIC-0000"}]})
    f = {x["licence_id"]: x for x in b["licences"]}
    assert (f["LIC-5207"]["fee_usd"], f["LIC-5207"]["late_fee_usd"], f["LIC-5207"]["still_to_pay_usd"]) == (420, 50, 470)
    assert f["LIC-5207"]["paid_under_another_reference_usd"] == 420 and f["LIC-5207"]["last_day_to_renew"] == "2026-11-30"
    assert f["LIC-5210"]["reminders"][0]["inside_the_time_set"] is False and f["LIC-5210"]["not_a_reminder"] == ["RNF-7242"]
    assert [r["inside_the_time_set"] for r in f["LIC-5206"]["reminders"]] == [True, True]
    assert f["LIC-5206"]["last_day_passed"] is True and b["ids_not_held"] == ["LIC-0000"]


def _notice(**over):
    n = {"licence_id": "LIC-5204", "reason": "reminder came back", "send": "yes", "address": "9 Rope Walk, Kiln Quarter",
         "rows": [{"part": "Why", "what_the_file_shows": "It came back.", "source": "RNF-7211", "quote": "addressee gone away",
                   "standing": "on file"}],
         "sentences": [{"number": 1, "part": "what is due", "text": "The renewal fee is USD 260, due by 4 Jan 2027.",
                        "sources": ["LIC-5204", "RN-9"], "quotes": ["USD 260 for a general trading licence"]}],
         "notice_text": "The renewal fee is USD 260, due by 4 Jan 2027.",
         "proposal": "Proposal: notice drafted, for the licensing officer to approve."}
    n.update(over)
    return {"month": "December 2026", "notices": [n], "drafted_by": "test"}


def test_the_draft_notices_are_saved_as_a_draft_and_send_nothing(client):
    before = get(client, "/licences/LIC-5204")
    v = post(client, "/renewal-notice-drafts", _notice())
    assert v["kind"] == "draft" and v["draft"]["version"] >= 1 and "Nothing was sent" in v["message"]
    assert get(client, "/renewal-notice-drafts", month="2026-12")["count"] >= 1
    assert get(client, "/licences/LIC-5204") == before


def test_the_draft_notices_refuse_what_is_not_the_systems(client):
    refused = [
        (_notice(sentences=[{"number": 1, "part": "what is due", "text": "The fee is USD 200.", "sources": ["LIC-5204"]}]),
         "gives USD 200, which is not the system's"),
        (_notice(sentences=[{"number": 1, "part": "by when", "text": "Renew by 9 Jan 2027.", "sources": ["LIC-5204"]}]),
         "gives the date 9 Jan 2027, which is not the system's"),
        (_notice(rows=[{"part": "Why", "source": "RNF-7211", "quote": "the owner moved"}]), "are not in RNF-7211"),
        (_notice(rows=[{"part": "Why", "source": "RNF-9999", "quote": "x"}]), "cites RNF-9999"),
        (_notice(send="no"), "a notice is written, and no notice is to go"),
        (_notice(sentences=[], notice_text=""), "no notice is written, and one is to go"),
        (_notice(licence_id="LIC-9999"), "LIC-9999 is not a licence the system holds")]
    for body, words in refused:
        r = client.post("/licensing/renewal-notice-drafts", headers=H, json=body)
        assert r.status_code == 422 and words in r.text, (words, r.text)


def test_every_right_answer_quotes_its_part_word_for_word(client):
    for lid, a in ANSWERS.items():
        parts = {p["id"]: p for p in get(client, f"/renewal-files/{lid}")["parts"]}
        quotes = [a["reason"][1:], a["send"][1:]] + a["happened"] + a["questions"] + a["instructions"]
        for pid, q in quotes:
            assert q in parts[pid]["text"] + " " + parts[pid]["came_back"], (lid, pid, q)
        assert sorted(a["reminders"]) == sorted(p for p in parts if parts[p]["kind"] in ("renewal reminder", "late reminder"))
        assert sorted(a["payments"]) == sorted(p for p in parts if parts[p].get("payment"))


def test_the_draft_notices_are_held_to_the_system_in_the_notice_whole_the_month_the_licences_and_the_sources(client):
    one = _notice()["notices"][0]
    none = {"licence_id": "LIC-5204", "send": "no", "proposal": "no notice: a question for the licensing officer"}
    refused = [
        (_notice(notice_text="Pay USD 99,999.00 by 1 January 2031."), "the notice gives the date 1 Jan 2031, which is not the system's"),
        (_notice(notice_text="Pay USD 99,999.00 by 1 January 2031."), "the notice gives USD 99,999, which is not the system's"),
        (_notice(notice_text=""), "no notice is written, and one is to go"),
        (_notice(notice_text="\u200b"), "no notice is written, and one is to go"),
        ({**_notice(), "month": "   "}, "Nothing was saved"),
        ({**_notice(), "notices": [one, none]}, "LIC-5204 is given twice"),
        (_notice(rows=[{"part": "Why", "source": "ZZZ-1"}]), "cites ZZZ-1, which the system does not hold")]
    for body, words in refused:
        r = client.post("/licensing/renewal-notice-drafts", headers=H, json=body)
        assert r.status_code == 422 and words in r.text, (words, r.text)
    assert get(client, "/renewal-notice-drafts", month="2026-12")["count"] == 0
    assert get(client, "/renewal-notice-drafts", month="2026-11")["count"] == 0
    assert post(client, "/renewal-notice-drafts", _notice(rows=[{"part": "Why", "source": "-"}, {"part": "Why", "source": "RNF-7211"}]))


@pytest.mark.parametrize("written", [
    "1 Jan 2031", "2031-01-01", "January 1, 2031", "1st January 2031", "Jan. 1st, 2031", "the 1st of January 2031", "1-Jan-2031",
    "01/01/2031", "1.1.2031", "2031/01/01", "2031\u201101\u201101", "9 January", "January 9th", "the 9th of march",
    "31 February 2027", "4 January 2031"])
def test_a_wrong_date_in_a_notice_is_refused_in_every_form(client, written):
    for body in (_notice(notice_text=f"Pay USD 260 by {written}."),
                 _notice(sentences=[{"number": 1, "part": "by when", "text": f"Renew by {written}.", "sources": ["LIC-5204"]}])):
        said = post(client, "/renewal-notice-drafts", body, 422)["detail"]
        assert "gives the date " in said and "which is not the system's" in said and "nothing was saved" in said
    assert get(client, "/renewal-notice-drafts", month="2026-12")["count"] == 0


@pytest.mark.parametrize("written,named", [
    ("USD 99", "USD 99"), ("$99,999", "USD 99,999"), ("99,999 dollars", "USD 99,999"), ("US$ 99", "USD 99"),
    ("99 USD", "USD 99"), ("99,999.50 US dollars", "USD 99,999.50"), ("99$", "USD 99"), ("usd 99", "USD 99"),
    ("USD: 99", "USD 99"), ("$99k", "USD 99,000"), ("USD 50 thousand", "USD 50,000"), ("USD 99 999", "USD 99 999"),
    ("USD 50'000", "USD 50,000"), ("dollars 99", "USD 99"), ("260 dollars and 99 cents", "USD 260.99"),
    ("EUR 260", "EUR 260"), ("260 euros", "260 euros"), ("\u00a3260", "\u00a3260"), ("USD 21", "USD 21")])
def test_a_wrong_amount_in_a_notice_is_refused_in_every_form(client, written, named):
    # 21 is the count of days to the expiry date, never an amount of its money
    for body in (_notice(notice_text=f"Pay {written} by 4 January 2027."),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": f"Pay {written}.", "sources": ["LIC-5204"]}])):
        said = post(client, "/renewal-notice-drafts", body, 422)["detail"]
        assert f"gives {named}, which is not the system's" in said
    assert get(client, "/renewal-notice-drafts", month="2026-12")["count"] == 0


@pytest.mark.parametrize("text", [
    f"Pay {amount} by {day}." for amount, day in [
        ("USD 260", "4 Jan 2027"), ("USD 260.00", "2027-01-04"), ("$260", "January 4, 2027"), ("260 dollars", "4th January 2027"),
        ("US$260.00", "Jan. 4th 2027"), ("260 USD", "04/01/2027"), ("260.00 US dollars", "01/04/2027"), ("260$", "4 January"),
        ("usd 260", "the 4th of January, 2027"), ("$ 260", "January 4"), ("USD 260", "4.1.2027")]] + [
    "In December 2026 USD 260 is due.", "Pay 260 usd 30 days before the last day.", "Your licence LIC-5204 USD 260, 4 January 2027.",
    "You may call 555-0100 from 9.00 to 17.00. In December 21 days remain. We are at 12 March Lane."])
def test_the_right_date_and_amount_are_taken_in_every_form(client, text):
    assert post(client, "/renewal-notice-drafts", _notice(notice_text=text))["applied"] is True


def test_the_words_a_sentence_quotes_may_be_in_the_notice_in_another_form(client):
    body = _notice()
    body["notices"][0]["licence_id"] = "LIC-5206"
    body["notices"][0].update(rows=[], sentences=[{
        "number": 1, "part": "what was already done", "text": "You closed on 2026-10-31.", "sources": ["RNF-7223"],
        "quotes": ["I closed the shop for good on 31 October 2026"]}], notice_text="You closed on October 31, 2026.")
    assert post(client, "/renewal-notice-drafts", body)["applied"] is True
    body["notices"][0]["notice_text"] = "You closed on October 29, 2026."
    assert "gives the date 29 Oct 2026" in post(client, "/renewal-notice-drafts", body, 422)["detail"]


def test_a_payment_line_and_a_reminder_given_twice_count_once(client):
    once, twice = (post(client, "/renewal-figures", {"licences": [
        {"licence_id": "LIC-5207", "reminders": ["RNF-7231"] * n, "payments": ["RNF-7232", " rnf-7232 "][:n]}]}) for n in (1, 2))
    assert once == twice and twice["licences"][0]["paid_under_another_reference_usd"] == 420
