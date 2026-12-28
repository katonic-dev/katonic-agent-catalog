"""The HubSpot door writes, fourth part: the two names of a contact.

The company holds one name for a person. This door reads its first word as firstname and the rest as lastname, and writes
by the same rule, for a person at an account and for the person of an enquiry alike. Everything is read from the company's
own records as well as from the answer. The tests that are only refused share one app that nothing else writes to.
"""

import pytest
from fastapi.testclient import TestClient

from company_demo.named.hubspot.portal import names_of
from company_demo.named.salesforce.ids import to_sf as sf
from conftest import create_app, make_env
from test_named_hubspot_changes import (CREATE, app, ask, client, create, not_changed, not_made, one_input,  # noqa: F401
                                        rec, says, show, store, update)
from test_named_hubspot_changes_doors import make_there, other_door
from test_named_hubspot_changes_links import soql

HOLD = "The company's records hold one name for a contact and read its first word as the firstname, so "
ALONE = HOLD + "a lastname cannot stand without a firstname. Give firstname as well."
KINDS = ["person", "enquiry"]


def two(first):
    return f"{HOLD}a firstname is one word and {first} is not. Give what follows the first word as lastname."


def new(client, kind, **props):
    """A new contact of either kind."""
    if kind == "person":
        return create(client, "contacts", props, (1, "201201"))
    return create(client, "contacts", {"company": "Vey Works", **props})


def refused_new(client, store, kind, **props):
    return says(not_made(client, store, "held", "contacts", props, *([(1, "201201")] if kind == "person" else [])))


def held(store, record_id):
    one = rec(store, record_id)
    return (one if record_id[:2] == "21" else one["contact"])["name"]


def names(client, record_id):
    found = show(client, "contacts", record_id, "firstname", "lastname")
    return found["firstname"], found["lastname"]


@pytest.fixture(scope="module")
def still():
    """An app that nothing writes to: for the calls that are refused."""
    app = create_app(make_env())
    return TestClient(app), app.state.ctx.store


# ------------------------------------------------------------------ one name, read as two
def test_the_first_word_is_the_first_name():
    for name, first, last in (("Ana Vey", "Ana", "Vey"), ("Ana de la Vey", "Ana", "de la Vey"), ("Ana", "Ana", None),
                              ("", None, None), (None, None, None), ("  Ana   Vey ", "Ana", "Vey"), ("\u00a0", None, None)):
        assert names_of(name) == (first, last), name


def test_every_contact_of_the_starting_data_reads_by_the_rule(still):
    client, store = still
    said = {}
    for after in (None, "221001"):  # 38 people at accounts, then the 120 of the enquiries
        more = {"after": after} if after else {}
        for one in ask(client, "list-objects", objectType="contacts", limit=500, properties=["firstname", "lastname"],
                       **more)["results"]:
            said[one["id"]] = (one["properties"]["firstname"], one["properties"]["lastname"])
    wanted = {f"21{key[4:]}": one["name"] for key, one in store.data["sl_contacts"].items()}
    wanted |= {f"22{key[3:]}": one["contact"]["name"] for key, one in store.data["sl_leads"].items()}
    assert set(said) == set(wanted) and len(said) == 158
    for record_id, name in wanted.items():
        first, _, last = name.partition(" ")
        assert said[record_id] == (first, last or None), name
    # no contact of the starting data has a name of one word, or none; 109 people of enquiries have one of five words
    assert [name for name in wanted.values() if len(name.split()) < 2] == []
    assert sum(pair == ("A", "buyer of the company") for pair in said.values()) == 109


@pytest.mark.parametrize("kind", KINDS)
def test_a_contact_made_with_a_first_name_alone(client, store, kind):
    answer = ask(client, CREATE, objectType="contacts", inputs=[
        one_input({"firstname": "Ana", "lastname": ""}, *([(279, "201201")] if kind == "person" else []))])
    (made,) = answer["results"]
    assert made["properties"]["firstname"] == "Ana" and "lastname" not in made["properties"]
    made = made["id"]
    assert held(store, made) == "Ana" and names(client, made) == ("Ana", None)
    update(client, "contacts", made, firstname="Ana")  # the same again: it stays one name
    assert held(store, made) == "Ana"
    assert update(client, "contacts", made, firstname="Eva")["firstname"] == "Eva"  # it takes the place of the name
    assert held(store, made) == "Eva" and names(client, made) == ("Eva", None)
    answer = update(client, "contacts", made, lastname="Vey")  # the usual two steps: the last name comes later
    assert answer["lastname"] == "Vey" and held(store, made) == "Eva Vey" and names(client, made) == ("Eva", "Vey")
    answer = update(client, "contacts", made, lastname="")
    assert answer["lastname"] is None and held(store, made) == "Eva" and names(client, made) == ("Eva", None)


@pytest.mark.parametrize("kind", KINDS)
def test_each_name_of_two_changes_alone(client, store, kind):
    made = new(client, kind, firstname=" Ana ", lastname=" de la Vey ")
    assert held(store, made) == "Ana de la Vey" and names(client, made) == ("Ana", "de la Vey")
    assert update(client, "contacts", made, firstname="Eva")["firstname"] == "Eva"
    assert held(store, made) == "Eva de la Vey" and names(client, made) == ("Eva", "de la Vey")
    assert update(client, "contacts", made, lastname="van Orrin")["lastname"] == "van Orrin"
    assert held(store, made) == "Eva van Orrin"
    update(client, "contacts", made, firstname="Bea", lastname="Kestle", jobtitle="buyer")
    assert held(store, made) == "Bea Kestle" and names(client, made) == ("Bea", "Kestle")
    update(client, "contacts", made, jobtitle="owner")  # another property leaves the name
    assert held(store, made) == "Bea Kestle"


@pytest.mark.parametrize("record_id, first, last", [("211301", "Martha", "Quayle"), ("221401", "Odile", None)])
def test_a_contact_of_the_starting_data(client, store, record_id, first, last):
    name = held(store, record_id)
    last = last or name.partition(" ")[2]
    assert name == f"{first} {last}" and names(client, record_id) == (first, last)
    answer = update(client, "contacts", record_id, lastname="")  # it is cleared, and does not become the first name
    assert answer["lastname"] is None and held(store, record_id) == first
    assert update(client, "contacts", record_id, firstname="Eva")["firstname"] == "Eva"
    assert held(store, record_id) == "Eva"
    assert update(client, "contacts", record_id, lastname=last)["lastname"] == last
    assert held(store, record_id) == f"Eva {last}"


@pytest.mark.parametrize("kind, record_id", [("person", "211301"), ("enquiry", "221401")])
def test_names_the_records_have_no_place_for(still, kind, record_id):
    client, store = still
    assert refused_new(client, store, kind, lastname="Vey") == ALONE
    if kind == "enquiry":
        assert refused_new(client, store, kind, lastname="Vey", email="ana@vey.example") == ALONE
    for props in ({"firstname": ""}, {"firstname": " ", "lastname": "Vey"}):
        assert says(not_changed(client, store, "held", "contacts", record_id, **props)) == ALONE
    for first in ("Mary Ann", "Mary\tAnn", "Mary\u00a0Ann"):
        assert refused_new(client, store, kind, firstname=first, lastname="Vey") == two(first)
        assert refused_new(client, store, kind, firstname=first) == two(first)
        assert says(not_changed(client, store, "held", "contacts", record_id, firstname=first)) == two(first)


def test_the_least_a_contact_needs(client, store):
    person = new(client, "person", firstname="Ana")
    assert says(not_changed(client, store, "held", "contacts", person, firstname="")) == (
        "The company's records tell a person by firstname: it cannot be empty.")
    assert says(not_changed(client, store, "held", "contacts", person, firstname="", lastname="")) == (
        "The company's records tell a person by firstname: it cannot be empty.")
    assert says(not_made(client, store, "api", "contacts", {"jobtitle": "buyer"}, (1, "201201"))) == (
        "A new contact at an account needs a firstname.")
    enquiry = new(client, "enquiry", firstname="Ana")
    both = "The company's records tell the person of an enquiry by email or firstname: they cannot both be empty."
    assert says(not_changed(client, store, "held", "contacts", enquiry, firstname="")) == both
    update(client, "contacts", enquiry, firstname="", email="ana@vey.example")
    assert held(store, enquiry) == "" and names(client, enquiry) == (None, None)
    assert says(not_changed(client, store, "held", "contacts", enquiry, email="")) == both
    assert says(not_changed(client, store, "held", "contacts", enquiry, lastname="Vey")) == ALONE
    assert says(not_made(client, store, "api", "contacts", {"company": "Vey Works"})) == (
        "A new contact needs an email or a firstname.")


def test_search_reads_the_names_as_reading_does(client, store):
    one, more = new(client, "person", firstname="Zerlina"), new(client, "enquiry", firstname="Zerlina", lastname="de la Vey")

    def find(name, operator, **value):
        return [r["id"] for r in ask(client, "search-objects", objectType="contacts", limit=100, filterGroups=[{"filters": [
            {"propertyName": name, "operator": operator, **value}]}])["results"]]

    assert sorted(find("firstname", "EQ", value="zerlina")) == [one, more]
    assert find("lastname", "EQ", value="Zerlina") == [] and find("lastname", "EQ", value="de la Vey") == [more]
    assert find("lastname", "NOT_HAS_PROPERTY") == [one]
    assert find("lastname", "CONTAINS_TOKEN", value="vey") == [more]
    found = ask(client, "search-objects", objectType="contacts", query="zerlina")["results"]
    assert sorted(r["id"] for r in found) == [one, more]


def test_a_name_of_one_word_through_both_doors(client, store):
    """That product asks for a last name, so its door has a single word as LastName. Both read the one name held."""
    for name, letters, kind in (("Contact", "CON", "person"), ("Lead", "LD", "enquiry")):
        made = new(client, kind, firstname="Ana")
        query = f"SELECT FirstName, LastName FROM {name} WHERE External_Id__c = '{letters}-{made[2:]}'"
        (row,) = soql(client, query)
        assert (row["FirstName"], row["LastName"]) == (None, "Ana")
        body = {"AccountId": sf("Account", "ACC-1201")} if kind == "person" else {
            "Company": "Vey Works", "LeadSource": "call", "Source_Reference__c": "a call"}
        there = make_there(client, name, LastName="Orrin", **body).partition("-")[2]
        assert names(client, made[:2] + there) == ("Orrin", None)
        update(client, "contacts", made[:2] + there, lastname="Vey")
        assert held(store, made[:2] + there) == "Orrin Vey"
        update(client, "contacts", made, lastname="de la Vey")  # a longer one starts at the same word for both
        (row,) = soql(client, query)
        assert (row["FirstName"], row["LastName"]) == ("Ana", "de la Vey")
        done, answer = other_door(client, "updateSobjectRecord", name, {"FirstName": "Mary Ann"}, f"{letters}-{made[2:]}")
        assert done, answer
        assert names(client, made) == ("Mary", "Ann de la Vey")
        update(client, "contacts", made, firstname="Mary")  # nothing to change: the other door still has its two names
        (row,) = soql(client, query)
        assert (row["FirstName"], row["LastName"]) == ("Mary Ann", "de la Vey")
