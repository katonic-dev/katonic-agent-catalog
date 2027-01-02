"""What the search of the Zendesk door refuses. A term is served or the whole search is refused with the term named: each
sentence is written out here."""

import json

import pytest
from fastapi.testclient import TestClient

from conftest import create_app, make_env
from named_key_outside import SHORT, with_a_short_key
from named_zendesk_second import get, last, tool

TOOL = "C_zendesk-public-api_list_search_results"


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    return app.state.ctx.store


@pytest.fixture()
def client(app, store):
    return TestClient(app)


QUOTES = "quotes stand around a whole phrase or a whole value."
STAR_IN_A_WORD = "* is served only at the end of a keyword's value, such as subject:deliv*."
STAR_WITHIN = "* is served only at the end of a value, behind a letter or a digit."
BRACKETS = "brackets are not served. Terms are joined by and; give a keyword twice for or."
JOINED = ("is not served. Terms are joined by and; give a keyword twice for or, and put a minus before a term that must not "
          "hold.")
NO_TEXT = "holds no letter and no digit to look for."
LOOK = "Put the term in quotes to look for the text."
WHOLE = "takes a whole value, without *."
NO_DATE = ("holds no date the search reads. Send a day (2026-11-28), a time with its zone (2026-11-28T10:00:00Z; in an address "
           "the + of a zone is %2B), or behind < or > a span back from now (4hours, 30days).")
SPAN = "a span takes < and > only. created>4hours is less than 4 hours ago."
STATUSES = "status takes new, open, pending, hold, solved, closed."
KEY = "is a key of the company, and"
FIELDS = "the search does not look at the fields of users and organizations. Their lists show them."

UNREADABLE = {
    '"late delivery': "The query has an open quote. Close it with a second one.",
    'subject:"late': "The query has an open quote. Close it with a second one.",
    "   ": "The query holds no term. Send a word, or a keyword with a value such as type:ticket.",
    " ".join(["valve"] * 65): "The query holds 65 terms. It takes 64 at most.",
    "status:": "status: has no value. Write the value right behind :, without a space.",
    "status: open": "status: has no value. Write the value right behind :, without a space.",
    "created>= 2026-11-28": "created>= has no value. Write the value right behind >=, without a space.",
    'status:""': 'status:"" has no value. Write the value right behind :, without a space.',
    "status :open": ":open has no keyword. Write the keyword right before :, without a space.",
    **{text: f"{text}: this is no keyword. {LOOK}" for text in ("re-do:it", "--status:new", "a/b<c")},
    **{text: f"{text}: this is no keyword of this search. {LOOK}" for text in ("10:30", "colour:red", "assignee_id:2003384")},
    "category:delivery": "category:delivery: this is no keyword of this search. Use custom_field_5000101, or put the term in "
                         "quotes to look for the text.",
    "valve " * 1666 + "valves": "Parameter query holds 10,002 characters. It takes 10,000 at most.",
    "val*": f"val*: {STAR_IN_A_WORD}", '"late del*"': f'"late del*": {STAR_IN_A_WORD}', "*": f"*: {STAR_IN_A_WORD}",
    "subject:de*y": f"subject:de*y: {STAR_WITHIN}", "subject:*": f"subject:*: {STAR_WITHIN}",
    "email:hester*@brightwell-plumbing.example": f"email:hester*@brightwell-plumbing.example: {STAR_WITHIN}",
    "(status:new status:open)": f"(status:new: {BRACKETS}", "valve(s)": f"valve(s): {BRACKETS}",
    "status:new OR status:open": f"OR {JOINED}", "valve AND leak": f"AND {JOINED}", "NOT valve": f"NOT {JOINED}",
    "-": f"- {NO_TEXT}", "...": f"... {NO_TEXT}", '""': f'"" {NO_TEXT}', "subject:...": f"subject:... {NO_TEXT}",
    'subject:"-*"': f'subject:"-*" {NO_TEXT}', "assignee:?": f"assignee:? {NO_TEXT}", "fieldvalue:--": f"fieldvalue:-- {NO_TEXT}",
    'late"delivery"': f'late"delivery": {QUOTES}', 'subject:"late"ly': f'subject:"late"ly: {QUOTES}',
    'subject:very"late"': f'subject:very"late": {QUOTES}'}

BAD_VALUES = {
    "type:article": "type:article: type takes ticket, user, organization, group.", "status:waiting": f"status:waiting: {STATUSES}",
    "status<done": f"status<done: {STATUSES}", "status:op*": f"status:op*: {STATUSES}", "status:none": f"status:none: {STATUSES}",
    "priority:top": "priority:top: priority takes low, normal, high, urgent.",
    "via:email": "via:email: via takes web, mail, chat, phone_call_inbound.",
    "role:owner": "role:owner: role takes end-user, agent, admin.",
    "email:hester": "email:hester: email takes a whole address, or none.",
    "email:hester.lanyon@bright*": f"email:hester.lanyon@bright*: email {WHOLE}",
    "requester:hester.lanyon@bright*": f"requester:hester.lanyon@bright*: requester {WHOLE}",
    "tags:vi*": f"tags:vi*: tags {WHOLE}", "external_id:CNT-26*": f"external_id:CNT-26*: external_id {WHOLE}",
    "commenter:none": "commenter:none: commenter takes no none. Every ticket has a comment.",
    "assignee:EMP-3384": f"assignee:EMP-3384: EMP-3384 {KEY} assignee takes an id or a name. Its id is 2003384.",
    "requester:cnt-2601": f"requester:cnt-2601: CNT-2601 {KEY} requester takes an id or a name. Its id is 1002601.",
    "submitter:EMP-3384": f"submitter:EMP-3384: EMP-3384 {KEY} submitter takes an id or a name. Its id is 2003384.",
    'commenter:"EMP-3384"': f'commenter:"EMP-3384": EMP-3384 {KEY} commenter takes an id or a name. Its id is 2003384.',
    "group:TEAM-2": f"group:TEAM-2: TEAM-2 {KEY} group takes an id or a name. Its id is 4000002.",
    "organization:CUS-601": f"organization:CUS-601: CUS-601 {KEY} organization takes an id or a name. Its id is 3000601.",
    "assignee:EMP-1": f"assignee:EMP-1: EMP-1 {KEY} assignee takes an id or a name. No user, organization or group has it.",
    "custom_field_5000102:huge": "custom_field_5000102:huge: custom_field_5000102 takes a_safety_risk, a_site_stopped, one_order, "
                                 "a_question.",
    "custom_field_5000999:x": "custom_field_5000999:x: there is no ticket field with this id.",
    "custom_field_x:x": "custom_field_x:x: there is no ticket field with this id.",
    f"custom_field_{'9' * 60}:x": f"custom_field_{'9' * 60}:x: there is no ticket field with this id.",
    "custom_field_5000002:open": "custom_field_5000002:open: this field is the product's own. Use the keyword status.",
    **{text: f"{text}: {text.split('<')[0].split('>')[0]} takes : only." for text in (
        "type<ticket", "assignee<2003384", "requester>5", "submitter>=5", "commenter<=5", "group<4000002", "organization>1",
        "subject<a", "description>a", "comment<a", "tags>a", "via<web", "custom_field_5000103>ORD-4500", "fieldvalue<5", "name<b",
        "email>a@b.example", "role<agent", "details<a", "external_id>CNT-2601")}}

DATES = {
    **{text: f"{text} {NO_DATE}" for text in (
        "created:11/30/2026", "created:30.11.2026", "updated>yesterday", "solved:none", "created:2026-11", "created>2026-11-30*",
        "created>2026-11-30T08:30:00", "created>4h", "created>hours", "created>-4hours", 'created>"4 hours"',
        "created>1234567890123hours")},
    **{text: f"{text}: there is no such date." for text in (
        "created:2026-02-30", "created:2026-13-01", "created>2026-11-30T25:00:00Z", "created>2026-11-30T10:00:00+99:00",
        "created:0000-01-01", "created>99999years", "custom_field_5000111:2026-02-30", "custom_field_5000112:2026-13-01",
        "custom_field_5000113:0000-00-00")},
    **{text: f"{text}: {SPAN}" for text in ("created:4hours", "updated>=4hours", "solved<=2days")}}

NOT_HELD = {
    "cc:me": "the company records no copies of a ticket.", "due_date:2026-11-30": "the company's tickets have no due date.",
    "custom_status_id:5": "the company's tickets have no custom status.", "ticket_type:problem": "the company's tickets have no type.",
    "support_type:agent": "the company does not record it.", "brand:tarnwell": "the company keeps no brands.",
    "form:default": "the company keeps no ticket forms.",
    "recipient:help@tarnwell.example": "the company does not record the address a ticket was sent to.",
    "satisfaction:good": "the company's survey scores name no ticket.", "has_attachment:true": "the company holds no files.",
    "phone:0123": "the company holds the last digits of a phone only.", "notes:vip": "the company keeps no notes on them.",
    "is_verified:true": "the company does not record it.", "is_suspended:false": "the company does not record it.",
    "whatsapp:0123": "the company has no such channel.", "-cc:none": "the company records no copies of a ticket.",
    "due_date>1day": "the company's tickets have no due date.", "tier:gold": FIELDS, "phone_ending:12": FIELDS}

TYPES_LEFT = {
    "type:user status:open": "status is no keyword of users.",
    "type:user type:group subject:valve": "subject is no keyword of users or groups.",
    "type:ticket -role:agent": "role is no keyword of tickets.", "type:group group:4000002": "group is no keyword of groups.",
    "type:organization email:none": "email is no keyword of organizations.",
    "type:group tags:none": "tags is no keyword of groups.",
    "type:user custom_field_5000103:ORD-4502": "custom_field_5000103 is no keyword of users.",
    "status:open email:none": "No type of record has all of these keywords: status, email.",
    "type:ticket external_id:TKT-4101": "external_id is no keyword of tickets. The list of tickets takes external_id.",
    **{f"type:{word} created>2026-11-01": f"created is no keyword of {word}s. The company holds no such date for them."
       for word in ("user", "organization", "group")},
    "type:user updated>2026-11-01": "updated is no keyword of users. The company holds no such date for them."}

ORDERS = {
    "sort:asc": "sort:asc says no order without order_by, such as order_by:created sort:asc.",
    "order_by:updated": "order_by:updated: order_by takes created, commented, priority, status.",
    "order_by:created sort:up": "sort:up: sort takes asc, desc.",
    "-order_by:created": "-order_by:created: order_by takes : only, and no minus.",
    "order_by:created -sort:asc": "-sort:asc: sort takes : only, and no minus.",
    "order_by>created": "order_by>created: order_by takes : only, and no minus.",
    "order_by:created order_by:status": "order_by:status: order_by stands twice. Send it once.",
    "order_by:created sort:asc sort:asc": "sort:asc: sort stands twice. Send it once."}

ALL = [*UNREADABLE.items(), *BAD_VALUES.items(), *DATES.items(), *TYPES_LEFT.items(), *ORDERS.items(),
       *((text, f"{text}: {text.lstrip('-').split(':')[0].split('>')[0]} is not served, because {why}")
         for text, why in NOT_HELD.items())]


def refused(client, store, query, sentence, **more):
    reply = get(client, "/search", query=query, **more)
    assert (reply.status_code, reply.json()) == (422, {"error": "invalid", "description": sentence})
    assert (last(store)["outcome"], last(store)["reason"]) == ("refused", sentence)


@pytest.mark.parametrize("query, sentence", ALL)
def test_what_is_not_served_is_refused_with_the_term_named(client, store, query, sentence):
    refused(client, store, query, sentence)


@pytest.mark.parametrize("query", ["cc:me", "colour:red", "created:11/30/2026", "val*", "assignee:EMP-3384"])
def test_a_term_is_never_skipped_beside_good_ones(client, store, query):
    sentence = dict(ALL)[query]
    for whole in (f"type:ticket {query}", f"{query} status:open valve"):
        refused(client, store, whole, sentence)
    assert tool(client, TOOL, {"query": f"type:ticket {query}"}) == (True, {"error": "invalid", "description": sentence})


def test_64_terms_are_read(client):
    assert get(client, "/search", query=" ".join(["valve"] * 63 + ["type:ticket"])).json()["count"] > 0


def test_a_long_term_is_cut_in_the_sentence(client, store):
    refused(client, store, "z" * 5000 + "*", f"{'z' * 100}...: {STAR_IN_A_WORD}")
    refused(client, store, "z" * 5000 + ":x", f"{'z' * 100}...: this is no keyword of this search. {LOOK}")


def test_a_query_of_10_000_characters_is_read_and_a_longer_one_is_not(client, store):
    whole = "valve" + " " * 9995
    assert get(client, "/search", query=whole).json()["count"] == get(client, "/search", query="valve").json()["count"] > 0
    sentence = "Parameter query holds 10,001 characters. It takes 10,000 at most."
    refused(client, store, whole + " ", sentence)
    assert tool(client, TOOL, {"query": whole})[0] is False
    assert tool(client, TOOL, {"query": whole + " "}) == (True, {"error": "invalid", "description": sentence})


def test_no_part_of_the_key_is_left_where_a_long_term_is_cut_or_a_keyword_is_put_in_small_letters():
    """A key of 8 characters or more is refused at the front (test_named_zendesk_key.py), so this one is shorter."""
    client, store = with_a_short_key()
    for key in (SHORT, SHORT.lower(), SHORT.upper()):
        for query in ("x:" + "x" * 95 + key, "x" * 97 + key + ":x", "x" * 97 + key + "*x", f"{key}:x", f"{key}<3", f"{key}-a:x"):
            reply = get(client, "/search", query=query)
            assert reply.status_code == 422 and "***" in last(store)["reason"]
            for text in (reply.text, str(last(store))):
                assert "key_" not in text.lower() and "xk" not in text.lower(), query


@pytest.mark.parametrize("name, value", [("sort_by", "status"), ("sort_order", "asc")])
def test_an_order_in_the_query_and_one_beside_it(client, store, name, value):
    says = "order_by:created cannot come with the parameters sort_by and sort_order. Send one of the two."
    refused(client, store, "order_by:created valve", says, **{name: value})


# ------------------------------------------------------------------ the parameters
TAKES = "Parameter include takes tickets(users,groups,organizations) and users(organizations,groups)."


@pytest.mark.parametrize("name, value, sentence", [
    ("include", "users,organizations", "Name the type: tickets(users,organizations)."),
    ("include", "users", "Name the type: tickets(users)."), ("include", "tickets", TAKES), ("include", "tickets()", TAKES),
    ("include", "tickets(brands)", TAKES), ("include", "users(users)", TAKES), ("include", "organizations(users)", TAKES),
    ("include", "tickets(users", TAKES), ("include", "tickets(users),", TAKES), ("include", "tickets(users),groups", TAKES),
    ("sort_by", "ticket_type", "Parameter sort_by must be one of: updated_at, created_at, priority, status."),
    ("sort_order", "up", "Parameter sort_order must be one of: asc, desc."),
    ("query", "", "Parameter query is shorter than 1 characters."),
    ("include", "", "Parameter include is shorter than 1 characters.")])
def test_a_bad_parameter(client, store, name, value, sentence):
    reply = get(client, "/search", **{"query": "valve", name: value})
    expected = {"error": f"Invalid {name} parameter: {value}", "description": sentence}
    assert (reply.status_code, reply.json()) == (400, expected) and last(store)["reason"] == sentence
    assert tool(client, TOOL, {"query": "valve", name: value}) == (True, expected)


def test_a_search_without_a_query(client):
    reply = get(client, "/search")
    assert (reply.status_code, reply.json()) == (400, {"error": "Invalid query parameter",
                                                       "description": "Parameter query is missing."})


@pytest.mark.parametrize("name, value, sentence", [
    ("page", "0", "Parameter page is below 1."), ("per_page", "x", "Parameter per_page must be a whole number.")])
def test_a_bad_page(client, name, value, sentence):
    reply = get(client, "/search", **{"query": "valve", name: value})
    assert (reply.status_code, reply.json()) == (
        400, {"errors": [{"code": "InvalidPaginationParameter", "title": sentence}]})


def test_pages_by_cursor_are_not_there(client, store):
    """The product has numbered pages only here. The route and the tool say so in the same words."""
    expected = {"errors": [{"code": "InvalidPaginationParameter",
                            "title": "This list has numbered pages only. Send page and per_page."}]}
    for name in ("page[size]", "page[after]", "page[number]", "page[]"):
        reply = get(client, "/search", **{"query": "valve", name: 5})
        assert (reply.status_code, reply.json()) == (400, expected), name
        assert (last(store)["reason"], last(store)["outcome"]) == (expected["errors"][0]["title"], "refused")
        assert "ignored" not in last(store)
    for page in ({"size": 5}, {"size": 5, "after": "x"}, {"number": 1}, {}):
        assert tool(client, TOOL, {"query": "valve", "page": page}) == (True, expected), page
    # numbered pages take, on both, and another value of page has its own sentence
    assert get(client, "/search", query="valve", page=2, per_page=1).json() == json.loads(json.dumps(
        tool(client, TOOL, {"query": "valve", "page": 2, "per_page": 1})[1]).replace("/rest-read/", "/rest/"))
    assert tool(client, TOOL, {"query": "valve", "page": "x"})[1]["errors"][0]["title"] == "Parameter page must be a whole number."
    # a route without paging passes the name over, as it passes over every name the reference does not print
    assert get(client, "/slas/policies", **{"page[size]": 5}).status_code == 200 and last(store)["ignored"] == ["page[size]"]
