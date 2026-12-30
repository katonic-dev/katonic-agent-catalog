"""What CreateTicket and UpdateTicket of the Zendesk door refuse, each with its body written out. The helper refused()
compares the whole store before and after every one."""

import pytest
from fastapi.testclient import TestClient

from conftest import H, create_app, make_env
from named_key_outside import SHORT, with_a_short_key
from named_zendesk_changes import (CARD, CATEGORIES, IMPACTS, LEAST, NEEDS, base, card, changed, details, picture, put, refused,
                                   send)
from named_zendesk_second import API, last, staff, uid

OPEN, CLOSED = "TKT-4118", "TKT-4131"
BOTH = [None, OPEN]                          # a new ticket, and an update of an open one
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
TAGGER, TEXT = "FieldTagger", "FieldText"
A_REQUESTER = ("blank", "A ticket needs a requester: a contact of a customer, by requester_id or by the contact's address in "
                        "requester.")
NO_CATEGORY = ("blank", f"Category: needed. It takes {CATEGORIES}.", 5000101, TAGGER)
NO_IMPACT = ("blank", f"Impact: needed. It takes {IMPACTS}.", 5000102, TAGGER)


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


def body_for(key, sent):
    """What is sent: for a new ticket the least it needs goes beside it."""
    if key:
        return sent
    more = {**LEAST, **sent}
    if "custom_fields" in sent:
        named = {one["id"] for one in sent["custom_fields"]}
        more["custom_fields"] = [one for one in NEEDS["custom_fields"] if one["id"] not in named] + sent["custom_fields"]
    if "requester" in sent:
        del more["requester_id"]
    return more


def invalid(client, store, key, sent, **fields):
    refused(client, store, key, body_for(key, sent), details(**{
        name: ("invalid", rows) if isinstance(rows, str) else rows for name, rows in fields.items()}))


# ------------------------------------------------------------------ what a new ticket needs
def test_everything_that_lacks_in_one_answer(client, store):
    expected = details(requester_id=A_REQUESTER, comment=("blank", "A ticket needs a first comment. Send comment with body."),
                       priority=("blank", "A ticket of this company needs a priority: urgent, high, normal or low."))
    expected["details"] |= base(NO_CATEGORY, NO_IMPACT)["details"]
    refused(client, store, None, {}, expected)
    refused(client, store, None, {"custom_fields": []}, expected)


@pytest.mark.parametrize("name", ["requester_id", "comment", "priority", "custom_fields"])
def test_each_needed_thing_left_out(client, store, name):
    expected = {"requester_id": details(requester_id=A_REQUESTER), "custom_fields": base(NO_CATEGORY, NO_IMPACT),
                "comment": details(comment=("blank", "A ticket needs a first comment. Send comment with body.")),
                "priority": details(priority=("blank", "A ticket of this company needs a priority: urgent, high, normal or low."))}
    refused(client, store, None, {one: value for one, value in LEAST.items() if one != name}, expected[name])


@pytest.mark.parametrize("place, row", [(1, NO_CATEGORY), (0, NO_IMPACT)])
def test_a_category_and_an_impact_each_alone(client, store, place, row):
    refused(client, store, None, {**LEAST, "custom_fields": [NEEDS["custom_fields"][place]]}, base(row))


# ------------------------------------------------------------------ comments
LONG = "The text is longer than 64 kB. The product would cut it; this door keeps nothing in part."


@pytest.mark.parametrize("key", BOTH)
@pytest.mark.parametrize("comment, row", [
    ({}, ("blank", "The comment has no text.")), ({"body": ""}, ("blank", "The comment has no text.")),
    ({"html_body": "<p> &nbsp;</p>"}, ("blank", "The comment has no text.")),
    ({"public": True}, ("blank", "The comment has no text.")),
    ({"body": "a", "html_body": "a"}, ("invalid", "Send body or html_body, not both.")),
    ({"body": "x" * 65537}, ("invalid", LONG)), ({"html_body": "\u00e9" * 32769}, ("invalid", LONG)),
    ({"body": "x", "uploads": ["token"]}, ("invalid", "The company's records have no place for uploads."))])
def test_a_comment_that_cannot_be_taken(client, store, key, comment, row):
    refused(client, store, key, body_for(key, {"comment": comment}), details(comment=row))


@pytest.mark.parametrize("sent, name, row", [
    ({"comment": {"body": "x", "public": False}}, "comment",
     ("invalid", "The first comment of a ticket is public here. Make the ticket, then add an internal note.")),
    ({"comment": {"body": "x", "author_id": 1002603}}, "comment",  # the requester, who is not the submitter
     ("invalid", "The first comment is the submitter's. Leave author_id out, or send 2003043.")),
    ({"comment": {"body": "x", "author_id": 2003043}, "submitter_id": 2003384}, "comment",
     ("invalid", "The first comment is the submitter's. Leave author_id out, or send 2003384.")),
    ({"comment": {"body": "x"}, "description": "y"}, "description", ("invalid", "Send the text once, as comment.")),
    ({"comment": {"body": "x"}, "description": ""}, "description", ("invalid", "Send the text once, as comment."))])
def test_the_first_comment(client, store, sent, name, row):
    refused(client, store, None, {**LEAST, **sent}, details(**{name: row}))


def test_a_description_alone_that_has_no_text(client, store):
    rest = {name: value for name, value in LEAST.items() if name != "comment"}
    refused(client, store, None, {**rest, "description": " "}, details(comment=("blank", "The comment has no text.")))


def test_the_description_on_an_update(client, store):
    for text in ("x", "", store.data["su_tickets"][OPEN]["description"]):
        invalid(client, store, OPEN, {"description": text}, description="The first comment cannot be changed. Send comment to "
                                                                        "add one.")


def test_who_cannot_write_a_comment(client, store):
    # a contact of another customer, nobody, a ticket's id, an employee of another department
    for ident in (1002650, 99, 4101, 2003032, -1):
        invalid(client, store, OPEN, {"comment": {"body": "x", "author_id": ident}},
                comment=f"{ident} is no employee and no contact of this ticket's customer.")
        invalid(client, store, OPEN, {"comment": {"body": "x", "author_id": ident, "public": False}},
                comment="An internal note is written by an employee.")
    for ident in (1002601, 1002602):  # contacts of the ticket's customer write no note either
        invalid(client, store, OPEN, {"comment": {"body": "x", "author_id": ident, "public": False}},
                comment="An internal note is written by an employee.")
    # the customer after the change of the same call decides
    invalid(client, store, OPEN, {"requester_id": 1002603, "comment": {"body": "x", "author_id": 1002601}},
            comment="1002601 is no employee and no contact of this ticket's customer.")


# ------------------------------------------------------------------ who asks, and for whom
@pytest.mark.parametrize("key", BOTH)
def test_a_requester_that_is_no_contact(client, store, key):
    for ident in (2003384, 2003043):
        for name, value in (("requester_id", ident), ("requester", ident), ("requester", str(ident))):
            invalid(client, store, key, {name: value}, **{name: f"{ident} is an employee. The requester is a contact of a customer."})
    for name, value in (("requester_id", 1009999), ("requester", 4101), ("requester", "0"), ("requester_id", 2003032)):
        invalid(client, store, key, {name: value}, **{name: f"There is no contact with the id {value}. This door makes no contact."})
    for value, shown in (("new@example.com", "new@example.com"), ({"email": " New@example.com ", "name": "N"}, "New@example.com"),
                         ("CNT-2603", "CNT-2603"), ("x" * 101, "x" * 100 + "...")):
        invalid(client, store, key, {"requester": value},
                requester=f"There is no contact with the address {shown}. This door makes no contact.")
    for value, shown in ((f"a{SHORT}", "a***"), ("x" * 97 + SHORT, "x" * 97 + "***")):  # a longer key is refused at the front
        invalid(*with_a_short_key(), key, {"requester": value},
                requester=f"There is no contact with the address {shown}. This door makes no contact.")
    for value in ("", " ", [1002603], 1002603.0, True):
        invalid(client, store, key, {"requester": value}, requester="requester is an id, an address, or an object with email.")
    for value in ({}, {"name": "N"}, {"email": ""}, {"email": None}, {"email": 5}):
        invalid(client, store, key, {"requester": value}, requester="requester needs the address of a contact in email.")
    invalid(client, store, key, {"requester": {"email": "fabian.coyle@corrin-building.example", "locale_id": 1}},
            requester="requester takes email, with name beside it, and not locale_id.")
    invalid(client, store, key, {"requester": None}, requester_id=A_REQUESTER)


@pytest.mark.parametrize("key", BOTH)
def test_a_customer_the_requester_does_not_belong_to(client, store, key):
    for ident in (3000601, 3000999, 602):
        invalid(client, store, key, {"requester_id": 1002650, "organization_id": ident},
                organization_id=f"The requester does not belong to {ident}, but to 3000619 and 3000644.")
    invalid(client, store, key, {"requester_id": 1002650},
            organization_id=("blank", "The requester belongs to 3000619 and 3000644. Send organization_id."))
    invalid(client, store, key, {"requester_id": 5, "organization_id": 99},
            requester_id="There is no contact with the id 5. This door makes no contact.",
            organization_id="There is no organization 99.")


def test_another_customer_on_an_update(client, store):
    invalid(client, store, OPEN, {"organization_id": 3000602}, organization_id="The requester does not belong to 3000602, but to "
                                                                               "3000601.")


# ------------------------------------------------------------------ the ticket fields
@pytest.mark.parametrize("key", BOTH)
@pytest.mark.parametrize("rows, expected", [
    ([(5000101, "late")], [("invalid", f"Category: late is no option. It takes {CATEGORIES}.", 5000101, TAGGER)]),
    ([(5000101, "invoice and account")],
     [("invalid", f"Category: invoice and account is no option. It takes {CATEGORIES}.", 5000101, TAGGER)]),
    ([(5000102, 14002001)], [("invalid", f"Impact: 14002001 is no option. It takes {IMPACTS}.", 5000102, TAGGER)]),
    ([(5000102, ["one_order"])], [("invalid", f'Impact: ["one_order"] is no option. It takes {IMPACTS}.', 5000102, TAGGER)]),
    ([(5000101, None)], [NO_CATEGORY]), ([(5000101, ""), (5000102, None)], [NO_CATEGORY, NO_IMPACT]),
    ([(5000103, 4512)], [("invalid", "Order: the value is a text.", 5000103, TEXT)]),
    ([(5000105, {"a": 1})], [("invalid", "Site address: the value is a text.", 5000105, TEXT)]),
    ([(5000108, "TP-99")], [("invalid", "Help topic: there is no topic TP-99.", 5000108, TEXT)]),
    ([(5000108, "Delivery days")], [("invalid", "Help topic: there is no topic Delivery days.", 5000108, TEXT)]),
    ([(5000103, "a"), (5000103, "a")], [("invalid", "Order: sent twice.", 5000103, TEXT)]),
    ([(5000109, "x")], [("invalid", "Reported by: this field is read only.", 5000109, TEXT)]),
    ([(5000110, "resolved")], [("invalid", "State in the company: this field is read only.", 5000110, TAGGER)]),
    ([(5000111, "2020-01-01T00:00:00Z"), (5000112, "x"), (5000113, "x"), (5000114, "x"), (5000115, "x")],
     [("invalid", f"{title}: this field is read only.", ident, TEXT) for title, ident in (
         ("First response", 5000111), ("Resolved", 5000112), ("Closed", 5000113), ("Promised updates", 5000114),
         ("Files named", 5000115))])])
def test_a_ticket_field_that_cannot_be_taken(client, store, key, rows, expected):
    sent = {"custom_fields": [{"id": ident, "value": value} for ident, value in rows]}
    refused(client, store, key, body_for(key, sent), base(*expected))


@pytest.mark.parametrize("key", BOTH)
def test_a_ticket_field_without_a_value_and_one_that_is_not_there(client, store, key):
    refused(client, store, key, body_for(key, {"custom_fields": [{"id": 5000104}]}), base(
        ("blank", "Invoice: the value is missing. Send null to clear a field.", 5000104, TEXT)))
    invalid(client, store, key, {"custom_fields": [{"id": 5000999, "value": 1}, {"id": 5000003, "value": "low"},
                                                   {"id": 5000001, "value": "x"}, {"id": 5000002, "value": "open"}]},
            custom_fields=[("invalid", says) for says in (
                "There is no ticket field with the id 5000999.", "Send priority itself, not as a custom field.",
                "Send subject itself, not as a custom field.", "Send status itself, not as a custom field.")])


def test_the_state_of_the_company_is_read_only_on_an_update(client, store):
    for value in (None, "waiting_on_us", "closed"):
        refused(client, store, OPEN, {"custom_fields": [{"id": 5000110, "value": value}]}, base(
            ("invalid", "State in the company: this field is read only.", 5000110, TAGGER)))


# ------------------------------------------------------------------ the person, the group, the tags, the status
@pytest.mark.parametrize("key", BOTH)
def test_nobody_to_give_a_ticket_to(client, store, key):
    seats = {one for team in store.data["su_teams"].values() for one in [team["team_leader_id"], *team["advisers"]]}
    without = [uid(one) for one in staff(store.data) if one not in seats]
    assert without == [2003105, 2003207, 2003208, 2003209, 2003210, 2003389, 2003390]
    for ident in [*without, 1002601]:
        for more in ({}, {"group_id": 4000001}, {"group_id": None}):
            invalid(client, store, key, {"assignee_id": ident, **more},
                    assignee_id=f"{ident} has no seat in a group and can be given no ticket.")
    for ident in (99, 2003032, 4101):
        invalid(client, store, key, {"assignee_id": ident}, assignee_id=f"There is no user {ident}.")
    for ident in (99, 4000006, 2003384):
        invalid(client, store, key, {"group_id": ident}, group_id=f"There is no group {ident}.")
    invalid(client, store, key, {"assignee_email": "x@example.com"}, assignee_email="No employee's address is held. Use "
                                                                                    "assignee_id.")


@pytest.mark.parametrize("key", BOTH)
def test_a_tag_that_cannot_be_taken(client, store, key):
    takes = "A tag takes letters, digits, - _ : and /."
    invalid(client, store, key, {"tags": ["ok", "two words", "vip#1", "a@b.c", "", "tab\tbed", "<b>x</b>"]}, tags=[
        ("invalid", says) for says in ('The tag "two words" has a space in it.', f'The tag "vip#1" holds #. {takes}',
                                       f'The tag "a@b.c" holds @ .. {takes}', "A tag cannot be empty.",
                                       'The tag "tab bed" has a space in it.',
                                       f'The tag "<b>x</b>" holds < >. {takes}')])


@pytest.mark.parametrize("key", BOTH)
def test_the_status_on_hold_and_a_ticket_of_a_machine(client, store, key):
    invalid(client, store, key, {"status": "hold"}, status="The company has no state for a ticket on hold. Use pending.")
    invalid(client, store, key, {"support_type": "ai_agent"}, support_type="Every ticket of this company is with an agent.")
    invalid(client, store, key, {"raw_subject": "Late {{ticket.id}}"}, raw_subject="This door fills no placeholder. Send subject.")


def test_what_only_the_company_or_the_opening_sets(client, store):
    own = "This is the company's own key, and the company gives it."
    for value in ("TKT-4170", "x", ""):
        invalid(client, store, None, {"external_id": value}, external_id=own)
    for value in ("TKT-4101", "tkt-4118", ""):
        invalid(client, store, OPEN, {"external_id": value}, external_id=own)
    for value in (5, 1, 33, -1):
        invalid(client, store, None, {"via_id": value}, via_id="This door takes 0 (web form), 4 (mail), 29 (chat) and 34 (phone "
                                                               "call).")
    for value in (0, 4, 29, 5):
        invalid(client, store, OPEN, {"via_id": value}, via_id="How a ticket came in cannot be changed.")
    for value in (2003043, 1002601, 99):
        invalid(client, store, OPEN, {"submitter_id": value}, submitter_id="Who opened a ticket cannot be changed.")
    who = "The submitter is an employee, or the requester on a ticket from the web form."
    for more in ({"submitter_id": 1002601}, {"submitter_id": 99}, {"submitter_id": 2003032},
                 {"submitter_id": 1002603, "via_id": 34}, {"submitter_id": 1002603, "via_id": 4}):
        invalid(client, store, None, more, submitter_id=who)


# ------------------------------------------------------------------ the fields without a place
SENT = {  # the field, what passes, what is refused
    "type": ([None], "task"), "problem_id": ([None], 0), "due_at": ([None], ""), "brand_id": ([None, [], {}], 1),
    "ticket_form_id": ([None], 1), "custom_status_id": ([None], 1), "forum_topic_id": ([None], 1),
    "recipient": ([None, [], {}], "a@example.com"), "followers": ([None, []], [{"user_id": 1}]),
    "email_ccs": ([None, []], [{}]), "collaborators": ([None, []], [1]), "collaborator_ids": ([None, []], [1]),
    "additional_collaborators": ([None, []], ["x"]), "sharing_agreement_ids": ([None, []], [1]), "macro_ids": ([None, []], [1]),
    "attribute_value_ids": ([None, []], [1]), "via_followup_source_id": ([None], 4131), "voice_comment": ([None, {}], {"a": 1}),
    "metadata": ([None, {}], {"a": 1}), "system_metadata": ([None, {}], {"a": 1})}


@pytest.mark.parametrize("key", BOTH)
def test_the_twenty_fields_without_a_place(client, store, key):
    assert len(SENT) == 20
    for name, (_, value) in SENT.items():
        invalid(client, store, key, {name: value}, **{name: f"The company's records have no place for {name}."})
    invalid(client, store, key, {name: value for name, (_, value) in SENT.items()},
            **{name: f"The company's records have no place for {name}." for name in SENT})
    for place in range(3):  # and nothing in any of them passes
        nothing = {name: values[place] for name, (values, _) in SENT.items() if len(values) > place}
        reply = send(client, key, body_for(key, nothing))
        assert reply.status_code in (200, 201), reply.text


# ------------------------------------------------------------------ a card number (the company's rule EM-6)
@pytest.mark.parametrize("key", BOTH)
def test_a_card_number_in_every_text(client, store, key):
    for text in (CARD, "4111-1111-1111-1111", "Pay with 4111111111111111 please",
                 "ref<b>4111111111111111</b>end"):
        for name in ("body", "html_body"):
            invalid(client, store, key, {"comment": {name: text}}, comment=card())
        invalid(client, store, key, {"subject": text}, subject=card())
        invalid(client, store, key, {"raw_subject": text}, raw_subject=card())
        for ident, title in ((5000103, "Order"), (5000104, "Invoice"), (5000105, "Site address"), (5000106, "Job number"),
                             (5000107, "Asset tag"), (5000108, "Help topic")):
            refused(client, store, key, body_for(key, {"custom_fields": [{"id": ident, "value": text}]}),
                    base(("invalid", f"{title}: {card()}", ident, TEXT)))
    # a number that is whole only without its tags: a field of HTML loses them, a plain field keeps them
    invalid(client, store, key, {"comment": {"html_body": "<b>4111 1111</b> <i>1111 1111</i>"}}, comment=card())
    invalid(client, store, key, {"subject": "4111 1111\n1111 1111"}, subject=card())  # one line makes it whole
    invalid(client, store, key, {"tags": ["4111111111111111", "a:4111-1111-1111-1112"]},
            tags=[("invalid", card()), ("invalid", card("1112"))])
    invalid(client, store, key, {"comment": {"body": "4111111111111111 and 4000000000000002"}}, comment=card("1111 and 0002"))
    reply = send(client, key, body_for(key, {"subject": "Card ending 1111", "comment": {"body": "It ends 1111"}, "tags": ["1111"]}))
    assert reply.status_code in (200, 201), reply.text


def test_a_card_number_in_a_note_and_in_a_description(client, store):
    invalid(client, store, OPEN, {"comment": {"body": CARD, "public": False}}, comment=card())
    rest = {name: value for name, value in LEAST.items() if name != "comment"}
    refused(client, store, None, {**rest, "description": CARD}, details(description=("invalid", card())))


# ------------------------------------------------------------------ the order of the checks
CLOSED_BODY = {"error": "RecordInvalid", "description": "Record validation errors",
               "details": {"status": [{"description": "One of the updates to a closed ticket was rejected"}]}}


@pytest.mark.parametrize("sent", [{}, {"status": "open"}, {"status": "closed"}, {"comment": {"body": "x", "public": False}},
                                  {"tags": ["a b"]}, {"safe_update": True}, {"external_id": CLOSED}])
def test_a_closed_ticket_takes_nothing(client, store, sent):
    refused(client, store, CLOSED, sent, CLOSED_BODY)
    assert last(store)["reason"] == "TKT-4131 is closed. A closed ticket cannot be changed."


def test_a_ticket_closed_here_takes_nothing_more(client, store):
    assert put(client, OPEN, {"status": "closed"}).status_code == 200
    refused(client, store, OPEN, {"status": "open"}, CLOSED_BODY)


def test_a_ticket_that_is_not_there_comes_first(client, store):
    before = picture(store)
    for given in ("9999", "1002601", "TKT-4101", "0", "4101.5"):
        reply = client.put(f"{API}/tickets/{given}", headers=H, json={"ticket": {"tags": ["a b"]}})
        assert (reply.status_code, reply.json()) == (404, NOT_FOUND), given
    assert picture(store) == before


@pytest.mark.parametrize("key", BOTH)
@pytest.mark.parametrize("body, name, kind, says", [
    ({}, "ticket", "blank", "Field ticket is missing."), ({"ticket": None}, "ticket", "invalid", "Field ticket must be an object."),
    ({"ticket": {"priority": "fast"}}, "priority", "invalid", "Field ticket.priority must be one of: urgent, high, normal, low."),
    ({"ticket": {"priority": None}}, "priority", "invalid", "Field ticket.priority must be a string."),
    ({"ticket": {"comment": {"body": 5}}}, "comment.body", "invalid", "Field ticket.comment.body must be a string."),
    ({"ticket": {"comment": None}}, "comment", "invalid", "Field ticket.comment must be an object."),
    ({"ticket": {"requester_id": None}}, "requester_id", "invalid", "Field ticket.requester_id must be a whole number."),
    ({"ticket": {"custom_fields": [{"value": 1}]}}, "custom_fields.id", "blank", None),
    ({"ticket": {"tags": "a b"}}, "tags", "invalid", None), ({"ticket": {"colour": "red"}}, "colour", "invalid", None),
    ({"ticket": {"url": "x"}}, "url", "invalid", None), ([1], "body", "invalid", None)])
def test_what_the_shared_code_finds_in_the_body(client, store, key, body, name, kind, says):
    before = picture(store)
    url = f"{API}/tickets/4118" if key else f"{API}/tickets"
    reply = client.request("PUT" if key else "POST", url, headers=H, json=body)
    found = reply.json()
    assert reply.status_code == 422 and set(found["details"]) == {name}, reply.text
    [entry] = found["details"][name]
    assert entry["type"] == kind and (says is None or entry["description"] == says)
    assert found == details(**{name: (kind, entry["description"])}) and picture(store) == before


def test_what_stands_beside_the_body(client, store):
    before = picture(store)
    reply = client.post(f"{API}/tickets?include=brands", headers=H, json={"ticket": LEAST})
    assert reply.status_code == 400 and reply.json()["error"] == "Invalid include parameter: brands"
    reply = client.post(f"{API}/tickets?async=true", headers=H, json={"ticket": LEAST})
    assert reply.status_code == 400 and reply.json()["error"] == "Invalid async parameter: true"
    for url, method in ((f"{API}/tickets", "POST"), (f"{API}/tickets/4118", "PUT")):
        reply = client.request(method, url, headers=H, content=b"{ticket")
        assert reply.status_code == 400 and reply.json()["error"]["title"] == "Invalid JSON"
        reply = client.request(method, f"{url}?user=CNT-2601", headers=H, json={"ticket": LEAST})
        assert (reply.status_code, reply.json()) == (401, {"error": "Couldn't authenticate you"})
        assert client.request(method, url, json={"ticket": LEAST}).status_code == 401
    assert picture(store) == before
    assert client.post(f"{API}/tickets?async=false", headers=H, json={"ticket": LEAST}).status_code == 201


# ------------------------------------------------------------------ whole or nothing
def test_an_update_that_is_good_but_for_its_last_field(client, store):
    good = {"subject": "New", "requester_id": 1002603, "priority": "high", "tags": ["a"], "assignee_id": 2003385,
            "status": "solved", "comment": {"body": "Done"}, "custom_fields": [{"id": 5000103, "value": "ORD-1"}]}
    invalid(client, store, OPEN, {**good, "system_metadata": {"a": 1}},
            system_metadata="The company's records have no place for system_metadata.")
    invalid(client, store, OPEN, {**good, "comment": {"body": "Done", "author_id": 99}},
            comment="99 is no employee and no contact of this ticket's customer.")
    assert put(client, OPEN, good).status_code == 200


def test_several_faults_of_an_update_stand_together(client, store):
    expected = details(
        subject=("invalid", card()), priority=("invalid", "x"), tags=("invalid", 'The tag "a b" has a space in it.'),
        assignee_id=("invalid", "There is no user 99."), group_id=("invalid", "There is no group 98."),
        comment=[("blank", "The comment has no text."), ("invalid", "The company's records have no place for uploads."),
                 ("invalid", "An internal note is written by an employee.")],
        status=("invalid", "A ticket that is no longer new cannot be made new again."))
    del expected["details"]["priority"]
    refused(client, store, OPEN, {
        "subject": CARD, "tags": ["a b"], "assignee_id": 99, "group_id": 98, "status": "new",
        "comment": {"uploads": ["x"], "public": False, "author_id": 1002601}}, expected)


def test_the_company_s_key_is_in_no_refusal():
    """A key of 8 characters or more is refused at the front (test_named_zendesk_key.py), so this one is shorter."""
    client, store = with_a_short_key()
    for key in (SHORT, SHORT.lower(), SHORT.upper()):
        for sent in ({"tags": [f"{key}#"]}, {"tags": ["x" * 97 + key + "#"]}, {"requester": key},
                     {"custom_fields": [{"id": 5000101, "value": "x" * 97 + key}]},
                     {"custom_fields": [{"id": 5000108, "value": key}]}, {"safe_update": True, "updated_stamp": key},
                     {"requester": {"email": "a", key: 1}}):
            reply = put(client, OPEN, sent)
            for text in (reply.text, str(last(store))):
                assert reply.status_code == 422 and key not in text and "key_" not in text.lower() and "xk" not in text.lower(), text


def test_a_change_is_not_stopped_by_what_the_ticket_holds_already(client, store):
    """Only the texts of the call are looked at: a card number that a record holds stops nothing."""
    store.data["su_tickets"][OPEN]["description"] = f"Paid with {CARD}"
    reply = put(client, OPEN, {"priority": "high"})
    assert reply.status_code == 200 and "4111 1111" not in reply.text
    store.data["su_tickets"][OPEN]["description"] = "x"
    changed(client, store, OPEN, {"priority": "low"}, {"priority": "low"}, [
        {"what": "priority changed", "from": "high", "to": "low"}])
