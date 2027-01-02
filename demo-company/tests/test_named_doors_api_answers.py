"""The API face of a named door, on two made-up doors: links and cursors, answers, faults, the list of calls, and what the
pages show. Expected bodies are written out here."""

import json

import pytest
from fastapi.testclient import TestClient

from company_demo.named import doors, fault_of, install_door
from company_demo.named.routes import RouteCall
from conftest import H, KEY, create_app, make_env
from named_doors_made_up import (  # noqa: F401  (app, store and client are fixtures)
    A, B, BOXES, HOST, SELLER, THINGS, app, cases, client, door_a, door_b, last, refused, sales_of, state, store, with_doors
)
from named_key_outside import SHORT, with_a_short_key

# ------------------------------------------------------------ links and cursors

def test_links_from_the_base_with_one_field_in_full(client):
    thing = client.get(f"{THINGS}/ACC-1201?user={SELLER}", headers=H).json()
    assert thing["path"] == "/api/v3/things/ACC-1201.json"  # the address of a record never carries the user
    assert thing["url"] == f"{HOST}/sales/alphadesk/rest/api/v3/things/ACC-1201.json"
    asked_v2 = client.get(f"{A}/api/v2/things/ACC-1201", headers=H).json()
    assert asked_v2["path"] == "/api/v2/things/ACC-1201.json"


def test_full_links_stand_on_the_address_the_caller_used(client):
    boxes = client.get(f"/sales/betabox/rest-read/crm/objects/boxes?user={SELLER}", headers=H).json()
    assert boxes["results"][0]["url"] == f"{HOST}/sales/betabox/rest-read/crm/objects/boxes/ACC-1201"
    assert boxes["next"] == f"{HOST}/sales/betabox/rest-read/crm/objects/boxes?page[after]=a%20b,c&user=EMP-3352"
    in_a_header = client.get(BOXES, headers={**H, "X-Demo-User": SELLER}).json()
    assert in_a_header["next"] == f"{HOST}{BOXES}?page[after]=a%20b,c"


def test_a_page_link_carries_the_user_and_the_effects_of_the_address_and_leads_to_the_next_page(client):
    address, seen = f"{THINGS}?town=Northgate&page[size]=10&user={SELLER}&effects=read", []
    while address:
        page = client.get(address, headers=H).json()
        seen += [thing["id"] for thing in page["things"]]
        if page["next"]:
            assert page["next"].startswith("/api/v3/things.json?town=Northgate&page[size]=10&page[after]=")
            assert page["next"].endswith("&user=EMP-3352&effects=read")
        address = page["next"] and A + page["next"]
    assert len(seen) == 23 and len(set(seen)) == 23


def test_a_link_writes_a_list_in_the_form_its_route_records_and_leads_back_to_the_same_question(client, app):
    door = door_b()
    record = door.api["routes"]["getBoxes"]
    record["query"]["properties"]["tag"] = {"type": "array", "items": {"type": "string"}, "list": ["brackets"]}
    call = RouteCall(ctx=app.state.ctx, door=door, route="getBoxes", record=record, base=f"{HOST}{B}", carried={"user": SELLER})
    asked = {"ids": [1, 2], "role[]": ["buyer", "seller"], "names": ["a b", "c"], "town": "Northgate"}
    link = call.page_link("/crm/objects/boxes", **asked)
    assert link == (f"{HOST}{B}/crm/objects/boxes?ids=1&ids=2&role[]=buyer&role[]=seller&names=a%20b,c&town=Northgate"
                    f"&user={SELLER}")
    assert client.get(link, headers=H).json()["asked"] == asked
    assert call.link("/x", tag=["a", "b"], other=[1, 2], one=5) == f"{HOST}{B}/x?tag[]=a&tag[]=b&other=1,2&one=5"
    assert call.link("/x", ids=[], names=[]) == f"{HOST}{B}/x?names="  # only commas can write a list that holds nothing


def test_a_cursor_opens_only_the_list_it_was_given_for(client):
    first = client.get(f"{THINGS}?town=Northgate&page[size]=10", headers=H).json()["next"]
    cursor = first.partition("page[after]=")[2]
    assert client.get(f"{THINGS}?town=Northgate&page[size]=10&page[after]={cursor}", headers=H).status_code == 200
    for query in (f"town=Tallowby&page[size]=10&page[after]={cursor}", f"page[after]={cursor}", "page[after]=10",
                  "page[after]=", f"town=Northgate&page[size]=10&page[after]={cursor}x", "page[after]=%C3%A9"):
        body = refused(client.get(f"{THINGS}?{query}", headers=H), 400, "bad_cursor")
        assert body["about"] == "page[after]"


def test_a_cursor_may_come_in_any_parameter_the_route_names_for_it(client):
    first = client.get(f"{THINGS}?page[size]=10", headers=H).json()
    cursor = first["next"].partition("page[after]=")[2]
    back = client.get(f"{THINGS}?page[size]=10&page[before]={cursor}", headers=H).json()
    assert back["things"] == first["things"]  # the place it was given for, read from the other parameter
    body = refused(client.get(f"{THINGS}?page[size]=9&page[before]={cursor}", headers=H), 400, "bad_cursor")
    assert body["about"] == "page[before]"
    one = door_a(lambda s, r, g: s["api"]["routes"]["ListThings"]["paging"].update(cursor_in="page[after]"))
    assert one.api["routes"]["ListThings"]["paging"]["cursor_in"] == "page[after]"  # one name is as good as a list


def test_a_case_of_the_doors_own_is_refused_as_the_spec_records_it(client, store, app):
    refused(client.get(f"{THINGS}?page[size]=13", headers=H), 422, "bad_page", "A page cannot hold 13 things here.")
    assert (last(store)["status"], last(store)["outcome"]) == (422, "refused")
    door = door_a(lambda s, r, g: s["api"]["routes"]["Boom"].update(errors=cases(help_centre=451)))
    call = RouteCall(ctx=app.state.ctx, door=door, route="Boom", record=door.api["routes"]["Boom"])
    assert fault_of(call, "help_centre", "Not here.").status == 451  # a route may record a case alone
    with pytest.raises(LookupError):
        fault_of(call, "never_recorded", "Not here.")


# ------------------------------------------------------------ answers

def test_the_status_the_headers_and_the_body_are_the_routes(client, store):
    made = client.post(THINGS, headers=H, json={"thing": {"name": "New Ltd"}})
    assert made.status_code == 201 and made.json()["thing"]["name"] == "New Ltd"
    gone = client.delete(f"{THINGS}/{made.json()['thing']['id']}", headers=H)
    assert gone.status_code == 204 and gone.content == b"" and gone.headers["x-demo-data"] == "simulated"
    chat = client.get(f"{A}/api/v3/chat", headers=H)
    assert chat.headers["x-chat"] == "open" and chat.content == '{"chat": "\u00e9t\u00e9"}'.encode("utf-8")
    assert chat.headers["content-type"] == "application/json"


def test_an_empty_list_is_answered_as_the_spec_says(client, store):
    assert client.get(f"{THINGS}?town=Nowhere", headers=H).json()["things"] == []
    empty = client.get(f"{BOXES}?town=Nowhere", headers=H)
    assert (empty.status_code, empty.json(), last(store)["outcome"]) == (404, {"category": "EMPTY"}, "refused")


def test_a_batch_is_refused_only_when_every_input_was(client, store):
    reply = client.post(f"{THINGS}/many", headers=H, json=[{"id": "ACC-1201", "name": "One"}, {"id": "ACC-0", "name": "Two"}])
    assert (reply.status_code, last(store)["outcome"], last(store)["reason"]) == (
        207, "applied", "1 of 2 were renamed, 1 refused.")
    client.post(f"{THINGS}/many", headers=H, json=[{"id": "ACC-0", "name": "Two"}])
    assert (last(store)["status"], last(store)["outcome"]) == (207, "refused")


def test_a_fault_of_the_door_is_answered_in_its_layout_and_listed(client, store):
    reply = client.get(f"{A}/api/v3/boom", headers=H)
    body = refused(reply, 500, "fault", "The door failed on this call: ValueError.")
    assert body["call"] == "1" and "own code" not in reply.text
    assert (last(store)["operation"], last(store)["status"], last(store)["outcome"], last(store)["effect"]) == (
        "Boom", 500, "refused", "read")


def test_a_door_that_cannot_word_its_refusal_answers_500_without_a_body():
    app = create_app(make_env())

    def broken(fault):
        raise KeyError("layout")

    install_door(sales_of(app), app.state.ctx, door_a(lambda s, r, g: g.update(refusal=broken)))
    client = TestClient(app)
    for url in (f"{A}/api/v3/boom", f"{A}/nowhere"):
        reply = client.get(url, headers=H)
        assert (reply.status_code, reply.content, reply.headers["x-demo-data"]) == (500, b"", "simulated")
    assert [(c["status"], c["outcome"]) for c in app.state.ctx.store.calls] == [(500, "refused")] * 2


def test_no_body_holds_a_word_of_the_service_or_the_host_of_the_vendor(client):
    replies = [client.get(THINGS, headers=H), client.get(f"{THINGS}/ACC-1201", headers=H), client.get(BOXES, headers=H),
               client.get(f"{A}/nowhere", headers=H), client.get(THINGS), client.get(f"{A}/api/v3/boom", headers=H),
               client.post(THINGS, headers=H, json={}), client.patch(BOXES, headers=H)]
    for reply in replies:
        assert "demo_data" not in reply.text and "detail" not in reply.json() and "applied" not in reply.json()
        assert "alpha.vendor.example" not in reply.text and "api.beta.example" not in reply.text
        assert reply.headers["x-demo-data"] == "simulated"


# ------------------------------------------------------------ the list of calls

def test_an_entry_of_the_list_of_calls_holds_every_field(client, store):
    client.get(f"{A}/api/v2/things.json?town=Northgate&colour=red&effects=read", headers=H)
    entry = client.get("/admin/calls", headers=H).json()["items"][0]
    entry.pop("at")
    assert entry == {"n": 1, "system": "sales", "door": "alphadesk", "server": "api", "operation": "ListThings",
                     "method": "GET", "path": "/rest/api/v2/things.json", "status": 200, "effect": "read",
                     "outcome": "answered", "request_id": "1", "ignored": ["colour"], "version_asked": "v2"}


def test_the_key_is_written_as_stars_wherever_it_stands():
    """A key of 8 characters or more is refused at the front (test_named_doors_key.py), so this one is shorter."""
    client, store = with_a_short_key(with_doors)
    client.get(f"{THINGS}/{SHORT}", headers=H)
    client.get(f"{THINGS}?{SHORT}=1", headers=H)
    client.get(f"{A}/api/{SHORT}/things", headers=H)
    shown = client.get(THINGS, headers={**H, "X-Demo-User": SHORT})
    assert SHORT not in shown.text and shown.json()["about"] == "***"
    text = json.dumps(store.calls)
    assert SHORT not in text
    assert store.calls[0]["path"] == "/rest/api/v3/things/***" and store.calls[0]["reason"] == "There is no thing ***."
    assert store.calls[1]["ignored"] == ["***"] and store.calls[2]["version_asked"] == "***"


def test_no_part_of_the_key_is_left_where_a_text_is_cut_nor_where_the_path_hides_it():
    client, store = with_a_short_key(with_doors)
    client.get(f"{THINGS}/%6BEy_7", headers=H)  # the first letter written with a percent sign
    assert last(store)["path"] == "/rest/api/v3/things/***"
    client.get(f"{THINGS}/a%2Fb%20c", headers=H)
    assert last(store)["path"] == "/rest/api/v3/things/a%2Fb%20c"  # any other path stays as it was sent
    stars = "x" * 57 + "***"
    long = "x" * 57 + SHORT  # cut at 57 or 60 characters, a part of the key would be left
    version = client.get(f"{A}/api/{long}/things", headers=H)
    assert f"The version {stars} is not served." in version.json()["description"]
    name = client.get(f"{BOXES}?{long}=1", headers=H)
    assert name.json()["message"].startswith(f"Unknown parameter {stars}. ")
    field = client.post(THINGS, headers=H, json={"thing": {"name": "x"}, long: 1})
    assert field.json()["description"].startswith(f"Unknown field {stars}. ")
    for text in (version.text, name.text, field.text, json.dumps(store.calls)):
        assert "xk" not in text.lower() and "key_" not in text.lower() and "ey_7" not in text.lower()


def test_a_long_path_and_a_long_reason_are_cut(client, store):
    refused(client.get(f"{A}/{'x' * 3000}", headers=H), 404, "no_route")
    assert last(store)["path"] == "/rest/" + "x" * 294
    client.get(f"{THINGS}/{'y' * 1500}", headers=H)
    assert last(store)["reason"] == "There is no thing " + "y" * 282


def test_the_counts_of_the_list_hold_with_an_entry_that_has_no_effect(client, store):
    client.get(f"{A}/nowhere", headers=H)
    client.get(THINGS, headers=H)
    client.post(THINGS, headers=H, json={"thing": {"name": "New"}})
    listed = client.get("/admin/calls", headers=H).json()
    assert listed["count"] == 3
    assert listed["by_effect"] == {"read": 1, "draft": 0, "change": 1}
    assert listed["by_outcome"] == {"refused": 1, "answered": 1, "applied": 1}


def test_a_change_shows_in_the_changes_and_a_reset_puts_it_back(client, store):
    assert client.put(f"{THINGS}/ACC-1201", headers=H, json={"name": "Renamed Ltd"}).status_code == 200
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["changed_by"] == {"sales": ["sl_accounts"]} and list(changes["record_sets"]) == ["sl_accounts"]
    assert last(store)["outcome"] == "applied"
    client.post("/admin/reset/sales", headers=H)
    assert client.get(f"{THINGS}/ACC-1201", headers=H).json()["name"] == "Pellworth Estates"
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


# ------------------------------------------------------------ the door's page, the first page, the documents

def test_the_page_of_a_door_shows_its_api_face(client):
    reply = client.get("/sales/alphadesk")
    about, api = reply.json(), reply.json()["api"]
    assert KEY not in reply.text
    assert about["notice"].endswith("The addresses under rest play a part of the Alpha Desk API for Tarnwell Group, from the "
                                    "same simulated records. They are not Alpha Desk, and they are not affiliated with or "
                                    "endorsed by Alpha Vendor, Inc.")
    assert (api["name"], api["follows"], api["real_base"]) == ("Alpha Desk API", "Version v3.", "https://alpha.vendor.example")
    assert api["address"] == f"{HOST}{A}" and api["read_address"] == f"{HOST}/sales/alphadesk/rest-read"
    assert api["acts_as"] == "user" and api["links"] == "from_base" and api["version"]["recorded"] == "v3"
    assert api["users"] == {"default": SELLER, "accepted": "It accepts the employees of sales."}
    assert api["credential"] == ["X-API-Key: <key>", "Authorization: Bearer <key>",
                                 "Authorization: Basic, with {user}/token as the user and the key as the password"]
    assert [client_["base"] for client_ in api["clients"]] == [f"{HOST}{A}/api/v3", None]
    assert api["routes"][0] == {"id": "ListThings", "method": "GET", "path": "api/{version}/things", "effect": "read",
                                "summary": "A route of ours."}
    assert len(api["routes"]) == 12
    assert any("16 MB" in line for line in api["good_to_know"]) and any("restart" in line for line in api["good_to_know"])
    assert any("for the last 1,000 keys: past that the oldest key is forgotten" in line for line in api["good_to_know"])
    assert "api" not in client.get("/sales/salesforce").json() or doors()[0].api


def test_the_documents_of_the_system_and_the_mcp_face_are_as_before(client):
    plain = TestClient(create_app(make_env()))
    assert client.get("/sales/openapi.json").json() == plain.get("/sales/openapi.json").json()
    tools = client.post("/sales/alphadesk/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    assert [t["name"] for t in tools["result"]["tools"]] == ["say_hello"]


def test_the_first_page_shows_the_address_of_an_api_face_and_what_its_answers_hold(monkeypatch):
    from company_demo import named
    real = named.doors()
    monkeypatch.setattr(named, "doors", lambda: [*real, door_a()])
    page = TestClient(create_app(make_env())).get("/").text
    assert f"Alpha Desk API: {HOST}/sales/alphadesk/rest" in page
    assert "but for the API addresses of a named door" in page and "Every JSON answer carries" not in page
