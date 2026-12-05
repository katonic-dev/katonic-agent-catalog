"""A run started from the Work Room's form gives the form as JSON text with fields of the Work Room's own beside it.

The Request step of such a run hands on, for example, {"preset": null, "region": "Marlow Reach", "sources": []}. The
first Code step of an agent that reads its form's field must find the same value in it as in a typed message, and must
not take the Work Room's own fields for words of the form.
"""
import json

import pytest

from test_workflow_steps import step


def work_room(**fields) -> str:
    return json.dumps({"preset": None, **fields, "sources": []})


@pytest.mark.parametrize("agent, region", [
    ("network-optimization", "Tallowby"),
    ("inventory-reconciliation", "Marlow Reach"),
    ("predictive-maintenance", "Port Ilvane"),
])
def test_the_region_of_the_work_room_form_is_the_region_of_the_form_alone(agent, region):
    s = step(agent)
    assert s.form_words(work_room(region=region)) == region
    assert s.find_region(work_room(region=region)) == s.find_region(json.dumps({"region": region}))


def test_predictive_maintenance_reads_all_regions_from_the_work_room_form():
    s = step("predictive-maintenance")
    assert s.find_region(work_room(region="all regions")) == s.find_region(json.dumps({"region": "all regions"}))


def test_fraud_detection_reads_the_account_or_the_empty_field_of_the_work_room_form():
    s = step("fraud-detection")
    assert s.form_words(work_room(account_id="ACC-1104")) == "ACC-1104"
    assert s.form_words(work_room(account_id="")) == s.form_words(json.dumps({"account_id": ""})) == ""
    assert s.find_account(work_room(account_id="ACC-1104")) == s.find_account(json.dumps({"account_id": "ACC-1104"}))
    assert s.find_account(work_room(account_id="")) == s.find_account(json.dumps({"account_id": ""}))


def test_fraud_detection_reads_the_whole_list_when_the_work_room_form_leaves_the_fields_out():
    """A field left empty is not in what the Work Room sends: the message holds the Work Room's own fields alone."""
    s = step("fraud-detection")
    assert s.form_words(work_room()) == ""
    assert s.find_account(work_room()) == s.find_account(json.dumps({"account_id": ""})) == {"account_id": "", "day": ""}
    assert s.find_account(work_room(account_id="ACC-1104", day="28 Nov 2026")) == {"account_id": "ACC-1104", "day": "2026-11-28"}
    assert s.find_account(work_room(day="27 Nov 2026")) == {"account_id": "", "day": "2026-11-27"}


def test_scam_report_triage_reads_the_last_day_or_none_from_the_work_room_form():
    s = step("scam-report-triage")
    assert s.find_last_day(work_room(last_day="5 Dec 2026")) == "5 Dec 2026"
    assert s.find_last_day(work_room()) == s.find_last_day(work_room(last_day="")) == s.find_last_day("") == ""


def test_order_fallout_reads_the_order_and_the_day_or_neither_from_the_work_room_form():
    s = step("order-fallout")
    assert s.form_words(work_room(order_id="ORD-4401", day="28 Nov 2026")) == "ORD-4401 28 Nov 2026"
    assert s.find_the_list(work_room(order_id="ORD-4401", day="28 Nov 2026")) == {"order_id": "ORD-4401", "day": "2026-11-28"}
    assert s.find_the_list(work_room(order_id="ORD-4404")) == s.find_the_list("Prepare the fallout list for order ORD-4404 for the morning of .")
    assert s.find_the_list(work_room()) == s.find_the_list(work_room(order_id="", day="")) == {"order_id": "", "day": ""}
    assert s.find_the_list(work_room(day="27 Nov 2026")) == {"order_id": "", "day": "2026-11-27"}
