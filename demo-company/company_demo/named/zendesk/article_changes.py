"""The four routes of the Zendesk door that change the help centre: CreateArticle, both spellings of UpdateArticle, and
UpdateTranslation.

Each takes the same path: find what the address names, read the whole body, refuse it with all its faults in one answer,
write, and read the record back from the store. The writing stands in support_records.py, which every door on the support
records uses. Nothing here sets a key of a record. A call that is refused has written nothing and has drawn no number,
and neither has an update that holds only what the article already has.

An article itself has one thing to change here, its section. Its title, its text and its draft mark belong to the
translation, as in the product. The company holds one time of change for them all.
"""

from __future__ import annotations

from ..support_records import change_article, make_article
from . import ids, people
from .bodies import card_number, no_place, told
from .helpcentre import ONLY, article, article_named, section_named, section_of, topics_of, translation
from .shared import LOCALE, acting, as_text, clean, help_centre, teammates

# What the product keeps and the company has no place for, each with the one value that passes: it is what the answers
# show, so a caller may send it back.
NOT_KEPT = {"position": 0, "promoted": False, "comments_disabled": True, "outdated": False, "label_names": [],
            "content_tag_ids": [], "user_segment_ids": [], "translations": []}


class Faults:
    """Everything that is wrong with one body: the sentences of each field, in the form that help_centre() takes."""

    def __init__(self):
        self.details: dict[str, list[str]] = {}

    def add(self, name: str, sentence: str) -> None:
        self.details.setdefault(name, []).append(sentence)

    def stop(self, call) -> None:
        """Refuse the call when anything was wrong."""
        if self.details:
            raise help_centre(call, self.details)


# ------------------------------------------------------------------ the fields
def _title(faults: Faults, sent: dict) -> str:
    """The title as it was sent, without the spaces at its ends and without control signs."""
    text = clean(sent.get("title", "")).strip()
    wrong = card_number(text) if text else "An article needs a title."
    if wrong:
        faults.add("title", wrong)
    return text


def _text(faults: Faults, sent: dict) -> str:
    """The plain text of a body. A body that is left out, or that holds nothing but tags, is an empty text."""
    given = sent.get("body", "")
    text = as_text(given)
    card = card_number(text, given)
    if card:
        faults.add("body", card)
    return text


def _author(call, faults: Faults, sent: dict, user: str) -> str:
    """Who wrote a new article: an employee of customer service, the caller when nobody is named."""
    if "author_id" not in sent:
        return user
    key = ids.user_key(call.store, sent["author_id"])
    if key not in teammates(call.store):
        faults.add("author_id", f"There is no employee {told(call, sent['author_id'])}.")
    return key


def _language(faults: Faults, sent: dict) -> None:
    if sent.get("locale", LOCALE) != LOCALE:
        faults.add("locale", ONLY)


def _same_for_all(call, faults: Faults, sent: dict) -> None:
    """The fields that have one value on every article here, and pass with that one."""
    if sent.get("permission_group_id", ids.PERMISSION_GROUP) != ids.PERMISSION_GROUP:
        faults.add("permission_group_id", f"There is no permission group {told(call, sent['permission_group_id'])}.")
    if sent.get("user_segment_id") is not None:
        faults.add("user_segment_id", "There are no user segments. Every article is for everyone.")
    for name, passes in NOT_KEPT.items():
        if sent.get(name, passes) != passes:
            faults.add(name, no_place(name))


# ------------------------------------------------------------------ the routes
def create_article(call):
    """A new article in the section of the address. It is published unless draft is true."""
    user, section, sent, faults = acting(call), section_named(call), call.body["article"], Faults()
    title, text = _title(faults, sent), _text(faults, sent)
    if "locale" not in sent:
        faults.add("locale", f"Send locale: {LOCALE}.")
    _language(faults, sent)
    owner = _author(call, faults, sent, user)
    if sent.get("section_id", ids.section_id(section)) != ids.section_id(section):
        faults.add("section_id", f"The address names section {ids.section_id(section)}.")
    _same_for_all(call, faults, sent)
    if call.body.get("notify_subscribers"):
        faults.add("notify_subscribers", "This door sends no mail.")
    faults.stop(call)  # nothing is refused from here on
    record = make_article(call.store, call.today, user, owner, title, text, topics_of(section), not sent.get("draft", False))
    return {"article": article(call, record["id"])}


def update_article(call):
    """Move an article to another section. The one it stands in is no change, whatever other topics it is filed under."""
    user, record, sent, faults = acting(call), article_named(call), call.body["article"], Faults()
    section = section_of(record)
    if "section_id" in sent:
        section = ids.section_key(call.store, sent["section_id"])
        if section is None:
            faults.add("section_id", f"There is no section {told(call, sent['section_id'])}.")
    if "author_id" in sent and sent["author_id"] != people.user_ref(call.store, record["owner_id"]):
        faults.add("author_id", "The author of an article cannot be changed here.")
    _same_for_all(call, faults, sent)
    faults.stop(call)
    if section != section_of(record):
        change_article(call.store, call.today, user, record, {"topics": topics_of(section)})
    return {"article": article(call, record["id"])}


def update_translation(call):
    """The title, the text and the draft mark of an article. Only what differs from the record is written."""
    user, record, sent, faults = acting(call), article_named(call), call.body["translation"], Faults()
    asked = {}
    if "title" in sent:
        asked["title"] = _title(faults, sent)
    if "body" in sent:
        asked["text"] = _text(faults, sent)
    if "draft" in sent:
        asked["published"] = not sent["draft"]
    _language(faults, sent)
    _same_for_all(call, faults, sent)
    faults.stop(call)
    fields = {key: value for key, value in asked.items() if value != record[key]}
    if fields:
        change_article(call.store, call.today, user, record, fields)
    return {"translation": translation(call, record["id"])}


# one function for both spellings of the address, with the language and without
ROUTES = {"CreateArticle": create_article, **dict.fromkeys(("UpdateArticle", "UpdateArticleByLocale"), update_article),
          "UpdateTranslation": update_translation}
