"""The HubSpot door writes, fifth part: every property on a create, read from the answer and from the company's records.

What is sent, what the door answers and what the company's own record then holds are compared for each property, with the
tables of test_named_hubspot_changes_doors.py. updatedAt is compared with the days the company keeps.
"""

import pytest

from company_demo.named.hubspot.portal import _BY_NAME
from conftest import TODAY
from test_named_hubspot_changes import (CREATE, OTHER, STAGE, UPDATE, WEEK_ON, app, ask, client,  # noqa: F401
                                        one_input, rec, store, update)
from test_named_hubspot_changes_doors import HELD, TAKEN, is_held

PERSON = {"firstname": "x", "lastname": "y", "jobtitle": "x", "signatory": "true"}
MADE = [  # a type, its values and associations
    ("companies", None, ()), ("contacts", None, ()), ("deals", {"competitor": "x"}, ()), ("tickets", None, ()),
    ("line_items", None, ((20, "231503"),)), ("notes", None, ()), ("calls", None, ()), ("emails", None, ()),
    ("meetings", None, ())]


@pytest.mark.parametrize("kind, more, pairs", MADE, ids=[one[0] for one in MADE])
def test_every_property_that_can_be_written_is_taken_on_a_create(client, store, kind, more, pairs):
    values = {**TAKEN[kind][0], **(more or {})}
    values.pop("signatory", None)
    if kind == "companies":
        territory, partner = next(iter(store.data["sl_territories"])), next(iter(store.data["sl_partners"]))
        values |= {"territory_id": "40" + territory[4:], "partner_id": "41" + partner[4:]}
    (made,) = ask(client, CREATE, objectType=kind, inputs=[one_input(values, *pairs)])["results"]
    if kind == "contacts":  # the company keeps a sales-ready enquiry with an owner as this; the next test has the states
        assert values.pop("enquiry_state") == "sales-ready" and made["properties"]["enquiry_state"] == "with owner"
        assert values.pop("lifecyclestage") == made["properties"]["lifecyclestage"] == "salesqualifiedlead"
        assert (rec(store, made["id"])["state"], rec(store, made["id"])["qualified_at"]) == ("with owner", f"{TODAY}T00:00")
    for name, sent in values.items():
        if name in ("territory_id", "partner_id"):
            assert made["properties"][name] == sent
        else:
            is_held(store, kind, made["id"], name, sent, made["properties"])
    if kind == "companies":
        held = rec(store, made["id"])
        assert (held["territory_id"], held["partner_id"]) == (territory, partner)
    assert set(HELD[kind]) == {name for name, prop in _BY_NAME[kind].props.items() if prop.write}


def test_every_property_of_a_person_at_an_account_on_a_create_and_on_a_change(client, store):
    (made,) = ask(client, CREATE, objectType="contacts", inputs=[one_input(PERSON, (1, "201201"))])["results"]
    assert {name: made["properties"][name] for name in PERSON} == PERSON
    held = rec(store, made["id"])
    assert (held["name"], held["role"], held["signatory"], held["account_id"]) == ("x y", "x", True, "ACC-1201")
    for name, value, where, wanted in (("firstname", "Eva", "name", "Eva y"), ("lastname", "Vey", "name", "Eva Vey"),
                                       ("jobtitle", "owner", "role", "owner"), ("signatory", "false", "signatory", False)):
        assert update(client, "contacts", made["id"], **{name: value})[name] == value
        assert rec(store, made["id"])[where] == wanted


def test_an_enquiry_made_in_each_state(client, store):
    for state, by, wanted in (("new", None, None), ("sales-ready", None, "EMP-3351"), ("sales-ready", OTHER, "EMP-3353")):
        props = {"email": f"{state}{by}@y.example", "enquiry_state": state, **({"qualified_by": by} if by else {})}
        (made,) = ask(client, CREATE, objectType="contacts", inputs=[one_input(props)])["results"]
        held = rec(store, made["id"])
        assert (held["state"], held["qualified_by"], made["properties"]["enquiry_state"]) == (state, wanted, state)


def test_the_owner_of_a_new_activity(client, store):
    for kind, sent in (("calls", OTHER), ("emails", OTHER), ("meetings", OTHER)):
        (made,) = ask(client, CREATE, objectType=kind, inputs=[
            one_input({"hs_timestamp": WEEK_ON, "hubspot_owner_id": sent})])["results"]
        assert made["properties"]["hubspot_owner_id"] == OTHER and rec(store, made["id"])["recorded_by"] == "EMP-3353"


# ------------------------------------------------------------------ the day of the latest change
def test_the_day_of_the_latest_change_is_the_one_the_company_keeps(client, store):
    """A town and a name are changes the company's record keeps no day of; an owner and a stage are."""
    def day(kind, record_id, **props):
        (one,) = ask(client, UPDATE, objectType=kind, inputs=[{"id": record_id, "properties": props}])["results"]
        found = ask(client, "batch-read-objects", objectType=kind, inputs=[{"id": record_id}])["results"][0]
        assert one["updatedAt"] == found["updatedAt"] == one["properties"]["hs_lastmodifieddate"]
        return one["updatedAt"][:10]

    assert day("companies", "201201") == "2026-11-27"
    assert day("companies", "201201", city="Vessa") == "2026-11-27" and rec(store, "201201")["town"] == "Vessa"
    assert day("companies", "201201", hubspot_owner_id=OTHER) == TODAY
    assert day("deals", "231503") == "2026-11-20"
    assert day("deals", "231503", dealname="Renamed") == "2026-11-20" and rec(store, "231503")["name"] == "Renamed"
    assert day("deals", "231503", dealstage=STAGE["negotiate"]) == TODAY
