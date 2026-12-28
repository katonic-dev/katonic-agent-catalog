"""The HubSpot door writes, last part: made-up names and values on creates, for the nine types that are written.

Every property that can be written gets every strange value, and made-up names are tried, by loops, on a new record of
each type (an enquiry: test_named_hubspot_changes_more_enquiry.py). Refused calls take no number; each text is read
for words that have no place in it.
"""

import json

import pytest

from test_named_hubspot_changes import (CREATE, app, clean, client, last_call, one_input, raw, store)  # noqa: F401
from test_named_hubspot_changes_doors import NAMES, NEW, STRANGE, TAKEN

SETS = {"companies": "sl_accounts", "deals": "sl_opportunities", "tickets": "sl_support_cases", "line_items": "sl_opportunities",
        "notes": "sl_meeting_notes", "calls": "sl_activities", "emails": "sl_activities", "meetings": "sl_activities"}
PERSON = ("firstname", "lastname", "jobtitle", "signatory")


def sweep(client, store, kind, person=False):
    props, pairs = ({"firstname": "x"}, ((1, "201201"),)) if person else NEW[kind]
    record_set = {True: "sl_contacts", False: "sl_leads"}[person] if kind == "contacts" else SETS[kind]
    names = PERSON if person else [name for name in TAKEN[kind][0] if name != "signatory"]
    told, applied = set(), 0

    def held():
        return len(store.data[record_set]), dict(store.counters)

    for given in [{name: "x"} for name in NAMES] + [{name: value} for name in names for value in STRANGE]:
        before = held()
        result = raw(client, CREATE, objectType=kind, inputs=[one_input({**props, **given}, *pairs)])
        said = result["content"][0]["text"]
        if result.get("isError"):
            clean(said)
            told.add(said.partition(" - ")[0])
            assert held() == before, given
            reason = last_call(client)["reason"] if len(told) < 3 else ""
            assert not reason or reason.startswith("Nothing was written"), reason
        else:
            applied += 1
            (made,) = json.loads(said)["results"]
            assert all(name in made["properties"] for name, value in given.items() if value.strip()), given
            assert held() != before or kind == "line_items", given
    assert told <= {f"Error batch creating HubSpot objects. : HubSpot API Error: {one}" for one in (
        "400 Bad Request", "409 Conflict")}
    assert told and applied


@pytest.mark.parametrize("kind", [kind for kind in NEW if kind != "contacts"])
def test_no_name_and_no_value_of_a_new_record_ends_in_an_error(client, store, kind):
    sweep(client, store, kind)


def test_no_name_and_no_value_of_a_new_person_at_an_account_ends_in_an_error(client, store):
    sweep(client, store, "contacts", person=True)
