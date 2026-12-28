"""The help centre of the Zendesk door: articles, their one translation, sections, the category, and what the door
supplies so that the product's own rules hold.

An article is a help article of the company, a section one of its help topics. The product wants every article in a
section, every section in a category and a permission group on every article. The company files many articles under no
topic and holds nothing above its topics, so the door supplies one section, one category and one permission group. Their
names say that they are the door's. There is one language.

The first half makes the records and part two reads its answers back with them; the second half holds the routes.
"""

from __future__ import annotations

from . import ids, people
from .paging import page_of, sorted_as_asked, text_key, whole_list
from .shared import LOCALE, administrator, as_html, bad_value, not_found, unix, when

ARTICLES, TOPICS = "su_articles", "su_topics"
# What a caller can change, by the product's field, and the company's key that holds it. An article itself has its
# section alone: its title, text and draft mark belong to the translation. draft is the opposite of published.
CHANGEABLE = {"article": {"section_id": "topics"},
              "translation": {"title": "title", "body": "text", "draft": "published"}}


# ------------------------------------------------------------------ what belongs to what
def section_of(record: dict) -> str:
    """The section an article stands in: the key of its first topic, or the door's own section where it has none."""
    return next(iter(record.get("topics") or []), ids.OWN_SECTION)


def topics_of(section_key: str) -> list[str]:
    """What an article in this section holds under topics: the other way round of section_of."""
    return [] if section_key == ids.OWN_SECTION else [section_key]


def articles(store) -> list[dict]:
    """The company's records of all articles, by id. Drafts are among them: the door acts as an employee."""
    return sorted(store.data[ARTICLES].values(), key=lambda record: ids.article_id(record["id"]))


def sections(store) -> list[str]:
    """The keys of all sections, by id: the help topics, then the door's own."""
    return sorted([*store.data[TOPICS], ids.OWN_SECTION], key=ids.section_id)


def updated_at(record: dict) -> str | None:
    """The later of the last change and the last review. A review has a date alone, which is its midnight."""
    return max((held for held in (record.get("changed_at"), record.get("reviewed_on")) if held), key=unix, default=None)


# ------------------------------------------------------------------ the records
def _address(call, rest: str) -> str:
    return call.link(f"/api/v2/help_center/{rest}.json")


def _text_of(record: dict) -> dict:
    """What an article and its translation say alike."""
    return {
        "html_url": None, "title": record["title"], "body": as_html(record["text"]), "locale": LOCALE,
        "draft": not record["published"], "outdated": False, "created_at": when(record.get("created_at")),
        "updated_at": when(updated_at(record))}


def article(call, key: str) -> dict:
    """The full form of an article."""
    record, ident = call.store.data[ARTICLES][key], ids.article_id(key)
    return {
        "id": ident, "url": _address(call, f"{LOCALE}/articles/{ident}"), **_text_of(record), "source_locale": LOCALE,
        "author_id": people.user_ref(call.store, record["owner_id"]), "section_id": ids.section_id(section_of(record)),
        "permission_group_id": ids.PERMISSION_GROUP, "user_segment_id": None, "user_segment_ids": [], "label_names": [],
        "content_tag_ids": [], "outdated_locales": [], "promoted": False, "position": 0, "comments_disabled": True,
        "vote_count": None, "vote_sum": None, "upvote_count": None, "downvote_count": None,
        "edited_at": when(record.get("changed_at"))}


def translation(call, key: str) -> dict:
    """The full form of the one translation of the article with this key."""
    store, article_id = call.store, ids.article_id(key)
    record = store.data[ARTICLES][key]
    return {
        "id": ids.translation_id(key), "url": _address(call, f"articles/{article_id}/translations/{LOCALE}"),
        **_text_of(record), "source_id": article_id, "source_type": "Article",
        "created_by_id": people.user_ref(store, record.get("created_by")),
        "updated_by_id": people.user_ref(store, record.get("changed_by"))}


def section(call, key: str) -> dict:
    """The full form of a section: a help topic, or the door's own for ids.OWN_SECTION."""
    ident, own = ids.section_id(key), key == ids.OWN_SECTION
    return {
        "id": ident, "url": _address(call, f"{LOCALE}/sections/{ident}"), "html_url": None,
        "name": "Not filed under a topic (section of this door)" if own else call.store.data[TOPICS][key]["title"],
        "description": "Supplied by the door for articles the company files under no topic." if own else key,
        "locale": LOCALE, "source_locale": LOCALE, "category_id": ids.CATEGORY, "parent_section_id": None,
        "position": section_position(key), "theme_template": None, "outdated": False, "created_at": None,
        "updated_at": None}


def section_position(key: str) -> int:
    """The number of the topic. The door's own section stands behind them all."""
    return 1000 if key == ids.OWN_SECTION else ids.topic_number(key)


def category(call) -> dict:
    """The one category."""
    return {
        "id": ids.CATEGORY, "url": _address(call, f"{LOCALE}/categories/{ids.CATEGORY}"), "html_url": None,
        "name": "Help centre (category of this door)",
        "description": "Supplied by the door: the company has help topics and nothing above them.",
        "locale": LOCALE, "source_locale": LOCALE, "position": 0, "outdated": False, "created_at": None,
        "updated_at": None}


def permission_group() -> dict:
    """The one permission group."""
    return {"id": ids.PERMISSION_GROUP, "name": "Everyone who writes articles (group of this door)", "edit": [],
            "publish": [], "built_in": True, "created_at": None, "updated_at": None}


# ------------------------------------------------------------------ side data
def _side_data_of_articles(call, records: list[dict], names: list) -> dict:
    """Beside articles: their authors, their sections and the category. translations stand inside each article."""
    writers = [record["owner_id"] for record in records if people.is_user(call.store, record["owner_id"])]
    out = people.beside(call, [name for name in names if name == "users"], {"users": writers})
    if "sections" in names:
        out["sections"] = [section(call, key) for key in sorted({section_of(record) for record in records}, key=ids.section_id)]
    return {**out, **_the_category(call, records, names)}


def _the_category(call, records: list, names: list) -> dict:
    return {"categories": [category(call)] if records else []} if "categories" in names else {}


def _shown(call, record: dict, names: list) -> dict:
    """An article with what include puts inside it."""
    key = record["id"]
    return {**article(call, key), **({"translations": [translation(call, key)]} if "translations" in names else {})}


# ------------------------------------------------------------------ what an address names
def _language(call) -> None:
    """The language of the path, and of the parameter on the lists that take one, is the only one there is."""
    for held in (call.path.get("locale"), call.query.get("locale")):
        if held not in (None, LOCALE):
            raise not_found(call, f"The help centre has {LOCALE} only.")


def article_named(call) -> dict:
    """The company's record of the article that the path names, in the language it names."""
    _language(call)
    key = ids.article_key(call.store, call.path["article_id"])
    if key is None:
        raise not_found(call, f"There is no article with the id {call.path['article_id']}.")
    return call.store.data[ARTICLES][key]


def section_named(call) -> str:
    """The key of the section that the path names, in the language it names."""
    _language(call)
    key = ids.section_key(call.store, call.path["section_id"])
    if key is None:
        raise not_found(call, f"There is no section with the id {call.path['section_id']}.")
    return key


def _asked(call) -> list:
    return call.query.get("include") or []


# ------------------------------------------------------------------ the routes: articles
def _list_of_articles(call, rows: list[dict]):
    query, names = call.query, _asked(call)
    column = query.get("sort_by")
    if column in ("title", "edited_at") and "locale" not in call.path and "locale" not in query:
        raise bad_value(call, "sort_by", column,
                        f"Parameter sort_by takes {column} only with a language. Send locale={LOCALE} with it.")
    if "label_names" in query:  # the company keeps no labels, so no article carries one
        rows = []
    if "start_time" in query:
        rows = [record for record in rows if (unix(updated_at(record)) or 0) >= query["start_time"]]
    by = {"position": lambda record: 0, "title": lambda record: text_key(record["title"]),
          "created_at": lambda record: unix(record.get("created_at")), "updated_at": lambda record: unix(updated_at(record)),
          "edited_at": lambda record: unix(record.get("changed_at"))}
    rows = sorted_as_asked(call, rows, by, lambda record: ids.article_id(record["id"]), alone="position")
    return page_of(call, rows, "articles", lambda record: _shown(call, record, names),
                   lambda shown: _side_data_of_articles(call, shown, names), last=True)


def list_articles(call):
    _language(call)
    return _list_of_articles(call, articles(call.store))


def list_articles_in_section(call):
    key = section_named(call)
    return _list_of_articles(call, [record for record in articles(call.store) if section_of(record) == key])


def show_article(call):
    record, names = article_named(call), _asked(call)
    return {"article": _shown(call, record, names), **_side_data_of_articles(call, [record], names)}


# ------------------------------------------------------------------ the routes: translations and languages
def list_translations(call):
    """One for every article, so draft, outdated and locales show it or leave it out."""
    record, query = article_named(call), call.query
    shown = (LOCALE in query.get("locales", [LOCALE]) and not query.get("outdated", False)
             and query.get("draft") in (None, not record["published"]))
    rows = sorted_as_asked(call, [record["id"]] if shown else [], {}, ids.translation_id)
    return page_of(call, rows, "translations", lambda key: translation(call, key), last=True)


def show_translation(call):
    return {"translation": translation(call, article_named(call)["id"])}


def list_locales(call):
    return {"locales": [LOCALE], "default_locale": LOCALE}


# ------------------------------------------------------------------ the routes: sections and categories
def list_sections(call):
    _language(call)
    by = {"position": section_position, "created_at": lambda key: None, "updated_at": lambda key: None}
    rows = sorted_as_asked(call, sections(call.store), by, ids.section_id, alone="position")
    return page_of(call, rows, "sections", lambda key: section(call, key),
                   lambda shown: _the_category(call, shown, _asked(call)), last=True)


def show_section(call):
    return {"section": section(call, section_named(call))}


def list_categories(call):
    _language(call)
    by = {"position": lambda ident: 0, "created_at": lambda ident: None, "updated_at": lambda ident: None}
    rows = sorted_as_asked(call, [ids.CATEGORY], by, lambda ident: ident, alone="position")
    return page_of(call, rows, "categories", lambda ident: category(call), last=True)


def show_category(call):
    _language(call)
    if call.path["category_id"] != ids.CATEGORY:
        raise not_found(call, f"There is no category with the id {call.path['category_id']}.")
    return {"category": category(call)}


# ------------------------------------------------------------------ the routes: who may write and who may read
def list_permission_groups(call):
    administrator(call)
    return whole_list("permission_groups", [permission_group()])


def list_user_segments(call):
    """No segment is kept: every article is for everyone."""
    return page_of(call, sorted_as_asked(call, [], {}, lambda ident: ident), "user_segments", lambda ident: {}, last=True)
