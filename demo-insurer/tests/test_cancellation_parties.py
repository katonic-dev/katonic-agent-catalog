"""Who a cancellation says must be told: the lenders and other interested parties of a policy.

Two schedules decide, and a party on either is named once: the schedule on the last day of cover, then the schedule on the
day the cancellation is made. A cancellation from the first day of the period has no day of cover, so in place of the last
day of cover it reads the schedule as issued, with the endorsements dated on that first day. A policy cancelled already
gives the list written on its cancellation.

The company as built has one policy that names a party, POL-2821, and no endorsement that changes a party, so each test
gives a policy the parties and the endorsements of its case. The insurer date is 26 Nov 2026."""
import copy
import re
from datetime import date, timedelta

from conftest import H, TODAY

LENDER, SECOND = "Otterbank Home Loans Ltd", "Second Charge Finance Ltd"
PID = "POL-2821"                              # home, in force, 28 Aug 2026 to 27 Aug 2027
START = "2026-08-28"
NOT_STARTED = ("2026-12-10", "2027-12-09")    # a period that starts after the insurer date
CANCEL = {"reason": "insured_request", "source": "insured", "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"}


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def post(client, path, body):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def day_before(iso):
    return (date.fromisoformat(iso) - timedelta(days=1)).isoformat()


def given(store, at_the_start, *endorsements, period=None, policy_id=PID):
    """One policy with the parties its schedule starts with, and endorsements that each give the whole list from a day."""
    policy = store.data["policies"][policy_id]
    policy["schedule"]["interested_parties"] = list(at_the_start)
    policy["endorsements"] = [e for e in policy["endorsements"] if "interested_parties" not in (e.get("changes") or {})]
    if period:
        policy["period_start"], policy["period_end"] = period
    for n, (effective, parties) in enumerate(endorsements, 1):
        policy["endorsements"].append({"endorsement_id": f"END-T{n}", "title": "Interested parties", "text": "",
                                       "effective": effective, "changes": {"interested_parties": list(parties)}})
    return policy


def named(client, effective, method="pro_rata", policy_id=PID):
    """The list for one cancellation. The policy system takes the first day without cover and servicing the last day of
    cover, the day before: the two must give one list, and so must a cancellation request read with that date (CHG-7309 is
    on POL-2821)."""
    figures = get(client, f"/policy/policies/{policy_id}/cancellation-figures?effective_date={effective}&refund_method={method}")
    sums = get(client, f"/servicing/policies/{policy_id}/premium-adjustment?effective_on={day_before(effective)}&cancellation=true")
    assert figures["interested_parties_to_notify"] == sums["interested_parties_to_notify"]
    if policy_id == PID:
        request = get(client, f"/servicing/change-requests/CHG-7309/measure?change_type=cancellation&effective_on={day_before(effective)}")
        assert request["premium_adjustment"]["interested_parties_to_notify"] == figures["interested_parties_to_notify"]
    return figures["interested_parties_to_notify"]


def undated(client):
    """The list of a cancellation request that names no date: CHG-7309 is on POL-2821."""
    answer = get(client, "/servicing/change-requests/CHG-7309/measure?change_type=cancellation")["premium_adjustment"]
    assert answer["kind"] == "not_worked_out"
    return answer["interested_parties_to_notify"]


def test_a_cancellation_dated_back_names_a_party_added_since(client, store):
    """A lender added by an endorsement of 1 Oct 2026 is on the schedule when a cancellation dated back to 1 Sep 2026 is
    made, so it is told, though the last day of cover did not name it. The cancellation overtakes that endorsement, so
    the schedule read afterwards names nobody: the list is on the cancellation."""
    given(store, [], ("2026-10-01", [LENDER]))
    assert named(client, "2026-09-01") == [LENDER]
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": "2026-09-01"})
    assert done["interested_parties_to_notify"] == [LENDER]
    assert done["message"] == (f"{PID} is cancelled with effect from 1 Sep 2026. Otterbank Home Loans Ltd is named on the "
                               "policy as an interested party and must be told of the cancellation.")
    assert store.data["policy_transactions"][done["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [LENDER]
    assert get(client, f"/policy/policies/{PID}")["schedule_as_it_stands"]["interested_parties"] == []
    again = get(client, f"/servicing/policies/{PID}/premium-adjustment?effective_on=2026-08-31&cancellation=true")
    assert (again["kind"], again["interested_parties_to_notify"]) == ("not_worked_out", [LENDER])


def test_a_cancellation_dated_back_names_the_parties_of_both_days(client, store):
    """The party of the last day of cover stays on the list when a later endorsement took it off, and comes first. A
    party on the schedule only between the two days is on neither, so it is not named."""
    given(store, [LENDER], ("2026-10-01", []))
    assert named(client, "2026-09-01") == [LENDER]
    given(store, [LENDER], ("2026-10-01", [SECOND]))                       # a change of lender
    assert named(client, "2026-09-01") == [LENDER, SECOND]
    given(store, [LENDER], ("2026-10-01", [SECOND, LENDER]))               # the order of the two days, each party once
    assert named(client, "2026-09-01") == [LENDER, SECOND]
    given(store, [], ("2026-10-01", [LENDER]), ("2026-11-01", []))
    assert named(client, "2026-09-01") == []
    given(store, [LENDER])                                                  # no endorsement: the schedule of both days
    assert named(client, "2026-09-01") == named(client, TODAY) == [LENDER]


def test_an_endorsement_dated_on_the_day_the_cancellation_is_made_counts(client, store):
    """The schedule on the day a cancellation is made holds an endorsement of that day, so a party it adds is told, and a
    party it removes is told as well: the last day of cover named it."""
    given(store, [LENDER], (TODAY, [LENDER, SECOND]))
    assert named(client, TODAY) == [LENDER, SECOND]
    given(store, [LENDER], (TODAY, []))
    assert named(client, TODAY) == [LENDER]
    given(store, [LENDER], (day_before(TODAY), []))                         # off the schedule on both days
    assert named(client, TODAY) == []


def test_a_cancellation_dated_ahead_reads_the_same_two_days(client, store):
    """A cancellation made on 26 Nov 2026 with effect from 1 Dec 2026. A party on the schedule on the day it is made is
    told, also one an endorsement removes before cover ends. An endorsement dated after both days adds nobody."""
    given(store, [LENDER], ("2026-11-28", [LENDER, SECOND]))
    assert named(client, "2026-12-01") == [LENDER, SECOND]
    given(store, [LENDER], ("2026-11-28", []))
    assert named(client, "2026-12-01") == [LENDER]
    given(store, [LENDER], ("2026-12-05", [LENDER, SECOND]))                # still to take effect, and overtaken
    assert named(client, "2026-12-01") == [LENDER]
    given(store, [LENDER], ("2026-12-05", [SECOND]))                        # dated on the cancellation date itself
    assert named(client, "2026-12-05") == [LENDER]


def test_a_cancellation_from_the_first_day_reads_the_schedule_as_issued(client, store):
    """A cancellation from the first day of the period has no day of cover. In place of the last day of cover it reads the
    schedule as issued, with the endorsements dated on that first day, whatever a later endorsement did. The refund method
    does not decide it, and the day after the first gives the same schedule as its last day of cover."""
    given(store, [], (START, [LENDER]), ("2026-10-01", []))                 # named as issued, taken off since
    assert named(client, START, "flat") == [LENDER]
    assert named(client, START, "pro_rata") == [LENDER]
    assert named(client, "2026-08-29") == [LENDER]                          # the last day of cover is the first day
    given(store, [LENDER], (START, []))                                     # not named as issued
    assert named(client, START, "flat") == []
    given(store, [], (START, [LENDER]))
    assert named(client, START, "flat") == [LENDER]
    given(store, [], ("2026-09-27", [LENDER]))                              # named since: on the schedule on the day made
    assert named(client, START, "flat") == [LENDER]


def test_a_first_day_cancellation_made_and_built_names_the_party_as_issued(client, store):
    """The cancellation itself, from the first day, writes the party the policy named as issued. A policy built as
    cancelled from its first day gets the same list on its transaction."""
    from insurer.seed_policy import build_policy_transactions
    given(store, [], (START, [LENDER]), ("2026-10-01", []))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": START, "refund_method": "flat"})
    assert done["interested_parties_to_notify"] == [LENDER]
    assert store.data["policy_transactions"][done["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [LENDER]
    policies = copy.deepcopy(store.data["policies"])
    built = policies["POL-2013"]                                            # built as cancelled, with no party
    built.update(cancelled_on=built["period_start"])
    built["schedule"]["interested_parties"] = []
    built["endorsements"].append({"endorsement_id": "END-T1", "title": "Interested parties", "text": "",
                                  "effective": built["period_start"], "changes": {"interested_parties": [LENDER]}})
    again = build_policy_transactions(date.fromisoformat(TODAY), policies)
    written = next(t for t in again.values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")
    assert written["interested_parties_to_notify"] == [LENDER]


def test_after_a_first_day_cancellation_the_schedule_can_show_a_party_the_list_does_not_name(client, store):
    """A cancellation from the first day reads the endorsements dated on that day and then overtakes them. Where such an
    endorsement changed the lender, the list names the new lender and the cancelled policy shows the one it started with."""
    given(store, [LENDER], (START, [SECOND]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": START, "refund_method": "flat"})
    assert done["interested_parties_to_notify"] == [SECOND]
    assert store.data["policy_transactions"][done["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [SECOND]
    assert get(client, f"/policy/policies/{PID}")["schedule_as_it_stands"]["interested_parties"] == [LENDER]


def test_a_cancellation_that_names_nobody_writes_no_list(client, store):
    """Where a first-day endorsement took the lender off, a cancellation from the first day names nobody: its transaction
    carries no list, though the cancelled policy shows the lender it started with."""
    given(store, [LENDER], (START, []))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": START, "refund_method": "flat"})
    assert done["interested_parties_to_notify"] == []
    assert done["message"] == f"{PID} is cancelled with effect from 28 Aug 2026."
    assert "interested_parties_to_notify" not in store.data["policy_transactions"][done["transaction"]["transaction_id"]]
    assert get(client, f"/policy/policies/{PID}")["schedule_as_it_stands"]["interested_parties"] == [LENDER]


def test_a_policy_that_has_not_started_is_read_as_issued(client, store):
    """A policy whose period starts on 10 Dec 2026 has not started on the insurer date. The schedule on the day the
    cancellation is made is then the schedule as issued, so a party a first-day endorsement removed is not brought back."""
    first = NOT_STARTED[0]
    given(store, [], (first, [LENDER]), period=NOT_STARTED)
    assert named(client, first, "flat") == [LENDER]
    assert undated(client) == [LENDER]
    given(store, [LENDER], (first, []), period=NOT_STARTED)
    assert named(client, first, "flat") == []
    assert named(client, "2026-12-20") == []
    assert undated(client) == []
    given(store, [], (first, [LENDER]), ("2026-12-15", []), period=NOT_STARTED)
    assert named(client, "2026-12-20") == [LENDER]                          # named as issued, off by the last day of cover


def test_a_request_with_no_date_reads_the_schedule_on_the_insurer_date(client, store):
    """A cancellation request that names no date has no last day of cover, so only the schedule on the insurer date is
    read. An endorsement still to take effect adds nobody."""
    given(store, [LENDER], ("2026-10-01", [LENDER, SECOND]))
    assert undated(client) == [LENDER, SECOND]
    given(store, [LENDER], ("2026-12-05", [LENDER, SECOND]))
    assert undated(client) == [LENDER]
    given(store, [LENDER], ("2026-10-01", []))
    assert undated(client) == []


def test_a_policy_cancelled_already_gives_the_list_of_its_cancellation(client, store):
    """Servicing reads the list from the cancellation transaction and does not work it out again: who was named depends on
    the day the cancellation was made. The schedule of the cancelled policy shows fewer parties, and a later change of the
    record does not change the list. After a reinstatement the list is worked out afresh, and a second cancellation gives
    its own list."""
    policy = given(store, [LENDER], (TODAY, [LENDER, SECOND]))
    first = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": TODAY})
    assert first["interested_parties_to_notify"] == [LENDER, SECOND]
    assert first["message"] == (f"{PID} is cancelled with effect from 26 Nov 2026. Otterbank Home Loans Ltd and Second Charge "
                                "Finance Ltd are named on the policy as interested parties and must be told of the cancellation.")
    assert get(client, f"/policy/policies/{PID}")["schedule_as_it_stands"]["interested_parties"] == [LENDER]
    for on in ("2026-10-01", "2026-11-25", "2026-12-15"):
        again = get(client, f"/servicing/policies/{PID}/premium-adjustment?effective_on={on}&cancellation=true")
        assert (again["kind"], again["interested_parties_to_notify"]) == ("not_worked_out", [LENDER, SECOND])
    assert undated(client) == [LENDER, SECOND]
    policy["endorsements"][-1]["changes"] = {"interested_parties": []}      # the record changes; the list written does not
    assert undated(client) == [LENDER, SECOND]
    post(client, f"/policy/policies/{PID}/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    policy["endorsements"][-1]["changes"] = {"interested_parties": [SECOND]}
    assert named(client, "2026-11-28") == [SECOND]                          # in force again: worked out, not read
    second = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": "2026-11-28"})
    assert second["interested_parties_to_notify"] == [SECOND]
    assert undated(client) == [SECOND]
    transactions = store.data["policy_transactions"]
    assert transactions[first["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [LENDER, SECOND]
    assert transactions[second["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [SECOND]


def test_the_list_of_a_cancellation_made_is_read_from_its_latest_transaction():
    """The latest cancellation is the one with the highest number in its id, also past four digits. A cancellation with
    no list, or with a list held as null, and a policy with no cancellation, name nobody. The list given is a copy of the
    one written."""
    from insurer.seed_policy import parties_of_the_cancellation_made
    policy = {"policy_id": "POL-1"}
    written = [LENDER]
    transactions = {
        "PTX-9999": {"transaction_id": "PTX-9999", "policy_id": "POL-1", "type": "cancellation", "interested_parties_to_notify": written},
        "PTX-10000": {"transaction_id": "PTX-10000", "policy_id": "POL-1", "type": "cancellation", "interested_parties_to_notify": [SECOND]},
        "PTX-10001": {"transaction_id": "PTX-10001", "policy_id": "POL-1", "type": "reinstatement"},
        "PTX-10002": {"transaction_id": "PTX-10002", "policy_id": "POL-2", "type": "cancellation", "interested_parties_to_notify": ["Another"]},
        "PTX-10003": {"transaction_id": "PTX-10003", "policy_id": "POL-3", "type": "cancellation"},
        "PTX-10004": {"transaction_id": "PTX-10004", "policy_id": "POL-5", "type": "cancellation", "interested_parties_to_notify": None},
    }
    assert parties_of_the_cancellation_made(transactions, policy) == [SECOND]
    assert parties_of_the_cancellation_made(transactions, {"policy_id": "POL-3"}) == []
    assert parties_of_the_cancellation_made(transactions, {"policy_id": "POL-4"}) == []
    assert parties_of_the_cancellation_made(transactions, {"policy_id": "POL-5"}) == []
    del transactions["PTX-10000"]
    given_back = parties_of_the_cancellation_made(transactions, policy)
    given_back.append("changed by the reader")
    assert written == [LENDER]


def test_billing_names_a_party_added_after_the_date_in_the_notice(client, store):
    """A cancellation for non-payment takes effect on the date in the notice and is made days later: DLQ-9304 cancels
    POL-2006 with effect from 20 Nov 2026, on 26 Nov 2026. A lender an endorsement of 23 Nov 2026 added is told."""
    given(store, [], ("2026-11-23", ["Saltcombe Building Society"]), policy_id="POL-2006")
    done = post(client, "/billing/delinquencies/DLQ-9304/cancel-policy", {"requested_by": "Ines Calloway"})
    assert done["interested_parties_to_notify"] == ["Saltcombe Building Society"]
    assert done["message"] == ("POL-2006 is cancelled for non-payment with effect from 20 Nov 2026. Saltcombe Building Society "
                               "is named on the policy as an interested party and must be told of the cancellation.")
    written = store.data["policy_transactions"][done["policy_transaction_id"]]
    assert (written["effective_date"], written["created_on"]) == ("2026-11-20", TODAY)
    assert written["interested_parties_to_notify"] == ["Saltcombe Building Society"]


def test_a_policy_built_as_cancelled_is_read_on_the_day_its_cancellation_was_written(store):
    """The build writes a cancellation on the day it takes effect: POL-2013, 17 Oct 2026. An endorsement dated after that
    day names nobody on the list, though it is before the insurer date; one dated on that day does."""
    from insurer.seed_policy import build_policy_transactions

    def written(effective):
        policies = copy.deepcopy(store.data["policies"])
        policies["POL-2013"]["schedule"]["interested_parties"] = [LENDER]
        policies["POL-2013"]["endorsements"].append({"endorsement_id": "END-T1", "title": "Interested parties", "text": "",
                                                     "effective": effective, "changes": {"interested_parties": [SECOND]}})
        again = build_policy_transactions(date.fromisoformat(TODAY), policies)
        tx = next(t for t in again.values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")
        assert (tx["effective_date"], tx["created_on"]) == ("2026-10-17", "2026-10-17")
        return tx["interested_parties_to_notify"]

    assert written("2026-11-01") == [LENDER]
    assert written("2026-10-18") == [LENDER]
    assert written("2026-10-17") == [LENDER, SECOND]
    assert written("2026-10-16") == [SECOND]


def test_the_company_as_built_names_the_parties_of_its_schedules(client, store):
    """No endorsement of the company as built changes a party, so every cancellation names the parties of the policy's
    schedule, whatever its date, and no built transaction carries a list: POL-2013, the one policy built as cancelled,
    names no party."""
    from insurer.seed_policy import interested_parties
    policies = store.data["policies"]
    assert not [e for p in policies.values() for e in p["endorsements"] if "interested_parties" in (e.get("changes") or {})]
    for policy in policies.values():
        on_the_schedule = policy["schedule"].get("interested_parties", [])
        for effective in (policy["period_start"], "2026-09-01", TODAY, policy["period_end"]):
            assert interested_parties(policy, effective, TODAY) == on_the_schedule, (policy["policy_id"], effective)
    assert [t["transaction_id"] for t in store.data["policy_transactions"].values() if "interested_parties_to_notify" in t] == []
    assert named(client, TODAY) == [LENDER] and undated(client) == [LENDER]


def test_a_date_far_outside_the_period_is_answered_with_the_list(client, store):
    """Servicing answers any date, worked out or not, and gives the list on every answer. A day before the period reads the
    schedule as issued; a day after it reads the schedule at the end of the period. The earliest and the latest dates
    there are give an answer, not a failure."""
    given(store, [LENDER], ("2027-02-01", [SECOND]))
    for on, parties in (("9999-12-31", [SECOND, LENDER]), ("2030-01-01", [SECOND, LENDER]), ("0001-01-01", [LENDER]),
                        ("2026-08-27", [LENDER])):
        answer = get(client, f"/servicing/policies/{PID}/premium-adjustment?effective_on={on}&cancellation=true")
        assert (answer["kind"], answer["interested_parties_to_notify"]) == ("not_worked_out", parties), on
        assert "is outside the policy period" in answer["note"], on
    for effective in ("0001-01-01", "9999-12-31"):                          # the policy system refuses a date outside the period
        refused = client.get(f"/policy/policies/{PID}/cancellation-figures?effective_date={effective}", headers=H)
        assert refused.status_code == 409, (effective, refused.status_code)


def test_a_party_is_named_once_and_by_its_exact_name(store):
    """One party on both days, or written twice on one schedule, is named once. Two spellings are two names: nothing in
    the record says they are one party, and guessing so could leave a party untold. A schedule with no list names nobody."""
    from insurer.seed_policy import interested_parties, parties_to_tell
    other = "Otterbank Home Loans Limited"
    policy = given(store, [LENDER, LENDER], ("2026-10-01", [other, LENDER]))
    assert interested_parties(policy, "2026-09-01", TODAY) == [LENDER, other]
    policy = given(store, [LENDER])
    policy["schedule"]["interested_parties"] = None
    assert parties_to_tell(policy, "2026-09-01", TODAY) == []
    del policy["schedule"]["interested_parties"]
    assert parties_to_tell(policy, "2026-09-01", TODAY) == [] and parties_to_tell(policy, None, TODAY) == []
    held = given(store, [LENDER], ("2026-10-01", [SECOND]))
    before = copy.deepcopy(held)
    assert interested_parties(held, "2026-09-01", TODAY) == [LENDER, SECOND]
    assert held == before                                                   # reading the list changes nothing on the policy


def test_every_description_gives_both_days(client):
    """Each operation that carries the list says which two days decide it: the last day of cover, and the day the
    cancellation is made or, for an answer that asks ahead, the insurer date. None keeps the rule of one day."""
    operations = {"policy": ["get_policy_transaction", "calculate_cancellation_figures", "cancel_policy"],
                  "billing": ["cancel_policy_for_non_payment"],
                  "servicing": ["get_change_request", "calculate_premium_adjustment", "measure_change_as_read"]}
    day_made = re.compile(r"day (the|this) cancellation (is|was) made|insurer date")
    for system, names in operations.items():
        paths = get(client, f"/{system}/openapi.json")["paths"]
        described = {op["operationId"]: " ".join(op["description"].split()) for methods in paths.values() for op in methods.values()
                     if isinstance(op, dict) and "operationId" in op}
        for name in names:
            text = described[name]
            assert "interested_parties_to_notify" in text and "last day of cover" in text and day_made.search(text), name
            assert "changes nobody on the list; a cancellation from the first day" not in text
            assert "schedule at the start of the period" not in text, name
            # its text also names the insurer date for the billing account, so hold it to the phrase of the rule
            if name == "calculate_premium_adjustment":
                assert "then any other party it names on the insurer date, the day the cancellation would be made" in text
            # their texts also count the days before the insurer date
            if name in ("get_change_request", "measure_change_as_read"):
                assert "names on the last day of cover or on the insurer date" in text and "only the insurer date is read" in text, name
            # no text promises a party the rule does not name, or says when the list is empty without the first-day rule
            assert "still names that party." not in text and "is named too." not in text and "on either day" not in text, name


def test_a_stored_cancellation_request_gives_the_list_and_reads_the_insurer_date(client, store):
    """CHG-7306 asks to cancel POL-2802 on 6 Dec 2026 and was received on 25 Nov 2026. The request read as it is stored
    gives the list too, and the day the cancellation is made is the insurer date, 26 Nov 2026, not the day the request was
    received. A request that names no date reads the insurer date as well: CHG-7309 was received on 25 Nov 2026."""
    given(store, [LENDER], (TODAY, [SECOND]), ("2026-12-01", [LENDER]), policy_id="POL-2802")
    request = get(client, "/servicing/change-requests/CHG-7306")
    assert (request["received"], request["effective_date"]) == ("2026-11-25", "2026-12-06")
    assert request["premium_adjustment"]["interested_parties_to_notify"] == [LENDER, SECOND]
    read = get(client, "/servicing/change-requests/CHG-7306/measure?change_type=cancellation&effective_on=2026-12-06")
    assert read["premium_adjustment"]["interested_parties_to_notify"] == [LENDER, SECOND]
    given(store, [LENDER], (TODAY, [LENDER, SECOND]))
    assert store.data["sv_change_requests"]["CHG-7309"]["received"] == "2026-11-25"
    assert undated(client) == [LENDER, SECOND]


def test_an_answer_with_no_return_premium_gives_the_list_of_both_days(client, store):
    """Servicing gives the list of the two days also when it works out no return premium: a lapsed policy (POL-2003, to
    5 Nov 2026), a policy with an open claim (POL-2005), and a cancellation asked for the last day of the period."""
    def answer(policy_id, on):
        return get(client, f"/servicing/policies/{policy_id}/premium-adjustment?effective_on={on}&cancellation=true")

    given(store, [LENDER], ("2026-10-01", [SECOND]), policy_id="POL-2003")
    lapsed = answer("POL-2003", "2026-09-15")
    assert "is lapsed, not in force" in lapsed["note"] and lapsed["interested_parties_to_notify"] == [LENDER, SECOND]
    given(store, [LENDER], (TODAY, [SECOND]), policy_id="POL-2005")
    claim = answer("POL-2005", "2026-11-20")
    assert "has an open claim" in claim["note"] and claim["interested_parties_to_notify"] == [LENDER, SECOND]
    given(store, [LENDER], ("2027-02-01", [SECOND]))
    expiry = answer(PID, "2027-08-27")
    assert expiry["kind"] == "no_change" and expiry["interested_parties_to_notify"] == [SECOND, LENDER]


def test_a_flat_cancellation_made_names_a_party_added_since(client, store):
    """The refund method does not decide the list of a cancellation made either: a flat cancellation from the first day
    names the party of the schedule as issued, then the party on the schedule on the day it is made."""
    given(store, [], (START, [LENDER]), ("2026-10-01", [SECOND]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": START, "refund_method": "flat"})
    assert done["interested_parties_to_notify"] == [LENDER, SECOND]
    assert done["transaction"]["interested_parties_to_notify"] == [LENDER, SECOND]


def test_a_dated_request_on_a_policy_cancelled_already_gives_the_list_of_its_cancellation(client, store):
    """A cancellation request read with a date, on a policy cancelled already, gives the list on the transaction and not
    one worked out for the date asked."""
    given(store, [LENDER], ("2026-10-01", [SECOND]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": TODAY})
    assert done["interested_parties_to_notify"] == [SECOND]
    request = get(client, "/servicing/change-requests/CHG-7309/measure?change_type=cancellation&effective_on=2026-09-15")
    assert request["premium_adjustment"]["interested_parties_to_notify"] == [SECOND]


def test_a_cancellation_built_with_a_date_ahead_is_read_on_the_insurer_date(store):
    """The build writes no transaction later than the insurer date. A policy built as cancelled from 5 Dec 2026 has its
    cancellation written on 26 Nov 2026, so an endorsement dated 5 Dec 2026 names nobody."""
    from insurer.seed_policy import build_policy_transactions
    policies = copy.deepcopy(store.data["policies"])
    built = policies["POL-2013"]
    built["cancelled_on"] = "2026-12-05"
    built["schedule"]["interested_parties"] = [LENDER]
    built["endorsements"].append({"endorsement_id": "END-T1", "title": "Interested parties", "text": "",
                                  "effective": "2026-12-05", "changes": {"interested_parties": [SECOND]}})
    again = build_policy_transactions(date.fromisoformat(TODAY), policies)
    tx = next(t for t in again.values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")
    assert (tx["effective_date"], tx["created_on"]) == ("2026-12-05", TODAY)
    assert tx["interested_parties_to_notify"] == [LENDER]


def test_two_names_that_differ_only_in_capitals_are_two_names(store):
    """A party is named by its exact name: the same name in capitals is another name, and both are told."""
    from insurer.seed_policy import interested_parties
    policy = given(store, [LENDER], ("2026-10-01", [LENDER.upper()]))
    assert interested_parties(policy, "2026-09-01", TODAY) == [LENDER, LENDER.upper()]


def test_a_cancellation_made_with_a_date_ahead_reads_the_insurer_date(client, store):
    """The cancellation itself, made on 26 Nov 2026 with effect from 1 Dec 2026: the lender on the schedule on the day it
    is made is told, though an endorsement of 28 Nov 2026 takes it off before cover ends. The party an endorsement of
    1 Dec 2026 would add is not: it is on neither schedule."""
    given(store, [LENDER], ("2026-11-28", [SECOND]), ("2026-12-01", [SECOND, "Third Charge Finance Ltd"]))
    assert named(client, "2026-12-01") == [SECOND, LENDER]
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": "2026-12-01"})
    assert done["interested_parties_to_notify"] == [SECOND, LENDER]
    assert done["transaction"]["interested_parties_to_notify"] == [SECOND, LENDER]


def test_the_transaction_read_from_the_policy_system_gives_the_list(client, store):
    """get_policy_transaction is the record of who was to be told: it gives the list written on the cancellation, also
    where the schedule of the cancelled policy lacks a party of it. The transaction of a cancellation that named nobody
    has no such key."""
    given(store, [LENDER], (TODAY, [LENDER, SECOND]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": TODAY})
    read = get(client, f"/policy/transactions/{done['transaction']['transaction_id']}")
    assert read["interested_parties_to_notify"] == [LENDER, SECOND]
    given(store, [], policy_id="POL-2001")
    plain = post(client, "/policy/policies/POL-2001/cancel", {**CANCEL, "effective_date": TODAY})
    assert "interested_parties_to_notify" not in get(client, f"/policy/transactions/{plain['transaction']['transaction_id']}")


def test_a_cancellation_that_named_nobody_is_not_worked_out_again(client, store):
    """A cancellation made on 26 Nov 2026 from that day named nobody: the lender was to be added on 1 Dec 2026. Servicing
    gives the empty list of that cancellation, whatever date is asked, and does not work one out."""
    given(store, [], ("2026-12-01", [LENDER]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": TODAY})
    assert done["interested_parties_to_notify"] == []
    for on in ("2026-11-25", "2026-12-15"):
        again = get(client, f"/servicing/policies/{PID}/premium-adjustment?effective_on={on}&cancellation=true")
        assert (again["kind"], again["interested_parties_to_notify"]) == ("not_worked_out", []), on
    assert undated(client) == []


def test_the_parties_of_one_schedule_keep_its_order_and_three_are_named_in_one_sentence(client, store):
    """The parties of one schedule keep its order, and the sentence names three as "A, B and C"."""
    third = "Alder Court Management Ltd"
    given(store, [SECOND, LENDER], (TODAY, [third]))
    done = post(client, f"/policy/policies/{PID}/cancel", {**CANCEL, "effective_date": TODAY})
    assert done["interested_parties_to_notify"] == [SECOND, LENDER, third]
    assert done["message"] == (f"{PID} is cancelled with effect from 26 Nov 2026. {SECOND}, {LENDER} and {third} are named on "
                               "the policy as interested parties and must be told of the cancellation.")
