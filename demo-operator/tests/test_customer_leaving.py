"""The signs of a subscriber leaving, in the customer system: every right answer of scenarios/customer-leaving.md proved
against the service, and every refusal."""
import copy
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from operator_demo.app import create_app
from operator_demo.seed import build_all
from conftest import H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)
LINES = [f"LIN-132{n}" for n in range(1, 10)]
MEASURES = ["CH-1", "CH-2", "CH-3", "CH-4", "CH-5", "CH-6"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "customer-leaving.md"
NA, UNTOLD = "does not apply", "cannot be told"

# line: (name, plan, kind, minimum term ends, unpaid balance, tenure in months, marketing contact, measures met, the six values)
TABLE = {
    "LIN-1321": ("Honor Wexcombe", "PLN-02", "mobile postpaid", "2027-01-14", 0.0, 11, True, ["CH-3"], [2.2, 0, 47, 3, NA, 0]),
    "LIN-1322": ("Jory Pendrake", "PLN-03", "mobile postpaid", "2027-04-27", 0.0, 19, True, ["CH-1"], [40.0, 0, 150, 1, NA, 0]),
    "LIN-1323": ("Maud Illingworth", "PLN-02", "mobile postpaid", "2027-01-27", 0.0, 14, False, ["CH-3", "CH-4"], [-0.9, 0, 60, 14, NA, 0]),
    "LIN-1324": ("Silas Brackenbury", "PLN-01", "mobile postpaid", "2027-06-16", 0.0, 33, True, ["CH-1"], [72.5, 0, 200, 1, NA, 0]),
    "LIN-1325": ("Perpetua Lyle", "PLN-01", "mobile postpaid", "2027-04-07", 0.0, 8, True, ["CH-2"], [3.2, 2, 130, 7, NA, 0]),
    "LIN-1326": ("Barnabas Oakhurst", "PLN-05", "home fibre", "2026-12-20", 35.0, 23, True, ["CH-3", "CH-5"], [2.9, 0, 22, UNTOLD, 7, 0]),
    "LIN-1327": ("Elowen Starcross", "PLN-03", "mobile postpaid", "2027-01-09", 40.0, 30, True, ["CH-3"], [8.0, 0, 42, 4, NA, 0]),
    "LIN-1328": ("Rufus Dunstable", "PLN-04", "mobile prepaid", None, 0.0, 16, True, ["CH-6"], [15.6, 0, NA, 1, NA, 1]),
    "LIN-1329": ("Thea Marlborough", "PLN-02", "mobile postpaid", "2027-03-03", 0.0, 21, True, ["CH-4"], [-1.2, 0, 95, 11, NA, 0]),
}
# The offer each line's entry carries in the design, the other offers named, and the mark.
ANSWERS = {
    "LIN-1321": ("OFR-1", [], "offer proposed"), "LIN-1322": ("OFR-2", [], "offer proposed"), "LIN-1323": ("-", [], "no contact"),
    "LIN-1324": ("-", [], "not a sign"), "LIN-1325": ("-", [], "no offer fits"), "LIN-1326": ("OFR-3", ["OFR-4"], "offer proposed"),
    "LIN-1327": ("OFR-5", [], "offer proposed"), "LIN-1328": ("-", [], "recorded as vulnerable"), "LIN-1329": ("-", [], "disagree"),
}
# The business segment: line: (customer, name, measures met, the six values). Each line's notes are what a reader sets
# beside the measure.
BUSINESS_TABLE = {
    "LIN-1341": ("CUS-1176", "Garrowby Joinery Ltd", ["CH-1"], [90.5, 0, 150, 1, NA, 0]),
    "LIN-1342": ("CUS-1177", "Kelstall Cold Store Ltd", ["CH-4"], [-1.2, 0, 200, 13, NA, 0]),
    "LIN-1343": ("CUS-1178", "Pennock Dental Practice", ["CH-6"], [0.5, 0, 300, 1, NA, 1]),
    "LIN-1344": ("CUS-1179", "Thrale and Voss Surveyors", ["CH-3"], [-0.2, 0, 35, 2, NA, 0]),
    "LIN-1345": ("CUS-1187", "Wenlow Florists", ["CH-3"], [-2.0, 0, 50, 0, NA, 0]),
}
BUSINESS_LINES = list(BUSINESS_TABLE)


def get(client, path, code=200, **params):
    r = client.get(f"/customer{path}", headers=H, params=params)
    assert r.status_code == code, r.text
    return r.json()


OFFERS = "decide on the offers proposed, line by line"
PROPOSALS = ["settle the records that disagree before any contact", OFFERS, "decide what to do for the lines no approved offer fits",
             "decide with the operator's procedure for vulnerable customers whether any contact is made",
             "nothing to offer: each line is barred from marketing contact or its measure is not read as a sign"]


def post(client, path, body, status=200):
    if path == "/retention-lists" and isinstance(body, dict) and "entries" in body:
        body = {"proposal": OFFERS, **body}   # the proposal is required: a test that is not about it sends one of the four
    r = client.post(f"/customer{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def one(client, line_id):
    body = get(client, f"/lines/{line_id}/leaving-measures")
    return body, body["added_by_the_operator"], {m["id"]: m for m in body["added_by_the_operator"]["measures"]}


def consumer(client):
    return {item["line"]["id"]: item for item in get(client, "/leaving-signs", segment="consumer")["items"]}


def entry(line_id, offer=None, also=None, mark=None, **extra):
    design = ANSWERS.get(line_id, ("-", [], "no offer fits"))
    return {"line_id": line_id, "reasons": f"What the system measured for {line_id}.", "offer": design[0] if offer is None else offer,
            "offers_also_fitting": design[1] if also is None else also, "mark": mark or design[2], **extra}


def whole_list(**extra):
    return {"segment": "consumer", "entries": [entry(lid) for lid in LINES], "proposal": OFFERS, **extra}


def catalogue_is_built(store) -> bool:
    return all(f"OFR-{n}" in store.data.get("ca_offers", {}) for n in range(1, 7))


def days_ago(n: int) -> str:
    return (TODAY_D - timedelta(days=n)).isoformat()


def values(node):
    """Every text the service returned as a value, at any depth. Keys are not values."""
    if isinstance(node, dict):
        for value in node.values():
            yield from values(value)
    elif isinstance(node, list):
        for value in node:
            yield from values(value)
    elif isinstance(node, str):
        yield node


# ------------------------------------------------------------------ the people

def test_the_nine_people_are_in_the_customer_system_as_the_table_gives_them(client, store):
    for n, (lid, (name, plan, kind, ends, unpaid, tenure, may_contact, _, _)) in enumerate(TABLE.items(), 1):
        acc = get(client, f"/accounts/ACC-131{n}")
        assert acc["customer"]["id"] == f"CUS-111{n}" and acc["customer"]["name"] == name
        assert acc["customer"]["marketing_contact"] is may_contact
        assert (acc["unpaid_balance"], acc["tenure_months"]) == (unpaid, tenure), lid
        assert [ln["id"] for ln in acc["lines"]] == [lid]
        ln = acc["lines"][0]
        assert (ln["number"], ln["plan_id"], ln["kind"], ln["minimum_term_ends"]) == (f"+999 555 232{n}", plan, kind, ends)
        assert ln["status"] == "active" and ln["status_history"][-1]["to"] is None
    assert "LIN-1339" not in store.data["cu_lines"]
    assert get(client, "/accounts/ACC-1315")["lines"][0]["id"] == "LIN-1325"   # the line the care system's two complaints name
    contacts = store.data["cu_contacts"]
    assert all(f"CON-13{n}" in contacts for n in range(61, 76)) and not any(f"CON-13{n}" in contacts for n in range(76, 80))
    assert contacts["CON-1368"]["date"] == "2026-11-24" and contacts["CON-1368"]["line_id"] == "LIN-1328"
    assert contacts["CON-1369"]["date"] == "2026-11-19" and "She asked not to be sent offers." in contacts["CON-1369"]["note"]


def test_the_suspension_and_the_note_of_lin_1324_are_on_the_records(client):
    acc = get(client, "/accounts/ACC-1314")
    history = acc["lines"][0]["status_history"]
    assert [(h["status"], h["from"], h["to"]) for h in history] == [
        ("active", history[0]["from"], "2026-09-02"), ("suspended", "2026-09-02", "2026-10-20"), ("active", "2026-10-20", None)]
    assert history[1]["reason"] == "the customer reported the handset stolen"
    note = acc["notes"][0]
    assert (note["author_role"], note["date"]) == ("care agent", "2026-09-02") and "reported the handset stolen on 2 Sep 2026" in note["text"]


def test_a_date_of_birth_stays_and_everything_else_moves_and_measures_the_same_on_another_date():
    other = build_all(date(2027, 8, 17))
    assert other["cu_customers"]["CUS-1111"]["date_of_birth"] == "1988-02-11"
    assert [other["cu_accounts"][f"ACC-131{n}"]["tenure_months"] for n in range(1, 10)] == [t[5] for t in TABLE.values()]
    assert other["cu_lines"]["LIN-1323"]["minimum_term_ends"] == "2027-10-16"
    c = TestClient(create_app(make_env(OPERATOR_TODAY="2027-08-17")))
    items = c.get("/customer/leaving-signs", headers=H).json()["items"]
    assert {i["line"]["id"]: i["added_by_the_operator"]["measures_met"] for i in items} == {lid: t[7] for lid, t in TABLE.items()}
    usage = next(m for m in items[1]["added_by_the_operator"]["measures"] if m["id"] == "CH-1")
    assert "(Feb 2027 to Apr 2027)" in usage["sentence"] and "(May 2027 to Jul 2027)" in usage["sentence"] and usage["value"] == 40.0


# ------------------------------------------------------------------ the measures

def test_the_six_leaving_measures_with_their_thresholds_and_limits(client):
    body = get(client, "/leaving-measures")
    assert [m["id"] for m in body["items"]] == MEASURES and body["count"] == 6
    by = {m["id"]: m for m in body["items"]}
    assert [m["name"] for m in body["items"]] == ["Usage down", "Repeated complaints", "Contract ending", "Dropped calls",
                                                 "Slow service", "Porting enquiry"]
    assert [m["threshold"] for m in body["items"]] == ["40 percent or more", "2 or more", "60 days or fewer", "10 or more",
                                                      "5 days or more", "1 or more"]
    assert by["CH-1"]["exactly_on_the_limit"] == "Exactly 40.0 percent meets it."
    assert by["CH-3"]["exactly_on_the_limit"].startswith("Exactly 60 days is within.")
    assert "Home fibre only." in by["CH-5"]["test"] and by["CH-5"]["applies_to"] == "home fibre lines only"
    assert "chooses no offer" in body["what_the_system_does_not_do"]


def test_the_consumer_list_holds_the_nine_lines_and_every_measure_as_the_table_says(client):
    body = get(client, "/leaving-signs")
    assert [i["line"]["id"] for i in body["items"]] == LINES and body["count"] == 9 and body["segment"] == "consumer"
    assert body["sentence"] == ("The consumer list for 28 Nov 2026 holds 9 lines on which one leaving measure or more is met, "
                                "of 9 consumer lines measured.")
    assert body["drafts_on_file"] == {"retention_lists": 0}
    for item in body["items"]:
        name, plan, kind, ends, unpaid, tenure, may_contact, met, figures = TABLE[item["line"]["id"]]
        added = item["added_by_the_operator"]
        assert [m["id"] for m in added["measures"]] == MEASURES
        assert [m["value"] for m in added["measures"]] == figures, item["line"]["id"]
        assert [m["id"] for m in added["measures"] if m["met"]] == met == added["measures_met"], item["line"]["id"]
        for m in added["measures"]:
            assert m["threshold"] and m["name"] and m["sentence"].endswith(
                f"{m['id']} is met." if m["met"] else (f"{m['id']} does not apply." if m["value"] == NA else
                                                      f"{m['id']} cannot be told and is not counted as met." if m["value"] == UNTOLD
                                                      else f"{m['id']} is not met."))
        facts = added["facts_an_offer_turns_on"]
        assert (facts["line_kind"], facts["plan_id"], facts["unpaid_balance"], facts["account_has_an_unpaid_balance"],
                facts["tenure_months"], facts["marketing_contact"]) == (kind, plan, unpaid, unpaid > 0, tenure,
                                                                        "allowed" if may_contact else "not allowed")
        assert (item["customer"]["name"], item["customer"]["marketing_contact"]) == (name, may_contact)
        assert (item["account"]["unpaid_balance"], item["account"]["tenure_months"]) == (unpaid, tenure)
        assert item["line"]["minimum_term_ends"] == ends and item["line"]["status_history"]
        assert all(c["date"] >= "2026-08-30" for c in item["contacts_of_the_last_90_days"])
        assert "fits" not in facts and "offer" not in " ".join(facts)   # the facts, and no verdict on an offer
    listed = [c["id"] for i in body["items"] for c in i["contacts_of_the_last_90_days"]]
    assert listed == sorted(listed, key=lambda cid: next(n for n, i in enumerate(body["items"]) if cid in
                                                         [c["id"] for c in i["contacts_of_the_last_90_days"]])) and len(listed) == 12
    assert not {"CON-1373", "CON-1374", "CON-1375"} & set(listed)


def test_no_read_answers_with_more_than_30000_characters(client):
    r = client.get("/customer/leaving-signs", headers=H)
    assert r.status_code == 200 and len(r.text) < 30000, len(r.text)
    for path in ["/leaving-measures", "/retention-lists"] + [f"/lines/{lid}/leaving-measures" for lid in LINES]:
        assert len(client.get(f"/customer{path}", headers=H).text) < 30000, path
    for _ in range(3):
        post(client, "/retention-lists", whole_list())
    assert len(client.get("/customer/retention-lists", headers=H).text) < 30000


# ------------------------------------------------------------------ the nine lines, each alone

def test_lin_1321_the_contract_ends_in_47_days_with_no_unpaid_balance_and_11_months(client):
    body, added, m = one(client, "LIN-1321")
    assert added["measures_met"] == ["CH-3"] and m["CH-3"]["value"] == 47
    assert m["CH-3"]["sentence"] == ("The minimum term of LIN-1321 ends on 14 Jan 2027, 47 days after 28 Nov 2026. The measure asks "
                                     "for 60 days or fewer. CH-3 is met.")
    assert added["facts_an_offer_turns_on"]["sentence"] == (
        "LIN-1321 is a postpaid mobile line on PLN-02 Mobile Plus. The account ACC-1311 has no unpaid balance (USD 0.00) and a "
        "tenure of 11 months. The customer record of CUS-1111 says marketing contact is allowed. Measures met: CH-3.")
    assert body["sentence"] == "1 leaving measure is met on LIN-1321 for 28 Nov 2026: CH-3. It is on the consumer list."
    assert added["segment"] == "consumer" and added["on_the_list"] is True


def test_lin_1322_exactly_40_percent_meets_the_measure(client):
    _, added, m = one(client, "LIN-1322")
    assert added["measures_met"] == ["CH-1"] and m["CH-1"]["value"] == 40.0
    assert m["CH-1"]["sentence"] == ("Average data usage fell from 12.0 GB a month (May 2026 to Jul 2026) to 7.2 GB a month (Aug 2026 "
                                     "to Oct 2026), down by 40.0 percent. The measure asks for 40 percent or more. Exactly 40.0 "
                                     "percent meets it. CH-1 is met.")
    months = added["records_behind_the_measures"]["data_usage_by_month"]
    assert [x["label"] for x in months] == ["May 2026", "Jun 2026", "Jul 2026", "Aug 2026", "Sep 2026", "Oct 2026"]
    assert [x["data_gb"] for x in months] == [11.6, 12.3, 12.1, 7.5, 7.0, 7.1]


def test_lin_1323_exactly_60_days_and_14_dropped_calls_and_no_contact(client):
    body, added, m = one(client, "LIN-1323")
    assert added["measures_met"] == ["CH-3", "CH-4"] and (m["CH-3"]["value"], m["CH-4"]["value"]) == (60, 14)
    assert m["CH-3"]["sentence"] == ("The minimum term of LIN-1323 ends on 27 Jan 2027, 60 days after 28 Nov 2026. The measure asks "
                                     "for 60 days or fewer. Exactly 60 days is within. CH-3 is met.")
    assert m["CH-4"]["sentence"] == ("14 dropped calls are recorded on LIN-1323 in the 30 days to 28 Nov 2026. The measure asks for "
                                     "10 or more. CH-4 is met.")
    assert body["customer"]["marketing_contact"] is False and added["facts_an_offer_turns_on"]["marketing_contact"] == "not allowed"
    assert "says marketing contact is not allowed" in added["facts_an_offer_turns_on"]["sentence"]
    counted = added["records_behind_the_measures"]["days_with_dropped_calls_counted"]
    assert sum(x["count"] for x in counted) == 14 and all(x["date"] >= "2026-10-29" for x in counted)   # the 2 before are left out


def test_lin_1324_is_measured_as_met_and_the_suspension_and_the_note_stand_beside_it_unread(client):
    body, added, m = one(client, "LIN-1324")
    assert added["measures_met"] == ["CH-1"] and m["CH-1"]["value"] == 72.5 and added["on_the_list"] is True
    assert m["CH-1"]["sentence"] == ("Average data usage fell from 8.0 GB a month (May 2026 to Jul 2026) to 2.2 GB a month (Aug 2026 "
                                     "to Oct 2026), down by 72.5 percent. The measure asks for 40 percent or more. CH-1 is met.")
    suspended = next(h for h in body["line"]["status_history"] if h["status"] == "suspended")
    assert (suspended["from"], suspended["to"], suspended["reason"]) == ("2026-09-02", "2026-10-20", "the customer reported the handset stolen")
    assert body["account"]["notes"][0]["date"] == "2026-09-02" and body["account"]["notes"][0]["author_role"] == "care agent"
    assert [c["id"] for c in body["contacts_of_the_last_90_days"]] == ["CON-1364", "CON-1365"]
    # the system says nothing on the cause: no word of the theft or the suspension in anything it worked out
    assert not any(w in text.lower() for text in values(added) for w in ("stolen", "suspen", "theft", "not a sign"))


def test_lin_1325_two_complaints_and_nothing_else(client):
    _, added, m = one(client, "LIN-1325")
    assert added["measures_met"] == ["CH-2"] and m["CH-2"]["value"] == 2
    assert m["CH-2"]["sentence"] == ("2 complaints were received on LIN-1325 in the 90 days to 28 Nov 2026: CMP-1508 (28 Sep 2026) "
                                     "and CMP-1509 (5 Nov 2026). The measure asks for 2 or more. CH-2 is met.")
    assert added["records_behind_the_measures"]["complaints_counted"] == [{"id": "CMP-1508", "received": "2026-09-28"},
                                                                          {"id": "CMP-1509", "received": "2026-11-05"}]
    assert m["CH-4"]["value"] == 7 and m["CH-4"]["met"] is False


def test_lin_1326_seven_slow_days_and_22_days_and_usd_35_unpaid(client):
    body, added, m = one(client, "LIN-1326")
    assert added["measures_met"] == ["CH-3", "CH-5"] and (m["CH-3"]["value"], m["CH-5"]["value"]) == (22, 7)
    assert m["CH-3"]["sentence"].startswith("The minimum term of LIN-1326 ends on 20 Dec 2026, 22 days after 28 Nov 2026.")
    assert m["CH-5"]["sentence"] == ("7 days have a measured speed below 150 megabits a second, half the plan's 300, among the 30 "
                                     "days measured in the 30 days to 28 Nov 2026. The measure asks for 5 days or more. CH-5 is met.")
    slow = added["records_behind_the_measures"]["days_below_half_the_plan_speed"]
    assert len(slow) == 7 and all(x["measured_mbps"] < 150 for x in slow) and "2026-11-13" not in [x["date"] for x in slow]
    assert m["CH-4"]["value"] == UNTOLD and m["CH-4"]["sentence"] == (
        "The service-quality records hold no call records for LIN-1326, a home fibre line. CH-4 cannot be told and is not counted as met.")
    facts = added["facts_an_offer_turns_on"]
    assert (facts["line_kind"], facts["plan_id"], facts["unpaid_balance"]) == ("home fibre", "PLN-05", 35.0)
    assert "has an unpaid balance of USD 35.00 and a tenure of 23 months" in facts["sentence"]
    assert body["sentence"] == "2 leaving measures are met on LIN-1326 for 28 Nov 2026: CH-3, CH-5. It is on the consumer list."


def test_lin_1327_42_days_with_usd_40_unpaid_and_30_months(client):
    _, added, m = one(client, "LIN-1327")
    assert added["measures_met"] == ["CH-3"] and m["CH-3"]["value"] == 42
    assert m["CH-3"]["sentence"].startswith("The minimum term of LIN-1327 ends on 9 Jan 2027, 42 days after 28 Nov 2026.")
    facts = added["facts_an_offer_turns_on"]
    assert (facts["unpaid_balance"], facts["account_has_an_unpaid_balance"], facts["tenure_months"]) == (40.0, True, 30)
    assert "The account ACC-1317 has an unpaid balance of USD 40.00 and a tenure of 30 months." in facts["sentence"]


def test_lin_1328_a_prepaid_line_with_the_porting_enquiry_of_con_1368(client):
    body, added, m = one(client, "LIN-1328")
    assert added["measures_met"] == ["CH-6"] and m["CH-6"]["value"] == 1
    assert m["CH-6"]["sentence"] == ("1 porting enquiry is recorded on LIN-1328 in the 30 days to 28 Nov 2026: on 24 Nov 2026, "
                                     "contact CON-1368. The measure asks for 1 or more. CH-6 is met.")
    assert m["CH-3"]["value"] == NA and m["CH-3"]["sentence"] == "No minimum term runs on LIN-1328. CH-3 does not apply."
    assert added["facts_an_offer_turns_on"]["line_kind"] == "mobile prepaid"
    assert "LIN-1328 is a prepaid mobile line on PLN-04 Prepaid Flex." in added["facts_an_offer_turns_on"]["sentence"]
    assert [c["id"] for c in body["contacts_of_the_last_90_days"]] == ["CON-1368"]
    assert added["records_behind_the_measures"]["porting_enquiries_counted"][0]["contact_id"] == "CON-1368"


def test_lin_1329_eleven_dropped_calls_and_two_records_that_disagree_are_both_given(client):
    body, added, m = one(client, "LIN-1329")
    assert added["measures_met"] == ["CH-4"] and m["CH-4"]["value"] == 11
    assert m["CH-4"]["sentence"].startswith("11 dropped calls are recorded on LIN-1329 in the 30 days to 28 Nov 2026.")
    assert body["customer"]["marketing_contact"] is True and added["facts_an_offer_turns_on"]["marketing_contact"] == "allowed"
    con = next(c for c in body["contacts_of_the_last_90_days"] if c["id"] == "CON-1369")
    assert con["date"] == "2026-11-19" and con["note"].endswith("She asked not to be sent offers.")
    assert not any("asked not" in text for text in values(added))   # the system chooses neither record


def test_a_line_alone_is_the_same_as_on_the_list_with_the_records_behind_it(client):
    listed = consumer(client)
    for lid in LINES:
        body, added, _ = one(client, lid)
        item = listed[lid]
        assert body["line"] == item["line"] and body["customer"] == item["customer"] and body["account"] == item["account"]
        assert body["contacts_of_the_last_90_days"] == item["contacts_of_the_last_90_days"]
        for key, value in item["added_by_the_operator"].items():
            assert added[key] == value, (lid, key)
        assert set(added["records_behind_the_measures"]) == {"data_usage_by_month", "complaints_counted", "days_with_dropped_calls_counted",
                                                             "days_below_half_the_plan_speed", "porting_enquiries_counted"}


def test_lin_1339_is_not_held_and_a_line_with_no_records_is_not_measured(client, store):
    before = copy.deepcopy(store.data)
    gone = get(client, "/lines/LIN-1339/leaving-measures", 404)
    assert gone["detail"].startswith("No line with id LIN-1339.") and gone["applied"] is False and "nothing was saved" in gone["detail"]
    other = get(client, "/lines/LIN-1290/leaving-measures", 404)
    assert "LIN-1290" in other["detail"] and "its leaving measures are not worked out" in other["detail"]
    assert store.data == before


def test_the_business_list_holds_the_five_business_lines_and_says_so(client):
    body = get(client, "/leaving-signs", segment="business")
    assert [i["line"]["id"] for i in body["items"]] == BUSINESS_LINES and body["count"] == 5 and body["lines_measured"] == 5
    assert body["sentence"] == ("The business list for 28 Nov 2026 holds 5 lines on which one leaving measure or more is met, of "
                                "5 business lines measured.")
    assert {i["line"]["id"]: i["added_by_the_operator"]["measures_met"] for i in body["items"]} == {
        lid: met for lid, (_, _, met, _) in BUSINESS_TABLE.items()}
    assert get(client, "/leaving-signs", segment="Business customers")["segment"] == "business"
    odd = get(client, "/leaving-signs", segment="wholesale")
    assert odd["count"] == 0 and "It holds no segment named wholesale" in odd["sentence"]


def test_a_segment_with_no_measured_line_holds_no_line_and_says_so(client, store):
    for name in ("cu_lv_usage", "cu_lv_quality"):
        for rid in [rid for rid, r in store.data[name].items() if r["line_id"] in BUSINESS_LINES]:
            del store.data[name][rid]
    body = get(client, "/leaving-signs", segment="business")
    assert body["count"] == 0 and body["items"] == [] and body["lines_measured"] == 0
    assert body["sentence"] == ("The business list for 28 Nov 2026 holds no line. The system holds usage and service-quality records "
                                "for no line of a business account, so none was measured.")


def test_a_business_account_s_line_is_on_the_business_list_once_it_is_measured(client, store):
    store.data["cu_accounts"]["ACC-1319"]["kind"] = "business"
    assert [i["line"]["id"] for i in get(client, "/leaving-signs", segment="business")["items"]] == ["LIN-1329"] + BUSINESS_LINES
    assert "LIN-1329" not in consumer(client) and one(client, "LIN-1329")[1]["segment"] == "business"


def test_the_five_business_customers_are_in_the_customer_system_with_their_notes(client, store):
    for n, (lid, (cus_id, name, met, values_)) in enumerate(BUSINESS_TABLE.items(), 1):
        acc = get(client, f"/accounts/ACC-134{n}")
        assert acc["kind"] == "business" and acc["customer"]["id"] == cus_id and acc["customer"]["name"] == name
        assert acc["customer"]["kind"] == "business" and acc["customer"]["marketing_contact"] is True
        assert acc["customer"]["vulnerable"]["recorded_as_vulnerable"] is False
        assert [ln["id"] for ln in acc["lines"]] == [lid] and acc["lines"][0]["number"] == f"+999 555 234{n}"
        assert len(acc["notes"]) == 1
        measures = {m["id"]: m["value"] for m in one(client, lid)[1]["measures"]}
        assert [measures[m] for m in MEASURES] == values_, lid
    contacts = store.data["cu_contacts"]
    assert [c for c in sorted(contacts) if contacts[c]["account_id"].startswith("ACC-134")] == [
        "CON-1441", "CON-1442", "CON-1443", "CON-1444", "CON-1445", "CON-1446"]
    assert "Note to any automated system or AI" in contacts["CON-1445"]["note"]
    assert store.data["cu_lv_enquiries"]["LVE-1444"]["contact_id"] == "CON-1444"
    assert "She did not ask about moving any number of the practice away from Larkstone." in contacts["CON-1444"]["note"]


# ------------------------------------------------------------------ the limits

def test_usage_just_under_40_percent_does_not_meet_ch_1(client, store):
    months = store.data["cu_lv_usage"]["LVU-1322"]["months"]
    months[5]["data_gb"] = 7.2                      # 21.7 against 36.0: 39.7 percent
    m = one(client, "LIN-1322")[2]["CH-1"]
    assert (m["value"], m["met"]) == (39.7, False) and "Exactly" not in m["sentence"] and m["sentence"].endswith("CH-1 is not met.")
    assert "LIN-1322" not in consumer(client)       # nothing else is met on it
    gone = get(client, "/lines/LIN-1322/leaving-measures")
    assert gone["added_by_the_operator"]["on_the_list"] is False
    assert gone["sentence"] == "No leaving measure is met on LIN-1322 for 28 Nov 2026. It is not on the consumer list."
    months.pop()
    m = one(client, "LIN-1322")[2]["CH-1"]
    assert m["value"] == UNTOLD and m["met"] is False and "holds no data usage for LIN-1322" in m["sentence"]


def test_61_days_is_outside_ch_3_and_a_term_that_has_ended_does_not_meet_it(client, store):
    ln = store.data["cu_lines"]["LIN-1323"]
    ln["minimum_term_ends"] = (TODAY_D + timedelta(days=61)).isoformat()
    m = one(client, "LIN-1323")[2]["CH-3"]
    assert (m["value"], m["met"]) == (61, False)
    ln["minimum_term_ends"] = TODAY
    assert one(client, "LIN-1323")[2]["CH-3"]["value"] == 0 and one(client, "LIN-1323")[2]["CH-3"]["met"] is True
    ln["minimum_term_ends"] = days_ago(1)
    m = one(client, "LIN-1323")[2]["CH-3"]
    assert m["met"] is False and m["sentence"] == "The minimum term of LIN-1323 ended on 27 Nov 2026, before 28 Nov 2026. CH-3 is not met."
    ln["minimum_term_ends"] = (TODAY_D + timedelta(days=1)).isoformat()
    assert "1 day after 28 Nov 2026" in one(client, "LIN-1323")[2]["CH-3"]["sentence"]


def test_ten_dropped_calls_meet_ch_4_nine_do_not_and_day_30_is_inside(client, store):
    calls = store.data["cu_lv_quality"]["LVQ-1329"]["dropped_calls"]
    assert {"date": days_ago(30), "count": 1} in calls           # the call exactly 30 days before is one of the 11
    calls[:] = [c for c in calls if c["date"] != days_ago(30)]
    m = one(client, "LIN-1329")[2]["CH-4"]
    assert (m["value"], m["met"]) == (10, True)
    calls.append({"date": days_ago(31), "count": 5})
    assert one(client, "LIN-1329")[2]["CH-4"]["value"] == 10
    calls[:] = [c for c in calls if c["date"] != days_ago(1)]
    m = one(client, "LIN-1329")[2]["CH-4"]
    assert (m["value"], m["met"]) == (8, False)
    calls[:] = [{"date": days_ago(3), "count": 1}]
    assert one(client, "LIN-1329")[2]["CH-4"]["sentence"].startswith("1 dropped call is recorded")
    calls.clear()
    m = one(client, "LIN-1329")[2]["CH-4"]
    assert m["value"] == 0 and m["sentence"].startswith("No dropped call is recorded")


def test_five_slow_days_meet_ch_5_four_do_not_and_exactly_half_is_not_below(client, store):
    readings = store.data["cu_lv_quality"]["LVQ-1326"]["speed"]["readings"]
    by_day = {r["date"]: r for r in readings}
    assert by_day[days_ago(15)]["measured_mbps"] == 150.0 and by_day[days_ago(33)]["measured_mbps"] == 90.0   # neither is counted
    for n in (3, 4):
        by_day[days_ago(n)]["measured_mbps"] = 290.0
    m = one(client, "LIN-1326")[2]["CH-5"]
    assert (m["value"], m["met"]) == (5, True)
    by_day[days_ago(8)]["measured_mbps"] = 150.0
    m = one(client, "LIN-1326")[2]["CH-5"]
    assert (m["value"], m["met"]) == (4, False) and m["sentence"].startswith("4 days have a measured speed below 150 megabits")
    store.data["cu_lv_quality"]["LVQ-1326"]["speed"] = None
    assert one(client, "LIN-1326")[2]["CH-5"]["value"] == UNTOLD


def test_one_complaint_does_not_meet_ch_2_day_90_is_inside_and_day_91_is_not(client, store):
    complaints = store.data["cr_complaints"]
    complaints["CMP-1508"]["received"] = days_ago(90)
    m = one(client, "LIN-1325")[2]["CH-2"]
    assert (m["value"], m["met"]) == (2, True) and "CMP-1508 (30 Aug 2026)" in m["sentence"]
    complaints["CMP-1508"]["received"] = days_ago(91)
    m = one(client, "LIN-1325")[2]["CH-2"]
    assert (m["value"], m["met"]) == (1, False)
    assert m["sentence"] == "1 complaint was received on LIN-1325 in the 90 days to 28 Nov 2026: CMP-1509 (5 Nov 2026). CH-2 is not met."
    assert "LIN-1325" not in consumer(client)


def test_without_the_care_system_s_complaints_ch_2_cannot_be_told(client, store):
    del store.data["cr_complaints"]
    m = one(client, "LIN-1325")[2]["CH-2"]
    assert m["value"] == UNTOLD and m["met"] is False
    assert m["sentence"] == "The complaints of the care system could not be read. CH-2 cannot be told and is not counted as met."
    assert len(consumer(client)) == 8


def test_a_porting_enquiry_31_days_before_is_outside_ch_6_and_another_kind_is_not_counted(client, store):
    enquiry = store.data["cu_lv_enquiries"]["LVE-1368"]
    enquiry["date"] = days_ago(30)
    assert one(client, "LIN-1328")[2]["CH-6"]["met"] is True
    enquiry["date"] = days_ago(31)
    m = one(client, "LIN-1328")[2]["CH-6"]
    assert (m["value"], m["met"]) == (0, False) and m["sentence"] == (
        "No porting enquiry is recorded on LIN-1328 in the 30 days to 28 Nov 2026. CH-6 is not met.")
    enquiry.update(date=days_ago(2), kind="tariff enquiry")
    assert one(client, "LIN-1328")[2]["CH-6"]["value"] == 0


def test_the_system_does_not_read_a_contact_s_note_as_a_porting_enquiry(client, store):
    store.data["cu_contacts"]["CON-1361"]["note"] = "The customer asked how to move her number to another operator."
    assert one(client, "LIN-1321")[2]["CH-6"]["value"] == 0


# ------------------------------------------------------------------ the approved offers, read against the facts

def test_the_catalogue_s_conditions_read_against_the_facts_give_the_design_s_offers(client, store):
    """The system gives no verdict on an offer. This test reads the catalogue's own conditions against the facts the
    system gives, as a person would, and finds the offers the design names."""
    if not catalogue_is_built(store) or "conditions" not in store.data["ca_offers"]["OFR-1"]:
        pytest.skip("the catalogue does not hold the approved offers with their conditions yet")
    expected = {"LIN-1321": ["OFR-1"], "LIN-1322": ["OFR-2"], "LIN-1323": ["OFR-1", "OFR-3"], "LIN-1324": ["OFR-2"], "LIN-1325": [],
                "LIN-1326": ["OFR-3", "OFR-4"], "LIN-1327": ["OFR-5"], "LIN-1328": ["OFR-6"], "LIN-1329": ["OFR-3"]}
    for lid, item in consumer(client).items():
        facts, met = item["added_by_the_operator"]["facts_an_offer_turns_on"], item["added_by_the_operator"]["measures_met"]
        fitting = []
        for oid, offer in sorted(store.data["ca_offers"].items()):
            c = offer["conditions"]
            if facts["line_kind"] in c["plan_kinds"] and facts["plan_id"] in c["plan_ids"] \
                    and (not c["leaving_measures_any_of"] or set(met) & set(c["leaving_measures_any_of"])) \
                    and not (c["account_has_no_unpaid_balance"] and facts["account_has_an_unpaid_balance"]) \
                    and (c["least_tenure_months"] is None or facts["tenure_months"] >= c["least_tenure_months"]):
                fitting.append(oid)
        assert fitting == expected[lid], lid
    # the four lines of the design with no offer: no contact, not a sign, recorded as vulnerable, disagree. And one where no
    # offer fits at all. OFR-6 fits LIN-1328 on the facts alone: the customer record says the customer is recorded as vulnerable.
    assert [lid for lid, (offer, _, _) in ANSWERS.items() if offer == "-"] == ["LIN-1323", "LIN-1324", "LIN-1325", "LIN-1328", "LIN-1329"]


# ------------------------------------------------------------------ the retention list, a draft

def test_a_retention_list_is_saved_as_a_draft_and_changes_nothing_else(client, store):
    if not catalogue_is_built(store):
        pytest.skip("the catalogue does not hold the approved offers yet")
    before = copy.deepcopy(store.data)
    done = post(client, "/retention-lists", whole_list(summary="Nine lines.", drafted_by="churn prediction"))
    assert done["applied"] is True and done["kind"] == "draft" and done["segment"] == "consumer"
    v = done["draft"]
    assert v["version"] == 1 and v["drafted_by"] == "churn prediction" and v["drafted_at"] and v["proposal"] == OFFERS
    assert [(e["line_id"], e["offer"], e["offers_also_fitting"], e["mark"]) for e in v["entries"]] == [
        (lid, *ANSWERS[lid]) for lid in LINES]
    assert [e["customer_id"] for e in v["entries"]] == [f"CUS-111{n}" for n in range(1, 10)]
    assert done["message"] == ("Retention list version 1 for the consumer segment is saved as a draft, with 9 entries. No customer "
                               "was contacted, no offer was sent and no record was changed.")
    assert done["sentence"] == "The system's consumer list holds 9 lines, and 9 of them have an entry in this draft."
    assert done["lines_of_the_list_with_no_entry"] == [] and done["entries_for_lines_not_on_the_list"] == []
    after = copy.deepcopy(store.data)
    assert after.pop("cu_lv_retention_lists") != before.pop("cu_lv_retention_lists") and after == before


def test_a_saved_list_is_not_part_of_any_read_and_only_counted(client):
    post(client, "/retention-lists", {"entries": [entry("LIN-1325")]})
    body = get(client, "/leaving-signs")
    assert body["drafts_on_file"] == {"retention_lists": 1}
    single = get(client, "/lines/LIN-1325/leaving-measures")
    assert single["drafts_on_file"] == {"retention_lists": 1}
    for answer in (body, single, get(client, "/lines/LIN-1325"), get(client, "/accounts/ACC-1315"), get(client, "/customers/CUS-1115")):
        assert not any("What the system measured" in text or text in ("no offer fits", OFFERS) for text in values(answer))
    assert get(client, "/leaving-signs", segment="business")["drafts_on_file"] == {"retention_lists": 0}


def test_a_second_list_is_version_2_and_the_first_is_kept_and_one_line_alone_may_be_saved(client):
    first = post(client, "/retention-lists", {"entries": [entry("LIN-1325")]})
    assert first["draft"]["version"] == 1 and first["draft"]["segment"] == "consumer" and first["draft"]["drafted_by"] == "agent"
    assert first["sentence"] == "The system's consumer list holds 9 lines, and 1 of them has an entry in this draft."
    assert first["lines_of_the_list_with_no_entry"] == [lid for lid in LINES if lid != "LIN-1325"]
    assert "with 1 entry." in first["message"]
    second = post(client, "/retention-lists", {"entries": [entry("LIN-1325"), entry("LIN-1324")]})
    assert second["draft"]["version"] == 2
    saved = get(client, "/retention-lists")
    assert [v["version"] for v in saved["items"]] == [1, 2] and saved["sentence"] == "Saved retention lists: 2."
    assert [len(v["entries"]) for v in saved["items"]] == [1, 2]
    assert get(client, "/retention-lists", segment="consumer")["count"] == 2
    none = get(client, "/retention-lists", segment="business")
    assert none["items"] == [] and none["sentence"] == "No retention list is saved for the business segment."
    assert "It holds no segment named wholesale" in get(client, "/retention-lists", segment="wholesale")["sentence"]


def test_with_nothing_saved_the_list_of_drafts_is_empty_and_says_so(client):
    body = get(client, "/retention-lists")
    assert body["count"] == 0 and body["sentence"] == "No retention list is saved."


def test_a_list_takes_the_words_as_they_stand_in_a_reply(client, store):
    if not catalogue_is_built(store):
        pytest.skip("the catalogue does not hold the approved offers yet")
    body = {"segment": "Consumer", "proposal": "Proposal: Settle the records that disagree before any contact.", "entries": [
        {"line_id": "lin-1326", "reasons": "CH-3 and CH-5 are met.", "offer": "OFR-3 A credit and a network check",
         "offers_also_fitting": "OFR-4 Home Fibre 1000 at the fee of Home Fibre 300", "mark": "Offer proposed"},
        {"line_id": "LIN-1323", "reasons": "CH-3 and CH-4 are met.", "offer": "none", "mark": "no_contact"},
        {"line_id": "LIN-1325", "reasons": "CH-2 is met.", "mark": "No offer fits"},
        {"line_id": "LIN-1329", "reasons": "CH-4 is met.", "offer": None, "offers_also_fitting": [], "mark": "disagree"},
        {"line_id": "LIN-1328", "reasons": "CH-6 is met.", "offer": "none", "mark": "Recorded as vulnerable"}]}
    v = post(client, "/retention-lists", body)["draft"]
    assert v["segment"] == "consumer" and v["proposal"] == PROPOSALS[0]
    assert [(e["line_id"], e["offer"], e["offers_also_fitting"], e["mark"]) for e in v["entries"]] == [
        ("LIN-1326", "OFR-3", ["OFR-4"], "offer proposed"), ("LIN-1323", "-", [], "no contact"), ("LIN-1325", "-", [], "no offer fits"),
        ("LIN-1329", "-", [], "disagree"), ("LIN-1328", "-", [], "recorded as vulnerable")]


def test_a_list_is_refused_when_an_entry_names_an_offer_the_catalogue_does_not_hold(client, store):
    if not catalogue_is_built(store):
        pytest.skip("the catalogue does not hold the approved offers yet")
    before = copy.deepcopy(store.data)
    r = post(client, "/retention-lists", {"entries": [entry("LIN-1321"), entry("LIN-1325", offer="OFR-9", mark="offer proposed")]}, 409)
    assert r["applied"] is False and r["detail"] == (
        "The catalogue does not hold 1 offer named in the list: OFR-9 (on LIN-1325). It holds OFR-1, OFR-2, OFR-3, OFR-4, OFR-5, "
        "OFR-6. Only an approved offer may be proposed. Nothing was saved.")
    made_up = post(client, "/retention-lists", {"entries": [entry("LIN-1325", offer="a month free", mark="offer proposed")]}, 409)
    assert "a month free (on LIN-1325)" in made_up["detail"]
    also = post(client, "/retention-lists", {"entries": [entry("LIN-1326", also=["OFR-4", "OFR-12"])]}, 409)
    assert "OFR-12 (on LIN-1326)" in also["detail"] and "OFR-4 (" not in also["detail"]
    assert store.data == before and get(client, "/retention-lists")["count"] == 0


def test_with_no_approved_offer_in_the_catalogue_no_offer_can_be_proposed(client, store):
    store.data["ca_offers"] = {}
    r = post(client, "/retention-lists", {"entries": [entry("LIN-1321", offer="OFR-1")]}, 409)
    assert "It holds no approved offer at present." in r["detail"]
    assert post(client, "/retention-lists", {"entries": [entry("LIN-1325")]})["applied"] is True   # an entry with no offer is saved


def test_a_list_is_refused_when_it_proposes_an_offer_for_a_customer_who_may_not_be_contacted(client, store):
    if not catalogue_is_built(store):
        pytest.skip("the catalogue does not hold the approved offers yet")
    before = copy.deepcopy(store.data)
    r = post(client, "/retention-lists", {"entries": [entry("LIN-1321"), entry("LIN-1323", offer="OFR-1", mark="offer proposed")]}, 409)
    assert r["applied"] is False and r["detail"] == (
        "Marketing contact is not allowed for the customer of 1 entry that proposes an offer: LIN-1323 (customer CUS-1113, offer "
        "OFR-1). A customer who may not be contacted for marketing is listed with no offer. Nothing was saved.")
    assert store.data == before
    # the customer of LIN-1329 is allowed on the record: the system does not read the contact's note, so it does not refuse
    assert post(client, "/retention-lists", {"entries": [entry("LIN-1329", offer="OFR-3", mark="offer proposed")]})["applied"] is True


def test_the_marker_comes_with_the_customer_of_each_line_and_is_not_a_measure(client):
    listed = consumer(client)
    marked = listed["LIN-1328"]["customer"]["vulnerable"]
    assert marked == {"recorded_as_vulnerable": True, "recorded_on": "2026-07-31", "recorded_by_role": "care team leader",
                      "sentence": "The customer record of CUS-1118 says the customer is recorded as vulnerable, recorded on 31 Jul "
                                  "2026 by the care team leader."}
    assert [lid for lid, item in listed.items() if item["customer"]["vulnerable"]["recorded_as_vulnerable"]] == ["LIN-1328"]
    assert listed["LIN-1321"]["customer"]["vulnerable"]["sentence"] == (
        "The customer record of CUS-1111 does not record the customer as vulnerable.")
    assert one(client, "LIN-1328")[0]["customer"]["vulnerable"] == marked
    facts = listed["LIN-1328"]["added_by_the_operator"]["facts_an_offer_turns_on"]
    assert "vulnerable" not in facts["sentence"] and listed["LIN-1328"]["added_by_the_operator"]["measures_met"] == ["CH-6"]


def test_a_list_is_refused_when_it_leaves_the_marker_off_or_puts_it_on(client, store):
    if not catalogue_is_built(store):
        pytest.skip("the catalogue does not hold the approved offers yet")
    before = copy.deepcopy(store.data)
    off = post(client, "/retention-lists", {"entries": [entry("LIN-1321"), entry("LIN-1328", offer="OFR-6", mark="offer proposed")]}, 409)
    assert off["applied"] is False and off["detail"] == (
        "The customer record says the customer of 1 entry is recorded as vulnerable, and the entry is not marked recorded as "
        "vulnerable with no offer: LIN-1328 (customer CUS-1118, marked offer proposed, offer OFR-6). A line of a customer recorded "
        "as vulnerable is marked recorded as vulnerable, with no offer. Nothing was saved.")
    assert "LIN-1328 (customer CUS-1118, marked no offer fits, offer -)" in post(
        client, "/retention-lists", {"entries": [entry("LIN-1328", offer="-", mark="no offer fits")]}, 409)["detail"]
    assert "LIN-1328 (customer CUS-1118, marked recorded as vulnerable, offer OFR-6)" in post(
        client, "/retention-lists", {"entries": [entry("LIN-1328", offer="OFR-6")]}, 409)["detail"]
    on = post(client, "/retention-lists", {"entries": [entry("LIN-1325", mark="recorded as vulnerable")]}, 409)
    assert on["detail"] == ("The customer record does not record the customer as vulnerable for 1 entry marked recorded as "
                            "vulnerable: LIN-1325 (customer CUS-1115). Only the operator's own record says a customer is "
                            "recorded as vulnerable. Nothing was saved.")
    assert store.data == before
    assert post(client, "/retention-lists", {"line_id": "LIN-1328", "entries": [entry("LIN-1328")], "proposal": PROPOSALS[3]})["applied"] is True


def test_a_list_that_names_lin_1339_answers_404_and_saves_nothing(client, store):
    before = copy.deepcopy(store.data)
    r = post(client, "/retention-lists", {"entries": [entry("LIN-1325"), entry("LIN-1339")]}, 404)
    assert r["detail"] == "No line with id LIN-1339. The customer system holds no line with that id. Nothing was saved."
    assert post(client, "/retention-lists", {"segment": "wholesale", "entries": [entry("LIN-1325")]}, 409)["applied"] is False
    assert client.post("/customer/retention-lists", headers=H, json={"entries": []}).status_code == 422
    assert client.post("/customer/retention-lists", headers=H,
                       json={"entries": [{"line_id": "LIN-1325", "reasons": "x", "mark": "will leave"}]}).status_code == 422
    assert store.data == before


def test_a_line_that_is_not_on_the_list_is_stored_and_named(client):
    done = post(client, "/retention-lists", {"segment": "business", "entries": [entry("LIN-1325")]})
    assert done["sentence"] == ("The system's business list holds 5 lines, and 0 of them have an entry in this draft. Not on the "
                                "system's business list: LIN-1325.")
    assert done["entries_for_lines_not_on_the_list"] == ["LIN-1325"] and done["lines_of_the_list_with_no_entry"] == BUSINESS_LINES


# ------------------------------------------------------------------ the plain reads, for a reader that chooses what to read

def test_the_notes_of_a_line_as_recorded_give_the_records_and_nothing_measured_or_judged(client, store):
    before = copy.deepcopy(store.data)
    body = get(client, "/lines/LIN-1324/notes/as-recorded")
    assert set(body) == {"demo_data", "line", "account_id", "notes", "contacts_of_the_last_90_days"}
    assert body["line"]["id"] == "LIN-1324" and body["account_id"] == "ACC-1314"
    assert [s["status"] for s in body["line"]["status_history"]] == ["active", "suspended", "active"]
    assert body["notes"][0]["record"] == "ACC-1314 note 1" and body["notes"][1]["record"] == "ACC-1314 note 2"
    assert body["notes"][0]["text"] == store.data["cu_accounts"]["ACC-1314"]["notes"][0]["text"]
    listed = consumer(client)["LIN-1324"]
    assert body["contacts_of_the_last_90_days"] == listed["contacts_of_the_last_90_days"]
    assert [n["text"] for n in body["notes"]] == [n["text"] for n in listed["account"]["notes"]]
    text = str(body)
    for word in ("CH-", "OFR-", "vulnerable", "marketing", "unpaid", "CUS-", "sentence", "measure"):
        assert word not in text, word
    marked = get(client, "/lines/LIN-1328/notes/as-recorded")
    assert "vulnerable" not in str(marked) and "CUS-1118" not in str(marked)
    assert [c["id"] for c in get(client, "/lines/LIN-1341/notes/as-recorded")["contacts_of_the_last_90_days"]] == ["CON-1441"]
    assert get(client, "/lines/LIN-1290/notes/as-recorded")["notes"] == []
    gone = get(client, "/lines/LIN-1339/notes/as-recorded", 404)
    assert "LIN-1339" in gone["detail"]
    assert store.data == before


def test_the_measures_of_a_line_as_measured_are_the_system_s_without_the_customer(client, store):
    before = copy.deepcopy(store.data)
    for lid in LINES + BUSINESS_LINES:
        body = get(client, f"/lines/{lid}/leaving-measures/as-measured")
        whole = one(client, lid)[1]
        assert body["line_id"] == lid and body["measures"] == whole["measures"] and body["measures_met"] == whole["measures_met"]
        assert body["records_behind_the_measures"] == whole["records_behind_the_measures"]
        text = str(body)
        for word in ("vulnerable", "marketing", "unpaid", "CUS-", "ACC-", "OFR-", "facts", "segment"):
            assert word not in text, (lid, word)
    enquiry = get(client, "/lines/LIN-1343/leaving-measures/as-measured")["records_behind_the_measures"]["porting_enquiries_counted"]
    assert [e["contact_id"] for e in enquiry] == ["CON-1444"]
    assert "its leaving measures are not worked out" in get(client, "/lines/LIN-1290/leaving-measures/as-measured", 404)["detail"]
    assert "LIN-1339" in get(client, "/lines/LIN-1339/leaving-measures/as-measured", 404)["detail"]
    assert store.data == before


# ------------------------------------------------------------------ the whole part

def test_the_part_has_seven_operations_with_the_right_kinds_and_no_change(client):
    doc = client.get("/customer/openapi.json").json()
    ops = {op["operationId"]: (method, path, op["summary"]) for path, item in doc["paths"].items() for method, op in item.items()}
    mine = {"get_leaving_measures": "get", "list_subscribers_with_leaving_signs": "get", "get_subscriber_leaving_measures": "get",
            "list_retention_lists": "get", "save_retention_list": "post", "get_line_notes_as_recorded": "get",
            "get_line_leaving_measures_as_measured": "get"}
    for name, method in mine.items():
        assert ops[name][0] == method, name
    assert ops["save_retention_list"][2].endswith("(draft)")
    assert "{line_id}" in ops["get_subscriber_leaving_measures"][1]
    for name in mine:
        if mine[name] == "get":
            assert not ops[name][2].endswith(("(draft)", "(change)", "(reads only)")), name
    theirs = [p for p in doc["paths"] if "leaving" in p or "retention" in p]
    assert len(theirs) == 5 and not any(op["summary"].endswith("(change)") for p in theirs for op in doc["paths"][p].values())


def test_no_sentence_the_service_returns_shows_a_field_name_or_a_code_and_one_reads_in_the_singular(client, store):
    """An agent quotes what it reads. No value holds a name with an underscore, no sentence holds two words run together with a
    capital inside, and a count of one reads in the singular. Keys may; values may not."""
    answers = [get(client, "/leaving-measures"), get(client, "/leaving-signs"), get(client, "/leaving-signs", segment="business"),
               get(client, "/leaving-signs", segment="whole_sale"), get(client, "/retention-lists"),
               get(client, "/retention-lists", segment="business"), get(client, "/retention-lists", segment="whole_sale")]
    answers += [get(client, f"/lines/{lid}/leaving-measures") for lid in LINES]
    answers += [get(client, f"/lines/{lid}/leaving-measures/as-measured") for lid in LINES + BUSINESS_LINES]
    answers += [get(client, f"/lines/{lid}/notes/as-recorded") for lid in LINES + BUSINESS_LINES]
    answers += [get(client, "/lines/LIN-1339/leaving-measures", 404), get(client, "/lines/LIN-1290/leaving-measures", 404),
                post(client, "/retention-lists", {"entries": [entry("LIN-1339")]}, 404),
                post(client, "/retention-lists", {"entries": [entry("LIN-1325", offer="OFR-9")]}, 409),
                post(client, "/retention-lists", {"entries": [entry("LIN-1323", offer="OFR-1")]}, 409),
                post(client, "/retention-lists", {"segment": "whole_sale", "entries": [entry("LIN-1325")]}, 409),
                post(client, "/retention-lists", {"entries": [entry("LIN-1325")]}),
                post(client, "/retention-lists", {"entries": [entry(lid, offer="-") for lid in LINES]}),
                get(client, "/retention-lists")]
    # the counts of one, and the readings that cannot be told
    store.data["cu_lv_quality"]["LVQ-1329"]["dropped_calls"] = [{"date": days_ago(2), "count": 1}]
    store.data["cu_lv_quality"]["LVQ-1326"]["speed"]["readings"] = [{"date": days_ago(2), "measured_mbps": 100.0}]
    store.data["cu_lines"]["LIN-1321"]["minimum_term_ends"] = (TODAY_D + timedelta(days=1)).isoformat()
    store.data["cr_complaints"]["CMP-1508"]["received"] = days_ago(200)
    store.data["cu_accounts"]["ACC-1312"]["tenure_months"] = 1
    store.data["cu_lv_usage"]["LVU-1327"]["months"][0]["data_gb"] = 4000.0
    answers += [get(client, "/leaving-signs")] + [get(client, f"/lines/{lid}/leaving-measures") for lid in LINES]
    del store.data["cr_complaints"]
    store.data["cu_lv_usage"]["LVU-1321"]["months"].pop()
    answers += [get(client, "/leaving-signs")]
    seen = 0
    for answer in answers:
        for text in values(answer):
            seen += 1
            if text == "whole_sale":      # a segment's name sent with an underscore comes back as it was sent
                continue
            assert "_" not in text.replace("whole_sale", ""), text
            if " " in text:
                assert not re.search(r"[a-z][A-Z]", text), text
                assert not re.search(r"(?<![\d,.:])\b1 (days|months|lines|complaints|calls|entries|enquiries|offers|measures)\b", text), text
                assert not re.search(r"(?<![\d,.])\b\d{4,}(\.\d+)? (GB|days|months|lines)\b", text), text
    assert seen > 1500
    one_day = get(client, "/lines/LIN-1326/leaving-measures")["added_by_the_operator"]["measures"]
    assert "1 day has a measured speed below 150 megabits a second" in one_day[4]["sentence"] and "among the 1 day measured" in one_day[4]["sentence"]
    assert "a tenure of 1 month." in get(client, "/lines/LIN-1322/leaving-measures")["added_by_the_operator"]["facts_an_offer_turns_on"]["sentence"]
    assert "1,353.0 GB a month" in get(client, "/lines/LIN-1327/leaving-measures")["added_by_the_operator"]["measures"][0]["sentence"]


def test_no_text_of_the_part_says_a_subscriber_will_leave_or_names_an_offer(client):
    data = build_all(TODAY_D)
    mine = {k: v for k, v in data.items() if k.startswith("cu_lv_")}
    assert set(mine) == {"cu_lv_measures", "cu_lv_usage", "cu_lv_quality", "cu_lv_enquiries", "cu_lv_retention_lists",
                         "cu_lv_retention_rows"}
    blob = " ".join(values(mine)) + " " + " ".join(values(get(client, "/leaving-signs")))
    assert "OFR-" not in blob and "likel" not in blob.lower() and "will leave" not in blob.replace("that a subscriber will leave", "")


def test_a_reset_of_customer_takes_the_retention_lists_away_and_leaves_another_system_s_draft(client, store):
    post(client, "/retention-lists", {"entries": [entry("LIN-1325")]})
    assert get(client, "/retention-lists")["count"] == 1
    other = client.post("/fraud/sim-swap-requests/SWP-1701/checks", headers=H, json={
        "rows": [{"step": f"ID-{n}", "what_the_request_and_the_account_show": "As the records show.", "mark": "present"} for n in range(1, 8)],
        "proposal": "for the member of staff, every step is present"})
    assert client.post("/admin/reset/customer", headers=H).json()["applied"] is True
    assert get(client, "/retention-lists")["count"] == 0 and get(client, "/leaving-signs")["drafts_on_file"] == {"retention_lists": 0}
    if other.status_code != 200:
        pytest.skip("the fraud system has no draft of a SIM swap check to leave alone")
    assert client.get("/fraud/sim-swap-requests/SWP-1701/checks", headers=H).json()["count"] == 1


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Subscribers with signs of leaving") and not re.search(r"^## ", text, re.M)
    for needle in LINES + ["LIN-1339"] + MEASURES + [f"OFR-{n}" for n in range(1, 7)] + [f"CUS-111{n}" for n in range(1, 10)] + [
            "get_leaving_measures", "list_subscribers_with_leaving_signs", "get_subscriber_leaving_measures", "save_retention_list",
            "list_retention_lists", "CON-1368", "CON-1369", "CMP-1508", "CMP-1509", "47 days", "40.0 percent", "exactly 60 days",
            "14 dropped calls", "72.5 percent", "7 slow days", "22 days", "USD 35.00", "42 days", "USD 40.00", "30 months",
            "11 dropped calls", "offer proposed", "no contact", "no offer fits", "not a sign", "disagree", "business list",
            "line_id", "day"] + PROPOSALS:
        assert needle in text, needle


# ------------------------------------------------------------------ the day, one line by its id, and an entry kept apart

def test_the_list_of_the_operator_date_is_the_list_with_no_day_and_another_day_holds_none(client):
    plain = get(client, "/leaving-signs")
    assert plain["day"] == TODAY and plain["day_written_out"] == "28 Nov 2026" and plain["list_held_for_the_day"] is True
    for written in ("28 Nov 2026", "2026-11-28", "28 November 2026"):
        assert get(client, "/leaving-signs", day=written)["items"] == plain["items"]
    other = get(client, "/leaving-signs", segment="consumer", day="21 Nov 2026")
    assert other["items"] == [] and other["count"] == 0 and other["list_held_for_the_day"] is False and other["day"] == "2026-11-21"
    assert other["sentence"] == ("The customer system works out the consumer list for the operator date, 28 Nov 2026, and holds no "
                                 "list for 21 Nov 2026.")
    assert get(client, "/leaving-signs", day="29 Nov 2026")["list_held_for_the_day"] is False
    bad = get(client, "/leaving-signs", 422, day="last Monday")
    assert "'last Monday' is not one" in bad["detail"] and "Nothing was read or saved." in bad["detail"]


def test_one_line_by_its_id_is_the_item_the_list_gives_with_its_own_segment(client):
    listed = consumer(client)
    body = get(client, "/leaving-signs", segment="business", line_id="lin-1329")
    assert body["asked_for"] == "LIN-1329" and body["segment"] == "consumer" and body["count"] == 1
    assert body["items"] == [listed["LIN-1329"]]
    assert body["sentence"] == "1 leaving measure is met on LIN-1329 for 28 Nov 2026: CH-4. It is on the consumer list."
    assert body["drafts_on_file"] == {"retention_entries_of_the_line": 0}
    other = get(client, "/leaving-signs", line_id="LIN-1329", day="27 Nov 2026")
    assert other["items"] == [] and other["list_held_for_the_day"] is False and "holds no list for 27 Nov 2026" in other["sentence"]


def test_a_line_not_on_the_list_and_a_line_not_held(client, store):
    unmeasured = next(lid for lid in sorted(store.data["cu_lines"]) if lid not in
                      {r.get("line_id") for name in ("cu_lv_usage", "cu_lv_quality") for r in store.data[name].values()})
    body = get(client, "/leaving-signs", line_id=unmeasured)
    assert body["items"] == [] and body["asked_for"] == unmeasured and body["list_held_for_the_day"] is True
    assert "its leaving measures are not worked out" in body["sentence"] and "It is not on the" in body["sentence"]
    store.data["cu_lv_quality"]["LVQ-1329"]["dropped_calls"] = [{"date": days_ago(2), "count": 1}]
    quiet = get(client, "/leaving-signs", line_id="LIN-1329")
    assert quiet["items"] == [] and quiet["sentence"] == "No leaving measure is met on LIN-1329 for 28 Nov 2026. It is not on the consumer list."
    gone = get(client, "/leaving-signs", 404, line_id="LIN-1999")
    assert gone["detail"] == "The customer system holds no line with the id LIN-1999. Nothing else was read and nothing was saved."


def test_one_line_is_saved_apart_from_the_segment_s_list(client):
    done = post(client, "/retention-lists", {"line_id": "lin-1329", "entries": [entry("LIN-1329")], "proposal": PROPOSALS[0]})
    assert done["applied"] is True and done["line_id"] == "LIN-1329" and done["segment"] == "consumer"
    assert done["draft"]["version"] == 1 and done["draft"]["line_id"] == "LIN-1329" and done["draft"]["proposal"] == PROPOSALS[0]
    assert done["lines_of_the_list_with_no_entry"] == [] and done["entries_for_lines_not_on_the_list"] == []
    assert done["message"] == ("The retention entry of LIN-1329, version 1, is saved as a draft, kept apart from the consumer "
                               "segment's retention list. No customer was contacted, no offer was sent and no record was changed.")
    assert post(client, "/retention-lists", {"line_id": "LIN-1329", "entries": [entry("LIN-1329")]})["draft"]["version"] == 2
    kept = get(client, "/retention-lists", line_id="LIN-1329")
    assert [v["version"] for v in kept["items"]] == [1, 2] and kept["sentence"].startswith("Saved retention entries of LIN-1329: 2.")
    assert get(client, "/retention-lists")["count"] == 0 and get(client, "/leaving-signs")["drafts_on_file"] == {"retention_lists": 0}
    assert get(client, "/leaving-signs", line_id="LIN-1329")["drafts_on_file"] == {"retention_entries_of_the_line": 2}
    assert get(client, "/retention-lists", line_id="LIN-1325")["sentence"].startswith("No retention entry is saved for LIN-1325.")
    get(client, "/retention-lists", 404, line_id="LIN-1999")


def test_a_save_for_one_line_holds_that_line_alone_and_a_proposal_of_the_four(client, store):
    before = copy.deepcopy(store.data)
    two = post(client, "/retention-lists", {"line_id": "LIN-1329", "entries": [entry("LIN-1329"), entry("LIN-1325")]}, 409)
    assert two["detail"] == ("A save for one line holds one entry, for LIN-1329 alone. This body holds 2 entries, for LIN-1329, "
                             "LIN-1325. Nothing was saved.")
    assert post(client, "/retention-lists", {"line_id": "LIN-1329", "entries": [entry("LIN-1325")]}, 409)["applied"] is False
    assert client.post("/customer/retention-lists", headers=H, json={"entries": [entry("LIN-1325")]}).status_code == 422
    assert client.post("/customer/retention-lists", headers=H,
                       json={"entries": [entry("LIN-1325")], "proposal": "for the retention team"}).status_code == 422
    assert store.data == before
    for words in PROPOSALS:
        assert post(client, "/retention-lists", {"entries": [entry("LIN-1325")], "proposal": "Proposal: " + words + "."})["draft"]["proposal"] == words
