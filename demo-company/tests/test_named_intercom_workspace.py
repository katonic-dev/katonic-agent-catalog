"""The company's support records as the product's records, on the real seed at the company date 2026-11-30.

Every expected value is worked out here from the company's own records. Nothing here is compared with a value that the
code under test gave earlier. The keys and history entries that only a door writes are put on a deep copy of the data.
"""

import copy
import html
import json
import re
from collections import Counter
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from company_demo.named.intercom import ids
from company_demo.named.intercom import workspace as ws
from conftest import create_app, make_env

TODAY = date(2026, 11, 30)
SETS = ("su_tickets", "su_emails", "su_calls", "su_chats", "su_service_conversations")
SPOKEN = SETS[2:]
OTHERS = {"su_emails": "EML-4201", "su_calls": "CALL-4301", "su_chats": "CHT-4401",
          "su_service_conversations": "CNV-4901"}
DIGIT = {"TKT": "1", "EML": "2", "CALL": "3", "CHT": "4", "CNV": "5"}

# ------------------------------------------------------------------ the vendor's layouts, in the vendor's order
CONVERSATION = """type id title created_at updated_at waiting_since snoozed_until open state read priority
admin_assignee_id
team_assignee_id company tags conversation_rating source contacts teammates custom_attributes topics ticket
first_contact_reply sla_applied statistics conversation_parts linked_objects ai_agent_participated ai_agent
sales_agent_participated sales_agent channel external_references monitor_evaluations scorecards""".split()
SOURCE = """type id delivered_as user_ip recipients reply_to subject body author attachments url redacted
email_message_metadata""".split()
PART = """type id part_type body created_at updated_at notified_at user_ip assigned_to admin_assignee_id
team_assignee_id
author attachments external_id redacted receipts email_message_metadata metadata state tags event_details
app_package_code
translations""".split()
STATISTICS = """type time_to_assignment time_to_admin_reply time_to_first_close time_to_last_close median_time_to_reply
first_contact_reply_at first_assignment_at first_admin_reply_at first_close_at last_assignment_at
last_assignment_admin_reply_at last_contact_reply_at last_admin_reply_at last_close_at last_closed_by_id count_reopens
count_assignments count_conversation_parts assigned_team_first_response_time
assigned_team_first_response_time_in_office_hours handling_time adjusted_handling_time""".split()
TICKET = """type id url custom_attributes state ticket_type ticket_type_description ticket_type_emoji
ticket_custom_state_admin_label ticket_custom_state_user_label""".split()
ATTACHMENT = "type name url content_type filesize width height".split()
CONTACT = """type id external_id workspace_id role email email_domain email_verified phone whatsapp_number name owner_id
has_hard_bounced marked_email_as_spam unsubscribed_from_emails created_at updated_at signed_up_at last_seen_at
last_replied_at last_contacted_at last_email_opened_at last_email_clicked_at language_override browser browser_version
browser_language os android_app_name android_app_version android_device android_os_version android_sdk_version
android_last_seen_at ios_app_name ios_app_version ios_device ios_os_version ios_sdk_version ios_last_seen_at
custom_attributes avatar tags notes companies location social_profiles opted_out_subscription_types
opted_in_subscription_types utm_campaign utm_content utm_medium utm_source utm_term referrer sms_consent
unsubscribed_from_sms enabled_push_messaging merge_history""".split()
COMPANY = """type id name app_id plan company_id remote_created_at created_at updated_at last_request_at size website
industry monthly_spend session_count user_count custom_attributes tags segments notes""".split()
# parent_id, parent_type, available_locales and parent_collection are the brief's additions to the vendor's article
ARTICLE_ITEM = """type id workspace_id content_id title description body body_markdown author_id state created_at
updated_at
has_unpublished_changes draft_updated_at url parent_id parent_ids parent_type audience_ids ai_chatbot_availability
ai_copilot_availability ai_sales_agent_availability created_by_id updated_by_id exclude_from_article_suggestions
help_center_audience scheduled_publish_at scheduled_unpublish_at default_locale translated_content tags
folder_id""".split()
ARTICLE = [*ARTICLE_ITEM, "statistics", "available_locales", "parent_collection"]
# what has to be a value of one of these types, or null. Everything not named here is checked by its own test.
WHOLE = """created_at updated_at waiting_since snoozed_until admin_assignee_id team_assignee_id notified_at total_count
user_count last_replied_at last_contacted_at author_id parent_id created_by_id updated_by_id count_reopens handling_time
count_conversation_parts time_to_admin_reply time_to_first_close time_to_last_close first_contact_reply_at
first_admin_reply_at first_close_at last_contact_reply_at last_admin_reply_at last_close_at""".split()
TRUTHS = """open read redacted ai_agent_participated sales_agent_participated has_more has_hard_bounced
marked_email_as_spam unsubscribed_from_emails has_unpublished_changes ai_chatbot_availability ai_copilot_availability
ai_sales_agent_availability exclude_from_article_suggestions away_mode_enabled has_inbox_seat""".split()
TEXTS = """type title state priority body name email subject part_type delivered_as external_id company_id role
workspace_id app_id content_id last_closed_by_id sla_name sla_status ticket_type job_title description
body_markdown""".split()


@pytest.fixture(scope="module")
def store():
    app = create_app(make_env())
    with TestClient(app):
        yield app.state.ctx.store


@pytest.fixture
def mine(store):
    """A store of my own to write on: the records of another test never change."""
    return SimpleNamespace(data=copy.deepcopy(store.data))


# ------------------------------------------------------------------ plain Python for the expected values
def secs(text):
    if text is None:
        return None
    moment = datetime.fromisoformat(text if "T" in text else text + "T00:00")
    return int(moment.replace(tzinfo=timezone.utc).timestamp())


def num(key):
    return int(key.split("-")[-1])


def conv_id(key):
    letters, number = key.split("-")
    return f"{DIGIT[letters]}{int(number):06d}"


def cnt_id(key):
    return "636f6e74" + str(num(key)).zfill(16)


def cus_id(key):
    return "636f6d70" + str(num(key)).zfill(16)


def p(text):
    assert "\n" not in text  # no text of the seed that is said by someone has more than one paragraph
    return f"<p>{html.escape(text, quote=False)}</p>"


def user(data, key):
    return {"type": "user", "id": cnt_id(key), "name": data["su_contacts"][key]["name"],
            "email": data["su_contacts"][key]["email"]}


def teammate(data, key):
    return {"type": "admin", "id": str(num(key)), "name": data["rg_employees"][key]["name"], "email": None}


def team_id(data, name):
    return next((5000000 + num(t["id"]) for t in data["su_teams"].values() if t["name"] == name), 0)


def every(store, **more):
    for record_set in SETS:
        for key, record in store.data[record_set].items():
            yield record_set, record, ws.conversation(store, TODAY, key, **more)


def parts(store, key):
    return ws.conversation(store, TODAY, key)["conversation_parts"]["conversation_parts"]


def walk(value, name=None):
    yield name, value
    if isinstance(value, dict):
        for inner, one in value.items():
            yield from walk(one, inner)
    elif isinstance(value, list):
        for one in value:
            yield from walk(one)


def check_types(record):
    json.dumps(record)
    attributes = [found for name, found in walk(record) if name == "custom_attributes"]
    skip = {id(one) for found in attributes for _, one in walk(found) if isinstance(one, dict)}

    def look(value):
        if isinstance(value, list):
            for one in value:
                look(one)
        elif isinstance(value, dict) and id(value) not in skip:
            for name, one in value.items():
                if one is None:
                    continue
                if name in WHOLE:
                    assert type(one) is int, (name, one)
                elif name in TRUTHS:
                    assert type(one) is bool, (name, one)
                elif name in TEXTS:
                    assert type(one) is str, (name, one)
                look(one)
    look(record)


# ------------------------------------------------------------------ counts, layouts, order
def test_every_record_of_every_kind_is_given_and_the_counts_are_the_company_s(store):
    data = store.data
    assert ws.RECORD_SETS == SETS
    given = ws.conversations(store, TODAY)
    assert Counter(row["id"][0] for row in given) == {"1": 44, "2": 27, "3": 13, "4": 22, "5": 6}
    assert {row["id"] for row in given} == {conv_id(key) for name in SETS for key in data[name]} and len(given) == 112
    contacts = [ws.contact(store, TODAY, key) for key in data["su_contacts"]]
    companies = [ws.company(store, TODAY, key) for key in data["rg_customers"]]
    articles = [ws.article(store, record) for record in data["su_articles"].values()]
    for rows, count in ((contacts, 31), (companies, 25), (articles, 40), (ws.admins(store), 19), (ws.teams(store), 5)):
        assert len({row["id"] for row in rows}) == len(rows) == count


def test_every_conversation_has_the_vendor_s_layout_in_the_vendor_s_order(store):
    for record_set, record, given in every(store):
        assert list(given) == CONVERSATION, record["id"]
        assert list(given["source"]) == SOURCE and list(given["statistics"]) == STATISTICS
        assert list(given["source"]["author"]) == ["type", "id", "name", "email"]
        assert list(given["company"] or ["type", "id", "name", "company_id"]) == ["type", "id", "name", "company_id"]
        assert list(given["linked_objects"]) == ["type", "total_count", "has_more", "data"]
        for row in given["linked_objects"]["data"]:
            assert list(row) == ["type", "id", "category"]
        for row in given["contacts"]["contacts"]:
            assert list(row) == ["type", "id", "external_id", "email"]
        for row in given["source"]["attachments"]:
            assert list(row) == ATTACHMENT
        assert list(given["conversation_parts"]) == ["type", "conversation_parts", "total_count", "pages"]
        for row in given["conversation_parts"]["conversation_parts"]:
            assert list(row) == PART and list(row["author"]) == ["type", "id", "name", "email"]
        assert (given["ticket"] is not None) == (record_set == "su_tickets") == (given["sla_applied"] is not None)
        if given["ticket"]:
            assert list(given["ticket"]) == TICKET and list(given["sla_applied"]) == ["type", "sla_name", "sla_status"]
            assert type(given["ticket"]["id"]) is int
        assert type(given["id"]) is str
        check_types({**given, "ticket": None})


def test_what_is_the_same_on_every_conversation(store):
    data = store.data
    for _, record, given in every(store):
        assert given["type"] == "conversation" and given["read"] is True
        assert given["tags"] == {"type": "tag.list", "tags": []} and given["conversation_rating"] is None
        assert given["ai_agent_participated"] is given["sales_agent_participated"] is False
        assert given["ai_agent"] is given["sales_agent"] is None
        assert given["external_references"] == given["monitor_evaluations"] == given["scorecards"] == []
        assert given["custom_attributes"]["company_key"] == record["id"]
        customer = record["customer_id"]
        assert given["company"] == (None if customer is None else {
            "type": "company", "id": cus_id(customer), "company_id": customer,
            "name": data["rg_customers"][customer]["name"]})
        topic = record.get("topic_id")
        rows = [{"type": "topic", "id": num(topic), "name": data["su_topics"][topic]["title"]}] if topic else []
        assert given["topics"] == {"type": "topic.list", "topics": rows, "total_count": len(rows)}
        source = given["source"]
        assert source["delivered_as"] == "customer_initiated" and source["redacted"] is False
        assert source["id"] is source["url"] is source["user_ip"] is source["reply_to"] is None
        assert given["channel"]["initial"] == given["channel"]["current"] == record.get("channel", "email")
        for part in given["conversation_parts"]["conversation_parts"]:
            assert part["type"] == "conversation_part" and part["attachments"] == [] and part["redacted"] is False
            assert part["created_at"] == part["updated_at"] == part["notified_at"]
            assert part["external_id"] is part["assigned_to"] is None  # nothing in the seed is an assignment
    assert ws.conversation(store, TODAY, "EML-4206")["company"] is None


def test_a_list_has_no_parts_and_a_fixed_order(store):
    given = ws.conversations(store, TODAY)
    assert all(list(row) == [name for name in CONVERSATION if name != "conversation_parts"] for row in given)
    places = [(row["updated_at"], int(row["id"])) for row in given]
    assert places == sorted(places, reverse=True) and given == ws.conversations(store, "2026-11-30")
    whole = {row["id"]: row for _, _, row in every(store)}
    for row in given:
        assert row == {name: value for name, value in whole[row["id"]].items() if name != "conversation_parts"}


def test_a_key_that_names_no_record_gives_none(store):
    for key in ("TKT-9999", "KB-1", "1004101", "", None, "CNT-2601"):
        assert ws.conversation(store, TODAY, key) is None
    assert ws.contact(store, TODAY, "CNT-9999") is ws.company(store, TODAY, "CUS-999") is None
    assert ws.admin(store, "EMP-3032") is ws.admin(store, "EMP-9999") is ws.team_named(store, "Nobody") is None
    assert ws.team_named(store, None) is None and ws.team_named(store, "Complaints")["id"] == "TEAM-5"


# ------------------------------------------------------------------ tickets
def test_every_ticket_agrees_with_the_company_s_record(store):
    data = store.data
    priority = {"low": "low", "normal": "medium", "high": "high", "urgent": "urgent"}
    category = {"new": "submitted", "open": "in_progress", "waiting on us": "in_progress",
                "pending customer": "waiting_on_customer", "resolved": "resolved", "closed": "resolved"}
    source_type = {"phone": "phone_call", "email": "email", "chat": "conversation", "web form": "conversation"}
    for key, t in data["su_tickets"].items():
        given = ws.conversation(store, TODAY, key)
        closed = t["state"] == "closed"
        assert (given["state"], given["open"]) == (("closed", False) if closed else ("open", True))
        assert given["id"] == conv_id(key) and given["title"] == t["subject"] and given["snoozed_until"] is None
        assert given["priority"] == priority[t["priority"]]
        assert given["admin_assignee_id"] == (num(t["owner_id"]) if t["owner_id"] else 0)
        assert given["team_assignee_id"] == team_id(data, t["team"])
        assert ws.holder(store, "su_tickets", t) == (t["owner_id"], t["team"])
        assert given["created_at"] == secs(t["opened_at"])
        past = [t["opened_at"], t["first_response_at"], t["resolved_at"], t["closed_at"],
                *(x["at"] for x in t["history"] + t["messages"]),
                *(x[f] for x in t["promised_updates"] for f in ("recorded_at", "given_at"))]
        assert given["updated_at"] == max(secs(x) for x in past if x)
        assert given["updated_at"] < secs("2026-12-01")
        asked = max(secs(x) for x in (t["opened_at"], *(m["at"] for m in t["messages"] if m["direction"] == "in")))
        answers = [secs(x) for x in (t["first_response_at"], *(m["at"] for m in t["messages"] if m["direction"] == "out"))
                   if x]
        assert given["waiting_since"] == (asked if all(answer < asked for answer in answers) else None)
        # the ticket details
        details = given["ticket"]
        assert details["state"] == category[t["state"]] and details["id"] == int(conv_id(key))
        assert details["ticket_custom_state_admin_label"] == details["ticket_custom_state_user_label"] == t["state"]
        assert details["ticket_type"] == t["category"] and details["ticket_type"] in {
            c["category"] for c in data["su_categories"].values()}
        fields = ("order_id", "invoice_number", "site_address", "job_number", "asset_tag")
        assert details["custom_attributes"] == {f: {"value": t[f], "type": "string"} for f in (*fields, "impact")}
        # the source
        source = given["source"]
        assert (source["type"], source["subject"], source["body"]) == (
            source_type[t["channel"]], t["subject"], p(t["description"]))
        assert source["author"] == (user(data, t["contact_id"]) if t["contact_id"] else
                                    {"type": "user", "id": None, "name": t["reporter"], "email": None})
        assert [a["name"] for a in source["attachments"]] == t["attachments"] and source["recipients"] is None
        assert given["first_contact_reply"] == {"created_at": secs(t["opened_at"]), "type": source["type"], "url": None}
        # the company's own facts
        attributes = {"company_key": key, "company_state": t["state"], "category": t["category"], "impact": t["impact"],
                      "opened_by": t["opened_by"], **{f: t[f] for f in fields if t[f]},
                      **({"resolved_at": secs(t["resolved_at"])} if t["resolved_at"] else {})}
        found = dict(given["custom_attributes"])
        assert ("promised_updates" in found) == bool(t["promised_updates"])
        for promise in t["promised_updates"]:
            assert f"due {promise['due_at']}: {promise['what']}" in found["promised_updates"]
        found.pop("promised_updates", None)
        assert found == attributes


def test_the_first_response_is_measured_as_the_company_measures_it(store):
    hours = {"urgent": 2, "high": 8, "normal": 24, "low": 72}
    seen = Counter()
    for key, t in store.data["su_tickets"].items():
        due = secs(t["opened_at"]) + hours[t["priority"]] * 3600
        if t["first_response_at"]:
            status = "hit" if secs(t["first_response_at"]) <= due else "missed"
        else:  # SV-3: a time on the company's date has not passed
            status = "missed" if due < secs("2026-11-30") else "active"
        assert ws.conversation(store, TODAY, key)["sla_applied"] == {
            "type": "conversation_sla_summary", "sla_name": f"First response, {t['priority']}", "sla_status": status}
        seen[status] += 1
    assert seen["hit"] and seen["missed"] and seen["active"] == 6


def test_a_key_account_s_ticket_already_holds_the_raised_priority(store):
    """The reason why the priority is not raised a second time for the service level."""
    data, up = store.data, {"low": "normal", "normal": "high", "high": "urgent", "urgent": "urgent"}
    by_impact = data["su_settings"]["SET-1"]["impacts"]
    held = [t for t in data["su_tickets"].values()
            if data["su_service_profiles"][f"SVP-{t['customer_id']}"]["tier"] == "key account"]
    assert held and all(t["priority"] == up[by_impact[t["impact"]]] for t in held)


def test_who_waits_agrees_with_the_replies_of_the_same_answer(store):
    """A ticket nobody answered waits since it was opened. One whose first response is recorded after the customer's
    last message does not wait, though the company kept no message of that response."""
    tickets = store.data["su_tickets"]
    given = {key: ws.conversation(store, TODAY, key) for key in tickets}
    for key in ("TKT-4101", "TKT-4102", "TKT-4103", "TKT-4104", "TKT-4105", "TKT-4106", "TKT-4143"):
        assert not tickets[key]["messages"] and not tickets[key]["first_response_at"]
        assert given[key]["waiting_since"] == given[key]["created_at"] == secs(tickets[key]["opened_at"])
    for key in ("TKT-4162", "TKT-4164", "TKT-4166"):
        t = tickets[key]
        assert [m["direction"] for m in t["messages"]] == ["in"] and t["first_response_at"] > t["messages"][0]["at"]
        assert given[key]["waiting_since"] is None
        assert given[key]["statistics"]["last_admin_reply_at"] == secs(t["first_response_at"])
    waiting = 0
    for key, one in given.items():  # the first and the last reply of a side: both there or both null, and in order
        held = one["statistics"]
        for side in ("contact", "admin"):
            first, last = held[f"first_{side}_reply_at"], held[f"last_{side}_reply_at"]
            assert (first is None) == (last is None) and (first is None or first <= last), key
        asked, answered = held["last_contact_reply_at"], held["last_admin_reply_at"]
        assert one["waiting_since"] == (asked if answered is None or answered < asked else None), key
        waiting += one["waiting_since"] is not None
    assert 0 < waiting < len(given)
    assert {key for key, t in tickets.items() if t["resolved_at"]} == {
        key for key, one in given.items() if "resolved_at" in one["custom_attributes"]} != set()
    assert given["TKT-4131"]["custom_attributes"]["resolved_at"] == secs("2026-11-15T16:00")


def test_the_statistics_of_a_ticket_hold_only_what_the_record_holds(store):
    for key, t in store.data["su_tickets"].items():
        opened, first, closed = (secs(t[f]) for f in ("opened_at", "first_response_at", "closed_at"))
        by = {d: [secs(m["at"]) for m in t["messages"] if m["direction"] == d] for d in ("in", "out")}
        expected = dict.fromkeys(STATISTICS) | {
            "type": "conversation_statistics", "first_contact_reply_at": opened, "first_admin_reply_at": first,
            "time_to_admin_reply": first and first - opened, "first_close_at": closed, "last_close_at": closed,
            "time_to_first_close": closed and closed - opened, "time_to_last_close": closed and closed - opened,
            "last_contact_reply_at": max([opened, *by["in"]]),
            "last_admin_reply_at": max([*by["out"], *([first] if first else [])], default=None),
            "count_reopens": sum(h["what"] == "reopened" for h in t["history"]),
            "count_conversation_parts": len(t["messages"]) + len(t["history"]) - 1}
        assert ws.conversation(store, TODAY, key)["statistics"] == expected, key
    assert ws.conversation(store, TODAY, "TKT-4157")["statistics"]["count_reopens"] == 2


def test_the_parts_of_every_ticket_are_its_messages_and_its_history(store):
    data, updated = store.data, "conversation_attribute_updated_by_admin"
    word = {"low": "low", "normal": "medium", "high": "high", "urgent": "urgent"}
    for key, t in data["su_tickets"].items():
        rows = [(secs(m["at"]), "comment", p(m["text"]),
                 user(data, m["from"]) if m["direction"] == "in" else teammate(data, m["from"]), None)
                for m in t["messages"]]
        for h in t["history"][1:]:
            kind, detail = {
                "reopened": ("open", None),
                "resolved": (updated, ("ticket_state", "resolved")),
                "acknowledged": (updated, ("first_response", "recorded")),
                "state changed": (updated, ("company_state", h.get("to"))),
                "priority set": (updated, ("priority", word.get(h.get("to")))),
                "priority changed": (updated, ("priority", word.get(h.get("to"))))}[h["what"]]
            detail = detail and {"attribute": {"name": detail[0]}, "value": {"name": detail[1]}}
            by = user(data, h["by"]) if h["by"].startswith("CNT") else teammate(data, h["by"])
            rows.append((secs(h["at"]), kind, None, by, detail))
        rows.sort(key=lambda row: row[0])
        given = ws.conversation(store, TODAY, key)["conversation_parts"]
        assert given["type"] == "conversation_part.list" and given["total_count"] == len(rows)
        assert [(x["created_at"], x["part_type"], x["body"], x["author"], x["event_details"])
                for x in given["conversation_parts"]] == rows, key
        assert [x["id"] for x in given["conversation_parts"]] == [
            f"{conv_id(key)}{n:03d}" for n in range(1, len(rows) + 1)]
    assert [x["part_type"] for x in parts(store, "TKT-4157")] == [updated, "open", updated, "open"]


def test_a_message_comes_before_a_history_entry_of_the_same_time(store):
    ticket = store.data["su_tickets"]["TKT-4161"]
    assert ticket["messages"][1]["at"] == ticket["history"][1]["at"]
    assert [x["part_type"] for x in parts(store, "TKT-4161")][-2:] == [
        "comment", "conversation_attribute_updated_by_admin"]


def test_the_people_on_a_ticket(store):
    data = store.data
    for key, t in data["su_tickets"].items():
        given = ws.conversation(store, TODAY, key)
        names = [t["contact_id"], *(m["from"] for m in t["messages"]), *(h["by"] for h in t["history"]), t["owner_id"],
                 t["opened_by"], *(u["recorded_by"] for u in t["promised_updates"])]
        people = {n for n in names if n and n.startswith("CNT")}
        rows = given["contacts"]["contacts"]
        assert given["contacts"]["type"] == "contact.list" and {r["external_id"] for r in rows} == people
        assert not rows or rows[0]["external_id"] == t["contact_id"]
        assert all(r == {"type": "contact", "id": cnt_id(r["external_id"]), "external_id": r["external_id"],
                         "email": data["su_contacts"][r["external_id"]]["email"]} for r in rows)
        assert len(rows) == len(people)
        staff = sorted({num(n) for n in names if n and n.startswith("EMP")})
        assert given["teammates"] == {"type": "admin.list", "admins": [{"type": "admin", "id": str(n)} for n in staff]}
    assert len(ws.conversation(store, TODAY, "TKT-4123")["contacts"]["contacts"]) == 2


def test_linked_objects_tie_both_ways(store):
    data = store.data
    ties = {(k, r["ticket_id"]) for name in ("su_calls", "su_chats") for k, r in data[name].items() if r["ticket_id"]}
    ties |= {("EML-4202", "TKT-4131"), ("EML-4204", "TKT-4114")}
    assert {k for k, r in data["su_emails"].items() if "[TKT-" in r["subject"]} == {"EML-4202", "EML-4204"}
    for record_set, record, given in every(store):
        key = record["id"]
        if record_set == "su_tickets":
            rows = [("conversation", conv_id(a), None) for a, b in ties if b == key]
        else:
            rows = [("ticket", conv_id(b), "Customer") for a, b in ties if a == key]
        found = given["linked_objects"]
        assert [(x["type"], x["id"], x["category"]) for x in found["data"]] == sorted(
            rows, key=lambda x: int(x[1])), key
        assert (found["type"], found["total_count"], found["has_more"]) == ("list", len(rows), False)


def test_attachments_have_a_type_from_their_ending_and_nothing_made_up(store, mine):
    kinds = {"pdf": "application/pdf", "zip": "application/zip", "jpg": "image/jpeg"}
    seen = 0
    for _, record, given in every(store):
        names = record.get("attachments") or []
        assert given["source"]["attachments"] == [
            {"type": "upload", "name": n, "url": None, "content_type": kinds[n.split(".")[-1]], "filesize": None,
             "width": None, "height": None} for n in names]
        seen += len(names)
    assert seen == 5
    mine.data["su_emails"]["EML-4201"]["attachments"] = ["A.PNG", "notes", "x.unknown"]
    rows = ws.conversation(mine, TODAY, "EML-4201")["source"]["attachments"]
    assert [row["content_type"] for row in rows] == ["image/png", None, None]


# ------------------------------------------------------------------ emails
def mask(text):
    return re.sub(r"\b\d(?:[ -]?\d){12,18}\b",
                  lambda m: f"[card number ending {re.sub('[^0-9]', '', m[0])[-4:]}]", text)


def test_every_email(store):
    data = store.data
    contacts = {c["email"].lower(): c["id"] for c in data["su_contacts"].values()}
    for key, e in data["su_emails"].items():
        given, sender = ws.conversation(store, TODAY, key), contacts.get(e["from"].lower())
        assert given["title"] == given["source"]["subject"] == mask(e["subject"])
        assert given["source"]["body"] == p(mask(e["body"])) and given["source"]["type"] == "email"
        assert given["source"]["author"] == (user(data, sender) if sender else
                                             {"type": "user", "id": None, "name": None, "email": e["from"]})
        assert given["source"]["recipients"] == [{"type": "to", "email": e["to"], "drop_reason": None}]
        assert given["created_at"] == given["updated_at"] == secs(e["received_at"])
        assert (given["state"], given["open"], given["priority"]) == ("open", True, "none")
        assert given["admin_assignee_id"] == 0
        box = e["to"].split("@")[0]
        team = next(t["name"] for t in data["su_teams"].values() if t["mailbox_of_its_own"] == box)
        assert given["team_assignee_id"] == team_id(data, team) > 0
        assert ws.holder(store, "su_emails", e) == (None, team)
        assert [c["external_id"] for c in given["contacts"]["contacts"]] == ([sender] if sender else [])
        assert given["custom_attributes"] == {"company_key": key, "mailbox": e["to"]}
        assert given["conversation_parts"]["conversation_parts"] == [] == given["teammates"]["admins"]
        assert given["statistics"]["first_admin_reply_at"] is given["statistics"]["first_close_at"] is None
        assert given["waiting_since"] is None


def test_the_text_of_an_email_is_masked_wherever_it_is_given(store, mine):
    assert "5500 0000 0000 0004" in store.data["su_emails"]["EML-4203"]["body"]  # the seed holds one
    email = mine.data["su_emails"]["EML-4201"]
    email["subject"], email["body"] = "Card 4111-1111-1111-1111", "Pay with 4111 1111 1111 1111 & call me."
    for key, source in (("EML-4203", store), ("EML-4201", mine)):
        for given in (ws.conversation(source, TODAY, key),
                      next(r for r in ws.conversations(source, TODAY) if r["id"] == conv_id(key))):
            assert not re.search(r"\b\d(?:[ -]?\d){12,}\b", json.dumps([given["title"], given["source"]]))
    given = ws.conversation(mine, TODAY, "EML-4201")
    assert given["title"] == "Card [card number ending 1111]" == given["source"]["subject"]
    assert given["source"]["body"] == "<p>Pay with [card number ending 1111] &amp; call me.</p>"


# ------------------------------------------------------------------ calls, chats and service conversations
def spoken(data, record_set, r):
    """(start, end, the contact, the adviser or None) of a call, a chat or a service conversation, by the record."""
    if record_set == "su_service_conversations":
        named = [c["id"] for c in data["su_contacts"].values()
                 if c["name"] == r["contact_name"] and r["customer_id"] in c["customer_ids"]]
        assert len(named) == 1
        return secs(r["started_at"]), secs(r["started_at"]) + r["length_seconds"], named[0], None
    return secs(r["started_at"]), secs(r["ended_at"]), r["contact_id"], r["adviser_id"]


def test_every_call_chat_and_service_conversation(store):
    data = store.data
    for record_set in SPOKEN:
        for key, r in data[record_set].items():
            given = ws.conversation(store, TODAY, key)
            start, end, contact, adviser = spoken(data, record_set, r)
            first = next(i for i, x in enumerate(r["lines"]) if x["speaker"] in ("caller", "customer"))
            assert given["title"] is given["source"]["subject"] is None
            assert given["source"]["type"] == ("phone_call" if r["channel"] == "call" else "conversation")
            assert given["source"]["body"] == p(r["lines"][first]["text"])
            assert given["source"]["author"] == user(data, contact)
            assert [c["external_id"] for c in given["contacts"]["contacts"]] == [contact]
            assert (given["created_at"], given["updated_at"]) == (start, end)
            assert (given["state"], given["open"], given["priority"]) == ("closed", False, "none")
            assert given["admin_assignee_id"] == (num(adviser) if adviser else 0)
            team = next((t["name"] for t in data["su_teams"].values() if adviser in t["advisers"]), None)
            assert given["team_assignee_id"] == team_id(data, team) and bool(team) == bool(adviser)
            assert ws.holder(store, record_set, r) == (adviser, team)
            assert given["teammates"]["admins"] == ([{"type": "admin", "id": str(num(adviser))}] if adviser else [])
            # the parts: every line but the first the customer speaks
            author = {"adviser": teammate(data, adviser) if adviser else
                      {"type": "admin", "id": None, "name": "adviser", "email": None},
                      "caller": user(data, contact), "customer": user(data, contact),
                      "third party": {"type": "user", "id": None, "name": "third party", "email": None}}
            rows = [(start + x["at_second"], p(x["text"]), author[x["speaker"]])
                    for i, x in enumerate(r["lines"]) if i != first]
            found = given["conversation_parts"]["conversation_parts"]
            assert [(x["created_at"], x["body"], x["author"]) for x in found] == rows, key
            assert {x["part_type"] for x in found} <= {"comment"}
            # the statistics
            own = [start + x["at_second"] for x in r["lines"] if x["speaker"] in ("caller", "customer")]
            theirs = [start + x["at_second"] for x in r["lines"] if x["speaker"] == "adviser"]
            assert given["statistics"] == dict.fromkeys(STATISTICS) | {
                "type": "conversation_statistics", "first_close_at": end, "last_close_at": end,
                "time_to_first_close": end - start, "time_to_last_close": end - start, "handling_time": end - start,
                "first_admin_reply_at": theirs[0], "time_to_admin_reply": theirs[0] - start,
                "first_contact_reply_at": own[0], "last_contact_reply_at": own[-1], "last_admin_reply_at": theirs[-1],
                "count_reopens": 0, "count_conversation_parts": len(rows)}


def test_the_company_s_own_facts_on_a_call_a_chat_and_a_service_conversation(store):
    for record_set in SPOKEN:
        for key, r in store.data[record_set].items():
            found = ws.conversation(store, TODAY, key)["custom_attributes"]
            if record_set == "su_service_conversations":
                assert found == {"company_key": key, "recording_gap": "120 s from 90 s" if key == "CNV-4906" else None}
                continue
            events = "; ".join(f"{e['kind']} at {e['at_second']} s" for e in r["events"]) or None
            sent = ",".join(str(num(k)) for k in r["articles_sent"]) or None
            more = {"promised_callback_on": r["promised_callback_on"]} if "promised_callback_on" in r else {}
            assert found == {"company_key": key, "wrap_up": r["wrap_up"], "asked_not_to_keep": r["asked_not_to_keep"],
                             "articles_sent": sent, "events": events, **more}
    assert ws.conversation(store, TODAY, "CALL-4301")["custom_attributes"]["events"] == (
        "identity checked at 45 s; account detail given at 90 s")


def test_a_name_that_no_one_contact_has_stays_a_name(mine):
    record = mine.data["su_service_conversations"]["CNV-4901"]
    record["contact_name"] = "Somebody Else"
    given = ws.conversation(mine, TODAY, "CNV-4901")
    assert given["source"]["author"] == {"type": "user", "id": None, "name": "Somebody Else", "email": None}
    assert given["contacts"]["contacts"] == []
    record["contact_name"] = "Esme Varley"
    mine.data["su_contacts"]["CNT-2699"] = mine.data["su_contacts"]["CNT-2628"] | {"id": "CNT-2699"}
    # two have the name: neither is chosen
    assert ws.conversation(mine, TODAY, "CNV-4901")["contacts"]["contacts"] == []


# ------------------------------------------------------------------ the keys a door writes on a conversation
@pytest.mark.parametrize("record_set, key", [("su_tickets", "TKT-4114"), *OTHERS.items()])
def test_the_state_and_the_snooze_a_door_writes(mine, record_set, key):
    record = mine.data[record_set][key]

    def now(**keys):
        record.update(keys)
        given = ws.conversation(mine, TODAY, key)
        assert ws.state_of(record_set, record, TODAY) == ws.state_of(record_set, record, "2026-11-30") == given["state"]
        return given["state"], given["open"], given["snoozed_until"]

    before = "closed" if record_set in SPOKEN else "open"
    assert ws.state_of(record_set, record, TODAY) == before
    assert now(state="open") == ("open", True, None) and now(state="closed") == ("closed", False, None)
    latest = ws.latest_moment(record_set, record)
    assert now(state="open", snoozed_until="2026-12-02T09:00") == ("snoozed", True, secs("2026-12-02T09:00"))
    assert ws.latest_moment(record_set, record) == latest  # a time still to come is not something that happened
    assert now(snoozed_until="2026-11-30T00:00")[0] == "snoozed"  # SV-3: on the company's date it has not passed
    assert now(snoozed_until="2026-11-29T23:59") == ("open", True, None)
    assert now(state="closed", snoozed_until="2026-12-02T09:00") == ("closed", False, None)
    assert now(state="open", snoozed_until=None) == ("open", True, None)


@pytest.mark.parametrize("record_set, key", [("su_tickets", "TKT-4114"), *OTHERS.items()])
def test_the_holder_a_door_writes(mine, record_set, key):
    record = mine.data[record_set][key]
    before = ws.holder(mine, record_set, record)
    record["owner_id"] = "EMP-3391"
    given = ws.conversation(mine, TODAY, key)
    assert given["admin_assignee_id"] == 3391 and {"type": "admin", "id": "3391"} in given["teammates"]["admins"]
    # the team is as before: that key is not there
    assert ws.holder(mine, record_set, record) == ("EMP-3391", before[1])
    record["team"] = "Complaints"
    assert ws.conversation(mine, TODAY, key)["team_assignee_id"] == 5000005
    record["owner_id"] = record["team"] = None  # the key is there: nobody has it, whatever the record says elsewhere
    given = ws.conversation(mine, TODAY, key)
    assert (given["admin_assignee_id"], given["team_assignee_id"]) == (0, 0)
    assert ws.holder(mine, record_set, record) == (None, None)


ASSIGNED = {"what": "assigned", "owner_from": "EMP-3384", "team_from": "Orders and deliveries", "owner_to": None,
            "team_to": None}
WRITTEN = [
    ({"what": "note", "text": "Call <her> back.\n\nToday."}, "note", "<p>Call &lt;her&gt; back.</p><p>Today.</p>",
     None),
    ({"what": "note", "text": "Seen.", "unsnoozed": True}, "note_and_unsnooze", "<p>Seen.</p>", None),
    ({**ASSIGNED, "owner_to": "EMP-3391", "team_to": "Orders and deliveries"}, "assignment", None,
     {"type": "admin", "id": "3391"}),
    ({**ASSIGNED, "team_to": "Complaints"}, "assignment", None, {"type": "team", "id": "5000005"}),
    (ASSIGNED, "assignment", None, None),
    ({**ASSIGNED, "team_to": "Complaints", "from": "closed"}, "assign_and_reopen", None,
     {"type": "team", "id": "5000005"}),
    ({"what": "state changed", "from": "open", "to": "closed"}, "close", None, None),
    ({"what": "state changed", "from": "closed", "to": "open"}, "open", None, None),
    ({"what": "unsnoozed"}, "open", None, None),
    ({"what": "snoozed", "until": "2026-12-02T09:00"}, "snoozed", None, None)]


@pytest.mark.parametrize("record_set, key", [("su_tickets", "TKT-4161"), *OTHERS.items()])
def test_the_history_a_door_writes_comes_last_and_moves_no_part(mine, record_set, key):
    record, before = mine.data[record_set][key], parts(mine, key)
    history = record.setdefault("history", [])
    for n, (entry, part_type, body, assigned_to) in enumerate(WRITTEN):
        at = f"2026-11-30T23:{n:02d}"
        history.append({"at": at, "by": "EMP-3385", **entry})
        now = parts(mine, key)
        assert now[:-1] == before, "a part that was given has moved"
        assert now[-1] == dict.fromkeys(PART) | {
            "type": "conversation_part", "id": f"{conv_id(key)}{len(before) + 1:03d}", "part_type": part_type,
            "body": body,
            "created_at": secs(at), "updated_at": secs(at), "notified_at": secs(at), "assigned_to": assigned_to,
            "author": teammate(mine.data, "EMP-3385"), "attachments": [], "redacted": False, "tags": []}
        given = ws.conversation(mine, TODAY, key)
        assert given["updated_at"] == secs(at) and ws.latest_moment(record_set, record) == at
        assert {"type": "admin", "id": "3385"} in given["teammates"]["admins"]
        before = now
    numbers = ws.conversation(mine, TODAY, key)["statistics"]
    assert numbers["count_reopens"] == 2 and numbers["count_conversation_parts"] == len(before)
    closed = secs("2026-11-30T23:06")
    assert (numbers["last_close_at"], numbers["last_closed_by_id"]) == (closed, "3385")
    ended = secs(record["ended_at"]) if "ended_at" in record else None
    if record_set == "su_service_conversations":
        ended = secs(record["started_at"]) + record["length_seconds"]
    assert numbers["first_close_at"] == (ended or closed)


def test_who_wrote_an_entry_and_a_word_that_is_not_known(mine):
    history = mine.data["su_tickets"]["TKT-4114"]["history"]
    history += [{"at": "2026-11-30T10:00", "by": "web form", "what": "reopened"},
                {"at": "2026-11-30T10:01", "by": "CNT-2608", "what": "reopened"},
                {"at": "2026-11-30T10:02", "by": "EMP-3384", "what": "looked at"}]
    form, person, word = parts(mine, "TKT-4114")[-3:]
    assert form["author"] == {"type": "bot", "id": None, "name": "web form", "email": None}
    assert person["author"] == user(mine.data, "CNT-2608")
    assert word["part_type"] == "conversation_attribute_updated_by_admin"
    assert word["event_details"] == {"attribute": {"name": "history"}, "value": {"name": "looked at"}}


def test_the_seed_has_no_word_in_a_history_that_the_door_does_not_know(store):
    words = {h["what"] for t in store.data["su_tickets"].values() for h in t["history"]}
    assert words == {"opened", "acknowledged", "resolved", "reopened", "state changed", "priority set",
                     "priority changed"}


def test_the_latest_moment_is_never_a_time_to_come(store, mine):
    promised = store.data["su_tickets"]["TKT-4118"]
    assert promised["promised_updates"][0]["due_at"] > "2026-12-01"
    assert ws.latest_moment("su_tickets", promised) == "2026-11-30T09:09"
    assert ws.latest_moment("su_calls", store.data["su_calls"]["CALL-4301"]) == "2026-11-30T09:08:20"
    assert ws.latest_moment("su_service_conversations",
                            store.data["su_service_conversations"]["CNV-4901"]) == "2026-11-27T09:14:10"
    ticket = mine.data["su_tickets"]["TKT-4131"]
    assert ws.latest_moment("su_tickets", ticket) == ticket["closed_at"]
    empty = {"received_at": None}
    assert ws.latest_moment("su_emails", empty) is None


# ------------------------------------------------------------------ contacts and companies
def test_every_contact(store):
    data = store.data
    wrote, answered = {}, {}
    for t in data["su_tickets"].values():
        for m in t["messages"]:
            where, who = (wrote, m["from"]) if m["direction"] == "in" else (answered, t["contact_id"])
            where.setdefault(who, []).append(secs(m["at"]))
        if t["first_response_at"] and t["contact_id"]:
            answered.setdefault(t["contact_id"], []).append(secs(t["first_response_at"]))
    for e in data["su_emails"].values():
        for c in data["su_contacts"].values():
            if c["email"] == e["from"]:
                wrote.setdefault(c["id"], []).append(secs(e["received_at"]))
    for record_set in SPOKEN:
        for r in data[record_set].values():
            start, _, who, _ = spoken(data, record_set, r)
            for x in r["lines"]:
                if x["speaker"] != "third party":
                    where = answered if x["speaker"] == "adviser" else wrote
                    where.setdefault(who, []).append(start + x["at_second"])
    profiles = list(data["su_service_profiles"].values())
    for key, c in data["su_contacts"].items():
        given = ws.contact(store, TODAY, key)
        assert list(given) == CONTACT
        check_types(given)
        assert (given["type"], given["id"], given["external_id"]) == ("contact", cnt_id(key), key)
        assert given["role"] == "user"
        assert (given["name"], given["email"]) == (c["name"], c["email"])
        assert given["email_domain"] == c["email"].split("@")[1]
        assert given["workspace_id"] == "tarnwell-simulated"
        assert given["custom_attributes"] == {
            "company_key": key, "role_at_customer": c["role"], "phone_ending": c["phone_ending"],
            "authorised_contact": key in [x for q in profiles for x in q["authorised_contacts"]],
            "preferred_contact": key in [q["preferred_contact_id"] for q in profiles]}
        assert given["companies"] == {"data": [{"id": cus_id(k), "type": "company", "url": None}
                                               for k in c["customer_ids"]],
                                      "url": None, "total_count": len(c["customer_ids"]), "has_more": False}
        assert given["last_replied_at"] == max(wrote.get(key, []), default=None)
        assert given["last_contacted_at"] == max(answered.get(key, []), default=None)
        assert given["tags"] == given["notes"] == {"data": [], "url": None, "total_count": 0, "has_more": False}
        assert given["social_profiles"] == {"data": []} and set(given["location"].values()) == {"location", None}
        assert not (given["unsubscribed_from_emails"] or given["has_hard_bounced"] or given["marked_email_as_spam"])
        filled = {name for name, value in given.items() if value is not None}
        assert not [n for n in filled if n.endswith("_at") and n not in ("last_replied_at", "last_contacted_at")]
        assert not filled & {"phone", "owner_id", "avatar", "email_verified", "sms_consent", "merge_history"}
    assert ws.contact(store, TODAY, "CNT-2607")["last_replied_at"] is None  # on no record of the seed


def test_every_company(store):
    data = store.data
    for key, c in data["rg_customers"].items():
        given, profile = ws.company(store, TODAY, key), data["su_service_profiles"][f"SVP-{key}"]
        assert list(given) == COMPANY
        check_types(given)
        assert (given["type"], given["id"], given["company_id"]) == ("company", cus_id(key), key)
        assert given["name"] == c["name"]
        assert given["user_count"] == sum(key in x["customer_ids"] for x in data["su_contacts"].values())
        assert given["custom_attributes"] == {
            "tier": profile["tier"], "email_domain": profile["email_domain"], "country": c["country"],
            "terms": c["terms"],
            "buys_from": c["buys_from"], "preferred_contact": cnt_id(profile["preferred_contact_id"]),
            "authorised_contacts": ",".join(cnt_id(x) for x in profile["authorised_contacts"])}
        assert given["tags"] == {"type": "tag.list", "tags": []}
        assert given["segments"] == {"type": "segment.list", "segments": []}
        assert given["notes"] == {"type": "note.list", "data": [], "url": None, "total_count": 0, "has_more": False}
        assert {given[n] for n in COMPANY if n.endswith("_at")} == {None}
        assert {given[n] for n in ("plan", "size", "industry", "monthly_spend", "session_count", "website")} == {None}


# ------------------------------------------------------------------ articles
def test_every_article(store):
    data = store.data
    for key, a in data["su_articles"].items():
        given = ws.article(store, a)
        assert list(given) == ARTICLE
        check_types(given)
        assert given["id"] == given["content_id"] == str(num(key)) and given["title"] == a["title"]
        assert given["body"].count("<p>") == len(re.split(r"\n\n+", a["text"])) and given["body_markdown"] == a["text"]
        assert given["description"] is given["url"] is given["created_at"] is given["statistics"] is None
        assert given["author_id"] == num(a["owner_id"])
        assert given["state"] == ("published" if a["published"] else "draft")
        assert given["updated_at"] == secs(a["reviewed_on"])
        assert given["created_by_id"] is given["updated_by_id"] is None
        above = [800000 + num(t) for t in a["topics"]]
        assert given["parent_ids"] == above and given["parent_id"] == (above[0] if above else None)
        assert given["parent_type"] == ("collection" if above else None)
        assert given["parent_collection"] == (
            {"id": str(above[0]), "name": data["su_topics"][a["topics"][0]]["title"]} if above else None)
        assert (given["default_locale"], given["available_locales"], given["audience_ids"]) == ("en", ["en"], [])
        assert given["ai_chatbot_availability"] is given["ai_copilot_availability"] is True
        assert given["ai_sales_agent_availability"] is True and given["help_center_audience"] == "everyone"
        assert not {"written_in_full", "restates", "figures"} & set(given)
        item = ws.article_in_list(store, a)
        assert list(item) == ARTICLE_ITEM and item == {n: given[n] for n in ARTICLE_ITEM}
        assert item["body_markdown"] == a["text"] and item["body"] == given["body"]
    assert [k for k, a in data["su_articles"].items() if ws.article(store, a)["state"] == "draft"] == ["KB-38"]


def test_the_keys_a_door_writes_on_an_article(mine):
    held = mine.data["su_articles"]["KB-5"]
    held.update(description="When we deliver.", ai_chatbot_availability=False, ai_copilot_availability=False,
                ai_sales_agent_availability=False, created_at="2026-11-30T00:00", created_by="EMP-3384",
                changed_at="2026-11-30T00:05", changed_by="EMP-3385", text="One & two.\n\nThree.")
    given = ws.article(mine, held)
    assert given["description"] == "When we deliver." and given["body"] == "<p>One &amp; two.</p><p>Three.</p>"
    assert not any(given[f"ai_{name}_availability"] for name in ("chatbot", "copilot", "sales_agent"))
    assert (given["created_at"], given["created_by_id"]) == (secs("2026-11-30T00:00"), 3384)
    assert (given["updated_at"], given["updated_by_id"], given["author_id"]) == (secs("2026-11-30T00:05"), 3385, 3385)
    held["reviewed_on"] = "2026-12-01"  # the later of the two
    assert ws.article(mine, held)["updated_at"] == secs("2026-12-01")


# ------------------------------------------------------------------ teammates and teams
def test_teammates_and_teams(store):
    data = store.data
    people = sorted((k for k, e in data["rg_employees"].items() if e["department_id"] == "DEP-21"), key=num)
    on = {k: [5000000 + num(t["id"]) for t in data["su_teams"].values() if k in (t["team_leader_id"], *t["advisers"])]
          for k in people}
    assert ws.admins(store) == [
        {"id": str(num(k)), "name": data["rg_employees"][k]["name"], "email": None,
         "job_title": data["rg_employees"][k]["title"],
         "away_mode_enabled": False, "has_inbox_seat": bool(on[k]), "team_ids": sorted(on[k])} for k in people]
    assert list(ws.admins(store)[0]) == ["id", "name", "email", "job_title", "away_mode_enabled", "has_inbox_seat",
                                         "team_ids"]
    for k in people:
        assert ws.has_inbox_seat(store, k) is bool(on[k]) and ws.admin(store, k)["id"] == str(num(k))
    assert sum(map(bool, on.values())) == 12 and not ws.has_inbox_seat(store, "EMP-3389")
    assert [(t["id"], t["name"], t["admin_ids"]) for t in ws.teams(store)] == [
        ("5000001", "Orders and deliveries", [3380, 3384, 3385]), ("5000002", "Returns and refunds", [3383, 3391]),
        ("5000003", "Installation and maintenance", [3381, 3386, 3387]),
        ("5000004", "Accounts and invoices", [3043, 3388, 3044]), ("5000005", "Complaints", [3382])]
    for held in data["su_teams"].values():  # the literals above are the record's
        given = ws.team(store, held)
        assert given["admin_ids"] == [num(k) for k in dict.fromkeys([held["team_leader_id"], *held["advisers"]])]
        assert given["name"] == held["name"] and list(given) == ["id", "name", "admin_ids"]


# ------------------------------------------------------------------ reading changes nothing
def run_all(store):
    out = [ws.conversations(store, TODAY), ws.admins(store), ws.teams(store)]
    for record_set, record, given in every(store):
        out += [given, ws.state_of(record_set, record, TODAY), ws.holder(store, record_set, record),
                ws.latest_moment(record_set, record)]
    out += [ws.contact(store, TODAY, key) for key in store.data["su_contacts"]]
    out += [ws.company(store, TODAY, key) for key in store.data["rg_customers"]]
    out += [make(store, a) for a in store.data["su_articles"].values() for make in (ws.article, ws.article_in_list)]
    for key in store.data["rg_employees"]:
        out += [ws.admin(store, key), ws.has_inbox_seat(store, key)]
    out += [(ws.team(store, t), ws.team_named(store, t["name"])["id"]) for t in store.data["su_teams"].values()]
    return out


def test_reading_changes_nothing_and_gives_the_same_twice(mine):
    before = copy.deepcopy(mine.data)
    first = run_all(mine)
    assert mine.data == before and json.dumps(mine.data) == json.dumps(before)
    assert run_all(mine) == first
    # what is given is not the company's own record: a caller that changes it changes nothing in the company
    for row in (*first[0], *(ws.article(mine, a) for a in mine.data["su_articles"].values())):
        for _, value in list(walk(row)):
            if isinstance(value, (dict, list)):
                value.clear()
    assert mine.data == before


def test_the_ids_are_those_of_the_ids_file(store):
    for _, record, given in every(store, parts=False):
        assert ids.conversation_key(given["id"]) == record["id"]
