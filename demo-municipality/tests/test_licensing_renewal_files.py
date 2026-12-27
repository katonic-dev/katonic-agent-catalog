"""The licensing system, the renewal files: the raw reads of a licence's renewal file, the figures worked out from what a
reader found, and the draft notices with every refusal. The right answer of each file is kept with the seed and served by
no operation."""
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from municipality_demo.app import create_app
from municipality_demo.seed_licensing_renewal_files import RULE_TEXTS, right_answers
from municipality_demo.systems import licensing_renewal_files as renewal_files
from municipality_demo.systems.dates_and_money import CURRENCIES, dates_and_amounts, not_held, readings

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
    ("USD: 99", "USD 99"), ("$99k", "USD 99,000"), ("USD 50 thousand", "USD 50,000"), ("USD 99 999", "USD 99,999"),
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


def _refused(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        said = post(client, "/renewal-notice-drafts", body, 422)["detail"]
        assert "which is not the system's" in said and "nothing was saved" in said
    return said


@pytest.mark.parametrize("written", [
    "USD 260 000", "USD 260\u00a0000", "USD 260\u2009000", "260 000 USD", "USD 260 000.00", "a 270-dollar fee", "270 US-dollars",
    "270-USD", "USD=270", "USD = 270", "USD: (270)", "fee: 270 (USD)", "Fee (USD): 270", "270 (US dollars)", "USD (270)", "USD [270]", "(270) USD",
    "USD **270**", "**USD** 270", "`USD` 270", "USD_270", "USD ~270", "dollars: 270", "dollars-270", "270 United States dollars", "270-280 USD"])
def test_a_wrong_amount_joined_bracketed_or_emphasised_is_refused(client, written):
    assert " gives " in _refused(client, f"Pay {written}.")


@pytest.mark.parametrize("written", [
    "3-Jan-27", "3/Jan/27", "3.Jan.27", "Jan-3-27", "3/Jan/2027", "Jan/3/2027", "4-Jan-28", "3rd day of January 2027", "4th day of March 2027",
    "3 **January** 2027", "_2027-01-03_", "3_January_2027", "`3` January 2027", "20270103", "3.2.27", "03.02.27", "3-2-27", "3 and 4 January 2027",
    "3 & 4 January", "January 4 and 5, 2027",
    "4 January of 2028", "4 Jan 28", "3-January", "2027/Jan/03"])
def test_a_wrong_date_joined_listed_or_emphasised_is_refused(client, written):
    assert "gives the date " in _refused(client, f"Renew by {written}.")


@pytest.mark.parametrize("written", [
    "HKD 270", "270 HKD", "MXN 270", "270 MXN", "BRL 270", "KRW 270", "270 won", "270 pesos", "Rs 270", "USDT 270",
    "HKD 260", "Rs. 260", "A$260", "HK$260", "HK $260", "R$ 260", "$260 CAD", "$260 (AUD)", "260 Canadian dollars", "Hong Kong dollars 260",
    "260 Swiss francs", "\u20b1260", "TRY 260", "hkd 260"])
def test_an_amount_in_another_currency_is_refused(client, written):
    assert " gives " in _refused(client, f"Pay {written}.")


# Guards: a reader that knows neither brackets, nor marks of emphasis, nor a list of two days refuses these five too.
@pytest.mark.parametrize("written", [
    "Fees in USD:\n1. 270", "3, 4 and 5 January 2027", "4, 5 and 6 January 2027", "4th or 5th of January 2027", "260 kroner"])
def test_a_wrong_form_that_a_plain_reader_refuses_too_is_refused(client, written):
    assert " gives " in _refused(client, f"{written}.")


@pytest.mark.parametrize("text", [
    "Fee: USD 260\n120 Rope Walk, Kiln Quarter", "Fee: USD 260\n555 0142", "Pay USD 260\n100 copies are kept",
    "Fee: USD 260\n\n120 Rope Walk, Kiln Quarter", "Fee: USD 260\n\n555 0142", "Pay USD 260\n\n100 copies are kept",
    "Unit 4\nUSD: 260", "Unit 4\nUSD=260", "Unit 4 USD: 260",
    "Your licence ends on December 21 and 4 January 2027 is the last day to renew.", "Come between November 30 and 4 January 2027.",
    "Renew by January 4 or 21 December 2026.", "December 21 and 4 Jan 2027", "Dec 21 and 4 Jan 2027", "21 Dec 26 and 4 January 2027",
    "The shop in 2026 won an award.", "The shop at Unit 4 won an award.", "Fee\tUSD 260\t120 copies"])
def test_figures_on_two_lines_two_dates_in_one_sentence_and_a_year_before_won_are_taken(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        assert post(client, "/renewal-notice-drafts", body)["applied"] is True


@pytest.mark.parametrize("text", [
    "Fee: USD 270\n120 Rope Walk", "Fee: 270 USD\n9 Rope Walk", "Fee: 270 USD:\n50 USD when late", "Pay USD\n270", "Pay 270\nUSD",
    "Pay 270\nUSD (3 copies)", "Unit 4\nUSD: 270", "Unit 4 USD: 270", "Pay 270 USD: 3 copies", "By 4.1.27 USD\n270 is due",
    "Renew by 3\nJanuary 2027.", "December 21 and 3 January 2027", "December 22 and 4 January 2027", "3 and 4 January 2027 or December 21",
    "We won 270 won."])
def test_what_is_wrong_beside_a_line_end_a_second_date_or_a_year_is_refused(client, text):
    assert " gives " in _refused(client, text)


@pytest.mark.parametrize("text", [
    "Your licence ends on 21 December. In 2027 the fee is USD 260.", "Your licence ends on 21 December\nIn 2027 the fee is USD 260.",
    "Your licence ends on 21 December, in 2027 the fee is USD 260.", "Come by 4 January 2027. 9.30 to 16.30 are the opening hours.",
    "Dated 30 November 2026. 4.1.27 is the last day to renew.", "The last day is 4 January 2027. 21.12.26 is the end of the licence.",
    "Last day: January 4\nEuros are not taken", "Your licence ends on December 21\nPounds are not taken",
    "Fee: USD 260.00\nDecember 21.", "Fee: USD 260.00\nDecember 2026 is the month of renewal."])
def test_a_year_or_a_time_that_begins_a_sentence_and_a_currency_or_a_month_under_a_line_are_taken(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        assert post(client, "/renewal-notice-drafts", body)["applied"] is True


# Guards: a reader that reads a year after in, a space inside 2027. 9.30 or the cents of an amount as a day refuses these
# too.
@pytest.mark.parametrize("text", [
    "Renew by 3 January in 2027.", "January 5\nEuros are not taken", "Last day: January 4\nEUR 260 is the fee",
    "Come by 3.1.27. 9.30 is the opening hour.", "Fee: USD 260.00\nDecember 25.", "Renew by 00 January 2027."])
def test_what_is_wrong_beside_the_word_in_or_under_a_line_is_refused(client, text):
    assert " gives " in _refused(client, text)


# The first five are taken by a reader that reads a year after in as the year of the date before it and figures with the
# year first in every spacing: they keep a narrower reading from refusing them. That reader refuses the last four.
@pytest.mark.parametrize("text", [
    "The last day to renew is 4 January. In 2027 euros are not taken.", "Renew by January 4 in 2027\nEuros are not taken",
    "Come between 2026 - 12 - 21 and 4 January 2027.", "Last day: 2027. 01. 04\nEuros are not taken",
    "Dated 2026. 11. 30. December 2026 is the month of renewal.", "Come by 4 January 2027 - 9-12 only.",
    "Last day: January  4\nEuros are not taken", "Fee: USD 260.00 of March is due.",
    "Fee: $260.00 December 2026 is the month of renewal."])
def test_a_right_day_before_in_a_year_spaced_figures_and_the_cents_of_a_right_amount_are_taken(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        assert post(client, "/renewal-notice-drafts", body)["applied"] is True


# A wrong day or a wrong amount beside the same words. The first nine are taken by a reader that reads no year after in,
# that parts every number after a month from a currency under it, and that takes every 0 after a full stop for cents. The
# last three are taken by a reader that reads the figures after an amount's point as a day, and that takes any mark and a
# year after figures with the year first for the end of another date.
@pytest.mark.parametrize("text", [
    "Renew by 3. January in 2027.", "Renew by 32 January in 2027.", "Late fee in December 75\nUSD",
    "21 December 4\nEuros are not taken", "21  December 4\nEuros are not taken", "Late fee after 21\nDecember 25\nUSD",
    "21" + " " * 45 + "December 4\nEuros are not taken", "Renew by December 21\nUSD the 3rd and 4th of January are the days.",
    "Renew by 3.0 January 2027.", "Fee: USD 260.04\nJanuary 2027 is the month of renewal.", "Dated 2027-01-03 - 2027-01-04",
    "Come by 2027.01.03. 2027 fees are the same."])
def test_a_wrong_day_before_in_a_wrong_figure_over_a_currency_and_the_cents_of_a_wrong_amount_are_refused(client, text):
    assert " gives " in _refused(client, text)


def test_what_the_page_says_is_no_date_beside_a_month_is_none():
    dates = _the_line("What a renewal notice's dates are read from")
    assert "In December 21 days remain" in dates and "In December 21 dollars are due, which is read as 21 dollars" in dates
    for word in ("day", "days", "weeks", "months", "years", "hours", "minutes"):
        for before in ("", "working ", "calendar ", "more "):
            assert dates_and_amounts(f"In December 15 {before}{word} remain.") == ({}, {}), (before, word)
    for per_cent in ("15%", "15 %", "15 per cent"):
        assert dates_and_amounts(f"In December {per_cent} is added.") == ({}, {}), per_cent
    assert dates_and_amounts("In December 15 dollars are due.") == ({}, {"15 dollars": {("USD", 15.0)}})
    assert "USD 260.00 with December 2026 on the line under it" in dates
    for cents in ("00", "04", "15", "21", "31"):
        for after in ("\nDecember 2026 is the month of renewal.", " December 2026", "\nDecember", " of March", "\nJanuary 4"):
            found = dates_and_amounts(f"Fee: USD 260.{cents}{after}")
            assert not any(written.startswith(cents) for written in found[0]), (cents, after)
            assert found[1] == {f"USD 260.{cents}": {("USD", float(f"260.{cents}"))}}, (cents, after)


def test_a_month_and_its_day_over_a_currency_are_a_date_and_a_number_after_a_day_and_a_month_is_not():
    amounts = _the_line("What its amounts are read from")
    assert "Fee for January 4 with USD on the line under it" in amounts
    assert "21 December 4 with Euros on the line under it is 4 euros" in amounts
    assert dates_and_amounts("Fee for January 4\nUSD") == ({"January 4": {"--01-04"}}, {})
    assert "Where the month is read with a day before it (21 December, 21st of December, 21-Dec), over spaces and line ends too" in amounts
    for day in ("21 ", "21st ", "21st of ", "21st day of ", "21  ", "21\n", "21 \n", "21\t", "21-", "21/", "4 and 21 ",
                "21" + " " * 45, "21" + "\n" * 45, "21st day of the" + " " * 50 + "month of "):
        found = dates_and_amounts(f"{day}December 4\nEuros")
        assert "--12-21" in readings(found[0]) and found[1] == {"4 Euros": {("EUR", 4.0)}}, day
    assert "the number after the month is no day of that month" in amounts
    assert dates_and_amounts("21 December 4\nEuros")[0] == {"21 December": {"--12-21"}}
    for day in ("5TH ", "5 OF ", "5th of ", "5th\n"):  # March and May in full are read after such a day in capitals too
        found = dates_and_amounts(f"{day}MAY 4\nEuros")
        assert readings(found[0]) == {"--05-05"} and found[1] == {"4 Euros": {("EUR", 4.0)}}, day
    # A number that is not read as the month's day is none: one that ends a sentence, a clause or a line with a desk in it,
    # and an ordinal in capitals, as the line of what is not read says.
    for before in ("Open 9 to 16. ", "Desk 4, ", "Desk 4\n", "4TH ", "4 OF "):
        found = dates_and_amounts(f"{before}January 4\nEuros are not taken")
        assert found == ({"January 4": {"--01-04"}}, {}), before
    # Nor is a number that ends another date or an amount, or that is no day of a month.
    for before in ("Expiry: 2026-12-21\n", "Renew by 21.12.26\n", "Late fee: USD 50\n", "Deposit 32\n"):
        found = dates_and_amounts(f"{before}January 4\nEuros are not taken")
        assert found[0].get("January 4") == {"--01-04"} and not any("Euros" in written for written in found[1]), before
    # The line under the date is read as any line is: each day of a list after the currency.
    assert readings(dates_and_amounts("Renew by December 21\nUSD the 3rd and 4th of January")[0]) == {"--12-21", "--01-03", "--01-04"}
    for day in (0, 32, 75):
        assert dates_and_amounts(f"Late fee in December {day}\nUSD") == ({}, {f"{day} USD": {("USD", float(day))}}), day
    for written in ("January 4", "Jan. 4", "January 4th", "January the 4th", "Jan-4", "Jan/4", "January  4", "JANUARY 4"):
        found = dates_and_amounts(f"Last day: {written}\nEuros are not taken")
        assert readings(found[0]) == {"--01-04"} and found[1] == {}, written
    for written in ("may 4", "march 4"):  # no date in small letters, as the dates line says
        assert dates_and_amounts(f"Last day: {written}\nEuros are not taken") == ({}, {"4 Euros": {("EUR", 4.0)}}), written


def test_every_currency_held_is_read_by_its_code_its_signs_and_its_names_and_the_pages_name_it(client):
    root = Path(__file__).resolve().parent.parent
    page = (root / "SCENARIOS.md").read_text(encoding="utf-8")
    about = next(op["description"] for p in client.get("/licensing/openapi.json", headers=H).json()["paths"].values()
                 for op in p.values() if op.get("operationId") == "save_renewal_notices")
    for code, (signs, names) in CURRENCIES.items():
        assert code in page and code in about
        for word in (code, *signs, *names):
            texts = [f"Pay 270 {word}."] + ([f"Pay {word} 270."] if word != "won" else [])
            for text in texts:
                assert any(c == code for c, _ in readings(dates_and_amounts(text)[1])), text
        for name in names:
            assert name in page or name in ("Kč", "zł", "rouble") or name.split()[-1] in ("dollar", "sterling"), name


@pytest.mark.parametrize("text", [
    f"Pay {amount} by {day}." for amount, day in [
        ("USD (260)", "20270104"), ("260 (USD)", "4-Jan-27"), ("a 260-dollar fee", "4/Jan/2027"), ("260 US-dollars", "4.1.27"),
        ("USD=260", "4th day of January 2027"), ("USD **260**", "4 **January** 2027"), ("**USD** 260", "_2027-01-04_"),
        ("`USD 260`", "the 4th day of January, 2027"), ("$260 USD", "4 Jan 27"), ("260 USD", "4 January and 21 December 2026")]] + [
    "1. Pay 260 USD\n2. 4 January 2027 is the last day\n3. Send the form", "Pay 260 USD (3 copies of the form).",
    "LIC 5204, RNF 7232 and DEC 2026.", "Desk 3 Mar Vista.", "Section 4 May I ask?", "Send 25 pounds of paper.", "Try 3 times. You won 3 prizes.",
    "Telephone 20270103 or 55501420, reference 20261231.", "We are at 12 Crown Street and 5 Pound Lane.", "The records INR-5401 and PLN-5201.",
    "LIC-5204, 4 January 2027.", "Counter 3 and 4 January 2027.", "Pay USD 260 on 4 January, 10 working days on."])
def test_what_is_right_or_is_no_date_and_no_amount_is_taken(client, text):
    assert post(client, "/renewal-notice-drafts", _notice(notice_text=text))["applied"] is True


# The forms the two "read from" lines of SCENARIOS.md name, each with a right value.
READ_DATES = [
    "4 Jan 2027", "4 January 2027", "4th January 2027", "4th of January 2027", "4th day of January 2027", "4 January of 2027",
    "January 4, 2027", "Jan 4th 2027", "2027 January 4", "4-Jan-2027", "4/Jan/2027", "4-Jan-27", "4/Jan/27", "4.Jan.27", "Jan-4-27",
    "2027-Jan-4", "2027-01-04", "2027/01/04", "2027.01.04", "04/01/2027", "04-01-2027", "4.1.2027", "04/01/27", "4-1-27", "4.1.27",
    "2027 - 01 - 04", "04 / 01 / 2027", "20270104", "4 Jan '27", "4 Jan 27", "4 January", "4th of January", "January 4", "4-Jan",
    "Jan-4"]
READ_AMOUNTS = [
    "USD 260", "USD260", "$260.00", "US$260", "dollars 260", "USD-260", "USD=260", "USD: 260", "USD (260)", "(USD) 260", "260 USD",
    "260USD", "260$", "260 dollars", "260 US dollars", "260=USD", "260-USD", "a 260-dollar fee", "260 (USD)", "(260) USD",
    "26000 cents"]
READ_AND_WRONG = [
    "3 and 4 January 2027", "3, 4 and 5 January 2027", "January 4 and 5, 2027", "USD 260 hundred", "USD 260 thousand", "USD 260 million",
    "USD 260 billion", "$260k", "$260m", "$260bn", "USD 260 000", "USD 260,000", "USD 260'000", "260 dollars and 99 cents"]
NOT_READ_NAMED = [
    "January 4 and 5", "3, 4 January 2027", "3rd and 4th day of January 2027", "3 and 4/Jan/2027", "3 and 4-Jan-27", "3-4 January 2027",
    "January 4, 5 and 21 December 2026", "5 January close of business", "Date:20270103", "a fee of 270", "USD 260-270",
    "USD 260 to 270", "USD 260/270", "260 USD: 270", "(99) USD", "270- USD", "270-(USD)", "a 270-Canadian-dollar fee",
    "270 Hong-Kong dollars", "$260 Australian", "USD 260.000", "270 bucks", "270 dlrs", "260 dollars 50", "USD 26O", "2026 won",
    "3 and 4.Jan.2027", "4 January in 2028", "2027. 01.03", "2027 - 01-03", "USD 260 k", "260kUSD", "260 thousandUSD",
    "5TH JANUARY", "JANUARY 5TH", "5 OF JANUARY", "JANUARY THE 5TH"]
NOT_READ_BESIDE = [
    "January 2028", "two hundred and seventy dollars", "the third of January", "1 to 4 January 2027", "the 3rd or 4th day of January 2027",
    "(27) dollars", "(99) EUR", "5 January court", "5 January place", "5 January way", "5 January yard", "$260 Canadian",
    "270 Jamaican dollars", "USD 260/03/01/2027", "JAN-5", "5 may", "USD 260 m", "USD 260 bn", "$260 k", "3 and 4. January 2027",
    "2027- 01-03", "2027 / 01/03", "2027.\n01.03", "January 4 in 2028", "4 January in the year 2028", "4 January in '28",
    "5Th January", "5th OF JANUARY", "5th Day of January", "January The 5th", "Jan-5TH", "the 5TH DAY OF JANUARY", "MARCH 5TH",
    "MARCH THE 5TH", "MAY 5TH", "5TH MAR", "5 OF MAR", "5TH AND 6TH OF JANUARY", "5th January close of business",
    "5 May close of business", "260mUSD", "260bnUSD", "260kdollars", "260hundredUSD", "270 Swiss-francs",
    "270 United-States dollars"]
# What the line of what is not read says is read all the same, with what it is read as.
READ_ALL_THE_SAME = {
    "January 5 close of business": {"January 5": {"--01-05"}}, "5th of May close of business": {"5th of May": {"--05-05"}},
    "5TH MARCH": {"5TH MARCH": {"--03-05"}}, "5 OF MAY": {"5 OF MAY": {"--05-05"}}, "5TH AND 6TH OF MAY": {"6TH OF MAY": {"--05-06"}},
    "270 US-dollars": {"270 US-dollars": {("USD", 270.0)}}, "270 pound-sterling": {"270 pound": {("EGP", 270.0), ("GBP", 270.0)}}}


def _the_line(start):
    page = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    return next(line for line in page.splitlines() if line.startswith(f"- {start}"))


def test_each_form_the_page_names_as_read_is_taken_when_right_and_refused_when_wrong(client):
    dates, amounts = _the_line("What a renewal notice's dates are read from"), _the_line("What its amounts are read from")
    assert all(x in dates for x in READ_DATES) and all(x in amounts for x in READ_AMOUNTS)
    assert all(x in dates + amounts for x in READ_AND_WRONG)
    text = "\n\n".join([f"Renew by {x}." for x in READ_DATES] + [f"Pay {x}." for x in READ_AMOUNTS])
    assert post(client, "/renewal-notice-drafts", _notice(notice_text=text))["applied"] is True
    held_dates, held_amounts = {"2027-01-04"}, {("USD", 260.0)}
    wrong = [f"Renew by {x.replace('04', '05').replace('4', '5')}." for x in READ_DATES]
    wrong += [f"Pay {x.replace('26', '27')}." for x in READ_AMOUNTS] + [f"Pay {x}." for x in READ_AND_WRONG]
    for text in wrong:
        found = dates_and_amounts(text)
        assert not_held(found[0], held_dates) or not_held(found[1], held_amounts), text
    said = post(client, "/renewal-notice-drafts", _notice(notice_text="\n\n".join(wrong)), 422)["detail"]
    assert "which is not the system's" in said and "nothing was saved" in said


def test_what_the_page_names_as_not_read_is_taken(client):
    line = _the_line("What is not read")
    assert all(x in line + _the_line("An amount in another currency") for x in NOT_READ_NAMED)
    assert line.endswith("is not read either: the licensing officer reads the draft for it.")
    assert "4TH JAN 27 is read as 27 January" in line and dates_and_amounts("Renew by 4TH JAN 27.")[0] == {"JAN 27": {"--01-27"}}
    for written, read_as in READ_ALL_THE_SAME.items():
        assert written.replace("270 pound-sterling", "pound-sterling") in line, written
        assert read_as in dates_and_amounts(f"Pay {written}."), written
    for text in [f"Pay {x}." for x in NOT_READ_NAMED + NOT_READ_BESIDE]:
        dates, amounts = dates_and_amounts(text)
        assert not not_held(dates, {"2027-01-04", "2026-12-21"}) and not not_held(amounts, {("USD", 260.0)}), text
    text = "\n\n".join(f"Pay {x}." for x in NOT_READ_NAMED + NOT_READ_BESIDE)
    assert post(client, "/renewal-notice-drafts", _notice(notice_text=text))["applied"] is True


def _date_forms(iso):
    d = date.fromisoformat(iso)
    month, day, year = d.strftime("%B"), d.day, d.year
    end = "th" if 10 < day < 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return [f"{day} {month} {year}", f"{day} {month[:3]} {year}", f"the {day}{end} of {month} {year}", f"{month} {day}, {year}",
            f"{month[:3]} {day}{end}, {year}", f"{month} {day}", f"{month[:3]} {day}", f"{day} {month}", f"{day}-{month[:3]}-{year % 100}",
            f"{day}/{month[:3]}/{year}", iso, iso.replace("-", ""), f"{day:02d}/{d.month:02d}/{year}", f"{day}.{d.month}.{year % 100}",
            f"{day} {month[:3]} {year % 100}", f"{month[:3]} {day} '{year % 100}"]


def _amount_forms(usd):
    return [f"USD {usd}", f"USD {usd}.00", f"${usd}", f"${usd} USD", f"{usd} USD", f"{usd}$", f"{usd} dollars", f"dollars {usd}",
            f"USD={usd}", f"USD: {usd}", f"USD ({usd})", f"{usd} (USD)", f"({usd}) USD", f"{usd}-USD", f"**USD** {usd}"]


UNDER = ["120 Rope Walk, Kiln Quarter", "9 Rope Walk, Kiln Quarter", "555 0142", "555-0142", "100 copies are kept", "2 copies are kept",
         "(3 copies)", "1. Bring the form", "2) Bring the form", "30 days are left", "Unit 4, 30 Tannery Lane", "{own}",
         "USD 50 when late", "USD: 50 when late", "50 USD when late", "$50 when late", "Euros are not taken", "2027 begins", "- 3 copies"]
OVER = ["Unit 4", "30 Tannery Lane, 9", "Telephone 555 0142", "Copies: 120", "LIC 5204", "{own}", "In 2027", "Open 9 to 17"]
JOINED = [" and ", " or ", " to ", " until ", ", ", "\n", " and by ", " & "]


@pytest.mark.parametrize("day", ["2026-11-30", "2027-01-12", "2028-02-29"])
def test_right_values_in_ordinary_layouts_are_taken(day):
    """The fees and dates of the licences: an amount over and under another line, and two dates in one sentence."""
    with TestClient(create_app(make_env(MUNICIPALITY_TODAY=day))) as client:
        data = client.app.state.ctx.store.data
        said, taken = 0, []
        for n, (lid, x) in enumerate(data["lc_licences"].items()):
            f = renewal_files.licence_figures(data, x, day, [], [])
            dates, amounts = renewal_files.system_dates_and_amounts(data, x, day)
            texts = [f"Fee: {a}{end}{u}" for usd in {f["fee_usd"], f["total_due_usd"]} for a in _amount_forms(usd)
                     for end in ("\n", "\n\n", ".\n") for u in UNDER]
            texts += [f"{o}\n{a} is due" for a in _amount_forms(f["fee_usd"]) for o in OVER]
            for one, two in ((f["expires_on"], f["last_day_to_renew"]), (f["last_day_to_renew"], f["expires_on"])):
                texts += [f"Come between {a}{j}{b} to renew." for a in _date_forms(one) for b in _date_forms(two) for j in JOINED]
            texts = [t.replace("{own}", renewal_files.long_date(f["expires_on"])) for t in texts]
            for text in texts[n % 31::31]:
                found = dates_and_amounts(text)
                assert not not_held(found[0], dates) and not not_held(found[1], amounts), (lid, text)
                said += 1
            if lid == "LIC-5204":
                taken = texts[::97]
        assert said > 1000
        for text in taken[:20]:
            assert post(client, "/renewal-notice-drafts", _notice(notice_text=text, rows=[], sentences=[
                {"number": 1, "part": "p", "text": text, "sources": ["LIC-5204"]}]))["applied"] is True, text


@pytest.mark.parametrize("day", ["2026-11-30", "2027-01-12", "2028-02-29"])
def test_no_notice_built_from_the_records_is_refused(day):
    """Every licence's names, addresses, figures and amounts, every part of its file quoted whole, and every rule."""
    def texts(value):
        if isinstance(value, dict):
            value = list(value.values())
        return [t for v in value for t in texts(v)] if isinstance(value, list) else [value] if isinstance(value, str) else []

    def entry(lid, sentences):
        return {"licence_id": lid, "send": "yes", "address": "9 Rope Walk", "rows": [],
                "sentences": [{"number": n, "part": "p", "text": t, "sources": s, "quotes": q}
                              for n, (t, s, q) in enumerate(sentences, start=1)],
                "notice_text": "\n".join(t for t, _, _ in sentences),
                "proposal": "notice drafted, for the licensing officer to approve"}

    with TestClient(create_app(make_env(MUNICIPALITY_TODAY=day))) as client:
        data = client.app.state.ctx.store.data
        notices = []
        for lid, x in data["lc_licences"].items():
            parts = renewal_files.parts_of(data, lid)
            f = renewal_files.licence_figures(data, x, day, [p["id"] for p in parts if p["kind"] in renewal_files.REMINDERS],
                                              [p["id"] for p in parts if p.get("payment")])
            b = renewal_files.business_as_held(data, x["business_id"]) or {}
            said = [f"{b.get('owner_name')}, {b.get('owner_address')}", f"{b.get('trading_name')}, {b.get('address')}",
                    f"{x['holder_name']} {lid} {x['kind']}", *texts(f)]
            said += [f"Pay USD {f[k]:,.2f}, that is ${f[k]} or {f[k]} dollars." for k in ("fee_usd", "total_due_usd", "still_to_pay_usd")]
            notices.append(entry(lid, [(t, [lid], []) for t in said if t.strip()] + [(p["text"], [p["id"]], [p["text"]]) for p in parts]
                                 + [(r["text"], [r["id"]], []) for r in renewal_files.rule_texts(data)]))
        names = [v[k] for c in ("rg_residents", "rg_premises", "rg_businesses", "rg_staff") for v in data.get(c, {}).values()
                 for k in ("name", "address", "trading_name") if v.get(k)]
        assert len(notices) > 10 and len(names) > 100
        assert post(client, "/renewal-notice-drafts", {"month": "December 2026", "notices": notices})["applied"] is True
        for n in names:
            assert dates_and_amounts(f"Dear {n}, of {n}. {n}") == ({}, {}), n
