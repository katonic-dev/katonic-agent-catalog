"""The query engine and the search engine of the Salesforce door, tried on a small made-up org.

The org is written here and uses nothing of the company: six objects and about forty rows around a fixed day,
Wednesday 12 August 2026. Its records are named by the field External_Id__c, so that a test can say which
records it expects.
"""

from __future__ import annotations

import copy
import itertools
import re
from datetime import date

import pytest

from company_demo.named.salesforce import ids
from company_demo.named.salesforce.schema import ChildRelationship, Field, SObject
from company_demo.named.salesforce.soql import (CLAUSES_NOT_PLAYED, COUNTED_DATES, FIXED_DATES, FUNCTIONS_NOT_PLAYED, JOINS,
                                                MANY, ONE, RESERVED, QueryError, date_range, layout, pattern_test,
                                                run_query, tokenize)
from company_demo.named.salesforce.sosl import run_search

for entry in (("User", "005", "EMP"), ("Account", "001", "ACC"), ("Contact", "003", "CON"),
              ("Opportunity", "006", "OPP"), ("Task", "00T", "ACT"), ("Thing__c", "a9a", "ZZT")):
    ids.register(*entry)
OBJECT_OF = {"EMP": "User", "ACC": "Account", "CON": "Contact", "OPP": "Opportunity", "ACT": "Task", "ZZT": "Thing__c"}


def sf(key):
    return None if key is None else ids.to_sf(OBJECT_OF[key.split("-")[0]], key)


def url(key):
    return f"/services/data/v67.0/sobjects/{OBJECT_OF[key.split('-')[0]]}/{sf(key)}"


def at(key):
    return {"type": OBJECT_OF[key.split("-")[0]], "url": url(key)}


def ref(name, relationship, *targets):
    return Field(name, name, "reference", reference_to=targets, relationship_name=relationship)


def sobject(name, prefix, fields, children=(), **more):
    every = [Field("Id", "Id", "id", nillable=False), *fields, Field("External_Id__c", "Key", "string")]
    return SObject(name, name, name + "s", prefix, "Made up.", {f.name: f for f in every},
                   {c.name: c for c in children}, **more)


NAME = Field("Name", "Name", "string", name_field=True)
CREATED = Field("CreatedDate", "Created", "datetime")
SCHEMA = [
    sobject("User", "005", [NAME, Field("Title", "Title", "string"), ref("ManagerId", "Manager", "User"),
                            Field("IsActive", "Active", "boolean")],
            [ChildRelationship("ManagedUsers", "User", "ManagerId")]),
    sobject("Account", "001", [NAME, ref("OwnerId", "Owner", "User"), ref("ParentId", "Parent", "Account"),
                               Field("BillingCity", "City", "string"),
                               Field("Type", "Type", "picklist", picklist=("Prospect", "Customer", "Partner")),
                               Field("NumberOfEmployees", "Employees", "int"), Field("Website", "Website", "url"),
                               CREATED],
            [ChildRelationship("Contacts", "Contact", "AccountId"),
             ChildRelationship("Opportunities", "Opportunity", "AccountId"),
             ChildRelationship("ChildAccounts", "Account", "ParentId"), ChildRelationship("Tasks", "Task", "WhatId"),
             ChildRelationship("Things__r", "Thing__c", "Account__c")]),
    sobject("Contact", "003", [NAME, Field("LastName", "Last name", "string"), ref("AccountId", "Account", "Account"),
                               Field("Email", "Email", "email"), Field("Phone", "Phone", "phone"),
                               Field("Title", "Title", "string")]),
    sobject("Opportunity", "006", [
        NAME, ref("AccountId", "Account", "Account"), ref("OwnerId", "Owner", "User"),
        Field("StageName", "Stage", "picklist", picklist=("Discovery", "Proposal", "Won", "Lost")),
        Field("Amount", "Amount", "currency"), Field("CloseDate", "Close date", "date"),
        Field("IsClosed", "Closed", "boolean"), CREATED, Field("Topics__c", "Topics", "picklist"),
        Field("Description", "Description", "textarea", filterable=False, sortable=False)],
        [ChildRelationship("Tasks", "Task", "WhatId")]),
    sobject("Task", "00T", [Field("Subject", "Subject", "string", name_field=True),
                            ref("WhatId", "What", "Account", "Opportunity"), ref("OwnerId", "Owner", "User"),
                            Field("ActivityDate", "Day", "date")]),
    sobject("Thing__c", "a9a", [NAME, ref("Account__c", "Account__r", "Account"),
                                Field("Weight__c", "Weight", "double")],
            custom=True, searchable=False),
]
Z = ".000+0000"
RECORDS = {
    "User": (("Name", "Title", "ManagerId", "IsActive"), [
        ("EMP-1", "Ada Bell", "Head of Sales", None, True),
        ("EMP-2", "Ben Cole", "Representative", "EMP-1", True),
        ("EMP-3", "cara Diaz", None, "EMP-1", False)]),
    "Account": (("Name", "OwnerId", "ParentId", "BillingCity", "Type", "NumberOfEmployees", "Website", "CreatedDate"), [
        ("ACC-1", "Tarn Mills", "EMP-2", None, "Leeds", "Customer", 120, "https://tarnmills.example",
         "2026-08-12T09:00:00" + Z),
        ("ACC-2", "tarn Mills North", "EMP-2", "ACC-1", "York", "Prospect", 15, None, "2026-08-11T23:30:00" + Z),
        ("ACC-3", "Orchard & Sons", "EMP-1", None, None, "Partner", None, None, "2025-12-31T23:59:59" + Z),
        ("ACC-4", "50%_Off Ltd", None, None, "leeds", None, 0, "", "2026-07-01T00:00:00" + Z),
        ("ACC-5", "O'Hara Foods", "EMP-3", "ACC-1", "Bath", "Customer", 120, None, "2026-01-15T12:00:00" + Z)]),
    "Contact": (("Name", "LastName", "AccountId", "Email", "Phone", "Title"), [
        ("CON-1", "Jane Smith", "Smith", "ACC-1", "jane.smith@tarnmills.example", "0113 496 0000", "Buyer"),
        ("CON-2", "John Smith", "Smith", "ACC-1", None, None, "Site Manager"),
        ("CON-3", "Smithy Jones", "Jones", "ACC-2", "smithy@north.example", None, "Buyer"),
        ("CON-4", "Ana Orchard", "Orchard", "ACC-3", None, "0161 496 0113", None),
        ("CON-5", "Lee Hara", "Hara", None, None, None, None),
        ("CON-6", "Jo Mills", "Mills", "ACC-1", "jo@tarnmills.example", None, "Manager, Site")]),
    "Opportunity": (("Name", "AccountId", "OwnerId", "StageName", "Amount", "CloseDate", "IsClosed", "CreatedDate",
                     "Topics__c", "Description"), [
        ("OPP-1", "Looms", "ACC-1", "EMP-2", "Discovery", 1000, "2026-08-12", False, "2026-08-01T08:00:00" + Z,
         "Cloth;Dye", "Smith asked for looms"),
        ("OPP-2", "Dye house", "ACC-1", "EMP-2", "Proposal", 2500.5, "2026-08-31", False, "2026-08-10T00:00:00" + Z,
         "Dye", None),
        ("OPP-3", "Carts", "ACC-2", "EMP-1", "Won", 4000, "2026-07-15", True, "2026-05-02T10:00:00" + Z, None, None),
        ("OPP-4", "Presses", "ACC-3", "EMP-1", "Lost", None, "2026-03-31", True, "2025-11-30T10:00:00" + Z,
         "Fruit", None),
        ("OPP-5", "Ovens", "ACC-5", "EMP-3", "Proposal", 500, "2026-12-31", False, "2026-08-12T23:59:59" + Z,
         None, None),
        ("OPP-6", "Pans", "ACC-5", "EMP-2", "Won", 1000, "2025-08-12", True, "2025-06-30T10:00:00" + Z, None, None),
        ("OPP-7", "Unnamed lead", None, "EMP-2", "Discovery", None, None, False, "2026-08-09T00:00:00" + Z,
         "cloth", None),
        ("OPP-8", "Spindles", "ACC-1", "EMP-1", "Won", 750, "2026-08-09", True, "2026-02-28T10:00:00" + Z,
         None, None)]),
    "Task": (("Subject", "WhatId", "OwnerId", "ActivityDate"), [
        ("ACT-1", "Call the mill", "ACC-1", "EMP-2", "2026-08-10"),
        ("ACT-2", "Send the looms offer", "OPP-1", "EMP-2", "2026-08-13"),
        ("ACT-3", "Tidy the list", None, "EMP-1", "2026-08-12"),
        ("ACT-4", "Thank them", "OPP-3", "EMP-1", None),
        ("ACT-5", "Visit the orchard", "ACC-3", "EMP-1", "2026-08-16")]),
    "Thing__c": (("Name", "Account__c", "Weight__c"), [
        ("ZZT-1", "Smith anvil", "ACC-1", 0.1), ("ZZT-2", "Scale", "ACC-1", 0.2), ("ZZT-3", "Crate", "ACC-3", None)]),
}


def make_rows():
    out = {}
    for name, (fields, records) in RECORDS.items():
        out[name] = []
        for key, *values in records:
            row = {"Id": sf(key)}
            for field, value in zip(fields, values):
                points = field.endswith("Id") or field == "Account__c"
                row[field] = sf(value) if points else value
            row["External_Id__c"] = key
            out[name].append(row)
    return out


class SmallOrg:
    today = date(2026, 8, 12)
    user_key = "EMP-2"

    def __init__(self):
        self.held, self.reads = make_rows(), []

    def names(self):
        return [s.name for s in SCHEMA]

    def sobject(self, name):
        return next((s for s in SCHEMA if s.name.lower() == name.lower()), None)

    def rows(self, name):
        self.reads.append(name)
        return self.held[name]

    def row(self, name, record_id):
        return next((r for r in self.held[name] if ids.same(r["Id"], record_id)), None)


@pytest.fixture
def org():
    """An org whose rows are the same after the test as before it."""
    out = SmallOrg()
    before = copy.deepcopy(out.held)
    yield out
    assert out.held == before


def found(org, tail, name="Opportunity"):
    """The numbers of the records a query finds, in the order of the answer: "1 2 8"."""
    answer = run_query(org, f"SELECT External_Id__c FROM {name} {tail}")
    assert answer["totalSize"] == len(answer["records"]) and answer["done"] is True
    return " ".join(r["External_Id__c"].split("-")[1] for r in answer["records"])


def refused(run, org, text):
    with pytest.raises(QueryError) as caught:
        run(org, text)
    assert caught.value.message
    return caught.value


# ---------------------------------------------------------------- records and their layout

def test_a_plain_query_gives_the_products_layout(org):
    assert run_query(org, "select id, NAME, billingcity from ACCOUNT where numberofemployees = 120") == {
        "totalSize": 2, "done": True, "records": [
            {"attributes": at("ACC-1"), "Id": sf("ACC-1"), "Name": "Tarn Mills", "BillingCity": "Leeds"},
            {"attributes": at("ACC-5"), "Id": sf("ACC-5"), "Name": "O'Hara Foods", "BillingCity": "Bath"}]}


def test_a_query_that_finds_nothing(org):
    assert run_query(org, "SELECT Id FROM Account WHERE Name = 'nobody'") == {
        "totalSize": 0, "done": True, "records": []}


def test_an_empty_text_is_shown_as_null(org):
    answer = run_query(org, "SELECT Website FROM Account WHERE External_Id__c = 'ACC-4'")
    assert answer["records"] == [{"attributes": at("ACC-4"), "Website": None}]


def test_parent_paths_are_nested_and_null_where_the_reference_is_empty(org):
    answer = run_query(org, "SELECT Name, account.owner.NAME, Account.Name, Account.Parent.Owner.Manager.Name "
                            "FROM Contact WHERE External_Id__c IN ('CON-1', 'CON-3', 'CON-5')")
    ben = {"attributes": at("EMP-2"), "Name": "Ben Cole"}
    ada = {"attributes": at("EMP-1"), "Name": "Ada Bell"}
    assert answer["records"] == [
        {"attributes": at("CON-1"), "Name": "Jane Smith", "Account": {
            "attributes": at("ACC-1"), "Owner": ben, "Name": "Tarn Mills", "Parent": None}},
        {"attributes": at("CON-3"), "Name": "Smithy Jones", "Account": {
            "attributes": at("ACC-2"), "Owner": ben, "Name": "tarn Mills North", "Parent": {
                "attributes": at("ACC-1"), "Owner": {"attributes": at("EMP-2"), "Manager": ada}}}},
        {"attributes": at("CON-5"), "Name": "Lee Hara", "Account": None}]


def test_a_parent_path_has_at_most_five_relationships(org):
    five = "Account.Parent.Parent.Parent.Parent"
    assert run_query(org, f"SELECT {five}.Name FROM Contact")["totalSize"] == 6
    assert refused(run_query, org, f"SELECT {five}.Parent.Name FROM Contact").code == "MALFORMED_QUERY"


def test_a_reference_to_several_objects_is_followed_to_its_object(org):
    answer = run_query(org, "SELECT What.Name, what.TYPE, What.Id, What.Title FROM Task ORDER BY External_Id__c LIMIT 3")
    assert [r["What"] for r in answer["records"]] == [
        {"attributes": {"type": "Name", "url": url("ACC-1")}, "Name": "Tarn Mills", "Type": "Account",
         "Id": sf("ACC-1"), "Title": None},
        {"attributes": {"type": "Name", "url": url("OPP-1")}, "Name": "Looms", "Type": "Opportunity",
         "Id": sf("OPP-1"), "Title": None}, None]


@pytest.mark.parametrize("where, expected", [
    ("What.Type = 'account'", "1 5"), ("What.Type != 'Account'", "2 3 4"), ("What.Name LIKE 'Tarn%'", "1"),
    ("What.Type IN ('Opportunity', 'Lead')", "2 4"), ("What.Type LIKE 'opp%'", "2 4"), ("What.Type = null", "3"),
    ("What.Email = null", "1 2 3 4 5"), ("WhatId = null", "3")])
def test_filters_through_a_reference_to_several_objects(org, where, expected):
    assert found(org, f"WHERE {where}", "Task") == expected


@pytest.mark.parametrize("part", ["StageName", "Owner.Name", "Account.Name", "CreatedDate", "Amount", "External_Id__c"])
def test_only_the_fields_of_name_are_read_through_a_reference_to_several_objects(org, part):
    for text in (f"SELECT What.{part} FROM Task", f"SELECT Id FROM Task WHERE What.{part} = null",
                 f"SELECT Id FROM Task ORDER BY What.{part}"):
        caught = refused(run_query, org, text)
        assert caught.code == "INVALID_FIELD"
        assert caught.message.startswith(f"{part.split('.')[0]} cannot be read through What, which points at a record "
                                         "of Account or Opportunity. Through it there are only Id, Name, Type, "
                                         "FirstName, LastName, Title, Email, Phone.")


def test_groups_by_the_kind_of_object_a_reference_points_at(org):
    assert groups(org, "SELECT What.Type, COUNT(Id) n FROM Task GROUP BY What.Type ORDER BY What.Type DESC NULLS LAST"
                  ) == [{"Type": "Opportunity", "n": 2}, {"Type": "Account", "n": 2}, {"Type": None, "n": 1}]


def test_a_child_subquery(org):
    answer = run_query(org, "SELECT Name, (SELECT LastName, Account.Name FROM contacts WHERE Name != 'Jane Smith' "
                            "ORDER BY Name DESC LIMIT 1) FROM Account ORDER BY External_Id__c LIMIT 2 OFFSET 0")
    assert answer["records"] == [
        {"attributes": at("ACC-1"), "Name": "Tarn Mills", "Contacts": {"totalSize": 1, "done": True, "records": [
            {"attributes": at("CON-2"), "LastName": "Smith",
             "Account": {"attributes": at("ACC-1"), "Name": "Tarn Mills"}}]}},
        {"attributes": at("ACC-2"), "Name": "tarn Mills North", "Contacts": {"totalSize": 1, "done": True, "records": [
            {"attributes": at("CON-3"), "LastName": "Jones",
             "Account": {"attributes": at("ACC-2"), "Name": "tarn Mills North"}}]}}]


def test_a_child_subquery_is_null_without_children_and_there_can_be_several(org):
    answer = run_query(org, "SELECT (SELECT Id FROM Things__r), (SELECT Id FROM Tasks) FROM Account "
                            "WHERE External_Id__c IN ('ACC-3', 'ACC-4')")
    assert answer["records"] == [
        {"attributes": at("ACC-3"),
         "Things__r": {"totalSize": 1, "done": True, "records": [{"attributes": at("ZZT-3"), "Id": sf("ZZT-3")}]},
         "Tasks": {"totalSize": 1, "done": True, "records": [{"attributes": at("ACT-5"), "Id": sf("ACT-5")}]}},
        {"attributes": at("ACC-4"), "Things__r": None, "Tasks": None}]


def test_the_children_are_read_once_for_all_parents(org):
    run_query(org, "SELECT Name, Owner.Name, (SELECT Id, Owner.Name, (SELECT Id FROM Tasks) FROM Opportunities) "
                   "FROM Account")
    assert sorted(org.reads) == ["Account", "Opportunity", "Task", "User"]


def test_child_subqueries_inside_child_subqueries(org):
    answer = run_query(org, "SELECT Name, (SELECT Name, (SELECT Subject, Owner.Name FROM Tasks WHERE Subject LIKE '%the%' "
                            "ORDER BY Subject DESC LIMIT 1) FROM Opportunities WHERE IsClosed = false ORDER BY Name DESC "
                            "LIMIT 1), (SELECT o.Name, (SELECT t.Subject FROM o.Tasks t) FROM a.ChildAccounts o "
                            "ORDER BY o.Name LIMIT 1) FROM Account a WHERE External_Id__c IN ('ACC-1', 'ACC-4')")

    def some(*records):
        return {"totalSize": len(records), "done": True, "records": list(records)}

    assert answer["records"] == [
        {"attributes": at("ACC-1"), "Name": "Tarn Mills",
         "Opportunities": some({"attributes": at("OPP-1"), "Name": "Looms", "Tasks": some(
             {"attributes": at("ACT-2"), "Subject": "Send the looms offer",
              "Owner": {"attributes": at("EMP-2"), "Name": "Ben Cole"}})}),
         "ChildAccounts": some({"attributes": at("ACC-5"), "Name": "O'Hara Foods", "Tasks": None})},
        {"attributes": at("ACC-4"), "Name": "50%_Off Ltd", "Opportunities": None, "ChildAccounts": None}]


def nested(levels):
    """A query of so many levels, from parent to child, on the accounts and their child accounts."""
    text = "SELECT Name FROM ChildAccounts" if levels > 1 else "SELECT Name FROM Account"
    for level in range(levels - 1, 0, -1):
        text = f"SELECT Name, ({text}) FROM {'Account' if level == 1 else 'ChildAccounts'}"
    return text


def test_five_levels_of_parent_to_child_and_no_sixth(org):
    before = [(row["Id"], row["ParentId"]) for row in org.held["Account"]]
    chain = ["ACC-1", "ACC-2", "ACC-3", "ACC-4", "ACC-5"]
    for row, parent in zip(org.held["Account"], [None, *chain]):
        row["ParentId"] = sf(parent)
    at_level = run_query(org, nested(5) + " WHERE External_Id__c = 'ACC-1'")["records"][0]
    names = [at_level["Name"]]
    while at_level.get("ChildAccounts"):
        at_level = at_level["ChildAccounts"]["records"][0]
        names.append(at_level["Name"])
    assert names == [row["Name"] for row in org.held["Account"]]
    caught = refused(run_query, org, nested(6))
    assert caught.code == "MALFORMED_QUERY" and "at most 5 levels" in caught.message
    for row, (_, parent) in zip(org.held["Account"], before):
        row["ParentId"] = parent


def test_at_most_20_child_subqueries_in_one_query(org):
    """An object's relationship is selected once, so twenty subqueries stand on several levels: here five on each."""
    level = "SELECT Id" + "".join(f", (SELECT Id FROM {name})" for name in ("Contacts", "Opportunities", "Tasks",
                                                                              "Things__r"))
    query = f"{level}, ({level}, ({level}, ({level}, (SELECT Id FROM ChildAccounts) FROM ChildAccounts) " \
            "FROM ChildAccounts) FROM ChildAccounts) FROM Account"
    assert query.count("(SELECT") == 20 and run_query(org, query)["totalSize"] == 5
    more = query.replace("(SELECT Id FROM Contacts)", "(SELECT Id, (SELECT Id FROM Nothing) FROM Contacts)", 1)
    caught = refused(run_query, org, more)
    assert caught.code == "MALFORMED_QUERY" and "at most 20 child subqueries" in caught.message


def test_at_most_55_parent_relationships_in_one_query(org):
    """A relationship counts once, however many fields are read through it, and once per place it starts from."""
    def every(steps, left):
        out = [steps] if steps else []
        for step in ("Parent", "Owner") if left and (not steps or steps[-1] == "Parent") else (
                ("Manager",) if left and steps[-1] in ("Owner", "Manager") else ()):
            out += every((*steps, step), left - 1)
        return out

    paths = [".".join(path) for path in every((), 5)]  # 20 different relationships from an account
    own = ", ".join(f"{path}.Name, {path}.Id" for path in paths)
    deals = ", ".join(f"Account.{path}.Name" for path in paths if path.count(".") < 4)
    assert len(paths) == 20 and run_query(org, f"SELECT {own} FROM Account")["totalSize"] == 5
    # accounts 20, child accounts 20 more, and the opportunities 1 + 14 of their own: 55 in all
    few = [path for path in paths if path.count(".") < 4]
    assert len(few) == 14
    text = "SELECT {own}, (SELECT {own} FROM ChildAccounts), (SELECT {deals} FROM Opportunities{more}) FROM Account"
    assert run_query(org, text.format(own=own, deals=deals, more=""))["totalSize"] == 5
    caught = refused(run_query, org, text.format(own=own, deals=deals, more=" WHERE Owner.Name = 'x'"))
    assert caught.code == "MALFORMED_QUERY" and "at most 55 parent relationships" in caught.message


@pytest.mark.parametrize("text", [
    "SELECT a.Name, a.Owner.Name FROM Account a WHERE a.Name = 'Tarn Mills' ORDER BY a.Name",
    "SELECT Account.Name, Account.Owner.Name FROM Account WHERE Account.Name = 'Tarn Mills'",
    "SELECT\n\tName,Owner.Name\nFROM Account\r\nWHERE(Name='Tarn Mills')"])
def test_an_alias_or_the_objects_own_name_may_stand_in_front(org, text):
    assert run_query(org, text)["records"] == [{"attributes": at("ACC-1"), "Name": "Tarn Mills", "Owner": {
        "attributes": at("EMP-2"), "Name": "Ben Cole"}}]


def test_aliases_in_a_child_subquery(org):
    answer = run_query(org, "SELECT a.Id, (SELECT c.LastName FROM a.Contacts c WHERE c.Name = 'Jo Mills') "
                            "FROM Account a LIMIT 1")
    assert answer["records"][0]["Contacts"]["records"] == [{"attributes": at("CON-6"), "LastName": "Mills"}]


@pytest.mark.parametrize("which, expected", [
    ("ALL", ["Id", "Name", "Account__c", "Weight__c", "External_Id__c"]), ("STANDARD", ["Id", "Name"]),
    ("custom", ["Account__c", "Weight__c", "External_Id__c"])])
def test_fields_functions(org, which, expected):
    answer = run_query(org, f"SELECT FIELDS({which}) FROM Thing__c LIMIT 200")
    assert [list(r) for r in answer["records"]] == [["attributes"] + expected] * 3


def test_fields_standard_needs_no_limit_and_takes_company(org):
    answer = run_query(org, "SELECT FIELDS(STANDARD), Weight__c FROM Thing__c")
    assert answer["records"][0] == {"attributes": at("ZZT-1"), "Id": sf("ZZT-1"), "Name": "Smith anvil",
                                    "Weight__c": 0.1}


# ---------------------------------------------------------------- WHERE

@pytest.mark.parametrize("where, expected", [
    # text, without regard to case
    ("Name = 'tarn mills'", "1"), ("BillingCity = 'LEEDS'", "1 4"), ("BillingCity != 'leeds'", "2 3 5"),
    ("BillingCity <> 'leeds'", "2 3 5"), ("Name < 'orchard'", "4 5"), ("Name >= 'TARN MILLS'", "1 2"),
    ("BillingCity > 'Leeds'", "2"), ("BillingCity <= 'leeds'", "1 4 5"),
    # LIKE
    ("Name LIKE 'tarn%'", "1 2"), ("Name LIKE '%mills'", "1"), ("Name LIKE 't_rn mills'", "1"),
    ("Name LIKE '%\\%\\_off%'", "4"), ("Name LIKE '%r%s'", "1 3 5"), ("Name LIKE 'tarn'", ""),
    ("BillingCity LIKE '%'", "1 2 4 5"),
    # escapes
    ("Name = 'O\\'Hara Foods'", "5"), ("Name = '\\u004f\\'Hara Foods'", "5"), ("Name = 'Tarn\\nMills'", ""),
    # null
    ("BillingCity = null", "3"), ("BillingCity != NULL", "1 2 4 5"), ("ParentId = null", "1 3 4"),
    ("NumberOfEmployees = null", "3"), ("Website = null", "2 3 4 5"), ("Website = ''", "2 3 4 5"),
    ("Website != ''", "1"), ("NumberOfEmployees > null", ""), ("Owner.Manager.Name = null", "3 4"),
    ("Name < ''", ""),
    # numbers: an empty field is not 120, and it is neither above nor below it
    ("NumberOfEmployees = 120", "1 5"), ("NumberOfEmployees != 120", "2 3 4"), ("NumberOfEmployees < 15.5", "2 4"),
    ("NumberOfEmployees <= 0", "4"), ("NumberOfEmployees > -1", "1 2 4 5"), ("NumberOfEmployees >= +15", "1 2 5"),
    # lists
    ("BillingCity IN ('bath', 'YORK')", "2 5"), ("BillingCity NOT IN ('bath', 'YORK')", "1 3 4"),
    ("NumberOfEmployees IN (0, 15)", "2 4"), ("BillingCity IN ('Bath', null)", "3 5"),
    ("BillingCity NOT IN ('Bath', null)", "1 2 4"),
    # joined conditions
    ("BillingCity = 'Leeds' AND Type = 'Customer' AND ParentId = null", "1"),
    ("BillingCity = 'York' OR BillingCity = 'Bath' OR Name LIKE '50%'", "2 4 5"),
    ("(BillingCity = 'York' OR BillingCity = 'Bath') AND NumberOfEmployees = 120", "5"),
    ("NOT BillingCity = 'leeds'", "2 3 5"), ("NOT (BillingCity = 'leeds' OR Type = 'Customer')", "2 3"),
    ("(NOT Name LIKE 'tarn%') AND Type != null", "3 5"),
    # parent paths and booleans
    ("Owner.Manager.Name = 'ada bell'", "1 2 5"), ("Parent.Owner.Name = 'Ben Cole'", "2 5"),
    ("Owner.IsActive = false", "4 5"), ("Owner.IsActive != false", "1 2 3"), ("Owner.IsActive = null", "4 5"),
    ("Owner.IsActive != null", "1 2 3"), ("Owner.IsActive != true", "4 5"),
    # a parent that is not there: ACC-4 has no owner, ACC-3 has one without a manager
    ("Owner.Name = null", "4"), ("Owner.Name != 'Ben Cole'", "3 4 5"), ("Owner.Name NOT IN ('Ben Cole')", "3 4 5"),
    ("Owner.Name = 'Ada Bell' OR BillingCity = 'leeds'", "1 3 4"), ("Owner.Manager.Title LIKE '%'", "1 2 5"),
    ("Owner.Name > ''", ""), ("Owner.Name >= 'a'", "1 2 3 5")])
def test_where_on_accounts(org, where, expected):
    assert found(org, f"WHERE {where}", "Account") == expected


@pytest.mark.parametrize("field, value", [
    ("BillingCity", "'leeds'"), ("NumberOfEmployees", "120"), ("Owner.Name", "'Ben Cole'"), ("CreatedDate", "TODAY"),
    ("BillingCity", "null"), ("Owner.IsActive", "true"), ("Owner.IsActive", "null"), ("Website", "''"),
    ("OwnerId", f"'{sf('EMP-2')}'")])
def test_not_equal_is_the_same_as_not_and_equal(org, field, value):
    """The empty fields are on the side of !=, unless the value is null. Together the two sides are all records."""
    other = found(org, f"WHERE {field} != {value}", "Account").split()
    assert other == found(org, f"WHERE NOT {field} = {value}", "Account").split()
    assert sorted(other + found(org, f"WHERE {field} = {value}", "Account").split()) == list("12345")


@pytest.mark.parametrize("where, expected", [
    ("< 100", "2 4"), (">= 100", "1 5")])
def test_not_turns_a_comparison_round_with_the_empty_fields(org, where, expected):
    assert found(org, f"WHERE NumberOfEmployees {where}", "Account") == expected
    rest = [n for n in "12345" if n not in expected.split()]
    assert "3" in rest and found(org, f"WHERE NOT NumberOfEmployees {where}", "Account").split() == rest


@pytest.mark.parametrize("where, expected", [
    ("IsClosed = TRUE", "3 4 6 8"), ("IsClosed != true", "1 2 5 7"), ("Amount > 999.99", "1 2 3 6"),
    ("StageName IN ('won') AND Amount < 1000", "8"),
    ("Topics__c INCLUDES ('dye')", "1 2"), ("Topics__c INCLUDES ('Dye;Cloth', 'Fruit')", "1 4"),
    ("Topics__c EXCLUDES ('Dye')", "4 7"), ("Topics__c EXCLUDES ('Dye', 'fruit')", "7")])
def test_where_on_opportunities(org, where, expected):
    assert found(org, f"WHERE {where}") == expected


def test_an_id_of_15_characters_is_the_same_as_one_of_18(org):
    full = sf("ACC-1")
    for written in (full, full[:15]):
        assert found(org, f"WHERE Id = '{written}'", "Account") == "1"
        assert found(org, f"WHERE AccountId IN ('{written}')") == "1 2 8"
        assert found(org, f"WHERE AccountId NOT IN ('{written}')") == "3 4 5 6 7"
        assert found(org, f"WHERE AccountId NOT IN ('{written}', null)") == "3 4 5 6"
        assert found(org, f"WHERE Id > '{written}'", "Account") == "2 3 4 5"


@pytest.mark.parametrize("name, where, expected", [
    ("Account", "Id IN (SELECT AccountId FROM Opportunity WHERE StageName = 'Won')", "1 2 5"),
    ("Account", "Id NOT IN (SELECT AccountId FROM Opportunity)", "4"),
    ("Account", "Id IN (SELECT AccountId FROM Contact) AND Id NOT IN (SELECT AccountId FROM Opportunity "
                "WHERE IsClosed = false)", "2 3"),
    ("Contact", "AccountId IN (SELECT Id FROM Account WHERE BillingCity = 'York')", "3"),
    ("Contact", "AccountId IN (SELECT o.AccountId FROM Opportunity o WHERE o.Owner.Name = 'Ada Bell')", "1 2 3 4 6"),
    ("Contact", "Contact.AccountId NOT IN (SELECT Id FROM Account WHERE BillingCity = 'Leeds')", "3 4 5"),
    ("Opportunity", "AccountId IN (SELECT AccountId FROM Contact) AND OwnerId IN (SELECT Id FROM User WHERE "
                    "Title = 'Representative')", "1 2"),
    ("Task", "WhatId IN (SELECT Id FROM Opportunity WHERE StageName = 'Won')", "4"),
    ("Task", "WhatId NOT IN (SELECT Id FROM Account)", "2 3 4"),
    ("Opportunity", "OwnerId IN (SELECT Id FROM User WHERE IsActive = false) AND (NOT Name = 'Pans')", "5")])
def test_in_with_a_subquery(org, name, where, expected):
    assert found(org, f"WHERE {where}", name) == expected


# ---------------------------------------------------------------- dates

@pytest.mark.parametrize("where, expected", [
    ("= 2026-08-12", "1"), ("!= 2026-08-12", "2 3 4 5 6 7 8"), ("> 2026-08-12", "2 5"), (">= 2026-08-12", "1 2 5"),
    ("< 2026-03-31", "6"), ("<= 2026-03-31", "4 6"), ("IN (2026-08-31, 2026-03-31)", "2 4"),
    ("NOT IN (2026-08-31, 2026-03-31)", "1 3 5 6 7 8"), ("> 1700-01-01", "1 2 3 4 5 6 8"), ("< 4000-12-31", "1 2 3 4 5 6 8"),
    ("= NEXT_N_YEARS:1974", ""),
    ("= TODAY", "1"), ("< today", "3 4 6 8"), ("= THIS_WEEK", "1 8"), ("= LAST_WEEK", ""), ("= THIS_MONTH", "1 2 8"),
    ("= LAST_MONTH", "3"), ("> LAST_MONTH", "1 2 5 8"), ("= NEXT_MONTH", ""), ("= THIS_QUARTER", "1 2 3 8"),
    ("= LAST_QUARTER", ""), ("= NEXT_QUARTER", "5"), ("= THIS_YEAR", "1 2 3 4 5 8"), ("= LAST_YEAR", "6"),
    ("!= THIS_YEAR", "6 7"), ("= NEXT_YEAR", ""), ("= LAST_90_DAYS", "1 3 8"), ("= NEXT_90_DAYS", "2"),
    ("= LAST_N_DAYS:3", "1 8"), ("= LAST_N_DAYS:2", "1"), ("= NEXT_N_DAYS:19", "2"), ("= NEXT_N_DAYS:18", ""),
    ("= N_DAYS_AGO:3", "8"), ("< N_DAYS_AGO:3", "3 4 6"), ("= LAST_N_WEEKS:4", "3"), ("= LAST_N_WEEKS:3", ""),
    ("= NEXT_N_WEEKS:3", "2"), ("= NEXT_N_WEEKS:2", ""), ("= N_WEEKS_AGO:4", "3"), ("= LAST_N_MONTHS:5", "3 4"),
    ("= NEXT_N_MONTHS:4", "5"), ("= NEXT_N_MONTHS:3", ""), ("= N_MONTHS_AGO:5", "4"), ("= LAST_N_QUARTERS:2", "4"),
    ("= NEXT_N_QUARTERS:1", "5"), ("= N_QUARTERS_AGO:4", "6"), ("= LAST_N_YEARS:1", "6"), ("= NEXT_N_YEARS:1", ""),
    ("= N_YEARS_AGO:1", "6"), ("= THIS_FISCAL_QUARTER", "1 2 3 8"), ("= LAST_FISCAL_YEAR", "6"),
    ("= NEXT_FISCAL_QUARTER", "5"), ("= LAST_N_FISCAL_QUARTERS:2", "4"), ("= NEXT_N_FISCAL_YEARS:2", ""),
    ("= N_FISCAL_QUARTERS_AGO:4", "6"), ("= N_FISCAL_YEARS_AGO:1", "6")])
def test_dates_and_date_literals(org, where, expected):
    assert found(org, f"WHERE CloseDate {where}") == expected


@pytest.mark.parametrize("where, expected", [
    ("= TOMORROW", "2"), ("= YESTERDAY", ""), ("= NEXT_WEEK", "5"), ("= THIS_WEEK", "1 2 3")])
def test_a_week_starts_on_sunday(org, where, expected):
    assert found(org, f"WHERE ActivityDate {where}", "Task") == expected


@pytest.mark.parametrize("where, expected", [
    ("= TODAY", "1"), ("= YESTERDAY", "2"), ("< TODAY", "2 3 4 5"), ("<= YESTERDAY", "2 3 4 5"),
    (">= THIS_MONTH", "1 2"),
    ("= LAST_MONTH", "4"), ("= LAST_YEAR", "3"), ("= 2026-08-12T09:00:00Z", "1"),
    ("= 2026-08-12T11:00:00+02:00", "1"), ("= 2026-08-12T09:00:00.000+0000", "1"),
    ("> 2026-08-11T23:29:59Z", "1 2"), ("IN (2026-07-01T00:00:00Z)", "4")])
def test_datetimes(org, where, expected):
    assert found(org, f"WHERE CreatedDate {where}", "Account") == expected


@pytest.mark.parametrize("where, expected", [
    ("CALENDAR_YEAR(CloseDate) = 2025", "6"), ("CALENDAR_QUARTER(CloseDate) = 3", "1 2 3 6 8"),
    ("CALENDAR_MONTH(CreatedDate) IN (5, 6)", "3 6"), ("DAY_IN_MONTH(CloseDate) > 15", "2 4 5"),
    ("DAY_ONLY(CreatedDate) = TODAY", "5"), ("day_only(CreatedDate) = 2026-08-09", "7")])
def test_date_functions_in_where(org, where, expected):
    assert found(org, f"WHERE {where}") == expected


# ---------------------------------------------------------------- ORDER BY, LIMIT, OFFSET

@pytest.mark.parametrize("tail, name, expected", [
    ("ORDER BY Amount", "Opportunity", "4 7 5 8 1 6 2 3"), ("ORDER BY Amount DESC", "Opportunity", "4 7 3 2 1 6 8 5"),
    ("ORDER BY Amount NULLS LAST", "Opportunity", "5 8 1 6 2 3 4 7"),
    ("ORDER BY Amount DESC NULLS LAST", "Opportunity", "3 2 1 6 8 5 4 7"),
    ("ORDER BY Amount ASC NULLS FIRST, Name DESC", "Opportunity", "7 4 5 8 6 1 2 3"),
    ("ORDER BY Name", "User", "1 2 3"), ("ORDER BY Type", "Account", "4 2 1 5 3"),
    ("ORDER BY StageName DESC, CloseDate", "Opportunity", "4 6 3 8 2 5 7 1"),
    ("ORDER BY Owner.Name DESC NULLS LAST, Name", "Account", "5 1 2 3 4"),
    ("ORDER BY IsClosed DESC, CloseDate DESC LIMIT 2", "Opportunity", "8 3"),
    ("ORDER BY External_Id__c LIMIT 2 OFFSET 3", "Opportunity", "4 5"), ("LIMIT 0", "Opportunity", ""),
    ("OFFSET 6", "Opportunity", "7 8"), ("OFFSET 2000", "Opportunity", "")])
def test_order_limit_and_offset(org, tail, name, expected):
    assert found(org, tail, name) == expected


# ---------------------------------------------------------------- aggregates

def groups(org, text):
    """The rows of an aggregate query without their attributes, each as pairs in the order of the columns."""
    answer = run_query(org, text)
    assert answer["totalSize"] == len(answer["records"]) and answer["done"] is True
    assert all(r["attributes"] == {"type": "AggregateResult"} for r in answer["records"])
    return [{k: v for k, v in r.items() if k != "attributes"} for r in answer["records"]]


@pytest.mark.parametrize("tail, size", [("", 8), ("WHERE IsClosed = true", 4), ("LIMIT 3", 3), ("WHERE Name = 'x'", 0)])
def test_count_without_a_field(org, tail, size):
    assert run_query(org, f"SELECT count() FROM Opportunity {tail}") == {"totalSize": size, "done": True, "records": []}


@pytest.mark.parametrize("text, expected", [
    ("SELECT COUNT(Id), COUNT(Amount), COUNT_DISTINCT(Amount) FROM Opportunity",
     [{"expr0": 8, "expr1": 6, "expr2": 5}]),
    ("SELECT SUM(Amount) total, MIN(CloseDate), MAX(Amount) FROM Opportunity",
     [{"total": 9750.5, "expr0": "2025-08-12", "expr1": 4000}]),
    ("SELECT AVG(NumberOfEmployees), SUM(NumberOfEmployees) FROM Account", [{"expr0": 63.75, "expr1": 255}]),
    ("SELECT SUM(Weight__c) FROM Thing__c", [{"expr0": 0.3}]),
    ("SELECT MIN(Name), MAX(Name) FROM User", [{"expr0": "Ada Bell", "expr1": "cara Diaz"}]),
    ("SELECT MIN(StageName), MAX(StageName) FROM Opportunity", [{"expr0": "Discovery", "expr1": "Lost"}]),
    ("SELECT COUNT(Id), SUM(Amount), MAX(Name) FROM Opportunity WHERE Name = 'x'",
     [{"expr0": 0, "expr1": None, "expr2": None}]),
    ("SELECT StageName, COUNT(Id) n, SUM(Amount) FROM Opportunity GROUP BY StageName ORDER BY StageName",
     [{"StageName": "Discovery", "n": 2, "expr0": 1000}, {"StageName": "Proposal", "n": 2, "expr0": 3000.5},
      {"StageName": "Won", "n": 3, "expr0": 5750}, {"StageName": "Lost", "n": 1, "expr0": None}]),
    ("SELECT stagename FROM Opportunity GROUP BY StageName HAVING COUNT(Id) > 1 ORDER BY COUNT(Id) DESC, StageName",
     [{"StageName": "Won"}, {"StageName": "Discovery"}, {"StageName": "Proposal"}]),
    ("SELECT Account.Name, COUNT(Id) FROM Opportunity GROUP BY Account.Name ORDER BY Account.Name LIMIT 2",
     [{"Name": None, "expr0": 1}, {"Name": "O'Hara Foods", "expr0": 2}]),
    ("SELECT Name who, Account.Name firm FROM Contact WHERE Title = 'buyer' GROUP BY Name, Account.Name ORDER BY Name",
     [{"who": "Jane Smith", "firm": "Tarn Mills"}, {"who": "Smithy Jones", "firm": "tarn Mills North"}]),
    ("SELECT CALENDAR_YEAR(CloseDate) y, CALENDAR_QUARTER(CloseDate), COUNT(Id) FROM Opportunity WHERE Amount != null "
     "GROUP BY CALENDAR_YEAR(CloseDate), CALENDAR_QUARTER(CloseDate) ORDER BY CALENDAR_YEAR(CloseDate), "
     "CALENDAR_QUARTER(CloseDate) DESC",
     [{"y": 2025, "expr0": 3, "expr1": 1}, {"y": 2026, "expr0": 4, "expr1": 1}, {"y": 2026, "expr0": 3, "expr1": 4}]),
    ("SELECT DAY_ONLY(CreatedDate) d FROM Account GROUP BY DAY_ONLY(CreatedDate) ORDER BY DAY_ONLY(CreatedDate) DESC "
     "LIMIT 1 OFFSET 1", [{"d": "2026-08-11"}]),
    ("SELECT OwnerId, MAX(CloseDate) FROM Opportunity GROUP BY OwnerId HAVING MAX(CloseDate) > THIS_MONTH "
     "AND OwnerId != null", [{"OwnerId": sf("EMP-3"), "expr0": "2026-12-31"}]),
    ("SELECT IsClosed FROM Opportunity GROUP BY IsClosed HAVING IsClosed = true OR SUM(Amount) = null",
     [{"IsClosed": True}]),
    ("SELECT Name FROM Account WHERE Name = 'x' GROUP BY Name", [])])
def test_aggregates(org, text, expected):
    assert groups(org, text) == expected


# ---------------------------------------------------------------- what is refused

@pytest.mark.parametrize("text, part", [
    ("SELECT TYPEOF What WHEN Account THEN Name END FROM Task", "TYPEOF"),
    ("SELECT Id FROM Account WITH SECURITY_ENFORCED", "WITH"),
    ("SELECT Id FROM Account WHERE Name = 'x' WITH USER_MODE LIMIT 1", "WITH"),
    ("SELECT Id FROM Account USING SCOPE mine", "USING SCOPE"),
    ("SELECT Id FROM Account LIMIT 1 FOR VIEW", "FOR VIEW"), ("SELECT Id FROM Account FOR UPDATE", "FOR UPDATE"),
    ("SELECT Id FROM Account FOR REFERENCE", "FOR REFERENCE"), ("SELECT Id FROM Account ALL ROWS", "ALL ROWS"),
    ("SELECT Id FROM Account UPDATE TRACKING", "UPDATE TRACKING"),
    ("SELECT Type, COUNT(Id) FROM Account GROUP BY ROLLUP(Type)", "GROUP BY ROLLUP"),
    ("SELECT Type, COUNT(Id) FROM Account GROUP BY CUBE(Type)", "GROUP BY CUBE"),
    ("SELECT toLabel(Type) FROM Account", "toLabel"), ("SELECT Id FROM Account WHERE toLabel(Type) = 'x'", "toLabel"),
    ("SELECT FORMAT(Amount) FROM Opportunity", "FORMAT"),
    ("SELECT convertCurrency(Amount) FROM Opportunity", "convertCurrency"),
    ("SELECT Id FROM Account WHERE DISTANCE(Spot__c, GEOLOCATION(1, 2), 'km') < 5", "DISTANCE"),
    ("SELECT MAX(convertCurrency(Amount)) FROM Opportunity", "convertCurrency"),
    ("SELECT Id FROM Opportunity WHERE FISCAL_YEAR(CloseDate) = 2026", "FISCAL_YEAR"),
    ("SELECT Id FROM Opportunity WHERE HOUR_IN_DAY(CreatedDate) = 1", "HOUR_IN_DAY"),
    ("SELECT (SELECT Id FROM Contacts OFFSET 1) FROM Account", "OFFSET in a subquery")])
def test_parts_that_are_not_played_are_refused_by_name(org, text, part):
    caught = refused(run_query, org, text)
    assert caught.code == "MALFORMED_QUERY"
    assert caught.message.startswith(f"{part} is a part of SOQL that is not played here (line 1, character ")


@pytest.mark.parametrize("text, word", [
    ("", "empty"), ("  ", "empty"), ("UPDATE Account", "SELECT"), ("SELECT FROM Account", "FROM"),
    ("SELECT Id", "FROM"), ("SELECT Id FROM", "object"), ("SELECT Id, FROM Account", "FROM"),
    ("SELECT * FROM Account", "FIELDS(ALL)"), ("SELECT COUNT(*) FROM Account", "COUNT()"),
    ("SELECT DISTINCT Name FROM Account", "DISTINCT"), ("SELECT Id Name FROM Account", "comma"),
    ("SELECT Name AS n FROM Account GROUP BY Name", "AS"), ("SELECT Id FROM Account AS a", "AS"),
    ("SELECT Id FROM Account JOIN Contact", "JOIN"), ("SELECT Id FROM Contact c, c.Account a", "one object"),
    ("SELECT Id FROM Account;", ";"), ("SELECT Id FROM Account LIMIT 1 WHERE Name = 'x'", "WHERE"),
    ("SELECT Id FROM Account OFFSET 1 LIMIT 1", "LIMIT"), ("SELECT Id FROM Account LIMIT -1", "whole number"),
    ("SELECT Id FROM Account LIMIT 1.5", "whole number"), ("SELECT Id FROM Account LIMIT x", "whole number"),
    ("SELECT Id FROM Account WHERE", "a field"), ("SELECT Id FROM Account WHERE Name", "comparison"),
    ("SELECT Id FROM Account WHERE Name =", "a value"), ("SELECT Id FROM Account WHERE Name = Tarn", "Tarn"),
    ("SELECT Id FROM Account WHERE Name == 'x'", "="), ('SELECT Id FROM Account WHERE Name = "x"', "single quotes"),
    ("SELECT Id FROM Account WHERE Name = 'x", "closing"), ("SELECT Id FROM Account WHERE Name = 'a\\q'", "\\q"),
    ("SELECT Id FROM Account WHERE Name = 'a\\u00g0'", "hexadecimal"),
    ("SELECT Id FROM Account WHERE Name = 'a\\%'", "LIKE"), ("SELECT Id FROM Account WHERE Name = :name", "bound"),
    ("SELECT Id FROM Account WHERE (Name = 'x'", ")"), ("SELECT Id FROM Account WHERE Name = 'x')", ")"),
    ("SELECT Id FROM Account WHERE Name = 'x' AND Name = 'y' OR Name = 'z'", "mixed"),
    ("SELECT Id FROM Account WHERE Name = 'x' AND NOT Name = 'y'", "brackets"),
    ("SELECT Id FROM Account WHERE NOT Name = 'x' AND Name = 'y'", "brackets"),
    ("SELECT Id FROM Account WHERE Name NOT LIKE 'x'", "NOT LIKE"), ("SELECT Id FROM Account WHERE Name IN 'x'", "IN"),
    ("SELECT Id FROM Account WHERE Name IN ()", "a value"), ("SELECT Id FROM Account AND Name = 'x'", "AND"),
    ("SELECT Id FROM Account WHERE COUNT(Id) > 1", "HAVING"), ("SELECT LOWER(Name) FROM Account", "LOWER"),
    ("SELECT Id FROM Account WHERE CreatedDate = LAST_N_DAYS", "LAST_N_DAYS"),
    ("SELECT Id FROM Account WHERE CreatedDate = LAST_N_DAYS: 3", "LAST_N_DAYS"),
    ("SELECT Id FROM Account WHERE CreatedDate = LAST_N_WEEKS:0", "LAST_N_WEEKS"),
    ("SELECT Id FROM Account WHERE CreatedDate = N_YEARS_AGO:9999", "calendar"),
    ("SELECT Id FROM Account WHERE CreatedDate > LAST_N_YEARS:327", "1700-01-01"),
    ("SELECT Id FROM Account WHERE CreatedDate < NEXT_N_YEARS:1975", "4000-12-31"),
    ("SELECT Id FROM Opportunity WHERE CloseDate = 1699-12-31", "1699-12-31"),
    ("SELECT Id FROM Opportunity WHERE CloseDate IN (2026-01-01, 4001-01-01)", "4001-01-01"),
    ("SELECT Id FROM Account WHERE CreatedDate > 1700-01-01T00:30:00+01:00", "1700-01-01T00:30:00+01:00"),
    ("SELECT Id FROM Account WHERE CreatedDate < 4000-12-31T23:30:00-01:00", "4000-12-31T23:30:00-01:00"),
    ("SELECT Id FROM Opportunity WHERE CloseDate IN (TODAY)", "TODAY"),
    ("SELECT Id FROM Opportunity WHERE CloseDate = 2026-02-30", "2026-02-30"),
    ("SELECT Id FROM Opportunity WHERE CloseDate = 2026-2-3", "2026-"),
    ("SELECT Id FROM Account WHERE CreatedDate = 2026-08-12T09:00:00", "time zone"),
    ("SELECT Id FROM Account WHERE NumberOfEmployees = 12abc", "12a"),
    ("SELECT FIELDS(ALL) FROM Account", "200"), ("SELECT FIELDS(CUSTOM) FROM Account LIMIT 201", "200"),
    ("SELECT FIELDS(SOME) FROM Account", "STANDARD"),
    # aggregates
    ("SELECT Name, COUNT(Id) FROM Account", "Name"), ("SELECT Name, COUNT(Id) FROM Account GROUP BY Type", "Name"),
    ("SELECT CALENDAR_YEAR(CloseDate) FROM Opportunity", "GROUP BY"), ("SELECT COUNT(), Id FROM Account", "COUNT()"),
    ("SELECT COUNT() FROM Account ORDER BY Name", "COUNT()"), ("SELECT COUNT() FROM Account GROUP BY Name", "COUNT()"),
    ("SELECT SUM() FROM Account", "SUM"), ("SELECT SUM(Name) FROM Account", "SUM"),
    ("SELECT MAX(IsClosed) FROM Opportunity", "MAX"), ("SELECT COUNT(Id) FROM Account LIMIT 1", "LIMIT"),
    ("SELECT COUNT(Id) FROM Account HAVING COUNT(Id) > 1", "HAVING"),
    ("SELECT Type FROM Account GROUP BY Type HAVING Name = 'x'", "Name"),
    ("SELECT Type FROM Account GROUP BY Type ORDER BY Name", "Name"),
    ("SELECT Id FROM Account ORDER BY COUNT(Id)", "COUNT"),
    ("SELECT Name, Account.Name FROM Contact GROUP BY Name, Account.Name", "alias"),
    ("SELECT Amount FROM Opportunity GROUP BY Amount", "grouped"),
    ("SELECT CreatedDate FROM Account GROUP BY CreatedDate", "DAY_ONLY"),
    ("SELECT DAY_ONLY(CloseDate) FROM Opportunity GROUP BY DAY_ONLY(CloseDate)", "datetime"),
    ("SELECT CALENDAR_YEAR(Name) FROM Account GROUP BY CALENDAR_YEAR(Name)", "date"),
    ("SELECT Type, (SELECT Id FROM Contacts) FROM Account GROUP BY Type", "subquery"),
    ("SELECT (SELECT COUNT(Id) FROM Contacts) FROM Account", "aggregate"),
    ("SELECT Id FROM Opportunity ORDER BY Description", "Description"),
    # subqueries after IN
    ("SELECT Id, COUNT(Name) FROM Account GROUP BY Id HAVING Id IN (SELECT AccountId FROM Contact)", "HAVING"),
    ("SELECT Id FROM Contact WHERE Account.Id IN (SELECT Id FROM Account)", "Write AccountId in its place"),
    ("SELECT Id FROM Contact WHERE Account.OwnerId NOT IN (SELECT Id FROM User)", "goes through a relationship"),
    ("SELECT Id FROM Task WHERE What.Id IN (SELECT Id FROM Account)", "Write WhatId in its place"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT WhatId FROM Task)", "cannot read Task, Event or Note"),
    ("SELECT Id FROM Account WHERE Id NOT IN (SELECT WhatId FROM Task WHERE Subject = 'x')", "cannot read Task"),
    ("SELECT (SELECT Id FROM Contacts WHERE AccountId IN (SELECT AccountId FROM Opportunity)) FROM Account",
     "inside another subquery"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT COUNT(AccountId) FROM Contact)", "COUNT cannot stand"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT COUNT() FROM Contact)", "COUNT cannot stand"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Contact GROUP BY AccountId)", "GROUP BY"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT (SELECT Id FROM Tasks) FROM Opportunity)", "further subquery"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT FIELDS(ALL) FROM Contact)", "one field"),
    ("SELECT Id FROM Account WHERE NOT (Name = 'x' AND Id IN (SELECT AccountId FROM Contact))", "Write NOT IN"),
    ("SELECT Id FROM Account WHERE (NOT Id NOT IN (SELECT AccountId FROM Contact))", "Write IN (SELECT ...)"),
    ("SELECT Id FROM Account WHERE Name IN (SELECT AccountId FROM Contact)", "same object"),
    ("SELECT Id FROM Opportunity WHERE OwnerId IN (SELECT AccountId FROM Contact)", "same object"),
    ("SELECT Id FROM Account ORDER BY " + ", ".join(["Name"] * 33), "at most 32"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT ParentId FROM Account)", "Account"),
    ("SELECT Id FROM Account WHERE Name = 'x' OR Id IN (SELECT AccountId FROM Contact)", "OR"),
    ("SELECT Id FROM Account WHERE NOT Id IN (SELECT AccountId FROM Contact)", "NOT"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT Id, AccountId FROM Contact)", "one field"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Contact LIMIT 1)", "LIMIT"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Contact ORDER BY Name)", "ORDER BY"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT Name FROM Contact)", "same object"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT OwnerId FROM Opportunity)", "same object"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT Account.ParentId FROM Contact)", "own object"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Contact WHERE AccountId IN "
     "(SELECT AccountId FROM Opportunity))", "inside"),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Contact) AND Id IN (SELECT AccountId FROM Contact) "
     "AND Id IN (SELECT AccountId FROM Contact)", "at most 2")])
def test_a_malformed_query_is_refused_and_the_part_is_named(org, text, word):
    caught = refused(run_query, org, text)
    assert caught.code == "MALFORMED_QUERY"
    assert word in caught.message


@pytest.mark.parametrize("where, code", [
    ("Name = 5", "INVALID_FIELD"), ("Name = true", "INVALID_FIELD"), ("Name = TODAY", "INVALID_FIELD"),
    ("Amount = '5'", "INVALID_FIELD"), ("Amount IN (1, 'x')", "INVALID_FIELD"), ("Amount LIKE '5%'", "INVALID_FIELD"),
    ("IsClosed = 'true'", "INVALID_FIELD"), ("IsClosed > false", "INVALID_FIELD"),
    ("IsClosed IN (true)", "INVALID_FIELD"), ("CloseDate = '2026-08-12'", "INVALID_FIELD"),
    ("CloseDate = 2026-08-12T00:00:00Z", "INVALID_FIELD"), ("CreatedDate = 2026-08-12", "INVALID_FIELD"),
    ("CloseDate = 2026", "INVALID_FIELD"), ("AccountId LIKE '001%'", "INVALID_FIELD"),
    ("Name INCLUDES ('x')", "INVALID_FIELD"), ("Description = 'x'", "INVALID_FIELD"),
    ("AccountId = 5", "INVALID_FIELD"), ("CALENDAR_YEAR(CloseDate) = '2026'", "INVALID_FIELD"),
    ("AccountId = 'ACC-1'", "INVALID_QUERY_FILTER_OPERATOR"), ("Id IN ('abc')", "INVALID_QUERY_FILTER_OPERATOR")])
def test_a_value_or_an_operator_that_does_not_fit_the_field(org, where, code):
    assert refused(run_query, org, f"SELECT Id FROM Opportunity WHERE {where}").code == code


def test_a_text_that_is_too_long_or_too_deep_is_refused(org):
    start = "SELECT Id FROM Account WHERE "
    for text, word in ((start + "NumberOfEmployees = " + "9" * 5000, "digits"),
                       (start + "(" * 400 + "Name = 'x'" + ")" * 400, "deep"),
                       (start + "Name = '" + "x" * 100_000 + "'", "longer")):
        caught = refused(run_query, org, text)
        assert caught.code == "MALFORMED_QUERY" and word in caught.message
    for text in ("FIND {" + "(" * 400 + "smith" + ")" * 400 + "}", "FIND {" + "x" * 100_000 + "}"):
        assert refused(run_search, org, text).code == "MALFORMED_SEARCH"


def test_an_unknown_field_is_refused_with_the_closest_ones(org):
    caught = refused(run_query, org, "SELECT Id,\n  Stage FROM Opportunity")
    assert (caught.code, caught.message) == ("INVALID_FIELD", "There is no field Stage on Opportunity. Closest in "
                                             "spelling: StageName (line 2, character 3).")


@pytest.mark.parametrize("text, words", [
    ("SELECT Owner.Nam FROM Account", ("Nam", "User", "Name")),
    ("SELECT Ownr.Name FROM Account", ("Ownr", "Account", "Owner")),
    ("SELECT Account FROM Contact", ("Account.Name",)), ("SELECT Id FROM Contact WHERE Nme = 'x'", ("Nme", "Name")),
    ("SELECT Id FROM Contact ORDER BY Nme", ("Nme", "Name")), ("SELECT COUNT(Nme) FROM Contact", ("Nme", "Name")),
    ("SELECT What.Nme FROM Task", ("Nme", "Account or Opportunity")), ("SELECT What FROM Task", ("What.Name",)),
    ("SELECT Id, Name, id FROM Account", ("twice",)),
    ("SELECT FIELDS(STANDARD), Name FROM Account", ("twice",)),
    ("SELECT COUNT(Id) n, Type FROM Account GROUP BY Type ORDER BY n", ("field n",)),
    ("SELECT Account.Name FROM Account a", ("Account",))])
def test_invalid_field(org, text, words):
    caught = refused(run_query, org, text)
    assert caught.code == "INVALID_FIELD"
    assert all(word in caught.message for word in words)


@pytest.mark.parametrize("run, text, listed", [
    (run_query, "SELECT Phone FROM Account", "with the object-name Account"),
    (run_query, "SELECT Id FROM Account WHERE Colour__c = 'x'", "with the object-name Account"),
    (run_query, "SELECT Amount FROM Contact ORDER BY Amount", "with the object-name Contact"),
    (run_query, "SELECT Campaign.Name FROM Account", "with the object-name Account"),
    (run_query, "SELECT (SELECT Id FROM Quotes) FROM Account", "with the object-name Account"),
    (run_query, "SELECT Name FROM RecordType", "without an argument"),
    (run_search, "FIND {smith} RETURNING Opportunity(Email)", "with the object-name Opportunity"),
    (run_search, "FIND {smith} RETURNING RecordType", "without an argument")])
def test_a_name_that_is_not_close_is_not_offered(org, run, text, listed):
    message = refused(run, org, text).message
    assert f" No name there is close to it in spelling. getObjectSchema {listed} lists them (line 1, " in message
    assert "Closest" not in message


@pytest.mark.parametrize("run, text, offered", [
    (run_query, "SELECT Nmae FROM Account", "Name"), (run_query, "SELECT City FROM Account", "BillingCity"),
    (run_query, "SELECT Ownr.Name FROM Account", "Owner"), (run_query, "SELECT Id FROM Taks", "Task"),
    (run_query, "SELECT (SELECT Id FROM Contact) FROM Account", "Contacts"),
    (run_search, "FIND {smith} RETURNING Contact(Nmae)", "Name"),
    (run_search, "FIND {smith} RETURNING Oportunity", "Opportunity")])
def test_a_near_miss_is_told_the_name(org, run, text, offered):
    message = refused(run, org, text).message
    assert f" Closest in spelling: {offered} (line 1, " in message and "getObjectSchema" not in message


@pytest.mark.parametrize("text, words", [
    ("SELECT Id FROM Acount", ("Acount", "Account")), ("SELECT (SELECT Id FROM Contact) FROM Account", ("Contacts",)),
    ("SELECT Id FROM Account.Contacts", ("Account.Contacts",)),
    ("SELECT Id FROM Account WHERE Id IN (SELECT AccountId FROM Nothing)", ("Nothing",))])
def test_invalid_type(org, text, words):
    caught = refused(run_query, org, text)
    assert caught.code == "INVALID_TYPE"
    assert all(word in caught.message for word in words)


def test_an_offset_above_2000(org):
    assert refused(run_query, org, "SELECT Id FROM Account OFFSET 2001").code == "NUMBER_OUTSIDE_VALID_RANGE"


# ---------------------------------------------------------------- layout, and nothing kept

def test_layout_gives_every_field_or_the_ones_asked_for(org):
    rows = org.rows("Thing__c")[:1]
    assert layout(org, "thing__C", rows) == {"totalSize": 1, "done": True, "records": [
        {"attributes": at("ZZT-1"), "Id": sf("ZZT-1"), "Name": "Smith anvil", "Account__c": sf("ACC-1"),
         "Weight__c": 0.1, "External_Id__c": "ZZT-1"}]}
    assert layout(org, "Thing__c", rows, ["name", "Account__r.Name"])["records"] == [
        {"attributes": at("ZZT-1"), "Name": "Smith anvil", "Account__r": {"attributes": at("ACC-1"),
                                                                          "Name": "Tarn Mills"}}]
    assert layout(org, "Thing__c", []) == {"totalSize": 0, "done": True, "records": []}
    for name, fields, code in (("Nothing", None, "INVALID_TYPE"), ("Thing__c", ["Nme"], "INVALID_FIELD")):
        with pytest.raises(QueryError) as caught:
            layout(org, name, rows, fields)
        assert caught.value.code == code


def test_the_same_text_gives_the_same_answer(org):
    query = "SELECT Name, (SELECT Id FROM Contacts) FROM Account WHERE CreatedDate = THIS_YEAR ORDER BY Name"
    search = "FIND {smith*} RETURNING Contact(Id, Name), Opportunity"
    assert run_query(org, query) == run_query(org, query)
    assert run_search(org, search) == run_search(org, search)


# ---------------------------------------------------------------- SOSL

def keys(org, text):
    """The company's keys behind the records a search gives, in the order of the answer."""
    answer = run_search(org, text)
    assert list(answer) == ["searchRecords"]
    return " ".join(ids.from_sf(r["attributes"]["url"].rsplit("/", 1)[1])[1] for r in answer["searchRecords"])


def test_a_search_gives_the_products_layout(org):
    text = "find {SMITH} in name fields returning contact(name, EMAIL), Account, Opportunity(Id, Name)"
    assert run_search(org, text) == {"searchRecords": [
        {"attributes": at("CON-1"), "Name": "Jane Smith", "Email": "jane.smith@tarnmills.example"},
        {"attributes": at("CON-2"), "Name": "John Smith", "Email": None}]}


def test_without_returning_every_searchable_object_gives_its_id(org):
    assert run_search(org, "FIND {smith}") == {"searchRecords": [
        {"attributes": at(key), "Id": sf(key)} for key in ("CON-1", "CON-2", "OPP-1")]}


@pytest.mark.parametrize("search, expected", [
    ("smith", "CON-1 CON-2"), ("smith*", "CON-1 CON-2 CON-3"), ("smit?", "CON-1 CON-2"), ("s*h", "CON-1 CON-2"),
    ("smit", ""), ("jane smith", "CON-1"), ("smith jane", "CON-1"), ("jane AND smith", "CON-1"),
    ("jane or ana", "CON-1 CON-4"), ("smith AND NOT jane", "CON-2"), ("smith and not (jane OR john)", ""),
    ("(jane OR john) AND manager", "CON-2"), ("jane OR john AND manager", "CON-1 CON-2"),
    ('"site manager"', "CON-2"), ("site manager", "CON-2 CON-6"), ('"Smith Jane"', ""),
    ('"jane smith" OR "jo mills"', "CON-1 CON-6"), ("tarnmills.example", "CON-1 CON-6"), ("jo@tarnmills*", "CON-6"),
    ("0113", "CON-1 CON-4"), ("jane\\-smith", "CON-1"), ("jane-smith", "CON-1"), ("jane \\& smith", "CON-1"),
    ("nobody", "")])
def test_the_words_of_a_search(org, search, expected):
    assert keys(org, f"FIND {{{search}}} RETURNING Contact") == expected


def test_a_quote_mark_in_a_name(org):
    for written in ("O'Hara", "o\\'hara"):
        assert keys(org, f"FIND {{{written}}} RETURNING Account") == "ACC-5"


@pytest.mark.parametrize("group, search, expected", [
    ("", "tarnmills", "ACC-1 CON-1 CON-6"), ("IN ALL FIELDS", "tarnmills", "ACC-1 CON-1 CON-6"),
    ("IN NAME FIELDS", "mills", "ACC-1 ACC-2 CON-6"), ("IN EMAIL FIELDS", "smith*", "CON-1 CON-3"),
    ("IN PHONE FIELDS", "496", "CON-1 CON-4"), ("IN PHONE FIELDS", "smith", ""),
    ("IN NAME FIELDS", "buyer", "")])
def test_search_groups(org, group, search, expected):
    assert keys(org, f"FIND {{{search}}} {group} RETURNING Account, Contact") == expected


def test_ids_numbers_and_dates_are_not_searched(org):
    assert keys(org, "FIND {2026 OR 120 OR 001*} RETURNING Account, Task") == ""


@pytest.mark.parametrize("returning, expected", [
    ("Contact(Id WHERE Title = 'Buyer')", "CON-1 CON-3"),
    ("Contact(Id WHERE Account.Name LIKE 'tarn mills')", "CON-1 CON-2"),
    ("Contact(Id ORDER BY Name DESC)", "CON-3 CON-2 CON-1"), ("Contact(Id LIMIT 2)", "CON-1 CON-2"),
    ("Contact(Id, Name WHERE Email != null ORDER BY Name DESC NULLS LAST LIMIT 1)", "CON-3"),
    ("Contact LIMIT 2", "CON-1 CON-2"), ("Contact, Opportunity LIMIT 2", "CON-1 OPP-1"),
    ("Opportunity, Contact LIMIT 3", "OPP-1 CON-1 CON-2"), ("Contact LIMIT 0", "")])
def test_what_returning_takes(org, returning, expected):
    assert keys(org, f"FIND {{smith*}} IN ALL FIELDS RETURNING {returning}") == expected


def test_at_most_2000_records():
    org = SmallOrg()
    org.held["Contact"] = [{"Id": ids.to_sf("Contact", f"CON-{n}"), "Name": "Smith"} for n in range(1, 2101)]
    assert len(run_search(org, "FIND {smith} RETURNING Contact")["searchRecords"]) == 2000


@pytest.mark.parametrize("text", [
    "", "FIND", "FIND smith", "FIND 'smith'", "SELECT Id FROM Account", "FIND {smith", "FIND {}", "FIND {a}",
    "FIND {a*}",
    "FIND {*smith}", "FIND {?mith}", 'FIND {"smith}', 'FIND {"smi*"}', "FIND {smith AND}", "FIND {OR smith}",
    "FIND {smith OR NOT jane}", "FIND {NOT smith}", "FIND {smith NOT jane}", "FIND {(smith}", "FIND {smith)}",
    "FIND {smith & jones}", "FIND {smith + jones}", "FIND {smi\\th}", "FIND {smi{th}", "FIND {-smith}",
    "FIND {smith} IN SIDEBAR FIELDS", "FIND {smith} IN NAME", "FIND {smith} IN TITLE FIELDS",
    "FIND {smith} RETURNING", "FIND {smith} RETURNING Contact,", "FIND {smith} RETURNING Contact()",
    "FIND {smith} RETURNING Contact(Id", "FIND {smith} RETURNING Contact(WHERE Name = 'x')",
    "FIND {smith} RETURNING Contact(Id WHERE Name)", "FIND {smith} RETURNING Contact(Id WHERE Name = 'x' LIMIT)",
    "FIND {smith} RETURNING Contact(Id LIMIT 1 OFFSET 1)", "FIND {smith} RETURNING Contact(Account.Name)",
    "FIND {smith} RETURNING Contact(toLabel(Name))", "FIND {smith} RETURNING Contact(COUNT(Id))",
    "FIND {smith} RETURNING Opportunity(DAY_ONLY(CreatedDate))", "FIND {smith} RETURNING Contact, Contact",
    "FIND {smith} LIMIT 2001", "FIND {smith} LIMIT 1 LIMIT 1", "FIND {smith} WITH SNIPPET",
    "FIND {smith} RETURNING Contact WITH DATA CATEGORY x", "FIND {smith} UPDATE TRACKING", "FIND {smith} and more"])
def test_a_malformed_search(org, text):
    assert refused(run_search, org, text).code == "MALFORMED_SEARCH"


@pytest.mark.parametrize("returning, code", [
    ("Contct", "INVALID_TYPE"), ("Thing__c", "INVALID_TYPE"), ("Contact(Nme)", "INVALID_FIELD"),
    ("Contact(Id WHERE Nme = 'x')", "INVALID_FIELD"), ("Contact(Id WHERE Name = 5)", "INVALID_FIELD"),
    ("Contact(Id WHERE AccountId = 'x')", "INVALID_QUERY_FILTER_OPERATOR")])
def test_names_and_values_in_a_search_that_do_not_fit(org, returning, code):
    assert refused(run_search, org, f"FIND {{smith}} RETURNING {returning}").code == code


# ---------------------------------------------------------------- dates at the edges, and patterns

@pytest.mark.parametrize("word, first, after", [
    ("LAST_90_DAYS", "2026-05-14", "2026-08-13"), ("NEXT_90_DAYS", "2026-08-13", "2026-11-11"),
    ("LAST_N_DAYS:1", "2026-08-11", "2026-08-13"), ("NEXT_N_DAYS:1", "2026-08-13", "2026-08-14"),
    ("N_DAYS_AGO:1", "2026-08-11", "2026-08-12"), ("THIS_WEEK", "2026-08-09", "2026-08-16"),
    ("LAST_N_WEEKS:2", "2026-07-26", "2026-08-09"), ("NEXT_N_WEEKS:2", "2026-08-16", "2026-08-30"),
    ("LAST_N_MONTHS:2", "2026-06-01", "2026-08-01"), ("NEXT_N_MONTHS:2", "2026-09-01", "2026-11-01"),
    ("LAST_N_QUARTERS:2", "2026-01-01", "2026-07-01"), ("NEXT_N_QUARTERS:2", "2026-10-01", "2027-04-01"),
    ("LAST_N_FISCAL_QUARTERS:2", "2026-01-01", "2026-07-01"), ("LAST_N_YEARS:2", "2024-01-01", "2026-01-01"),
    ("NEXT_N_YEARS:2", "2027-01-01", "2029-01-01"), ("LAST_N_FISCAL_YEARS:2", "2024-01-01", "2026-01-01")])
def test_the_first_and_the_last_day_of_a_date_literal(word, first, after):
    name, _, number = word.partition(":")
    held = COUNTED_DATES[name](int(number)) if number else FIXED_DATES[name]
    assert tuple(day.isoformat() for day in date_range(SmallOrg.today, *held)) == (first, after)


def test_a_pattern_fits_the_same_texts_as_a_plain_reading_of_it():
    """Every pattern of up to five parts on every text of up to four letters, against a slow and simple reading."""
    def simple(pattern, text):
        if not pattern:
            return not text
        if pattern[0] == MANY:
            return any(simple(pattern[1:], text[i:]) for i in range(len(text) + 1))
        return bool(text) and pattern[0] in (ONE, text[0]) and simple(pattern[1:], text[1:])

    texts = ["".join(letters) for size in range(5) for letters in itertools.product("ab", repeat=size)]
    for size in range(6):
        for pattern in itertools.product(("a", "b", MANY, ONE), repeat=size):
            fits = pattern_test(pattern)
            assert [text for text in texts if fits(text)] == [text for text in texts if simple(pattern, text)], pattern


# ---------------------------------------------------------------- whatever the text is, an answer or a refusal

CODES = {"MALFORMED_QUERY", "INVALID_FIELD", "INVALID_TYPE", "INVALID_QUERY_FILTER_OPERATOR", "NUMBER_OUTSIDE_VALID_RANGE",
         "QUERY_TOO_COMPLICATED"}
SEARCH_CODES = {"MALFORMED_SEARCH", "INVALID_FIELD", "INVALID_TYPE", "INVALID_QUERY_FILTER_OPERATOR"}


def outcome(run, org, text):
    """The code of a refusal, or "" for an answer. Anything else that is raised fails the test."""
    try:
        answer = run(org, text)
    except QueryError as caught:
        assert caught.code in (CODES if run is run_query else SEARCH_CODES)
        assert 10 < len(caught.message) < 1100 and caught.message.isprintable()
        return caught.code
    assert list(answer) == (["totalSize", "done", "records"] if run is run_query else ["searchRecords"])
    return ""


W = "SELECT Id FROM Account WHERE "
BAD = "MALFORMED_QUERY"
ANY_QUERY = {
    "nothing": ("", BAD), "blanks": (" \t\r\n\u00a0\u2003", BAD),
    "100,001 characters": ("SELECT Id FROM Account".ljust(100_001), BAD),
    "100,000 characters": ("SELECT Id FROM Account".ljust(100_000), ""),
    "50 levels of brackets": (W + "(" * 49 + "Name = 'x'" + ")" * 49, ""),
    "60 levels of brackets": (W + "(" * 60 + "Name = 'x'" + ")" * 60, BAD),
    "60 levels of NOT": (W + "(NOT " * 60 + "Name = 'x'" + ")" * 60, BAD),
    "brackets only": (W + "(" * 90_000, BAD),
    "a thousand values after IN": (W + "Name IN (" + ", ".join(f"'n{i}'" for i in range(1000)) + ")", ""),
    "a thousand conditions": (W + " OR ".join(f"(Name = 'n{i}')" for i in range(1000)), ""),
    "a quote left open": (W + "Name = 'x", BAD), "one quote": ("'", BAD), "a bracket left open": (W + "(Name = 'x'", BAD),
    "a list left open": (W + "Name IN ('x'", BAD), "a bracket too many": (W + "Name = 'x'))", BAD),
    "a child subquery left open": ("SELECT Id, (SELECT Id FROM Contacts FROM Account", BAD),
    "a backslash at the end": (W + "Name = 'x\\", BAD), "a backslash alone": ("\\", BAD),
    "an escape of a letter it does not know": (W + "Name = '\\\u00e9'", BAD),
    "half a pair of a character": (W + "Name = '\\ud83d'", ""), "a lone surrogate": ("SELECT \ud83d FROM Account", BAD),
    "letters of other scripts in a text": (W + "Name = '\u5854\u6069\u97e6\u5c14 \u0627\u0644\u0639\u0631\u0628\u064a\u0629 \U0001f600'", ""),
    "a letter that folds to two": (W + "Name LIKE '\u0130_\u00df%'", ""),
    "a letter of another script in a name": ("SELECT N\u00e4me FROM Account", BAD),
    "an object in another script": ("SELECT Id FROM \u5ba2\u6237", BAD),
    "a digit of another script": (W + "NumberOfEmployees = \u0665", BAD),
    "control characters in a text": (W + "Name = 'a\x00b\x07\x1b'", ""),
    "a control character": ("SELECT Id\x00 FROM Account", BAD), "a mark that turns text round": ("SELECT \u202eId FROM Account", BAD),
    "a number of 30 digits": (W + "NumberOfEmployees < " + "9" * 30, ""),
    "a number of 40 digits": (W + "NumberOfEmployees = " + "9" * 40, BAD),
    "a fraction of 40 digits": (W + "NumberOfEmployees = 0." + "1" * 40, BAD),
    "a number with an exponent": (W + "NumberOfEmployees = 1e5", BAD), "two points": (W + "NumberOfEmployees = 1.2.3", BAD),
    "two signs": (W + "NumberOfEmployees = --1", BAD),
    "30 February": ("SELECT Id FROM Opportunity WHERE CloseDate = 2026-02-30", BAD),
    "month 13": ("SELECT Id FROM Opportunity WHERE CloseDate = 2026-13-01", BAD),
    "the year 0": ("SELECT Id FROM Opportunity WHERE CloseDate = 0000-01-01", BAD),
    "hour 25": (W + "CreatedDate = 2026-01-01T25:00:00Z", BAD), "second 61": (W + "CreatedDate = 2026-01-01T10:00:61Z", BAD),
    "a time without seconds": (W + "CreatedDate = 2026-01-01T10:00Z", BAD),
    "an offset of 99 hours": (W + "CreatedDate = 2026-01-01T10:00:00+99:00", BAD),
    "an offset of 99 minutes": (W + "CreatedDate = 2026-01-01T10:00:00+01:99", BAD),
    "before the first day there is": (W + "CreatedDate = 0001-01-01T00:00:00+10:00", BAD),
    "after the last day there is": (W + "CreatedDate = 9999-12-31T23:59:59-10:00", BAD),
    "a date literal with a huge number": (W + "CreatedDate = LAST_N_DAYS:" + "9" * 30, BAD),
    "a month literal with a huge number": (W + "CreatedDate = NEXT_N_MONTHS:" + "9" * 30, BAD),
    "a date literal with a number of 40 digits": (W + "CreatedDate = LAST_N_DAYS:" + "9" * 40, BAD),
    "a date literal with a sign": (W + "CreatedDate = LAST_N_DAYS:-1", BAD),
    "LIMIT with a plus": ("SELECT Id FROM Account LIMIT +1", BAD), "LIMIT with a minus": ("SELECT Id FROM Account LIMIT -1", BAD),
    "LIMIT with a point": ("SELECT Id FROM Account LIMIT 1.0", BAD), "LIMIT in quotes": ("SELECT Id FROM Account LIMIT '1'", BAD),
    "a huge LIMIT": ("SELECT Id FROM Account LIMIT " + "9" * 30, ""),
    "a huge LIMIT and an OFFSET": ("SELECT Id FROM Account LIMIT " + "9" * 30 + " OFFSET 2", ""),
    "OFFSET with a minus": ("SELECT Id FROM Account OFFSET -1", BAD), "OFFSET with a point": ("SELECT Id FROM Account OFFSET 1.5", BAD),
    "a huge OFFSET": ("SELECT Id FROM Account OFFSET " + "9" * 30, "NUMBER_OUTSIDE_VALID_RANGE"),
    "a subquery after =": (W + "Id = (SELECT AccountId FROM Contact)", BAD),
    "a subquery before =": (W + "(SELECT Id FROM Contacts) = 1", BAD),
    "a subquery after LIKE": (W + "Name LIKE (SELECT Name FROM Contact)", BAD),
    "a subquery after INCLUDES": (W + "Type INCLUDES (SELECT Name FROM Contact)", BAD),
    "a subquery in a list": (W + "Id IN ('x', (SELECT AccountId FROM Contact))", BAD),
    "a subquery after FROM": ("SELECT Id FROM (SELECT Id FROM Account)", BAD),
    "a subquery in an aggregate": ("SELECT COUNT((SELECT Id FROM Contacts)) FROM Account", BAD),
    "a subquery in GROUP BY": ("SELECT COUNT(Id) FROM Account GROUP BY (SELECT Id FROM Contacts)", BAD),
    "a subquery in ORDER BY": ("SELECT Id FROM Account ORDER BY (SELECT Id FROM Contacts)", BAD),
    "a subquery after LIMIT": ("SELECT Id FROM Account LIMIT (SELECT COUNT() FROM Contact)", BAD),
    "a subquery with an alias": ("SELECT (SELECT Id FROM Contacts) c FROM Account", BAD),
    "the same children twice": ("SELECT (SELECT Id FROM Contacts), (SELECT Name FROM contacts) FROM Account", BAD),
    "the same alias twice": ("SELECT COUNT(Id) n, SUM(NumberOfEmployees) N FROM Account", BAD),
    "an alias like a column's own name": ("SELECT COUNT(Id) expr0, COUNT(Name) FROM Account", BAD),
    "an alias like a part of every record": ("SELECT COUNT(Id) attributes FROM Account", BAD),
    "an aggregate in WHERE": (W + "MAX(NumberOfEmployees) > 1", BAD),
    "an aggregate in an aggregate": ("SELECT MAX(COUNT(Id)) FROM Account", BAD),
    "a field of another object": ("SELECT StageName FROM Account", "INVALID_FIELD"),
    "a field of another object with its name": ("SELECT Contact.Email FROM Account", "INVALID_FIELD"),
    "a path that ends in a point": ("SELECT Owner. FROM Account", BAD), "a path of points": ("SELECT ... FROM Account", BAD),
    "a path of a thousand steps": ("SELECT " + "Parent." * 1000 + "Name FROM Account", BAD),
    "a name of 90,000 letters": ("SELECT " + "a" * 90_000 + " FROM Account", "INVALID_FIELD"),
    "an object of 90,000 letters": ("SELECT Id FROM " + "a" * 90_000, "INVALID_TYPE"),
    "a comment": ("SELECT Id FROM Account -- all of them", BAD), "two queries": ("SELECT Id FROM Account; SELECT Id FROM Contact", BAD),
    "words": ("please list all accounts", BAD), "a pattern of 90,000 marks": (W + "Name LIKE '" + "%_" * 45_000 + "'", ""),
    "a pattern of many pieces": (W + "Name LIKE '" + "%a_" * 30_000 + "'", "")}


@pytest.mark.parametrize("kind", ANY_QUERY)
def test_any_query_is_answered_or_refused(org, kind):
    text, code = ANY_QUERY[kind]
    assert outcome(run_query, org, text) == code


S = "MALFORMED_SEARCH"
ANY_SEARCH = {
    "nothing": ("", S), "blanks": (" \n\t", S), "100,001 characters": ("FIND {smith}".ljust(100_001), S),
    "a brace left open": ("FIND {smith", S), "a brace too many": ("FIND {smith}}", S), "two braces": ("FIND {{smith}}", S),
    "no braces": ("FIND smith", S), "the wrong way round": ("FIND }smith{", S), "marks only": ("FIND {%$# @@ ..}", S),
    "a wildcard alone": ("FIND {*}", S), "two wildcards": ("FIND {**}", S), "a question mark alone": ("FIND {?}", S),
    "a wildcard in quotes": ('FIND {"*"}', S), "one letter and a wildcard": ("FIND {s*}", S),
    "operators only": ("FIND {AND OR NOT}", S), "an escaped brace": ("FIND {smith\\}}", ""),
    "a backslash at the end": ("FIND {smith\\", S), "a quote left open": ('FIND {"smith}', S),
    "60 levels of brackets": ("FIND {" + "(" * 60 + "smith" + ")" * 60 + "}", S),
    "50 levels of brackets": ("FIND {" + "(" * 49 + "smith" + ")" * 49 + "}", ""),
    "a thousand words with OR": ("FIND {" + " OR ".join(f"word{i}" for i in range(1000)) + "}", ""),
    "a thousand words": ("FIND {" + " ".join(f"word{i}" for i in range(1000)) + "}", ""),
    "letters of other scripts": ("FIND {\u5854\u6069 \u0627\u0644\u0639\u0631 \u0130\u00df}", ""),
    "control characters": ("FIND {smi\x00th\x07}", ""), "a face": ("FIND {\U0001f600}", S),
    "a name in another script": ("FIND {smith} RETURNING \u5ba2\u6237", S),
    "LIMIT with a sign": ("FIND {smith} LIMIT -1", S), "LIMIT with a point": ("FIND {smith} LIMIT 1.5", S),
    "a huge LIMIT": ("FIND {smith} LIMIT " + "9" * 30, S), "a number of 40 digits": ("FIND {smith} LIMIT " + "9" * 40, S),
    "30 February": ("FIND {smith} RETURNING Account(Id WHERE CreatedDate = 2026-02-30T00:00:00Z)", S),
    "a subquery after RETURNING": ("FIND {smith} RETURNING (SELECT Id FROM Account)", S),
    "a subquery among the fields": ("FIND {smith} RETURNING Account(Id, (SELECT Id FROM Contacts))", S),
    "an aggregate in WHERE": ("FIND {smith} RETURNING Account(Id WHERE COUNT(Id) > 1)", S),
    "a word of 90,000 wildcards": ("FIND {sm" + "?*" * 45_000 + "}", ""),
    "a field twice": ("FIND {smith} RETURNING Contact(Id, id)", "INVALID_FIELD")}


@pytest.mark.parametrize("kind", ANY_SEARCH)
def test_any_search_is_answered_or_refused(org, kind):
    text, code = ANY_SEARCH[kind]
    assert outcome(run_search, org, text) == code


@pytest.mark.parametrize("word", sorted({*RESERVED, *JOINS, *CLAUSES_NOT_PLAYED, *FUNCTIONS_NOT_PLAYED, "FIELDS", "TYPEOF",
                                         "DISTINCT", "AS", "TRUE", "TODAY", "LAST_N_DAYS", "COUNT", "ASC", "FIND"}))
def test_a_keyword_in_the_place_of_a_name_is_refused(org, word):
    for text in ("SELECT {} FROM Account", "SELECT Id, {} FROM Account", "SELECT Id FROM Account WHERE {} = 'x'",
                 "SELECT Id FROM Account WHERE Name = {}", "SELECT Id FROM Account ORDER BY {}", "SELECT Id FROM {}",
                 "SELECT COUNT(Id) FROM Account GROUP BY {}", "SELECT MAX({}) FROM Account", "SELECT {}.Name FROM Account",
                 "SELECT Name, (SELECT Id FROM {}) FROM Account", "SELECT {}(Name) FROM Account"):
        if (word, text[-7:]) != ("NULL", "me = {}") and not (word == "COUNT" and "{}(Name)" in text):
            assert outcome(run_query, org, text.format(word)) in ("MALFORMED_QUERY", "INVALID_FIELD", "INVALID_TYPE")
    for text in ("FIND {{smith}} RETURNING {}", "FIND {{smith}} RETURNING Account({})",
                 "FIND {{smith}} RETURNING Account(Id WHERE {} = 1)"):
        assert outcome(run_search, org, text.format(word)) in ("MALFORMED_SEARCH", "INVALID_FIELD", "INVALID_TYPE")


@pytest.mark.parametrize("run, text", [
    (run_query, "SELECT a.Name, Owner.Name, (SELECT Id, (SELECT Id FROM Tasks) FROM Opportunities WHERE Amount > 5 LIMIT 2) "
                "FROM Account a WHERE NOT (a.Name LIKE 'x%' OR Type IN ('Partner', null)) ORDER BY Name DESC NULLS LAST "
                "LIMIT 5 OFFSET 1"),
    (run_query, "SELECT StageName, CALENDAR_YEAR(CloseDate) y, SUM(Amount) FROM Opportunity WHERE CloseDate > LAST_N_DAYS:30 "
                "AND CreatedDate < 2026-08-12T10:00:00Z GROUP BY StageName, CALENDAR_YEAR(CloseDate) HAVING COUNT(Id) >= 1 "
                "ORDER BY SUM(Amount)"),
    (run_query, "SELECT FIELDS(ALL) FROM Task WHERE WhatId IN (SELECT Id FROM Account WHERE Name != 'x') AND ActivityDate "
                "= 2026-08-10 LIMIT 200"),
    (run_search, "FIND {smith* AND NOT jane} IN ALL FIELDS RETURNING Contact(Id, Name WHERE Email != null ORDER BY Name "
                 "LIMIT 5), Opportunity LIMIT 9")])
def test_a_query_with_a_piece_missing_doubled_or_changed_is_answered_or_refused(org, run, text):
    """Each token of a good text is left out, written twice, changed places with the next one, and replaced in turn."""
    start = text.index("}") + 1 if run is run_search else 0
    places = [token.pos for token in tokenize(text, start)]
    pieces = [text[a:b] for a, b in zip(places, places[1:])]
    head, tried = text[:start] + " ", 0
    assert outcome(run, org, text) == ""
    for i, piece in enumerate(pieces):
        rest = pieces[i + 1:]
        others = ["", piece + " " + piece, "( ", ") ", ", ", "'x' ", "5 ", "null ", "Name ", "Owner.Name ", "TODAY ", "SELECT "]
        for other in others:
            outcome(run, org, head + "".join([*pieces[:i], other, *rest]))
        outcome(run, org, head + "".join([*pieces[:i], *(rest[:1]), " ", piece, *rest[1:]]))
        outcome(run, org, head + "".join(pieces[:i]))
        tried += 1
    assert tried > 15


@pytest.mark.parametrize("run, start, piece, end, code", [
    (run_query, "SELECT ", "COUNT(Name) a{}, ", "COUNT(Id) FROM Contact", "QUERY_TOO_COMPLICATED"),
    (run_query, "SELECT Id FROM Contact WHERE ", "Name LIKE '%a_{}%' OR ", "Name = 'x'", "QUERY_TOO_COMPLICATED"),
    (run_search, "FIND {", "a?*{} OR ", "smith} RETURNING Contact", "MALFORMED_SEARCH")])
def test_what_costs_too_much_is_refused(run, start, piece, end, code):
    """A cost is counted, not a time, so that the same text is always answered the same way."""
    org = SmallOrg()
    org.held["Contact"] = [{"Id": ids.to_sf("Contact", f"CON-{n}"), "Name": f"Smith{n}"} for n in range(1, 2001)]
    text = start + "".join(piece.format(n) for n in range(3000)) + end
    caught = refused(run, org, text)
    assert caught.code == code and "too much work" in caught.message
    assert outcome(run, org, start + "".join(piece.format(n) for n in range(50)) + end) == ""


def test_a_message_is_short_and_can_be_printed(org):
    message = refused(run_query, org, "SELECT Id FROM Account WHERE Name = \x07" + "b" * 5000).message
    assert "U+0007" in message and len(message) < 1100 and re.search(r"\(line 1, character 37\)", message)
