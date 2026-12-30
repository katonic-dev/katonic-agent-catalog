"""The one writer of the company's support records (company_demo/named/support_records.py).

What a door does through it is tested with that door. Here are the functions themselves, each on a ticket or an article
of the starting data: what it works out, that working out writes nothing, and what the functions that write put down.
"""

import ast
import copy
from pathlib import Path

import pytest

from company_demo.named import support_records as sr
from company_demo.named.intercom import changes, ids, rules, shared, workspace
from company_demo.systems.support_shared import is_open
from conftest import TODAY, create_app, make_env

NEW, OPEN, WAITING, PENDING = "TKT-4101", "TKT-4118", "TKT-4121", "TKT-4155"
RESOLVED, CLOSED, UNASKED = "TKT-4116", "TKT-4131", "TKT-4105"  # UNASKED: a ticket without a contact
AT = "2026-11-30T11:07"
LEAD, ADVISER = "EMP-3043", "EMP-3384"
NOTHING = ({}, [], [])
GIVEN = {"customer_id": "CUS-602", "contact_id": "CNT-2603", "channel": "web form", "opened_by": LEAD,
         "subject": "A late order", "description": "Where is it?", "category": "delivery", "impact": "one order",
         "priority": "normal"}


@pytest.fixture()
def tickets(store):
    """The tickets of a store of the test's own, which it may write on."""
    return store.data["su_tickets"]


@pytest.fixture(scope="module")
def shared_store():
    """One store for all the tests that write nothing. Building one takes seconds."""
    return create_app(make_env()).state.ctx.store


@pytest.fixture()
def unwritten(shared_store):
    """The tickets, for a test that only works out: nothing in the store differs afterwards."""
    before = copy.deepcopy(shared_store.data), dict(shared_store.counters)
    yield shared_store.data["su_tickets"]
    assert (shared_store.data, shared_store.counters) == before


# ------------------------------------------------------------------ the module and the Intercom door
def test_the_five_record_sets_are_those_of_the_intercom_ids():
    assert sr.RECORD_SETS == tuple(name for _, name in ids.KINDS.values())
    assert (sr.TICKETS, sr.EMAILS, sr.CALLS, sr.CHATS, sr.SERVICE) == sr.RECORD_SETS


def test_the_module_imports_nothing_from_a_door():
    tree = ast.parse(Path(sr.__file__).read_text(encoding="utf-8"))
    assert {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level} == {
        "seed_support_common", "systems.support_shared", "texts"}


@pytest.mark.parametrize("module, names", [
    (shared, "DEPARTMENT teammates unix moment stamp still_ahead card_endings masked as_html spaced as_text"),
    (workspace, "TICKETS EMAILS CALLS CHATS SERVICE RECORD_SETS latest_moment state_of holder team_named "
                "has_inbox_seat _teams_of"),
    (rules, "new_article still_true _says"),
    (changes, "_opened _from_closed FIRST_ARTICLE COUNTER")])
def test_the_intercom_door_holds_the_moved_names_where_they_stood(module, names):
    for name in names.split():
        assert getattr(module, name) is getattr(sr, name), name


def test_the_teams_of_an_employee_are_company_keys(store):
    assert sr._teams_of(store, LEAD) == ["TEAM-4"] and sr._teams_of(store, "EMP-3389") == []
    assert workspace.admin(store, LEAD)["team_ids"] == [5000004]


# ------------------------------------------------------------------ note and assign
def test_a_note_is_an_entry_with_its_author():
    assert sr.note("Called back.", ADVISER) == ({}, [{"by": ADVISER, "what": "note", "text": "Called back."}], [])


def test_assign_a_ticket_that_is_with_nobody(unwritten):
    assert sr.assign(unwritten[NEW], ADVISER, "Orders and deliveries") == (
        {"owner_id": ADVISER, "team": "Orders and deliveries"},
        [{"what": "assigned", "owner_from": None, "owner_to": ADVISER, "team_from": None,
          "team_to": "Orders and deliveries"}], [])


def test_assign_to_who_has_it_changes_nothing(unwritten):
    assert sr.assign(unwritten[OPEN], ADVISER, "Orders and deliveries") == NOTHING


def test_assign_names_who_had_it_when_the_record_does_not(store):
    held = store.data["su_calls"]["CALL-4301"]
    assert "owner_id" not in held
    before = sr.holder(store, sr.CALLS, held)
    assert before[0] == held["adviser_id"]
    fields, [entry], _ = sr.assign(held, None, None, before=before)
    assert fields == {"owner_id": None, "team": None}
    assert (entry["owner_from"], entry["team_from"]) == before


# ------------------------------------------------------------------ the state
@pytest.mark.parametrize("key, state", [(NEW, "new"), (OPEN, "open"), (WAITING, "waiting on us"),
                                        (PENDING, "pending customer")])
def test_solve_from_every_unsolved_state(unwritten, key, state):
    assert sr.solve(unwritten[key], AT) == (
        {"state": "resolved", "resolved_at": AT}, [{"what": "resolved", "from": state, "to": "resolved"}], [])


def test_solve_a_resolved_ticket_changes_nothing(unwritten):
    assert sr.solve(unwritten[RESOLVED], AT) == NOTHING


REOPENED = {"what": "reopened", "from": "resolved", "to": "open", "was_resolved_at": "2026-11-28T10:00"}


def test_open_again_keeps_the_time_it_was_resolved(unwritten):
    assert sr.open_again(unwritten[RESOLVED]) == ({"state": "open", "resolved_at": None}, [REOPENED], [])


@pytest.mark.parametrize("key", [NEW, OPEN, WAITING, PENDING])
def test_open_again_is_for_a_resolved_ticket_only(unwritten, key):
    assert sr.open_again(unwritten[key]) == NOTHING


@pytest.mark.parametrize("key, state", [(NEW, "new"), (PENDING, "pending customer")])
def test_set_open(unwritten, key, state):
    assert sr.set_open(unwritten[key]) == (
        {"state": "open"}, [{"what": "state changed", "from": state, "to": "open"}], [])


@pytest.mark.parametrize("key", [OPEN, WAITING])
def test_set_open_on_an_open_ticket_changes_nothing(unwritten, key):
    assert sr.set_open(unwritten[key]) == NOTHING


def test_set_open_on_a_resolved_ticket_opens_it_again(unwritten):
    assert sr.set_open(unwritten[RESOLVED]) == sr.open_again(unwritten[RESOLVED]) != NOTHING


@pytest.mark.parametrize("key, state", [(NEW, "new"), (OPEN, "open"), (WAITING, "waiting on us")])
def test_set_pending(unwritten, key, state):
    assert sr.set_pending(unwritten[key]) == (
        {"state": "pending customer"}, [{"what": "state changed", "from": state, "to": "pending customer"}], [])


def test_set_pending_twice_changes_nothing(unwritten):
    assert sr.set_pending(unwritten[PENDING]) == NOTHING


def test_set_pending_on_a_resolved_ticket_writes_two_entries(unwritten):
    assert sr.set_pending(unwritten[RESOLVED]) == (
        {"state": "pending customer", "resolved_at": None},
        [REOPENED, {"what": "state changed", "from": "open", "to": "pending customer"}], [])


@pytest.mark.parametrize("key, state", [(NEW, "new"), (OPEN, "open"), (WAITING, "waiting on us"),
                                        (PENDING, "pending customer")])
def test_close_from_an_unsolved_state_resolves_too(unwritten, key, state):
    assert sr.close(unwritten[key], AT) == (
        {"state": "closed", "closed_at": AT, "resolved_at": AT},
        [{"what": "state changed", "from": state, "to": "closed"}], [])


def test_close_a_resolved_ticket_keeps_when_it_was_resolved(unwritten):
    assert sr.close(unwritten[RESOLVED], AT) == (
        {"state": "closed", "closed_at": AT}, [{"what": "state changed", "from": "resolved", "to": "closed"}], [])


def test_close_ends_a_snooze_and_no_other_state_does(tickets):
    record = tickets[OPEN]
    record["snoozed_until"] = "2026-12-02T09:00"
    assert sr.close(record, AT)[0]["snoozed_until"] is None
    for fields, _, _ in (sr.solve(record, AT), sr.set_pending(record)):
        assert fields and "snoozed_until" not in fields


def test_a_closed_ticket(unwritten):
    record = unwritten[CLOSED]
    assert sr.close(record, AT) == NOTHING
    for work_out in (lambda: sr.solve(record, AT), lambda: sr.open_again(record), lambda: sr.set_open(record),
                     lambda: sr.set_pending(record)):
        with pytest.raises(sr.CannotHold, match="^TKT-4131 is closed. A closed ticket cannot be changed.$"):
            work_out()


def test_a_closed_ticket_without_a_time_of_its_ending_cannot_be_opened(tickets):
    record = tickets[CLOSED]
    record.update(resolved_at=None, closed_at=None)
    with pytest.raises(sr.CannotHold, match="holds no time of its ending"):
        sr._opened(sr.TICKETS, record)


# ------------------------------------------------------------------ messages
def test_the_first_reply_is_the_first_response(unwritten):
    assert sr.reply(unwritten[NEW], AT, ADVISER, "It is on its way.") == (
        {"first_response_at": AT}, [], [{"at": AT, "from": ADVISER, "direction": "out", "text": "It is on its way."}])


def test_a_later_reply_leaves_the_first_response(unwritten):
    assert sr.reply(unwritten[OPEN], AT, ADVISER, "Done.")[0] == {}


def test_a_message_of_the_customer_changes_no_field():
    assert sr.customer_message(AT, "CNT-2603", "Thank you.") == (
        {}, [], [{"at": AT, "from": "CNT-2603", "direction": "in", "text": "Thank you."}])


# ------------------------------------------------------------------ the other fields
def test_set_priority(unwritten):
    record = unwritten[NEW]
    assert sr.set_priority(record, "high") == (
        {"priority": "high"}, [{"what": "priority changed", "from": "normal", "to": "high"}], [])
    assert sr.set_priority(record, "normal") == NOTHING


def test_set_subject_uses_was_and_now(unwritten):
    record = unwritten[NEW]
    assert sr.set_subject(record, "closed") == (
        {"subject": "closed"},
        [{"what": "subject changed", "was": "Late delivery of ORD-4502", "now": "closed"}], [])
    assert sr.set_subject(record, "Late delivery of ORD-4502") == NOTHING


def test_set_requester(unwritten):
    assert sr.set_requester(unwritten[UNASKED], "CNT-2606", "CUS-604") == (
        {"contact_id": "CNT-2606", "customer_id": "CUS-604"},
        [{"what": "requester changed", "contact_was": None, "contact_now": "CNT-2606", "customer_was": "CUS-604",
          "customer_now": "CUS-604"}], [])
    assert sr.set_requester(unwritten[NEW], "CNT-2603", "CUS-602") == NOTHING


@pytest.mark.parametrize("field, was, now", [
    ("order_id", "ORD-4502", None), ("category", "delivery", "installation"), ("impact", "one order", "a question"),
    ("invoice_number", None, "TD-INV-55502"), ("site_address", None, "1 Mill Road"), ("job_number", None, "JOB-1"),
    ("asset_tag", None, "A-1"), ("topic_id", None, "TP-3")])
def test_set_field(unwritten, field, was, now):
    record = unwritten[NEW]
    assert sr.set_field(record, field, now) == (
        {field: now}, [{"what": "field changed", "field": field, "was": was, "now": now}], [])
    assert sr.set_field(record, field, was) == NOTHING


def test_set_field_takes_no_other_key(unwritten):
    with pytest.raises(ValueError, match="'state' is not one of the fields"):
        sr.set_field(unwritten[NEW], "state", "closed")


def test_set_tags(tickets):
    record, tags = tickets[NEW], ["vip", "Late"]
    assert sr.set_tags(record, []) == NOTHING and "zendesk_tags" not in record
    change = sr.set_tags(record, tags)
    assert change == ({"zendesk_tags": ["vip", "Late"]},
                      [{"what": "tags changed", "was": [], "now": ["vip", "Late"]}], [])
    assert "zendesk_tags" not in record
    sr.write(record, AT, LEAD, [change])
    tags.append("later")  # the list of the caller is not the list of the record
    assert record["zendesk_tags"] == ["vip", "Late"] and sr.set_tags(record, ["vip", "Late"]) == NOTHING
    assert sr.set_tags(record, []) == (
        {"zendesk_tags": []}, [{"what": "tags changed", "was": ["vip", "Late"], "now": []}], [])


# ------------------------------------------------------------------ write
def test_write_puts_fields_then_entries_then_messages(tickets):
    record, at = tickets[NEW], "2026-11-30T08:31"
    expected = copy.deepcopy(record)
    text = "The delivery is booked for 1 December."
    assert sr.write(record, at, LEAD, [sr.solve(record, at), sr.reply(record, at, LEAD, text)], LEAD) is True
    expected.update(state="resolved", resolved_at=at, first_response_at=at)
    expected["history"].append({"at": at, "by": LEAD, "what": "resolved", "from": "new", "to": "resolved"})
    expected["messages"].append({"at": at, "from": LEAD, "direction": "out", "text": text})
    assert record == expected and list(record) == list(expected)
    assert list(record["history"][-1]) == ["at", "by", "what", "from", "to"]


def test_write_names_who_made_the_call_only_beside_another_author(tickets):
    record = tickets[NEW]
    sr.write(record, AT, LEAD, [sr.set_open(record), sr.note("A note.", ADVISER),
                                sr.customer_message(AT, "CNT-2603", "Hello."), sr.reply(record, AT, LEAD, "Hello.")],
             entered_by=LEAD)
    assert record["history"][1:] == [
        {"at": AT, "by": LEAD, "what": "state changed", "from": "new", "to": "open"},
        {"at": AT, "by": ADVISER, "what": "note", "text": "A note.", "entered_by": LEAD}]
    assert record["messages"] == [
        {"at": AT, "from": "CNT-2603", "direction": "in", "text": "Hello.", "entered_by": LEAD},
        {"at": AT, "from": LEAD, "direction": "out", "text": "Hello."}]


def test_write_without_entered_by_adds_no_such_key(tickets):
    record = tickets[NEW]
    sr.write(record, AT, LEAD, [sr.note("A note.", ADVISER)])
    assert record["history"][-1] == {"at": AT, "by": ADVISER, "what": "note", "text": "A note."}


def test_write_of_nothing_writes_nothing(store):
    record = store.data["su_emails"]["EML-4201"]
    before = copy.deepcopy(record)
    assert sr.write(record, AT, LEAD, [NOTHING, NOTHING], LEAD) is False and sr.write(record, AT, LEAD, []) is False
    assert record == before and "history" not in record


# ------------------------------------------------------------------ a new ticket
def test_make_ticket_has_the_shape_of_every_ticket(store, tickets):
    shape, count = list(tickets[NEW]), len(tickets)
    record = sr.make_ticket(store, AT, GIVEN)
    assert record is tickets["TKT-4170"] and len(tickets) == count + 1 and list(record) == shape
    assert record == dict.fromkeys(shape) | GIVEN | {
        "id": "TKT-4170", "opened_at": AT, "state": "new", "attachments": [], "messages": [], "promised_updates": [],
        "history": [{"at": AT, "by": LEAD, "what": "opened"}]}
    assert is_open(record) and store.counters["ticket-opened"] == 4171


def test_make_ticket_with_everything_it_may_be_given(store):
    more = {"order_id": "ORD-4502", "invoice_number": "TD-INV-55502", "site_address": "1 Mill Road",
            "job_number": "JOB-1", "asset_tag": "A-1", "topic_id": "TP-3", "zendesk_tags": ["vip"]}
    record = sr.make_ticket(store, "2026-12-01T00:03", GIVEN | more | {"opened_by": "web form", "entered_by": LEAD})
    assert {key: record[key] for key in more} == more and "entered_by" not in record
    assert record["zendesk_tags"] is not more["zendesk_tags"]
    assert record["opened_at"] == "2026-12-01T00:03"  # a day after the company's date
    assert record["history"] == [{"at": "2026-12-01T00:03", "by": "web form", "what": "opened", "entered_by": LEAD}]


def test_a_new_ticket_can_be_assigned_and_opened_in_its_first_minute(store):
    record = sr.make_ticket(store, AT, GIVEN | {"entered_by": LEAD})
    sr.write(record, AT, LEAD, [sr.assign(record, ADVISER, None), sr.set_open(record)], LEAD)
    assert [entry["what"] for entry in record["history"]] == ["opened", "assigned", "state changed"]
    assert (record["state"], record["owner_id"]) == ("open", ADVISER)
    assert not any("entered_by" in entry for entry in record["history"])


@pytest.mark.parametrize("given, says", [
    ({key: value for key, value in GIVEN.items() if key != "priority"}, "A new ticket needs priority."),
    (GIVEN | {"due_at": AT}, "make_ticket takes no due_at.")])
def test_make_ticket_refuses_before_it_draws_a_number(store, given, says):
    before = len(store.data["su_tickets"])
    with pytest.raises(ValueError, match=says):
        sr.make_ticket(store, AT, given)
    assert len(store.data["su_tickets"]) == before and "ticket-opened" not in store.counters


# ------------------------------------------------------------------ articles
def test_make_article_for_another_owner(store):
    record = sr.make_article(store, TODAY, LEAD, ADVISER, "Returns", "Send it back.", ["TP-3"], True)
    start = f"{TODAY}T00:00"
    assert record is store.data["su_articles"]["KB-9001"]
    assert record == {
        "id": "KB-9001", "title": "Returns", "text": "Send it back.", "topics": ["TP-3"], "reviewed_on": TODAY,
        "published": True, "written_in_full": True, "restates": [], "figures": [], "owner_id": ADVISER,
        "created_at": start, "changed_at": start, "created_by": LEAD, "changed_by": LEAD}


def test_make_article_without_an_owner_and_with_more(store):
    record = sr.make_article(store, TODAY, LEAD, None, "Returns", "", [], False, more={"description": "Short."})
    assert record["owner_id"] == LEAD and record["written_in_full"] is False
    assert list(record)[-1] == "description" and record["description"] == "Short."


def test_change_article_takes_along_what_the_text_no_longer_says(store):
    record = next(held for held in store.data["su_articles"].values() if held["restates"] or held["figures"])
    expected = copy.deepcopy(record)
    given = {"text": ""}
    assert sr.change_article(store, TODAY, LEAD, record, given) is record and given == {"text": ""}
    assert record == expected | {"text": "", "written_in_full": False, "restates": [], "figures": [],
                                 "changed_at": f"{TODAY}T00:00", "changed_by": LEAD}


def test_change_article_with_the_same_text_keeps_the_rest(store):
    record = next(held for held in store.data["su_articles"].values() if held["restates"] or held["figures"])
    expected = copy.deepcopy(record)
    sr.change_article(store, TODAY, LEAD, record, {"text": record["text"], "topics": []})
    sr.change_article(store, TODAY, ADVISER, record, {"topics": []})
    assert record == expected | {"topics": [], "changed_at": f"{TODAY}T00:01", "changed_by": ADVISER}
