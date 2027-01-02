"""The org of the Salesforce door: the company's sales records as Salesforce objects, in both directions."""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from datetime import date

import pytest

from company_demo.named.salesforce import ids
from company_demo.named.salesforce.objects import (CATEGORIES, DEFAULT_USER, OBJECTS, STAGE_WORDS, CannotHold, Org,
                                                   Source, is_employee)
from company_demo.named.salesforce.schema import TYPES
from conftest import H, TODAY

DAY = date.fromisoformat(TODAY)
TABLE = ["User", "Account", "Contact", "Lead", "Opportunity", "OpportunityLineItem", "OpportunityContactRole",
         "OpportunityHistory", "Product2", "Pricebook2", "PricebookEntry", "Quote", "QuoteLineItem", "Task", "Event",
         "Note", "Case", "Order"]
READ_ONLY = {"User", "OpportunityContactRole", "OpportunityHistory", "Product2", "Pricebook2", "PricebookEntry"}
PREFIXES = {"User": "005", "Account": "001", "Contact": "003", "Lead": "00Q", "Opportunity": "006",
            "OpportunityLineItem": "00k", "OpportunityContactRole": "00K", "OpportunityHistory": "008",
            "Product2": "01t", "Pricebook2": "01s", "PricebookEntry": "01u", "Quote": "0Q0", "QuoteLineItem": "0QL",
            "Task": "00T", "Event": "00U", "Note": "002", "Case": "500", "Order": "801"}
SETS = {"User": "rg_employees", "Account": "sl_accounts", "Contact": "sl_contacts", "Lead": "sl_leads",
        "Opportunity": "sl_opportunities", "Product2": "sl_products", "PricebookEntry": "sl_price_book",
        "Quote": "sl_quotes", "Note": "sl_meeting_notes", "Case": "sl_support_cases", "Order": "sl_booked_orders",
        "Territory__c": "sl_territories", "Partner__c": "sl_partners", "Deal_Registration__c": "sl_deal_registrations",
        "Subscription__c": "sl_subscriptions", "Order_Form__c": "sl_order_forms",
        "Deal_Approval__c": "sl_deal_approvals",
        "Customer_Reference__c": "sl_references", "Reference_Request__c": "sl_reference_requests",
        "Request_Document__c": "sl_request_documents"}
WRITTEN = ["Account", "Contact", "Lead", "Opportunity", "Quote", "Task", "Event", "Note", "Case", "Order"]
A_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
A_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.000\+0000")


@pytest.fixture()
def org(store):
    return Org(store, DAY, DEFAULT_USER)


def sf(name, key):
    return ids.to_sf(name, key)


# ------------------------------------------------------------------ the schema
def test_every_object_of_the_table_is_there_with_its_prefix(org):
    assert org.names()[:len(TABLE)] == TABLE
    assert all(n.endswith("__c") for n in org.names()[len(TABLE):])
    for name in org.names():
        shape = org.sobject(name)
        assert shape.name == name and org.sobject(name.lower()) is shape
        assert shape.key_prefix == ids.PREFIXES[name]
        assert shape.custom == name.endswith("__c")
        if name in PREFIXES:
            assert shape.key_prefix == PREFIXES[name]
        assert shape.description and shape.label and shape.label_plural and shape.guidance
        assert list(shape.fields)[0] == "Id" and "External_Id__c" in shape.fields and "IsDeleted" in shape.fields
    customs = [org.sobject(n).key_prefix for n in org.names()[len(TABLE):]]
    assert customs == [f"a{i:02d}" for i in range(1, len(customs) + 1)]
    assert org.sobject("Campaign") is None


def test_fields_are_well_formed(org):
    for name in org.names():
        shape = org.sobject(name)
        rels = [f.relationship_name.lower() for f in shape.fields.values() if f.relationship_name]
        assert len(rels) == len(set(rels)), name
        for f in shape.fields.values():
            assert f.type in TYPES and f.label, f"{name}.{f.name}"
            assert (f.type == "reference") == bool(f.reference_to) == bool(f.relationship_name), f"{name}.{f.name}"
            assert (f.type == "picklist") == bool(f.picklist), f"{name}.{f.name}"
            assert all(org.sobject(t) for t in f.reference_to)
            if f.createable:
                assert shape.createable, f"{name}.{f.name}"
        for rel, child in shape.children.items():
            pointing = org.sobject(child.child).fields[child.field]
            assert rel == child.name and name in pointing.reference_to


def test_the_relationships_agents_know(org):
    for name in ("Contacts", "Opportunities", "Cases", "Orders", "ChildAccounts", "Tasks", "Events", "Notes"):
        assert org.sobject("Account").child(name), name
    for name in ("OpportunityLineItems", "OpportunityContactRoles", "OpportunityHistories", "Quotes", "Tasks", "Events",
                 "Notes"):
        assert org.sobject("Opportunity").child(name), name
    assert org.sobject("Quote").child("QuoteLineItems") and org.sobject("Product2").child("PricebookEntries")
    assert org.sobject("User").child("ManagedUsers").field == "ManagerId"
    for name, parents in {"Contact": ["Account"], "Opportunity": ["Account", "Owner"], "Account": ["Owner", "Parent"],
                          "OpportunityLineItem": ["Opportunity", "Product2"], "QuoteLineItem": ["Quote", "Product2"],
                          "PricebookEntry": ["Product2", "Pricebook2"], "OpportunityContactRole": ["Contact"],
                          "Task": ["What", "Owner"], "Event": ["What", "Owner"], "User": ["Manager"],
                          "Quote": ["CreatedBy"], "Note": ["Parent"]}.items():
        for parent in parents:
            assert org.sobject(name).parent(parent), f"{name}.{parent}"


def test_what_can_be_written_is_marked(org):
    for name in org.names():
        shape = org.sobject(name)
        read_only = name in READ_ONLY or shape.custom
        assert (shape.createable, shape.updateable, shape.deletable) == (not read_only,) * 3, name
        if read_only:
            assert not any(f.createable or f.updateable for f in shape.fields.values())
            with pytest.raises(ValueError):
                org.blank(name)
        for system in ("Id", "External_Id__c", "IsDeleted", "CreatedDate", "LastModifiedDate"):
            if system in shape.fields:
                assert not shape.fields[system].createable and not shape.fields[system].updateable
    for name, worked_out in {"Opportunity": ("IsClosed", "IsWon", "State__c"), "Contact": ("Name",),
                             "Quote": ("TotalPrice", "Discount", "AccountId"),
                             "OpportunityLineItem": ("TotalPrice",)}.items():
        for field in worked_out:
            assert not org.sobject(name).fields[field].createable
    needed = {n: {f.name for f in org.sobject(n).fields.values() if f.createable and not f.nillable} for n in WRITTEN}
    assert needed == {"Account": {"Name"}, "Contact": {"LastName", "AccountId"}, "Lead": {"LastName", "Company"},
                      "Opportunity": {"Name", "AccountId", "StageName", "CloseDate"},
                      "Quote": {"OpportunityId", "ExpirationDate"}, "Task": {"TaskSubtype", "WhatId"}, "Event": {"WhatId"},
                      "Note": {"ParentId", "Body"}, "Case": {"AccountId", "Subject"},
                      "Order": {"AccountId", "Description"}}


def test_guidance_cites_rules_the_company_has(org, store):
    held = {r["id"] for n in ("sl_rules", "sl_policy", "sl_proposal_rules") for r in store.data[n].values()}
    texts = [r["text"] for n in ("sl_rules", "sl_policy", "sl_proposal_rules") for r in store.data[n].values()]
    for name in org.names():
        said = " ".join(org.sobject(name).guidance)
        cited = set(re.findall(r"\b[A-Z]{2,3}-\d+\b", said)) - {"PB-1"}
        assert cited and cited <= held, name
        for sentence in org.sobject(name).guidance:
            assert not any(sentence.split(" (")[0] in text for text in texts)


# ------------------------------------------------------------------ the rows
def test_as_many_rows_as_the_company_holds(org, store):
    d = store.data
    opps, quotes, acts = d["sl_opportunities"].values(), d["sl_quotes"].values(), d["sl_activities"].values()
    tasks = sum(1 for a in acts if a["kind"].split(",")[0] in ("call", "email"))
    expected = {name: len(d[record_set]) for name, record_set in SETS.items()}
    expected |= {"OpportunityLineItem": sum(len(o["lines"]) for o in opps),
                 "OpportunityContactRole": sum(1 for o in opps if o["primary_contact_id"]),
                 "OpportunityHistory": sum(len(o["stage_history"]) for o in opps), "Pricebook2": 1,
                 "QuoteLineItem": sum(len(q["lines"]) for q in quotes), "Task": tasks,
                 "Event": len(acts) - tasks + len(d["sl_calendar_meetings"])}
    assert {name: len(org.rows(name)) for name in org.names()} == expected


def test_ids_go_both_ways_for_every_row(org):
    seen = set()
    for name in org.names():
        for row in org.rows(name):
            rid = row["Id"]
            assert list(row)[0] == "Id" and len(rid) == 18 and rid not in seen
            seen.add(rid)
            assert ids.from_sf(rid) == (name, row["External_Id__c"])
            assert org.key_of(name, rid) == org.key_of(name, rid[:15]) == row["External_Id__c"]
            assert org.row(name, rid) is row and org.row(name.lower(), rid[:15]) is row
    assert org.key_of("Account", sf("Contact", "CON-1301")) is None
    assert org.key_of("Account", sf("Account", "ACC-999999")) is None
    assert org.row("Account", "nothing") is None


def test_every_reference_points_at_a_row(org):
    for name in org.names():
        for f in org.sobject(name).fields.values():
            if f.type != "reference":
                continue
            for row in org.rows(name):
                if row[f.name] is not None:
                    assert any(org.row(target, row[f.name]) for target in f.reference_to), f"{name}.{f.name}"


def test_every_value_fits_its_field(org):
    fits = {"boolean": lambda v: isinstance(v, bool), "int": lambda v: type(v) is int,
            "date": lambda v: bool(A_DATE.fullmatch(v)), "datetime": lambda v: bool(A_TIME.fullmatch(v))}
    fits |= dict.fromkeys(("double", "currency", "percent"), lambda v: type(v) in (int, float))
    filled = set()
    for name in org.names():
        shape = org.sobject(name)
        for row in org.rows(name):
            assert list(row) == list(shape.fields)
            for field, value in row.items():
                f = shape.fields[field]
                if value is None:
                    assert f.nillable or (name, field) == ("Quote", "OpportunityId"), f"{name}.{field}"
                    continue
                filled.add((name, field))
                assert fits.get(f.type, lambda v: isinstance(v, str))(value), f"{name}.{field}: {value!r}"
                if f.picklist:
                    assert value in f.picklist, f"{name}.{field}: {value!r}"
    empty = {(n, f) for n in org.names() for f in org.sobject(n).fields} - filled
    # No standard field is there without a value. Two custom ones wait for an approval made by the company's operation.
    assert empty == {("Deal_Approval__c", "From_Draft_Version__c"), ("Deal_Approval__c", "Recorded_At__c")}


def leaves(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from leaves(v)
    elif isinstance(value, list):
        for v in value:
            yield from leaves(v)
    elif value is not None:
        yield value


def shown(rows, org):
    """Every value the rows show, with references as the company's keys and JSON opened."""
    out = []
    for row in rows:
        for field, value in row.items():
            if ids.is_id(value):
                out.append(ids.from_sf(value)[1])
            elif isinstance(value, str) and value[:1] in "[{":
                out += list(leaves(json.loads(value)))
            else:
                out.append(value)
                if isinstance(value, str) and A_TIME.fullmatch(value):
                    out += [value[:16], value[:10]]
    return out


@pytest.mark.parametrize("name", [*SETS, "Task", "Event"])
def test_nothing_the_company_holds_is_lost(org, store, name):
    lists = {"Opportunity": ("OpportunityLineItem", "OpportunityHistory"), "Quote": ("QuoteLineItem",)}
    for row in org.rows(name):
        key = row["External_Id__c"]
        source = org.source(name, row["Id"])
        rec = store.data[source.record_set][key]
        parts = [r for child in lists.get(name, ()) for r in org.rows(child) if row["Id"] in r.values()]
        have = Counter(map(repr, shown([row, *parts], org)))
        for value in leaves(rec):
            alternatives = {repr(value)}
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                alternatives |= {repr(float(value)), repr(int(value))}
            assert any(have[a] for a in alternatives), f"{key} holds {value!r} and no field shows it"


def test_the_mapping_reads_the_record_right(org, store):
    row = org.row("Opportunity", sf("Opportunity", "OPP-1501"))
    rec = store.data["sl_opportunities"]["OPP-1501"]
    assert (row["StageName"], row["Amount"], row["CloseDate"]) == (rec["stage"], rec["amount"], rec["close_date"])
    assert (row["IsClosed"], row["IsWon"]) == (False, False)
    assert (row["NextStep"], row["Next_Step_Date__c"]) == (rec["next_step"]["text"], rec["next_step"]["on"])
    assert row["CreatedDate"].startswith(rec["stage_history"][0]["on"])
    assert row["LastStageChangeDate"].startswith(rec["stage_history"][-1]["on"])
    for r in org.rows("Opportunity"):
        assert (r["IsClosed"], r["IsWon"]) == (r["StageName"].startswith("closed"), r["StageName"] == "closed won")
    quote = org.row("Quote", sf("Quote", "QUO-1801"))
    assert (quote["Subtotal"], quote["Discount"], quote["TotalPrice"]) == (4900.0, 5.0, 4655.0)
    entries = {r["External_Id__c"]: r["IsActive"] for r in org.rows("PricebookEntry")}
    assert (entries["PBL-1702-1"], entries["PBL-1702-2"]) == (False, True)
    assert {r["ProductCode"] for r in org.rows("Product2") if not r["IsActive"]} == {"PRD-1709"}
    planned = org.row("Event", sf("Event", "ACT-1622"))
    assert (planned["Subject"], planned["Kind__c"]) == ("Site visit, planned", "site visit, planned")
    meeting = org.row("Event", sf("Event", "CAL-4412"))
    assert (meeting["Subject"], meeting["OwnerId"]) == ("the channel for the pump houses", None)
    assert meeting["AccountId"] == sf("Account", "ACC-1242")
    note = org.row("Note", sf("Note", "MTN-2801"))
    assert (note["ParentId"], note["Account__c"]) == (sf("Opportunity", "OPP-1661"), sf("Account", "ACC-1671"))
    line = org.row("QuoteLineItem", sf("QuoteLineItem", "QUO-1806-2"))
    assert (line["UnitPrice"], line["Note__c"]) == (0.0, "evaluation units, at no charge")
    lead = org.row("Lead", sf("Lead", "LD-1402"))
    assert (lead["FirstName"], lead["LastName"], lead["Consent_Given__c"]) == ("Ansel", "Brightmore", False)


def test_the_last_stage_change_is_known_only_where_the_history_reaches_the_present_stage(org, store):
    short = 0
    for key, rec in store.data["sl_opportunities"].items():
        last, shown_ = rec["stage_history"][-1], org.row("Opportunity", sf("Opportunity", key))["LastStageChangeDate"]
        assert shown_ == (f"{last['on']}T00:00:00.000+0000" if last["stage"] == rec["stage"] else None), key
        short += shown_ is None
    assert short == 23
    store.data["sl_opportunities"]["OPP-1501"]["stage_history"] = []
    assert Org(store, DAY, DEFAULT_USER).row("Opportunity", sf("Opportunity", "OPP-1501"))["LastStageChangeDate"] is None
    assert "Null where" in org.sobject("Opportunity").fields["LastStageChangeDate"].help


def test_an_amount_of_0_is_known_when_the_deal_has_lines(store):
    deals = store.data["sl_opportunities"]
    deals["OPP-1503"]["amount"] = deals["OPP-1502"]["amount"] = 0
    assert deals["OPP-1503"]["lines"] and not deals["OPP-1502"]["lines"]
    org = Org(store, DAY, DEFAULT_USER)
    amounts = {key: org.row("Opportunity", sf("Opportunity", key))["Amount"] for key in ("OPP-1503", "OPP-1502")}
    assert amounts == {"OPP-1503": 0.0, "OPP-1502": None} and type(amounts["OPP-1503"]) is float
    for name, field, words in (("Opportunity", "Amount", ("shown as 0", "shown as null")),
                               ("Lead", "NumberOfEmployees", ("0 stands for not known", "shown as null"))):
        assert all(word in org.sobject(name).fields[field].help for word in words)


def test_the_org_sees_a_change_made_a_moment_ago(store):
    before = Org(store, DAY, DEFAULT_USER)
    assert before.row("Account", sf("Account", "ACC-1201"))["Name"] == "Pellworth Estates"
    store.data["sl_accounts"]["ACC-1201"]["name"] = "Pellworth Homes"
    del store.data["sl_leads"]["LD-1001"]
    after = Org(store, DAY, DEFAULT_USER)
    assert after.row("Account", sf("Account", "ACC-1201"))["Name"] == "Pellworth Homes"
    assert after.row("Lead", sf("Lead", "LD-1001")) is None
    assert len(after.rows("Lead")) == len(store.data["sl_leads"])
    assert before.row("Account", sf("Account", "ACC-1201"))["Name"] == "Pellworth Estates"  # kept inside that org


def test_reading_changes_nothing(org, store):
    held = copy.deepcopy(store.data)
    for name in org.names():
        org.rows(name)
    assert store.data == held


def test_drafts_saved_on_a_record_do_not_disturb_the_rows(org, store):
    store.data["sl_quotes"]["QUO-1801"]["check_drafts"] = [{"version": 1}]
    assert org.row("Quote", sf("Quote", "QUO-1801"))["Status"] == "sent"


# ------------------------------------------------------------------ who the door runs as
def test_the_user(org, store):
    owners = {o["owner_id"] for o in store.data["sl_opportunities"].values() if o["state"] == "open"}
    executives = [e for e in sorted(owners) if store.data["rg_employees"][e]["title"] == "account executive"]
    assert DEFAULT_USER == executives[0] == org.user_key
    assert is_employee(store, DEFAULT_USER)
    for wrong in ("EMP-9999", "", None, "ACC-1201", 3351):
        assert not is_employee(store, wrong)


# ------------------------------------------------------------------ the way back
def test_sources(org):
    assert org.source("Account") == Source("sl_accounts", "records")
    assert org.source("OpportunityLineItem") == Source("sl_opportunities", "lines", "lines", "Opportunity")
    assert org.source("QuoteLineItem") == Source("sl_quotes", "lines", "lines", "Quote")
    assert org.source("OpportunityHistory").list_name == "stage_history"
    assert org.source("Pricebook2") == Source("", "fixed")
    assert org.source("Event").record_set == "sl_activities"
    assert org.source("Event", sf("Event", "CAL-4412")).record_set == "sl_calendar_meetings"


def test_a_blank_record_has_the_keys_of_the_company_s_records(org, store):
    for name in WRITTEN:
        seeds = store.data[org.source(name).record_set].values()
        assert set(org.blank(name)) == set().union(*seeds), name
    assert set(org.blank("Lead")["contact"]) == {"name", "role", "email"}
    assert set(org.blank("OpportunityLineItem")) == {"product_id", "quantity", "unit_price"}
    assert set(org.blank("QuoteLineItem")) == {"product_id", "quantity", "unit_price", "list_price_written"}
    first = org.blank("Opportunity")
    first["lines"].append("x")
    assert org.blank("Opportunity")["lines"] == []  # each blank is its own


def test_every_written_field_reads_back_as_it_went_in(org, store):
    """What a row shows, put into a blank record, gives the same row: the two directions agree."""
    for name in [*WRITTEN, "OpportunityLineItem", "QuoteLineItem"]:
        fields = [f.name for f in org.sobject(name).fields.values() if f.createable]
        source = org.source(name)
        expected, made = {}, dict(store.data[source.record_set])
        for row in org.rows(name):
            key = row["External_Id__c"]
            if key.startswith("CAL-") or (name == "Quote" and row["OpportunityId"] is None):
                continue
            rec = org.blank(name)
            values = {f: row[f] for f in fields}
            org.put(name, rec, values)
            if source.kind == "lines":
                parent, place = key.rsplit("-", 1)
                assert rec == store.data[source.record_set][parent]["lines"][int(place) - 1], key
            else:
                expected[row["Id"]], made[key] = values, rec
        copied = type("Copied", (), {"data": {**store.data, source.record_set: made}})()
        back = Org(copied, DAY, DEFAULT_USER)
        for rid, values in expected.items():
            assert {f: back.row(name, rid)[f] for f in fields} == values, rid


def make(org, store, name, key, **values):
    rec = org.blank(name)
    org.put(name, rec, values)
    rec["id"] = key
    store.data[org.source(name).record_set][key] = rec
    return rec


def test_records_made_here_leave_every_read_of_the_sales_system_working(client, org, store):
    account = make(org, store, "Account", "ACC-1901", Name="Wexcombe Pools")
    make(org, store, "Account", "ACC-1902", Name="Wexcombe Baths", Website="https://www.Wexcombe.example/en?x=1",
         ParentId=sf("Account", "ACC-1901"), OwnerId=None)
    make(org, store, "Contact", "CON-1901", LastName="Orrin", AccountId=sf("Account", "ACC-1901"))
    make(org, store, "Lead", "LD-1901", LastName="Vane", Company="Vane Works")
    deal = make(org, store, "Opportunity", "OPP-1901", Name="Wexcombe Pools, valves", CloseDate="2027-01-15",
                AccountId=sf("Account", "ACC-1901"), StageName="qualify")
    quote = make(org, store, "Quote", "QUO-1901", OpportunityId=sf("Opportunity", "OPP-1901"),
                 ExpirationDate="2026-12-30")
    line = org.blank("QuoteLineItem")
    org.put("QuoteLineItem", line, {"QuoteId": sf("Quote", "QUO-1901"), "Product2Id": sf("Product2", "PRD-1703"),
                                    "Quantity": 10, "UnitPrice": 21})
    quote["lines"].append(line)
    make(org, store, "Task", "ACT-1901", TaskSubtype="Call", WhatId=sf("Opportunity", "OPP-1901"))
    make(org, store, "Event", "ACT-1902", ActivityDate="2026-12-05", WhatId=sf("Account", "ACC-1901"))
    make(org, store, "Note", "MTN-2901", ParentId=sf("Account", "ACC-1901"), Body="A first call.")
    make(org, store, "Case", "CASE-4901", AccountId=sf("Account", "ACC-1901"), Subject="a late delivery")
    make(org, store, "Order", "BKO-2901", AccountId=sf("Account", "ACC-1901"), Description="valves")
    assert account["owner_id"] == deal["owner_id"] == quote["prepared_by"] == DEFAULT_USER
    assert (quote["account_id"], quote["state"], quote["dated"]) == ("ACC-1901", "draft", TODAY)
    assert line == {"product_id": "PRD-1703", "quantity": 10, "unit_price": 21.0, "list_price_written": 21.5}
    assert store.data["sl_accounts"]["ACC-1902"]["web_domain"] == "wexcombe.example"
    assert store.data["sl_activities"]["ACT-1902"]["kind"] == "meeting, planned"

    fresh = Org(store, DAY, DEFAULT_USER)
    for name in fresh.names():
        assert fresh.rows(name)
    lead = fresh.row("Lead", sf("Lead", "LD-1901"))
    assert (lead["Industry"], lead["Email"], lead["NumberOfEmployees"], lead["Kind__c"]) == (None,) * 4

    paths = client.get("/sales/openapi.json", headers=H).json()["paths"]
    lists = [p for p, ops in paths.items() if "get" in ops and "{" not in p]
    assert {"/leads", "/accounts", "/opportunities", "/quotes"} <= set(lists)
    for path in lists:
        assert client.get(f"/sales{path}", headers=H).status_code == 200, path
    shown_ = client.get("/sales/accounts/ACC-1901/plan", headers=H)  # the plan names the account's contacts
    assert shown_.status_code == 200 and "Orrin (CON-1901)" in shown_.text
    keys = {"account_id": "ACC-1901", "lead_id": "LD-1901", "opportunity_id": "OPP-1901", "quote_id": "QUO-1901",
            "owner_id": DEFAULT_USER, "forecast_id": f"FCS-{DEFAULT_USER}-2026-Q4"}
    tried = 0
    for path, ops in paths.items():
        param = re.findall(r"{(\w+)}", path)
        if "get" in ops and param and param[0] in keys:
            answer = client.get(f"/sales{path}".replace(f"{{{param[0]}}}", keys[param[0]]), headers=H)
            # 409 is an answer too: the lead made here is not sales-ready, so it has no routing.
            assert answer.status_code == (409 if "/routing" in path else 200), path
            tried += 1
    assert tried >= 12


def test_put_changes_only_what_it_is_given(org, store):
    held = copy.deepcopy(store.data)
    rec = store.data["sl_opportunities"]["OPP-1501"]
    lines = rec["lines"]
    org.put("Opportunity", rec, {"stagename": "closed won", "Amount": 4700})
    assert (rec["stage"], rec["state"], rec["forecast_category"], rec["amount"]) == (
        "closed won", "closed won", "closed", 4700.0)
    assert rec["lines"] is lines and rec["stage_history"] == held["sl_opportunities"]["OPP-1501"]["stage_history"]
    org.put("Opportunity", rec, {"StageName": "negotiate", "ForecastCategoryName": "commit", "Amount": 4655})
    assert store.data == held


def test_names_are_split_and_joined(org, store):
    rec = org.blank("Contact")
    org.put("Contact", rec, {"FirstName": "Anna Maria", "LastName": "Kestle"})
    assert rec["name"] == "Anna Maria Kestle"
    org.put("Contact", rec, {"LastName": "Orrin"})
    assert rec["name"] == "Anna Maria Orrin"
    org.put("Contact", rec, {"FirstName": None})
    assert rec["name"] == "Orrin"
    lead = store.data["sl_leads"]["LD-1402"]
    org.put("Lead", lead, {"FirstName": "Anselm"})
    assert lead["contact"]["name"] == "Anselm Brightmore" and lead["contact"]["role"] == "buyer"


@pytest.mark.parametrize("name", ["Contact", "Lead"])
def test_a_last_name_of_several_words_stays_whole(org, store, name):
    record_set, key = {"Contact": ("sl_contacts", "CON-1301"), "Lead": ("sl_leads", "LD-1402")}[name]
    rec = store.data[record_set][key]

    def person():
        return rec["contact"] if name == "Lead" else rec

    def put(**values):
        org.put(name, rec, values)
        return held()

    def held():
        row = Org(store, DAY, DEFAULT_USER).row(name, sf(name, key))
        assert row["Name"] == person()["name"]
        return row["Name"], row["FirstName"], row["LastName"], person().get("last_name")

    assert put(FirstName="Anna", LastName="van Dyke") == ("Anna van Dyke", "Anna", "van Dyke", "van Dyke")
    assert put(FirstName="Bea") == ("Bea van Dyke", "Bea", "van Dyke", "van Dyke")
    assert put(FirstName="Bea Maria") == ("Bea Maria van Dyke", "Bea Maria", "van Dyke", "van Dyke")
    assert put(LastName="de la Cruz") == ("Bea Maria de la Cruz", "Bea Maria", "de la Cruz", "de la Cruz")
    assert put(FirstName=None) == ("de la Cruz", None, "de la Cruz", "de la Cruz")
    assert put(FirstName="Anna") == ("Anna de la Cruz", "Anna", "de la Cruz", "de la Cruz")
    assert put(LastName="Kestle") == ("Anna Kestle", "Anna", "Kestle", None) and "last_name" not in person()
    assert put(FirstName="Anna Maria", LastName="Kestle") == ("Anna Maria Kestle", "Anna Maria", "Kestle", None)
    assert put(FirstName=None) == ("Kestle", None, "Kestle", None)
    # The company's own system renames the person: the key is out of date, ignored, and gone with the next write.
    put(FirstName="Anna", LastName="van Dyke")
    person()["name"] = "Anna Orrin"
    assert held() == ("Anna Orrin", "Anna", "Orrin", "van Dyke")
    before = copy.deepcopy(rec)
    assert put(Title="buyer") == ("Anna Orrin", "Anna", "Orrin", None)
    rec.clear()
    rec.update(before)
    assert put(FirstName="Bea") == ("Bea Orrin", "Bea", "Orrin", None)
    # A word that only ends in the key is not the key.
    put(FirstName="Anna", LastName="van Dyke")
    person()["name"] = "Anna Evan Dyke"
    assert held()[1:3] == ("Anna Evan", "Dyke")


def test_the_two_dates_of_an_order(org, store):
    def shown_dates(key):
        row = Org(store, DAY, DEFAULT_USER).row("Order", sf("Order", key))
        return row["EffectiveDate"], row["CreatedDate"][:10]

    for key, rec in store.data["sl_booked_orders"].items():
        assert shown_dates(key) == (rec["booked_on"],) * 2
    rec = make(org, store, "Order", "BKO-2901", AccountId=sf("Account", "ACC-1201"), Description="v",
               EffectiveDate="2027-02-01")
    assert (rec["booked_on"], rec["starts_on"], shown_dates("BKO-2901")) == (TODAY, "2027-02-01", ("2027-02-01", TODAY))
    org.put("Order", rec, {"EffectiveDate": None})
    assert "starts_on" not in rec and shown_dates("BKO-2901") == (TODAY, TODAY)
    fields = org.sobject("Order").fields
    assert "start date" in fields["EffectiveDate"].help and "booked" in fields["CreatedDate"].help


def test_values_that_go_together(org, store):
    deal, lead = org.blank("Opportunity"), org.blank("Lead")
    for name, rec, values, field in [
            ("Opportunity", deal, {"NextStep": "call the buyer"}, "Next_Step_Date__c"),
            ("Opportunity", deal, {"Competitor__c": "Brackley Valves"}, "Close_Reason__c"),
            ("Lead", lead, {"Consent_Given__c": True}, "Consent_Date__c"),
            ("Lead", lead, {"Company": "X", "OwnerId": sf("Account", "ACC-1201")}, "OwnerId"),
            ("Opportunity", deal, {"Name": "X", "IsWon": True}, "IsWon"),
            ("Opportunity", deal, {"Nothing": 1}, "Nothing")]:
        before = copy.deepcopy(rec)
        with pytest.raises(CannotHold) as refused:
            org.put(name, rec, values)
        assert field in refused.value.fields and rec == before
    org.put("Opportunity", deal, {"NextStep": "call the buyer", "Next_Step_Date__c": "2026-12-02"})
    assert deal["next_step"] == {"text": "call the buyer", "on": "2026-12-02"}
    org.put("Opportunity", deal, {"NextStep": None})
    assert deal["next_step"] is None
    org.put("Opportunity", deal, {"Close_Reason__c": "a competitor", "Competitor__c": "Brackley Valves"})
    assert deal["close_reason"] == {"reason": "a competitor", "recorded_on": TODAY, "recorded_by": DEFAULT_USER,
                                    "competitor": "Brackley Valves"}
    org.put("Lead", lead, {"Consent_Given__c": True, "Consent_Date__c": "2026-11-30", "Consent_Where__c": "a call"})
    assert lead["consent"] == {"given": True, "on": "2026-11-30", "where": "a call"}
    org.put("Lead", lead, {"Qualified_By__c": sf("User", "EMP-3354")})
    assert (lead["qualified_by"], lead["qualified_at"]) == ("EMP-3354", f"{TODAY}T00:00")


def test_a_case_is_closed_by_the_user_on_the_company_s_date(org, store):
    case = store.data["sl_support_cases"]["CASE-4601"]
    org.put("Case", case, {"Status": "closed"})
    assert (case["state"], case["closed_on"], case["closed_by"]) == ("closed", TODAY, DEFAULT_USER)
    org.put("Case", case, {"Status": "open"})
    assert (case["state"], case["closed_on"], case["closed_by"]) == ("open", None, None)


def test_activities_and_the_calendar(org, store):
    act = store.data["sl_activities"]["ACT-1601"]
    org.put("Task", act, {"WhatId": sf("Opportunity", "OPP-1541"), "TaskSubtype": "Email"})
    assert (act["opportunity_id"], act["account_id"], act["kind"]) == ("OPP-1541", "ACC-1251", "email")
    org.put("Task", act, {"WhatId": None, "ActivityDate": "2026-12-04"})
    assert (act["opportunity_id"], act["account_id"], act["kind"]) == (None, None, "email, planned")
    assert Org(store, DAY, DEFAULT_USER).row("Task", sf("Task", "ACT-1601"))["Status"] == "Not Started"
    meeting = store.data["sl_calendar_meetings"]["CAL-4412"]
    keys = set(meeting)
    org.put("Event", meeting, {"ActivityDate": "2026-11-27", "WhatId": sf("Opportunity", "OPP-1501")})
    assert (meeting["dated"], meeting["opportunity_id"], set(meeting)) == ("2026-11-27", "OPP-1501", keys)
    for values in ({"OwnerId": sf("User", "EMP-3351")}, {"Kind__c": "meeting"}, {"WhatId": sf("Account", "ACC-1201")}):
        with pytest.raises(CannotHold):
            org.put("Event", meeting, values)
    assert set(meeting) == keys


def test_the_list_price_follows_the_quote_s_date(org, store):
    for quote, price in (("QUO-1831", 74.0), ("QUO-1801", 78.0)):  # PRD-1702 changed its price 15 days ago
        line = org.blank("QuoteLineItem")
        org.put("QuoteLineItem", line, {"QuoteId": sf("Quote", quote), "Product2Id": sf("Product2", "PRD-1702"),
                                        "Quantity": 1.0, "UnitPrice": 70})
        assert line["list_price_written"] == price and line["quantity"] == 1
    org.put("QuoteLineItem", line, {"ListPrice": 80, "Note__c": "agreed by telephone"})
    assert (line["list_price_written"], line["note"]) == (80.0, "agreed by telephone")
    org.put("QuoteLineItem", line, {"Note__c": None})
    assert "note" not in line


def test_the_words_of_the_company_are_listed(store):
    opps = store.data["sl_opportunities"].values()
    assert {o["stage"] for o in opps} == set(STAGE_WORDS)
    assert {o["forecast_category"] for o in opps} == set(CATEGORIES)


def test_each_field_is_declared_once():
    for decl in OBJECTS:
        names = [f.name for f in decl.fields]
        assert len(names) == len(set(names)), decl.name
        for f in decl.fields:
            assert not f.write or f.put or isinstance(f.get, str), f"{decl.name}.{f.name} has no way back"
            assert not f.write or decl.new is not None, decl.name
