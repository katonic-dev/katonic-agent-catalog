"""The query text of the Intercom door's search, its operators and its pages, on records made up here."""

import math

import pytest

from company_demo.named.door import DoorError
from company_demo.named.intercom.query import (CONTACT_FIELDS, CONVERSATION_FIELDS, OPERATORS, OPERATORS_OF, by_cursor,
                                               by_number, compare, parse, phone_fits, statistic)

DAY = 1793491200  # 2026-11-01T00:00 UTC, worked out by hand: 20758 days of 86400 seconds
ANNA, BEN = "636f6e740000000000009001", "636f6e740000000000009002"
FIRM, SHOP = "636f6d700000000000000901", "636f6d700000000000000902"


# ------------------------------------------------------------------ records in the product's layout
def conversation(number, **changes):
    record = {
        "type": "conversation", "id": str(number), "title": None, "created_at": DAY, "updated_at": DAY + 100,
        "waiting_since": None, "snoozed_until": None, "open": True, "state": "open", "read": True, "priority": "none",
        "admin_assignee_id": 0, "team_assignee_id": 0, "tags": {"type": "tag.list", "tags": []},
        "conversation_rating": None,
        "source": {"type": "email", "id": None, "delivered_as": "customer_initiated", "subject": None, "body": None,
                   "author": {"type": "user", "id": None, "name": None, "email": None}, "url": None},
        "contacts": {"type": "contact.list", "contacts": []}, "teammates": {"type": "admin.list", "admins": []},
        "statistics": None, "ai_agent_participated": False, "ai_agent": None, "ticket": None,
        "channel": {"initial": "email", "current": "email"},
        "conversation_parts": {"type": "conversation_part.list", "conversation_parts": [], "total_count": 0}}
    record.update(changes)
    return record


CONVERSATIONS = [
    conversation(1009001, title="Boiler: two boxes missing", priority="high", admin_assignee_id=9384,
                 team_assignee_id=5000001, waiting_since=DAY + 50,
                 source={"type": "email", "id": "77", "delivered_as": "customer_initiated",
                         "subject": "Two boxes missing",
                         "body": '<p>The <b>dri</b>ver left early.</p><p class="wrapper">Please call &amp; help.</p>',
                         "author": {"type": "user", "id": ANNA, "name": "Anna Reed", "email": "Anna.Reed@firm.example"},
                         "url": None},
                 contacts={"type": "contact.list", "contacts": [{"type": "contact", "id": ANNA, "external_id": "x"},
                                                                {"type": "contact", "id": BEN, "external_id": "y"}]},
                 teammates={"type": "admin.list", "admins": [{"type": "admin", "id": "9384"},
                                                             {"type": "admin", "id": "9385"}]},
                 statistics={"time_to_admin_reply": 600, "time_to_first_close": None, "first_admin_reply_at": DAY + 600,
                             "count_reopens": 1, "handling_time": 45},
                 ticket={"type": "ticket", "id": 1009001, "state": "in_progress", "ticket_type": "delivery"},
                 conversation_parts={"type": "conversation_part.list", "total_count": 2, "conversation_parts": [
                     {"type": "conversation_part", "id": "1009001001", "body": "<p>A refund is on its way</p>"},
                     {"type": "conversation_part", "id": "1009001002", "body": None}]}),
    conversation(2009002, title="Invoice", state="closed", open=False, created_at=DAY + 86400, updated_at=DAY + 90000,
                 team_assignee_id=5000002, priority="low",
                 source={"type": "email", "id": None, "delivered_as": "customer_initiated", "subject": "",
                         "body": "<p>invoice</p>", "url": None,
                         "author": {"type": "user", "id": None, "name": "Ben Reed", "email": "ben@shop.example"}},
                 statistics={"time_to_admin_reply": 60, "time_to_first_close": 3600, "first_admin_reply_at": None,
                             "count_reopens": 0, "handling_time": None},
                 ticket={"type": "ticket", "id": 2009002, "state": "resolved", "ticket_type": "invoice and account"}),
    conversation(4009003, state="snoozed", snoozed_until=DAY + 500000, admin_assignee_id=9385,
                 source={"type": "conversation", "id": None, "delivered_as": "customer_initiated", "subject": None,
                         "body": "<p>He said \"stop\": now</p>", "url": None,
                         "author": {"type": "user", "id": BEN, "name": "Ben Reed", "email": None}},
                 contacts={"type": "contact.list", "contacts": [{"type": "contact", "id": BEN}]}),
    conversation(3009004),
]


def contact(ident, **changes):
    record = {
        "type": "contact", "id": ident, "external_id": None, "role": "user", "email": None, "email_domain": None,
        "phone": None, "name": None, "owner_id": None, "unsubscribed_from_emails": False, "created_at": None,
        "last_replied_at": None, "location": {"type": "location", "country": None, "region": None, "city": None},
        "tags": {"data": [], "total_count": 0}, "companies": {"data": [], "total_count": 0}, "custom_attributes": {}}
    record.update(changes)
    return record


CONTACTS = [
    contact(ANNA, external_id="CNT-9001", name="Anna Reed", email="Anna.Reed@firm.example", email_domain="firm.example",
            last_replied_at=DAY + 5, companies={"data": [{"type": "company", "id": FIRM, "url": None},
                                                         {"type": "company", "id": SHOP, "url": None}]},
            custom_attributes={"company_key": "CNT-9001", "role_at_customer": "buyer", "phone_ending": "0037",
                               "authorised_contact": True, "preferred_contact": False}),
    contact(BEN, external_id="CNT-9002", name="Ben Reed", email="ben@shop.example", email_domain="shop.example",
            companies={"data": [{"type": "company", "id": SHOP, "url": None}]},
            custom_attributes={"company_key": "CNT-9002", "role_at_customer": "owner", "phone_ending": "1237",
                               "authorised_contact": False, "preferred_contact": True}),
    contact("636f6e740000000000009003", name="No One"),
]
RECORDS = {"conversations": CONVERSATIONS, "contacts": CONTACTS}


def found(text):
    """The places, from 1, of the made-up records that a query finds."""
    search = parse(text)
    return [place for place, record in enumerate(RECORDS[search.object_type], 1) if search.fits(record)]


def talks(text):
    return found(f"object_type:conversations {text}")


def people(text):
    return found(f"object_type:contacts {text}")


def refused(code, run, *args):
    """Run it, check that it is refused with this code in the product's layout, and give the message."""
    with pytest.raises(DoorError) as error:
        run(*args)
    payload = error.value.payload
    assert list(payload) == ["type", "request_id", "errors"]
    assert payload["type"] == "error.list" and payload["request_id"] is None and len(payload["errors"]) == 1
    assert payload["errors"][0]["code"] == code, payload["errors"][0]
    return payload["errors"][0]["message"]


# ------------------------------------------------------------------ the form of a query
def test_a_search_has_its_kind_its_page_size_and_its_cursor():
    plain = parse("object_type:conversations")
    assert (plain.object_type, plain.limit, plain.starting_after) == ("conversations", 5, None)
    full = parse('  limit:20 role:user\n starting_after:"abc" \t object_type:contacts name:x ')
    assert (full.object_type, full.limit, full.starting_after) == ("contacts", 20, "abc")
    assert talks("") == [1, 2, 3, 4] and people("") == [1, 2, 3]


@pytest.mark.parametrize("text", ["", "   ", "state:open", 'q:"x"'])
def test_a_query_must_say_what_it_looks_for(text):
    assert "object_type:conversations" in refused("invalid_query", parse, text)


def test_object_type_stands_once_and_is_one_of_two():
    for second in ("conversations", "contacts"):
        assert f"object_type:{second}" in refused("invalid_query", parse,
                                                  f"object_type:conversations state:open object_type:{second}")
    for wrong in ("conversation", "Contacts", "companies", '""'):
        assert "object_type is conversations or contacts" in refused("invalid_query", parse, f"object_type:{wrong}")
    for no_text in (None, 5, ["object_type:contacts"]):
        refused("invalid_query", parse, no_text)


def test_a_value_in_quotes_may_hold_anything():
    assert talks('source_subject:"Two boxes missing"') == [1]
    assert talks('source_author_email:"ben@shop.example"') == [2]
    assert talks('source_body:contains:"said \\"stop\\": now"') == [3]
    assert talks('q:"\\"stop\\":"') == [3]
    assert talks('source_subject:""') == [2]  # an empty text is held by the second record alone; null is not empty
    assert parse('object_type:contacts name:"a\\b"').terms[0].value == "a\\b"
    assert parse('object_type:contacts name:"a  b"').terms[0].value == "a  b"


def test_title_is_not_a_field_and_is_found_with_q():
    refused("invalid_field", talks, "title:Invoice")  # the vendor's search has no such field
    assert talks('q:"boiler: missing"') == [1]


@pytest.mark.parametrize("term, says", [
    ("refund", 'q:"refund"'),                                   # a word alone
    (":open", "name of a field"),                               # no name
    ('"state":open', "name of a field"),                        # a name in quotes
    ("state:", "value is missing"),
    ("state: open", "value is missing"),                        # a space after the colon
    ("source_subject:contains:", "value is missing"),
    ("source_author_email:ben@shop.example", "dot in double quotes"),
    ("source_subject:eq:a:b", "colon in double quotes"),
    ('source_subject:"eq":a', "name:operator:value"),           # an operator in quotes
    ('source_subject:"a"b', "around a whole value"),
    ('source_subject:a"b"', "around a whole value"),
    ('source_subject:"a""b"', "around a whole value"),
    ('source_subject:"two words', "ends inside double quotes"),
    ('source_subject:"ends with a quote\\"', "ends inside double quotes"),
    ('source_subject:"', "ends inside double quotes"),
    ("AND", 'q:"AND"'),
    ("(state:open)", None),
])
def test_what_cannot_be_read_is_refused_and_named(term, says):
    code = "invalid_field" if says is None else "invalid_query"
    message = refused(code, talks, term)
    assert term.split(" ")[0] in message and (says or "") in message
    if '"two' not in term and not term.endswith('"'):  # and nothing after it saves it
        refused(code, talks, f"{term} state:open")


def test_an_unknown_field_is_refused_with_the_fields_there_are():
    message = refused("invalid_field", talks, "state:open colour:red")
    assert "colour:red" in message and "state:open" not in message
    assert all(name in message for name in CONVERSATION_FIELDS)
    message = refused("invalid_field", people, "state:open")
    assert "of contacts" in message and all(name in message for name in CONTACT_FIELDS)
    for name in ("State", "email_domain", "source.author_name", "statistics", "ticket.type"):
        refused("invalid_field", talks, f"{name}:x")
    message = refused("invalid_field", people, "custom_attributes_colour:red")
    assert "custom_attributes_role_at_customer" in message


def test_an_operator_must_go_with_the_kind_of_the_field():
    values = {"text": "x", "body": "x", "number": "1", "time": "1", "boolean": "true", "id list": "x",
              "company list": "x", "phone ending": "1"}
    for kind, table in (("conversations", CONVERSATION_FIELDS), ("contacts", CONTACT_FIELDS)):
        for name, field in table.items():
            for operator in OPERATORS:
                text = f"object_type:{kind} {name}:{operator}:{values[field.kind]}"
                if operator in OPERATORS_OF[field.kind]:
                    parse(text)
                else:
                    message = refused("invalid_operator", parse, text)
                    assert f"{name}:{operator}:" in message and ", ".join(OPERATORS_OF[field.kind]) in message
    assert {kind: set(taken) - {"eq", "neq"} for kind, taken in OPERATORS_OF.items()} == {
        "text": {"contains", "starts_with", "ends_with"}, "body": {"contains", "starts_with", "ends_with"},
        "number": {"gt", "lt", "gte", "lte"}, "time": {"gt", "lt", "gte", "lte"}, "boolean": set(), "id list": set(),
        "company list": set(), "phone ending": set()}
    for unknown in ("is", "EQ", ">", "=", ""):
        assert "eq, neq" in refused("invalid_operator", talks, f"state:{unknown}:open")


def test_a_value_that_is_the_name_of_an_operator():
    # where the field takes the operator, the value is missing: refused, and the message says how to write the word
    message = refused("invalid_query", talks, "source_subject:contains")
    assert "source_subject:contains:<value>" in message and 'source_subject:"contains"' in message
    for term in ("state:eq", "created_at:gt", "open:neq", "contact_ids:eq"):
        assert term in refused("invalid_query", talks, term)
    # where it does not, and in quotes, and after an operator, it is a value
    assert parse("object_type:contacts name:gt").terms[0].value == "gt"
    assert parse('object_type:contacts name:"contains"').terms[0].value == "contains"
    assert parse("object_type:contacts name:contains:contains").terms[0].value == "contains"
    assert parse("object_type:contacts q:contains").words == ("contains",)
    assert parse("object_type:contacts starting_after:eq").starting_after == "eq"


@pytest.mark.parametrize("name, value", [("q", "refund"), ("limit", "5"), ("starting_after", "abc"),
                                         ("object_type", "contacts")])
def test_the_terms_that_are_no_fields_take_no_operator(name, value):
    start = "" if name == "object_type" else "object_type:contacts "
    assert f"{name}:eq:{value}" in refused("invalid_operator", parse, f"{start}{name}:eq:{value}")


def test_the_page_size():
    for given, size in (("1", 1), ("150", 150), ('"20"', 20)):
        assert parse(f"object_type:contacts limit:{given}").limit == size
    for given in ("0", "151", "-1", "ten", '"1.5"', '""', "eq", "99999999999999999999"):
        message = refused("parameter_invalid", people, f"limit:{given}")
        assert f"limit:{given}" in message and "1 to 150" in message
    assert "twice" in refused("invalid_query", people, "limit:5 limit:5")
    assert "twice" in refused("invalid_query", people, "starting_after:a starting_after:b")


# ------------------------------------------------------------------ what fits
def test_the_examples_of_the_vendors_guide():
    assert talks("state:open source_type:email") == [1, 4]
    assert people('email_domain:"firm.example"') == [1]
    assert talks('source_body:contains:"driver" limit:20') == [1]
    assert talks("team_assignee_id:5000001") == [1]
    assert talks("admin_assignee_id:9385") == [3]


def test_text_is_compared_without_regard_to_case():
    assert talks("state:OPEN") == [1, 4] and people('name:"anna reed"') == [1]
    assert people('email:starts_with:"ANNA"') == [1] and people('email:ends_with:".Example"') == [1, 2]
    assert people("name:contains:REED") == [1, 2] and people('name:neq:"ANNA REED"') == [2, 3]


def test_a_body_is_compared_as_text_and_not_as_markup():
    assert talks("source_body:eq:INVOICE") == [2] and talks("source_body:starts_with:the") == [1]
    assert talks('source_body:contains:"left early. Please call & help"') == [1]
    for markup in ("wrapper", "class", "amp", "<p>"):
        assert talks(f"source_body:contains:{markup}") == [] and talks(f"q:{markup}") == []


def test_numbers_and_times():
    assert talks("admin_assignee_id:0") == [2, 4] and talks("admin_assignee_id:gt:9384") == [3]
    assert talks("admin_assignee_id:gte:9384") == [1, 3] and talks('admin_assignee_id:"9384.0"') == [1]
    assert talks("statistics_time_to_admin_reply:lt:600") == [2]
    assert talks("statistics_time_to_admin_reply:lte:600") == [1, 2]
    assert talks(f"created_at:gt:{DAY}") == [2] and talks(f"created_at:gte:{DAY}") == [1, 2, 3, 4]
    assert talks(f"created_at:{DAY}") == [1, 3, 4] and talks(f"snoozed_until:gt:{DAY}") == [3]
    assert talks("id:1009001") == [1] and talks("id:conversation_1009001") == [1] and talks("source_id:77") == [1]
    for term in ("admin_assignee_id:Anna", "team_assignee_id:gt:x", 'admin_assignee_id:""', "id:contact_12",
                 "admin_assignee_id:1e5", "admin_assignee_id:\u0661"):
        assert term in refused("invalid_query", talks, term)


def test_a_date_is_refused_with_its_number():
    for term in ("created_at:gt:2026-11-01", 'created_at:"2026-11-01"', 'updated_at:lt:"2026-11-01T08:30"'):
        message = refused("invalid_query", talks, term)
        assert term in message and str(DAY) in message
    for term in ("created_at:gt:2026-13-45", "created_at:yesterday", "created_at:-5", 'created_at:"1.5"',
                 "created_at:gt:1793491200000"):  # thousandths of a second
        message = refused("invalid_query", talks, term)
        assert term in message and "Unix seconds" in message


def test_true_and_false():
    assert talks("open:true") == [1, 3, 4] and talks("open:false") == [2] and talks("open:neq:true") == [2]
    assert people("custom_attributes_authorised_contact:true") == [1]
    assert people("custom_attributes.preferred_contact:true") == [2]
    for value in ("True", "yes", "1", '""'):
        assert f"open:{value}" in refused("invalid_query", talks, f"open:{value}")


def test_lists_of_ids():
    assert talks(f"contact_ids:{ANNA}") == [1] and talks(f"contact_ids:{BEN}") == [1, 3]
    assert talks(f"contact_ids:contact_{BEN}") == [1, 3] and talks(f"contact_ids:neq:{ANNA}") == [2, 3, 4]
    assert talks("teammate_ids:9385") == [1] and talks("teammate_ids:neq:9385") == [2, 3, 4]
    assert talks("teammate_ids:938") == []  # a part of an id is not the id


def test_the_company_the_phone_and_the_attributes_of_a_contact():
    assert people("company_id:CUS-901") == [1] and people("company_id:cus-902") == [1, 2]
    assert people(f"company_id:{SHOP}") == [1, 2] and people(f"company_id:company_{FIRM}") == [1]
    assert people("company_id:neq:CUS-901") == [2, 3]
    assert people('phone:"+44 20 7946 0037"') == [1] and people("phone:37") == [1, 2] and people("phone:237") == [2]
    assert people("phone:neq:0037") == [2, 3]
    for value in ("none", '""', '"+ -"'):
        assert f"phone:{value}" in refused("invalid_query", people, f"phone:{value}")
    assert people("custom_attributes_role_at_customer:Buyer") == [1]
    assert people("custom_attributes.company_key:CNT-9002") == [2] and people("external_id:CNT-9002") == [2]
    assert people("custom_attributes_phone_ending:0037") == [1] and people(f"id:contact_{BEN}") == [2]
    assert phone_fits("0037", "0037") and not phone_fits(None, "0037") and not phone_fits("0037", "")


def test_the_ticket_on_a_conversation():
    assert talks("ticket_state:in_progress") == [1] and talks("ticket.state:resolved") == [2]
    assert talks('ticket_type:"Invoice and account"') == [2] and talks("ticket.ticket_type:delivery") == [1]


def test_chat_is_read_as_the_products_word_conversation():
    assert talks("source_type:chat") == talks("source_type:conversation") == [3]
    assert talks("source.type:eq:CHAT") == [3]
    assert talks("source_type:neq:chat") == talks("source_type:neq:conversation") == [1, 2, 4]
    chat, word = (parse(f"object_type:conversations source_type:{one}").filters() for one in ("chat", "conversation"))
    assert chat == word  # the same search, so the same cursors
    assert talks("source_type:contains:chat") == talks("source_type:starts_with:chat") == []
    assert talks("channel_initiated:chat") == []  # no other field reads the word that way


def test_a_conversation_is_found_by_the_companys_own_key():
    keyed = conversation(1009001, custom_attributes={"company_key": "TKT-9001"})
    for spelling in ("custom_attributes_company_key", "custom_attributes.company_key"):
        for term, fits in ((":TKT-9001", True), (":tkt-9001", True), (":TKT-900", False), (":starts_with:TKT", True),
                           (":neq:TKT-9001", False)):
            assert parse(f"object_type:conversations {spelling}{term}").fits(keyed) is fits, term
    assert not parse("object_type:conversations custom_attributes_company_key:TKT-9001").fits(conversation(1009001))


def test_nothing_held_fits_neq_alone():
    assert talks("waiting_since:gt:0") == [1] and talks("waiting_since:lt:99999999999") == [1]
    assert talks("waiting_since:neq:5") == [1, 2, 3, 4] and talks("source_url:neq:x") == [1, 2, 3, 4]
    assert people('name:contains:""') == [1, 2, 3] and people('email:contains:""') == [1, 2]


def test_a_field_the_door_holds_empty_is_known_and_finds_nothing():
    for term in ("tag_ids:5", "conversation_rating_score:gt:0", "conversation_rating.remark:contains:a",
                 "conversation_rating_requested_at:gt:0", "ai_agent_rating:5", "ai_agent.source_title:x",
                 "statistics_assigned_team_first_response_time:gte:0", "statistics_last_closed_by_id:1",
                 "ai_agent_participated:true"):
        assert talks(term) == [], term
    for term in ("segment_id:5", "tag_id:5", "avatar:x", "slack_email:x", "location.country:x",
                 "ios_last_seen_at:gt:0"):
        assert people(term) == [], term


def test_every_field_of_the_vendors_layout_is_reached():
    rated = conversation(1, tags={"tags": [{"type": "tag", "id": "5"}]}, ai_agent={"rating": 4}, conversation_rating={
        "rating": 5, "remark": "Good", "created_at": 9, "contact": {"id": ANNA}, "teammate": {"id": "9384"}})
    for term in ("tag_ids:5", "ai_agent_rating:4", "conversation_rating_score:5", "conversation_rating_remark:good",
                 "conversation_rating_replied_at:9", f"conversation_rating_contact_id:{ANNA}",
                 "conversation_rating_admin_id:9384", "channel_initiated:email"):
        assert parse(f"object_type:conversations {term}").fits(rated), term


def test_the_spelling_with_dots_is_taken_for_every_field():
    for kind, table in (("conversations", CONVERSATION_FIELDS), ("contacts", CONTACT_FIELDS)):
        for name, field in table.items():
            assert field.name == name and field.dotted.replace(".", "_").endswith(name)
            value = "true" if field.kind == "boolean" else "1"
            one, other = (parse(f"object_type:{kind} {spelling}:{value}") for spelling in (name, field.dotted))
            assert one == other and one.filters() == other.filters()
    assert CONVERSATION_FIELDS["source_author_email"].dotted == "source.author.email"
    assert CONTACT_FIELDS["custom_attributes_company_key"].dotted == "custom_attributes.company_key"


def test_free_text():
    assert talks('q:"BOILER refund driver"') == [1]             # title, a part, the body of the source
    assert talks('q:"driver invoice"') == [] and talks("q:invoice") == [2]
    assert talks("q:refund q:missing") == [1] and talks("q:refund q:invoice") == []
    assert talks("q:Reed") == []                                # a name is not among the texts of a conversation
    assert people("q:reed") == [1, 2] and people('q:"reed shop"') == [2] and people('q:"CNT-9001"') == []
    listed = {key: value for key, value in CONVERSATIONS[0].items() if key != "conversation_parts"}
    assert not parse("object_type:conversations q:refund").fits(listed)  # no parts given, nothing to find in them
    for empty in ('""', '"  "'):
        assert "at least one word" in refused("invalid_query", talks, f"q:{empty}")


def test_all_terms_must_fit_and_a_field_twice_must_fit_twice():
    assert talks("state:open priority:high") == [1] and talks("state:open priority:low") == []
    assert talks("state:open state:closed") == []
    assert talks(f"updated_at:gt:{DAY} updated_at:lt:{DAY + 200}") == [1, 3, 4]


def test_reading_a_record_changes_nothing():
    before = repr(RECORDS)
    talks('q:refund source_body:contains:x contact_ids:neq:1')
    people("q:reed phone:37 company_id:CUS-901")
    assert repr(RECORDS) == before


# ------------------------------------------------------------------ many queries, worked out a second way
def _lower(value):
    return None if value is None else str(value).lower()


SIMPLE = {  # field -> (its kind, how a person would take it out of the record, two values that some record holds)
    "conversations": {
        "id": ("number", lambda r: int(r["id"]), ["1009001", "3009004"]),
        "created_at": ("number", lambda r: r["created_at"], [str(DAY), str(DAY + 86400)]),
        "waiting_since": ("number", lambda r: r["waiting_since"], [str(DAY + 50), "7"]),
        "admin_assignee_id": ("number", lambda r: r["admin_assignee_id"], ["0", "9384"]),
        "statistics_time_to_admin_reply": (
            "number", lambda r: r["statistics"] and r["statistics"]["time_to_admin_reply"], ["60", "600"]),
        "state": ("text", lambda r: _lower(r["state"]), ["open", "Closed"]),
        "priority": ("text", lambda r: _lower(r["priority"]), ["low", "NONE"]),
        "source_type": ("text", lambda r: _lower(r["source"]["type"]), ["email", "conv"]),
        "source_author_name": ("text", lambda r: _lower(r["source"]["author"]["name"]), ["Ben Reed", "reed"]),
        "source_subject": ("text", lambda r: _lower(r["source"]["subject"]), ["", "two"]),
        "ticket_state": ("text", lambda r: r["ticket"] and _lower(r["ticket"]["state"]), ["resolved", "in"]),
        "open": ("boolean", lambda r: r["open"], ["true", "false"]),
        "contact_ids": ("ids", lambda r: [c["id"] for c in r["contacts"]["contacts"]], [ANNA, BEN]),
        "teammate_ids": ("ids", lambda r: [a["id"] for a in r["teammates"]["admins"]], ["9384", "1"])},
    "contacts": {
        "name": ("text", lambda r: _lower(r["name"]), ["Anna Reed", "o"]),
        "email": ("text", lambda r: _lower(r["email"]), ["ben@shop.example", "Anna"]),
        "email_domain": ("text", lambda r: _lower(r["email_domain"]), ["firm.example", "example"]),
        "last_replied_at": ("number", lambda r: r["last_replied_at"], [str(DAY + 5), "0"]),
        "custom_attributes_role_at_customer": (
            "text", lambda r: _lower(r["custom_attributes"].get("role_at_customer")), ["buyer", "er"]),
        "custom_attributes_authorised_contact": (
            "boolean", lambda r: r["custom_attributes"].get("authorised_contact"), ["true", "false"]),
        "company_id": ("ids", lambda r: [f"CUS-{int(c['id'][8:])}" for c in r["companies"]["data"]],
                       ["CUS-901", "CUS-902"])}}
TAKES = {"number": ["eq", "neq", "gt", "lt", "gte", "lte"],
         "text": ["eq", "neq", "contains", "starts_with", "ends_with"],
         "boolean": ["eq", "neq"], "ids": ["eq", "neq"]}


def _by_hand(kind, held, operator, value):
    if kind == "ids":
        return (value in held) == (operator == "eq")
    wanted = {"number": lambda: int(value), "text": value.lower, "boolean": lambda: value == "true"}[kind]()
    if operator == "neq":
        return held != wanted
    if held is None:
        return False
    if operator == "eq":
        return held == wanted
    if kind == "number":
        return {"gt": held > wanted, "lt": held < wanted, "gte": held >= wanted, "lte": held <= wanted}[operator]
    return {"contains": wanted in held, "starts_with": held[:len(wanted)] == wanted,
            "ends_with": held[len(held) - len(wanted):] == wanted if len(held) >= len(wanted) else False}[operator]


def _made_up():
    for kind, fields in SIMPLE.items():
        single = [(name, operator, value) for name, (sort, _, values) in fields.items()
                  for operator in TAKES[sort] for value in values]
        yield from ((kind, [term]) for term in single)
        yield from ((kind, [single[at], single[(at * 7 + 3) % len(single)]]) for at in range(len(single)))


def test_some_hundred_queries_agree_with_plain_python():
    seen, some, none = 0, 0, 0
    for kind, terms in _made_up():
        text = f"object_type:{kind} " + " ".join(
            f'{name}:"{value}"' if operator == "eq" and seen % 2 else f'{name}:{operator}:"{value}"'
            for name, operator, value in terms)
        by_hand = [place for place, record in enumerate(RECORDS[kind], 1)
                   if all(_by_hand(SIMPLE[kind][name][0], SIMPLE[kind][name][1](record), operator, value)
                          for name, operator, value in terms)]
        assert found(text) == by_hand, text
        seen, some, none = seen + 1, some + bool(by_hand), none + (not by_hand)
    assert seen > 200 and some > 50 and none > 20


# ------------------------------------------------------------------ the filters of a cursor
def test_the_same_search_has_the_same_filters_in_any_order():
    one = parse('object_type:conversations state:open q:"Refund driver" priority:neq:low limit:5')
    for text in ('priority:neq:"LOW" q:driver state:eq:OPEN object_type:conversations q:refund limit:50',
                 'q:"driver refund driver" object_type:conversations state:open state:open priority:neq:low '
                 'starting_after:abc'):
        assert parse(text).filters() == one.filters()
    others = ["state:open", "state:neq:open", "state:closed", "q:open", "priority:open", "admin_assignee_id:1", "",
              "id:1", "open:true"]
    told = [repr(parse(f"object_type:conversations {text}").filters()) for text in others]
    told.append(repr(parse("object_type:contacts").filters()))
    assert len(set(told)) == len(told)


# ------------------------------------------------------------------ pages
def test_pages_by_cursor():
    records = [f"record {number}" for number in range(12)]
    filters = parse("object_type:contacts").filters()
    page, pages, cursor = by_cursor(records, 5, None, filters)
    assert page == records[:5]
    assert pages == {"type": "pages", "page": 1, "per_page": 5, "total_pages": 3,
                     "next": {"page": 2, "starting_after": cursor}}
    page, pages, cursor = by_cursor(records, 5, cursor, filters)
    assert page == records[5:10] and pages["page"] == 2 and pages["next"] == {"page": 3, "starting_after": cursor}
    page, pages, cursor = by_cursor(records, 5, cursor, filters)
    assert page == records[10:] and cursor is None
    assert pages == {"type": "pages", "page": 3, "per_page": 5, "total_pages": 3}


def test_one_page_has_no_pages():
    for count in (0, 1, 5):
        assert by_cursor(list(range(count)), 5, None, {}) == (list(range(count)), None, None)
    assert by_cursor(list(range(6)), None, None, {})[0] == [0, 1, 2, 3, 4]  # 5 when left out


@pytest.mark.parametrize("size", [1, 5, 150])
@pytest.mark.parametrize("count", [0, 1, 5, 6, 150, 151, 160, 301])
def test_walking_every_page_gives_every_record_once_in_order(size, count):
    records, walked, cursor, page_number, cursors = list(range(count)), [], None, 0, set()
    while True:
        page, pages, cursor = by_cursor(records, size, cursor, ["x"])
        page_number += 1
        walked += page
        assert len(page) == min(size, count - (page_number - 1) * size)
        assert (pages is None) == (count <= size)
        if pages:
            assert (pages["page"], pages["total_pages"]) == (page_number, math.ceil(count / size))
            assert ("next" in pages) == (cursor is not None)
        if cursor is None:
            break
        assert cursor not in cursors and pages["next"] == {"page": page_number + 1, "starting_after": cursor}
        cursors.add(cursor)
    assert walked == records and page_number == max(1, math.ceil(count / size))


def test_a_walk_through_the_query_text():
    records, text, walked = [conversation(number) for number in range(1, 8)], "", []
    while True:
        search = parse(f"object_type:conversations state:open limit:3 {text}")
        page, _, cursor = by_cursor([r for r in records if search.fits(r)], search.limit, search.starting_after,
                                    search.filters())
        walked += [record["id"] for record in page]
        if cursor is None:
            break
        text = f"starting_after:{cursor}"  # it needs no quotes
    assert walked == ["1", "2", "3", "4", "5", "6", "7"]


def test_a_cursor_is_short_always_the_same_and_shows_no_record():
    records = ["TKT-9101"] * 20
    cursors = {by_cursor(records, 5, None, {"name": "TKT-9101", "ids": [1]})[2] for _ in range(3)}
    cursors.add(by_cursor(list(records), 5, None, {"ids": [1], "name": "TKT-9101"})[2])
    assert len(cursors) == 1
    cursor = cursors.pop()
    assert cursor.isalnum() and len(cursor) <= 17 and "9101" not in cursor and "TKT" not in cursor


def test_a_cursor_that_does_not_belong_is_refused():
    records = list(range(12))
    cursor = by_cursor(records, 5, None, {"state": "open"})[2]
    assert by_cursor(records, 5, cursor, {"state": "open"})[0] == [5, 6, 7, 8, 9]
    elsewhere = by_cursor(list(range(40)), 20, None, {"state": "open"})[2]
    wrong = [(records, cursor, {"state": "closed"}), (records, cursor, {}), (records, elsewhere, {"state": "open"}),
             (records[:5], cursor, {"state": "open"}), ([], cursor, {"state": "open"})]
    wrong += [(records, given, {"state": "open"}) for given in
              ("", "abc", "5", cursor + "0", cursor[:-1] + "6", cursor.upper() + " ", f" {cursor}", f"{cursor}\n", 5,
               True, [cursor], cursor[:8] + "0", cursor[:8] + "05")]
    for held, given, filters in wrong:
        message = refused("client_error", by_cursor, held, 5, given, filters)
        assert "Ask again with the same filters" in message


def test_the_page_size_may_change_on_the_way():
    records = list(range(6))
    cursor = by_cursor(records, 1, None, {})[2]
    page, pages, last = by_cursor(records, 5, cursor, {})
    assert page == [1, 2, 3, 4, 5] and last is None
    assert pages == {"type": "pages", "page": 2, "per_page": 5, "total_pages": 2}


def test_pages_by_number():
    records = list(range(40))
    assert by_number(records, None, None, 1, 60, 15) == (
        records[:15], {"type": "pages", "page": 1, "per_page": 15, "total_pages": 3})
    assert by_number(records, 3, 15, 1, 60, 15)[0] == records[30:]
    assert by_number(records, 4, 15, 1, 60, 15) == (
        [], {"type": "pages", "page": 4, "per_page": 15, "total_pages": 3})
    assert by_number([], 1, None, 1, 50, 50) == ([], {"type": "pages", "page": 1, "per_page": 50, "total_pages": 0})
    for size in (1, 7, 60):
        assert sum((by_number(records, page, size, 1, 60, 15)[0] for page in range(1, 42)), []) == records


def test_a_page_size_or_a_page_out_of_bounds_is_refused():
    for size in (0, 61, -1, 1.5, "5", True):
        assert "from 1 to 60" in refused("invalid_per_page", by_number, [], 1, size, 1, 60, 15)
    for size in (0, 151):
        assert "from 1 to 150" in refused("invalid_per_page", by_cursor, [], size, None, {})
    for page in (0, -1, 1.5, "1", True):
        assert "page" in refused("parameter_invalid", by_number, [], page, 5, 1, 60, 15)


# ------------------------------------------------------------------ the timing filters
@pytest.mark.parametrize("given, read", [
    (3600, ("=", 3600)), (0, ("=", 0)), (1.5, ("=", 1.5)), ("<3600", ("<", 3600)), (">60", (">", 60)),
    ("=60", ("=", 60)), ("!=60", ("!=", 60)), ("<=60", ("<=", 60)), (">=60", (">=", 60)), (">= 60 ", (">=", 60)),
    (">1.5", (">", 1.5)), ({"operator": "<=", "value": 3600}, ("<=", 3600)), ({"value": 1, "operator": "="}, ("=", 1))])
def test_a_timing_filter_is_read(given, read):
    assert statistic(given) == read


@pytest.mark.parametrize("given", [
    "", "3600", "<", "=<5", "==5", "<>5", "<abc", "lt5", "5<", "< 5 6", True, None, [5], {}, {"operator": "<"},
    {"operator": "lt", "value": 5}, {"operator": "<", "value": "5"}, {"operator": "<", "value": True},
    {"operator": ["<"], "value": 5}, {"operator": "<", "value": 5, "unit": "s"}, float("nan"), float("inf")])
def test_any_other_timing_filter_is_refused_with_what_is_taken(given):
    message = refused("parameter_invalid", statistic, given, "statistics_time_to_admin_reply")
    assert message.startswith("statistics_time_to_admin_reply")
    assert "<, >, =, !=, <=, >=" in message and '{"operator": "<=", "value": 3600}' in message


def test_compare():
    fits = {"<": [True, False, False], ">": [False, False, True], "=": [False, True, False],
            "!=": [True, False, True], "<=": [True, True, False], ">=": [False, True, True]}
    for operator, answers in fits.items():
        assert [compare(operator, held, 5) for held in (4, 5, 6)] == answers
        assert compare(operator, None, 5) is False
    with pytest.raises(ValueError):
        compare("lt", 4, 5)
