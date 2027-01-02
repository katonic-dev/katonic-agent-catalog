"""What the tests of the Zendesk door's changes share. This file holds no test and imports nothing of the door.

changed() and made() send a change and compare the whole store with what the test wrote out by hand: one key more, or one
key left as it was, fails. refused() sends a change that is refused and compares the whole store with what it was. What
an answer must hold is worked out by the second mapping (named_zendesk_second.py and named_zendesk_second_trail.py).
"""

import copy
import json
from datetime import datetime, timedelta

import named_zendesk_second as second
import named_zendesk_second_trail as trail
from conftest import H, TODAY
from named_zendesk_second import ADMIN, API, MCP, STATUS, get, last, num, oid, t, tool, uid

INTERCOM = "/support/intercom/mcp"
CARD = "4111 1111 1111 1111"
FIRST = "2026-11-30T11:07"        # the minute after the latest moment on any ticket of the starting data
CATEGORIES = "delivery, damaged_or_faulty_goods, returns_and_refunds, invoice_and_account, installation, maintenance_visit"
IMPACTS = "a_safety_risk, a_site_stopped, one_order, a_question"
NEEDS = {"custom_fields": [{"id": 5000101, "value": "delivery"}, {"id": 5000102, "value": "one_order"}]}
# the least that a new ticket needs
LEAST = {"comment": {"body": "Where is it?"}, "requester_id": 1002603, "priority": "normal", **NEEDS}
# and the record it becomes
MADE = {"id": "TKT-4170", "customer_id": "CUS-602", "contact_id": "CNT-2603", "reporter": None, "channel": "web form",
        "opened_at": FIRST, "opened_by": ADMIN, "subject": "", "description": "Where is it?", "category": "delivery",
        "impact": "one order", "priority": "normal", "team": None, "owner_id": None, "state": "new", "order_id": None,
        "invoice_number": None, "site_address": None, "job_number": None, "asset_tag": None, "attachments": [],
        "topic_id": None, "first_response_at": None, "resolved_at": None, "closed_at": None, "messages": [],
        "history": [{"at": FIRST, "by": ADMIN, "what": "opened"}], "promised_updates": []}


# ------------------------------------------------------------------ sending
def put(client, key, ticket, user=None, **more):
    return client.put(f"{API}/tickets/{num(key)}", headers={**H, **more}, params={"user": user} if user else None,
                      json={"ticket": ticket})


def post(client, ticket, user=None, include=None, **more):
    query = {name: value for name, value in (("user", user), ("include", include)) if value}
    return client.post(f"{API}/tickets", headers={**H, **more}, params=query or None, json={"ticket": ticket})


def send(client, key, ticket, user=None):
    """An update of the ticket with this key, or a new ticket where key is None."""
    return put(client, key, ticket, user) if key else post(client, ticket, user)


def picture(store):
    return copy.deepcopy(store.data), dict(store.counters)


# ------------------------------------------------------------------ what is expected
def next_minute(moment):
    at = datetime.fromisoformat(moment).replace(second=0) + timedelta(minutes=1)
    return at.isoformat(timespec="minutes")


def next_time(d, key):
    """The minute that the next change of this ticket is written at: the minute after the latest thing that happened on
    it, and never before the company's day has begun."""
    return max(next_minute(second.latest(d, key)), f"{TODAY}T00:00")


def audit_of(d, key, at, by):
    """The one audit of a ticket at a time by a person, None when there is none."""
    found = [one for one in trail.audits(d, key) if (one["created_at"], one["author_id"]) == (t(at), uid(by))]
    assert len(found) < 2
    return found[0] if found else None


def details(**fields):
    """The body of a ticket that is not valid. A value is (kind, sentence) or a list of them."""
    shown = {name: [{"type": kind, "description": says} for kind, says in (rows if isinstance(rows, list) else [rows])]
             for name, rows in fields.items()}
    return {"error": "RecordInvalid", "description": "Record validation errors", "details": shown}


def base(*rows):
    """The same for ticket fields: each row is (kind, the title and the sentence, the id, the type of the field)."""
    return {"error": "RecordInvalid", "description": "Record validation errors", "details": {"base": [
        {"type": kind, "description": says, "error": None, "ticket_field_id": ident, "ticket_field_type": sort}
        for kind, says, ident, sort in rows]}}


def card(ending="1111"):
    return (f"The text holds what the company's rule EM-6 takes for a card number (13 to 19 digits, ending {ending}). The "
            "company keeps no card number in its records: leave it out, or give its last four digits only.")


# ------------------------------------------------------------------ a change that takes, and one that does not
def changed(client, store, key, ticket, fields=None, entries=(), messages=(), user=None):
    """Send an update. fields, entries and messages are ALL it may write, without the time; an entry or a message that
    names no author is by who sends. Gives the answer."""
    by, at = user or ADMIN, next_time(store.data, key)
    expected, counters = picture(store)
    record = expected["su_tickets"][key]
    record |= {name: at if value == "AT" else value for name, value in (fields or {}).items()}
    record["history"] += [{"at": at, "by": by, **entry} for entry in entries]
    record["messages"] += [{"at": at, "from": by, **message} for message in messages]
    reply = put(client, key, ticket, user)
    assert reply.status_code == 200, reply.text
    assert store.data["su_tickets"][key] == record
    assert store.data == expected and store.counters == counters
    wrote = bool(fields or entries or messages)
    audit = audit_of(expected, key, at, by) if wrote else None
    assert bool(audit) is wrote
    assert reply.json() == {"ticket": second.ticket(expected, key), "audit": audit}
    listed = last(store)
    assert (listed["operation"], listed["outcome"], listed["status"]) == ("UpdateTicket", "applied", 200)
    return reply.json()


def made(client, store, ticket, fields=None, entries=None, user=None, number=4170, at=FIRST, **more):
    """Send a new ticket. fields are what differs from MADE, entries the whole of its history without the time."""
    by, (expected, counters) = user or ADMIN, picture(store)
    history = [{"at": at, "by": by, **entry} for entry in entries or [{"what": "opened"}]]
    key = f"TKT-{number}"
    record = {**MADE, "opened_at": at, "opened_by": by, **(fields or {}), "id": key, "history": history}
    expected["su_tickets"][key] = record
    reply = post(client, ticket, user, **more)
    assert reply.status_code == 201, reply.text
    assert store.data["su_tickets"][key] == record
    assert store.data == expected and store.counters == {**counters, "ticket-opened": number + 1}
    answer = reply.json()
    assert {name: answer[name] for name in ("ticket", "audit")} == {
        "ticket": second.ticket(expected, key), "audit": audit_of(expected, key, at, by)}
    assert answer["audit"]["events"][0]["body"] == record["description"]
    assert (last(store)["operation"], last(store)["outcome"], last(store)["status"]) == ("CreateTicket", "applied", 201)
    return answer


def refused(client, store, key, ticket, body, status=422, user=None):
    """Send what is refused with this body. Nothing in the store may differ, and no number is used."""
    before = picture(store)
    reply = send(client, key, ticket, user)
    assert (reply.status_code, reply.json()) == (status, body), reply.text
    assert picture(store) == before
    listed = last(store)
    assert (listed["operation"], listed["outcome"], listed["status"]) == (
        "UpdateTicket" if key else "CreateTicket", "refused", status)
    if "details" in body and status == 422 and "type" in str(body):
        says = " ".join(one["description"] for rows in body["details"].values() for one in rows)
        assert listed["reason"] and says.startswith(listed["reason"][:200])


# ------------------------------------------------------------------ the same ticket on every address
def intercom(client, name, args, user=None):
    return tool(client, name, args, f"{INTERCOM}?user={user}" if user else INTERCOM)


def in_intercom(client, key):
    stopped, shown = intercom(client, "get_conversation", {"id": f"1{num(key):06d}"})
    assert stopped is False, shown
    return shown


def found_in(client, path, wrapper, name="id"):
    reply = get(client, path)
    assert reply.status_code == 200, reply.text
    return {one[name]: one for one in reply.json()[wrapper]}


def seen_everywhere(client, store, key):
    """The ticket as the records now hold it, on every address that shows it: this door's routes and tools, its views
    and its search, the company's own operations, and the Intercom door."""
    d, number = store.data, num(key)
    held, shown = d["su_tickets"][key], second.ticket(d, key)
    assert get(client, f"/tickets/{number}").json() == {"ticket": shown}
    assert tool(client, "C_tickets_getTicketById", {"ticket_id": number}) == (False, {"ticket": shown})
    assert found_in(client, "/tickets", "tickets")[number] == shown
    assert get(client, f"/tickets/{number}/comments").json()["comments"] == second.comments(d, key)
    audits = trail.audits(d, key)
    assert get(client, f"/tickets/{number}/audits").json()["audits"] == audits
    assert get(client, f"/tickets/{number}/audits/{audits[-1]['id']}").json() == {"audit": audits[-1]}
    whole, path = {}, "/ticket_audits?page[size]=100"
    while path:  # there are 81 at the start
        page = get(client, path).json()
        whole |= {one["id"]: one for one in page["audits"]}
        path = page["after_url"] and f"/ticket_audits?page[size]=100&page[after]={page['after_cursor']}"
    assert [whole[one["id"]] for one in audits] == audits
    metric = trail.metric(d, key)
    if held["state"] not in ("resolved", "closed"):  # a time of an end that is over again is not the full resolution
        metric["full_resolution_time_in_minutes"] = {"calendar": None, "business": None}
    assert get(client, f"/tickets/{number}/metrics").json() == {"ticket_metric": metric}
    assert get(client, f"/ticket_metrics/{8000000 + number}").json() == {"ticket_metric": metric}
    unsolved = STATUS[held["state"]] in ("new", "open", "pending")
    places = {6000001: unsolved and held["owner_id"] is None, 6000002: unsolved, 6000003: held["state"] == "pending customer"}
    places |= {6000010 + num(team): unsolved and held["team"] == one["name"] for team, one in d["su_teams"].items()}
    for view, holds in places.items():
        assert (found_in(client, f"/views/{view}/tickets", "tickets").get(number) == shown) is holds, view
    query = f"type:ticket status:{shown['status']} priority:{shown['priority']} organization:{oid(held['customer_id'])}"
    query += "".join(f" tags:{tag}" for tag in shown["tags"][:1])
    assert found_in(client, f"/search?query={query}", "results")[number] == {**shown, "result_type": "ticket"}
    plain = client.get(f"/support/tickets/{key}", headers=H).json()
    assert {name: value for name, value in plain.items() if name not in ("drafts_on_file", "demo_data")} == json.loads(json.dumps(held))
    listed = client.get("/support/tickets", headers=H, params={"state": held["state"]}).json()["items"]
    assert [one["subject"] for one in listed if one["id"] == key] == [held["subject"]]
    other = in_intercom(client, key)
    assert other["custom_attributes"]["company_state"] == held["state"] and (other["state"] == "closed") is (
        held["state"] == "closed")
    assert other["admin_assignee_id"] == (num(held["owner_id"]) if held["owner_id"] else 0)
    assert other["title"] == held["subject"]
    return other
