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
# last three are taken by a reader that reads the figures after an amount's point as a day and as no part of the amount, and
# that takes any mark and a year after figures with the year first for the end of another date.
@pytest.mark.parametrize("text", [
    "Renew by 3. January in 2027.", "Renew by 32 January in 2027.", "Late fee in December 75\nUSD",
    "21 December 4\nEuros are not taken", "21  December 4\nEuros are not taken", "Late fee after 21\nDecember 25\nUSD",
    "21" + " " * 45 + "December 4\nEuros are not taken", "Renew by December 21\nUSD the 3rd and 4th of January are the days.",
    "Renew by 3.0 January 2027.", "Fee: USD 260.04\nJanuary 2027 is the month of renewal.", "Dated 2027-01-03 - 2027-01-04",
    "Come by 2027.01.03. 2027 fees are the same."])
def test_a_wrong_day_before_in_a_wrong_figure_over_a_currency_and_the_cents_of_a_wrong_amount_are_refused(client, text):
    assert " gives " in _refused(client, text)


# A date with its year last after a sentence that ends in a year; the noughts of an amount under a line that ends in a
# figure, or after the number of a unit; a per cent in one word; a count of days after a hyphen; a month parted from its day
# by a tab, a line's end or a space before the ordinal; and a hyphen inside the name of the system's own currency. Some are
# refused by a reader that reads a year and the two numbers after it as a date wherever the marks are spaced unlike, that
# asks whether an amount is read while the date over it is still in the text, or that knows a month and its day at a line's
# end only with one space between them. The last three hold a day before a currency in brackets that is not that day's:
# a figure stands behind the brackets, or other words or a space after the opening bracket stand in them.
@pytest.mark.parametrize("text", [
    "Dated 30 November 2026. 4. 1.2027 is the last day to renew.",
    "Your licence ends on 21 December 2026. 4. 1.2027 is the last day to renew.",
    "Your licence ends on 21. 12.2026. 4. 1.2027 is the last day to renew.",
    "This notice is dated 30.11.2026. 04. 01.2027 is the last day to renew.", "Licence ends 21/12/2026 / 04 / 01/2027",
    "Dated 30 November 2026 - 4 - 1 -2027 is the last day.",
    "Last day: 4 January 2027\nUSD: 260.00\nDecember 2026 is the month of renewal.",
    "Last day: January 4\nUSD: 260.00\nDecember 2026 is the month of renewal.",
    "Last day: January 4, 2027\nUSD=260.00\nDecember 2026 is the month of renewal.",
    "Last day: 4 Jan 2027\nUSD-260.00\nDecember 2026 is the month of renewal.",
    "Last day: January 4\nUSD (260.00 December 2026 is the month of renewal).",
    "Unit 4 USD: 260.00\nDecember 2026 is the month of renewal.", "Fee: 260.00\nDecember is the month of renewal.",
    "Fee: 260.00 of March is due.", "In December 15 percent is added.", "In December 15-day notices are sent.",
    "Last day: January\t4\nEuros are not taken", "Last day: January\n4\nEuros are not taken",
    "Last day: January 4 th\nEuros are not taken", "Pay 260 United-States dollars by 4 January 2027.", "Pay US-dollars 260.",
    "Come by January 4 (USD) 260.", "Renew by January 4 (US dollars only). The fee is USD 260.",
    "Last day: January 4\n( USD ) is the currency."])
def test_a_date_after_a_year_noughts_under_a_figure_a_per_cent_and_a_month_parted_from_its_day_are_taken(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        assert post(client, "/renewal-notice-drafts", body)["applied"] is True


# A wrong day or a wrong amount beside the same words. Some are taken by a reader that takes the figures after a point for
# cents wherever a currency's name stands before them, that reads a day out of an amount and leaves the amount without it,
# that parts a month from its day at a tab or at a space before the ordinal, that reads a hyphen inside a currency's
# name as the end of the name, that reads no figures with the year first where a mark and a year follow them, or that
# gives up a day or eight figures for a currency after them where no amount is read from the two. The last is taken by
# a reader that reads the day beside a currency in brackets with a space before the closing one.
@pytest.mark.parametrize("text", [
    "Dated 30 November 2026. 3. 1.2027 is the last day to renew.", "Licence ends 21/12/2026 / 03 / 01/2027",
    "Fee: 260 dollars 2.3 January 2027.", "The fee is 260 dollars 2.3 January 2027 is the last day to renew.",
    "Fee: 260 dollars (2.3 January 2027).", "Fee: 260 dollars: 2.03 January 2027.", "Fee: 260 US dollars 1.5 January 2027.",
    "Fee: 260 (dollars) 2.3 January 2027.", "Fee: 260 dollars 2,3 January 2027.", "Pay 50 dollars 4.22 December 2026",
    "Fee in cents: 26000.3 January 2027.", "Fee: 260 dollars 1.22 December.",
    "Last day: 4 January 2027\nUSD: 260.04\nJanuary 2027 is the month after.", "Unit 4 USD: 260.04\nJanuary 2027 is the month after.",
    "Last day: 4 January 2027\nUSD: 260.15\nMarch 2027 is the month after.", "Last day: January\t5\nEuros are not taken",
    "Last day: January\n5\nEuros are not taken", "Last day: January 5 th\nEuros are not taken", "Pay Canadian-dollars 260.",
    "Pay Hong-Kong dollars 260.", "Pay 260 Hong-Kong dollars.", "a 260-Canadian-dollar fee", "Pay Swiss-francs 260.",
    "In December 15=USD is due.", "Come by 2027- 01- 03 - 2027-01-04", "Come by 2027/ 01/ 03 /2027/01/04",
    "Licence period: 2026-12-22 - 2027-01-04", "Come by January 3=(USD) 260.", "Come by January 3 = (USD).",
    "Come by January 3=-USD.", "Come by January 3 (US dollars only).", "Come by January 3 (dollars only), fee USD 260.",
    "Last day 20270103 (USD only).", "Last day 20270103=(USD) 260.", "Come by January 3rd (USD).", "Come by January 3rd dollars.",
    "Come by January the 3rd USD.", "Come by Jan-3 dollars.", "Come by Jan-3 (USD).", "In December 21 (USD ) are due."])
def test_a_wrong_day_after_a_point_a_wrong_amount_over_a_month_and_another_countrys_dollars_are_refused(client, text):
    assert " gives " in _refused(client, text)


# A date, a full stop or a comma with no space after it, and a day that is read. A reader that leaves the figures of that
# day in the text wherever a number's point stands before them reads December 22.4 as a number and sees no date in it,
# and reads USD 260.4 out of USD 260.4th January 2027.
@pytest.mark.parametrize("text", [
    "Your licence ends on December 22.4 January 2027 is the last day to renew.",
    "Renew by January 3,4 January 2027 is too late.",
    "Your licence ends on December 22,4 January 2027 is the last day to renew.",
    "Your licence ends on Dec-22.4 January 2027 is the last day to renew.",
    "Your licence ends on December 22.4 January is the last day to renew.",
    "Your licence ends on December 22.4th of January is the last day.",
    "Your licence ends on 21 December 27.4 January 2027 is the last day.",
    "Renew by 4 January 28,21 December 2026 is the end.",
    "Your licence ends on December 22.4th January 2027 is the last day.",
    "Fee: USD 270.4th January 2027 is the last day to renew.",
    "The fee is $260.22nd December is the end of the licence.", "Fee: USD 260.3rd January 2027 is the last day to renew."])
def test_a_wrong_date_or_amount_before_the_point_of_a_day_that_is_read_is_refused(client, text):
    assert " gives " in _refused(client, text)


@pytest.mark.parametrize("text", [
    "Your licence ends on December 21.4 January 2027 is the last day to renew.",
    "Renew by January 4,21 December 2026 is the end.",
    "Your licence ends on Dec-21.4 January 2027 is the last day to renew.",
    "Your licence ends on December 21,4 January is the last day to renew.",
    "Your licence ends on December 21.4th of January is the last day.",
    "Your licence ends on 21 December 26.4 January 2027 is the last day.",
    "Renew by 4 January 27,21 December 2026 is the end.",
    "Fee: USD 260.4th January 2027 is the last day to renew.", "Fee: USD 260,4th January 2027 is the last day to renew.",
    "The fee is $260.21st December is the end of the licence.",
    "The late fee is USD 50.21st December 2026 is the end of the licence.",
    "Fee: USD 260.4 th January 2027 is the last day to renew.", "Fee: 260 dollars.4th of January is the last day."])
def test_a_right_date_or_amount_before_the_point_of_a_day_that_is_read_is_taken(client, text):
    for body in (_notice(notice_text=text),
                 _notice(sentences=[{"number": 1, "part": "what is due", "text": text, "sources": ["LIC-5204"]}])):
        assert post(client, "/renewal-notice-drafts", body)["applied"] is True


def test_what_the_page_says_is_no_date_beside_a_month_is_none():
    dates = _the_line("What a renewal notice's dates are read from")
    assert "In December 21 days remain" in dates and "In December 21 dollars are due, which is read as 21 dollars" in dates
    for word in ("day", "days", "weeks", "months", "years", "hours", "minutes"):
        for before in ("", "working ", "calendar ", "more "):
            assert dates_and_amounts(f"In December 15 {before}{word} remain.") == ({}, {}), (before, word)
    assert "(15%, 15 per cent, 15 percent)" in dates and "In December 21-day notices are sent" in dates
    for per_cent in ("15%", "15 %", "15 per cent", "15 percent", "15-percent", "15 PERCENT"):
        assert dates_and_amounts(f"In December {per_cent} is added.") == ({}, {}), per_cent
    for word in ("day", "days", "week", "month", "year", "hour", "minute", "working days"):
        assert dates_and_amounts(f"In December 21-{word} notices are sent.") == ({}, {}), word
    # A hyphen between working, calendar or more and the counted word leaves the day.
    assert "and a space, before that word (In December 21 days remain" in dates
    assert "In December 21-calendar-day notices are sent is read as 21 December" in dates
    for word in ("calendar-day", "working-day", "more-days", "calendar-days"):
        assert readings(dates_and_amounts(f"In December 21-{word} notices are sent.")[0]) == {"--12-21"}, word
    # A year before the month: the number is read as the day all the same.
    assert "(In 2027, January 4 percent is added is read as 4 January 2027)" in dates
    for after in ("percent is added", "days remain", "dollars are due"):
        assert readings(dates_and_amounts(f"In 2027, January 4 {after}.")[0]) == {"2027-01-04"}, after
    assert dates_and_amounts("In December 15 dollars are due.") == ({}, {"15 dollars": {("USD", 15.0)}})
    # A letter of a currency that touches the number leaves no day, whatever follows the currency.
    assert "that a letter of a currency touches (January 4USD 260 is 4 dollars)" in dates
    assert dates_and_amounts("Come by January 4USD 260.") == ({}, {"4USD": {("USD", 4.0)}})
    for touched in ("December 15USD", "December 15dollars", "December 15US$", "December 15HK$", "December the 15USD",
                    "Dec-15USD", "Dec/15USD"):
        for after in (" is due.", " 260 is due.", ": 260", "\n260"):
            assert dates_and_amounts(f"In {touched}{after}")[0] == {}, (touched, after)
    assert ("or, where it has no ordinal and no hyphen joins it to its month, that has a currency after it with no figure "
            "behind the currency, in one of these ways: with nothing between the two, or nothing but spaces, `=` with or "
            "without a space or a line's end on either side, or a hyphen that touches the currency, with or without a space "
            "or a line's end before it; or alone in brackets, straight after the opening one, with nothing or a space before "
            "that bracket") in dates
    for beside in ("15$", "15 USD", "15  USD", "15=USD", "15 = USD", "15 =USD", "15= USD", "15-USD", "15 -USD", "15 (USD)",
                   "15(USD)", "15 [USD]", "15[USD]", "15 (USD )", "15 (dollars)", "15 USD)", "15 (USD), 260", "15 USD, 260",
                   "15\n=USD", "15 =\nUSD", "15=\nUSD", "15\n= USD", "15\n-USD", "15 (USD\n)", "15USD"):
        found = dates_and_amounts(f"In December {beside} is due.")
        assert found[0] == {} and readings(found[1]) == {("USD", 15.0)}, beside
    # A figure behind the currency on that line leaves the day its month, however the month is parted from its day.
    assert ("A figure is behind the currency where it follows the currency, or its closing bracket, on that line with nothing "
            "between the two but spaces, brackets and the marks `:`, `=`, `-` and `$`, and is no part of a date") in dates
    ways = ("15 USD", "15=USD", "15 = USD", "15-USD", "15 -USD", "15$", "15 (USD)", "15(USD)", "15 [USD]", "15[USD]", "15 (USD )")
    for month in ("December ", "Dec. ", "December the ", "December  ", "December\n", "December\t", "Dec/"):
        for behind in (" 260", "  260", ": 260", ":260", " = 260", "=260", " - 260", "-260", " $260", " (260)", " [260]", ") 260",
                       " 30 days", " 2027"):
            for beside in ways:
                read = readings(dates_and_amounts(f"In {month}{beside}{behind} is due.")[0])
                assert read == {"--12-15"}, (month, beside, behind)
    # One on a line under the currency, or after a tab, can be behind it: of that the page gives three examples and no rule.
    assert ("Such a figure on a line under the currency, or after a tab, can be behind it too: January 4 USD with 260 are due "
            "on the line under it is the day and 260 dollars, while January the 4 USD over that line, and January 4 USD over a "
            "line that begins with the number of a list (1. Bring the form), are 4 dollars.") in dates
    assert dates_and_amounts("Come by January 4 USD\n260 are due.") == ({"January 4": {"--01-04"}}, {"USD 260": {("USD", 260.0)}})
    assert dates_and_amounts("Come by January the 4 USD\n260 are due.") == ({}, {"4 USD": {("USD", 4.0)}})
    assert dates_and_amounts("Come by January 4 USD\n1. Bring the form.") == ({}, {"4 USD": {("USD", 4.0)}})
    # What the reader does there: with one space or a slash between month and day it sees every such figure but the number of
    # a list; and it takes the number of a list for the figure of a currency that a line's end parts from its number.
    for month in ("December ", "Dec ", "Dec. ", "Sept. ", "Dec/"):
        for under in ("\n260", "\t260", "\n\n260", " \n 260", "\r\n260", "\n(260)", "\n$260", "\n: 260", "\n= 260", ":\n260",
                      "\n30 days"):
            for beside in ways:
                read = readings(dates_and_amounts(f"In {month}{beside}{under} are due.")[0])
                assert read == {"--09-15" if month == "Sept. " else "--12-15"}, (month, beside, under)
        for under in ("\n1. Bring the form.", "\n(2) Bring the form.", "\n12) Bring the form."):
            found = dates_and_amounts(f"In {month}15 USD{under}")
            assert found[0] == {} and readings(found[1]) == {("USD", 15.0)}, (month, under)
    found = dates_and_amounts("In December 15 =\nUSD\n1. Bring the form.")
    assert readings(found[0]) == {"--12-15"} and readings(found[1]) == {("USD", 1.0)}
    # The name of the currency is taken whole, so the figure behind its last word is seen.
    for name in ("pounds sterling", "pound-sterling", "Rs.", "kr.", "Rs", "kr", "US dollars", "Hong Kong dollars", "Swiss francs"):
        for before, after in ((" ", ""), ("=", ""), (" -", ""), (" (", ")")):
            found = dates_and_amounts(f"In December 15{before}{name}{after} 260 are due.")
            assert readings(found[0]) == {"--12-15"}, (name, before)
            found = dates_and_amounts(f"In December 15{before}{name}{after} are due.")
            assert found[0] == {} and any(written.startswith("15") for written in found[1]), (name, before)
    # A figure after another mark or a word, one that is part of a date and the number of a list are not behind it.
    for after in (", 260 more.", ". 260 more follow.", "; 260", "/260", " and 260", " + 260", "\nare 260", " 4 January 2027.",
                  " 2027-01-04.", " 20270104.", "\n4 January 2027", "\n1. Bring the form.", "\n(2) Bring the form.",
                  "\n12) Bring the form."):
        found = dates_and_amounts(f"In December 15 USD{after}")
        assert not any(read.endswith("-12-15") for read in readings(found[0])), after
        assert ("USD", 15.0) in readings(found[1]), after
    assert ("So January 4 (USD) 260, January 4=(USD), January 4 (USD only), January 4 ( USD ), January 4th USD and Jan-4 "
            "USD are the day") in dates
    for written in ("January 4 (USD) 260", "January 4=(USD)", "January 4 (USD only)", "January 4 ( USD )", "January 4th USD",
                    "Jan-4 USD"):
        assert readings(dates_and_amounts(f"Come by {written}.")[0]) == {"--01-04"}, written
    for written in ("Dec-15 USD", "Dec-15 (USD)", "Dec-15 dollars", "Dec-15=USD", "December 15th USD", "December 15th (USD)",
                    "December the 15th dollars", "Dec-15th USD", "December 15 th=USD", "December 15th day USD"):
        found = dates_and_amounts(f"In {written} is due.")
        assert readings(found[0]) == {"--12-15"} and found[1] == {}, written
    # After a slash the amount is read, so the number is the amount.
    assert dates_and_amounts("In Dec/15 USD is due.") == ({}, {"15 USD": {("USD", 15.0)}})
    # Every other way of writing the two leaves the day its month: `=` and a bracket or a hyphen, a colon, other words in
    # the brackets or a space after the opening one, a hyphen that does not touch the currency, a slash, a word or a comma.
    for beside in ("15 - USD", "15- USD", "15-\nUSD", "15 (USD) = 260", "15=(USD) 260", "15=(USD)", "15 =(USD)", "15= (USD)",
                   "15 = [USD]", "15=-USD", "15= -USD", "15 =-USD", "15: USD", "15 (USD only)", "15 (dollars only)",
                   "15 (US dollars", "15 (in dollars)", "15 -(USD)", "15-(USD)", "15 - (USD)", "15 ( USD )", "15 ( USD)",
                   "15 (\nUSD)", "15/USD", "15 thousand USD", "15,- USD"):
        assert readings(dates_and_amounts(f"In December {beside} is due.")[0]) == {"--12-15"}, beside
    assert ("Where a line's end or a tab follows the number and the currency, or a bracket that touches it, comes straight "
            "after that, the number is read as the line below says of a month and its day at the end of a line") in dates
    for parted in ("15\nUSD", "15\tUSD", "15 \n (USD)", "15\t[USD]", "15th\nUSD", "15\n\nUSD", "15 \t USD", "15\r\nUSD", "15\n$"):
        found = dates_and_amounts(f"In December {parted} is due.")
        assert readings(found[0]) == {"--12-15"} and found[1] == {}, parted
    assert dates_and_amounts("21 December 15\tUSD is due.") == ({"21 December": {"--12-21"}}, {"15 USD": {("USD", 15.0)}})
    # Eight figures are no date where an amount is made of them, and a date where the currency makes none.
    assert "(20270104 USD; (USD) 20270104 and (20270104) USD are read as the date)" in dates
    for no_amount in ("(USD) 20270104", "(20270104) USD"):
        assert dates_and_amounts(f"Pay {no_amount}.") == ({"20270104": {"2027-01-04"}}, {}), no_amount
    for beside in ("20270104 USD", "20270104=USD", "20270104 -USD", "20270104 (USD)", "20270104 (USD )", "20270104$",
                   "20270104USD", "USD 20270104", "$20270104", "dollars 20270104"):
        found = dates_and_amounts(f"Last day {beside}.")
        assert found[0] == {} and readings(found[1]) == {("USD", 20270104.0)}, beside
    for beside in ("20270104 USD 260", "20270104 (USD) 260", "20270104 (USD only)", "20270104=(USD)", "20270104 ( USD )",
                   "20270104 pounds sterling 260", "USD 260 20270104", "20270104\nUSD 260"):
        assert readings(dates_and_amounts(f"Last day {beside}.")[0]) == {"2027-01-04"}, beside
    assert "260.00 with December on the line under it" in dates and "USD 260.00 with December 2026 on the line under it" in dates
    assert "USD 260.04 with January 2027 on the line under it gives 4 January 2027 and USD 260.04" in dates
    for noughts in ("0", "00"):
        # After a currency they are no day, whatever stands over the amount and whatever follows the month.
        for after in ("\nDecember 2026 is the month of renewal.", " December 2026", " December, 2026", " Dec '26", " December 26.",
                      " of December 2026", " December in 2026", "\nDecember", " of March", "\nJanuary 4"):
            for over in ("Fee: ", "Last day: 4 January 2027\n", "Last day: January 4\n", "Last day: January 4, 2027\n", "Unit 4 "):
                for amount in ("USD 260.", "USD: 260.", "USD=260.", "USD-260.", "USD (260.", "(USD) 260.", "$260.", "US$ 260.",
                               "dollars 260.", "dollars: 260."):
                    found = dates_and_amounts(f"{over}{amount}{noughts}{after}")
                    assert not any(written.startswith(noughts) for written in found[0]), (over, amount, noughts, after)
                    assert ("USD", 260.0) in readings(found[1]), (over, amount, noughts, after)
        assert dates_and_amounts(f"Fee: USD 260,{noughts}\nDecember 2026 is the month of renewal.")[0] == {}
        # With no currency they are no day before a month that no year follows, and a day no calendar holds before a year.
        for after in ("\nDecember", " of March", " December is the month", "th of May", " December."):
            assert dates_and_amounts(f"Fee: 260.{noughts}{after}") == ({}, {}), (noughts, after)
        for after in (" January 2027.", "\nDecember 2026", " of March 2027", " Jan '27.", " January in 2027."):
            found = dates_and_amounts(f"Renew by 3.{noughts}{after}")
            assert list(found[0].values()) == [set()] and found[1] == {}, (noughts, after)
    # Other figures there are the month's day, and the number is read with them.
    for cents in ("04", "15", "21", "31", "4", "40"):
        for after, read_as in (("\nDecember 2026 is the month of renewal.", f"2026-12-{int(cents):02d}"),
                               (" December 2026", f"2026-12-{int(cents):02d}"), ("\nDecember", f"--12-{int(cents):02d}"),
                               (" of March", f"--03-{int(cents):02d}"), ("\nJanuary 4", f"--01-{int(cents):02d}")):
            for amount in ("USD 260.", "USD: 260.", "$260.", "dollars 260."):
                found = dates_and_amounts(f"Fee: {amount}{cents}{after}")
                day = {read_as} if int(cents) <= 31 else {"--01-04"} if after == "\nJanuary 4" else set()
                assert readings(found[0]) == day, (amount, cents, after)
                assert readings(found[1]) == {("USD", float(f"260.{cents}"))}, (amount, cents, after)
    # Above 31 they are that month's day only before its year, a day no calendar holds; with no year they are no day.
    assert ("are read as that month's day where its year follows, after the word `in` too, or they are a number from 1 to "
            "31, and stay part of the number too (USD 260.04 with January 2027 on the line under it gives 4 January 2027 "
            "and USD 260.04; 12.45 with January on the line under it gives no date, and with January in 2027 there it "
            "gives 45 January, which is never the system's date)") in dates
    assert dates_and_amounts("12.45\nJanuary") == ({}, {})
    assert dates_and_amounts("12.45\nJanuary in 2027") == ({"45 January in 2027": set()}, {})
    # A day from 1 to 31 after the point is read before a year after in too, and stays part of the amount.
    for under in ("January in 2027", "January in the year 2027"):
        found = dates_and_amounts(f"Fee: USD 260.04\n{under}")
        assert found == ({f"04 {under}": {"--01-04"}}, {"USD 260.04": {("USD", 260.04)}}), under
        for mark in ".,":  # with no currency, after a point or a comma, on the month's line or over it
            for sep in (" ", "\n"):
                assert dates_and_amounts(f"Version 12{mark}15{sep}{under}") == ({f"15 {under}": {"--01-15"}}, {}), (mark, sep)
    # A year of two figures after a space is not one of the six ways tried below: before it figures above 31 are left
    # unread, and a day from 1 to 31 is read with that year.
    assert dates_and_amounts("Version 12.45 January 27.") == ({"January 27": {"--01-27"}}, {})
    assert dates_and_amounts("Version 12.15 January 27.") == ({"15 January 27": {"2027-01-15"}}, {})
    assert dates_and_amounts("Fee: USD 260.45 January 27.") == ({"January 27": {"--01-27"}}, {"USD 260.45": {("USD", 260.45)}})
    assert dates_and_amounts("Fee: USD 260.15 January 27.") == ({"15 January 27": {"2027-01-15"}}, {"USD 260.15": {("USD", 260.15)}})
    for cents in ("32", "45", "99"):
        for month in ("January", "Jan.", "December", "March"):
            for sep in (" ", "\n"):
                for mark in ".,":  # after a point or a comma, and before six ways the month's year is written
                    text = f"Version 12{mark}{cents}{sep}{month}"
                    assert dates_and_amounts(f"{text} is the last month.") == ({}, {}), (cents, month, mark)
                    for year in (" 2027", ", 2027", " '27", " of 2027", " in 2027", " in the year 2027"):
                        found = dates_and_amounts(f"{text}{year}")
                        assert list(found[0].values()) == [set()] and found[1] == {}, (cents, month, mark, year)
                        assert list(found[0])[0].startswith(cents), (cents, month, mark, year)
                for year in (" 2027", ", 2027", " '27", " of 2027", " in 2027", " in the year 2027"):  # they stay in the amount
                    found = dates_and_amounts(f"Fee: USD 260.{cents}{sep}{month}{year}")
                    assert list(found[0].values()) == [set()] and list(found[0])[0].startswith(cents), (cents, month, year)
                    assert readings(found[1]) == {("USD", float(f"260.{cents}"))}, (cents, month, year)
    # Before a month that has its own day they can be left unread: with its year they are, and with no year they are not.
    assert ("before a month that has its own day after it they can be left unread (12.15 with January 4, 2027 on the line "
            "under it gives 4 January 2027 alone)") in dates
    assert dates_and_amounts("12.15\nJanuary 4, 2027") == ({"January 4, 2027": {"2027-01-04"}}, {})
    for own in ("4, 2027", "4 2027", "the 4th, 2027", "4th, 2027", "4, '27"):
        for cents in ("15", "3", "45"):
            found = dates_and_amounts(f"Fee: USD 260.{cents}\nJanuary {own} is the last day.")
            assert readings(found[0]) == {"2027-01-04"} and readings(found[1]) == {("USD", float(f"260.{cents}"))}, (own, cents)
    assert readings(dates_and_amounts("Version 12.15\nJanuary 4 is the last day.")[0]) == {"--01-15"}
    # With an ordinal after them, or a month's name before the number, they are that month's day and no part of the number.
    assert ("unless they are read with an ordinal after them or that number is one or two figures after a month's name "
            "(USD 260.4 th January 2027 gives 4 January 2027 and USD 260, while USD 260.4 TH JANUARY, where no date is "
            "read, is USD 260.40; and December 21.4 January 2027 gives 21 December and 4 January 2027)") in dates
    # An ordinal after a space that is not read with them leaves them in the number: one in capitals where no year
    # follows, one before mar in small letters, and one after figures above 31.
    for written, cents in (("4 TH JANUARY", "4"), ("4 TH January", "4"), ("4 Th January", "4"), ("4 TH OF JANUARY", "4"),
                           ("4 th OF January", "4"), ("4 TH MAR", "4"), ("4 th mar", "4"), ("45 th January", "45"),
                           ("45 TH JANUARY", "45"), ("32 nd January", "32")):
        found = dates_and_amounts(f"Fee: USD 260.{written} is the month.")
        assert found[0] == {} and readings(found[1]) == {("USD", float(f"260.{cents}"))}, written
    for written, read_as in (("4 th January", "--01-04"), ("4 th JANUARY", "--01-04"), ("4 th of January", "--01-04"),
                             ("4 th day of January", "--01-04"), ("31 st January", "--01-31"), ("4 TH MAY", "--05-04"),
                             ("4 TH OF MARCH", "--03-04"), ("4 th may", "--05-04"), ("4 TH JANUARY 2027", "2027-01-04")):
        found = dates_and_amounts(f"Fee: USD 260.{written} is the month.")
        assert readings(found[0]) == {read_as} and readings(found[1]) == {("USD", 260.0)}, written
    found = dates_and_amounts("Fee: USD 260.45 th January 2027")
    assert list(found[0].values()) == [set()] and readings(found[1]) == {("USD", 260.0)}
    # With of and no ordinal they are read as the day and stay in the number.
    for written, read_as in (("4 of January", "--01-04"), ("4 OF MAY", "--05-04"), ("4 of January 2027", "2027-01-04")):
        found = dates_and_amounts(f"Fee: USD 260.{written} is the month.")
        assert readings(found[0]) == {read_as} and readings(found[1]) == {("USD", 260.4)}, written
    for ordinal in ("th", " th", "TH", " TH", "th of", "th day of", "\nth"):
        found = dates_and_amounts(f"Fee: USD 260.4{ordinal} January 2027")
        assert readings(found[0]) == {"2027-01-04"} and readings(found[1]) == {("USD", 260.0)}, ordinal
    for month in ("December 21", "December the 21", "Dec. 21", "Dec-21", "December/21", "DECEMBER 21", "December\n21"):
        for mark in ".,":
            found = dates_and_amounts(f"Your licence ends on {month}{mark}4 January 2027 is the last day.")
            assert readings(found[0]) == {"--12-21", "2027-01-04"} and found[1] == {}, (month, mark)
    found = dates_and_amounts("Your licence ends on 21 December 26.4 January 2027 is the last day.")
    assert readings(found[0]) == {"2026-12-21", "2027-01-04"}
    for amount in ("USD 260.", "USD: 260.", "$260.", "dollars 260."):
        found = dates_and_amounts(f"Fee: {amount}4 January 2027")
        assert readings(found[0]) == {"2027-01-04"} and readings(found[1]) == {("USD", 260.4)}, amount


def test_small_letters_and_a_rooms_number_are_read_as_the_dates_line_says():
    dates = _the_line("What a renewal notice's dates are read from")
    assert ("With no year of four figures, and none after an apostrophe or joined by a mark, may and march in small letters "
            "are read only after `4th` or `of`, and mar in small letters is not read.") in dates
    for month, number in (("may", "05"), ("march", "03"), ("mar", "03")):
        for written in (f"4 {month}", f"{month} 4", f"4-{month}", f"{month}-4", f"4/{month}", f"4 {month} 27", f"{month} 4th",
                        f"3 and 4 {month}"):
            assert dates_and_amounts(f"Come by {written}.") == ({}, {}), written
        for written in (f"4th {month}", f"4 of {month}", f"4th of {month}", f"4th day of {month}", f"4TH {month}",
                        f"4th {month} 27"):
            found = dates_and_amounts(f"Come by {written}.")
            assert (found[0] == {} if month == "mar" else readings(found[0]) == {f"--{number}-04"}), written
        # A year of four figures, one after an apostrophe and one joined by a mark: read as any month is.
        for written in (f"4 {month} 2027", f"{month} 4, 2027", f"4 {month} of 2027", f"4 {month} '27", f"{month} 4 '27",
                        f"4-{month}-27", f"4/{month}/27", f"4.{month}.27", f"{month}-4-27", f"4-{month}-2027", f"2027 {month} 4"):
            assert readings(dates_and_amounts(f"Come by {written}.")[0]) == {f"2027-{number}-04"}, written
    # mar in small letters is not read after other words with of either, where may and march are.
    assert dates_and_amounts("Come by 4 of the month of mar.") == ({}, {})
    for month, read_as in (("may", "--05-04"), ("march", "--03-04")):
        assert readings(dates_and_amounts(f"Come by 4 of the month of {month}.")[0]) == {read_as}, month
    # The one number after the word is no date where a month's name, a space and a capital letter follow it, or the line
    # ends after its figures. Figures after a point or a comma in it are read as those of any number: a day from 1 to 31,
    # and none where they are noughts or above 31 and no year follows.
    assert ("the one number of one or two figures after the word desk, room or section and one space, where a space, a "
            "month's name with no year and no four figures after it and, straight after the name, a space and a capital letter "
            "from A to Z follow that number (Desk 3 Mar Vista, while Desk 3 Mar-Vista, Desk 3 Mar. Vista and Desk 3 Mar de Vista are "
            "read as 3 March, and that number can be read as the month's day too where the capital letter begins a date with "
            "its year: Desk 3 Mar April 6, 2027 is read as 3 March and 6 April 2027, and Desk 3 Mar April 6 as 6 April alone) "
            "or the line ends straight after its figures (Room 12 with March 2027 on the line under it, "
            "while Room 12. and Room 12th there are read as 12 March 2027), and not the figures after a point or a comma in "
            "it, which are read as this sentence says below (the 15 of Room 12.15 Mar Vista is read as 15 March)") in dates
    assert dates_and_amounts("Come to Desk 3 Mar Vista.") == ({}, {})
    for month in ("Jan", "January", "JANUARY", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct", "Nov", "December"):
        for capital in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":  # fifteen ways of writing a month's name, and every capital letter after each
            assert dates_and_amounts(f"Come to Desk 3 {month} {capital}ale.") == ({}, {}), (month, capital)
    # Where the capital letter begins a date with its year, the number can be read as the month's day beside that date.
    assert dates_and_amounts("Come to Desk 3 Mar April 6, 2027.") == ({"April 6, 2027": {"2027-04-06"}, "3 Mar": {"--03-03"}}, {})
    assert dates_and_amounts("Come to Desk 3 Mar April 6.") == ({"April 6": {"--04-06"}}, {})
    for written in ("Desk 3 Mar-Vista", "Desk 3 Mar. Vista", "Desk 3 Mar de Vista"):
        assert readings(dates_and_amounts(f"Come to {written}.")[0]) == {"--03-03"}, written
    for number in ("3", "12"):  # one figure or two
        assert dates_and_amounts(f"Come to Room {number}\nMarch 2027 is the month.") == ({}, {}), number
    for written in ("Room 12.", "Room 12th"):
        assert readings(dates_and_amounts(f"Come to {written}\nMarch 2027 is the month.")[0]) == {"2027-03-12"}, written
    # With a year or four figures after the month's name the number is that month's day, as any number before them is.
    for written, read_as in (("Desk 3 Mar 2027 Vista", "2027-03-03"), ("Desk 3 Mar '27 Hall", "2027-03-03"),
                             ("Desk 3 Mar Of 2027", "2027-03-03"), ("Desk 3 Mar In 2027", "--03-03"),
                             ("Desk 3 Mar 1200 Vista", "1200-03-03"), ("Desk 3 January In 2700 cases", "--01-03")):
        assert readings(dates_and_amounts(f"Come to {written}.")[0]) == {read_as}, written
    assert dates_and_amounts("Room 12.15 Mar Vista") == ({"15 Mar": {"--03-15"}}, {})
    for word in ("Desk", "Room", "Section", "desk", "ROOM"):
        for after in (" Mar Vista", " March Hall", "\nMarch is the month."):
            assert dates_and_amounts(f"Come to {word} 12{after}") == ({}, {}), (word, after)
            for mark in ".,":
                for figures, day in (("15", "--03-15"), ("4", "--03-04"), ("04", "--03-04"), ("31", "--03-31"), ("32", None),
                                     ("45", None), ("0", None), ("00", None)):
                    found = dates_and_amounts(f"Come to {word} 12{mark}{figures}{after}")
                    assert (readings(found[0]) == {day} if day else found[0] == {}) and found[1] == {}, (word, mark, figures)
    # A number after that one is read as any number before a month is.
    for written in ("Rooms 12 and 15 Mar Vista", "Rooms 12, 15 Mar Vista", "Room 12-15 Mar Vista"):
        assert dates_and_amounts(f"Come to {written}") == ({"15 Mar": {"--03-15"}}, {}), written


@pytest.mark.parametrize("text,said", [
    ("Version 12.45\nJanuary in 2027 is the last one.", "the date 45 January in 2027, which is not the system's"),
    ("Come to Room 12.15 Mar Vista.", "the date 15 Mar, which is not the system's"),
    ("Come to Desk 3 Mar-Vista.", "the date 3 Mar, which is not the system's"),
    ("Come to Room 12.\nMarch 2027 is the month.", "the date 12 Mar 2027, which is not the system's"),
    ("The late fee is USD 260.4 TH JANUARY.", "USD 260.40, which is not the system's"),
    ("Come by 4 mar in 2028.", "the date 4 mar in 2028, which is not the system's"),
    ("Come by 4 mar. In 2028 the fee changes.", "the date 4 mar. In 2028, which is not the system's"),
    ("Come by 4-may-27.", "which is not the system's")])
def test_what_the_dates_line_names_as_read_beside_a_number_is_refused_when_it_is_not_the_systems(client, text, said):
    right = "The renewal fee is USD 260, due by 4 Jan 2027. "
    before = get(client, "/renewal-notice-drafts", month="2026-12")["count"]
    detail = post(client, "/renewal-notice-drafts", _notice(notice_text=right + text), 422)["detail"]
    assert said in detail and "nothing was saved" in detail
    assert get(client, "/renewal-notice-drafts", month="2026-12")["count"] == before


@pytest.mark.parametrize("text", [
    "Version 12.45\nJanuary is the last one.", "Come to Room 12 Mar Vista.", "Come to Room 12.45 Mar Vista.", "Come by 4 mar.",
    "You may 4 times ask. Up to 4 may come.", "Bring form 12.4 TH JANUARY.", "Come by 4th mar."])
def test_what_the_dates_line_names_as_no_date_beside_a_number_is_taken(client, text):
    right = "The renewal fee is USD 260, due by 4 Jan 2027. "
    assert post(client, "/renewal-notice-drafts", _notice(notice_text=right + text))["applied"] is True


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
    for written in ("January 4", "Jan. 4", "January 4th", "January the 4th", "Jan-4", "Jan/4", "January  4", "JANUARY 4",
                    "January\t4", "January\n4", "Jan.\t4", "January 4 th", "January  the  4th"):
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


def test_a_hyphen_in_place_of_a_space_inside_a_currencys_name_is_read_as_that_space():
    line = _the_line("An amount in another currency")
    assert "(US-dollars, Hong-Kong dollars, a 270-Canadian-dollar fee, pound-sterling, Swiss-francs)" in line
    named = {"US dollars": "USD", "U.S. dollars": "USD", "American dollars": "USD", "United States dollars": "USD",
             "US cents": "USD", "Australian dollars": "AUD", "Canadian dollars": "CAD", "New Zealand dollars": "NZD",
             "Singapore dollars": "SGD", "Hong Kong dollars": "HKD", "Taiwan dollars": "TWD", "New Taiwan dollars": "TWD",
             "pounds sterling": "GBP", "British pounds sterling": "GBP", "Brazilian reals": "BRL", "Swiss francs": "CHF",
             "South African rand": "ZAR", "South Korean won": "KRW", "Japanese yen": "JPY"}
    for name, code in named.items():
        gaps = [i for i, c in enumerate(name) if c == " "]
        for hyphens in range(1, 2 ** len(gaps)):  # each choice of the spaces that are written as hyphens
            written = "".join("-" if i in gaps and hyphens >> gaps.index(i) & 1 else c for i, c in enumerate(name))
            for text in (f"Pay 270 {written}.", f"a 270-{written} fee") + ((f"Pay {written} 270.",) if code != "KRW" else ()):
                assert {c for c, _ in readings(dates_and_amounts(text)[1])} == {code}, text
    for text, code in (("a 270-Canadian-dollar fee", "CAD"), ("270 Hong-Kong-dollar notes", "HKD"), ("270 pound-sterling", "GBP")):
        assert readings(dates_and_amounts(text)[1]) == {(code, 270.0)}, text


def test_an_amount_is_read_to_the_cent():
    assert "An amount is read to the cent: USD 260.003 is 260." in _the_line("What its amounts are read from")
    for written, value in (("USD 260.003", 260.0), ("USD 260.000", 260.0), ("USD 260.006", 260.01), ("26000.3 cents", 260.0),
                           ("USD 260.04", 260.04)):
        assert readings(dates_and_amounts(f"Pay {written}.")[1]) == {("USD", value)}, written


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
    "USD 260 to 270", "USD 260/270", "260 USD: 270", "(99) USD", "270- USD", "270-(USD)", "$260 Australian",
    "260 dollars Canadian", "Canadian - dollars 260", "USD 260.000", "270 bucks", "270 dlrs", "260 dollars 50", "USD 26O",
    "2026 won", "3 and 4.Jan.2027", "4 January in 2028", "4 January in 2700 dollars", "2027. 01.03", "2027 - 01-03", "USD 260 k",
    "260kUSD", "260 thousandUSD", "5TH JANUARY", "JANUARY 5TH", "5 OF JANUARY", "JANUARY THE 5TH"]
NOT_READ_BESIDE = [
    "January 2028", "two hundred and seventy dollars", "the third of January", "1 to 4 January 2027", "the 3rd or 4th day of January 2027",
    "(27) dollars", "(99) EUR", "5 January court", "5 January place", "5 January way", "5 January yard", "$260 Canadian",
    "270 Jamaican dollars", "USD 260/03/01/2027", "JAN-5", "5 may", "USD 260 m", "USD 260 bn", "$260 k", "3 and 4. January 2027",
    "2027- 01-03", "2027 / 01/03", "2027.\n01.03", "January 4 in 2028", "4 January in the year 2028", "4 January in '28",
    "5Th January", "5th OF JANUARY", "5th Day of January", "January The 5th", "Jan-5TH", "the 5TH DAY OF JANUARY", "MARCH 5TH",
    "MARCH THE 5TH", "MAY 5TH", "5TH MAR", "5 OF MAR", "5TH AND 6TH OF JANUARY", "5th January close of business",
    "5 May close of business", "5th of Mar close of business", "260mUSD", "260bnUSD", "260kdollars", "260hundredUSD",
    "260millionUSD", "260billionUSD", "260 millionUSD", "260 billionUSD", "260milliondollars", "270 Canadian - dollars"]
# What the line of what is not read says is read all the same, with what it is read as.
READ_ALL_THE_SAME = {
    "January 5 close of business": {"January 5": {"--01-05"}}, "5th of May close of business": {"5th of May": {"--05-05"}},
    "5th March close of business": {"5th March": {"--03-05"}}, "5TH MARCH": {"5TH MARCH": {"--03-05"}},
    "5 OF MAY": {"5 OF MAY": {"--05-05"}}, "5TH AND 6TH OF MAY": {"6TH OF MAY": {"--05-06"}}}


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
        assert written in line, written
        assert read_as in dates_and_amounts(f"Pay {written}."), written
    # Figures at a line's start whose first number is read as the number of a list; inside a line they are a date.
    assert "(03. 01. 2027)" in line
    for text in ("03. 01. 2027 is the last day to renew.", "Last day to renew:\n03. 01. 2027", "Pay USD 260.\n3. 1. 2027 is the day."):
        assert dates_and_amounts(text)[0] == {}, text
    assert readings(dates_and_amounts("Last day to renew: 03. 01. 2027")[0]) == {"2027-01-03", "2027-03-01"}
    assert dates_and_amounts("Pay 4 January in 2700 dollars.") == ({"4 January in 2700": {"--01-04"}}, {})
    # A day and a month's name before a year after in can be read as before any year, and the year is then no part of
    # the date; and they can be read as with no year. The page gives examples of each.
    assert ("though a day and a month's name before them can be read as before any year (4 mar in 2028 and 4 mar. In 2028 "
            "are read as 4 March, and January 4 and 5 in 2028 as two dates) and can be read as with no year (January 4 and "
            "5. In 2028 is read as 4 January alone, and 4 mar in 2700USD as no date)") in line
    assert dates_and_amounts("Come by 4 mar. In 2028.") == ({"4 mar. In 2028": {"--03-04"}}, {})
    assert dates_and_amounts("Come by 4 mar. 2028.") == ({"4 mar. 2028": {"2028-03-04"}}, {})
    for text in ("Come by January 4 and 5. In 2028 the fee changes.", "Come by January 4 and 5."):
        assert dates_and_amounts(text) == ({"January 4": {"--01-04"}}, {}), text
    assert dates_and_amounts("Come by 4 mar in 2700USD.") == ({}, {"2700USD": {("USD", 2700.0)}})
    assert dates_and_amounts("Come by 4 mar.") == ({}, {})
    assert dates_and_amounts("Come by 4 mar in 2028.") == ({"4 mar in 2028": {"--03-04"}}, {})
    assert readings(dates_and_amounts("Come by January 4 and 5 in 2028.")[0]) == {"--01-04", "--01-05"}
    for written, read_as in (("5TH JANUARY", "--01-05"), ("JANUARY 5TH", "--01-05"), ("5 OF JANUARY", "--01-05"),
                             ("JANUARY THE 5TH", "--01-05"), ("JAN-5", "--01-05"), ("5.Jan", "--01-05"), ("5 may", "--05-05"),
                             ("may 5", "--05-05"), ("5 mar", "--03-05"), ("5 march", "--03-05")):
        assert dates_and_amounts(f"Come by {written}.")[0] == {}, written
        for year in (" in 2028", " in the year 2028", " in '28", ", in 2028", ", in the year 2028", " In 2028"):
            assert readings(dates_and_amounts(f"Come by {written}{year}.")[0]) == {read_as}, (written, year)
        assert readings(dates_and_amounts(f"Come by {written} 2028.")[0]) == {f"2028{read_as[1:]}"}, written
    assert readings(dates_and_amounts("Come by 3 and 5 may in 2028.")[0]) == {"--05-03", "--05-05"}
    # A list before such a year keeps each of its days, whatever joins them, and a day keeps its ordinal.
    for written, read_as in (("January 4 and 5", {"--01-04", "--01-05"}), ("4 and 5 January", {"--01-04", "--01-05"}),
                             ("January 4 or 5", {"--01-04", "--01-05"}), ("3 or 5 January", {"--01-03", "--01-05"}),
                             ("January 4 & 5", {"--01-04", "--01-05"}), ("4 & 5 January", {"--01-04", "--01-05"}),
                             ("4th mar", {"--03-04"}), ("4th may", {"--05-04"})):
        for year in (" in 2028", " in the year 2028", " in '28", ", in 2028", ", in the year 2028", " In 2028"):
            assert readings(dates_and_amounts(f"Come by {written}{year}.")[0]) == read_as, (written, year)
    # A day that no calendar holds is one before such a year too, as before any year.
    for written in ("45 January", "99 March", "Version 12.45\nJanuary", "Version 260.00\nDecember"):
        assert dates_and_amounts(f"Come by {written}.")[0] == {}, written
        for year in (" 2028", " in 2028"):
            assert list(dates_and_amounts(f"Come by {written}{year}.")[0].values()) == [set()], (written, year)
    # After a full stop before in, or with a currency that touches them, such figures are read as an amount.
    assert "(January 4. In 2700 dollars and 4 January in 2700USD are read as 2,700 dollars)" in line
    for text, key in (("Pay by January 4. In 2700 dollars.", "2700 dollars"), ("Pay by 4 January in 2700USD.", "2700USD")):
        assert dates_and_amounts(text)[1] == {key: {("USD", 2700.0)}}, text
    # A third mark spaced as the second: the first of two dates with the year first is read as nothing.
    assert "(in 2027 - 01 - 03 - 2027 - 01 - 04 only the second date is read)" in line
    assert dates_and_amounts("Come by 2027 - 01 - 03 - 2027 - 01 - 04.")[0] == {"2027 - 01 - 04": {"2027-01-04"}}
    # A space before an ordinal in capitals leaves the day to be read.
    assert "JANUARY 5 TH, with a space before the ordinal, is read as JANUARY 5" in line
    assert dates_and_amounts("Renew by JANUARY 5 TH.")[0] == {"JANUARY 5": {"--01-05"}}
    # Figures with the year first before the same mark and a year: the date with its year last is the one read, unless
    # that year begins figures of its own.
    assert "(in 2026. 4. 1.2027 the date is 4. 1.2027, and in 2028/ 01 /04/2027 it is 01 /04/2027)" in line
    assert "(2027- 01- 03 - 2027-01-04 is two dates)" in line
    both = {"2027-01-04", "2027-04-01"}
    for text, read_as in (("Dated 2026. 4. 1.2027.", {"4. 1.2027": both}), ("Come by 2028/ 01 /04/2027.", {"01 /04/2027": both}),
                          ("Dated 2026 - 4 - 1 -2027.", {"4 - 1 -2027": both}), ("Dated 2026. 04. 01. 2027", {"04. 01. 2027": both}),
                          ("Come by 2027- 01- 03 - 2027-01-04.", {"2027- 01- 03": {"2027-01-03"}, "2027-01-04": {"2027-01-04"}}),
                          ("Come by 2027/ 01/ 03 /2027/01/04.", {"2027/ 01/ 03": {"2027-01-03"}, "2027/01/04": {"2027-01-04"}}),
                          ("Come by 2027- 01- 03 -2027-01-04.", {"2027- 01- 03": {"2027-01-03"}}),
                          ("Dated 2026. 4. 1.27.", {"2026. 4. 1": {"2026-04-01"}}), ("Dated 2026 .4. 1.2027.", {"2026 .4. 1": {"2026-04-01"}})):
        assert dates_and_amounts(text)[0] == read_as, text
    for written in ("$260 Australian", "260 dollars Canadian", "Canadian - dollars 260"):
        assert readings(dates_and_amounts(f"Pay {written}.")[1]) == {("USD", 260.0)}, written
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
