"""A second mapping of the company's support records to the records of the product, for the tests of the Zendesk door.
This file holds no test, and it imports nothing of the door's package: what a test expects is worked out here from the
record sets alone, its ids included. Whoever builds another record type adds its expected form here.
"""

import base64
import html
import json
import re
from datetime import datetime, timezone

from conftest import H, KEY

HOST = "http://testserver"
REST = "/support/zendesk/rest"
API = f"{REST}/api/v2"
READ = "/support/zendesk/rest-read/api/v2"
MCP = "/support/zendesk/mcp"
ADMIN, AGENT = "EMP-3043", "EMP-3384"
M = 1_000_000

TICKET_KEYS = set(
    "allow_attachments allow_channelback from_messaging_channel has_incidents assignee_id brand_id custom_status_id due_at "
    "encoded_id forum_topic_id problem_id recipient satisfaction_rating ticket_form_id collaborator_ids email_cc_ids "
    "follower_ids followup_ids sharing_agreement_ids created_at custom_fields description external_id generated_timestamp "
    "group_id id is_public organization_id priority raw_subject subject requester_id status submitter_id support_type tags "
    "type updated_at url via".split())
COMMENT_KEYS = set("attachments audit_id author_id body plain_body created_at html_body id metadata public type via".split())
USER_KEYS = set(
    "active alias custom_role_id notes photo signature suspension_details ticket_restriction chat_only moderator "
    "only_private_comments report_csv restricted_agent shared shared_agent created_at updated_at default_group_id details "
    "email external_id iana_time_zone last_login_at locale locale_id suspended time_zone two_factor_auth_enabled verified "
    "id name organization_id phone shared_phone_number role role_type tags url user_fields".split())
ORGANIZATION_KEYS = set(
    "children_count created_at details group_id notes ticket_restriction updated_at domain_names external_id id name "
    "organization_fields shared_comments shared_tickets tags url".split())
GROUP_KEYS = set("created_at updated_at default deleted description id is_public name url".split())
FIELD_KEYS = set(
    "active agent_can_edit agent_description description collapsed_for_agents editable_in_portal required_in_portal "
    "visible_in_portal created_at updated_at id key title type position raw_description raw_title raw_title_in_portal "
    "removable required title_in_portal url".split())

STATUS = {"new": "new", "open": "open", "waiting on us": "open", "pending customer": "pending", "resolved": "solved",
          "closed": "closed"}
CHANNEL = {"web form": "web", "email": "mail", "chat": "chat", "phone": "phone_call_inbound"}
NO_EVENT = ("acknowledged", "unsnoozed")
OWN = "The product's own field."
# id, key, type, title, the company's key, whether an agent may edit it, what its description says more
FIELD_ROWS = [
    (5000001, "standard::subject", "subject", "Subject", None, True, ""),
    (5000002, "standard::status", "status", "Status", None, True, ""),
    (5000003, "standard::priority", "priority", "Priority", None, True, ""),
    (5000101, "category", "tagger", "Category", "category", True, " A new ticket needs it."),
    (5000102, "impact", "tagger", "Impact", "impact", True, " A new ticket needs it."),
    (5000103, "order_id", "text", "Order", "order_id", True, ""),
    (5000104, "invoice_number", "text", "Invoice", "invoice_number", True, ""),
    (5000105, "site_address", "text", "Site address", "site_address", True, ""),
    (5000106, "job_number", "text", "Job number", "job_number", True, ""),
    (5000107, "asset_tag", "text", "Asset tag", "asset_tag", True, ""),
    (5000108, "topic_id", "text", "Help topic", "topic_id", True, ""),
    (5000109, "reporter", "text", "Reported by", "reporter", False, " Read only."),
    (5000110, "company_state", "tagger", "State in the company", "state", False,
     " Read only. It tells waiting on us from open."),
    (5000111, "first_response_at", "text", "First response", "first_response_at", False, " Read only."),
    (5000112, "resolved_at", "text", "Resolved", "resolved_at", False, " Read only."),
    (5000113, "closed_at", "text", "Closed", "closed_at", False, " Read only."),
    (5000114, "promised_updates", "textarea", "Promised updates", "promised_updates", False, " Read only."),
    (5000115, "attachment_names", "text", "Files named", "attachments", False,
     " Read only. The files themselves are not held.")]
OPTION_WORDS = {
    5000101: ["delivery", "damaged or faulty goods", "returns and refunds", "invoice and account", "installation",
              "maintenance visit"],
    5000102: ["a safety risk", "a site stopped", "one order", "a question"],
    5000110: ["new", "open", "waiting on us", "pending customer", "resolved", "closed"]}


# ------------------------------------------------------------------ asking the door
def get(client, path, headers=None, **query):
    """GET of a path below api/v2. A name with brackets is given as query={...} in the path or by ask()."""
    return client.get(f"{API}{path}", headers=headers or H, params=query or None)


def ask(client, path, query=None, headers=None):
    return client.get(f"{API}{path}", headers=headers or H, params=query)


def last(store):
    return store.calls[-1]


def basic(user, key=KEY):
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{key}".encode()).decode()}


def tool(client, name, args=None, address=MCP):
    """(whether the tool refused, its answer read as JSON where it is JSON)."""
    reply = client.post(address, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                  "params": {"name": name, "arguments": args or {}}}).json()["result"]
    text = reply["content"][0]["text"]
    try:
        return bool(reply.get("isError")), json.loads(text)
    except ValueError:
        return bool(reply.get("isError")), text


# ------------------------------------------------------------------ the ids and the times
def num(key):
    return int(key.split("-")[1])


def uid(key):
    return None if key is None else (1 if key.startswith("CNT") else 2) * M + num(key)


def oid(key):
    return 3 * M + num(key)


def gid(key):
    return 4 * M + num(key)


def t(moment):
    if moment is None:
        return None
    return datetime.fromisoformat(moment).replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def secs(moment):
    return int(datetime.fromisoformat(moment).replace(tzinfo=timezone.utc).timestamp())


def staff(d):
    return sorted((key for key, who in d["rg_employees"].items() if who["department_id"] == "DEP-21"), key=num)


def people(d):
    return sorted(d["su_contacts"], key=num) + staff(d)


def link(path):
    return f"{HOST}{API}{path}.json"


def latest(d, key):
    """The latest thing that happened on a ticket: every time it holds but those still to come."""
    ticket = d["su_tickets"][key]
    held = [ticket[name] for name in ("opened_at", "first_response_at", "resolved_at", "closed_at")]
    held += [one["at"] for one in ticket["messages"] + ticket["history"]]
    held += [promise[name] for promise in ticket["promised_updates"] for name in ("recorded_at", "given_at")]
    return max((one for one in held if one), key=secs)


# ------------------------------------------------------------------ a ticket and its comments
def by_whom(ticket, name, at):
    """Who a name of the records is. "web form" is the contact who asked at that time: today's contact, walked back over
    each change of the requester that came later."""
    if name != "web form":
        return name
    contact = ticket["contact_id"]
    for entry in reversed(ticket.get("history") or []):
        if entry["what"] == "requester changed" and secs(entry["at"]) > secs(at):
            contact = entry["contact_was"]
    return contact


def via(channel):
    return {"channel": CHANNEL[channel], "source": {"from": {}, "to": {}, "rel": "inbound" if channel == "phone" else None}}


def option_value(word):
    return "_".join(word.split(" "))


def custom_values(ticket):
    out = []
    for ident, _, kind, _, source, _, _ in FIELD_ROWS[3:]:
        held = ticket[source]
        if held in (None, "", []):
            value = None
        elif kind == "tagger":
            value = option_value(held)
        elif source in ("first_response_at", "resolved_at", "closed_at"):
            value = t(held)
        elif source == "attachments":
            value = ",".join(held)
        elif source == "promised_updates":
            value = "\n".join(f"Due {t(p['due_at'])}: {p['what']}" + (f" (given {t(p['given_at'])})" if p["given_at"] else "")
                              for p in held)
        else:
            value = held
        out.append({"id": ident, "value": value})
    return out


def ticket(d, key):
    held = d["su_tickets"][key]
    team = [one["id"] for one in d["su_teams"].values() if one["name"] == held["team"]]
    empty = dict.fromkeys(("brand_id", "custom_status_id", "due_at", "encoded_id", "forum_topic_id", "problem_id", "recipient",
                           "satisfaction_rating", "ticket_form_id", "type"))
    return {
        **empty, **dict.fromkeys(("allow_attachments", "allow_channelback", "from_messaging_channel", "has_incidents"), False),
        **{name: [] for name in ("collaborator_ids", "email_cc_ids", "follower_ids", "followup_ids", "sharing_agreement_ids")},
        "id": num(key), "url": link(f"/tickets/{num(key)}"), "external_id": key, "subject": held["subject"],
        "raw_subject": held["subject"], "description": held["description"], "status": STATUS[held["state"]],
        "priority": held["priority"], "via": via(held["channel"]), "requester_id": uid(held["contact_id"]),
        "submitter_id": uid(by_whom(held, held["opened_by"], held["opened_at"])), "assignee_id": uid(held["owner_id"]),
        "group_id": gid(team[0]) if team else None, "organization_id": oid(held["customer_id"]),
        "tags": held.get("zendesk_tags", []), "custom_fields": custom_values(held), "created_at": t(held["opened_at"]),
        "updated_at": t(latest(d, key)), "generated_timestamp": secs(latest(d, key)), "support_type": "agent",
        "is_public": True}


def makes_event(entry):
    if entry["what"] == "snoozed":
        return "from" in entry and "to" in entry
    return entry["what"] not in NO_EVENT


def audit_ids(held):
    """{("history" or "messages", place): the id of the audit that holds it}, by the four steps of the design."""
    rows = [("history", place, one["at"], by_whom(held, one.get("entered_by", one["by"]), one["at"]))
            for place, one in enumerate(held["history"], 1) if makes_event(one)]
    rows += [("messages", place, one["at"], by_whom(held, one.get("entered_by", one["from"]), one["at"]))
             for place, one in enumerate(held["messages"], 1)]
    out = {}
    for where, place, at, who in rows:
        first = next(row for row in rows if row[2:] == (at, who))
        out[where, place] = num(held["id"]) * M + (300000 if first[0] == "history" else 400000) + first[1]
    return out


def as_html(text):
    parts = [html.escape(part.strip(), quote=False).replace("\n", "<br>") for part in re.split(r"\n\s*\n", text) if part.strip()]
    return "".join(f"<p>{part}</p>" for part in parts)


def comments(d, key):
    held, base = d["su_tickets"][key], num(key) * M
    audit = audit_ids(held)
    opened = next(place for place, one in enumerate(held["history"], 1) if one["what"] == "opened")
    rows = [(held["opened_at"], base + 100000, held["description"],
             uid(by_whom(held, held["opened_by"], held["opened_at"])), True, audit["history", opened],
             via(held["channel"]))]
    rows += [(one["at"], base + 100000 + place, one["text"], uid(one["from"]), True, audit["messages", place],
              via(held["channel"])) for place, one in enumerate(held["messages"], 1)]
    rows += [(one["at"], base + 200000 + place, one["text"], uid(one["by"]), False, audit["history", place], via("web form"))
             for place, one in enumerate(held["history"], 1) if one["what"] == "note"]
    return [{"id": ident, "type": "Comment", "author_id": who, "body": text, "plain_body": text, "html_body": as_html(text),
             "public": public, "attachments": [], "audit_id": within, "via": how, "created_at": t(at),
             "metadata": {"system": {}, "custom": {}}}
            for at, ident, text, who, public, within, how in sorted(rows, key=lambda row: (secs(row[0]), row[1]))]


# ------------------------------------------------------------------ users, organizations, groups
def user(d, key):
    empty = dict.fromkeys((
        "alias", "custom_role_id", "notes", "photo", "signature", "suspension_details", "ticket_restriction", "created_at",
        "updated_at", "iana_time_zone", "last_login_at", "locale", "locale_id", "suspended", "time_zone",
        "two_factor_auth_enabled", "verified", "phone", "shared_phone_number", "email", "organization_id", "default_group_id",
        "role_type"))
    empty |= dict.fromkeys(("chat_only", "moderator", "only_private_comments", "report_csv", "restricted_agent", "shared",
                            "shared_agent"), False)
    out = {**empty, "id": uid(key), "url": link(f"/users/{uid(key)}"), "external_id": key, "tags": [], "active": True}
    if key.startswith("CNT"):
        held, profiles = d["su_contacts"][key], d["su_service_profiles"].values()
        out |= {"name": held["name"], "email": held["email"], "details": held["role"], "role": "end-user",
                "organization_id": oid(held["customer_ids"][0]), "user_fields": {
                    "phone_ending": held["phone_ending"],
                    "authorised_contact": key in [one for profile in profiles for one in profile["authorised_contacts"]],
                    "preferred_contact": key in [profile["preferred_contact_id"] for profile in profiles],
                    "organization_ids": ",".join(str(oid(one)) for one in held["customer_ids"])}}
        return out
    held = d["rg_employees"][key]
    mine = sorted(num(one["id"]) for one in d["su_teams"].values() if key == one["team_leader_id"] or key in one["advisers"])
    out |= {"name": held["name"], "details": held["title"], "role": "agent",
            "default_group_id": 4 * M + mine[0] if mine else None,
            "user_fields": {"team_leader": key in [one["team_leader_id"] for one in d["su_teams"].values()]}}
    if key == ADMIN:
        out |= {"role": "admin", "role_type": 4}
    return out


def organization(d, key):
    held = d["rg_customers"][key]
    profile = [one for one in d["su_service_profiles"].values() if one["customer_id"] == key][0]
    empty = dict.fromkeys(("created_at", "details", "group_id", "notes", "ticket_restriction", "updated_at", "shared_comments",
                           "shared_tickets"))
    preferred = profile["preferred_contact_id"]
    return {
        **empty, "id": oid(key), "url": link(f"/organizations/{oid(key)}"), "external_id": key, "name": held["name"],
        "children_count": 0, "tags": [], "domain_names": [one for one in [profile["email_domain"]] if one],
        "organization_fields": {
            "tier": profile["tier"], "country": held["country"], "terms": held["terms"], "buys_from": held["buys_from"],
            "preferred_contact": None if preferred is None else str(uid(preferred)),
            "authorised_contacts": ",".join(str(uid(one)) for one in profile["authorised_contacts"]) or None}}


def group(d, key):
    held = d["su_teams"][key]
    says = f"{key}. Led by {held['team_leader_id']}."
    if held["mailbox_of_its_own"] is not None:
        says += f" Mailbox: {held['mailbox_of_its_own']}."
    return {"id": gid(key), "url": link(f"/groups/{gid(key)}"), "name": held["name"], "description": says, "default": False,
            "deleted": False, "is_public": True, "created_at": None, "updated_at": None}


# ------------------------------------------------------------------ ticket fields
def ticket_field(ident):
    position, row = next((place, row) for place, row in enumerate(FIELD_ROWS, 1) if row[0] == ident)
    _, key, kind, title, source, editable, more = row
    says = OWN if source is None else f"Kept by the company as {source}.{more}"
    out = {"id": ident, "url": link(f"/ticket_fields/{ident}"), "key": key, "type": kind, "position": position,
           "active": True, "agent_can_edit": editable, "removable": source is not None, "created_at": None, "updated_at": None,
           **dict.fromkeys(("title", "raw_title", "title_in_portal", "raw_title_in_portal"), title),
           **dict.fromkeys(("description", "raw_description", "agent_description"), says),
           **dict.fromkeys(("collapsed_for_agents", "editable_in_portal", "required_in_portal", "visible_in_portal", "required"),
                           False)}
    if ident in OPTION_WORDS:
        out["custom_field_options"] = [
            {"id": 14 * M + (ident - 5000100) * 1000 + place, "name": word, "raw_name": word, "value": option_value(word),
             "default": False, "position": place,
             "url": link(f"/ticket_fields/{ident}/options/{14 * M + (ident - 5000100) * 1000 + place}")}
            for place, word in enumerate(OPTION_WORDS[ident], 1)]
    values = {5000002: ["new", "open", "pending", "solved", "closed"], 5000003: ["low", "normal", "high", "urgent"]}.get(ident)
    if values:
        out |= {"sub_type_id": 0, "system_field_options": [
            {"name": word[0].upper() + word[1:], "value": word} for word in values]}
    return out
