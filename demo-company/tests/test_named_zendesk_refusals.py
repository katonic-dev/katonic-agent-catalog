"""What the Zendesk door refuses: every case of the design that a call can reach, with the body written out, and the
cases that only the door's own code raises, through the helpers the other files of the door use."""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.named.routes import Fault, RouteCall
from company_demo.named.zendesk import DOOR, shared
from conftest import H, create_app, make_env
from named_key_outside import SHORT, with_a_short_key
from named_zendesk_second import ADMIN, AGENT, MCP, READ, REST, basic, get, last, tool

INVALID_TEXT = "Record validation errors"
NOT_FOUND = {"error": "RecordNotFound", "description": "Not found"}
NO_ENDPOINT = {"error": "InvalidEndpoint", "description": "Not found"}
NO_SUCH_PERSON = {"error": "Couldn't authenticate you"}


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


@pytest.fixture()
def call(app, store):
    """A call of a route, as its code is handed one."""
    def of(route="ListTickets", **options):
        return RouteCall(ctx=app.state.ctx, door=DOOR, route=route, record=DOOR.api["routes"][route], options=options)

    return of


def refused(reply, status, expected):
    assert reply.status_code == status, reply.text
    assert reply.headers["x-demo-data"] == "simulated" and reply.json() == expected


# ------------------------------------------------------------------ the credential and the person
def test_no_key(client, store):
    for headers in ({}, {"Authorization": "Digest abc"}):
        refused(client.get(f"{REST}/api/v2/tickets", headers=headers), 401,
                {"error": {"title": "Unauthorized", "message": "Send the company's key as a Bearer token."}})
    assert store.calls == []


def test_a_wrong_bearer_key(client, store):
    refused(get(client, "/tickets", headers={"Authorization": "Bearer nope"}), 401,
            {"error": "invalid_token", "error_description": "This key is not the company's key."})
    assert store.calls == []


FORM = "Basic needs the user part EMP-3043/token, with an employee's id before the slash, and the key as password."


@pytest.mark.parametrize("path, headers, says", [
    ("/tickets", {"X-API-Key": "nope-secret"}, "This key is not the company's key."),
    ("/tickets", basic("EMP-3384/token", "nope-secret"), "This key is not the company's key."),
    ("/tickets", basic("EMP-3384"), FORM), ("/tickets", basic("EMP-3384/password", "nope-secret"), FORM),
    ("/chat/chats", basic("EMP-3043/token"), "The chat routes take a Bearer token only."),
    ("/chat/chats/CHT-4401", basic("EMP-3043/token", "nope-secret"), "The chat routes take a Bearer token only."),
])
def test_a_wrong_key_in_another_form_gets_the_short_answer_and_the_log_says_why(client, store, caplog, path, headers, says):
    with caplog.at_level(logging.WARNING, logger="demo-company"):
        refused(get(client, path, headers=headers), 401, NO_SUCH_PERSON)
    told = [record for record in caplog.records if record.name == "demo-company.named.zendesk"]
    assert [record.getMessage() for record in told] == [f"The Zendesk door refused a key. {says}"]
    assert told[0].levelno == logging.WARNING and "nope-secret" not in caplog.text and store.calls == []


@pytest.mark.parametrize("user", ["EMP-9999", "CNT-2601", "EMP-3032", "2003384"])
def test_a_person_the_door_does_not_act_as(client, store, user):
    says = (f"{user} is not an employee of customer service. Name one of its 19 employees, such as EMP-3384, or nobody: then "
            "the door acts as EMP-3043.")
    for how in ({"path": f"/tickets?user={user}"}, {"path": "/tickets", "headers": {**H, "X-Demo-User": user}},
                {"path": "/tickets", "headers": basic(f"{user}/token")}):
        refused(get(client, **how), 401, NO_SUCH_PERSON)
        assert last(store)["reason"] == says
    assert tool(client, "C_zendesk-public-api_list_tickets", {}, f"{MCP}?user={user}") == (True, NO_SUCH_PERSON)
    assert last(store)["reason"] == says


def test_the_19_employees_are_accepted_and_nobody_else(app, store):
    accepted = [key for key in [*store.data["rg_employees"], *store.data["su_contacts"]] if shared.accepts(app.state.ctx, key)]
    assert len(accepted) == 19 and {store.data["rg_employees"][key]["department_id"] for key in accepted} == {"DEP-21"}


def test_who_acts_and_who_may_do_what_an_administrator_does(call):
    assert shared.acting(call()) == shared.administrator(call()) == ADMIN
    assert shared.acting(call(user=AGENT)) == AGENT
    with pytest.raises(Exception) as stopped:
        shared.administrator(call(user=AGENT))
    says = "Only an administrator may do this. EMP-3384 is an agent; EMP-3043 is the administrator."
    assert (stopped.value.status, stopped.value.payload) == (403, {"error": "Forbidden", "description": says})
    with pytest.raises(Exception) as stopped:
        shared.acting(call(user="EMP-9999"))
    assert (stopped.value.status, stopped.value.payload) == (401, NO_SUCH_PERSON)


# ------------------------------------------------------------------ the address
def test_a_path_the_door_does_not_have(client, store):
    for path in ("/tickets/4101/merge", "/ticket", "/Tickets", "/users/me/session", "/brands", "", "//tickets"):
        refused(get(client, path), 404, NO_ENDPOINT)
        assert last(store)["reason"] == "This door has no such path."


def test_a_method_a_path_does_not_take(client, store):
    reply = client.patch(f"{REST}/api/v2/tickets/4101", headers=H, json={})
    refused(reply, 404, NO_ENDPOINT)
    assert reply.headers["allow"] == "GET, PUT"
    assert last(store)["reason"] == "This address does not take this method. It takes GET, PUT."
    refused(client.delete(f"{REST}/api/v2/users/me", headers=H), 404, NO_ENDPOINT)


def test_a_change_at_an_address_that_reads(client, store):
    says = "This address only reads. Use the address under rest to change records."
    for url in (f"{READ}/tickets", f"{REST}/api/v2/tickets?effects=read"):
        refused(client.post(url, headers=H, json={"ticket": {}}), 403, {"error": {"title": "Forbidden", "message": says}})
        assert last(store)["reason"] == says
    reply = get(client, "/tickets?effects=,")  # names nothing, so it serves nothing
    assert reply.status_code == 403 and "empty effects" in reply.json()["error"]["message"]


@pytest.mark.parametrize("path, kind", [
    ("/tickets/9999", "ticket"), ("/tickets/9999/comments", "ticket"), ("/users/1009999", "user"), ("/users/4101", "user"),
    ("/users/2003032", "user"), ("/organizations/3000999", "organization"), ("/organizations/1002601", "organization"),
    ("/groups/4000009", "group"), ("/groups/3000601", "group"), ("/ticket_fields/5000100", "ticket field"),
    ("/ticket_fields/4101", "ticket field"), ("/tickets/1002601", "ticket"), ("/tickets/0", "ticket"),
    ("/tickets/-4101", "ticket")])
def test_a_record_that_is_not_there(client, store, path, kind):
    refused(get(client, path), 404, NOT_FOUND)
    assert last(store)["reason"] == f"There is no {kind} with the id {path.split('/')[2]}."


@pytest.mark.parametrize("path", ["/tickets/TKT-4101", "/tickets/x/comments", "/users/EMP-3043", "/users/meme",
                                  "/organizations/CUS-601", "/groups/assignable", "/ticket_fields/category", "/tickets/4101.5"])
def test_a_word_where_an_id_stands(client, store, path):
    refused(get(client, path), 404, NOT_FOUND)
    assert last(store)["reason"].startswith("There is no record at this address. Parameter ")


# ------------------------------------------------------------------ values, by route and place
def test_a_header_or_an_effect_that_does_not_fit(client):
    twice = [("X-API-Key", H["X-API-Key"]), ("X-Demo-User", AGENT), ("X-Demo-User", ADMIN)]
    reply = client.get(f"{REST}/api/v2/tickets", headers=twice)
    refused(reply, 400, {"error": f"Invalid X-Demo-User parameter: {AGENT},{ADMIN}",
                         "description": "Header X-Demo-User is sent more than once. Send it once."})
    reply = get(client, "/tickets?effects=fly").json()
    assert reply["error"] == "Invalid effects parameter: fly"


def test_a_value_is_shown_without_the_key_and_cut(client):
    short, _ = with_a_short_key()  # a longer key is refused at the front
    for key in (SHORT, SHORT.lower()):
        assert get(short, "/tickets", sort_by=f"a{key}b").json()["error"] == "Invalid sort_by parameter: a***b"
    assert get(client, "/tickets", sort_by="x" * 900).json()["error"] == "Invalid sort_by parameter: " + "x" * 200


def test_the_search_without_its_query(client, store):
    refused(get(client, "/search"), 400, {"error": "Invalid query parameter", "description": "Parameter query is missing."})
    assert last(store)["reason"] == "Parameter query is missing."


def test_the_help_centre_has_a_layout_of_its_own(client):
    refused(get(client, "/help_center/sections", sort_by="age"), 400,
            {"errors": {"sort_by": ["Parameter sort_by must be one of: position, created_at, updated_at."]}})
    refused(get(client, "/help_center/sections/9000003", include="categories"), 400,
            {"errors": {"include": ["This door does not serve the parameter include: no side data here."]}})
    refused(get(client, "/help_center/en-gb/articles/12000005", page="2"), 400,
            {"errors": {"page": ["This door does not serve the parameter page: the answer is one record."]}})
    refused(get(client, "/help_center/sections?page[size]=101"), 400, {"errors": [
        {"code": "InvalidPaginationParameter", "title": "page[size] must be a positive integer <= 100; got 101"}]})
    refused(client.put(f"{REST}/api/v2/help_center/articles/12000005", headers=H, json={}), 400,
            {"errors": {"article": ["Field article is missing."]}})
    refused(get(client, "/channels/voice/stats/account_overview", phone_number_ids="1"), 400, {
        "error": "Invalid phone_number_ids parameter: 1",
        "description": "This door does not serve the parameter phone_number_ids: the company records no phone numbers."})


def test_the_body_of_a_ticket_has_the_layout_of_a_record_that_is_not_valid(client):
    def sent(content, query="", url=f"{REST}/api/v2/tickets"):
        return client.post(f"{url}{query}", headers=H, json=content)

    def details(name, kind, says):
        return {"error": "RecordInvalid", "description": INVALID_TEXT, "details": {name: [{"type": kind, "description": says}]}}

    refused(sent({}), 422, details("ticket", "blank", "Field ticket is missing."))
    refused(sent({"ticket": 5}), 422, details("ticket", "invalid", "Field ticket must be an object."))
    reply = sent({"ticket": {"colour": "red"}})
    assert reply.status_code == 422 and list(reply.json()["details"]) == ["colour"]
    reply = sent({"ticket": {"subject": 5}})
    assert reply.status_code == 422 and list(reply.json()["details"]) == ["subject"]
    refused(sent({"ticket": {}}, "?async=true"), 400, {
        "error": "Invalid async parameter: true",
        "description": "This door does not serve the parameter async: send it as false or leave it out."})


def test_a_body_that_cannot_be_read(client):
    url = f"{REST}/api/v2/tickets"
    refused(client.post(url, headers=H, content="{"), 400,
            {"error": {"title": "Invalid JSON", "message": "The body cannot be read as JSON."}})
    refused(client.post(url, headers=H, content=b" " * (5 * 1024 * 1024 + 1)), 413,
            {"error": {"title": "Request too large", "message": "The body is over 5 MB. Send a smaller one."}})


# ------------------------------------------------------------------ the helpers of the other files
FIELD = {"type": "invalid", "description": "Category: late is no option.", "error": None, "ticket_field_id": 5000101,
         "ticket_field_type": "FieldTagger"}


@pytest.mark.parametrize("made, status, expected, reason", [
    (lambda c: shared.bad_search(c, "Not that."), 422, {"error": "invalid", "description": "Not that."}, "Not that."),
    (lambda c: shared.past_the_search(c, "Too far."), 422,
     {"error": "Insufficient Resource Error", "description": "Too far."}, "Too far."),
    (lambda c: shared.conflict(c, "It was changed."), 409, {"error": "UpdateConflict", "description": "It was changed."},
     "It was changed."),
    (lambda c: shared.closed_ticket(c, "TKT-4101 is closed."), 422,
     {"error": "RecordInvalid", "description": INVALID_TEXT, "details": {
         "status": [{"description": "One of the updates to a closed ticket was rejected"}]}}, "TKT-4101 is closed."),
    (lambda c: shared.help_centre(c, {"title": ["Needed."], "locale": ["Needed too."]}), 400,
     {"errors": {"title": ["Needed."], "locale": ["Needed too."]}}, "Needed. Needed too."),
    (lambda c: shared.invalid(c, {"subject": [shared.entry("blank", "Send one.")], "base": [
        shared.field_entry("invalid", "Category", "late is no option.", 5000101, "FieldTagger")]}), 422,
     {"error": "RecordInvalid", "description": INVALID_TEXT, "details": {
         "subject": [{"type": "blank", "description": "Send one."}], "base": [FIELD]}}, "Send one. Category: late is no option."),
    (lambda c: shared.bad_value(c, "ids", ["a", "b"], "Not those."), 400,
     {"error": "Invalid ids parameter: a,b", "description": "Not those."}, "Not those."),
])
def test_the_helpers_give_the_layout_and_the_sentence(call, made, status, expected, reason):
    gave = made(call())
    assert (gave.status, gave.payload, gave.reason) == (status, expected, reason)


def test_the_place_and_the_route_choose_the_layout_of_a_value(call):
    ticket = shared.bad_value(call("UpdateTicket"), "ticket.custom_fields[0].id", 7, "No.", "body")
    assert ticket.status == 422 and list(ticket.payload["details"]) == ["custom_fields.id"]
    article = shared.bad_value(call("UpdateArticle"), "article.title", "x", "No.", "body")
    assert (article.status, article.payload) == (400, {"errors": {"title": ["No."]}})
    for name, shown in (("translation.body", "body"), ("article.translations[0].title", "translations.title"),
                        ("article", "article"), ("translation", "translation"), ("", "body")):
        gave = shared.bad_value(call("UpdateTranslation"), name, "x", "No.", "body")
        assert (gave.status, gave.payload) == (400, {"errors": {shown: ["No."]}}), name


def test_a_repeated_key(call):
    says = "Request parameters don't match the given idempotency key"
    gave = shared.refusal(Fault("repeated_key", 400, "The key was sent before.", "Idempotency-Key", place="header"))
    assert (gave.status, gave.payload) == (400, {"error": "IdempotentRequestError", "description": says})


def test_a_size_without_a_value_leaves_the_last_words_out():
    gave = shared.refusal(Fault("bad_value", 400, "It lacks.", "page[size]", place="query"))
    assert gave.payload["errors"][0]["title"] == "page[size] must be a positive integer <= 100"


def test_every_recorded_case_has_a_layout_with_its_recorded_status():
    recorded = load_spec("zendesk")["api"]["errors"]
    assert set(shared._LAYOUTS) == set(recorded) and not any("part" in entry for entry in recorded.values())
    for case, entry in recorded.items():
        detail = {"details": {"x": ["y"]}} if case in ("invalid", "help_centre") else {}
        gave = shared.refusal(Fault(case, entry["status"], "A sentence.", "thing", route="CreateTicket", place="body",
                                    detail=detail))
        assert gave.status == (422 if case in ("bad_value", "not_served") else entry["status"]), case
        json.dumps(gave.payload)
