"""The text of a request body, in every system: a text that shows nothing is an empty one, and a text of paragraphs keeps
the full-width indent of its first paragraph."""
import pytest

import test_finance
import test_legal
import test_marketing
import test_office
import test_procurement
import test_service
from change_helpers import held, made, refused
from china_company.systems.text_shared import is_blank
from conftest import H

SAVES = {
    "/finance/claims/BXD-5101/reviews": (test_finance, ("summary",)),
    "/legal/contracts/LCC-3101/reviews": (test_legal, ("summary",)),
    "/marketing/copies/LCM-8101/reviews": (test_marketing, ("summary", "checked")),
    "/office/documents/GWD-4101/checks": (test_office, ("summary", "corrected")),
    "/procurement/bids/LCB-6201/reviews": (test_procurement, ("summary",)),
    "/service/tickets/LCK-7101/reviews": (test_service, ("summary", "reply_draft")),
}
UNSEEN = ("\u200b", "\u200b\u200b", " \u2060\u3000", "\ufeff", "\u00ad", "\u3164", "\u2800", "\ufe0f")
INDENTED = "\u3000\u3000第一段。\n\u3000\u3000第二段。"


@pytest.mark.parametrize("path", SAVES)
def test_a_text_of_paragraphs_keeps_the_indent_of_its_first_paragraph(client, path):
    module, fields = SAVES[path]
    for field in fields:
        for sent, kept in ((INDENTED, INDENTED), (f"\n {INDENTED} \n", INDENTED), ("  第一段。 ", "第一段。"),
                           ("\u3000\u3000", ""), ("\u200b", "")):
            draft = made(client, path, {**module.good_body(), field: sent})["draft"]
            assert draft.get(field, "") == kept, (field, repr(sent))
    assert client.get(path, headers=H).json()["count"] == 5 * len(fields)


@pytest.mark.parametrize("path", SAVES)
def test_a_required_text_that_shows_nothing_is_refused(client, store, path):
    body = SAVES[path][0].good_body()
    before = held(store)
    for unseen in UNSEEN:
        for field in body["rows"][0]:
            if field in ("source", "rule", "wording", "rule_text") and field != next(iter(body["rows"][0])):
                continue
            rows = [{**body["rows"][0], field: unseen}]
            refused(client, store, path, {**body, "rows": rows}, 422, field)
        for field in ("record", "quote", "finding"):
            finding = {"record": "x", "quote": "x", "mark": "无需提示", "finding": "x", field: unseen}
            refused(client, store, path, {**body, "findings": [finding]}, 422, field)
    assert held(store) == before
    assert made(client, path, {**body, "drafted_by": "\u200b"})["draft"]["drafted_by"] == "agent"


def test_the_reply_to_the_counterparty_and_the_question_to_a_supplier_keep_their_indent(client):
    review = {**test_legal.good_body(), "findings": []}
    made(client, "/legal/contracts/LCC-3101/reviews", review)
    draft = made(client, "/legal/contracts/LCC-3101/replies", {"review_version": 1, "cover": INDENTED})["draft"]
    assert draft["cover"] == INDENTED
    made(client, "/procurement/bids/LCB-6203/reviews", {**test_procurement.good_body(), "findings": []})
    letter = client.get("/procurement/bids/LCB-6203", headers=H).json()["sections"][0]["text"]
    question = {"rule": "ZBR-5", "quote": letter[:8], "asks_for": "确认以哪一处为准", "question": INDENTED}
    draft = made(client, "/procurement/bids/LCB-6203/clarifications", {"review_version": 1, "questions": [question]})["draft"]
    assert draft["questions"][0]["question"] == INDENTED and draft["questions"][0]["quote"] == letter[:8]


def test_a_reply_goes_to_the_customer_with_the_indent_it_was_saved_with(client):
    made(client, "/service/tickets/LCK-7101/reviews", {**test_service.good_body(), "findings": [], "reply_draft": INDENTED})
    sent = made(client, "/service/tickets/LCK-7101/replies", {"review_version": 1, "sent_by": "LCE-1802", "clock": "23:00"})
    assert sent["reply"]["text"] == INDENTED


def test_a_half_emoji_is_no_blank_and_a_whole_one_is_a_text():
    assert not is_blank("\ud83d") and not is_blank("\U0001f600") and is_blank("") and is_blank("\u200b \u3000")
