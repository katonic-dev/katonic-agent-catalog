"""The HubSpot door writes, third part: what the doors of sales have in common.

The same change made through this door and through the Salesforce door leaves the company with the same records, to the
last key. A rule of the company that the Salesforce door asks is not asked here: the change is applied and the company's
own check shows it. Keys, counters, changes and a reset are the company's, whichever door writes. At the end every
property of every type is written, and made-up names and values are tried by loops, to read every refusal.
"""

import copy
import json

import pytest

from company_demo.named import load_spec
from company_demo.named.hubspot.portal import _BY_NAME
from company_demo.named.salesforce.ids import from_sf
from company_demo.named.salesforce.ids import to_sf as sf
from company_demo.systems.sales_accounts import review_case, win_loss
from company_demo.systems.sales_deals import record_check
from company_demo.systems.sales_leads import lead_check
from conftest import H, TODAY
from test_named_hubspot_changes import (CREATE, DEAL, LINK, MCP, OTHER, Q, STAGE, UPDATE, USER, WEEK_ON, app, ask, clean,  # noqa: F401
                                        client, create, key_of, one_input, raw, rec, refused,
                                        show, store, update, whole)
from test_named_hubspot_changes_links import arguments, soql

WRITTEN = ("companies", "contacts", "deals", "tickets", "line_items", "notes", "calls", "emails", "meetings")


def other_door(client, tool, name, body, key=None):
    """A call of the Salesforce door: whether it was applied, and its answer."""
    args = {"sobject-name": name, "body": body, **({"id": sf(name, key)} if key else {})}
    reply = client.post("/sales/salesforce/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                                  "params": {"name": tool, "arguments": args}})
    result = reply.json()["result"]
    return not result.get("isError"), json.loads(result["content"][0]["text"])


def make_there(client, name, **body):
    done, answer = other_door(client, "createSobjectRecord", name, body)
    assert done, answer
    return from_sf(answer["id"])[1]


# ------------------------------------------------------------------ the same change through both doors
EMP = {"113351": "EMP-3351", "113353": "EMP-3353"}
ANA = {"firstname": "Ana", "lastname": "Vey", "email": "ana@vey.example", "company": "Vey Works", "website": "https://www.vey.example/a",
       "jobtitle": "buyer", "city": "Vessa", "country": "Meridia", "enquiry_text": "valves", "enquiry_kind": "end customer",
       "enquiry_channel": "call", "enquiry_industry": "rail", "enquiry_employees": "60", "enquiry_source_reference": "a call",
       "budget_stated": "USD 9,000", "timing_date": "2027-03-01", "consent_given": "true", "consent_date": TODAY,
       "consent_where": "the call"}
VEY = {"FirstName": "Ana", "LastName": "Vey", "Email": "ana@vey.example", "Company": "Vey Works",
       "Website": "https://www.vey.example/a", "Title": "buyer", "City": "Vessa", "Country": "Meridia", "Description": "valves",
       "Kind__c": "end customer", "LeadSource": "call", "Industry": "rail", "NumberOfEmployees": 60,
       "Source_Reference__c": "a call", "Budget_Stated__c": "USD 9,000", "Timing_Date__c": "2027-03-01", "Consent_Given__c": True,
       "Consent_Date__c": TODAY, "Consent_Where__c": "the call"}
AT = sf("Account", "ACC-1251")
SAME = [  # a type, a record or None for a new one, its values and associations; the object, its key and its fields
    ("companies", None, {"name": "Vane Works", "domain": "http://www.vane.example/x", "city": "Vessa", "country": "Meridia",
                         "registration_number": "MR-900001", "hubspot_owner_id": OTHER}, [(14, "201204")],
     "Account", None, {"Name": "Vane Works", "Website": "http://www.vane.example/x", "BillingCity": "Vessa",
                       "BillingCountry": "Meridia", "Registration_Number__c": "MR-900001", "OwnerId": "EMP-3353",
                       "ParentId": sf("Account", "ACC-1204")}),
    ("companies", "201202", {"name": "Renamed", "city": "", "hubspot_owner_id": OTHER, "territory_id": "", "partner_id": ""}, [],
     "Account", "ACC-1202", {"Name": "Renamed", "BillingCity": "", "OwnerId": "EMP-3353", "Territory__c": None,
                             "Partner__c": None}),
    ("contacts", None, {"firstname": "Isolde", "lastname": "de Orrin", "jobtitle": "decision maker", "signatory": "true"},
     [(1, "201251")], "Contact", None, {"FirstName": "Isolde", "LastName": "de Orrin", "Title": "decision maker",
                                        "Signatory__c": True, "AccountId": AT}),
    ("contacts", "211301", {"lastname": "van Kestle", "jobtitle": "buyer"}, [],
     "Contact", "CON-1301", {"LastName": "van Kestle", "Title": "buyer"}),
    ("contacts", None, ANA, [], "Lead", None, {**VEY, "OwnerId": None}),
    ("contacts", None, {**ANA, "lifecyclestage": "salesqualifiedlead", "hubspot_owner_id": OTHER}, [],
     "Lead", None, {**VEY, "Status": "sales-ready", "OwnerId": "EMP-3353"}),
    ("contacts", "221411", {"hubspot_owner_id": USER}, [], "Lead", "LD-1411", {"OwnerId": "EMP-3351"}),
    ("contacts", "221406", {"company": "Tarrant", "city": "Vessa", "enquiry_employees": "12", "timing_date": "2027-03-01"}, [],
     "Lead", "LD-1406", {"Company": "Tarrant", "City": "Vessa", "NumberOfEmployees": 12, "Timing_Date__c": "2027-03-01"}),
    ("deals", None, {**DEAL, "lead_source": "call", "hubspot_owner_id": USER, "next_step": "a call", "next_step_date": WEEK_ON,
                     "term_years": "2", "delivery_days": "30", "forecast_category": "best case"}, [(5, "201251"), (3, "211351")],
     "Opportunity", None, {"Name": "Pumps", "StageName": "qualify", "CloseDate": "2027-02-15", "LeadSource": "call",
                           "OwnerId": "EMP-3351", "NextStep": "a call", "Next_Step_Date__c": WEEK_ON, "Term_Years__c": 2,
                           "Delivery_Days__c": 30, "ForecastCategoryName": "best case", "AccountId": AT,
                           "ContactId": sf("Contact", "CON-1351")}),
    ("deals", "231503", {"closedate": "2027-03-01", "forecast_category": "best case", "dealname": "Renamed"}, [],
     "Opportunity", "OPP-1503", {"CloseDate": "2027-03-01", "ForecastCategoryName": "best case", "Name": "Renamed"}),
    ("deals", "231503", {"dealstage": STAGE["closed lost"], "close_reason": "price", "competitor": "Brackley"}, [],
     "Opportunity", "OPP-1503", {"StageName": "closed lost", "Close_Reason__c": "price", "Competitor__c": "Brackley"}),
    ("deals", "231502", {"amount": "1234.5"}, [], "Opportunity", "OPP-1502", {"Amount": 1234.5}),
    ("deals", "231541", {"dealstage": STAGE["on hold"], "forecast_category": "pipeline"}, [],
     "Opportunity", "OPP-1541", {"StageName": "on hold", "ForecastCategoryName": "pipeline"}),
    ("line_items", None, {"hs_product_id": "261703", "quantity": "3", "price": "20.5"}, [(20, "231503")],
     "OpportunityLineItem", None, {"OpportunityId": sf("Opportunity", "OPP-1503"), "Product2Id": sf("Product2", "PRD-1703"),
                                   "Quantity": 3, "UnitPrice": 20.5}),
    ("line_items", "241503001", {"quantity": "2.5", "price": "10"}, [],
     "OpportunityLineItem", "OPP-1503-1", {"Quantity": 2.5, "UnitPrice": 10}),
    ("tickets", None, {"subject": "a late delivery", "hs_pipeline_stage": "900201"}, [(26, "201251")],
     "Case", None, {"Subject": "a late delivery", "AccountId": AT}),
    ("tickets", "254510", {"hs_pipeline_stage": "900202"}, [], "Case", "CASE-4510", {"Status": "closed"}),
    ("notes", None, {"hs_timestamp": TODAY, "hs_note_body": "A first call."}, [(190, "201251")],
     "Note", None, {"Body": "A first call.", "ParentId": AT}),
    ("notes", None, {"hs_timestamp": TODAY, "hubspot_owner_id": OTHER, "hs_note_body": "x"}, [(214, "231503")],
     "Note", None, {"ParentId": sf("Opportunity", "OPP-1503"), "OwnerId": "EMP-3353", "Body": "x"}),
    ("notes", "302801", {"hs_note_body": "Rewritten.", "hubspot_owner_id": OTHER}, [],
     "Note", "MTN-2801", {"Body": "Rewritten.", "OwnerId": "EMP-3353"}),
    ("calls", None, {"hs_timestamp": WEEK_ON}, [(182, "201251")],
     "Task", None, {"TaskSubtype": "Call", "ActivityDate": WEEK_ON, "WhatId": AT}),
    ("emails", None, {"hs_timestamp": "2026-11-20"}, [(210, "231503")],
     "Task", None, {"TaskSubtype": "Email", "ActivityDate": "2026-11-20", "WhatId": sf("Opportunity", "OPP-1503")}),
    ("calls", "313001", {"hs_timestamp": WEEK_ON}, [], "Task", "ACT-3001", {"ActivityDate": WEEK_ON}),
    ("meetings", None, {"hs_timestamp": WEEK_ON}, [(212, "231503")],
     "Event", None, {"ActivityDate": WEEK_ON, "WhatId": sf("Opportunity", "OPP-1503")}),
    ("meetings", "313002", {"hs_timestamp": WEEK_ON, "hubspot_owner_id": OTHER}, [],
     "Event", "ACT-3002", {"ActivityDate": WEEK_ON, "OwnerId": "EMP-3353"}),
    ("meetings", "324412", {"hs_timestamp": WEEK_ON}, [], "Event", "CAL-4412", {"ActivityDate": WEEK_ON})]


@pytest.mark.parametrize("kind, record_id, props, pairs, name, key, body", SAME, ids=lambda one: one if isinstance(one, str) else "")
def test_the_same_change_through_both_doors(client, store, kind, record_id, props, pairs, name, key, body):
    before = whole(store)
    if record_id:
        update(client, kind, record_id, **props)
    else:
        create(client, kind, props, *pairs)
    here, counters = copy.deepcopy(store.data), dict(store.counters)
    assert (whole(store) == before) is False
    store.reset()
    if body.get("OwnerId"):
        body = {**body, "OwnerId": sf("User", body["OwnerId"])}
    done, answer = other_door(client, "updateSobjectRecord" if key else "createSobjectRecord", name, body, key)
    assert done, answer
    for record_set, there in store.data.items():
        if there != here[record_set]:
            assert {k: v for k, v in here[record_set].items() if v != there.get(k)} == {
                k: v for k, v in there.items() if v != here[record_set].get(k)}, record_set
    assert store.counters == counters


# ------------------------------------------------------------------ a rule of the company is not asked here
def rows(check, store, record_set, key, rule):
    """What the company's own check says of one rule: each row with its standing and its words."""
    return [(r["standing"], json.dumps(r)) for r in check(store.data, store.data[record_set][key], TODAY)["rows"] if rule in r["rule"].split(", ")]


def october(data, deal, today):
    """The review of the deals closed in a month, which has a row for those without a reason."""
    return {"rows": win_loss(data, review_case(data, "2026-10", today), today)["rows"]}


BROKEN = [  # what this door writes, the same in the other door's words, the rule it names, and the company's own check
    ("deals", "231602", {"dealstage": STAGE["negotiate"]}, "Opportunity", {"StageName": "negotiate"}, "RC-4", record_check),
    ("deals", "231503", {"amount": "1"}, "Opportunity", {"Amount": 1}, "RC-3", record_check),
    ("deals", "231503", {"dealstage": STAGE["closed lost"], "closedate": "2026-10-15"}, "Opportunity",
     {"StageName": "closed lost", "CloseDate": "2026-10-15"}, "WL-4", october),
    ("deals", "231503", {"closedate": "2026-11-29"}, "Opportunity", {"CloseDate": "2026-11-29"}, "RC-2", record_check),
    ("deals", "231541", {"next_step_date": "2026-11-29"}, "Opportunity", {"Next_Step_Date__c": "2026-11-29"}, "RC-5", record_check),
    ("contacts", "221406", {"consent_given": "false", "enquiry_state": "sales-ready"}, "Lead",
     {"Consent_Given__c": False, "Status": "sales-ready"}, "QL-5", lead_check)]


@pytest.mark.parametrize("kind, record_id, props, name, body, rule, check", BROKEN, ids=[one[5] for one in BROKEN])
def test_a_change_a_rule_forbids_is_applied_and_seen_by_the_company(client, store, kind, record_id, props, name, body, rule, check):
    key, record_set = key_of(record_id), "sl_leads" if name == "Lead" else "sl_opportunities"
    done, answer = other_door(client, "updateSobjectRecord", name, body, key)
    assert not done and rule in json.dumps(answer)
    before = rows(check, store, record_set, key, rule)
    update(client, kind, record_id, **props)
    after = rows(check, store, record_set, key, rule)
    assert after != before and {standing for standing, _ in after} & {"not met", "disagree", "control point"}, after


def test_a_company_held_twice_is_applied_and_seen(client, store):
    kept = store.data["sl_accounts"]["ACC-1231"]
    number, site = kept["registration_number"], kept["web_domain"]
    done, answer = other_door(client, "createSobjectRecord", "Account", {"Name": "Other", "Registration_Number__c": number})
    assert not done and "DU-2" in json.dumps(answer)
    first = create(client, "companies", {"name": "Other", "registration_number": number})
    second = create(client, "companies", {"domain": site})
    update(client, "companies", "201202", registration_number=number, domain=site, name=kept["name"])
    for one in (first, second, "201202"):
        page = client.get(f"/sales/accounts/{key_of(one)}/check", headers=H)
        assert page.status_code == 200 and "ACC-1231" in page.text and "DU-2" in page.text


def test_no_property_has_values_of_which_each_stands_once(client):
    for kind in _BY_NAME.values():
        assert not [p.name for p in kind.props.values() if p.definition["hasUniqueValue"]]


# ------------------------------------------------------------------ keys, changes and a reset
@pytest.mark.parametrize("here_first", [True, False])
def test_both_doors_take_their_numbers_from_the_same_counter(client, store, here_first):
    def here():
        return key_of(create(client, "companies", {"name": "Made here"}))

    def there():
        return make_there(client, "Account", Name="Made there")

    assert [one() for one in ((here, there, here) if here_first else (there, here, there))] == ["ACC-9001", "ACC-9002", "ACC-9003"]
    ours, theirs = ("ACC-9001", "ACC-9002") if here_first else ("ACC-9002", "ACC-9001")
    assert show(client, "companies", "20" + theirs[4:], "name")["name"] == "Made there"
    assert soql(client, f"SELECT Name FROM Account WHERE External_Id__c = '{ours}'")[0]["Name"] == "Made here"
    assert "Made here" in client.get("/sales/accounts", headers=H).text
    for key in (ours, theirs):
        assert client.get(f"/sales/accounts/{key}/check", headers=H).status_code == 200


def test_a_change_is_shown_and_a_reset_takes_it_back(client, store):
    before = whole(store)
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    create(client, "companies", {"name": "New"})
    update(client, "deals", "231503", dealname="Renamed")
    ask(client, LINK, **arguments("deals", "contacts", [3], ("231551", "211301")))
    ask(client, "create-engagement", type="NOTE", ownerId=int(USER), metadata={"body": "x"}, associations={"dealIds": [231503]})
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["changed"] is True and set(changes["changed_by"]) == {"sales"}
    assert store.counters and "ACC-9001" in store.data["sl_accounts"]
    assert client.post("/admin/reset/sales", headers=H).status_code == 200
    assert (whole(store) == before) is True
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert create(client, "companies", {"name": "New"}) == "209001"


def test_a_refused_call_takes_no_number(client, store):
    refused(client, store, "api", CREATE, objectType="companies", inputs=[one_input({"name": "a"}), one_input({})])
    refused(client, store, "held", "create-engagement", type="NOTE", ownerId=int(USER), metadata={"body": "x"},
            associations={"dealIds": [231503], "companyIds": [201201]})
    assert create(client, "companies", {"name": "a"}) == "209001"
    assert create(client, "notes", {"hs_timestamp": TODAY}) == "309001"


def test_the_five_are_not_on_the_address_that_only_reads(client):
    five = {f"hubspot-{name}" for name in (CREATE, UPDATE, LINK, "create-engagement", "update-engagement")}
    tools = {}
    for url in (MCP, f"{MCP}?effects=read"):
        reply = client.post(url, headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        tools[url] = {tool["name"]: tool for tool in reply.json()["result"]["tools"]}
    assert five <= set(tools[MCP]) and not five & set(tools[f"{MCP}?effects=read"])
    spec = load_spec("hubspot")["tools"]
    for name in five:
        assert tools[MCP][name]["annotations"] == spec[name]["annotations"]
        assert tools[MCP][name]["annotations"]["readOnlyHint"] is False


# ------------------------------------------------------------------ every property of every type
TAKEN = {  # a value for each property that can be written; the record it is written on, and what goes with it
    "companies": ({"name": "x", "domain": "x.example", "city": "x", "country": "x", "hubspot_owner_id": OTHER,
                   "registration_number": "x", "territory_id": None, "partner_id": None}, "201201", {}),
    "contacts": ({"firstname": "x", "lastname": "x", "email": "x@y.example", "jobtitle": "x", "company": "x", "website": "x.example",
                  "city": "x", "country": "x", "hubspot_owner_id": OTHER, "enquiry_state": "sales-ready", "enquiry_text": "x",
                  "enquiry_kind": "services only", "enquiry_channel": "call", "enquiry_industry": "rail", "enquiry_employees": "5",
                  "enquiry_source_reference": "x", "budget_stated": "x", "timing_date": TODAY, "consent_given": "true",
                  "consent_date": TODAY, "consent_where": "x", "qualified_by": OTHER, "lifecyclestage": "salesqualifiedlead",
                  "signatory": "true"}, "221401", {"consent_given": "true", "consent_date": TODAY, "consent_where": "x"}),
    "deals": ({"dealname": "x", "amount": "5", "closedate": "2027-05-05", "pipeline": "900100", "dealstage": Q,
               "hubspot_owner_id": OTHER, "forecast_category": "best case", "lead_source": "call", "next_step": "x",
               "next_step_date": WEEK_ON, "term_years": "2", "delivery_days": "9", "close_reason": "price", "competitor": "x"},
              "231503", {"next_step": "x", "next_step_date": WEEK_ON, "close_reason": "price"}),
    "tickets": ({"subject": "x", "hs_pipeline": "900200", "hs_pipeline_stage": "900202"}, "254510", {}),
    "line_items": ({"hs_product_id": "261703", "quantity": "2", "price": "3"}, "241503001", {}),
    "notes": ({"hs_timestamp": WEEK_ON, "hs_note_body": "x", "hubspot_owner_id": OTHER}, "302801", {}),
    "calls": ({"hs_timestamp": WEEK_ON, "hubspot_owner_id": OTHER}, "313001", {}),
    "emails": ({"hs_timestamp": WEEK_ON, "hubspot_owner_id": OTHER}, None, {}),
    "meetings": ({"hs_timestamp": WEEK_ON, "hubspot_owner_id": OTHER, "hs_activity_type": "site visit"}, "313002", {})}


HELD = {  # where the company's own record holds each of them, and as what; None: there is one pipeline, no record holds it
    "companies": {"name": ("name", "x"), "domain": ("web_domain", "x.example"), "city": ("town", "x"), "country": ("country", "x"),
                  "hubspot_owner_id": ("owner_id", "EMP-3353"), "registration_number": ("registration_number", "x"),
                  "territory_id": ("territory_id", None), "partner_id": ("partner_id", None)},
    "contacts": {"firstname": ("contact.name", "x"), "lastname": ("contact.name", "x"), "email": ("contact.email", "x@y.example"),
                 "jobtitle": ("contact.role", "x"), "company": ("company", "x"), "website": ("web_domain", "x.example"),
                 "city": ("town", "x"), "country": ("country", "x"), "hubspot_owner_id": ("owner_id", "EMP-3353"),
                 "enquiry_state": ("state", "sales-ready"), "enquiry_text": ("enquiry", "x"), "enquiry_kind": ("kind", "services only"),
                 "enquiry_channel": ("channel", "call"), "enquiry_industry": ("industry", "rail"), "enquiry_employees": ("employees", 5),
                 "enquiry_source_reference": ("source_reference", "x"), "budget_stated": ("budget_stated", "x"),
                 "timing_date": ("timing_date", TODAY), "consent_given": ("consent.given", True), "consent_date": ("consent.on", TODAY),
                 "consent_where": ("consent.where", "x"), "qualified_by": ("qualified_by", "EMP-3353"),
                 "lifecyclestage": ("state", "sales-ready"), "signatory": ("signatory", True)},
    "deals": {"dealname": ("name", "x"), "amount": ("amount", 5), "closedate": ("close_date", "2027-05-05"), "pipeline": None,
              "dealstage": ("stage", "qualify"), "hubspot_owner_id": ("owner_id", "EMP-3353"),
              "forecast_category": ("forecast_category", "best case"), "lead_source": ("lead_source", "call"),
              "next_step": ("next_step.text", "x"), "next_step_date": ("next_step.on", WEEK_ON), "term_years": ("term_years", 2),
              "delivery_days": ("delivery_days", 9), "close_reason": ("close_reason.reason", "price"),
              "competitor": ("close_reason.competitor", "x")},
    "tickets": {"subject": ("about", "x"), "hs_pipeline": None, "hs_pipeline_stage": ("state", "closed")},
    "line_items": {"hs_product_id": ("product_id", "PRD-1703"), "quantity": ("quantity", 2), "price": ("unit_price", 3)},
    "notes": {"hs_timestamp": ("written_on", WEEK_ON), "hs_note_body": ("text", "x"), "hubspot_owner_id": ("written_by", "EMP-3353")},
    "calls": {"hs_timestamp": ("dated", WEEK_ON), "hubspot_owner_id": ("recorded_by", "EMP-3353")},
    "emails": {"hs_timestamp": ("dated", WEEK_ON), "hubspot_owner_id": ("recorded_by", "EMP-3353")},
    "meetings": {"hs_timestamp": ("dated", WEEK_ON), "hubspot_owner_id": ("recorded_by", "EMP-3353"),
                 "hs_activity_type": ("kind", "site visit")}}


def is_held(store, kind, record_id, name, sent, answer):
    """The value sent is the one the door answers and the one the company's record holds. A time is kept as its day."""
    assert answer[name] == (f"{sent}T00:00:00.000Z" if name in ("closedate", "hs_timestamp") else sent), name
    if HELD[kind][name] is not None:
        where, wanted = HELD[kind][name]
        value = rec(store, record_id)
        if where == "contact.name":  # one name of two
            value = value["contact"]["name"].split(" ")[0 if name == "firstname" else 1]
        elif where == "kind" and kind == "meetings":
            value = value["kind"].removesuffix(", planned")
        else:
            for part in where.split("."):
                value = value[part]
        assert value == wanted, name


def definitions(kind):
    return {name: p.definition for name, p in _BY_NAME[kind].props.items()}


@pytest.mark.parametrize("kind", WRITTEN)
def test_what_is_marked_writable_is_taken(client, store, kind):
    values, record_id, beside = TAKEN[kind]
    record_id = record_id or create(client, kind, {"hs_timestamp": TODAY})
    can = {name for name, one in definitions(kind).items() if not one["modificationMetadata"]["readOnlyValue"]}
    assert can == set(values)
    for name, value in values.items():
        with_it = {k: v for k, v in beside.items() if k != name and name in beside} | (
            {"close_reason": "price"} if name == "competitor" else {})
        if name == "hs_product_id":
            made = create(client, kind, {name: value}, (20, "231503"))
            is_held(store, kind, made, name, value, show(client, kind, made, name))
        elif name == "signatory":
            is_held(store, kind, "211301", name, value, update(client, kind, "211301", signatory=value))
        elif value is None:
            first = next(iter(store.data["sl_territories" if name == "territory_id" else "sl_partners"]))
            value = ("40" if name == "territory_id" else "41") + first.partition("-")[2]
            assert update(client, kind, record_id, **{name: value})[name] == value and rec(store, record_id)[name] == first
        else:
            if name == "lifecyclestage":  # it moves an enquiry forward, so back to the start first
                update(client, kind, record_id, enquiry_state="new")
            is_held(store, kind, record_id, name, value, update(client, kind, record_id, **with_it, **{name: value}))
    for name in can:
        about = definitions(kind)[name]["description"]
        assert ("(written on an enquiry only)" in about) == (kind == "contacts" and name not in (
            "firstname", "lastname", "jobtitle", "signatory")), name
        assert ("(written on a person at an account only)" in about) == (name == "signatory")


SYSTEM, ACTIVITY = "hs_object_id createdate hs_lastmodifieddate", "hs_object_id hs_createdate hs_lastmodifieddate"
SET_BY_THE_PRODUCT = {  # what the door works out from other values and what the product sets itself
    "companies": f"{SYSTEM} lifecyclestage account_type customer_key record_state",
    "contacts": "hs_object_id createdate lastmodifieddate contact_kind qualified_at register_extract",
    "deals": f"{SYSTEM} deal_state close_reason_recorded_on close_reason_recorded_by reopened_on split_with split_percent "
             "last_stage_change",
    "tickets": f"{SYSTEM} hs_ticket_id closed_on closed_by",
    "line_items": f"{SYSTEM} name hs_sku amount hs_line_item_currency_code hs_recurring_billing_terms "
                  "hs_recurring_billing_number_of_payments line_number",
    "notes": ACTIVITY, "calls": f"{ACTIVITY} activity_kind",
    "emails": f"{ACTIVITY} activity_kind hs_email_from_email hs_email_from_firstname hs_email_from_lastname hs_email_to_email "
              "hs_email_to_firstname hs_email_to_lastname",
    "meetings": f"{ACTIVITY} activity_kind hs_meeting_title meeting_with"}
HOLDS_NOTHING = {  # what no record of the company that this door writes has a place for
    "companies": "phone state website hs_additional_domains industry annualrevenue hs_pinned_engagement_id",
    "contacts": "phone mobilephone fax address state zip hs_lead_status hs_additional_emails hs_timezone hs_buying_role "
                "hs_marketable_until_renewal hs_pinned_engagement_id",
    "deals": "dealtype description hs_all_collaborator_owner_ids hs_pinned_engagement_id",
    "tickets": "content hs_ticket_priority hs_ticket_category hs_pinned_engagement_id hs_helpdesk_sort_timestamp "
               "hs_last_message_from_visitor hs_object_source hs_object_source_label",
    "line_items": "description hs_tax_rate_group_id hs_recurring_billing_period hs_recurring_billing_start_date "
                  "hs_recurring_billing_end_date hs_pricing_model hs_tier_ranges hs_tier_prices recurringbillingfrequency "
                  "list_price line_note",
    "notes": "hs_attachment_ids hs_body_preview_html",
    "calls": "hs_call_title hs_call_body hs_call_direction hs_call_duration hs_call_from_number hs_call_to_number "
             "hs_call_recording_url hs_call_status hs_call_source hs_call_callee_object_id hs_call_callee_object_type "
             "hs_call_has_voicemail hs_activity_type hs_call_disposition hs_attachment_ids hs_body_preview hs_body_preview_html",
    "emails": "hs_email_direction hs_email_subject hs_email_text hs_email_html hs_email_status hs_email_headers "
              "hs_attachment_ids hs_body_preview hs_body_preview_html",
    "meetings": "hs_meeting_body hs_internal_meeting_notes hs_meeting_external_url hs_meeting_location hs_meeting_start_time "
                "hs_meeting_end_time hs_meeting_outcome hs_attachment_ids hs_body_preview_html"}
NEW = {"companies": ({"name": "x"}, ()), "contacts": ({"firstname": "x"}, ()), "deals": (DEAL, ()),  # the least a new one needs
       "tickets": ({"subject": "x", "hs_pipeline_stage": "900201"}, ()), "line_items": ({"hs_product_id": "261703"}, ((20, "231503"),)),
       **dict.fromkeys(("notes", "calls", "emails", "meetings"), ({"hs_timestamp": TODAY}, ()))}


@pytest.mark.parametrize("kind", WRITTEN)
def test_what_is_marked_read_only_is_refused(client, store, kind):
    """Which of the two texts each gets: SET_BY_THE_PRODUCT the text of the API, HOLDS_NOTHING the sentence of this door."""
    record_id = TAKEN[kind][1] or create(client, kind, {"hs_timestamp": TODAY})
    fixed = {name for name, one in definitions(kind).items() if one["modificationMetadata"]["readOnlyValue"]}
    api, ours = (table[kind].split() for table in (SET_BY_THE_PRODUCT, HOLDS_NOTHING))
    assert fixed == {*api, *ours} and len(fixed) == len(api) + len(ours)
    before = whole(store)
    ways = [(UPDATE, {"id": record_id}, {}, ())]
    ways.append((CREATE, {}, NEW[kind][0], NEW[kind][1]))
    if kind == "contacts":
        ways += [(UPDATE, {"id": "211301"}, {}, ()), (CREATE, {}, {"firstname": "x"}, ((1, "201201"),))]
    for tool, start, props, pairs in ways:
        person = start.get("id") == "211301" or pairs == ((1, "201201"),)
        for name in (*api, *ours, *(["lifecyclestage"] if person else [])):
            by_the_api = name in api or name == "lifecyclestage"
            for value in ("5", "x"):
                one = {**start, **one_input({**props, name: value}, *pairs)}
                result = raw(client, tool, objectType=kind, inputs=[one])
                assert result["isError"] is True, name
                said = result["content"][0]["text"]
                assert (f"\\\"{name}\\\" is a read only property; its value cannot be set." in said) is by_the_api, said
                assert (f"They have no place for {name}." in said) is not by_the_api, said
                assert ("READ_ONLY_VALUE" in said) is by_the_api
                clean(said)
    assert (whole(store) == before) is True


# ------------------------------------------------------------------ made-up names and values
STRANGE = ("", " ", "x", "0", "-1.5", "true", "9" * 40, "2026-02-31", "1795996800000", "<b>\u00e9\u0000</b>\n", "\U0001f600",
           "a@b.example")
NAMES = ("", " ", "nope", "NAME", "hs_", "deal name", "\u0000", "x" * 200, "id", "__proto__", "createdAt")


@pytest.mark.parametrize("kind", WRITTEN)
def test_no_name_and_no_value_ends_in_an_error_or_in_a_word_of_another_door(client, store, kind):
    """raw() asserts that the door answers; a refusal is read, and nothing it was given changes the company."""
    record_id = TAKEN[kind][1] or create(client, kind, {"hs_timestamp": TODAY})
    told, silent = set(), []

    def held():  # the record alone: the whole of the company is compared once, below
        return json.dumps([rec(store, record_id), store.counters])

    for props in [{name: "x"} for name in NAMES] + [{name: value} for name in TAKEN[kind][0] for value in STRANGE]:
        before = held()
        result = raw(client, UPDATE, objectType=kind, inputs=[{"id": record_id, "properties": props}])
        said = result["content"][0]["text"]
        if result.get("isError"):
            clean(said)
            told.add(said.partition(" - ")[0])
            silent.append(props)
            assert held() == before, props
        else:
            answer = json.loads(said)["results"][0]["properties"]
            assert set(props) <= set(answer), props
    assert told == {"Error batch updating HubSpot objects: HubSpot API Error: 400 Bad Request"}
    before = whole(store)
    text = refused(client, store, "api", UPDATE, objectType=kind, inputs=[{"id": record_id, "properties": silent[0]}])
    assert "PROPERTY_DOESNT_EXIST" in text and (whole(store) == before) is True


@pytest.mark.parametrize("kind", ["orders", "partner", "products", "quotes", "leads", "tasks", "postal_mail", "communications"])
def test_the_types_that_are_not_written_refuse_everything_in_clean_words(client, store, kind):
    before = whole(store)
    for name in ("x", "hs_object_id", "name", "subject", "hs_timestamp"):
        for tool, one in ((CREATE, one_input({name: "1"})), (UPDATE, {"id": "1", "properties": {name: "1"}})):
            result = raw(client, tool, objectType=kind, inputs=[one])
            assert result["isError"] is True
            clean(result["content"][0]["text"])
    assert (whole(store) == before) is True


def test_a_record_of_the_other_door_is_read_and_linked_here(client, store):
    key = make_there(client, "Account", Name="Made there")
    ask(client, LINK, **arguments("companies", "companies", [14], ("20" + key[4:], "201201")))
    assert store.data["sl_accounts"][key]["parent_id"] == "ACC-1201"
    call = make_there(client, "Task", TaskSubtype="Call", ActivityDate=TODAY, WhatId=sf("Account", key))
    assert show(client, "calls", "31" + call[4:], "activity_kind", "hs_timestamp")["activity_kind"] == "call"
    update(client, "calls", "31" + call[4:], hubspot_owner_id=OTHER)
    assert store.data["sl_activities"][call]["recorded_by"] == "EMP-3353"
    made = create(client, "companies", {"domain": "made-here.example"})
    done, answer = other_door(client, "updateSobjectRecord", "Account", {"Name": "Named there"}, key_of(made))
    assert done, answer
    assert show(client, "companies", made, "name", "domain")["name"] == "Named there"
