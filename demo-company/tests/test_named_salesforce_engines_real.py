"""The query engine and the search engine of the Salesforce door on the company's real records.

The queries and searches are the ones an agent working in sales would send. What each must give is worked out here
from the company's own records in store.data, by plain Python and not through the org, so that the two ways check each
other. The company's date is 2026-11-30, a Monday.
"""

from __future__ import annotations

import copy
import re
from collections import Counter
from datetime import date

import pytest

from company_demo.app import create_app
from company_demo.named.salesforce import ids
from company_demo.named.salesforce.objects import DEFAULT_USER, Org
from company_demo.named.salesforce.soql import QueryError, run_query
from company_demo.named.salesforce.sosl import run_search
from conftest import TODAY, make_env

SETS = {"User": "rg_employees", "Account": "sl_accounts", "Contact": "sl_contacts", "Lead": "sl_leads",
        "Opportunity": "sl_opportunities", "Product2": "sl_products", "PricebookEntry": "sl_price_book",
        "Quote": "sl_quotes", "Note": "sl_meeting_notes", "Case": "sl_support_cases", "Order": "sl_booked_orders",
        "Territory__c": "sl_territories", "Partner__c": "sl_partners", "Deal_Registration__c": "sl_deal_registrations",
        "Subscription__c": "sl_subscriptions", "Order_Form__c": "sl_order_forms", "Deal_Approval__c": "sl_deal_approvals",
        "Customer_Reference__c": "sl_references", "Reference_Request__c": "sl_reference_requests",
        "Request_Document__c": "sl_request_documents"}
OBJECTS = [*SETS, "OpportunityLineItem", "OpportunityContactRole", "OpportunityHistory", "Pricebook2", "QuoteLineItem",
           "Task", "Event"]


@pytest.fixture(scope="module")
def books():
    """One store for the whole file: nothing here changes a record, and the last test of the file checks that."""
    store = create_app(make_env()).state.ctx.store
    return store, copy.deepcopy(store.data)


@pytest.fixture()
def org(books):
    return Org(books[0], date.fromisoformat(TODAY), DEFAULT_USER)


@pytest.fixture()
def d(books):
    return books[0].data


def soql(org, text):
    answer = run_query(org, text)
    assert answer["done"] is True and answer["totalSize"] == len(answer["records"])
    return answer["records"]


def keys(records):
    return [r["External_Id__c"] for r in records]


def bare(record):
    """A record without its attributes, and so for the records inside it."""
    if isinstance(record, list):
        return [bare(r) for r in record]
    if isinstance(record, dict):
        return {k: bare(v) for k, v in record.items() if k != "attributes"}
    return record


def is_open(deal):
    return deal["state"] == "open"


def is_task(a):
    return a["kind"].split(",")[0] in ("call", "email")


def held(d, name):
    """The company's records behind an object: key -> record."""
    if name == "Task":
        return {k: a for k, a in d["sl_activities"].items() if is_task(a)}
    if name == "Event":
        return {**{k: a for k, a in d["sl_activities"].items() if not is_task(a)}, **d["sl_calendar_meetings"]}
    return d[SETS[name]]


def owner(d, r):
    return d["rg_employees"].get(r["owner_id"]) or {}


def deal_of(d, r):
    return d["sl_opportunities"].get(r.get("opportunity_id")) or {}


def firm_of(d, r):
    return d["sl_accounts"].get(r.get("account_id")) or {}


def deals_of(d, account):
    return [o for o in d["sl_opportunities"].values() if o["account_id"] == account]


def price(d, product, on=TODAY):
    return next(p["list_price"] for p in d["sl_price_book"].values() if p["product_id"] == product and
                p["valid_from"] <= on and (p["valid_to"] is None or p["valid_to"] >= on))


def discount(d, quote):
    whole = sum(line["quantity"] * price(d, line["product_id"], quote["dated"]) for line in quote["lines"])
    return 100 * (1 - sum(line["quantity"] * line["unit_price"] for line in quote["lines"]) / whole)


# ---------------------------------------------------------------- one object, filtered

# object, what follows FROM, and whether a record of the company belongs in the answer
FILTERS = [
    # the pipeline
    ("Opportunity", "WHERE IsClosed = false AND OwnerId = '{EMP-3351}'",
     lambda d, r: is_open(r) and r["owner_id"] == "EMP-3351"),
    ("Opportunity", "WHERE CloseDate = THIS_QUARTER AND IsClosed = false",
     lambda d, r: is_open(r) and "2026-10-01" <= r["close_date"] <= "2026-12-31"),
    ("Opportunity", "WHERE CloseDate = NEXT_QUARTER", lambda d, r: "2027-01-01" <= r["close_date"] <= "2027-03-31"),
    ("Opportunity", "WHERE CloseDate = THIS_WEEK AND IsClosed = false",
     lambda d, r: is_open(r) and "2026-11-29" <= r["close_date"] <= "2026-12-05"),
    ("Opportunity", "WHERE CloseDate < TODAY AND IsClosed = false", lambda d, r: is_open(r) and r["close_date"] < TODAY),
    ("Opportunity", "WHERE CloseDate = NEXT_N_DAYS:20 AND StageName = 'negotiate'",
     lambda d, r: r["stage"] == "negotiate" and "2026-12-01" <= r["close_date"] <= "2026-12-20"),
    ("Opportunity", "WHERE Amount >= 40000 AND IsClosed = false", lambda d, r: is_open(r) and r["amount"] >= 40000),
    ("Opportunity", "WHERE (StageName = 'propose' OR StageName = 'qualify') AND Amount < 10000",
     lambda d, r: r["stage"] in ("propose", "qualify") and r["amount"] < 10000),
    ("Opportunity", "WHERE ForecastCategoryName IN ('commit', 'best case')",
     lambda d, r: r["forecast_category"] in ("commit", "best case")),
    ("Opportunity", "WHERE StageName = 'On Hold'", lambda d, r: r["stage"] == "on hold"),
    ("Opportunity", "WHERE IsClosed = false AND NextStep = null", lambda d, r: is_open(r) and not r.get("next_step")),
    ("Opportunity", "WHERE Next_Step_Date__c <= NEXT_N_DAYS:3",
     lambda d, r: bool(r.get("next_step")) and r["next_step"]["on"] <= "2026-12-03"),
    ("Opportunity", "WHERE IsWon = true AND CALENDAR_YEAR(CloseDate) = 2026",
     lambda d, r: r["state"] == "closed won" and r["close_date"][:4] == "2026"),
    ("Opportunity", "WHERE IsClosed = true AND Close_Reason__c = null",
     lambda d, r: not is_open(r) and not (r.get("close_reason") or {}).get("reason")),
    ("Opportunity", "WHERE Close_Reason__c != 'price' AND IsWon = false AND IsClosed = true",
     lambda d, r: r["state"] == "closed lost" and (r.get("close_reason") or {}).get("reason") != "price"),
    ("Opportunity", "WHERE LeadSource = 'trade show'", lambda d, r: r["lead_source"] == "trade show"),
    ("Opportunity", "WHERE ContactId = null AND IsClosed = false",
     lambda d, r: is_open(r) and not r["primary_contact_id"]),
    ("Opportunity", "WHERE Account.Name LIKE 'hexworthy%'",
     lambda d, r: firm_of(d, r)["name"].startswith("Hexworthy")),
    ("Opportunity", "WHERE Account.Owner.ManagerId = '{EMP-3039}' AND IsClosed = false",
     lambda d, r: is_open(r) and owner(d, firm_of(d, r)).get("manager_id") == "EMP-3039"),
    ("Opportunity", "WHERE LastStageChangeDate < LAST_N_DAYS:30 AND IsClosed = false",
     lambda d, r: is_open(r) and r["stage_history"][-1]["stage"] == r["stage"]
     and r["stage_history"][-1]["on"] < "2026-10-31"),
    ("Opportunity", "WHERE LastStageChangeDate = null",  # the history stops short of the present stage
     lambda d, r: r["stage_history"][-1]["stage"] != r["stage"]),
    ("Opportunity", "WHERE Id IN (SELECT OpportunityId FROM Quote WHERE Status = 'accepted') AND IsClosed = false",
     lambda d, r: is_open(r) and any(q["opportunity_id"] == r["id"] and q["state"] == "accepted"
                                     for q in d["sl_quotes"].values())),
    ("Opportunity", "WHERE IsClosed = false AND Id NOT IN (SELECT OpportunityId FROM Quote)",
     lambda d, r: is_open(r) and all(q["opportunity_id"] != r["id"] for q in d["sl_quotes"].values())),
    ("Opportunity", "WHERE Id IN (SELECT OpportunityId FROM OpportunityLineItem WHERE Product2.Name LIKE '%valve%')",
     lambda d, r: any("valve" in d["sl_products"][line["product_id"]]["item"] for line in r["lines"])),
    # accounts
    ("Account", "WHERE OwnerId = null", lambda d, r: not r["owner_id"]),
    ("Account", "WHERE Type != 'prospect'", lambda d, r: bool(r["customer_id"])),
    ("Account", "WHERE BillingCountry = 'ostrenia'", lambda d, r: r["country"] == "Ostrenia"),
    ("Account", "WHERE Website = 'pellworth-estates.example'",
     lambda d, r: r["web_domain"] == "pellworth-estates.example"),
    ("Account", "WHERE Name LIKE '%water%' OR Name LIKE '%marin%'",
     lambda d, r: "water" in r["name"].lower() or "marin" in r["name"].lower()),
    ("Account", "WHERE CreatedDate = LAST_N_DAYS:7", lambda d, r: "2026-11-23" <= r["created_on"] <= TODAY),
    ("Account", "WHERE Parent.Name = 'Linthorpe Care Homes'",
     lambda d, r: bool(r["parent_id"]) and d["sl_accounts"][r["parent_id"]]["name"] == "Linthorpe Care Homes"),
    ("Account", "WHERE Owner.Manager.Name != 'nobody' AND Owner.IsActive = false", lambda d, r: not r["owner_id"]),
    ("Account", "WHERE Id IN (SELECT AccountId FROM Opportunity WHERE IsClosed = false)",
     lambda d, r: any(map(is_open, deals_of(d, r["id"])))),
    ("Account", "WHERE Id NOT IN (SELECT AccountId FROM Opportunity WHERE IsClosed = false)",
     lambda d, r: not any(map(is_open, deals_of(d, r["id"])))),
    ("Account", "WHERE Id NOT IN (SELECT AccountId FROM Opportunity) AND Id NOT IN (SELECT AccountId FROM Contact)",
     lambda d, r: not deals_of(d, r["id"]) and all(c["account_id"] != r["id"] for c in d["sl_contacts"].values())),
    # contacts
    ("Contact", "WHERE Account.Name = 'Harrowgate Leisure Trust'", lambda d, r: r["account_id"] == "ACC-1601"),
    ("Contact", "WHERE Signatory__c = true", lambda d, r: r["signatory"]),
    ("Contact", "WHERE Title LIKE '%manager' AND LastName != 'Kemp'",
     lambda d, r: r["role"].endswith("manager") and not r["name"].endswith(" Kemp")),
    ("Contact", "WHERE AccountId IN (SELECT AccountId FROM Case WHERE Status = 'open') AND Title = 'decision maker'",
     lambda d, r: r["role"] == "decision maker" and any(
         c["account_id"] == r["account_id"] and c["state"] == "open" for c in d["sl_support_cases"].values())),
    # leads
    ("Lead", "WHERE Status = 'new'", lambda d, r: r["state"] == "new"),
    ("Lead", "WHERE Status != 'with owner' AND LeadSource = 'web form'",
     lambda d, r: r["state"] != "with owner" and r["channel"] == "web form"),
    ("Lead", "WHERE Consent_Given__c = false", lambda d, r: not (r["consent"] or {}).get("given")),
    ("Lead", "WHERE Country NOT IN ('Meridia', 'Ostrenia')", lambda d, r: r["country"] == "Calvaro"),
    ("Lead", "WHERE NumberOfEmployees > 100 AND Industry LIKE '%services%'",
     lambda d, r: r["employees"] > 100 and "services" in r["industry"]),
    ("Lead", "WHERE CreatedDate = LAST_WEEK", lambda d, r: "2026-11-22" <= r["received_at"][:10] <= "2026-11-28"),
    ("Lead", "WHERE OwnerId = null", lambda d, r: not r["owner_id"]),
    ("Lead", "WHERE CreatedDate >= 2026-11-26T12:00:00+02:00", lambda d, r: r["received_at"] >= "2026-11-26T10:00"),
    # activities
    ("Task", "WHERE ActivityDate = LAST_N_DAYS:30 AND OwnerId = '{EMP-3352}'",
     lambda d, r: r["recorded_by"] == "EMP-3352" and "2026-10-31" <= r["dated"] <= TODAY),
    ("Task", "WHERE TaskSubtype = 'Email'", lambda d, r: r["kind"].startswith("email")),
    ("Task", "WHERE What.Type = 'Account'", lambda d, r: not r["opportunity_id"]),
    ("Task", "WHERE What.Name LIKE '%brackets%'", lambda d, r: "brackets" in deal_of(d, r).get("name", "")),
    ("Event", "WHERE ActivityDate > TODAY", lambda d, r: r["dated"] > TODAY),
    ("Event", "WHERE ActivityDate = LAST_90_DAYS AND What.Type = 'Opportunity'",
     lambda d, r: "2026-09-01" <= r["dated"] <= TODAY and bool(r["opportunity_id"])),
    ("Event", "WHERE WhatId IN (SELECT Id FROM Opportunity WHERE OwnerId = '{EMP-3352}')",
     lambda d, r: deal_of(d, r).get("owner_id") == "EMP-3352"),
    ("Note", "WHERE Parent.Name LIKE '%Cross%'", lambda d, r: "Cross" in (deal_of(d, r) or firm_of(d, r))["name"]),
    # cases and orders
    ("Case", "WHERE IsClosed = false AND Account.Name LIKE 'Penhallow%'",
     lambda d, r: r["state"] == "open" and r["account_id"] == "ACC-1603"),
    ("Case", "WHERE ClosedDate != null", lambda d, r: bool(r.get("closed_on"))),
    ("Order", "WHERE EffectiveDate = THIS_YEAR AND TotalAmount > 10000",
     lambda d, r: r["booked_on"][:4] == "2026" and (r["amount"] or 0) > 10000),
    ("Order", "WHERE TotalAmount = null", lambda d, r: r["amount"] is None),
    # quotes and prices
    ("Quote", "WHERE ExpirationDate = NEXT_N_DAYS:21 AND Status = 'sent'",
     lambda d, r: r["state"] == "sent" and "2026-12-01" <= r["valid_until"] <= "2026-12-21"),
    ("Quote", "WHERE ExpirationDate <= TODAY", lambda d, r: r["valid_until"] <= TODAY),
    ("Quote", "WHERE OpportunityId = null", lambda d, r: not r["opportunity_id"]),
    ("Quote", "WHERE Discount > 5", lambda d, r: round(discount(d, r), 1) > 5),
    ("Quote", "WHERE CreatedBy.Name = 'Dorian Halsey'",
     lambda d, r: d["rg_employees"][r["prepared_by"]]["name"] == "Dorian Halsey"),
    ("Quote", "WHERE Id NOT IN (SELECT Quote__c FROM Deal_Approval__c) AND Status = 'accepted'",
     lambda d, r: r["state"] == "accepted" and all(a["quote_id"] != r["id"] for a in d["sl_deal_approvals"].values())),
    ("PricebookEntry", "WHERE Product2.ProductCode = 'PRD-1702' AND IsActive = true",
     lambda d, r: r["product_id"] == "PRD-1702" and r["valid_to"] is None),
    ("PricebookEntry", "WHERE Valid_To__c < TODAY", lambda d, r: bool(r["valid_to"]) and r["valid_to"] < TODAY),
    ("Product2", "WHERE IsActive = false", lambda d, r: bool(r["discontinued_from"]) and r["discontinued_from"] <= TODAY),
    ("Product2", "WHERE Family = 'service' AND Cost__c < 1000", lambda d, r: r["kind"] == "service" and r["cost"] < 1000),
    # people
    ("User", "WHERE ManagerId = '{EMP-3039}'", lambda d, r: r["manager_id"] == "EMP-3039"),
    ("User", "WHERE Department = 'Sales' AND Title LIKE '%manager%'",
     lambda d, r: r["department_id"] == "DEP-20" and "manager" in r["title"]),
    ("User", "WHERE Id IN (SELECT OwnerId FROM Opportunity WHERE IsClosed = false)",
     lambda d, r: any(is_open(o) and o["owner_id"] == r["id"] for o in d["sl_opportunities"].values())),
    # the custom objects
    ("Subscription__c", "WHERE Term_End__c = NEXT_N_DAYS:90",
     lambda d, r: "2026-12-01" <= r["term_end"] <= "2027-02-28"),
    ("Partner__c", "WHERE Tier__c = 'gold'", lambda d, r: r["tier"] == "gold"),
    ("Deal_Registration__c", "WHERE Status__c = 'submitted' AND Partner__r.Tier__c = 'silver'",
     lambda d, r: r["state"] == "submitted" and d["sl_partners"][r["partner_id"]]["tier"] == "silver"),
    ("Order_Form__c", "WHERE Quote__r.Status = 'accepted' AND Signed_By__r.Signatory__c = true",
     lambda d, r: d["sl_quotes"][r["quote_id"]]["state"] == "accepted" and
     d["sl_contacts"][r["signed_by_contact_id"]]["signatory"]),
    ("Deal_Approval__c", "WHERE Discount_Percent__c > 10", lambda d, r: r["discount_percent"] > 10),
    ("Customer_Reference__c", "WHERE Consent_Ends_On__c >= TODAY", lambda d, r: r["consent"]["ends_on"] >= TODAY),
    ("Reference_Request__c", "WHERE Kind__c != 'case study'", lambda d, r: r["kind"] != "case study"),
    ("Request_Document__c", "WHERE Opportunity__r.Account.Name LIKE '%Housing'",
     lambda d, r: firm_of(d, deal_of(d, r))["name"].endswith("Housing")),
    ("Territory__c", "WHERE Region__c = 'Meridia' AND Name LIKE '%Moor'", lambda d, r: r["name"].endswith("Moor")),
]


def with_ids(text):
    """{ACC-1201} in a query stands for the id of that record."""
    names = {"EMP": "User", "ACC": "Account"}
    return re.sub(r"\{([A-Z]+)-(\d+)\}", lambda m: ids.to_sf(names[m[1]], f"{m[1]}-{m[2]}"), text)


@pytest.mark.parametrize("name, tail, belongs", FILTERS, ids=[f"{name} {tail}" for name, tail, _ in FILTERS])
def test_a_filter_gives_the_companys_records(org, d, name, tail, belongs):
    expected = [key for key, record in held(d, name).items() if belongs(d, record)]
    assert expected, "the case tries nothing"
    assert len(expected) < len(held(d, name)), "the case leaves nothing out"
    text = f"SELECT Id, External_Id__c FROM {name} {with_ids(tail)}"
    assert sorted(keys(soql(org, text))) == sorted(expected)
    assert run_query(org, f"SELECT COUNT() FROM {name} {with_ids(tail)}")["totalSize"] == len(expected)


# ---------------------------------------------------------------- fields, order, parents and children

def test_the_largest_open_deals_first(org, d):
    deals = sorted((o for o in d["sl_opportunities"].values() if is_open(o)), key=lambda o: (-o["amount"], o["name"]))
    got = soql(org, "SELECT Name, Amount, StageName, CloseDate, Account.Name, Owner.Name FROM Opportunity "
                    "WHERE IsClosed = false ORDER BY Amount DESC, Name LIMIT 10")
    assert bare(got) == [{"Name": o["name"], "Amount": o["amount"], "StageName": o["stage"], "CloseDate": o["close_date"],
                          "Account": {"Name": firm_of(d, o)["name"]}, "Owner": {"Name": owner(d, o)["name"]}}
                         for o in deals[:10]]


def test_deals_page_by_page(org, d):
    every = sorted(d["sl_opportunities"], key=lambda key: (d["sl_opportunities"][key]["close_date"], key))
    pages = [keys(soql(org, "SELECT External_Id__c FROM Opportunity ORDER BY CloseDate, External_Id__c "
                            f"LIMIT 20 OFFSET {start}")) for start in (0, 20, 40, 60)]
    assert sum(pages, []) == every and len(pages[2]) == len(every) - 40 and pages[3] == []


def test_accounts_without_an_owner_come_last_when_asked(org, d):
    firms = d["sl_accounts"]
    expected = sorted(firms, key=lambda k: (not firms[k]["owner_id"], owner(d, firms[k]).get("name", "").lower(), k))
    assert keys(soql(org, "SELECT External_Id__c FROM Account ORDER BY Owner.Name NULLS LAST, External_Id__c")) == expected


def test_stages_are_sorted_in_the_order_a_deal_passes_them(org, d):
    order = ["qualify", "propose", "negotiate", "on hold", "closed won", "closed lost"]
    expected = sorted(d["sl_opportunities"], key=lambda k: (order.index(d["sl_opportunities"][k]["stage"]), k))
    assert keys(soql(org, "SELECT External_Id__c FROM Opportunity ORDER BY StageName, External_Id__c")) == expected


def test_the_lines_of_a_quote_with_their_product_names(org, d):
    quote = d["sl_quotes"]["QUO-1801"]
    assert len(quote["lines"]) > 1
    got = soql(org, "SELECT LineNumber, Product2.Name, Quantity, UnitPrice, TotalPrice, Quote.Opportunity.Account.Name "
                    "FROM QuoteLineItem WHERE Quote.QuoteNumber = 'QUO-1801' ORDER BY LineNumber")
    assert bare(got) == [
        {"LineNumber": str(n), "Product2": {"Name": d["sl_products"][x["product_id"]]["item"]},
         "Quantity": x["quantity"], "UnitPrice": x["unit_price"],
         "TotalPrice": pytest.approx(x["quantity"] * x["unit_price"]),
         "Quote": {"Opportunity": {"Account": {"Name": firm_of(d, deal_of(d, quote))["name"]}}}}
        for n, x in enumerate(quote["lines"], 1)]


def test_quote_lines_sold_below_ten_units(org, d):
    expected = sorted(f"{q['id']}-{n}" for q in d["sl_quotes"].values() for n, x in enumerate(q["lines"], 1)
                      if x["quantity"] < 10)
    assert expected and sorted(keys(soql(org, "SELECT External_Id__c FROM QuoteLineItem WHERE Quantity < 10"))) == expected


def test_a_path_of_five_parents(org, d):
    got = soql(org, "SELECT External_Id__c, Quote.Opportunity.Account.Owner.Manager.Name FROM QuoteLineItem "
                    "WHERE Quote.Opportunity.Account.Owner.Manager.Name != null")
    expected = {}
    for quote in d["sl_quotes"].values():
        boss = owner(d, firm_of(d, deal_of(d, quote)) or {"owner_id": None}).get("manager_id")
        if boss:
            expected.update({f"{quote['id']}-{n}": d["rg_employees"][boss]["name"]
                             for n in range(1, len(quote["lines"]) + 1)})
    assert expected and {r["External_Id__c"]: r["Quote"]["Opportunity"]["Account"]["Owner"]["Manager"]["Name"]
                         for r in got} == expected


def test_an_account_with_its_contacts_deals_and_cases(org, d):
    got = soql(org, "SELECT Name, (SELECT Name, Title FROM Contacts ORDER BY Name), (SELECT Name FROM Opportunities "
                    "WHERE IsWon = true ORDER BY CloseDate DESC LIMIT 1), (SELECT CaseNumber FROM Cases WHERE Status = "
                    "'open' ORDER BY CaseNumber) FROM Account")
    firms = d["sl_accounts"]
    assert len(got) == len(firms) and any(r["Contacts"] and r["Cases"] for r in got)
    for r, (key, firm) in zip(got, firms.items()):
        people = sorted((c["name"], c["role"]) for c in d["sl_contacts"].values() if c["account_id"] == key)
        won = sorted((o for o in deals_of(d, key) if o["state"] == "closed won"), key=lambda o: o["close_date"])
        cases = sorted(k for k, c in d["sl_support_cases"].items() if c["account_id"] == key and c["state"] == "open")
        assert r["Name"] == firm["name"]
        assert [(c["Name"], c["Title"]) for c in (r["Contacts"] or {"records": []})["records"]] == people
        assert [o["Name"] for o in (r["Opportunities"] or {"records": []})["records"]] == [o["name"] for o in won[-1:]]
        assert [c["CaseNumber"] for c in (r["Cases"] or {"records": []})["records"]] == cases


def test_five_levels_from_an_account_down_to_the_lines_of_its_quotes(org, d):
    """Accounts, their deals, the deals' quotes and the quotes' lines, and one level above for the parent account."""
    lines = "SELECT Quantity, Product2.Name FROM QuoteLineItems"
    quotes = f"SELECT Name, ({lines}) FROM Quotes ORDER BY Name"
    deals = f"SELECT Name, ({quotes}) FROM Opportunities ORDER BY Name"
    accounts = f"SELECT Name, ({deals}) FROM ChildAccounts"
    got = soql(org, f"SELECT Name, ({accounts}), ({deals}) FROM Account")
    seen = 0
    for r, key in zip(got, d["sl_accounts"]):
        mine = sorted(deals_of(d, key), key=lambda o: o["name"].lower())
        assert [o["Name"] for o in (r["Opportunities"] or {"records": []})["records"]] == [o["name"] for o in mine]
        for shown, deal in zip((r["Opportunities"] or {"records": []})["records"], mine):
            made = sorted(q["id"] for q in d["sl_quotes"].values() if q["opportunity_id"] == deal["id"])
            assert [q["Name"] for q in (shown["Quotes"] or {"records": []})["records"]] == made
            for quote in (shown["Quotes"] or {"records": []})["records"]:
                seen += 1
                assert [(x["Quantity"], x["Product2"]["Name"]) for x in quote["QuoteLineItems"]["records"]] == [
                    (x["quantity"], d["sl_products"][x["product_id"]]["item"])
                    for x in d["sl_quotes"][quote["Name"]]["lines"]]
    assert seen == sum(1 for q in d["sl_quotes"].values() if q["opportunity_id"])
    children = {r["Name"]: [c["Name"] for c in r["ChildAccounts"]["records"]] for r in got if r["ChildAccounts"]}
    expected: dict = {}
    for firm in d["sl_accounts"].values():
        if firm["parent_id"]:
            expected.setdefault(d["sl_accounts"][firm["parent_id"]]["name"], []).append(firm["name"])
    assert children == expected != {}


def test_who_manages_whom_five_levels_deep(org, d):
    text = "SELECT Name FROM ManagedUsers ORDER BY Name"
    for _ in range(3):
        text = f"SELECT Name, ({text}) FROM ManagedUsers ORDER BY Name"
    got = soql(org, f"SELECT Name, ({text}) FROM User WHERE ManagerId = null ORDER BY Name")

    def under(boss, levels):
        out = [e for e in d["rg_employees"].values() if e["manager_id"] == boss]
        return [(e["name"], under(e["id"], levels - 1) if levels > 1 else []) for e in sorted(out, key=lambda e: e["name"])]

    def shown(records):
        return [(r["Name"], shown((r.get("ManagedUsers") or {"records": []})["records"])) for r in records]

    assert shown(got) == under(None, 5) != []


def test_what_an_activity_is_about(org, d):
    for name in ("Task", "Event"):
        got = soql(org, f"SELECT External_Id__c, What.Name, What.Type, What.Id, Owner.Name FROM {name}")
        assert len(got) == len(held(d, name))
        for r in got:
            record = held(d, name)[r["External_Id__c"]]
            about = deal_of(d, record) or firm_of(d, record)
            kind = "Opportunity" if about["id"].startswith("OPP") else "Account"
            assert bare(r["What"]) == {"Name": about["name"], "Type": kind, "Id": ids.to_sf(kind, about["id"])}
            assert r["What"]["attributes"] == {
                "type": "Name", "url": f"/services/data/v67.0/sobjects/{kind}/{ids.to_sf(kind, about['id'])}"}
            who = d["rg_employees"].get(record.get("recorded_by"))
            assert bare(r["Owner"]) == (who and {"Name": who["name"]})


def test_the_stages_a_deal_went_through(org, d):
    got = soql(org, "SELECT StageName, CreatedDate FROM OpportunityHistory WHERE Opportunity.Name = 'Kettleby Homes, fittings for "
                    "phase 2' ORDER BY CreatedDate")
    assert [(r["StageName"], r["CreatedDate"][:10]) for r in got] == [
        (s["stage"], s["on"]) for s in d["sl_opportunities"]["OPP-1501"]["stage_history"]]


def test_deals_that_entered_negotiation_in_the_last_month(org, d):
    expected = sorted(o["id"] for o in d["sl_opportunities"].values()
                      if any(s["stage"] == "negotiate" and s["on"][:7] == "2026-10" for s in o["stage_history"]))
    got = soql(org, "SELECT Opportunity.External_Id__c FROM OpportunityHistory WHERE StageName = 'negotiate' AND "
                    "CreatedDate = LAST_MONTH")
    assert expected and sorted(r["Opportunity"]["External_Id__c"] for r in got) == expected


def test_the_contact_roles_of_open_deals(org, d):
    got = soql(org, "SELECT Contact.Name, Opportunity.Name, IsPrimary FROM OpportunityContactRole "
                    "WHERE Opportunity.IsClosed = false")
    expected = sorted((d["sl_contacts"][o["primary_contact_id"]]["name"], o["name"])
                      for o in d["sl_opportunities"].values() if is_open(o) and o["primary_contact_id"])
    assert expected and sorted((r["Contact"]["Name"], r["Opportunity"]["Name"]) for r in got) == expected
    assert all(r["IsPrimary"] is True for r in got)


def test_the_price_in_force_of_every_product(org, d):
    got = soql(org, "SELECT Product2.ProductCode, UnitPrice FROM PricebookEntry WHERE IsActive = true "
                    "AND Pricebook2.IsStandard = true")
    assert {r["Product2"]["ProductCode"]: r["UnitPrice"] for r in got} == {k: price(d, k) for k in d["sl_products"]}
    assert len(got) == len(d["sl_products"])


def test_a_record_by_its_id_of_15_characters(org, d):
    (r,) = soql(org, f"SELECT Name FROM Pricebook2 WHERE Id = '{ids.to_sf('Pricebook2', 'PB-1')[:15]}'")
    assert r["Name"] == "Standard Price Book"
    (r,) = soql(org, f"SELECT Name FROM Account WHERE Id = '{ids.to_sf('Account', 'ACC-1601')[:15]}'")
    assert r["Name"] == d["sl_accounts"]["ACC-1601"]["name"]


# ---------------------------------------------------------------- counts, sums and averages

def by(records, key, value=None):
    """Group the company's records: key -> the values."""
    out: dict = {}
    for r in records:
        out.setdefault(key(r), []).append(r if value is None else value(r))
    return out


def test_the_open_pipeline_by_stage(org, d):
    deals = by(filter(is_open, d["sl_opportunities"].values()), lambda o: o["stage"], lambda o: o["amount"])
    got = soql(org, "SELECT StageName, COUNT(Id) deals, SUM(Amount) total, AVG(Amount) usual, MAX(Amount) largest "
                    "FROM Opportunity WHERE IsClosed = false GROUP BY StageName ORDER BY StageName")
    assert [r["StageName"] for r in got] == ["qualify", "propose", "negotiate", "on hold"]
    assert {r["StageName"]: (r["deals"], r["total"], r["usual"], r["largest"]) for r in got} == {
        stage: (len(v), pytest.approx(sum(v)), pytest.approx(sum(v) / len(v)), max(v)) for stage, v in deals.items()}


def test_owners_with_a_large_pipeline(org, d):
    deals = by(filter(is_open, d["sl_opportunities"].values()), lambda o: owner(d, o)["name"], lambda o: o["amount"])
    expected = sorted(((sum(v), name) for name, v in deals.items() if sum(v) > 50000), reverse=True)
    got = soql(org, "SELECT Owner.Name, SUM(Amount) FROM Opportunity WHERE IsClosed = false GROUP BY Owner.Name "
                    "HAVING SUM(Amount) > 50000 ORDER BY SUM(Amount) DESC")
    assert len(expected) > 1 and [(r["expr0"], r["Name"]) for r in got] == expected


@pytest.mark.parametrize("text, key, name", [
    ("SELECT Status, COUNT(Id) n FROM Lead GROUP BY Status", lambda d, r: r["state"], "Lead"),
    ("SELECT LeadSource, COUNT(Id) n FROM Lead GROUP BY LeadSource", lambda d, r: r["channel"], "Lead"),
    ("SELECT BillingCountry, COUNT(Id) n FROM Account GROUP BY BillingCountry", lambda d, r: r["country"], "Account"),
    ("SELECT Status, COUNT(Id) n FROM Quote GROUP BY Status", lambda d, r: r["state"], "Quote"),
    ("SELECT Owner.Name, COUNT(Id) n FROM Task GROUP BY Owner.Name",
     lambda d, r: d["rg_employees"][r["recorded_by"]]["name"], "Task"),
    ("SELECT CALENDAR_MONTH(CloseDate) m, COUNT(Id) n FROM Opportunity GROUP BY CALENDAR_MONTH(CloseDate)",
     lambda d, r: int(r["close_date"][5:7]), "Opportunity"),
    ("SELECT DAY_ONLY(CreatedDate) d, COUNT(Id) n FROM Lead GROUP BY DAY_ONLY(CreatedDate)",
     lambda d, r: r["received_at"][:10], "Lead"),
    ("SELECT Department, COUNT(Id) n FROM User GROUP BY Department",
     lambda d, r: d["rg_departments"][r["department_id"]]["name"], "User"),
    ("SELECT IsClosed, COUNT(Id) n FROM Case GROUP BY IsClosed", lambda d, r: r["state"] == "closed", "Case"),
    ("SELECT Tier__c, COUNT(Id) n FROM Partner__c GROUP BY Tier__c", lambda d, r: r["tier"], "Partner__c")])
def test_counts_by_a_field(org, d, text, key, name):
    got = [bare(r) for r in soql(org, text)]
    expected = Counter(key(d, r) for r in held(d, name).values())
    assert len(expected) > 1 and {r[next(iter(r))]: r["n"] for r in got} == expected


def test_accounts_that_call_for_a_review(org, d):
    counts = Counter(c["account_id"] for c in d["sl_support_cases"].values() if c["state"] == "open")
    got = soql(org, "SELECT AccountId, COUNT(Id) FROM Case WHERE Status = 'open' GROUP BY AccountId HAVING COUNT(Id) >= 2")
    expected = {ids.to_sf("Account", key): n for key, n in counts.items() if n >= 2}
    assert expected and {r["AccountId"]: r["expr0"] for r in got} == expected


def test_the_orders_of_each_account(org, d):
    orders = by(d["sl_booked_orders"].values(), lambda r: firm_of(d, r)["name"], lambda r: r["amount"])
    got = soql(org, "SELECT Account.Name firm, COUNT(Id) n, COUNT(TotalAmount) priced, SUM(TotalAmount) total "
                    "FROM Order GROUP BY Account.Name")
    assert {r["firm"]: (r["n"], r["priced"], r["total"]) for r in got} == {
        firm: (len(v), len([x for x in v if x is not None]), sum(x for x in v if x is not None))
        for firm, v in orders.items()}


def test_what_was_quoted_of_each_product(org, d):
    lines = by((x for q in d["sl_quotes"].values() for x in q["lines"]),
               lambda x: d["sl_products"][x["product_id"]]["item"], lambda x: x["quantity"])
    got = soql(org, "SELECT Product2.Name product, SUM(Quantity) units FROM QuoteLineItem GROUP BY Product2.Name "
                    "ORDER BY SUM(Quantity) DESC, Product2.Name")
    expected = sorted(((sum(v), name) for name, v in lines.items()), key=lambda pair: (-pair[0], pair[1]))
    assert [(r["units"], r["product"]) for r in got] == expected


def test_totals_without_groups(org, d):
    won = [o for o in d["sl_opportunities"].values() if o["state"] == "closed won"]
    (r,) = soql(org, "SELECT COUNT(Id) n, SUM(Amount) total, COUNT_DISTINCT(AccountId) firms, MIN(CloseDate) first, "
                     "MAX(CloseDate) last_one FROM Opportunity WHERE IsWon = true")
    assert bare(r) == {"n": len(won), "total": pytest.approx(sum(o["amount"] for o in won)),
                       "firms": len({o["account_id"] for o in won}), "first": min(o["close_date"] for o in won),
                       "last_one": max(o["close_date"] for o in won)}


# ---------------------------------------------------------------- every object, every field

def fits(field, value):
    """Whether a value has the form the brief gives a field of its type."""
    if value is None:
        return field.type != "boolean"
    if field.type == "boolean":
        return isinstance(value, bool)
    if field.type == "int":
        return type(value) is int
    if field.type in ("double", "currency", "percent"):
        return type(value) in (int, float)
    if not isinstance(value, str) or value == "":
        return False
    if field.type == "id":
        return len(value) == 18 and ids.is_id(value)
    if field.type == "reference":
        return len(value) == 18 and ids.object_of(value) in field.reference_to
    if field.type == "date":
        return re.fullmatch(r"\d{4}-\d\d-\d\d", value) is not None and bool(date.fromisoformat(value))
    if field.type == "datetime":
        return re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.000\+0000", value) is not None
    return field.type != "picklist" or value in field.picklist


def test_the_list_of_objects_is_whole(org):
    assert sorted(org.names()) == sorted(OBJECTS)


@pytest.mark.parametrize("name", OBJECTS)
def test_every_field_of_every_object(org, d, name):
    shape = org.sobject(name)
    got = soql(org, f"SELECT FIELDS(ALL) FROM {name} LIMIT 200")
    assert got and run_query(org, f"SELECT COUNT() FROM {name}")["totalSize"] == len(got)
    if name in SETS or name in ("Task", "Event"):
        assert keys(got) == list(held(d, name))
    wrong = [f"{r['External_Id__c']}.{f.name} = {r[f.name]!r}" for r in got for f in shape.fields.values()
             if not fits(f, r[f.name])]
    assert wrong == []
    for r in got:
        assert list(r) == ["attributes", *shape.fields]
        assert r["attributes"] == {"type": name, "url": f"/services/data/v67.0/sobjects/{name}/{r['Id']}"}


@pytest.mark.parametrize("name", OBJECTS)
def test_every_field_can_be_filtered_and_sorted_or_is_refused(org, name):
    shape = org.sobject(name)
    rows = len(soql(org, f"SELECT Id FROM {name}"))
    for field in shape.fields.values():
        filtered, ordered = (f"SELECT Id FROM {name} WHERE {field.name} = null",
                             f"SELECT Id FROM {name} ORDER BY {field.name} DESC NULLS LAST")
        if field.type == "textarea":
            for text, code in ((filtered, "INVALID_FIELD"), (ordered, "MALFORMED_QUERY")):
                with pytest.raises(QueryError) as caught:
                    run_query(org, text)
                assert caught.value.code == code
            continue
        without = soql(org, f"SELECT Id FROM {name} WHERE {field.name} != null")
        assert len(soql(org, filtered)) + len(without) == rows == len(soql(org, ordered))


@pytest.mark.parametrize("name", OBJECTS)
def test_every_relationship_can_be_followed(org, name):
    shape = org.sobject(name)
    for field in shape.fields.values():
        if field.relationship_name:
            for r in soql(org, f"SELECT {field.name}, {field.relationship_name}.Id FROM {name}"):
                parent = r[field.relationship_name]
                assert (parent and parent["Id"]) == r[field.name]
    for child in shape.children.values():
        got = soql(org, f"SELECT Id, (SELECT Id, {child.field} FROM {child.name}) FROM {name}")
        inside = [(r["Id"], c[child.field]) for r in got for c in (r[child.name] or {"records": []})["records"]]
        assert all(parent == points for parent, points in inside)
        own = [r for r in soql(org, f"SELECT {child.field} FROM {child.child} WHERE {child.field} != null")
               if ids.object_of(r[child.field]) == name]
        assert len(inside) == len(own)


# ---------------------------------------------------------------- names agents try that this org does not have

@pytest.mark.parametrize("text, code, hint", [
    ("SELECT Phone FROM Account", "INVALID_FIELD", "getObjectSchema with the object-name Account"),
    ("SELECT Email FROM Contact", "INVALID_FIELD", "getObjectSchema with the object-name Contact"),
    ("SELECT Name FROM RecordType", "INVALID_TYPE", "getObjectSchema without an argument"),
    ("SELECT Nmae FROM Account", "INVALID_FIELD", "Closest in spelling: Name ("),
    ("SELECT City FROM Account", "INVALID_FIELD", "Closest in spelling: BillingCity ("),
    ("SELECT Id FROM Accounts", "INVALID_TYPE", "Closest in spelling: Account ("),
    ("SELECT (SELECT Id FROM Opportunity) FROM Account", "INVALID_TYPE", "Closest in spelling: Opportunities ("),
    ("SELECT RecordType.Name FROM Account", "INVALID_FIELD", "getObjectSchema with the object-name Account")])
def test_a_name_the_org_does_not_have(org, text, code, hint):
    with pytest.raises(QueryError) as caught:
        run_query(org, text)
    assert caught.value.code == code and hint in caught.value.message
    assert ("Closest" in caught.value.message) != ("getObjectSchema" in caught.value.message)


@pytest.mark.parametrize("name, field", [("Task", "WhatId"), ("Event", "WhatId"), ("Note", "ParentId")])
@pytest.mark.parametrize("op", ["IN", "NOT IN"])
def test_a_subquery_after_in_does_not_read_activities_or_notes(org, name, field, op):
    with pytest.raises(QueryError) as caught:
        run_query(org, f"SELECT Id FROM Opportunity WHERE Id {op} (SELECT {field} FROM {name})")
    assert caught.value.code == "MALFORMED_QUERY"
    assert f"The subquery of {op} cannot read Task, Event or Note. Ask {name} in a query of its own" in caught.value.message
    inside = f"SELECT Id, (SELECT Id FROM {name}s) FROM Opportunity"  # the way that is open
    assert any(r[f"{name}s"] for r in soql(org, inside))


# ---------------------------------------------------------------- searches

def words(*texts):
    return re.findall(r"[a-z0-9]+", " ".join(str(t) for t in texts if t).lower())


def says(*wanted):
    """Whether every wanted word stands in one of the texts."""
    return lambda *texts: all(w in words(*texts) for w in wanted)


def firm_texts(r):
    return r["name"], r["web_domain"], r["town"], r["country"], r["state"], r["registration_number"]


def lead_texts(r):
    return (r["company"], r["web_domain"], r["contact"]["name"], r["contact"]["email"], r["contact"]["role"], r["town"],
            r["industry"], r["enquiry"], r["budget_stated"])


SEARCHES = [  # the search, and for each object what the company's records must say
    ("FIND {hexworthy} IN NAME FIELDS RETURNING Account(External_Id__c), Opportunity(External_Id__c)",
     {"Account": lambda d, r: says("hexworthy")(r["name"]), "Opportunity": lambda d, r: says("hexworthy")(r["name"])}),
    ('FIND {"Pellworth Estates"} RETURNING Account(External_Id__c, Name)',
     {"Account": lambda d, r: "pellworth estates" in r["name"].lower()}),
    ("FIND {pellworth-estates.example} RETURNING Account(External_Id__c, Website)",
     {"Account": lambda d, r: r["web_domain"] == "pellworth-estates.example"}),
    ("FIND {Martha Quayle} IN NAME FIELDS RETURNING Contact(External_Id__c, Name, Account__c)", None),
    ("FIND {Martha Quayle} IN NAME FIELDS RETURNING Contact(External_Id__c, Name, AccountId)",
     {"Contact": lambda d, r: r["name"] == "Martha Quayle"}),
    ("FIND {kemp} RETURNING Contact(External_Id__c ORDER BY Name)",
     {"Contact": lambda d, r: "Kemp" in r["name"].split()}),
    ("FIND {Dorian Halsey} IN NAME FIELDS RETURNING User(External_Id__c, Title)",
     {"User": lambda d, r: r["name"] == "Dorian Halsey"}),
    ("FIND {valve*} IN NAME FIELDS RETURNING Product2(External_Id__c, Name WHERE IsActive = true)",
     {"Product2": lambda d, r: "valve" in r["item"] and not r["discontinued_from"]}),
    ("FIND {bracket} RETURNING Product2(External_Id__c), Case(External_Id__c)",
     {"Product2": lambda d, r: says("bracket")(r["item"]), "Case": lambda d, r: says("bracket")(r["about"])}),
    ("FIND {water OR marin*} IN NAME FIELDS RETURNING Account(External_Id__c)",
     {"Account": lambda d, r: any(w == "water" or w.startswith("marin") for w in words(r["name"]))}),
    ("FIND {calder AND NOT mill} IN NAME FIELDS RETURNING Account(External_Id__c)",
     {"Account": lambda d, r: says("calder")(r["name"]) and not says("mill")(r["name"])}),
    ("FIND {(homes OR housing) AND (kettleby OR tolvan)} IN NAME FIELDS RETURNING Account(External_Id__c)",
     {"Account": lambda d, r: (says("homes")(r["name"]) or says("housing")(r["name"])) and
      (says("kettleby")(r["name"]) or says("tolvan")(r["name"]))}),
    ("FIND {ashbrook} RETURNING Lead(External_Id__c, Company, Email)",
     {"Lead": lambda d, r: says("ashbrook")(*lead_texts(r))}),
    ("FIND {buyer} IN EMAIL FIELDS RETURNING Lead(External_Id__c WHERE Status = 'with owner')",
     {"Lead": lambda d, r: r["state"] == "with owner" and says("buyer")(r["contact"]["email"])}),
    ("FIND {rail} RETURNING Lead(External_Id__c), Account(External_Id__c)",
     {"Lead": lambda d, r: says("rail")(*lead_texts(r)), "Account": lambda d, r: says("rail")(*firm_texts(r))}),
    ("FIND {Morvoren Pascoe} RETURNING Note(External_Id__c), Contact(External_Id__c)",
     {"Note": lambda d, r: says("morvoren", "pascoe")(r["text"]),
      "Contact": lambda d, r: says("morvoren", "pascoe")(r["name"])}),
    ("FIND {QUO-1801} IN NAME FIELDS RETURNING Quote(External_Id__c)", {"Quote": lambda d, r: r["id"] == "QUO-1801"}),
    ("FIND {leisure} RETURNING Deal_Registration__c(External_Id__c), Order(External_Id__c)",
     {"Deal_Registration__c": lambda d, r: says("leisure")(r["what"]), "Order": lambda d, r: says("leisure")(r["about"])}),
    ("FIND {zzqqxx} RETURNING Account(External_Id__c), Contact(External_Id__c)", {}),
]


@pytest.mark.parametrize("text, wanted", SEARCHES, ids=[text for text, _ in SEARCHES])
def test_a_search_gives_the_companys_records(org, d, text, wanted):
    if wanted is None:  # a contact has no such field
        with pytest.raises(QueryError) as caught:
            run_search(org, text)
        assert caught.value.code == "INVALID_FIELD" and "Account__c" in caught.value.message
        return
    got = sorted((r["attributes"]["type"], r["External_Id__c"]) for r in run_search(org, text)["searchRecords"])
    expected = sorted((name, key) for name, belongs in wanted.items() for key, r in held(d, name).items()
                      if belongs(d, r))
    assert got == expected and bool(expected) == bool(wanted)


def test_a_search_over_every_object(org, d):
    """Without RETURNING each object is searched: everything that carries the web domain or the name of one firm."""
    got = {ids.from_sf(r["Id"])[0] for r in run_search(org, "FIND {Tolvan}")["searchRecords"]}
    assert {"Account", "Opportunity", "Request_Document__c"} <= got
    for r in run_search(org, "FIND {Tolvan}")["searchRecords"]:
        assert list(r) == ["attributes", "Id"] and "tolvan" in str(org.row(ids.from_sf(r["Id"])[0], r["Id"])).lower()


def test_the_companys_records_are_as_before(books, org):
    for name in OBJECTS:
        soql(org, f"SELECT FIELDS(ALL) FROM {name} LIMIT 200")
    run_search(org, "FIND {a* OR b*c}")
    assert books[0].data == books[1]
