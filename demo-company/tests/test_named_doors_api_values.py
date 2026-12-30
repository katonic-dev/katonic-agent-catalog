"""The API face of a named door, on two made-up doors: what a caller sends in the query, the body and the headers.
Expected sentences are written out here."""

import json

import pytest

from conftest import H
from named_doors_made_up import (  # noqa: F401  (app, store and client are fixtures)
    A, BOXES, MB, THINGS, app, client, last, one_door, post, refused, route, state, store, with_doors
)
from named_key_outside import SHORT, with_a_short_key

# ------------------------------------------------------------ the query

def asked(client, query):
    reply = client.get(f"{THINGS}?{query}", headers=H)
    assert reply.status_code == 200, reply.text
    return reply.json()["asked"]["query"]


def test_the_texts_of_a_query_become_the_types_of_the_spec(client):
    assert asked(client, "town=35&limit=5&share=0.5&open=true&page%5Bsize%5D=2") == {
        "town": "35", "limit": 5, "share": 0.5, "open": True, "page[size]": 2}
    assert asked(client, "share=2&open=false&page[size]=1") == {"share": 2, "open": False, "page[size]": 1}


@pytest.mark.parametrize("query, says", [
    ("limit=five", "Parameter limit must be a whole number."),
    ("limit=5.0", "Parameter limit must be a whole number."),
    ("limit=", "Parameter limit must be a whole number."),
    ("limit=0", "Parameter limit is below 1."),
    ("share=much", "Parameter share must be a number."),
    ("share=1e999", "Parameter share must be a number."),
    ("share=NaN", "Parameter share must be a number."),
    ("open=True", "Parameter open must be true or false."),
    ("open=1", "Parameter open must be true or false."),
    ("town=a&town=b", "Parameter town is sent more than once. Send it once."),
    ("ids=a&ids=b", "Parameter ids is sent more than once. Send it once."),   # its list takes commas only
    ("page[number]=1", "Unknown parameter page[number]. This route takes town, ids, limit, share, open, page[size], page[after], page[before]."),
])
def test_a_parameter_that_does_not_fit_is_refused_by_name(client, query, says):
    refused(client.get(f"{THINGS}?{query}", headers=H), 400, "bad_value", says)


def test_the_forms_of_a_list(client):
    assert asked(client, "ids=ACC-1201,ACC-1202") == {"ids": ["ACC-1201", "ACC-1202"]}
    assert asked(client, "ids=ACC-1201%2CACC-1202") == {"ids": ["ACC-1201", "ACC-1202"]}
    assert asked(client, "ids=") == {"ids": []}

    def boxes(query):
        return client.get(f"{BOXES}?{query}", headers=H).json()["asked"]

    assert boxes("ids=1&ids=2&ids[]=3") == {"ids": [1, 2, 3]}
    assert boxes("ids[]=1&ids%5B%5D=2") == {"ids": [1, 2]}
    assert boxes("role[]=buyer&role[]=seller") == {"role[]": ["buyer", "seller"]}
    assert boxes("names=a,b&names=c") == {"names": ["a", "b", "c"]}
    refused(client.get(f"{BOXES}?ids=1,2", headers=H), 400, "bad_value", "Parameter ids[0] must be a whole number.")
    refused(client.get(f"{BOXES}?role[]=owner", headers=H), 400, "bad_value", "Parameter role[][0] must be one of: buyer, seller.")
    refused(client.get(f"{BOXES}?role[x]=buyer", headers=H), 400, "bad_value")


def test_an_unknown_name_is_ignored_and_named_in_the_entry_or_refused_as_the_spec_says(client, store):
    assert asked(client, "colour=red&colour=blue&town=Northgate") == {"town": "Northgate"}
    assert last(store)["ignored"] == ["colour"]
    refused(client.get(f"{BOXES}?colour=red", headers=H), 400, "bad_value",
            "Unknown parameter colour. This route takes ids, role[], names, town.")
    assert "ignored" not in last(store)


def test_a_parameter_that_is_not_served_is_refused_unless_it_says_what_the_product_does_anyway(client, store):
    refused(client.get(f"{THINGS}?include=users", headers=H), 422, "not_served",
            "Parameter include is part of the product and is not served here. Leave it out.")
    refused(client.get(f"{THINGS}?sort_by=town", headers=H), 422, "not_served",
            "Parameter sort_by is part of the product and is not served here. Leave it out or send name.")
    assert asked(client, "sort_by=name&archived=false") == {}
    assert "ignored" not in last(store)
    refused(client.get(f"{THINGS}?archived=true", headers=H), 422, "not_served")
    assert client.get(f"{BOXES}?archived=false", headers=H).status_code == 200


def test_a_required_parameter_that_is_missing_is_named(client):
    refused(client.get(f"{THINGS}/search", headers=H), 422, "missing", "Missing parameter term.")

def strict(spec, routes, given):
    """The list of things with parameters that must hold something, in every form of a list."""
    names = spec["api"]["routes"]["ListThings"]["query"]["properties"]
    names["town"]["minLength"] = 1
    names["ids"]["minItems"] = 1
    for name, form in (("kinds", "repeat"), ("brand", "brackets"), ("size[]", "brackets")):
        names[name] = {"type": "array", "items": {"type": "string"}, "minItems": 1, "list": [form]}


@pytest.fixture(scope="module")
def strict_client():
    return one_door(strict)[1]


@pytest.mark.parametrize("query, name", [("ids=", "ids"), ("kinds=", "kinds"), ("kinds=&kinds=", "kinds"), ("brand[]=", "brand"),
                                         ("size[]=", "size[]")])
def test_an_empty_value_of_a_list_that_must_hold_one_is_refused_by_name(strict_client, query, name):
    body = refused(strict_client.get(f"{THINGS}?{query}", headers=H), 400, "bad_value",
                   f"Parameter {name} holds fewer than 1 items.")
    assert (body["about"], body["place"], body["more"]) == (name, "query", {"value": ""})
    assert strict_client.get(f"{THINGS}?ids=a&kinds=b&kinds=&brand[]=c&size[]=d", headers=H).json()["asked"]["query"] == {
        "ids": ["a"], "kinds": ["b", ""], "brand": ["c"], "size[]": ["d"]}


def test_an_empty_text_that_must_hold_a_character_is_refused_by_name(strict_client):
    body = refused(strict_client.get(f"{THINGS}?town=", headers=H), 400, "bad_value", "Parameter town is shorter than 1 characters.")
    assert (body["about"], body["place"], body["more"]) == ("town", "query", {"value": ""})


# ------------------------------------------------------------ where a fault lies, and the value it is about

@pytest.mark.parametrize("method, url, sent, kind, name, place, value", [
    ("GET", f"{THINGS}?limit=007", {}, None, "", "", None),  # what fits is no fault
    ("GET", f"{THINGS}?limit=five", {}, "bad_value", "limit", "query", "five"),
    ("GET", f"{THINGS}?limit=-07", {}, "bad_value", "limit", "query", "-07"),  # as it was sent, and not as the number it says
    ("GET", f"{THINGS}?town=a&town=b", {}, "bad_value", "town", "query", "a,b"),
    ("GET", f"{THINGS}?page[number]=1", {}, "bad_value", "page[number]", "query", "1"),
    ("GET", f"{THINGS}?page[after]=zzz", {}, "bad_cursor", "page[after]", "query", "zzz"),
    ("GET", f"{THINGS}?effects=write", {}, "bad_value", "effects", "query", "write"),
    ("GET", f"{THINGS}?effects=read&effects=change", {}, "bad_value", "effects", "query", "read,change"),
    ("GET", f"{THINGS}?user=EMP-1", {}, "unknown_user", "EMP-1", "query", "EMP-1"),
    ("GET", THINGS, {"headers": {"X-Demo-User": "EMP-1"}}, "unknown_user", "EMP-1", "header", "EMP-1"),
    ("GET", f"{THINGS}?sort_by=town", {}, "not_served", "sort_by", "query", "town"),
    ("GET", f"{THINGS}?api_key=abc", {}, "not_served", "api_key", "query", None),  # a key is not repeated
    ("GET", THINGS, {"headers": {"X-Depth": "deep"}}, "bad_value", "x-depth", "header", "deep"),
    ("GET", f"{THINGS}/search", {}, "missing", "term", "query", None),  # what lacks has no value
    ("GET", f"{BOXES}?role[]=buyer&role[]=owner", {}, "bad_value", "role[][1]", "query", "owner"),
    ("GET", f"{BOXES}?ids=1&ids=x", {}, "bad_value", "ids", "query", "x"),
    ("GET", f"{BOXES}?colour=red&colour=blue", {}, "bad_value", "colour", "query", "red,blue"),
    ("GET", f"{BOXES}/wrong", {}, "not_found", "box_id", "path", "wrong"),
    ("GET", BOXES, {"headers": {"Accept": "text/html"}}, "not_acceptable", "Accept", "header", "text/html"),
    ("PATCH", f"{BOXES}/ACC-1201", {"headers": {"If-Match": "abc"}, "json": {}}, "not_served", "If-Match", "header", "abc"),
    ("POST", THINGS, {"json": {"thing": {"name": 5}}}, "bad_value", "thing.name", "body", "5"),
    ("POST", THINGS, {"json": {"thing": {"name": None}}}, "bad_value", "thing.name", "body", "null"),
    ("POST", THINGS, {"json": {"thing": {"name": {"a": ["\u00e9", True]}}}}, "bad_value", "thing.name", "body",
     '{"a": ["\u00e9", true]}'),
    ("POST", THINGS, {"json": {"thing": {"name": "x", "tags": [{"lable": [1, 2]}]}}}, "unknown_field", "thing.tags[0].lable",
     "body", "[1, 2]"),
    ("POST", THINGS, {"json": {"thing": {"town": "x"}}}, "missing", "thing.name", "body", None),
    ("POST", THINGS, {"json": {"thing": {"name": "x"}, "async": True}}, "not_served", "async", "body", "true"),
    ("POST", THINGS, {"json": {"thing": {"name": "x"}, "api_key": "abc"}}, "not_served", "api_key", "body", None),
    ("POST", THINGS, {"content": b'{"thing": {"name": "x\\ud83d"}}'}, "bad_value", "thing.name", "body", "xU+D83D"),
    ("POST", THINGS, {"content": b'{"thing": {"name": "x", "size": 1e999}}'}, "bad_value", "thing.size", "body", "Infinity"),
    ("POST", THINGS, {"content": b"null"}, "bad_value", "body", "body", "null"),
    ("POST", THINGS, {"content": b"not json"}, "not_json", "", "body", None),
    ("POST", f"{THINGS}/many", {}, "missing", "body", "body", None),
    ("DELETE", f"{THINGS}/ACC-1202", {"content": b'{"a": 1}'}, "bad_value", "", "body", '{"a": 1}'),
    ("DELETE", f"{THINGS}/ACC-1202", {"content": b"not json"}, "bad_value", "", "body", "not json"),
    ("PATCH", THINGS, {}, "wrong_method", "", "", None),
    ("GET", f"{A}/nowhere", {}, "no_route", "", "", None),
])
def test_a_refusal_is_told_where_the_fault_lies_and_the_value_it_is_about(client, method, url, sent, kind, name, place, value):
    reply = client.request(method, url, **{**sent, "headers": {**H, **sent.get("headers", {})}})
    body = reply.json()
    if kind is None:
        assert reply.status_code == 200
        return
    assert (body.get("error", body.get("category")), body["about"], body["place"]) == (kind, name, place), body
    assert body["more"].get("value") == value and ("value" in body["more"]) == (value is not None), body


def test_a_refusal_is_told_the_limit_and_the_scope(client):
    assert refused(post(client, THINGS, b" " * (5 * MB + 1)), 413, "too_large")["more"] == {"limit": 5 * MB}
    told = refused(client.post(f"{THINGS}?effects=read", headers=H, json={}), 403, "read_only")
    assert (told["more"], told["place"]) == ({"scope": "things:write"}, "")


def test_a_long_value_is_cut_after_the_key_is_taken_out_of_it(client):
    sent = "x" * 197 + SHORT  # cut first, the value would end with a part of the key
    body = refused(with_a_short_key(with_doors)[0].get(f"{THINGS}?limit={sent}", headers=H), 400, "bad_value")
    assert body["more"] == {"value": "x" * 197 + "***"}
    body = refused(client.post(THINGS, headers=H, json={"thing": {"name": "y" * 500}}), 400, "bad_value")
    assert body["more"] == {"value": "y" * 200}


# ------------------------------------------------------------ the body

@pytest.mark.parametrize("content", [b"", b"  \n ", b"{}"])
def test_a_body_that_is_not_there_is_no_body(client, content):
    assert post(client, f"{THINGS}/count", content).json() == {"count": 77}
    refused(post(client, THINGS, content), 422, "missing", "Missing field thing.")
    assert client.request("DELETE", f"{THINGS}/ACC-1202", headers=H, content=content).status_code == 204


@pytest.mark.parametrize("content", [b'{"a": 1}', b"[]", b"not json", b"null", b"0"])
def test_a_route_that_takes_no_body_refuses_one(client, store, content):
    before = state(store)
    refused(client.request("DELETE", f"{THINGS}/ACC-1202", headers=H, content=content), 400, "bad_value",
            "This route takes no body. Send none, or an empty object." if content != b"null" else "The body must be an object.")
    assert state(store) == before


def test_a_body_that_is_not_json_and_a_form_are_refused(client):
    for content in (b"not json", b'{"thing": ', b"[" * 100000, b"\xff\xfe\xfa", b'{"thing": ' * 300 + b"1" + b"}" * 300):
        refused(post(client, THINGS, content), 400, "not_json")
    refused(post(client, THINGS, b"thing=1", "application/x-www-form-urlencoded"), 400, "not_json",
            "The body is sent as application/x-www-form-urlencoded. Send JSON, with Content-Type: application/json.")
    refused(client.post(THINGS, headers=H, files={"thing": b"x"}), 400, "not_json")
    assert post(client, f"{THINGS}/count", b"{}", "text/plain").status_code == 200  # any other type is read as JSON


def test_a_body_of_another_type_than_recorded_is_refused(client):
    refused(post(client, THINGS, b"[]"), 400, "bad_value", "The body must be an object.")
    refused(post(client, THINGS, b"null"), 400, "bad_value", "The body must be an object.")
    refused(post(client, f"{THINGS}/many", b"{}"), 400, "bad_value", "The body must be a list.")
    refused(post(client, f"{THINGS}/many", b""), 422, "missing", "The body is missing. Send it as JSON.")


@pytest.mark.parametrize("body, status, kind, says", [
    ('{"thing": {"name": 5}}', 400, "bad_value", "Field thing.name must be a string."),
    ('{"thing": {"town": "x"}}', 422, "missing", "Field thing.name is missing."),
    ('{"thing": {"name": "x", "size": NaN}}', 400, "bad_value", "Field thing.size is not a finite number (NaN, infinity, or "
     "a number too large to hold). Send an ordinary number or leave it out."),
    ('{"thing": {"name": "x", "extra": {"deep": [1, 1e999]}}}', 400, "bad_value", "Field thing.extra.deep[1] is not a finite "
     "number (NaN, infinity, or a number too large to hold). Send an ordinary number or leave it out."),
    ('{"thing": {"name": "x\\ud83d"}}', 400, "bad_value", "Field thing.name holds half of a character pair (U+D83D), such as "
     "an emoji cut in two. That is not text: send the whole character or leave it out."),
    ('{"thing": {"name": "x"}, "colour": "red"}', 422, "unknown_field", "Unknown field colour. This route takes thing."),
    ('{"thing": {"name": "x", "colour": "red"}}', 422, "unknown_field",
     "Unknown field thing.colour. thing takes name, town, size, tags, extra."),
    ('{"thing": {"name": "x", "tags": [{"label": "a"}, {"lable": "b"}]}}', 422, "unknown_field",
     "Unknown field thing.tags[1].lable. thing.tags[1] takes label."),
    ('{"thing": {"name": "x"}, "async": true}', 422, "not_served",
     "Field async is part of the product and is not served here. Leave it out or send false."),
])
def test_a_field_that_does_not_fit_is_refused_by_name_and_nothing_is_written(client, store, body, status, kind, says):
    before = state(store)
    refused(post(client, THINGS, body), status, kind, says)
    assert state(store) == before and last(store)["reason"] == says[:300]


def test_a_field_an_open_object_takes_and_the_default_of_one_not_served_pass(client):
    body = {"thing": {"name": "Open Ltd", "extra": {"anything": {"at": "all"}}}, "async": False}
    assert client.post(THINGS, headers=H, json=body).status_code == 201


def test_an_unknown_field_is_refused_on_a_route_that_reads_and_ignored_where_the_vendor_says_so(client, store):
    refused(client.post(f"{THINGS}/count", headers=H, json={"filter": {"twon": "Northgate"}}), 422, "unknown_field",
            "Unknown field filter.twon. filter takes town.")
    reply = client.patch(f"{BOXES}/ACC-1201", headers=H, json={"properties": {"name": "New", "colour": 1}, "idProperty": "x"})
    assert reply.status_code == 200 and reply.json()["body"] == {"properties": {"name": "New"}}
    assert last(store)["ignored"] == ["properties.colour", "idProperty"]


def test_an_object_recorded_without_any_field_takes_none_and_one_that_records_no_fields_takes_any():
    def bodies(spec, routes, given):
        for ident, inner in (("Empty", {"type": "object", "properties": {}}), ("Any", {"type": "object"})):
            spec["api"]["routes"][ident] = route("POST", f"api/{{version}}/{ident.lower()}", "read", body=inner)
            spec["api"]["routes"][f"{ident}Inside"] = route("POST", f"api/{{version}}/{ident.lower()}/inside", "read", body={
                "type": "object", "properties": {"filter": inner}})
            routes[ident] = routes[f"{ident}Inside"] = lambda call: {"body": call.body}

    _, client = one_door(bodies)
    send = lambda path, body: client.post(f"{A}/api/v3/{path}", headers=H, json=body)  # noqa: E731
    refused(send("empty", {"colour": 1}), 422, "unknown_field", "Unknown field colour. This route takes no fields.")
    refused(send("empty/inside", {"filter": {"colour": 1}}), 422, "unknown_field",
            "Unknown field filter.colour. filter takes no fields.")
    assert send("empty", {}).json() == {"body": {}}
    assert send("any", {"colour": 1}).json() == {"body": {"colour": 1}}
    assert send("any/inside", {"filter": {"colour": 1}}).json() == {"body": {"filter": {"colour": 1}}}


def test_a_body_with_a_number_too_long_to_read_is_refused_in_a_true_sentence(client):
    refused(post(client, THINGS, b'{"thing": {"name": "x", "size": ' + b"9" * 5000 + b"}}"), 400, "not_json",
            "The body cannot be read as JSON.")


def test_the_body_of_a_get_is_never_read(client):
    assert client.request("GET", f"{THINGS}/ACC-1201", headers=H, content=b"not json").status_code == 200


def test_a_body_over_5_mb_gets_the_doors_refusal_and_one_over_16_mb_the_words_of_the_service(client, store):
    refused(post(client, THINGS, b" " * (5 * MB + 1)), 413, "too_large", "The body is over 5 MB. Send a smaller one.")
    refused(post(client, THINGS, b" " * (5 * MB)), 422, "missing")
    listed = store.calls_made
    over = post(client, THINGS, b" " * (16 * MB + 1))
    assert over.status_code == 413 and over.headers["x-demo-data"] == "simulated"
    assert over.json() == {"demo_data": True, "detail": "The body is over 16 MB. Send a smaller one. Nothing was read, saved "
                                                        "or changed."}
    assert store.calls_made == listed


# ------------------------------------------------------------ headers

def test_a_header_is_served_refused_or_ignored_as_the_spec_says(client, store):
    reply = client.get(THINGS, headers={**H, "x-trace": "t-1", "X-DEPTH": "3", "If-Match": "abc", "X-Other": "1"})
    assert reply.json()["asked"]["headers"] == {"x-trace": "t-1", "x-depth": 3}
    assert last(store)["ignored"] == ["If-Match"]
    refused(client.get(THINGS, headers={**H, "X-Depth": "deep"}), 400, "bad_value", "Header x-depth must be a whole number.")
    before = state(store)
    refused(client.patch(f"{BOXES}/ACC-1201", headers={**H, "If-Match": "abc"}, json={"properties": {"name": "N"}}), 400,
            "not_served", "Header If-Match is part of the product and is not served here. Leave it out.")
    assert state(store) == before
    assert client.get(BOXES, headers={**H, "If-Match": "abc"}).status_code == 200 and last(store)["ignored"] == ["If-Match"]


def test_accept_is_looked_at_only_where_the_spec_records_its_refusal(client):
    refused(client.get(BOXES, headers={**H, "Accept": "text/html"}), 406, "not_acceptable",
            "This API answers with application/json. Send Accept: application/json, or leave it out.")
    for accept in ("*/*", "application/*", "text/html, application/json;q=0.5"):
        assert client.get(BOXES, headers={**H, "Accept": accept}).status_code == 200, accept
    refused(client.get(BOXES, headers={**H, "Accept": "application/json;q=0"}), 406, "not_acceptable")
    assert client.get(THINGS, headers={**H, "Accept": "text/html"}).status_code == 200
    two_lines = [*H.items(), ("Accept", "text/html"), ("Accept", "application/json")]
    assert client.get(BOXES, headers=two_lines).status_code == 200  # two lines mean what one line with a comma means
