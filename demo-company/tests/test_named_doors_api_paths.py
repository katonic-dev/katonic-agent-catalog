"""The API face of a named door, on two made-up doors: what stops the service, the paths, the methods, the versions, the
key, who is calling, the narrower addresses, and the order of the checks. Expected sentences are written out here."""

import base64
import json

import pytest
from fastapi.testclient import TestClient

from company_demo.named import install_door
from company_demo.named.api_spec import Paths
from conftest import H, KEY, create_app, make_env
from named_doors_made_up import (  # noqa: F401  (app, store and client are fixtures)
    A, ADVISER, B, BOXES, MB, OTHER_SELLER, SELLER, SPEC_A, SPEC_B, THINGS, app, basic, boom, client, door_a, last,
    one_door, post, refused, route, rpc, sales_of, state, store, with_doors
)
from named_key_outside import SAYS, SHORT, with_a_short_key

# ------------------------------------------------------------ the routes served are the recorded ones

@pytest.mark.parametrize("change, says", [
    (lambda s, r, g: r.pop("Boom"), "The route Boom has no code."),
    (lambda s, r, g: r.update(Extra=boom), "There is code for the route Extra, which the spec does not record."),
    (lambda s, r, g: g.update(refusal=None), "The spec records an API and the door gives no refusal."),
    (lambda s, r, g: g.update(accepts=None), "The spec records an API and the door gives no accepts."),
    (lambda s, r, g: s.pop("api"), "The door gives routes, a refusal or accepts, and its spec records no API."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(path="api/{version}/things/search"),
     "The paths GET api/{version}/things/search (SearchThings) and GET api/{version}/things/search (Boom) cannot be told apart."),
    (lambda s, r, g: s["api"]["routes"]["ThingCard"].update(path="api/{version}/accounts/{other}", params={
        "type": "object", "properties": {"other": {"type": "string"}}}),
     "The paths GET api/{version}/accounts/{thing_id} (ShowThing) and GET api/{version}/accounts/{other} (ThingCard) cannot be told apart."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(method="TRACE"),
     "The route Boom has the method 'TRACE'. Use one of GET, POST, PUT, PATCH, DELETE."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(effect="draft"), "The route Boom has the effect 'draft'. Use read or change."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(effect="change"), "The route Boom changes and has the method GET."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].pop("answers"), "The route Boom records no status of its success under answers."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(summary=""), "The route Boom has no summary."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(sources=[]), "The route Boom has no sources."),
    (lambda s, r, g: s["api"]["routes"]["ShowThing"].update(params={}),
     "The route ShowThing must describe under params every name of its paths and no other: thing_id."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(path="api/{version}/boom.json"),
     "The route Boom has a path that ends with a suffix, which is taken off before a path is compared: 'api/{version}/boom.json'."),
    (lambda s, r, g: s["api"]["routes"]["Boom"].update(query={"properties": {"user": {"type": "string"}}}),
     "The route Boom records the query parameter user, which is a word of this service."),
    (lambda s, r, g: s["api"]["routes"]["ListThings"]["not_served"].update(town=None),
     "The route ListThings records town under query and under not_served."),
    (lambda s, r, g: s["api"]["routes"]["ListThings"]["paging"].update(cursor="alone"),
     "The route ListThings records a cursor of the form alone, which is not built yet. Use with_query."),
    (lambda s, r, g: s["api"]["routes"]["ListThings"]["paging"].pop("cursor_in"),
     "The route ListThings records a cursor and does not name, under cursor_in, the parameter that carries it."),
    (lambda s, r, g: s["api"]["routes"]["ListThings"]["paging"].update(cursor_in=["page[after]", "page[back]"]),
     "The route ListThings records a cursor and does not name, under cursor_in, the parameter that carries it."),
    (lambda s, r, g: s["api"]["errors"].update(bad_search={"layout": "ours"}),
     "The case bad_search records no status of an error."),
    *[(lambda s, r, g, case=case: s["api"]["errors"].pop(case), f"The API does not record the case {case}, which a request can reach.")
      for case in ("no_key", "wrong_key", "unknown_user", "no_route", "wrong_method", "read_only", "not_json", "too_large",
                   "not_served", "bad_value", "missing", "unknown_field", "fault", "bad_cursor", "repeated_key",
                   "retired_version")],
    (lambda s, r, g: s["api"].update(links="short"), "The API records links as 'short'. Use full or from_base."),
    (lambda s, r, g: s["api"].update(acts_as="robot"), "The API records acts_as as 'robot'. Use user or account."),
    (lambda s, r, g: s["api"]["users"].update(default="Jane"), "The API names no default employee under users."),
    (lambda s, r, g: s["api"].update(real_base="https://alpha.vendor.example/api"),
     "The real_base of the API must be a scheme and a host, without a path."),
    (lambda s, r, g: s["api"]["routes"]["Chat"].update(credential=["Bearer"]),
     "The route Chat records the credential ['Bearer']. Use a list with bearer, basic or both."),
    (lambda s, r, g: s["api"]["routes"]["Chat"].update(credential="bearer"),
     "The route Chat records the credential 'bearer'. Use a list with bearer, basic or both."),
    (lambda s, r, g: (s["api"]["credential"].pop("basic"), s["api"]["routes"]["Chat"].update(credential=["basic"])),
     "The route Chat takes a key as Basic alone, and the API records no Basic."),
    (lambda s, r, g: s["servers"][0].update(path="rest"), "The path of server main is not usable: 'rest'."),
    (lambda s, r, g: s["servers"][0].update(path="rest-read/x"), "The path of server main is not usable: 'rest-read/x'."),
    (lambda s, r, g: s["servers"][0].update(id="api"), "A server has the id api, which the list of calls keeps for the API face."),
])
def test_a_spec_with_an_api_and_its_code_that_do_not_agree_stop_the_service(change, says):
    with pytest.raises(RuntimeError) as stopped:
        door_a(change)
    assert says in str(stopped.value)


def test_a_door_that_does_not_accept_its_own_default_employee_stops_the_service(app):
    door = door_a(lambda s, r, g: s["api"]["users"].update(default=ADVISER))
    with pytest.raises(RuntimeError) as stopped:
        install_door(sales_of(app), app.state.ctx, door)
    assert "The named door alphadesk does not accept its own default employee, EMP-3384." in str(stopped.value)


# ------------------------------------------------------------ the matcher, without a server

@pytest.fixture(scope="module")
def paths_a():
    return Paths(SPEC_A["api"])


@pytest.mark.parametrize("method, path, came_to", [
    ("GET", "api/v3/things", "ListThings"),
    ("GET", "/api/v3/things", "ListThings"),
    ("GET", "api/v3/things/search", "SearchThings"),        # fixed before named
    ("GET", "api/v3/things/35", "ShowNumber"),              # a pattern that fits before a plain name
    ("GET", "api/v3/things/0035", "ShowNumber"),
    ("GET", "api/v3/things/+35", "ShowThing"),              # a pattern is compared with the text as it was sent
    ("GET", "api/v3/things/%2B35", "ShowThing"),
    ("GET", "api/v3/things/-5", "ShowThing"),
    ("GET", "api/v3/things/ACC-1201", "ShowThing"),
    ("GET", "api/v3/accounts/ACC-1201", "ShowThing"),       # the second path of the route
    ("GET", "api/v3/things.json", "ListThings"),            # the suffix
    ("GET", "api/v3/things/ACC-1201.json", "ShowThing"),
    ("GET", "api/v3/things/", "ListThings"),                # one slash at the end
    ("GET", "api/v3/things//", "no_route"),
    ("GET", "api//v3/things", "no_route"),                  # an empty segment
    ("GET", "api/v3/./things", "no_route"),
    ("GET", "api/v3/things/..", "no_route"),
    ("GET", "api/v3/things/%2E%2E", "no_route"),
    ("GET", "api/v3/Things", "no_route"),                   # upper and lower case
    ("GET", "api/v3/th%69ngs", "ListThings"),               # decoded once
    ("GET", "api/v3/th%2569ngs", "no_route"),
    ("GET", "api/v3/things/%FF", "no_route"),               # not UTF-8
    ("GET", "", "no_route"),
    ("GET", "/", "no_route"),
    ("GET", "api/v3/things/" + "x" * 1986, "ShowThing"),    # 2,000 characters
    ("GET", "api/v3/things/" + "x" * 1987, "no_route"),
    ("HEAD", "api/v3/things", "ListThings"),
    ("PUT", "api/v3/things/ACC-1201", "RenameThing"),
    ("DELETE", "api/v3/things/ACC-1201", "DeleteThing"),
    ("PUT", "api/v3/things/35", "RenameThing"),             # the pattern of a GET hides no other method
    ("DELETE", "api/v3/things/35", "DeleteThing"),
    ("HEAD", "api/v3/things/35", "ShowNumber"),
    ("GET", "api/v1/things", "ListThings"),                 # the version is looked at later
])
def test_the_matcher(paths_a, method, path, came_to):
    found = paths_a.match(method, path)
    assert (found.route or found.kind) == came_to


def test_the_matcher_gives_the_values_the_version_and_the_path_that_fitted(paths_a):
    found = paths_a.match("GET", "api/v2/accounts/a%2Fb%20c.json")
    assert (found.route, found.path, found.values, found.version) == (
        "ShowThing", "api/{version}/accounts/{thing_id}", (("thing_id", "a/b c"),), "v2")


@pytest.mark.parametrize("method, path, allow", [
    ("PATCH", "api/v3/things/ACC-1201", ("GET", "PUT", "DELETE")),
    ("OPTIONS", "api/v3/things", ("GET", "POST")),
    ("POST", "api/v3/things/search", ("GET",)),   # the path decides first, then the method
    ("PATCH", "api/v3/things/35", ("GET", "PUT", "DELETE")),   # patterns left aside
    ("DELETE", "api/v3/things/search", ("GET",)),
])
def test_the_matcher_lists_the_methods_of_the_path_that_fitted(paths_a, method, path, allow):
    found = paths_a.match(method, path)
    assert (found.kind, found.allow, found.route) == ("wrong_method", allow, "")


def test_a_listed_word_goes_before_a_plain_name_and_a_value_out_of_pattern_still_finds_its_path():
    paths = Paths(SPEC_B["api"])
    assert paths.match("GET", "crm/deals/schema").route == "getSchema"
    assert paths.match("GET", "crm/deals/other").route == "getAnything"
    assert paths.match("GET", "crm/objects/boxes").route == "getBoxes"
    assert paths.match("GET", "crm/objects/boxes/wrong").route == "getBox"


def patterned(**patterns):
    """The matcher of an API whose routes are GET items/{one}/{two}, each with the patterns given for its two names."""
    routes = {ident: route("GET", "items/{one}/{two}", "read", params={"type": "object", "properties": {
        name: {"type": "string", **({"pattern": pattern} if pattern else {})} for name, pattern in zip(("one", "two"), two)}})
        for ident, two in patterns.items()}
    return Paths({"routes": routes})


def test_a_path_whose_patterns_all_fit_goes_before_one_that_misses_and_the_plainest_takes_what_fits_none():
    paths = patterned(Half=("^[0-9]+$", "^[0-9]+$"), Plain=("", ""))
    assert paths.match("GET", "items/1/2").route == "Half"
    assert paths.match("GET", "items/1/x").route == "Plain"  # its first value has the pattern and its second has not
    paths = patterned(Both=("^[0-9]+$", "^[0-9]+$"), First=("^[a-z]+$", ""))
    assert paths.match("GET", "items/1/2").route == "Both" and paths.match("GET", "items/a/2").route == "First"
    assert paths.match("GET", "items/A/2").route == "First"  # it fits neither: the route with fewer patterns answers


def test_of_two_patterns_that_both_fit_the_one_recorded_first_wins():
    digits, words = ("^[0-9]+$", ""), ("^[0-9A-Z]+$", "")
    assert patterned(Digits=digits, Words=words).match("GET", "items/35/x").route == "Digits"
    assert patterned(Words=words, Digits=digits).match("GET", "items/35/x").route == "Words"


def test_a_pattern_of_one_method_leaves_the_other_methods_served(client, store):
    accounts_ = store.data["sl_accounts"]
    accounts_["35"] = {**accounts_["ACC-1201"], "id": "35"}
    assert client.get(f"{THINGS}/35", headers=H).json() == {"number": 35, "kind": "int"}
    named = client.put(f"{THINGS}/35", headers=H, json={"name": "Thirty-five"})
    assert named.status_code == 200 and accounts_["35"]["name"] == "Thirty-five" and last(store)["operation"] == "RenameThing"
    other = client.patch(f"{THINGS}/35", headers=H)
    refused(other, 405, "wrong_method", "This address does not take this method. It takes GET, PUT, DELETE.")
    assert other.headers["allow"] == "GET, PUT, DELETE"
    assert client.delete(f"{THINGS}/35", headers=H).status_code == 204 and "35" not in accounts_
    for text in ("+35", "-5"):
        assert client.get(f"{THINGS}/{text}", headers=H).json()["error"] == "RecordNotFound"
        assert last(store)["operation"] == "ShowThing"


def test_a_value_out_of_pattern_is_refused_as_a_value_where_the_method_has_no_plain_path():
    def numbers_only(spec, routes, given):
        spec["api"]["routes"]["ShowThing"].update(path="api/{version}/accounts/{thing_id}", also=[])

    app, client = one_door(numbers_only)
    assert client.get(f"{THINGS}/35", headers=H).status_code == 200
    for text, says in (("+35", "Parameter number does not have the form ^[0-9]+$."),
                       ("ACC-1201", "Parameter number must be a whole number.")):
        body = refused(client.get(f"{THINGS}/{text}", headers=H), 400, "bad_value", says)
        assert (body["about"], body["place"], body["more"]) == ("number", "path", {"value": text})
        assert last(app.state.ctx.store)["operation"] == "ShowNumber"
    assert client.put(f"{THINGS}/+35", headers=H, json={"name": "x"}).json()["error"] == "RecordNotFound"

    def and_no_such_record(spec, routes, given):
        numbers_only(spec, routes, given)
        spec["api"]["routes"]["ShowNumber"]["bad_path"] = "not_found"

    refused(one_door(and_no_such_record)[1].get(f"{THINGS}/+35", headers=H), 404, "not_found",
            "There is no record at this address. Parameter number does not have the form ^[0-9]+$.")


def test_an_encoded_slash_stays_inside_its_segment_on_the_way_through_the_service(client, store):
    reply = client.get(f"{THINGS}/ACC%2F1201", headers=H)
    assert reply.status_code == 404 and reply.json()["error"] == "RecordNotFound"
    assert last(store)["path"] == "/rest/api/v3/things/ACC%2F1201" and last(store)["operation"] == "ShowThing"
    in_the_address = client.get("/sales/alphadesk%2Frest/api/v3/things", headers=H)
    assert in_the_address.status_code == 404 and in_the_address.json()["error"] == "no_route"


# ------------------------------------------------------------ methods

def test_head_is_answered_as_the_get_without_a_body(client, store):
    shown = client.get(f"{THINGS}/ACC-1201", headers=H)
    head = client.head(f"{THINGS}/ACC-1201", headers=H)
    assert head.status_code == 200 and head.content == b""
    assert head.headers["content-length"] == str(len(shown.content))
    assert head.headers["content-type"] == "application/json"
    assert (last(store)["method"], last(store)["operation"], last(store)["outcome"]) == ("HEAD", "ShowThing", "answered")
    gone = client.head(f"{THINGS}/ACC-0", headers=H)
    assert gone.status_code == 404 and gone.content == b""


def test_options_and_a_wrong_method_get_the_doors_own_refusal_with_the_methods(client, store):
    reply = client.options(THINGS, headers=H)
    refused(reply, 405, "wrong_method", "This address does not take this method. It takes GET, POST.")
    assert reply.headers["allow"] == "GET, POST"
    assert (last(store)["method"], last(store)["operation"], last(store)["effect"], last(store)["outcome"]) == (
        "OPTIONS", "", None, "refused")
    assert refused(client.options(f"{A}/nowhere", headers=H), 404, "no_route")
    assert client.request("TRACE", THINGS, headers=H).status_code == 405


# ------------------------------------------------------------ the key

def test_every_form_of_the_key_opens_the_door(client):
    for headers in (H, {"Authorization": f"Bearer {KEY}"}, {"authorization": f"bearer {KEY}"}, basic(f"{SELLER}/token"),
                    basic("/token")):
        assert client.get(f"{THINGS}/ACC-1201", headers=headers).status_code == 200, headers
    assert client.get(BOXES, headers={"Authorization": f"Bearer {KEY}"}).status_code == 200


def test_a_refusal_is_told_how_the_key_came_and_that_it_lies_in_a_header(client):
    for headers, kind, form in (({}, "no_key", None), ({"X-API-Key": "wrong"}, "wrong_key", "key"),
                                ({"Authorization": "Bearer wrong"}, "wrong_key", "bearer"),
                                (basic(f"{SELLER}/token", "wrong"), "wrong_key", "basic")):
        reply = client.get(THINGS, headers=headers)
        body = refused(reply, 401, kind)
        assert reply.headers.get("x-key-form") == form and (body["place"], body["more"]) == ("header", {})
    body = refused(client.get(THINGS, headers=basic(SELLER, "secret")), 401, "wrong_key")
    assert body["more"] == {"user_form": "{user}/token"}  # and not what was sent


def test_the_first_credential_that_is_there_decides(client):
    refused(client.get(THINGS, headers={"X-API-Key": "wrong", "Authorization": f"Bearer {KEY}"}), 401, "wrong_key")
    assert client.get(THINGS, headers={"X-API-Key": KEY, "Authorization": "Bearer wrong"}).status_code == 200
    assert client.get(THINGS, headers={"X-API-Key": "  ", "Authorization": f"Bearer {KEY}"}).status_code == 200


def test_basic_is_split_at_the_first_colon_and_read_strictly():
    app = with_doors(create_app(make_env(COMPANY_API_KEY="a:b:c")))
    client = TestClient(app)
    assert client.get(THINGS, headers=basic(f"{SELLER}/token", "a:b:c")).status_code == 200
    refused(client.get(THINGS, headers=basic(f"{SELLER}/token", "a:b")), 401, "wrong_key")
    for text in ("%%%", base64.b64encode(b"\xff\xfe:a:b:c").decode(), base64.b64encode(b"no colon").decode()):
        refused(client.get(THINGS, headers={"Authorization": f"Basic {text}"}), 401, "wrong_key")


def test_a_user_part_without_its_ending_is_a_wrong_key_that_names_the_form(client, store):
    reply = client.get(THINGS, headers=basic(SELLER))
    refused(reply, 401, "wrong_key", "The user part of Authorization: Basic must have the form {user}/token.")
    assert client.get(THINGS, headers=basic(f"{SELLER}%2Ftoken")).json()["asked"]["user"] == SELLER
    assert len(store.calls) == 1


def test_a_door_without_basic_refuses_it_and_a_route_may_take_fewer_forms(client):
    refused(client.get(BOXES, headers=basic(f"{SELLER}/token")), 401, "wrong_key",
            "This address does not take a key as Authorization: Basic. Send the company's key in the header X-API-Key or "
            "as Authorization: Bearer <key>.")
    chat = f"{A}/api/v3/chat"
    refused(client.get(chat, headers=basic(f"{SELLER}/token")), 401, "wrong_key",
            "This address does not take a key as Authorization: Basic. Send the company's key in the header X-API-Key or "
            "as Authorization: Bearer <key>.")
    assert client.get(chat, headers={"Authorization": f"Bearer {KEY}"}).status_code == 200


def test_no_key_and_a_wrong_key_get_the_doors_layout_and_are_not_listed(client, store):
    for url in (THINGS, f"{A}/nowhere", A, f"{THINGS}?effects=nonsense"):
        assert refused(client.get(url), 401, "no_key", "A key is needed. Send the company's key in the header X-API-Key "
                       "or as Authorization: Bearer <key> or as Authorization: Basic, with {user}/token and the key as "
                       "the password.")["call"] == "0"
        refused(client.get(url, headers={"X-API-Key": "wrong"}), 401, "wrong_key")
        refused(client.get(url, headers={"Authorization": "Bearer wrong"}), 401, "wrong_key")
    before = state(store)
    refused(client.post(THINGS, json={"thing": {"name": "X"}}), 401, "no_key")
    assert store.calls == [] and store.calls_made == 0 and state(store) == before


def test_a_key_in_the_query_or_the_body_is_never_a_credential_and_is_not_repeated(client, store):
    refused(client.get(f"{THINGS}?api_key={KEY}"), 401, "no_key")
    reply = client.get(f"{THINGS}?api_key={KEY}", headers=H)
    refused(reply, 400, "bad_value", SAYS)  # with the key in it, it is the refusal of the front
    assert KEY not in reply.text and KEY not in json.dumps(store.calls)
    short, calls = with_a_short_key(with_doors)
    reply = short.get(f"{THINGS}?api_key={SHORT}", headers=H)
    refused(reply, 422, "not_served", "Parameter api_key would carry a key, and a key is read from a header only. Send it "
                                      "in Authorization: Bearer.")
    assert SHORT not in reply.text and SHORT not in json.dumps(calls.calls)


def test_with_the_key_check_off_any_credential_passes_and_basic_still_names_the_user():
    app = with_doors(create_app(make_env(COMPANY_AUTH="off")))
    client = TestClient(app)
    user = lambda **more: client.get(THINGS, **more).json()["asked"]["user"]  # noqa: E731
    assert user() == "the default"
    assert user(headers={"X-API-Key": "whatever"}) == "the default"
    assert user(headers=basic(f"{OTHER_SELLER}/token", "whatever")) == OTHER_SELLER
    assert user(headers=basic("no form")) == "the default"
    assert app.state.ctx.store.calls_made == 4


# ------------------------------------------------------------ who is calling

def test_the_user_comes_from_the_address_then_the_header_then_basic(client):
    def user(url=THINGS, headers=H):
        return client.get(url, headers=headers).json()["asked"]["options"]

    assert user() == {}
    assert user(headers=basic(f"{SELLER}/token")) == {"user": SELLER}
    assert user(headers={**basic(f"{SELLER}/token"), "X-Demo-User": OTHER_SELLER}) == {"user": OTHER_SELLER}
    assert user(f"{THINGS}?user={SELLER}", {**H, "X-Demo-User": OTHER_SELLER}) == {"user": SELLER}


@pytest.mark.parametrize("how", ["address", "header", "basic"])
def test_a_user_the_door_does_not_accept_is_refused_with_what_to_send(client, store, how):
    url, headers = {"address": (f"{THINGS}?user={ADVISER}", H), "header": (THINGS, {**H, "X-Demo-User": ADVISER}),
                    "basic": (THINGS, basic(f"{ADVISER}/token"))}[how]
    body = refused(client.get(url, headers=headers), 403, "unknown_user",
                   "EMP-3384 cannot act through this door. Send the id of an employee it accepts, or none, which is "
                   "EMP-3352. It accepts the employees of sales.")
    assert body["about"] == ADVISER
    assert (last(store)["operation"], last(store)["status"], last(store)["outcome"]) == ("ListThings", 403, "refused")


def test_a_header_that_may_come_once_is_refused_when_it_comes_twice(client):
    twice = [*H.items(), ("X-Demo-User", SELLER), ("X-Demo-User", OTHER_SELLER)]
    body = refused(client.get(THINGS, headers=twice), 400, "bad_value", "Header X-Demo-User is sent more than once. Send it once.")
    assert (body["place"], body["more"]) == ("header", {"value": f"{SELLER},{OTHER_SELLER}"})
    twice = [*H.items(), ("Beta-Version", "2025-09"), ("Beta-Version", "1999-01")]
    refused(client.get(BOXES, headers=twice), 400, "bad_value", "Header Beta-Version is sent more than once. Send it once.")


def test_the_account_door_accepts_every_employee_and_nobody_else(client):
    assert client.get(BOXES, headers={**H, "X-Demo-User": SELLER}).status_code == 200
    refused(client.get(BOXES, headers={**H, "X-Demo-User": "EMP-1"}), 403, "unknown_user")


# ------------------------------------------------------------ paths and methods that are not served

def test_an_unknown_path_and_a_wrong_method_are_refused_in_the_doors_layout_each_with_its_own_number(client, store):
    first = refused(client.get(f"{A}/api/v3/nothing?town=x", headers=H), 404, "no_route",
                    "This API has no such address. The page of the door lists the addresses it serves.")
    second = client.patch(f"{THINGS}/ACC-1201", headers=H, json={})
    refused(second, 405, "wrong_method", "This address does not take this method. It takes GET, PUT, DELETE.")
    assert second.headers["allow"] == "GET, PUT, DELETE"
    third = refused(client.get(A, headers=H), 404, "no_route")
    assert [first["call"], second.json()["call"], third["call"]] == ["1", "2", "3"]
    assert [(c["n"], c["operation"], c["effect"], c["outcome"], c["status"], c["path"], c["request_id"]) for c in store.calls] == [
        (1, "", None, "refused", 404, "/rest/api/v3/nothing", "1"),
        (2, "", None, "refused", 405, "/rest/api/v3/things/ACC-1201", "2"), (3, "", None, "refused", 404, "/rest", "3")]


def test_a_value_of_the_path_that_does_not_fit_gets_the_case_the_route_records(client, store):
    body = refused(client.get(f"{BOXES}/wrong", headers=H), 404, "not_found",
                   "There is no record at this address. Parameter box_id does not have the form ^ACC-[0-9]+$.")
    assert body["correlationId"] == "1"
    refused(client.patch(f"{BOXES}/wrong", headers=H, json={"properties": {}}), 400, "bad_value",
            "Parameter box_id does not have the form ^ACC-[0-9]+$.")
    assert client.get(f"{THINGS}/35", headers=H).json() == {"number": 35, "kind": "int"}
    assert client.get(f"{THINGS}/ACC-1201", headers=H).json()["id"] == "ACC-1201"


def test_a_door_may_have_two_layouts_and_a_route_its_own_status(client):
    old = client.get(f"{B}/old/boxes?count=two", headers=H)
    assert (old.status_code, old.json()) == (400, {"status": "error", "old": True,
                                                   "text": "Parameter count must be a whole number."})
    refused(client.get(f"{BOXES}/ACC-1201?x=1", headers=H), 422, "bad_value",
            "Unknown parameter x. This route takes no parameters.")


# ------------------------------------------------------------ narrower addresses

def test_the_narrower_addresses_refuse_every_route_that_changes_and_change_nothing(client, store):
    before = state(store)
    for door, spec in (("alphadesk", SPEC_A), ("betabox", SPEC_B)):
        for ident, record in spec["api"]["routes"].items():
            if record["effect"] != "change":
                continue
            path = record["path"].replace("{version}", "v3").replace("{thing_id}", "ACC-1201").replace("{box_id}", "ACC-1201")
            for url in (f"/sales/{door}/rest-read/{path}", f"/sales/{door}/rest/{path}?effects=read",
                        f"/sales/{door}/rest/{path}?effects=read,draft"):
                body = refused(client.request(record["method"], url, headers=H, json={}), 403, "read_only")
                assert (last(store)["operation"], last(store)["effect"], last(store)["outcome"]) == (ident, "change", "refused")
                assert "which serves only the routes that read" in json.dumps(body)
    assert state(store) == before
    assert client.get(f"/sales/alphadesk/rest-read/api/v3/things/ACC-1201", headers=H).status_code == 200
    assert last(store)["path"] == "/rest-read/api/v3/things/ACC-1201"
    refused(client.get(f"{THINGS}?effects=change", headers=H), 403, "read_only")
    refused(client.get(f"{THINGS}?effects=write", headers=H), 400, "bad_value",
            "effects holds write. Use one or more of read, draft, change, separated by commas, for example effects=read,draft.")


def test_an_address_with_an_empty_effects_serves_no_route_and_says_so(client, store):
    empty = ("is not on this address, which was opened with an empty effects and serves no route. Leave effects out, or name "
             "what the address may do, for example effects=read. Nothing was read or changed.")
    for url in (f"{THINGS}?effects=,", f"{THINGS}?effects=%20,", "/sales/alphadesk/rest-read/api/v3/things?effects=,"):
        refused(client.get(url, headers=H), 403, "read_only", f"ListThings {empty}")
    refused(client.get("/sales/alphadesk/rest-read/api/v3/things?effects=change", headers=H), 403, "read_only",
            "ListThings is not on this address, which serves only routes that read, and none of them with effects=change. "
            "Nothing was read or changed.")
    told = client.post("/sales/alphadesk/mcp?effects=,", headers=H, json=rpc("say_hello")).json()["result"]
    assert told["isError"] is True and told["content"][0]["text"] == (
        "say_hello is not on this address, which was opened with an empty effects and lists no tool. Leave effects out, or name "
        "what the address may do, for example effects=read. Nothing was read, saved or changed.")
    assert client.get(f"{THINGS}?effects=", headers=H).status_code == 200  # nothing after the sign is no effects


# ------------------------------------------------------------ versions

def test_an_accepted_version_is_answered_in_the_recorded_layout_and_listed(client, store):
    assert client.get(THINGS, headers=H).json()["asked"]["version"] == "v3" and "version_asked" not in last(store)
    for version in ("v2", "latest"):
        reply = client.get(f"{A}/api/{version}/things", headers=H).json()
        assert reply["asked"]["version"] == version and last(store)["version_asked"] == version
    refused(client.get(f"{A}/api/v1/things", headers=H), 410, "retired_version",
            "The version v1 is not served. Send one of: v2, v3, v4, latest.")
    assert last(store)["version_asked"] == "v1" and last(store)["operation"] == "ListThings"
    body = client.get(f"{A}/api/v1/things", headers=H).json()
    assert body["place"] == "path" and body["more"] == {"value": "v1", "version": "v1", "accepts": ["v2", "v3", "v4", "latest"]}


def test_a_version_in_a_header(client, store):
    assert client.get(BOXES, headers=H).json()["version"] == "2026-03"
    assert client.get(BOXES, headers={**H, "beta-version": "2025-09"}).json()["version"] == "2025-09"
    assert last(store)["version_asked"] == "2025-09"
    refused(client.get(BOXES, headers={**H, "Beta-Version": "2020-01"}), 400, "retired_version",
            "The version 2020-01 is not served. Send one of: 2025-09, 2026-03.")
    assert client.get(BOXES, headers={**H, "Beta-Version": "2020-01"}).json()["place"] == "header"


# ------------------------------------------------------------ the order of the checks

def test_the_first_refusal_wins_in_the_order_of_the_contract(client):
    """One request that is wrong in every way, put right one step at a time."""
    huge = b"x" * (5 * MB + 1)
    steps = [
        (f"/sales/alphadesk/rest-read/api/v1/nowhere?user={ADVISER}", {}, huge, "no_key"),
        (f"/sales/alphadesk/rest-read/api/v1/nowhere?user={ADVISER}", H, huge, "unknown_user"),
        ("/sales/alphadesk/rest-read/api/v1/nowhere", H, huge, "no_route"),
        ("/sales/alphadesk/rest-read/api/v1/things/search", H, huge, "wrong_method"),
        ("/sales/alphadesk/rest-read/api/v1/things", H, huge, "read_only"),
        (f"{A}/api/v1/things", H, huge, "retired_version"),
        (THINGS, H, huge, "too_large"),
        (THINGS, H, b"not json", "not_json"),
        (f"{THINGS}?api_key=x", H, b"[]", "not_served"),
        (THINGS, H, b"[]", "bad_value"),
        (THINGS, H, b'{"thing": {"name": "Not allowed"}}', "RecordInvalid"),
    ]
    assert [post(client, url, body, headers=headers).json()["error"] for url, headers, body, _ in steps] == [
        kind for *_, kind in steps]
