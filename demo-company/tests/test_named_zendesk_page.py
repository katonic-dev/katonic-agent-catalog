"""The page of the Zendesk door (company_demo/named/zendesk/README.md): its sections, and every number, tool, route and
parameter on it, counted from the spec, from the starting records and from the answers of the door."""

import json
import re
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.named import load_spec
from company_demo.named.routes import KEYS_KEPT
from company_demo.named.zendesk import ids
from company_demo.named.zendesk.article_changes import NOT_KEPT
from company_demo.named.zendesk.search import KEYWORDS, NOT_SERVED
from company_demo.named.zendesk.terms import LONGEST_QUERY, MOST_TERMS
from company_demo.named.zendesk.ticket_bodies import CHANNEL_OF_VIA, LONGEST_TEXT, MOST_FAULTS, WITHOUT_A_PLACE
from company_demo.named.zendesk.ticket_changes import MOST_COMMENTS
from conftest import H, KEY, create_app, make_env
from named_zendesk_second import AGENT, API, FIELD_ROWS, STATUS, ask, get, num, staff

PAGE = Path(__file__).resolve().parents[1] / "company_demo" / "named" / "zendesk" / "README.md"
TEXT = PAGE.read_text(encoding="utf-8")
FLAT = " ".join(TEXT.split())
SPEC = load_spec("zendesk")
ROUTES, TOOLS = SPEC["api"]["routes"], SPEC["tools"]
SECTIONS = ["What it plays", "Addresses", "Before the first call", "What stands as what",
            "What is the product's, what is modelled, what is ours",
            "What is empty, and where the company's own records are read", "What the numbers mean",
            "What the door leaves out", "The search", "What is not served", "Changes"]


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture(scope="module")
def client(app):
    return TestClient(app)


@pytest.fixture(scope="module")
def d(app):
    return app.state.ctx.store.data


def section(title, level="##"):
    found = re.search(rf"^{level} {re.escape(title)}\n(.*?)(?=^#{{2,{len(level)}}} |\Z)", TEXT, re.S | re.M)
    assert found, title
    return found.group(1)


def rows(text):
    """The rows of the tables in a text, as cells without their code marks. The head of each table is left out."""
    lines = text.splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")] for n, line in enumerate(lines)
            if line.startswith("| ") and not (n + 1 < len(lines) and lines[n + 1].startswith("|---"))]


def code(text):
    return re.findall(r"`([^`]+)`", text)


def says(*sentences):
    for sentence in sentences:
        assert sentence in FLAT, sentence


def routes_of(tool):
    route = TOOLS[tool].get("route") or []
    return [route] if isinstance(route, str) else [one["route"] for one in route]


# ------------------------------------------------------------------ the form of the page
def test_the_eleven_sections_in_their_order():
    assert re.findall(r"^## (.*)$", TEXT, re.M) == SECTIONS


def test_the_house_style():
    for number, line in enumerate(TEXT.splitlines(), 1):
        assert len(line) <= 120, number
        assert not re.search("[\u2013\u2014]| --? ", re.sub(r"`[^`]*`", "", line)), (number, "a dash as punctuation")
    assert b"\r" not in PAGE.read_bytes() and TEXT.endswith("\n")


def test_the_sentences_the_page_must_hold():
    assert "It is not Zendesk, and it is not affiliated with or endorsed by Zendesk, Inc." in TEXT.splitlines()
    says("The list of requests is empty because the door acts as an employee. Use the list of tickets.",
         "Incidents are disturbances of the vendor's service. A safety risk at a customer is a ticket.",
         "Basic needs the user part EMP-3043/token, with an employee's id before the slash, and the key as password.",
         "The chat routes take a Bearer token only",
         "An agent that reviews the quality of answers can see here who the adviser was, which the company's own review "
         "hides.")


def test_no_key_and_no_name_of_a_person(d):
    assert KEY not in TEXT and "@" not in TEXT
    names = [one["name"] for one in [*d["su_contacts"].values(), *d["rg_employees"].values(), *d["rg_customers"].values()]]
    assert not [name for name in names if name in FLAT]


def test_every_key_of_the_company_on_the_page_is_there(d):
    keys = {key for table in d.values() if isinstance(table, dict) for key in table}
    found = set(re.findall(r"\b(?:TKT|CNT|EMP|CUS|TEAM|TP|KB|CHT)-[0-9]+\b", TEXT))
    # the two records that stand on the page and are not there yet: the first new ticket and the first new article
    assert found and found - keys == {"TKT-4170", "KB-9001"}


# ------------------------------------------------------------------ the tools and the routes
def test_the_tools_and_the_routes_of_the_page_are_those_of_the_spec():
    effect = {"read": "reads", "change": "changes"}
    assert [[code(row[0])[0], code(row[1]), row[2]] for row in rows(section("The tools", "###"))] == [
        [name, routes_of(name), effect[TOOLS[name]["effect"]]] for name in SPEC["servers"][0]["tools"]]
    assert [[code(row[0])[0], code(row[1])[0], row[2]] for row in rows(section("The routes", "###"))] == [
        [name, f"{one['method']} {one['path'].removeprefix('api/v2/')}", effect[one["effect"]]]
        for name, one in ROUTES.items()]


def test_the_counts_of_the_tools_and_the_routes():
    tools, routes = Counter(one["effect"] for one in TOOLS.values()), Counter(one["effect"] for one in ROUTES.values())
    answering = {route for name in TOOLS for route in routes_of(name)}
    two = [name for name in TOOLS if len(routes_of(name)) == 2]
    assert (len(TOOLS), tools["read"], tools["change"]) == (34, 29, 5)
    assert (len(ROUTES), routes["read"], routes["change"]) == (58, 52, 6)
    assert (len(answering), len(two), len(ROUTES) - len(answering)) == (36, 5, 22)
    says("The 34 tool names", "31 of the 34 tools are routes", "lists and runs the 29 tools that read and refuses the 5",
         "The API side has 58 routes: 52 that read and 6 that change.",
         "36 routes answer the 31 tools, because five tools have two routes each. The other 22 are there")
    assert sum(bool(routes_of(name)) for name in TOOLS) == 31


def test_every_tool_and_route_named_anywhere_on_the_page_exists():
    named = set(re.findall(r"`(C_[\w-]+)`", TEXT))
    assert named <= set(TOOLS)
    routes = {word for word in code(TEXT) if re.fullmatch(r"(?:List|Show|Create|Update)[A-Z]\w+", word)}
    assert routes == set(ROUTES)


def test_the_addresses(client):
    about = client.get("/support/zendesk").json()
    text = section("Addresses")
    for address in ("support/zendesk/integrations/mcp", "support/zendesk/mcp", "support/zendesk/integrations/mcp/sse",
                    "support/zendesk/sse", "support/zendesk/rest/api/v2/...", "support/zendesk/rest-read/api/v2/..."):
        assert f"`{address}`" in text, address
    assert about["api"]["address"].endswith("support/zendesk/rest")
    assert SPEC["servers"][0]["real_address"] in text


def test_the_refusals_have_the_status_and_the_layout_of_the_spec():
    errors = SPEC["api"]["errors"]
    table = {code(row[0])[0]: row for row in rows(section("Refusals", "###"))}
    assert set(table) == set(errors) and len(table) == 24
    for case, row in table.items():
        assert int(row[1]) == errors[case]["status"], case
        for layout in code(row[3]):
            if layout.startswith("{"):
                assert re.sub(r"\s", "", layout) in re.sub(r"\s", "", errors[case]["layout"]), case


# ------------------------------------------------------------------ what is not served
def test_what_is_not_served_is_the_list_of_the_spec():
    held = " ".join(section("What is not served").split())
    points = [" ".join(point.split()) for point in re.findall(r"^- (.*?)(?=^- |^$|\Z)", section("What is not served"),
                                                                re.S | re.M)]
    assert points[:len(SPEC["not_served"])] == SPEC["not_served"]
    assert points[len(SPEC["not_served"]):][:len(SPEC["api"]["not_served"])] == SPEC["api"]["not_served"]
    assert "No sign-in is played" in held and "Rate limits are not played" in held


def test_the_parameters_that_are_refused_by_name():
    written = {}
    for line in re.findall(r"^- (.*?)(?=^- |^$|\Z)", section("What is not served"), re.S | re.M):
        found = re.fullmatch(r"`(\w+)`(?: \(passes with `([\w-]+)`\))?: (.*)\.", " ".join(line.split()))
        if found and code(found.group(3)):
            for route in code(found.group(3)):
                written[route, found.group(1)] = found.group(2)
    assert written == {(route, name): {False: "false"}.get(passes, passes) for route, one in ROUTES.items()
                       for name, passes in (one["not_served"] or {}).items()}


# ------------------------------------------------------------------ the records
def total(client, path, **query):
    return get(client, path, **query).json()["count"]


def test_the_table_of_the_types_against_the_answers(client, d):
    table = {row[0]: row[2] for row in rows(section("What stands as what").split("### ")[0])}
    assert len(table) == 23 and sum(count == "0" for count in table.values()) == 6
    says("There are 23 types of record: 17 with something to show and 6 that are empty.")
    tickets = [one["id"] for one in get(client, "/tickets").json()["tickets"]]
    comments = [one for ident in tickets for one in get(client, f"/tickets/{ident}/comments").json()["comments"]]
    audits = get(client, "/ticket_audits").json()["audits"]
    articles = get(client, "/help_center/articles", per_page=100).json()["articles"]
    drafts = [one["id"] for one in articles if one["draft"]]
    assert drafts == [12000038]
    roles = Counter(one["role"] for one in get(client, "/users").json()["users"])
    sections = total(client, "/help_center/sections")
    translations = sum(total(client, f"/help_center/articles/{one['id']}/translations") for one in articles)
    policy = get(client, "/slas/policies").json()["sla_policies"]
    calls = get(client, "/channels/voice/stats/account_overview").json()["account_overview"]["total_calls"]
    own = sum(field[4] is not None for field in FIELD_ROWS)
    assert (own, len(FIELD_ROWS)) == (15, 18)
    messages = sum(len(one["messages"]) for one in d["su_tickets"].values())
    assert table == {
        "ticket": f"{total(client, '/tickets')}", "comment": f"{len(comments)} ({len(tickets)} and {messages}, no note)",
        "ticket audit": f"{len(audits)}, with {sum(len(one['events']) for one in audits)} events",
        "ticket metric": f"{total(client, '/ticket_metrics')}",
        "ticket field": f"{len(get(client, '/ticket_fields').json()['ticket_fields'])}",
        "user": f"{sum(roles.values())} ({roles['end-user']} and {roles['agent'] + roles['admin']})",
        "organization": f"{total(client, '/organizations')}", "group": f"{total(client, '/groups')}",
        "view": f"{total(client, '/views')}", "SLA policy": f"{len(policy)}, with {len(policy[0]['policy_metrics'])} metrics",
        "article": f"{len(articles)} ({len(articles) - len(drafts)} published, {len(drafts)} draft: `KB-38`)",
        "translation": f"{translations}",
        "section": f"{sections} ({len(d['su_topics'])} and 1)", "category": f"{total(client, '/help_center/categories')}",
        "permission group": f"{total(client, '/guide/permission_groups')}",
        "chat": f"{get(client, '/chat/chats').json()['count']}",
        "voice figures": f"{calls} of {len(d['su_calls'])} calls",
        **dict.fromkeys(("macro", "queue", "satisfaction rating", "request", "user segment", "incident"), "0")}
    for path in ("/macros", "/satisfaction_ratings", "/requests", "/help_center/user_segments"):
        assert total(client, path) == 0
    assert get(client, "/queues").json() == {"queues": []}


def test_what_is_no_ticket(d):
    says(f"the {len(d['su_emails'])} emails, the {len(d['su_calls'])} calls, the {len(d['su_chats'])} chats and the "
         f"{len(d['su_service_conversations'])} service conversations are not tickets here",
         f"The {len(d['su_emails'])} emails and the {len(d['su_service_conversations'])} service conversations.")


def test_the_words_of_a_ticket(d):
    states = Counter(one["state"] for one in d["su_tickets"].values())
    assert rows(section("The words of a ticket", "###")) == [
        [state, f"`{STATUS[state]}`", str(states[state])] for state in STATUS]


def test_the_ticket_fields_and_the_views(client):
    assert rows(section("The ticket fields", "###")) == [
        [f"`{ident}`", title, f"`{kind}`", "an agent" if edit else "nobody"]
        for ident, _, kind, title, source, edit, _ in FIELD_ROWS if source]
    views = get(client, "/views").json()["views"]
    assert [row[:3] for row in rows(section("The views", "###"))] == [
        [f"`{one['id']}`", one["title"], str(total(client, f"/views/{one['id']}/tickets"))] for one in views]


def test_the_examples_of_the_ids(client):
    for path, held in (("/tickets/4101", "TKT-4101"), ("/users/1002601", "CNT-2601"), ("/users/2003043", "EMP-3043"),
                       ("/organizations/3000601", "CUS-601"), ("/groups/4000001", "TEAM-1"),
                       ("/ticket_fields/5000101", "Category"),
                       ("/views/6000001", "Unassigned tickets"), ("/slas/policies/7000001", ""),
                       ("/ticket_metrics/8004101", "4101"), ("/help_center/sections/9000003", "TP-3"),
                       ("/help_center/sections/9900000", "the door"), ("/help_center/categories/10000001", ""),
                       ("/help_center/articles/12000005", ""), ("/tickets/4101/audits/4101300001", "4101100000"),
                       ("/chat/chats/CHT-4401", "")):
        reply = get(client, path)
        assert reply.status_code == 200 and held in reply.text, path
        assert f"`{path.rsplit('/', 1)[1]}`" in TEXT, path
    assert get(client, "/tickets/4101/comments").json()["comments"][0]["id"] == 4101100000
    [first, _] = get(client, "/tickets/4155/audits/4155300002").json()["audit"]["events"]
    assert first["id"] == 415530000201 and "`415530000201`" in TEXT
    assert get(client, "/ticket_fields/5000101").json()["ticket_field"]["custom_field_options"][0]["id"] == 14001001
    assert get(client, "/help_center/articles/12000005/translations/en-gb").json()["translation"]["id"] == 13000005
    assert get(client, "/guide/permission_groups").json()["permission_groups"][0]["id"] == 11000001


def test_who_may_ask(client, d):
    assert len(staff(d)) == 19
    says("another of the 19 employees of customer service", "The other 18 are agents.", "are eight routes")
    named = next(line for line in re.findall(r"^- (.*?)(?=^- )", section("Before the first call"), re.S | re.M)
                 if line.startswith("**For the administrator only**"))
    closed = {word for word in code(named) if word in ROUTES} - {"ListMacros"}
    places = {"sla_policy_id": 7000001, "chat_id": "CHT-4401"}
    assert len(closed) == 8
    for name in closed:
        path = ROUTES[name]["path"].removeprefix("api/v2").format(**places)
        assert ask(client, path, {"user": AGENT}).status_code == 403, name


# ------------------------------------------------------------------ the numbers in the text
def test_the_service_times(client):
    policy = get(client, "/slas/policies").json()["sla_policies"][0]["policy_metrics"]
    target = {(one["priority"], one["metric"]): f"{one['target']:,}" for one in policy}
    assert rows(section("What the numbers mean")) == [
        [word, target[word, "first_reply_time"], target[word, "total_resolution_time"]]
        for word in ("urgent", "high", "normal", "low")]


def test_the_numbers_of_the_measured_times(client, d):
    metrics = get(client, "/ticket_metrics").json()["ticket_metrics"]
    replied = [one for one in metrics if one["reply_time_in_minutes"]["calendar"] is not None]
    says(f"{len(replied)} tickets have a first reply, and {sum(one['replies'] == 0 for one in replied)} of them have "
         f"no reply in writing. All tickets together have {sum(one['replies'] for one in metrics)} replies.",
         f"`status_updated_at` is null on {sum(one['status_updated_at'] is None for one in metrics)} tickets.")
    tickets = d["su_tickets"].values()
    same = sum(bool(one["messages"]) and one["messages"][0]["at"] == one["opened_at"] for one in tickets)
    says(f"On {same} tickets the first message has the minute of the opening")
    unsaid = sum(one["state"] in ("resolved", "closed") and not any(
        entry["what"] in ("resolved", "closed") for entry in one["history"]) for one in tickets)
    says(f"For the {unsaid} tickets that are solved or closed without an entry")
    assert sum(bool(one["attachments"]) for one in tickets) == 3
    says("Three tickets name files.")


def test_the_figures_of_the_phone_and_of_the_survey(client, d):
    voice = get(client, "/channels/voice/stats/account_overview").json()["account_overview"]
    says(f"{voice['total_calls']} of the {len(d['su_calls'])} calls, {voice['total_call_duration']:,} seconds in all")
    scores = [one["score"] for one in d["su_feedback"].values()]
    says(f"the {len(scores)} survey scores name no ticket")
    assert (min(scores), max(scores)) == (1, 5) and not any("ticket_id" in one for one in d["su_feedback"].values())


def test_the_two_records_named_as_exceptions(client, d):
    assert [key for key, one in d["su_contacts"].items() if len(one["customer_ids"]) > 1] == ["CNT-2650"]
    tickets = get(client, "/tickets").json()["tickets"]
    assert [one["id"] for one in tickets if one["requester_id"] is None] == [num("TKT-4105")]
    assert not any(one["tags"] for one in tickets)


# ------------------------------------------------------------------ the search
def test_the_records_the_search_looks_through(client):
    counts = {kind: total(client, "/search", query=f"type:{kind}") for kind in ("ticket", "user", "organization", "group")}
    says(f"look through {sum(counts.values())} records: {counts['ticket']} tickets, {counts['user']} users, "
         f"{counts['organization']} organizations and {counts['group']} groups")


def test_the_keywords_of_the_page_are_those_the_search_has():
    text = section("The search")
    table = {row[0]: row[1] for row in rows(text) if row[1] == "all" or re.match(r"(tickets|users|organizations)\b", row[1])}
    plural = {name: "all" if len(one.types) == 4 else ", ".join(f"{kind}s" for kind in one.types)
              for name, one in KEYWORDS.items()}
    assert table == {**{f"`{name}`": of for name, of in plural.items()}, "`custom_field_<id>`": "tickets",
                     "`order_by`, `sort`": "all"}
    compares = {name for name, one in KEYWORDS.items() if one.compares}
    assert compares == {"status", "priority", "created", "updated", "solved"}
    refused = text.split("**Keywords of the product that are refused**")[1].split("because the company holds")[0]
    of_customers = {"phone_ending", "authorised_contact", "preferred_contact", "organization_ids", "team_leader", "tier",
                    "country", "terms", "buys_from", "authorised_contacts"}
    assert set(code(refused)) == set(NOT_SERVED) - of_customers


def test_the_searches_written_out_on_the_page_answer(client):
    for query in ("valve", "status:new status:open", "status:open", "subject:deliv*", "custom_field_5000102:a_s*",
                  "created>4hours", "custom_field_5000111:2026-11-25", "custom_field_5000111:2026-11-2*",
                  "fieldvalue:2026-11-25"):
        assert f"`{query}`" in TEXT, query
        assert total(client, "/search", query=query) > 0, query
    says("A whole day finds every time of that day")
    assert total(client, "/search", query="custom_field_5000111:2026-11-25") == total(
        client, "/search", query="custom_field_5000111:2026-11-25*")
    assert get(client, "/search", query="created:11/28/2026").status_code == 422


def test_the_limits_and_the_pages_of_a_query(client):
    says(f"A query takes at most {MOST_TERMS} terms and at most {LONGEST_QUERY:,} characters: both limits are ours.",
         "`ListSearchResults` has numbered pages only: `page[size]` is refused there, and so is any other name inside "
         "`page[...]`.")
    for query, status in (("x " * MOST_TERMS, 200), ("x " * (MOST_TERMS + 1), 422), ("x" + " " * (LONGEST_QUERY - 1), 200),
                          ("x" + " " * LONGEST_QUERY, 422)):
        assert get(client, "/search", query=query).status_code == status, len(query)
    assert get(client, "/search", **{"query": "x", "page[size]": 1}).status_code == 400


def test_the_key_outside_the_credential(client):
    says("A call that holds the key anywhere else as well, in the address, a header, a body or an argument, is refused with "
         "400, and nothing of it is repeated.", "The host name of the address is not looked at.")
    reply = get(client, "/tickets", external_id=KEY)
    assert reply.status_code == 400 and KEY not in reply.text


# ------------------------------------------------------------------ the changes
CHANGES = ["What holds for every change", "A new ticket", "An update of a ticket", "The fields of a ticket", "The status",
           "The person and the group", "Articles and translations", "What a change is refused for", "Where a change shows",
           "Keys and words of the door in the company's records"]


@pytest.fixture()
def fresh(app, client):
    """The records of a company nobody has changed. It is put back afterwards: the other tests count its records."""
    store = app.state.ctx.store
    store.reset()
    yield store
    store.reset()


def change(client, path, body, **more):
    return client.request("PUT", f"{API}{path}", headers={**H, **more}, json=body)


def names(cell):
    return set(code(cell))


def test_the_section_on_changes():
    text = section("Changes")
    assert re.findall(r"^### (.*)$", text, re.M) == CHANGES
    changing = {name: routes_of(name) for name, one in TOOLS.items() if one["effect"] == "change"}
    assert {code(row[0])[0]: code(row[1]) for row in rows(text.split("### ")[0])} == changing
    six = {route for some in changing.values() for route in some}
    assert (len(six), len(changing)) == (6, 5) and six == {name for name, one in ROUTES.items() if one["effect"] == "change"}
    says("Six routes change something, and five tools are these routes.")
    assert not re.search(r"\b501\b|not built|part two", FLAT, re.I)


def test_the_least_a_new_ticket_needs_and_its_number(client, fresh):
    text = section("A new ticket", "###")
    least = json.loads("".join(re.findall(r"^    (.*)$", text, re.M)))
    send = {"headers": {**H, "Idempotency-Key": "one"}, "json": least}
    first, again = (client.post(f"{API}/tickets", **send) for _ in range(2))
    assert first.status_code == 201 and first.json()["ticket"]["external_id"] == "TKT-4170" and "`TKT-4170`" in text
    assert again.json() == first.json() and len(fresh.data["su_tickets"]) == 45
    word = SPEC["api"]["idempotency"]["answer_header"]
    assert [one.headers[word["name"]] for one in (first, again)] == [word["first"], word["again"]] == ["miss", "hit"]
    assert f"`{word['name']}` says `miss` or `hit`" in " ".join(text.split())
    with_key = [name for name, one in ROUTES.items() if "Idempotency-Key" in ((one.get("headers") or {}).get("properties") or {})]
    assert with_key == ["CreateTicket"]
    assert f"The product keeps a key for {SPEC['api']['idempotency']['lasts']}." in " ".join(text.split())
    for name in least["ticket"]:  # it is the least: nothing of it can be left out
        less = {one: value for one, value in least["ticket"].items() if one != name}
        assert client.post(f"{API}/tickets", headers=H, json={"ticket": less}).status_code == 422, name


def test_the_other_numbers_of_the_section(client, fresh):
    says(f"Each of the {len(staff(fresh.data))} employees may make every change", f"the last {KEYS_KEPT:,} are held",
         f"A comment over {LONGEST_TEXT // 1024} kB is refused")
    assert f"| `permission_group_id` | only `{ids.PERMISSION_GROUP}` | only `{ids.PERMISSION_GROUP}` | no field |" in TEXT
    # the safe update: 409 when the ticket has changed since, whatever safe_update says; without it the stamp is not read
    for safe in (True, False):
        late = change(client, "/tickets/4118", {"ticket": {"safe_update": safe, "updated_stamp": "2026-11-01T00:00:00Z"}})
        assert late.status_code == SPEC["api"]["errors"]["conflict"]["status"] == 409
    assert change(client, "/tickets/4118", {"ticket": {"updated_stamp": "2026-11-01T00:00:00Z"}}).status_code == 200


def test_the_sentences_that_the_second_review_asked_for():
    """What each of them says is held by a call in test_named_zendesk_second_review.py, test_named_texts.py,
    test_named_doors_key_written.py and test_named_doors_log.py."""
    says("another `include` counts as another body.",
         "A key belongs to the user who sends it, so the same key from another user makes a second ticket.",
         "Of two equal names in one object of a body the last one counts",
         f"of one field the first {MOST_FAULTS} at most",
         "With an `assignee_id` that names a person beside it, that person has the ticket without a group.",
         "The submitter stays, and so does the author of every earlier comment and audit.",
         "also what looks like a tag or an entity, so a text that was read can be sent back",
         "The server's own log writes the key in an address as `***`.")
    contract = " ".join((PAGE.parents[1] / "README.md").read_text(encoding="utf-8").split())
    for sentence in ("An `effects` that is sent empty counts as not sent. One that holds only commas serves nothing, "
                     "and one with an unknown word is refused.",
                     "The names inside the detail of a refusal stay as the door wrote them."):
        assert sentence in contract, sentence


def test_an_update_sent_twice(client, fresh):
    says("**`Idempotency-Key` is not read here**", "The same update sent twice writes twice")
    for count in (1, 2):
        assert change(client, "/tickets/4118", {"ticket": {"comment": {"body": "x"}}}, **{"Idempotency-Key": "a"}).status_code == 200
        assert len(fresh.data["su_tickets"]["TKT-4118"]["messages"]) == count


def test_the_fields_of_a_ticket_are_those_of_the_spec(client, fresh):
    text = section("The fields of a ticket", "###")
    table = rows(text)
    for route, column in (("CreateTicket", 1), ("UpdateTicket", 2)):
        named = {name for row in table if row[column] != "no field" for name in names(row[0])}
        taken = set(ROUTES[route]["body"]["properties"]["ticket"]["properties"])
        assert named | set(WITHOUT_A_PLACE) == taken and not named & set(WITHOUT_A_PLACE), route
    listed = text.split("These fields have no place")[1].split("- **A comment**")[0].split("is refused:")[1]
    assert code(listed) == list(WITHOUT_A_PLACE)
    ways = ", ".join(f"{number} {word}" for number, word in CHANNEL_OF_VIA.items())
    assert ways in next(row for row in table if row[0] == "`via_id`")[1]
    assert f"at most {LONGEST_TEXT:,} bytes" in " ".join(text.split()) and f"takes {MOST_COMMENTS:,} comments" in text


def test_the_table_of_the_status(client, fresh):
    text = section("The status", "###")
    [head] = [line for line in text.splitlines() if line.startswith("| State")]
    table = rows(text)
    assert [row[0] for row in table] == list(STATUS) and code(head) == ["open", "pending", "solved", "closed"]
    for state, *cells in table:
        for status, after in zip(code(head), cells):
            fresh.reset()
            held = fresh.data["su_tickets"]["TKT-4118"]
            held["state"] = state
            reply = change(client, "/tickets/4118", {"ticket": {"status": status}})
            assert (reply.status_code == 422) is (after == "refused"), (state, status)
            assert held["state"] == (state if after in ("refused", "no change") else after), (state, status)


def test_the_people_and_the_group(client, fresh):
    seats = {key for team in fresh.data["su_teams"].values() for key in [team["team_leader_id"], *team["advisers"]]}
    teams = {one["name"]: {one["team_leader_id"], *one["advisers"]} for one in fresh.data["su_teams"].values()}
    outside = [one for one in fresh.data["su_tickets"].values() if one["owner_id"] and one["owner_id"] not in teams[one["team"]]]
    says(f"one of the {len(seats)} employees who have a seat in a group",
         f"also on the {len(outside)} tickets that somebody from outside the group holds")
    for held in outside:
        path = f"/tickets/{num(held['id'])}"
        read = get(client, path).json()["ticket"]
        reply = change(client, path, {"ticket": {name: read[name] for name in ("assignee_id", "group_id")}}).json()
        assert reply == {"ticket": read, "audit": None}


def test_the_fields_of_an_article_are_those_of_the_spec():
    table = rows(section("Articles and translations", "###"))
    for column, (route, wrapper) in enumerate((("CreateArticle", "article"), ("UpdateArticle", "article"),
                                               ("UpdateTranslation", "translation")), 1):
        named = {name for row in table if row[column] not in ("no field", "not here") for name in names(row[0])}
        assert named == set(ROUTES[route]["body"]["properties"][wrapper]["properties"]), route
    assert {name for row in table if row[2] == "not here" for name in names(row[0])} == {"title", "body", "draft", "locale"}
    # the one value that passes, as the code has it
    only = {name: row for row in table for name in names(row[0])}
    for name, passes in NOT_KEPT.items():
        cells = {cell for cell in only[name][1:] if cell != "no field"}
        assert cells == {"only 0" if name == "position" else f"only `{json.dumps(passes)}`"}, name


def test_the_first_article_and_what_is_said_of_the_routes(client, fresh):
    for number in (9001, 9002):  # the same new article sent twice is two
        reply = client.post(f"{API}/help_center/en-gb/sections/9900000/articles", headers=H,
                            json={"article": {"title": "x", "locale": "en-gb"}, "notify_subscribers": False})
        assert reply.status_code == 201 and reply.json()["article"]["id"] == 12000000 + number
        assert fresh.data["su_articles"][f"KB-{number}"]["topics"] == []
    assert "`KB-9001`" in TEXT
    reply = change(client, "/help_center/articles/12000005", {"article": {"title": "x"}})
    assert "UpdateTranslation" in reply.text and list(reply.json()["errors"]) == ["title"]
    says("by its own name: `title`, and not `article.title`.")


def test_the_two_layouts_written_out_under_the_table_of_refusals(client, fresh):
    text = section("Refusals", "###")
    invalid, repeated = (json.loads(one) for one in re.findall(r"(?:^    .*\n)+", text, re.M))
    invalid["details"]["priority"][0]["description"] = "A ticket of this company needs a priority: urgent, high, normal or low."
    ticket = {"comment": {"body": "x"}, "requester_id": 1002603, "custom_fields": [
        {"id": 5000101, "value": "delivery"}, {"id": 5000102, "value": "one_order"}]}
    lacks = client.post(f"{API}/tickets", headers=H, json={"ticket": ticket})
    assert (lacks.status_code, lacks.json()) == (422, invalid)
    keyed = {**H, "Idempotency-Key": "two"}
    assert client.post(f"{API}/tickets", headers=keyed, json={"ticket": {**ticket, "priority": "low"}}).status_code == 201
    other = client.post(f"{API}/tickets", headers=keyed, json={"ticket": {**ticket, "priority": "high"}})
    assert (other.status_code, other.json()) == (400, repeated)


def test_the_words_of_the_history_are_those_the_door_writes(client, fresh):
    """One update after the other that makes every word, and the keys each entry then has."""
    for sent in ({"comment": {"body": "x", "public": False}, "subject": "New", "priority": "urgent", "requester_id": 1002603,
                  "tags": ["a"], "assignee_id": None, "status": "pending", "custom_fields": [{"id": 5000103, "value": "ORD-1"}]},
                 {"status": "solved"}, {"status": "open"}):
        before = len(fresh.data["su_tickets"]["TKT-4118"]["history"])
        assert change(client, "/tickets/4118", {"ticket": sent}).status_code == 200
        assert len(fresh.data["su_tickets"]["TKT-4118"]["history"]) > before
    written = {entry["what"]: set(entry) - {"at", "by", "what"} for entry in fresh.data["su_tickets"]["TKT-4118"]["history"][1:]
               if entry["at"] >= "2026-11-30"}
    least = json.loads("".join(re.findall(r"^    (.*)$", section("A new ticket", "###"), re.M)))
    assert client.post(f"{API}/tickets", headers=H, json=least).status_code == 201
    [first] = fresh.data["su_tickets"]["TKT-4170"]["history"]
    written[first["what"]] = set(first) - {"at", "by", "what"}
    assert "opened" in written
    text = section("Keys and words of the door in the company's records", "###")
    assert {code(row[0])[0]: names(row[1]) for row in rows(text)} == written
    assert "`zendesk_tags`" in text and "`entered_by`" in text and "zendesk_tags" in fresh.data["su_tickets"]["TKT-4118"]
    change(client, "/tickets/4118", {"ticket": {"comment": {"body": "x", "author_id": 2003384}}})
    assert fresh.data["su_tickets"]["TKT-4118"]["messages"][-1]["entered_by"] == "EMP-3043"
