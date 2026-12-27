"""The changes of the assets system: an exception for a device, and a software renewal. What every change must refuse is in
test_decisions.py; here is what these two do, and every case of their tables on the page."""
import json
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_it.app import create_app
from company_it.seed import build_all
from company_it.seed_assets_compliance import exceptions
from company_it.seed_common import long_date
from conftest import H, TODAY, make_env

END = " Nothing was changed."
START = date.fromisoformat(TODAY)
WHY = "The curing oven's controller does not start from an encrypted disk."
# A month end, 1 January, a weekend day, 29 February 2028 and the first days of April among them.
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-07-17", "2027-12-31", "2028-02-29", "2028-03-31",
        "2028-04-01", "2028-04-02", "2028-08-06", "2028-12-31"]
PLANTED = {"as_devices_compliance": ["DVC-9210"], "as_compliance_scans": ["DCS-8306"],
           "as_renewals": ["RNW-8507", "RNW-8508", "RNW-8509", "RNW-8510"]}
LEAD, OWNER7, OWNER12, IT, FINANCE = "EMP-3613", "EMP-3014", "EMP-3030", "EMP-3018", "EMP-3614"
SCAN = "/assets/compliance-scans/{}/{}"
RENEWAL = "/assets/software-renewals/{}/{}"


@pytest.fixture()
def client(app):
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def ahead(days: int, day: date = START) -> str:
    return (day + timedelta(days=days)).isoformat()


def call(client, method, path, body=None):
    r = client.request(method, path, headers=H, json=body)
    return r.status_code, r.json()


def review(client, path) -> dict:
    status, body = call(client, "GET", path)
    assert status == 200, body
    return body


def drafted(client, path, save, marks=None) -> int:
    """Save the draft an agent would: each row with the standing the review shows, or the mark given for an item."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": (marks or {}).get(m["item"], m["standing"])}
            for m in review(client, path.format("review"))["added_by_the_company"]["measures"]]
    proposal = {"lists": "for the IT compliance lead, every device is in order",
                "briefs": "for the contract owner, renew the seats as bought"}[save]
    status, body = call(client, "POST", path.format(save), {"rows": rows, "proposal": proposal})
    assert status == 200, body
    return body["draft"]["version"]


def scan_draft(client, scan="DCS-8306", **marks):
    return drafted(client, SCAN.format(scan, "{}"), "lists", {k.replace("_", "-"): v for k, v in marks.items()})


def brief(client, renewal, **marks):
    return drafted(client, RENEWAL.format(renewal, "{}"), "briefs", {k.replace("_", "-"): v for k, v in marks.items()})


def exception(client, scan="DCS-8306", device="DVC-9210", **fields):
    body = {"decided_by": LEAD, "draft_version": 1, "decision": "approve", "exception_from": "encryption",
            "ends_on": None if fields.get("decision") == "refuse" else ahead(90), "reason": WHY, **fields}
    return call(client, "POST", SCAN.format(scan, f"devices/{device}/exception"), {k: v for k, v in body.items() if v is not None})


def renewal(client, ident, who, decision="renew", **fields):
    return call(client, "POST", RENEWAL.format(ident, "decision"), {"decided_by": who, "draft_version": 1, "decision": decision, **fields})


def refused(store, act, *words, status=409, end=END):
    """The call is refused with these words, and the data are as they were."""
    before = deepcopy(store.data)
    code, body = act()
    assert code == status and body["applied"] is False, (code, body)
    assert all(w in body["detail"] for w in words), body["detail"]
    assert body["detail"].endswith(end), body["detail"]
    assert store.data == before
    return body["detail"]


def device(client, scan="DCS-8306", ident="DVC-9210") -> dict:
    found = review(client, SCAN.format(scan, "review"))["added_by_the_company"]["measures"]
    return next(m for m in found if m["item"] == ident)


def over_mcp(client, name, arguments):
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    result = client.post("/assets/mcp", headers=H, json=sent).json()["result"]
    return bool(result.get("isError")), result["content"][0]["text"]


def reset(client, store):
    assert client.post("/admin/reset/assets", headers=H).status_code == 200
    assert store.data == build_all(START)


# ------------------------------------------------------------------ an exception for a device

def assert_the_scan_is_held(client, store, body):
    """The answer holds the scan the decision is kept on, as its review gives it: as held, without the saved lists."""
    scan = body["compliance_scan"]
    shown = review(client, SCAN.format("DCS-8306", "review"))
    assert scan == {k: shown[k] for k in scan} and scan["exception_decisions"] == [body["decision"]]
    assert set(scan) == set(store.data["as_compliance_scans"]["DCS-8306"]) - {"compliance_drafts"} | {"drafts_on_file"}


def test_an_exception_of_exactly_90_days_is_approved_and_the_scan_shows_it(client, store):
    assert device(client)["standing"] == "bring into compliance"
    scan_draft(client)
    status, body = exception(client, ends_on="2027-02-28")
    assert status == 200 and body["applied"] is True and body["kind"] == "change"
    assert body["exception"] == {"id": "DCX-11", "device_id": "DVC-9210", "exception_from": "encryption", "reason": WHY,
                                 "asked_by": "EMP-3024", "approved_by": LEAD, "approved_on": TODAY, "ends_on": "2027-02-28",
                                 "follows": None}
    assert body["decision"] == {
        "item": "DVC-9210 encryption", "decision": "approve", "decided_by": LEAD, "decided_on": TODAY, "as": "IT compliance lead",
        "rule_ids": ["IT-AU-31", "IT-DC-2", "IT-DC-3"], "draft_version": 1, "reason": WHY, "note": None, "device_id": "DVC-9210",
        "exception_from": "encryption", "ends_on": "2027-02-28", "exception_id": "DCX-11"}
    shown = device(client)
    assert shown["standing"] == "in order" and "exactly 90 days after it was approved, which is allowed" in shown["sentence"]
    assert shown["sentence"] in body["message"] and "The device is not changed." in body["message"]
    assert review(client, SCAN.format("DCS-8306", "review"))["exception_decisions"] == [body["decision"]]
    assert body["exception"] in call(client, "GET", "/assets/compliance-exceptions")[1]["items"]
    assert_the_scan_is_held(client, store, body)
    refused(store, lambda: exception(client), "already recorded on DVC-9210 encryption in DCS-8306, by Rosenwyn Bolver (EMP-3613)",
            "on 30 Nov 2026: approve")
    reset(client, store)
    scan_draft(client)
    assert exception(client)[1]["exception"]["id"] == "DCX-11"  # the same id after a reset


def test_one_day_over_90_is_refused_and_the_company_date_itself_is_allowed(client, store):
    scan_draft(client)
    refused(store, lambda: exception(client, ends_on="2027-03-01"), "ends on 1 Mar 2027 runs 91 days, more than the 90", "IT-AU-31",
            "The last day allowed is 28 Feb 2027.")
    refused(store, lambda: exception(client, ends_on="9999-12-31"), "more than the 90")
    refused(store, lambda: exception(client, ends_on=ahead(-1)), "29 Nov 2026, is before the company date, 30 Nov 2026.")
    refused(store, lambda: exception(client, ends_on="0001-01-01"), "is before the company date")
    assert exception(client, ends_on=TODAY)[0] == 200
    assert "the day of the scan, which still holds" in device(client)["sentence"]


def test_the_figure_of_the_limit_is_read_from_the_rule(client, store):
    scan_draft(client)
    store.data["as_authority_rules"]["IT-AU-31"]["limit"]["days"] = 30
    refused(store, lambda: exception(client, ends_on=ahead(31)), "runs 31 days, more than the 30")
    assert exception(client, ends_on=ahead(30))[0] == 200


def test_only_the_compliance_lead_decides_and_not_on_a_device_of_their_own(client, store):
    scan_draft(client)
    for decision in ("approve", "refuse"):
        refused(store, lambda: exception(client, decided_by=IT, decision=decision),
                "Kit Sandercock (EMP-3018), IT manager, does not hold this decision. By IT-AU-31", "Rosenwyn Bolver (EMP-3613)")
    refused(store, lambda: exception(client, decided_by="EMP-9999"), "No employee with id EMP-9999", status=404)
    for field in ("kept_by", "assigned_to"):
        x = store.data["as_devices_compliance"]["DVC-9210"]
        was, x[field] = x[field], LEAD
        refused(store, lambda: exception(client), "(EMP-3613)", "DVC-9210", "nobody decides on their own request (IT-AU-1)")
        x[field] = was


def test_an_exception_is_refused_and_none_is_put_on_file(client, store):
    scan_draft(client)
    held = deepcopy(exceptions(store.data))
    status, body = exception(client, decision="refuse", reason="The disk can be encrypted this week.")
    assert status == 200 and body["exception"] is None and "No exception is on file" in body["message"]
    assert body["decision"]["decision"] == "refuse" and body["decision"]["exception_id"] is None and body["decision"]["ends_on"] is None
    assert exceptions(store.data) == held and device(client)["standing"] == "bring into compliance"
    assert_the_scan_is_held(client, store, body)
    refused(store, lambda: exception(client), "already recorded on DVC-9210 encryption in DCS-8306", ": refuse.")
    reset(client, store)


def test_a_refusal_takes_no_last_day(client, store):
    scan_draft(client)
    for day in ("0001-01-01", TODAY, ahead(90), "2099-01-01"):
        refused(store, lambda: exception(client, decision="refuse", ends_on=day), "ends_on: a refusal has no last day", status=422)
    status, body = exception(client, decision="refuse")
    assert status == 200 and body["decision"]["ends_on"] is None
    reset(client, store)


def test_an_exception_that_would_follow_another_is_refused(client, store):
    scan_draft(client, "DCS-8305")
    for decision in ("approve", "refuse"):  # DCX-8 runs
        refused(store, lambda: exception(client, "DCS-8305", "DVC-9209", decision=decision), "DCX-8",
                "The rules limit an exception to 90 days and say nothing of one that follows another.")
    scan_draft(client, "DCS-8303")  # DCX-3 has ended, and DCX-4 ends on the day
    refused(store, lambda: exception(client, "DCS-8303", "DVC-9205"), "DCX-3 is on file", "say nothing of an exception that follows",
            "DCX-3 ended on 25 Nov 2026")
    refused(store, lambda: exception(client, "DCS-8303", "DVC-9206"), "DCX-4", "runs until 30 Nov 2026")
    scan_draft(client, "DCS-8304")  # DCX-5 is not valid
    refused(store, lambda: exception(client, "DCS-8304", "DVC-9207", exception_from="management"), "DCX-5 is on file")
    for scan, ident, respect in (("DCS-8303", "DVC-9205", "encryption"), ("DCS-8304", "DVC-9207", "management")):
        assert exception(client, scan, ident, decision="refuse", exception_from=respect)[0] == 200


def test_there_is_nothing_to_decide_on_what_is_in_order(client, store):
    scan_draft(client)
    for respect in ("check-in", "management"):
        for decision in ("approve", "refuse"):
            refused(store, lambda: exception(client, exception_from=respect, decision=decision),
                    f"DVC-9210 is not out of compliance in its {respect}", "It is not encrypted (IT-DC-1)")
    scan_draft(client, "DCS-8301")  # DVC-9202 checked in exactly 30 days before the scan
    refused(store, lambda: exception(client, "DCS-8301", "DVC-9202", exception_from="check-in"), "exactly 30 days before the scan")
    refused(store, lambda: exception(client, "DCS-8301", "DVC-9201"), "DCX-1", "runs until 29 Jan 2027")
    scan_draft(client, "DCS-8302")  # DVC-9204 checked in 31 days before the scan
    status, body = exception(client, "DCS-8302", "DVC-9204", exception_from="check-in")
    assert status == 200, body


def test_a_device_out_in_two_respects_has_a_decision_for_each(client, store):
    store.data["as_devices_compliance"]["DVC-9210"]["managed"] = False
    scan_draft(client)
    assert exception(client)[0] == 200
    refused(store, lambda: exception(client, exception_from="management"), "Version 1 marks DVC-9210 bring into compliance")
    scan_draft(client)
    assert exception(client, exception_from="management", draft_version=2)[1]["exception"]["id"] == "DCX-12"


def test_the_list_a_decision_rests_on_is_saved_and_agrees_with_the_records(client, store):
    refused(store, lambda: exception(client), "DCS-8306 has no saved compliance exception list with version 1. None is saved.")
    scan_draft(client, DVC_9210="in order")
    refused(store, lambda: exception(client), "Version 1 marks DVC-9210 in order, and the records now show bring into compliance")
    refused(store, lambda: exception(client, draft_version=2), "The saved versions are 1.")
    refused(store, lambda: exception(client, draft_version=10 ** 30), "no saved compliance exception list")


def test_a_scan_or_a_device_that_is_not_there_answers_404(client, store):
    refused(store, lambda: exception(client, "DCS-8399"), "No compliance scan with id DCS-8399", status=404)
    for ident in ("DVC-9209", "DVC-9999", "x"):
        refused(store, lambda: exception(client, device=ident), "DCS-8306 found no device with that id", status=404)
    scan_draft(client)
    assert exception(client, "dcs-8306", "dvc-9210")[0] == 200


def test_the_form_of_a_decision_on_an_exception(client, store):
    scan_draft(client)
    for fields, words in (({"ends_on": None}, "to approve needs the last day"), ({"reason": None}, "to approve needs a reason"),
                          ({"reason": "\u3164"}, "to approve needs a reason"), ({"reason": "\u200b", "decision": "refuse"}, "to refuse needs a reason"),
                          ({"reason": "too short"}, "at least 10 characters"), ({"ends_on": "2027-02-30"}, "ends_on"),
                          ({"exception_from": "warranty"}, "exception_from"), ({"note": "x"}, "note")):
        refused(store, lambda: exception(client, **fields), words, status=422, end="")


# ------------------------------------------------------------------ a software renewal

def test_a_renewal_at_the_same_price_is_the_owners(client, store):
    brief(client, "RNW-8507")
    status, body = renewal(client, "RNW-8507", OWNER7)
    assert status == 200 and body["applied"] is True and body["kind"] == "change"
    assert body["decision"] == {
        "decision": "renew", "decided_by": OWNER7, "decided_on": TODAY, "as": "contract owner", "rule_ids": ["IT-AU-32"],
        "draft_version": 1, "reason": None, "note": None, "seats": 12, "cost_of_the_term_before": 720.0, "cost_of_the_new_term": 720.0}
    after = review(client, RENEWAL.format("RNW-8507", "review"))
    assert after["status"] == "renewed" and after["decision"] == body["decision"] and "approvals" not in after
    assert store.data["as_software_renewal"] == build_all(START)["as_software_renewal"]  # the seats bought stay
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7), "A decision is already recorded on RNW-8507", ": renew.")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, "end", reason="Not needed any more."), "already recorded")
    reset(client, store)


def test_a_renewal_that_costs_more_waits_for_the_finance_manager(client, store):
    brief(client, "RNW-8508")
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE), "By IT-AU-32 it is held by the contract owner")
    status, body = renewal(client, "RNW-8508", OWNER7)
    assert status == 200 and "waits for the IT finance manager" in body["message"] and "Nothing is renewed yet." in body["message"]
    assert body["renewal"]["status"] == "awaiting the IT finance manager" and "decision" not in body["renewal"]
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7), "nobody gives two approvals")
    refused(store, lambda: renewal(client, "RNW-8508", IT), "By IT-AU-32 it is held by the IT finance manager, Ythan Carne (EMP-3614).")
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "end", reason="It costs too much."), "does not end the contract")
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, seats=13), "is for 12 seats", "sent for 13")
    status, body = renewal(client, "RNW-8508", FINANCE)
    assert status == 200 and body["decision"]["seats"] == 12 and body["decision"]["cost_of_the_new_term"] == 792.0
    after = review(client, RENEWAL.format("RNW-8508", "review"))
    assert after["status"] == "renewed" and [a["decided_by"] for a in after["approvals"]] == [OWNER7, FINANCE]
    assert after["decision"]["as"] == "IT finance manager"
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE), "already recorded")
    reset(client, store)


def test_a_dearer_renewal_is_refused_by_the_finance_manager_and_goes_back(client, store):
    brief(client, "RNW-8508")
    no, again = {"reason": "The price rose by a tenth."}, {"reason": "The vendor gives no lower price."}
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "refuse", **no), "By IT-AU-32 it is held by the contract owner")
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7, "refuse", **no), "No approval of RNW-8508 waits for the IT finance manager")
    assert renewal(client, "RNW-8508", OWNER7)[0] == 200
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7, "refuse", **no), "nobody gives two approvals")
    refused(store, lambda: renewal(client, "RNW-8508", IT, "refuse", **no), "it is held by the IT finance manager")
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "refuse"), "to refuse needs a reason", status=422)
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "refuse", seats=12, **no), "no seats to renew", status=422)
    status, body = renewal(client, "RNW-8508", FINANCE, "refuse", **no)
    assert status == 200 and body["applied"] is True and "goes back to the contract owner" in body["message"], body
    assert body["decision"] == {
        "decision": "refuse", "decided_by": FINANCE, "decided_on": TODAY, "as": "IT finance manager", "rule_ids": ["IT-AU-32", "IT-RN-5"],
        "draft_version": 1, "reason": no["reason"], "note": None, "seats": 12, "cost_of_the_term_before": 720.0, "cost_of_the_new_term": 792.0}
    after = review(client, RENEWAL.format("RNW-8508", "review"))
    assert after["status"] == "sent back to the contract owner" and "decision" not in after
    assert [(a["decision"], a["decided_by"]) for a in after["approvals"]] == [("renew", OWNER7), ("refuse", FINANCE)]
    # the finance manager does not decide in the owner's place, and the owner answers the refusal
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "refuse", **no), "it is held by the contract owner")
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE), "it is held by the contract owner")
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7), "refused by Ythan Carne (EMP-3614) on 30 Nov 2026", "takes a reason")
    assert renewal(client, "RNW-8508", OWNER7, **again)[1]["renewal"]["status"] == "awaiting the IT finance manager"
    assert renewal(client, "RNW-8508", FINANCE)[1]["renewal"]["status"] == "renewed"
    refused(store, lambda: renewal(client, "RNW-8508", FINANCE, "refuse", **no), "already recorded")
    reset(client, store)
    brief(client, "RNW-8508")
    assert renewal(client, "RNW-8508", OWNER7)[0] == 200 and renewal(client, "RNW-8508", FINANCE, "refuse", **no)[0] == 200
    assert renewal(client, "RNW-8508", OWNER7, "end", reason="It costs too much.")[1]["renewal"]["status"] == "not renewed"
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7, **again), "already recorded")


def test_after_a_refusal_fewer_seats_that_cost_no_more_need_no_second_approval(client, store):
    brief(client, "RNW-8507")
    assert renewal(client, "RNW-8507", OWNER7, seats=13, reason="One person joins in January.")[0] == 200
    assert renewal(client, "RNW-8507", FINANCE, "refuse", reason="No one joins in January.")[0] == 200
    status, body = renewal(client, "RNW-8507", OWNER7, seats=12, reason="The seats in use are enough.")
    assert status == 200 and body["renewal"]["status"] == "renewed" and body["decision"]["decided_by"] == OWNER7
    reset(client, store)


def test_a_contract_is_ended_after_its_notice_date_though_no_seat_is_lowered(client, store):
    why = {"reason": "The finance team signs on paper."}
    brief(client, "RNW-8505")
    refused(store, lambda: renewal(client, "RNW-8505", IT, seats=24, **why), "for 24 seats, fewer than the 25 bought (IT-RN-4)")
    refused(store, lambda: renewal(client, "RNW-8505", "EMP-3059", "end", **why), "By IT-AU-33 it is held by the IT manager")
    status, body = renewal(client, "RNW-8505", IT, seats=25, **why)
    assert status == 200
    status, body = renewal(client, "RNW-8505", FINANCE, "refuse", **why)
    assert status == 200 and body["renewal"]["status"] == "sent back to the IT manager"
    status, body = renewal(client, "RNW-8505", IT, "end", **why)
    assert status == 200 and body["renewal"]["status"] == "not renewed" and body["decision"]["rule_ids"] == ["IT-AU-33"]
    words = store.data["as_authority_rules"]["IT-AU-33"]["words"]
    assert "ends the contract" in words and "the seats are not lowered" in words
    reset(client, store)


def test_the_notice_date_is_in_time_and_the_day_after_is_the_it_managers(client, store):
    brief(client, "RNW-8510")
    assert renewal(client, "RNW-8510", OWNER12)[0] == 200
    brief(client, "RNW-8509")
    refused(store, lambda: renewal(client, "RNW-8509", OWNER12), "By IT-AU-33 it is held by the IT manager, Kit Sandercock (EMP-3018).",
            "1 day before the brief")
    refused(store, lambda: renewal(client, "RNW-8509", IT), "takes a reason (IT-AU-33)")
    refused(store, lambda: renewal(client, "RNW-8509", IT, reason="\u200b\u3164"), "takes a reason (IT-AU-33)")
    status, body = renewal(client, "RNW-8509", IT, reason="The plant plans its work in it.")
    assert status == 200 and body["decision"]["as"] == "IT manager" and body["decision"]["rule_ids"] == ["IT-AU-33"]
    reset(client, store)


def test_after_the_notice_date_no_seat_is_lowered_and_a_higher_cost_still_waits(client, store):
    brief(client, "RNW-8505")
    why = {"reason": "The finance team signs with it."}
    refused(store, lambda: renewal(client, "RNW-8505", IT, **why), "for 20 seats, fewer than the 25 bought (IT-RN-4)")
    status, body = renewal(client, "RNW-8505", IT, seats=25, **why)
    assert status == 200 and body["decision"]["cost_of_the_new_term"] == 950.0 and body["renewal"]["status"] == "awaiting the IT finance manager"
    refused(store, lambda: renewal(client, "RNW-8505", IT, **why), "nobody gives two approvals")
    assert renewal(client, "RNW-8505", FINANCE, seats=25.0)[1]["renewal"]["status"] == "renewed"


def test_the_seats_of_a_renewal(client, store):
    brief(client, "RNW-8507")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, seats=11, reason="Fewer will do."), "for 11 seats, fewer than the 12 in use (IT-RN-1)")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, seats=13), "The system proposes 12 seats. To renew 13 takes a reason.")
    status, body = renewal(client, "RNW-8507", OWNER7, seats=13, reason="One person joins in January.")
    assert status == 200 and body["renewal"]["status"] == "awaiting the IT finance manager"  # one seat more costs more
    brief(client, "RNW-8504")
    refused(store, lambda: renewal(client, "RNW-8504", "EMP-3036", seats=9, reason="Fewer will do."), "fewer than the contract's minimum of 10")
    assert renewal(client, "RNW-8504", "EMP-3036")[1]["decision"]["seats"] == 10
    store.data["as_renewals"]["RNW-8501"]["new_price_per_seat_per_year"] = 0.0
    brief(client, "RNW-8501")
    for seats in (10001, 10 ** 400, 0, 12.5, True):
        refused(store, lambda: renewal(client, "RNW-8501", OWNER7, seats=seats, reason="As many as there are."), "body.seats", status=422, end="")
    assert renewal(client, "RNW-8501", OWNER7, seats=10000, reason="As many as there are.")[0] == 200


def test_a_renewal_the_records_do_not_carry_is_refused(client, store):
    product, seats = store.data["as_software_renewal"]["SWP-7"], store.data["as_seats_renewal"]
    product["seats_bought"] = 11
    brief(client, "RNW-8507")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7), "12 seats are assigned, 1 more than the 11 bought", "(IT-RN-2)")
    product["seats_bought"] = 12
    for ident in [i for i, s in seats.items() if s["product_id"] == "SWP-7"]:
        del seats[ident]
    brief(client, "RNW-8507")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, draft_version=2), "for 0 seats", "end the contract, or say how many")


def test_a_contract_is_ended_with_a_reason(client, store):
    brief(client, "RNW-8507")
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, "end"), "to end needs a reason", status=422)
    refused(store, lambda: renewal(client, "RNW-8507", OWNER7, "end", reason="Not used any more.", seats=12), "no seats to renew", status=422)
    refused(store, lambda: renewal(client, "RNW-8507", OWNER12, "end", reason="Not used any more."), "it is held by the contract owner")
    status, body = renewal(client, "RNW-8507", OWNER7, "end", reason="Not used any more.")
    assert status == 200 and body["renewal"]["status"] == "not renewed" and "seats" not in body["decision"]
    assert "the contract ends on 30 Jan 2027" in body["message"]
    reset(client, store)


def test_the_brief_a_decision_rests_on_is_saved_and_agrees_with_the_records(client, store):
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7), "RNW-8508 has no saved renewal usage brief with version 1. None is saved.")
    brief(client, "RNW-8508", IT_RN_5="in order")
    refused(store, lambda: renewal(client, "RNW-8508", OWNER7),
            "Version 1 marks IT-RN-5 in order, and the records now show for the IT finance manager")
    refused(store, lambda: renewal(client, "RNW-8508", "EMP-9999"), "No employee with id EMP-9999", status=404)
    refused(store, lambda: renewal(client, "RNW-8599", OWNER7), "No software renewal with id RNW-8599", status=404)


# ------------------------------------------------------------------ both: over MCP, on other dates, and what stays

def test_a_decision_over_mcp_is_the_one_over_http(client, store):
    scan_draft(client)
    arguments = {"compliance_scan_id": "DCS-8306", "device_id": "DVC-9210", "decided_by": LEAD, "draft_version": 1,
                 "decision": "approve", "exception_from": "encryption", "ends_on": "2027-02-28", "reason": WHY}
    wrong, said = over_mcp(client, "decide_device_exception", {**arguments, "decided_by": IT})
    assert wrong and said.startswith("HTTP 409") and "Rosenwyn Bolver (EMP-3613)" in said
    wrong, said = over_mcp(client, "decide_device_exception", arguments)
    assert not wrong
    reset(client, store)
    scan_draft(client)
    assert json.loads(said) == exception(client)[1]
    brief(client, "RNW-8507")
    wrong, said = over_mcp(client, "decide_software_renewal", {"renewal_id": "RNW-8507", "decided_by": OWNER7, "draft_version": 1, "decision": "renew"})
    assert not wrong
    reset(client, store)
    brief(client, "RNW-8507")
    assert json.loads(said) == renewal(client, "RNW-8507", OWNER7)[1]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_other_dates(day):
    today = date.fromisoformat(day)
    app = create_app(make_env(COMPANY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app, raise_server_exceptions=False) as client:
        scan_draft(client)
        scan_draft(client, "DCS-8305")
        refused(store, lambda: exception(client, ends_on=ahead(91, today)), "runs 91 days", long_date(ahead(90, today)))
        refused(store, lambda: exception(client, decided_by=IT, ends_on=ahead(90, today)), "Rosenwyn Bolver (EMP-3613)")
        refused(store, lambda: exception(client, "DCS-8305", "DVC-9209", ends_on=ahead(90, today)), "follows DCX-7")
        assert exception(client, ends_on=ahead(90, today))[1]["exception"]["id"] == "DCX-11"
        assert "exactly 90 days" in device(client)["sentence"]
        for ident in PLANTED["as_renewals"]:
            brief(client, ident)
        assert renewal(client, "RNW-8507", OWNER7)[1]["renewal"]["status"] == "renewed"
        assert renewal(client, "RNW-8508", OWNER7)[1]["renewal"]["status"] == "awaiting the IT finance manager"
        no = {"reason": "The price rose by a tenth."}
        assert renewal(client, "RNW-8508", FINANCE, "refuse", **no)[1]["renewal"]["status"] == "sent back to the contract owner"
        assert renewal(client, "RNW-8508", OWNER7, **no)[1]["renewal"]["status"] == "awaiting the IT finance manager"
        assert renewal(client, "RNW-8508", FINANCE)[1]["renewal"]["status"] == "renewed"
        assert renewal(client, "RNW-8510", OWNER12)[1]["renewal"]["status"] == "renewed"
        refused(store, lambda: renewal(client, "RNW-8509", OWNER12), "IT-AU-33")
        assert renewal(client, "RNW-8509", IT, reason="The plant plans its work in it.")[1]["renewal"]["status"] == "renewed"
        assert client.post("/admin/reset/assets", headers=H).status_code == 200
        assert store.data == build_all(today)
        for ident in ("RNW-8505", "RNW-8509"):
            brief(client, ident)
        refused(store, lambda: renewal(client, "RNW-8505", IT, seats=24, **no), "fewer than the 25 bought (IT-RN-4)")
        assert renewal(client, "RNW-8509", IT, "end", **no)[1]["renewal"]["status"] == "not renewed"


def test_no_case_of_an_agent_moves_with_the_records_of_this_part(client, store):
    """Every read of every case of the agents of this system, with the records planted for the changes and without them."""
    specs = Path(__file__).resolve().parents[1] / "tools" / "specs"
    if not specs.is_dir():
        pytest.skip("the specs of the agents are not next to this copy of the company's IT systems")
    paths = []
    for spec in sorted(specs.glob("*.yaml")):
        s = yaml.safe_load(spec.read_text(encoding="utf-8"))
        if s["system"] == "assets":
            paths += ["/assets" + s["read_path"] % c["id"] for c in s["cases"]]
    assert len(paths) > 30
    reads = paths + ["/assets/compliance-exceptions", "/assets/device-models", "/assets/software"]
    held = {p: review(client, p) for p in reads}
    for name, ids in PLANTED.items():
        for ident in ids:
            assert not any(ident in p for p in paths)
            del store.data[name][ident]
    assert {p: review(client, p) for p in reads} == held
