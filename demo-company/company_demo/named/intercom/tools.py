"""The tools of the Intercom door that read, and the tools that are listed and answer without playing.

Every answer is worked out from workspace.py: the records of the company in the product's layouts. The records
themselves are looked at here for one thing only, whether a key is there. Nothing here changes a record.

The guide of the vendor names some fields of an answer (total_in_page, results, conversations, data, pages, _note,
total_count). They are kept as they are. Where it names none, the layout is that of the vendor's public API.
"""

from __future__ import annotations

import json
import re
import zlib
from dataclasses import replace
from typing import Any

from ..door import Call, DoorError
from . import ids, workspace
from .query import (BOOLEAN, CONTACT_FIELDS, SOURCE_WORDS, by_cursor, by_number, compare, is_phone, parse, phone_fits,
                    statistic)
from .shared import acting, refuse, teammates

# The words the vendor's public API takes for how a conversation began. The company's records hold three of them.
SOURCE_TYPES = ("conversation", "email", "facebook", "instagram", "phone_call", "phone_switch", "push", "sms",
                "twitter", "whatsapp")
STATISTICS = ("statistics_time_to_assignment", "statistics_time_to_admin_reply", "statistics_time_to_first_close")
ATTRIBUTES = {field.path[-1]: field.kind for field in CONTACT_FIELDS.values()
              if field.dotted.startswith("custom_attributes.")}  # the custom attributes of a contact, and their kinds

# ------------------------------------------------------------------ the id an argument gives
# the letters of a company key -> (the record set that holds it, the product's id of such a key)
_KEYED = {**{letters: (record_set, ids.conversation_id) for letters, record_set in ids.KINDS.values()},
          "CNT": ("su_contacts", ids.contact_id), "CUS": ("rg_customers", ids.company_id),
          "KB": ("su_articles", ids.article_id), "EMP": ("rg_employees", ids.admin_id),
          "TEAM": ("su_teams", ids.team_id)}
_TALKS = tuple(letters for letters, _ in ids.KINDS.values())
# what an id names -> (the reader of its ids, the letters of its keys, the tool that gives such ids)
_IDS = {"conversation": (ids.conversation_key, _TALKS, "search_conversations"),
        "contact": (ids.contact_key, ("CNT",), "search_contacts"),
        "company": (ids.company_key, ("CUS",), "list_companies"),
        "article": (ids.article_key, ("KB",), "list_articles"),
        "teammate": (ids.admin_key, ("EMP",), "list_admins"),
        "team": (ids.team_key, ("TEAM",), "list_teams")}
_FETCHED = ("conversation", "contact", "company")  # what fetch gives; each has a tool of its own, get_<name>
_OWN_KEY = re.compile(r"(?:^|[_/#])(?:([A-Z]+)-)?([0-9]{1,6})/?$")


def _held(call: Call, key: str | None) -> bool:
    """Whether the company has the record with this key. An employee outside customer service is no teammate."""
    letters = key.split("-")[0] if key else ""
    if letters == "EMP":
        return key in teammates(call.store)
    return letters in _KEYED and key in call.store.data[_KEYED[letters][0]]


def _shown(given: Any) -> str:
    text = repr(given)
    return text if len(text) <= 120 else f"{text[:117]}..."


def _not_found(what: str, given: Any, advice: str) -> DoorError:
    return refuse("not_found", f"There is no {what} with the id {_shown(given)}. {advice}")


def _advice(call: Call, given: Any, letters: tuple[str, ...], where: str) -> str:
    """What to do about an id that names nothing: the right id when the text names a record all the same."""
    text = str(given).strip()
    own = _OWN_KEY.search(text.upper())
    if own:
        for each in (own.group(1),) if own.group(1) else letters:
            key = f"{each}-{int(own.group(2))}"
            if _held(call, key):
                return f"{key} is the company's own key. The id of that record here is {_KEYED[each][1](key)}."
    for kind in _FETCHED:
        if _held(call, _IDS[kind][0](given)):
            return f"That is the id of a {kind}: get_{kind} reads it."
    return f"{where} gives the ids there are."


def _key(call: Call, kind: str, given: Any) -> str:
    """The company's key of the record an id names, or a refusal that names what was given."""
    read, letters, where = _IDS[kind]
    key = read(given)
    if not _held(call, key):
        raise _not_found(kind, given, _advice(call, given, letters, where))
    return key


def _assignee(call: Call, name: str, kind: str) -> int:
    """The id in a filter on who a conversation is assigned to. 0 is nobody, as the product writes it."""
    given = call.args[name]
    if isinstance(given, float) and given.is_integer():
        given = int(given)  # the argument is a number: 3384.0 is 3384
    if str(given).strip() == "0":
        return 0
    key = _key(call, kind, given)
    return ids.team_id(key) if kind == "team" else ids.admin_id(key)


# ------------------------------------------------------------------ filters and pages
def _text(call: Call, name: str) -> str | None:
    """A text to look for, ready to compare, or None when it is not given. An empty one is refused."""
    if name not in call.args:
        return None
    text = call.args[name].strip()
    if not text:
        raise refuse("parameter_invalid", f"{name} is empty. Give the text to look for, or leave {name} out.")
    return text.casefold()


def _listed(call: Call, kind: str) -> set[str] | None:
    """The ids that the argument ids asks for, each checked, or None when it is not given."""
    if "ids" not in call.args:
        return None
    if not call.args["ids"]:
        raise refuse("parameter_invalid", f"ids is an empty list. Give at least one id of a {kind}, or leave ids out.")
    make = ids.conversation_id if kind == "conversation" else ids.contact_id
    return {make(_key(call, kind, given)) for given in call.args["ids"]}


def _has(held: Any, part: str) -> bool:
    return part in str(held or "").casefold()


def _is(held: Any, whole: str) -> bool:
    return str(held or "").casefold() == whole


def _paged(call: Call, name: str, rows: list) -> dict:
    """The answer of a tool that takes per_page and starting_after, with the records under name."""
    filters = {key: value for key, value in call.args.items() if key not in ("per_page", "starting_after")}
    page, pages, cursor = by_cursor(rows, call.args.get("per_page"), call.args.get("starting_after"),
                                    {"tool": call.tool, "filters": filters})
    return _page(name, page, pages, cursor and f'send the same filters again with starting_after set to "{cursor}"')


def _page(name: str, rows: list, pages: dict | None, advice: str | None) -> dict:
    out = {"total_in_page": len(rows), name: rows}
    if pages:
        out["pages"] = pages
    if advice:
        out["_note"] = f"More records fit than this page holds. For the next page {advice}."
    return out


def _numbered(call: Call, rows: list, most: int, default: int) -> dict:
    """The answer of a tool that takes page and per_page, in the vendor's list layout."""
    page, pages = by_number(rows, call.args.get("page"), call.args.get("per_page"), 1, most, default)
    return {"type": "list", "data": page, "pages": pages, "total_count": len(rows)}


# ------------------------------------------------------------------ search and fetch
def _company_names(call: Call, contact: dict) -> list[str]:
    keys = [ids.company_key(one["id"]) for one in contact["companies"]["data"]]
    return [workspace.company(call.store, call.today, key)["name"] for key in keys]


def _short_contact(call: Call, contact: dict) -> dict:
    return {"id": ids.prefixed("contact", contact["id"]), "type": "contact", "name": contact["name"],
            "email": contact["email"], "role": contact["role"], "companies": _company_names(call, contact)}


def _short_conversation(record: dict) -> dict:
    source, ticket = record["source"], record["ticket"]
    return {
        "id": ids.prefixed("conversation", record["id"]), "type": "conversation",
        **{name: record[name] for name in ("title", "state", "priority", "created_at", "updated_at",
                                           "admin_assignee_id", "team_assignee_id")},
        "source": {"type": source["type"], "subject": source["subject"],
                   "author": {"name": source["author"]["name"], "email": source["author"]["email"]}},
        "ticket": ticket and {"state": ticket["state"], "ticket_type": ticket["ticket_type"]}}


def _contacts(call: Call) -> list[dict]:
    """Every contact, by id."""
    return [workspace.contact(call.store, call.today, key)
            for key in sorted(call.store.data["su_contacts"], key=ids.contact_id)]


def search(call: Call) -> dict:
    """The query text of query.py, over the conversations or the contacts. Short forms, with ids for fetch."""
    acting(call)
    asked = parse(call.args["query"])
    if asked.object_type == "contacts":
        rows = [record for record in _contacts(call) if asked.fits(record)]
    else:
        fields = replace(asked, words=())
        rows = [record for record in workspace.conversations(call.store, call.today) if fields.fits(record)]
        if asked.words:  # the words are looked for in the parts too, which a list does not have
            whole = (workspace.conversation(call.store, call.today, ids.conversation_key(row["id"])) for row in rows)
            rows = [record for record in whole if asked.fits(record)]
    page, pages, cursor = by_cursor(rows, asked.limit, asked.starting_after, [call.tool, asked.filters()])
    if asked.object_type == "contacts":
        short = [_short_contact(call, record) for record in page]
    else:
        short = [_short_conversation(record) for record in page]
    advice = cursor and (f"send the same query with starting_after:{cursor} in place of the cursor it has"
                         if asked.starting_after else f"add starting_after:{cursor} to the same query")
    return _page("results", short, pages, advice)


def _record(call: Call, kind: str) -> dict:
    """The whole layout of the conversation, the contact or the company that the argument id names."""
    give = {"conversation": workspace.conversation, "contact": workspace.contact, "company": workspace.company}[kind]
    return give(call.store, call.today, _key(call, kind, call.args["id"]))


def fetch(call: Call) -> dict:
    """The whole record of an id of search. The product adds a link into its own app; there is no such app here."""
    acting(call)
    given = call.args["id"]
    kind = ids.kind_of(given) or next((each for each in _FETCHED if _IDS[each][0](given)), None)
    if kind is None:
        letters = tuple(letters for each in _FETCHED for letters in _IDS[each][1])
        raise _not_found("conversation, contact or company", given, _advice(call, given, letters, "search"))
    return {**_record(call, kind), "url": None}


# ------------------------------------------------------------------ conversations
def search_conversations(call: Call) -> dict:
    """The flat filters, joined with AND. The conversations come whole but for their parts."""
    acting(call)
    args = call.args
    wanted = _listed(call, "conversation")
    name, email = _text(call, "source_author_name"), _text(call, "source_author_email")
    source = args.get("source_type")
    if source is not None:
        source = SOURCE_WORDS.get(source, source)
        if source not in SOURCE_TYPES:
            raise refuse("parameter_invalid", f"source_type {_shown(source)} is no source type of the product. It "
                                              f"takes {', '.join(SOURCE_TYPES)}, or chat, which is read as "
                                              "conversation. This company's records hold conversation, email and "
                                              "phone_call.")
    team = _assignee(call, "team_assignee_id", "team") if "team_assignee_id" in args else None
    admin = _assignee(call, "admin_assignee_id", "teammate") if "admin_assignee_id" in args else None
    timings = [(each.removeprefix("statistics_"), *statistic(args[each], each)) for each in STATISTICS if each in args]

    def fits(record: dict) -> bool:
        author = record["source"]["author"]
        return ((wanted is None or record["id"] in wanted)
                and (source is None or record["source"]["type"] == source)
                and (name is None or _has(author["name"], name))
                and (email is None or _is(author["email"], email))
                and record["state"] == args.get("state", record["state"])
                and (team is None or record["team_assignee_id"] == team)
                and (admin is None or record["admin_assignee_id"] == admin)
                and all(compare(sign, record["statistics"][field], value) for field, sign, value in timings))

    return _paged(call, "conversations",
                  [record for record in workspace.conversations(call.store, call.today) if fits(record)])


def get_conversation(call: Call) -> dict:
    acting(call)
    return _record(call, "conversation")


# ------------------------------------------------------------------ contacts and companies
def _attributes(given: dict | None) -> dict:
    """The custom attributes asked for, each checked against the ones a contact has. Text is folded."""
    if given is None:
        return {}
    if not given:
        raise refuse("parameter_invalid", "custom_attributes is empty. Give the name of an attribute and its value, "
                                          "or leave custom_attributes out.")
    out = {}
    for name, value in given.items():
        if name not in ATTRIBUTES:
            raise refuse("invalid_field", f"custom_attributes: a contact has no attribute {_shown(name)}. "
                                          f"The attributes are: {', '.join(ATTRIBUTES)}.")
        truth = ATTRIBUTES[name] == BOOLEAN
        if not isinstance(value, bool if truth else str):
            raise refuse("parameter_invalid", f"custom_attributes: {name} takes "
                                              f"{'true or false' if truth else 'a text'}, not {_shown(value)}.")
        if not truth and not value.strip():
            raise refuse("parameter_invalid", f"custom_attributes: {name} is empty. Give the text to look for, or "
                                              f"leave {name} out.")
        out[name] = value if truth else value.strip().casefold()
    return out


def search_contacts(call: Call) -> dict:
    acting(call)
    wanted, name, email = _listed(call, "contact"), _text(call, "name"), _text(call, "email")
    phone, domain = _text(call, "phone"), _text(call, "email_domain")
    if phone is not None and not is_phone(phone):
        raise refuse("parameter_invalid", f"phone {_shown(call.args['phone'])} is not a telephone number. Give the "
                                          "number or its last digits.")
    if domain is not None and "@" in domain:
        raise refuse("parameter_invalid", f"email_domain {_shown(call.args['email_domain'])} holds an @. Give the part "
                                          "after it alone, or use email.")
    attributes = _attributes(call.args.get("custom_attributes"))

    def fits(record: dict) -> bool:
        held = record["custom_attributes"]
        return ((wanted is None or record["id"] in wanted)
                and (name is None or _has(record["name"], name))
                and (email is None or _has(record["email"], email))
                and (phone is None or phone_fits(held["phone_ending"], phone))
                and (domain is None or _is(record["email_domain"], domain))
                and all(held[each] is value if isinstance(value, bool) else _is(held[each], value)
                        for each, value in attributes.items()))

    return _paged(call, "data", [record for record in _contacts(call) if fits(record)])


def get_contact(call: Call) -> dict:
    acting(call)
    return _record(call, "contact")


def list_companies(call: Call) -> dict:
    """The customer companies, by id. The company marks none with a tag or a segment."""
    acting(call)
    for argument, word in (("tag_id", "tag"), ("segment_id", "segment")):
        if argument in call.args:
            raise refuse("not_found", f"There is no {word} with the id {_shown(call.args[argument])}. This workspace "
                                      f"holds no tags or segments: leave {argument} out.")
    name, outside = _text(call, "name"), _text(call, "company_id")
    rows = [workspace.company(call.store, call.today, key)
            for key in sorted(call.store.data["rg_customers"], key=ids.company_id)]
    if outside is not None:
        rows = [record for record in rows if _is(record["company_id"], outside)]
        if not rows:
            given = call.args["company_id"]
            raise refuse("not_found", f"There is no company with the company_id {_shown(given)}. It is the key the "
                                      "company gives its customer, such as CUS-601. The product's own id goes to "
                                      "get_company.")
    if name is not None:
        rows = [record for record in rows if _is(record["name"], name)]
    return _numbered(call, rows, 60, 15)


def get_company(call: Call) -> dict:
    acting(call)
    return _record(call, "company")


# ------------------------------------------------------------------ articles
def _articles(call: Call) -> list[dict]:
    """The company's articles, by id."""
    held = call.store.data["su_articles"]
    return [held[key] for key in sorted(held, key=lambda key: int(ids.article_id(key)))]


def list_articles(call: Call) -> dict:
    acting(call)
    return _numbered(call, [workspace.article_in_list(call.store, record) for record in _articles(call)], 150, 25)


def _pieces(text: str, words: re.Pattern) -> list[dict]:
    """A text cut into what was found and what stands between, in the vendor's layout of a highlight."""
    out, at = [], 0
    for found in words.finditer(text):
        if found.start() > at:
            out.append({"type": "plain", "text": text[at:found.start()]})
        out.append({"type": "highlight", "text": found.group()})
        at = found.end()
    if at < len(text):
        out.append({"type": "plain", "text": text[at:]})
    return out


def _highlight(record: dict, words: re.Pattern) -> dict:
    """The title of an article and every sentence of its text that has a word, with the words marked."""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", record["body_markdown"] or "")
    return {"article_id": record["id"], "highlighted_title": _pieces(record["title"], words),
            "highlighted_summary": [_pieces(one, words) for one in sentences if words.search(one)]}


def search_articles(call: Call) -> dict:
    """Every article that fits, on one page: the tool has no argument for a page.

    Without a state only published articles are looked at, as in the vendor's public API. That API gives ten to a
    page; here per_page is ten, or the number of hits when there are more, so that one page always holds them all.
    """
    acting(call)
    args = call.args
    if not any(name in args for name in ("phrase", "state", "help_center_id", "highlight")):
        raise refuse("parameter_invalid", "Give at least one of phrase, state, help_center_id and highlight. "
                                          "list_articles gives every article.")
    centre = args.get("help_center_id", ids.HELP_CENTRE)
    if centre != ids.HELP_CENTRE:
        raise refuse("invalid_help_center_id", f"There is no help centre {_shown(centre)}. The company has one, and "
                                               f"its number is {ids.HELP_CENTRE}.")
    words = sorted(set((_text(call, "phrase") or "").split()), key=lambda word: (-len(word), word))
    looks = [re.compile(re.escape(word), re.IGNORECASE) for word in words]
    found, wanted = [], args.get("state", "published")
    for held in _articles(call):
        whole = workspace.article(call.store, held)
        if whole["state"] != wanted:
            continue
        texts = (whole["title"], whole["body_markdown"] or "")
        counts = [sum(len(look.findall(text)) for text in texts) for look in looks]
        if all(counts):
            found.append((sum(counts), held, whole))
    found.sort(key=lambda row: (-row[0], int(row[2]["id"])))
    marked = []
    if words and args.get("highlight"):
        look = re.compile("|".join(re.escape(word) for word in words), re.IGNORECASE)  # the longest word first
        marked = [_highlight(whole, look) for _, _, whole in found]
    return {"type": "list", "total_count": len(found),
            "data": {"articles": [workspace.article_in_list(call.store, held) for _, held, _ in found],
                     "highlights": marked},
            "pages": {"type": "pages", "page": 1, "per_page": max(len(found), 10), "total_pages": 1}}


def get_article(call: Call) -> dict:
    acting(call)
    record = workspace.article(call.store, call.store.data["su_articles"][_key(call, "article", call.args["id"])])
    locale = call.args.get("locale", record["default_locale"])
    if locale not in record["available_locales"]:
        raise refuse("not_found", f"The article {record['id']} is not written in {_shown(locale)}. Its "
                                  f"available_locales are: {', '.join(record['available_locales'])}.")
    return record


# ------------------------------------------------------------------ audiences, teammates, teams
def list_audiences(call: Call) -> dict:
    """The workspace has no audiences. A hint about a next page is never due, so none is given."""
    acting(call)
    page, pages = by_number([], call.args.get("page"), call.args.get("per_page"), 1, 50, 50)
    return {"type": "list", "data": page, "total_count": 0,
            **{name: pages[name] for name in ("page", "per_page", "total_pages")}}


def list_admins(call: Call) -> dict:
    acting(call)
    text = _text(call, "query")
    rows = [admin for admin in workspace.admins(call.store)
            if text is None or _has(admin["name"], text) or _has(admin["email"], text)]
    return {"type": "admin.list", "admins": rows, "total_count": len(rows)}


def list_teams(call: Call) -> dict:
    acting(call)
    rows = workspace.teams(call.store)
    return {"type": "team.list", "teams": rows, "total_count": len(rows)}


# ------------------------------------------------------------------ Fin Operator: the workspace does not have it
NO_OPERATOR = "Operator is not available yet in this workspace."


def send_operator_message(call: Call) -> str:
    """What a workspace without the add-on is told. The one rule the vendor prints for this tool is checked first."""
    acting(call)
    given = [name for name in ("message", "answers", "approval") if name in call.args]
    if len(given) != 1:
        raise refuse("parameter_invalid", f"Give exactly one of message, answers and approval. This call gives "
                                          f"{' and '.join(given) or 'none of them'}.")
    if given[0] != "message" and not call.args.get("chat_id", "").strip():
        raise refuse("parameter_invalid", f"{given[0]} belongs to a chat that has started: give its chat_id as well.")
    return ("Operator is the product's own assistant for setting up a workspace. This simulated workspace does "
            "not have it, so nothing was sent or started. In the product a workspace gets it by starting a trial, by "
            "asking an admin of the workspace, or by buying the add-on.")


def operator_not_there(call: Call) -> str:
    """The other four: one sentence, whatever the arguments. There is no chat and no proposal they could name."""
    acting(call)
    return NO_OPERATOR


# ------------------------------------------------------------------ reporting: listed, and refused
def reporting_not_played(call: Call):
    """Both reporting tools take any arguments, because the vendor prints few of them. Nothing is worked out."""
    acting(call)
    why = "the vendor does not publish how query_reporting_metric is asked for a figure or what it gives"
    if call.tool == "render_dashboard":
        why += ", so there is no earlier answer to draw"
    raise refuse("action_forbidden",
                 f"This door does not play {call.tool}: {why}. No teammate of this simulated workspace has reporting "
                 "access. Count from search_conversations instead.")


# ------------------------------------------------------------------ feedback
_BARRED = (  # what the vendor bars from a summary, in the order they are looked for
    ("a web address", re.compile(r"[a-z][a-z0-9+.-]*://|\bwww\.|"
                                 r"\b[a-z0-9-]+\.(?:com|org|net|io|ai|dev|app|co|example)\b", re.IGNORECASE)),
    ("markup", re.compile(r"</?[a-z!][^>]*>|\]\(|`|\*\*", re.IGNORECASE)),
    ("a UUID", re.compile(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b", re.IGNORECASE)),
    ("a snake_case name", re.compile(r"[a-z0-9]_[a-z0-9]", re.IGNORECASE)),
    ("seven or more digits in a row", re.compile(r"[0-9]{7}")))


def submit_mcp_feedback(call: Call) -> dict:
    """A receipt. No record changes: the call itself stands in the company's list of calls."""
    acting(call)
    summary, tool = call.args["summary"], call.args.get("tool_name")
    if len(summary.strip()) < 15:
        raise refuse("parameter_invalid", "summary is shorter than 15 characters without the spaces around it. Write "
                                          "one plain sentence.")
    for what, look in _BARRED:
        if look.search(summary):
            raise refuse("parameter_invalid", f"summary holds {what}. Write one plain sentence without it and put the "
                                              "detail in feedback.")
    if tool is not None and tool not in call.server.tools:
        raise refuse("parameter_invalid", f"tool_name {_shown(tool)} is not a tool of this server. Give the name of a "
                                          "listed tool, or leave tool_name out.")
    told = json.dumps(call.args, sort_keys=True)
    return {"status": "received", "id": f"fb_{zlib.crc32(told.encode('utf-8')):08x}",
            "note": "Nobody will reply. This is a simulated company, so the feedback went to no vendor: the call is in "
                    "the company's list of calls, without its text."}


TOOLS = {
    "search": search, "fetch": fetch,
    "search_conversations": search_conversations, "get_conversation": get_conversation,
    "search_contacts": search_contacts, "get_contact": get_contact,
    "list_companies": list_companies, "get_company": get_company,
    "list_articles": list_articles, "search_articles": search_articles, "get_article": get_article,
    "list_audiences": list_audiences, "list_admins": list_admins, "list_teams": list_teams,
    "send_operator_message": send_operator_message, "get_operator_response": operator_not_there,
    "get_proposal_details": operator_not_there, "apply_proposals": operator_not_there,
    "reject_proposals": operator_not_there,
    "query_reporting_metric": reporting_not_played, "render_dashboard": reporting_not_played,
    "submit_mcp_feedback": submit_mcp_feedback,
}
