"""The HubSpot door writes: the made-up names and values of test_named_hubspot_changes_more_sweep.py on a new enquiry.

An enquiry has the most properties that can be written, so it stands in a file of its own.
"""

from test_named_hubspot_changes import app, client, store  # noqa: F401
from test_named_hubspot_changes_more_sweep import sweep


def test_no_name_and_no_value_of_a_new_enquiry_ends_in_an_error(client, store):
    sweep(client, store, "contacts")
