"""The HubSpot door writes, second part: associations, the two-step way and the engagements.

The company's record of a thing has one place for each kind of link. What is there already stays and the call succeeds,
an empty place is filled, and anything else is refused. Each case is tried from both ends, on the real seed, and read from
the company's own records.
"""

import copy
import json

import pytest

from conftest import H, TODAY
from test_named_hubspot_changes import (CREATE, DEAL, LINK, NOW, OTHER, USER, ask, app, body_of, client,  # noqa: F401
                                        create, key_of, not_made, one_input, rec, refused, says, show, store, whole)

LINKING = "Error creating HubSpot associations: HubSpot API Error: "
MAKING = "Error creating HubSpot engagement: HubSpot API Error: "
CHANGING = "Error updating HubSpot engagement: HubSpot API Error: "
TYPE = {"contacts": "0-1", "companies": "0-2", "deals": "0-3", "tickets": "0-5", "line_items": "0-8", "notes": "0-46",
        "meetings": "0-47", "calls": "0-48", "emails": "0-49"}
# every pair that holds an association a door may write, with the type ids there and back, as the vendor's table has them
PAIRS = {("contacts", "companies"): ((1, 279), (2, 280)), ("deals", "companies"): ((5, 341), (6, 342)),
         ("tickets", "companies"): ((26, 339), (25, 340)), ("deals", "contacts"): ((3,), (4,)),
         ("notes", "companies"): ((190,), (189,)), ("notes", "deals"): ((214,), (213,)),
         ("calls", "companies"): ((182,), (181,)), ("calls", "deals"): ((206,), (205,)),
         ("emails", "companies"): ((186,), (185,)), ("emails", "deals"): ((210,), (209,)),
         ("meetings", "companies"): ((188,), (187,)), ("meetings", "deals"): ((212,), (211,)),
         ("line_items", "deals"): ((20,), (19,))}
PRIMARY = [("contacts", "companies"), ("deals", "companies"), ("tickets", "companies")]
ABOUT = ("notes", "calls", "emails", "meetings")
A = {"deals": "a deal", "tickets": "a ticket", "notes": "a note", "calls": "a call", "emails": "an email", "meetings": "a meeting"}


def arguments(one, two, numbers, *pairs):
    return {"fromObjectType": one, "toObjectType": two,
            "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": n} for n in numbers],
            "inputs": [{"from": {"id": a}, "to": {"id": b}} for a, b in pairs]}


def link(client, one, two, a, b, number=None):
    """Link two records, from the one or the other end, and read the association back from both."""
    if (one, two) in PAIRS:
        number, labels = number or PAIRS[one, two][0][0], ["Primary"] if (one, two) in PRIMARY else []
    else:
        number, labels = number or PAIRS[two, one][1][0], ["Primary"] if (two, one) in PRIMARY else []
    answer = ask(client, LINK, **arguments(one, two, [number], (a, b)))
    assert answer == {"status": "COMPLETE", "results": [{
        "fromObjectTypeId": TYPE[one], "fromObjectId": int(a), "toObjectTypeId": TYPE[two], "toObjectId": int(b),
        "labels": labels}], "startedAt": NOW, "completedAt": NOW}
    assert int(b) in linked(client, one, a, two) and int(a) in linked(client, two, b, one)


def linked(client, kind, record_id, other):
    return [one["toObjectId"] for one in ask(client, "list-associations", objectType=kind, objectId=record_id,
                                             toObjectType=other)["results"]]


def not_linked(client, store, one, two, a, b, number=None, why="held"):
    number = number or (PAIRS[one, two][0][0] if (one, two) in PAIRS else PAIRS[two, one][1][0])
    text = refused(client, store, why, LINK, **arguments(one, two, [number], (a, b)))
    return says(body_of(text, LINKING))


def bare(client, kind):
    """A new record that stands on nothing."""
    return create(client, kind, {"deals": DEAL, "tickets": {"subject": "x", "hs_pipeline_stage": "900201"},
                                 "companies": {"domain": "bare.example"}}.get(kind, {"hs_timestamp": TODAY}))


# ------------------------------------------------------------------ an empty place is filled
@pytest.mark.parametrize("back", [False, True])
@pytest.mark.parametrize("kind", ["deals", "tickets", *ABOUT])
def test_a_company_fills_an_empty_place(client, store, kind, back):
    for number in PAIRS[kind, "companies"][1 if back else 0]:
        made = bare(client, kind)
        assert linked(client, kind, made, "companies") == []
        ends = ("companies", kind, "201201", made) if back else (kind, "companies", made, "201201")
        link(client, *ends, number)
        assert rec(store, made)["account_id"] == "ACC-1201"
        before = whole(store)
        link(client, *ends, number)  # there already: nothing changes
        assert (whole(store) == before) is True
        word = kind.removesuffix("s")
        assert not_linked(client, store, kind, "companies", made, "201202") == (
            f"The company's records hold one company for {A[kind]}: the {word} {made} stands on the company 201201 already and "
            "cannot be linked to the company 201202 as well.")


@pytest.mark.parametrize("back", [False, True])
def test_a_contact_of_a_deal(client, store, back):
    deal = bare(client, "deals")
    ends = ("contacts", "deals", "211301", deal) if back else ("deals", "contacts", deal, "211301")
    link(client, *ends)
    assert rec(store, deal)["primary_contact_id"] == "CON-1301"
    link(client, *ends)
    assert not_linked(client, store, "deals", "contacts", deal, "211302") == (
        f"The company's records hold one contact for a deal: the deal {deal} has the contact 211301 already and cannot be "
        "linked to the contact 211302 as well.")
    link(client, "deals", "contacts", "231551", "211301")  # a deal of the starting data without one


@pytest.mark.parametrize("back", [False, True])
@pytest.mark.parametrize("kind", ABOUT)
def test_what_is_about_a_deal_stands_on_its_company(client, store, kind, back):
    made = bare(client, kind)
    ends = ("deals", kind, "231503", made) if back else (kind, "deals", made, "231503")
    link(client, *ends)
    assert (rec(store, made)["opportunity_id"], rec(store, made)["account_id"]) == ("OPP-1503", "ACC-1238")
    before = whole(store)
    link(client, *ends)
    link(client, kind, "companies", made, "201238")  # the company it has through its deal
    assert (whole(store) == before) is True
    word = kind.removesuffix("s")
    assert not_linked(client, store, kind, "deals", made, "231504") == (
        f"The company's records hold one deal for {A[kind]}: the {word} {made} is about the deal 231503 already and cannot be "
        "linked to the deal 231504 as well.")
    assert not_linked(client, store, kind, "companies", made, "201201") == (
        f"The company's records hold {A[kind]} that is about a deal on the company of that deal: the {word} {made} is about "
        "the deal 231503, which stands on the company 201238.")
    on = bare(client, kind)  # on the company first, then on a deal of that company
    link(client, kind, "companies", on, "201238")
    link(client, kind, "deals", on, "231503")
    assert (rec(store, on)["opportunity_id"], rec(store, on)["account_id"]) == ("OPP-1503", "ACC-1238")


@pytest.mark.parametrize("kind", ABOUT)
def test_the_way_to_a_company_leads_through_the_deal(client, store, kind):
    deal, made, on, word = bare(client, "deals"), bare(client, kind), bare(client, kind), kind.removesuffix("s")
    link(client, kind, "deals", made, deal)
    assert (rec(store, made)["opportunity_id"], rec(store, made)["account_id"]) == ("OPP-9001", None)
    assert not_linked(client, store, kind, "companies", made, "201201") == (
        f"The company's records hold {A[kind]} that is about a deal on the company of that deal: the {word} {made} is about "
        f"the deal {deal}, which stands on no company yet. Link the deal to the company, and what is about the deal follows.")
    link(client, kind, "companies", on, "201201")
    start = f"The company's records hold {A[kind]} that is about a deal on the company of that deal: the {word} {on} stands on "
    assert not_linked(client, store, kind, "deals", on, deal) == (
        f"{start}the company 201201, and the deal {deal} on no company yet. Link the deal to that company first.")
    assert not_linked(client, store, kind, "deals", on, "231503") == (
        f"{start}the company 201201, and the deal 231503 on the company 201238.")
    link(client, "deals", "companies", deal, "201201")
    assert rec(store, made)["account_id"] == "ACC-1201"  # what is about the deal followed
    link(client, kind, "deals", on, deal)
    link(client, kind, "companies", made, "201201")


def test_a_company_below_another(client, store):
    a, b, c = (bare(client, "companies") for _ in range(3))
    for one, two, number, label, parent, child in ((a, b, 13, "Parent to child", a, b), (c, b, 14, "Child to parent", b, c)):
        for _ in range(2):  # the second time it is there already
            answer = ask(client, LINK, **arguments("companies", "companies", [number], (one, two)))
            assert answer["results"][0]["labels"] == [label]
            assert rec(store, child)["parent_id"] == key_of(parent)
    assert linked(client, "companies", b, "companies") == [int(a), int(c)]

    def no(number, one, two):
        return not_linked(client, store, "companies", "companies", one, two, number)

    circle = "The company's records cannot hold a company above itself: the company {} stands above the company {}, or is the same."
    assert no(13, c, a) == circle.format(a, c) and no(14, a, b) == circle.format(a, b) and no(13, a, a) == circle.format(a, a)
    assert no(13, "201201", b) == no(14, b, "201201") == (
        f"The company's records hold one parent for a company: the company {b} stands below the company {a} already and cannot "
        "stand below the company 201201 as well.")


# ------------------------------------------------------------------ what has no place
def test_a_person_and_an_enquiry_stay_where_they_are(client, store):
    link(client, "contacts", "companies", "211301", "201201", 279)
    link(client, "companies", "contacts", "201201", "211301", 280)
    one = ("The company's records hold one company for a contact: the contact 211301 stands on the company 201201 already and "
           "cannot be linked to the company 201202 as well.")
    assert not_linked(client, store, "contacts", "companies", "211301", "201202") == one
    assert not_linked(client, store, "companies", "contacts", "201202", "211301", 280) == one
    own = ("The company's records hold an enquiry by itself: the enquiry 221401 cannot be linked to the {}. A contact does not "
           "change its kind. A person at an account is made by creating the contact with its company in the same call "
           "(association type 1).")
    assert not_linked(client, store, "contacts", "companies", "221401", "201201") == own.format("company 201201")
    assert not_linked(client, store, "companies", "contacts", "201201", "221401") == own.format("company 201201")
    assert not_linked(client, store, "deals", "contacts", "231551", "221401") == own.format("deal 231551")
    assert not_linked(client, store, "contacts", "deals", "221401", "231551") == own.format("deal 231551")
    assert says(not_made(client, store, "held", "contacts", {"email": "a@n.example"}, (4, "231551"))) == (
        own.replace("221401", "229001").format("deal 231551"))


def test_a_line_stays_in_its_deal(client, store):
    link(client, "line_items", "deals", "241503001", "231503")
    link(client, "deals", "line_items", "231503", "241503001")
    assert not_linked(client, store, "line_items", "deals", "241503001", "231504") == (
        "The company's records keep a line inside the deal it was made in: the line item 241503001 stands in the deal 231503, "
        "not in the deal 231504.")
    assert not_linked(client, store, "deals", "line_items", "231503", "291801001") == (
        "The company's records keep a line inside the quote it was made in: the line item 291801001 stands in the quote "
        "281801, not in the deal 231503.")


def test_a_meeting_of_the_calendar_keeps_what_it_is_about(client, store):
    link(client, "meetings", "deals", "324412", "231512")
    link(client, "meetings", "companies", "324412", "201242")  # through its deal
    kept = ("The company's calendar keeps what the meeting 324412 is about: it stands on the deal 231512, and the {} cannot be "
            "linked to it.")
    assert not_linked(client, store, "meetings", "deals", "324412", "231503") == kept.format("deal 231503")
    assert not_linked(client, store, "companies", "meetings", "201201", "324412") == kept.format("company 201201")


# ------------------------------------------------------------------ types, ids and scopes
def test_a_type_must_be_one_of_the_pair(client, store):
    for one, two, a, b, number, known in (("deals", "companies", "231503", "201238", 6, "5 and 341"),
                                          ("companies", "deals", "201238", "231503", 5, "6 and 342"),
                                          ("deals", "contacts", "231503", "211338", 99, "3"),
                                          ("companies", "companies", "201201", "201202", 1, "13 and 14")):
        assert not_linked(client, store, one, two, a, b, number, "api") == (
            f"{number} (HUBSPOT_DEFINED) is no association type from {one} to {two} in this account. It has {known} "
            "(HUBSPOT_DEFINED).")
    given = arguments("deals", "companies", [5], ("231503", "201238"))
    given["types"].append({"associationCategory": "USER_DEFINED", "associationTypeId": 5})
    assert "5 (USER_DEFINED) is no association type from deals" in says(
        body_of(refused(client, store, "api", LINK, **given), LINKING))
    for one, two in (("contacts", "tickets"), ("orders", "companies"), ("tasks", "deals"), ("partner", "companies"),
                     ("quotes", "contacts"), ("deals", "deals")):
        assert says(body_of(refused(client, store, "held", LINK, **arguments(one, two, [1], ("1", "2"))), LINKING)) == (
            f"The company's records hold no association between {one} and {two}, so this account has no type for one.")
    text = refused(client, store, "api", LINK, **arguments("dealz", "deals", [1], ("1", "2")))
    assert body_of(text, LINKING, "404 Not Found", "OBJECT_NOT_FOUND")["message"].startswith("dealz is not an object type")


def test_types_of_a_new_record_that_are_none(client, store):
    assert says(not_made(client, store, "api", "tickets", {"subject": "x", "hs_pipeline_stage": "900201"}, (999, "201201"))) == (
        "999 (HUBSPOT_DEFINED) is no association type of this account. From tickets it has 26 to companies, 339 to companies.")
    text = refused(client, store, "api", CREATE, objectType="deals", inputs=[{**one_input(DEAL), "associations": [
        {"types": [{"associationCategory": "INTEGRATOR_DEFINED", "associationTypeId": 5}], "to": {"id": "201201"}}]}])
    assert "5 (INTEGRATOR_DEFINED) is no association type of this account." in text


def test_quotes_want_their_scope(client, store):
    for one, two, number in (("quotes", "deals", 64), ("deals", "quotes", 63), ("companies", "quotes", 72),
                             ("quotes", "line_items", 67)):
        text = refused(client, store, "scope", LINK, **arguments(one, two, [number], ("1", "2")))
        assert body_of(text, LINKING, "403 Forbidden", "MISSING_SCOPES")["errors"][0]["context"] == {
            "requiredGranularScopes": ["crm.objects.quotes.write"]}
    text = refused(client, store, "scope", LINK, **arguments("leads", "contacts", [1], ("1", "2")))
    assert "crm.objects.leads.write" in text


def test_an_end_that_is_no_record(client, store):
    for one, two, a, b, kind, wrong in (("deals", "companies", "239999", "201201", "DEAL", "239999"),
                                        ("deals", "companies", "231503", "211301", "COMPANY", "211301"),
                                        ("calls", "deals", "313002", "231503", "CALL", "313002"),  # it is a meeting
                                        ("line_items", "deals", "231503", "231503", "LINE_ITEM", "231503")):
        text = refused(client, store, "api", LINK, **arguments(one, two, [PAIRS[one, two][0][0]], (a, b)))
        assert body_of(text, LINKING) == {
            "status": "error", "message": "One or more associations are invalid",
            "context": {"INVALID_OBJECT_IDS": [f"{kind}={wrong} is not valid"], "objectId": [wrong], "objectType": [kind]},
            "category": "VALIDATION_ERROR"}


def test_several_pairs_are_linked_in_order_or_not_at_all(client, store):
    a, b = bare(client, "deals"), bare(client, "deals")
    given = arguments("deals", "companies", [5, 341], (a, "201201"), (b, "201202"), (a, "201201"))
    answer = ask(client, LINK, **given)
    assert [(one["fromObjectId"], one["toObjectId"]) for one in answer["results"]] == [
        (int(a), 201201), (int(b), 201202), (int(a), 201201)]
    c = bare(client, "deals")
    text = refused(client, store, "held", LINK, **arguments("deals", "companies", [5], (c, "201201"), (c, "201202")))
    assert says(body_of(text, LINKING)).startswith("Input 2 of 2: The company's records hold one company for a deal: ")


def test_the_associations_of_a_new_record_go_in_order(client, store):
    made = create(client, "notes", {"hs_timestamp": TODAY}, (214, "231503"), (190, "201238"))
    other = create(client, "calls", {"hs_timestamp": TODAY}, (182, "201238"), (206, "231503"))
    for record_id in (made, other):
        assert (rec(store, record_id)["opportunity_id"], rec(store, record_id)["account_id"]) == ("OPP-1503", "ACC-1238")
    assert "is about the deal 231503, which stands on the company 201238." in says(
        not_made(client, store, "held", "notes", {"hs_timestamp": TODAY}, (214, "231503"), (190, "201201")))
    assert "stands on the company 201201 already" in says(not_made(client, store, "held", "deals", DEAL, (5, "201201"),
                                                                   (5, "201202")))
    assert "stands on the company 201201 already" in says(
        not_made(client, store, "held", "contacts", {"firstname": "Vey"}, (1, "201201"), (279, "201202")))
    # a new company fills the empty places of what is there
    deal, note, below = bare(client, "deals"), bare(client, "notes"), bare(client, "companies")
    head = create(client, "companies", {"name": "Head"}, (6, deal), (189, note), (13, below), (14, "201201"))
    assert [rec(store, one)["account_id"] for one in (deal, note)] == [key_of(head)] * 2
    assert (rec(store, below)["parent_id"], rec(store, head)["parent_id"]) == (key_of(head), "ACC-1201")
    assert "stands on the company 201238 already" in says(
        not_made(client, store, "held", "companies", {"name": "x"}, (6, "231503")))
    person = create(client, "contacts", {"firstname": "Vey"}, (1, "201201"), (4, deal))
    assert rec(store, deal)["primary_contact_id"] == key_of(person)


# ------------------------------------------------------------------ the two-step way
def soql(client, query):
    reply = client.post("/sales/salesforce/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "soqlQuery", "arguments": {"query": query}}})
    assert reply.status_code == 200 and not reply.json()["result"].get("isError"), reply.text
    return json.loads(reply.json()["result"]["content"][0]["text"])["records"]


QUERY = {"deals": "SELECT Name, Account.Name FROM Opportunity", "tickets": "SELECT Subject, Account.Name FROM Case",
         "notes": "SELECT Body, Account__r.Name FROM Note", "calls": "SELECT Subject, Account.Name FROM Task",
         "emails": "SELECT Subject, Account.Name FROM Task", "meetings": "SELECT Subject, Account.Name FROM Event",
         "companies": "SELECT Name, Parent.Name FROM Account"}
PAGES = {"deals": ("/sales/opportunities/{}/record",), "companies": ("/sales/accounts/{}/check", "/sales/accounts/{}/plan")}


def read_everywhere(client, kind, record_id, company, parent):
    """The record through every reading tool of this door, through the Salesforce door and on the company's own pages."""
    values = show(client, kind, record_id)
    after = str(int(record_id))
    assert [one["id"] for one in ask(client, "list-objects", objectType=kind, after=after, limit=1)["results"]] == [record_id]
    found = ask(client, "search-objects", objectType=kind, filterGroups=[{"filters": [
        {"propertyName": "hs_object_id", "operator": "EQ", "value": record_id}]}], properties=list(values))["results"]
    assert found[0]["properties"] == values
    assert linked(client, kind, record_id, "companies") == company
    if kind in ABOUT:
        assert ask(client, "get-engagement", engagementId=int(record_id))["associations"]["companyIds"] == company
    (row,) = soql(client, f"{QUERY[kind]} WHERE External_Id__c = '{key_of(record_id)}'")
    held = row.get("Account", row.get("Account__r", row.get("Parent")))
    assert (held and held["Name"]) == parent
    for page in PAGES.get(kind, ()):
        assert client.get(page.format(key_of(record_id)), headers=H).status_code == 200, page
    for path in ("accounts", "opportunities", "leads", "quotes"):
        assert client.get(f"/sales/{path}", headers=H).status_code == 200


@pytest.mark.parametrize("kind", ["deals", "tickets", *ABOUT, "companies"])
def test_a_record_is_made_first_and_linked_afterwards(client, store, kind):
    made = bare(client, kind)
    read_everywhere(client, kind, made, [], None)
    if kind == "companies":
        ask(client, LINK, **arguments(kind, kind, [14], (made, "201201")))
    else:
        link(client, kind, "companies", made, "201201")
    read_everywhere(client, kind, made, [201201], "Pellworth Estates")


def test_what_is_about_a_deal_takes_its_first_company(client, store):
    deal = bare(client, "deals")
    made = [create(client, kind, {"hs_timestamp": TODAY}, (number, deal)) for kind, number in (
        ("notes", 214), ("calls", 206), ("emails", 210), ("meetings", 212))]
    quote = {**copy.deepcopy(store.data["sl_quotes"]["QUO-1801"]), "id": "QUO-9990", "account_id": None,
             "opportunity_id": key_of(deal)}
    store.data["sl_quotes"]["QUO-9990"] = quote
    alone = bare(client, "notes")
    assert [rec(store, one)["account_id"] for one in made] == [None] * 4
    link(client, "companies", "deals", "201201", deal)
    assert [rec(store, one)["account_id"] for one in made] == ["ACC-1201"] * 4
    assert store.data["sl_quotes"]["QUO-9990"]["account_id"] == "ACC-1201" and rec(store, alone)["account_id"] is None
    assert linked(client, "deals", deal, "calls") == [int(made[1])] and linked(client, "companies", "201201", "notes") == [
        int(made[0])]


# ------------------------------------------------------------------ engagements
def engagement(client, tool, **args):
    answer = ask(client, tool, **args)
    assert list(answer) == ["status", "engagement", "message"] and answer["status"] == "success"
    made = answer["engagement"]
    assert list(made) == ["engagement", "associations", "attachments", "metadata"] and made["attachments"] == []
    held = ask(client, "get-engagement", engagementId=made["engagement"]["id"])
    assert held == {k: v for k, v in made.items() if k != "attachments"}
    return made, answer["message"]


def note(client, body="x", owner=int(USER), **more):
    return engagement(client, "create-engagement", type="NOTE", ownerId=owner, metadata={"body": body},
                      **{"associations": {}, **more})


def test_a_note_as_an_engagement(client, store):
    made, message = note(client, "<b>40</b>", int(OTHER), timestamp=1802649600000 + 5, associations={
        "dealIds": [231503], "companyIds": [201238], "ownerIds": [int(OTHER)], "contactIds": [], "ticketIds": []})
    assert message == "Successfully created note engagement" and made == {
        "engagement": {"id": 309001, "portalId": 990300417, "active": True, "createdAt": 1802649600000,
                       "lastUpdated": 1802649600000, "ownerId": 113353, "type": "NOTE", "timestamp": 1802649600000},
        "associations": {"contactIds": [], "companyIds": [201238], "dealIds": [231503], "ownerIds": []}, "attachments": [],
        "metadata": {"body": "<b>40</b>"}}
    assert store.data["sl_meeting_notes"]["MTN-9001"] == {
        "id": "MTN-9001", "account_id": "ACC-1238", "opportunity_id": "OPP-1503", "written_on": "2027-02-15",
        "written_by": "EMP-3353", "text": "<b>40</b>"}
    for more in ({}, {"timestamp": 0}):  # the company's day, as the vendor's tool takes the present moment
        made, _ = note(client, **more)
        assert made["engagement"]["timestamp"] == 1795996800000 and made["associations"]["companyIds"] == []
    for given, held in (({"companyIds": [201201, 201201]}, ("ACC-1201", None)), ({"dealIds": [231503]}, ("ACC-1238", "OPP-1503"))):
        made, _ = note(client, associations=given)
        key = key_of(str(made["engagement"]["id"]))
        assert (store.data["sl_meeting_notes"][key]["account_id"], store.data["sl_meeting_notes"][key]["opportunity_id"]) == held


@pytest.mark.parametrize("kind, metadata, message", [
    ("NOTE", {}, "metadata.body is needed for a NOTE, as text."), ("NOTE", {"body": 5}, "metadata.body is needed for a NOTE, as text."),
    ("NOTE", {"body": "x", "subject": "y"}, "metadata.subject is nothing a NOTE takes: it takes body."),
    ("TASK", {"subject": "x"}, "metadata.body is needed for a TASK, as text."),
    ("TASK", {"body": "x", "subject": None}, "metadata.subject is needed for a TASK, as text."),
    ("TASK", {"body": "x", "subject": "y", "status": "DEFERRED"},
     "metadata.status takes NOT_STARTED, IN_PROGRESS, COMPLETED, WAITING, not DEFERRED."),
    ("TASK", {"body": "x", "subject": "y", "forObjectType": ["DEAL"]},
     "metadata.forObjectType takes CONTACT, COMPANY, DEAL, TICKET, not [\"DEAL\"]."),
    ("TASK", {"body": "x", "subject": "y", "due": 1},
     "metadata.due is nothing a TASK takes: it takes body, subject, status, forObjectType.")])
def test_the_tool_checks_the_metadata_itself(client, store, kind, metadata, message):
    assert refused(client, store, "api", "create-engagement", type=kind, ownerId=1, associations={}, metadata=metadata) == (
        f"Error: {message}")


def test_what_a_new_engagement_does_not_take(client, store):
    def no(why="held", kind="NOTE", **more):
        args = {"type": kind, "ownerId": int(USER), "associations": {}, "metadata": {"body": "x"}, **more}
        return says(body_of(refused(client, store, why, "create-engagement", **args), MAKING))

    task = {"body": "x", "subject": "y", "status": "WAITING", "forObjectType": "DEAL"}
    assert no(kind="TASK", metadata=task) == no(kind="TASK", metadata={"body": "", "subject": ""}) == (
        "The company's records hold no tasks. They keep calls, emails, meetings and site visits, and on a deal the next step "
        "with its date (next_step and next_step_date).")
    assert no("api", ownerId=123351) == ("ownerId takes the id of an owner of this account, not 123351: the user id of an "
                                         "employee is no owner id.")
    for at in (10 ** 15, -10 ** 15, 10 ** 400):
        assert no("api", timestamp=at).startswith("timestamp takes milliseconds since 1970 of a day from year 1 to 9999, not ")
    assert no("api", metadata={"body": "x" * 65_537}) == "metadata.body takes at most 65,536 characters; 65,537 are given."
    people = ("The company's records hold a note on a company or on a deal, and name no contact and no ticket for it: leave "
              "contactIds and ticketIds empty.")
    assert no(associations={"contactIds": [211301]}) == no(associations={"ticketIds": [254510]}) == people
    assert no(associations={"ownerIds": [int(USER), int(OTHER)]}) == (
        "The company's records hold one owner of a note, the one in ownerId: leave ownerIds empty.")
    assert "hold one company for a note" in no(associations={"companyIds": [201201, 201202]})
    assert "hold one deal for a note" in no(associations={"dealIds": [231503, 231504]})
    assert "on the company of that deal" in no(associations={"dealIds": [231503], "companyIds": [201201]})
    text = refused(client, store, "api", "create-engagement", type="NOTE", ownerId=int(USER), metadata={"body": "x"},
                   associations={"dealIds": [5]})
    assert body_of(text, MAKING)["context"]["INVALID_OBJECT_IDS"] == ["DEAL=5 is not valid"]


def test_an_engagement_changes(client, store):
    made, message = engagement(client, "update-engagement", engagementId=302801, ownerId=int(OTHER), timestamp=0,
                               metadata={"body": "new"}, associations={"dealIds": []})
    assert message == "Successfully updated engagement 302801"
    held = store.data["sl_meeting_notes"]["MTN-2801"]
    assert (held["text"], held["written_by"], held["written_on"], held["opportunity_id"]) == (
        "new", "EMP-3353", "1970-01-01", "OPP-1661")
    assert (made["engagement"]["timestamp"], made["metadata"]) == (0, {"body": "new"})
    engagement(client, "update-engagement", engagementId=302801, metadata={"body": ""}, associations={})
    assert store.data["sl_meeting_notes"]["MTN-2801"]["text"] == ""
    for number, key in ((313001, "ACT-3001"), (313002, "ACT-3002")):
        engagement(client, "update-engagement", engagementId=number, ownerId=int(OTHER), timestamp=1802649600000, metadata={},
                   associations={})
        held = store.data["sl_activities"][key]
        assert (held["dated"], held["recorded_by"], held["kind"].endswith(", planned")) == ("2027-02-15", "EMP-3353", True)
    engagement(client, "update-engagement", engagementId=324412, timestamp=1802649600000, metadata={}, associations={})
    assert store.data["sl_calendar_meetings"]["CAL-4412"]["dated"] == "2027-02-15"
    before = whole(store)
    for number in (302801, 313001, 324412):
        engagement(client, "update-engagement", engagementId=number, metadata={}, associations={})
    assert (whole(store) == before) is True


def test_what_a_change_of_an_engagement_does_not_take(client, store):
    def no(number=302801, why="held", **more):
        args = {"engagementId": number, "associations": {}, "metadata": {}, **more}
        return says(body_of(refused(client, store, why, "update-engagement", **args), CHANGING))

    text = refused(client, store, "api", "update-engagement", engagementId=231503, metadata={}, associations={})
    assert body_of(text, CHANGING, "404 Not Found", "OBJECT_NOT_FOUND")["message"] == (
        "There is no note, call, email or meeting with the id 231503.")
    assert no(why="api", associations={"dealIds": [231503]}) == (
        "This call changes no association: leave associations empty, and use hubspot-batch-create-associations to add one.")
    assert no(metadata={"subject": "x"}) == (
        "The company's records hold one text of a note (body), and have no place for metadata.subject.")
    for number, word in ((313001, "call"), (313002, "meeting"), (324412, "meeting")):
        assert no(number, metadata={"body": "x"}) == (
            f"The company's records hold no text of a {word}, and have no place for metadata.body. A text can be "
            "written as a note.")
    assert no(why="api", metadata={"body": 5}) == "metadata.body takes a text."
    assert no(why="api", metadata={"body": "x" * 65_537}).startswith("metadata.body takes at most 65,536 characters")
    assert no(why="api", ownerId=5).startswith("ownerId takes the id of an owner of this account, not 5")
    assert no(why="api", timestamp=10 ** 15).startswith("timestamp takes milliseconds since 1970")
    assert no(324412, ownerId=int(USER)) == (
        "The company's calendar holds of the meeting 324412 only its day for this door to change (timestamp), not ownerId.")
