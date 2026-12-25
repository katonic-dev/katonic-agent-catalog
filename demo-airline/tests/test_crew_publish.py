"""The crew system, the two changes to a roster: a planned duty moved (change_planned_duty) and a roster published
(publish_roster), with the rules CRR-1 to CRR-4, and the arrival of a duty record. The right answers of
scenarios/crew.md proved against the service."""
import pytest

from airline_demo.seed_cr_roster import month_ahead, planned_times
from change_checks import BLANKS, SOME_DAYS, accepted, refused, set_day
from conftest import H

WHO = "Odette Harrow"
WHY = {"reason": "The rest before the duty is short.", "changed_by": WHO}


def duty_path(crew, day, month=None):
    return f"/crew/roster-months/{month or day[:7]}/planned-duties/{crew}/{day}"


def publication(month):
    return f"/crew/roster-months/{month}/publication"


def check(client, month):
    return client.get(f"/crew/roster-months/{month}/rule-check", headers=H).json()


def planned(client, crew, day):
    items = client.get(f"/crew/planned-duties?month={day[:7]}", headers=H).json()["items"]
    return next(x for x in items if (x["crew_id"], x["day"]) == (crew, day))


def save_check(client, month):
    body = {"rows": [{"item": "The crew", "what_the_records_show": "As read.", "mark": "within limits"}],
            "proposal": "for the crew planning manager, every crew member within limits"}
    r = client.post(f"/crew/roster-months/{month}/rule-checks", json=body, headers=H)
    assert r.status_code == 200, r.text
    return {"draft_version": r.json()["draft"]["version"], "published_by": WHO}


# ------------------------------------------------------------------ a planned duty moved
def test_a_rest_of_exactly_twelve_hours_is_allowed_and_a_minute_less_is_refused(client, store):
    path = duty_path("CRM-2102", "2026-12-09")
    refused(client, store, path, {"start": "06:59", **WHY}, "CRR-1", "11:59", "DL-2 of 12:00 by 0:01", "8 Dec 2026")
    answer = accepted(client, path, {"start": "07:00", **WHY})
    assert answer["planned_before"]["start"] == "2026-12-09T06:00"
    assert answer["planned_after"] == {"start": "2026-12-09T07:00", "end": "2026-12-09T15:00"}
    assert any("12:00, exactly the limit DL-2" in x for x in answer["against_the_limits"])
    again = answer["crew_member_measured_again"]
    assert again["standing"] == "at the limit" and again["facts"]["shortest_rest_minutes"] == 720
    read = check(client, "2026-12")["added_by_the_system"]
    assert read["standing_by_item"]["CRM-2102 Captain Maren Oakhurst"] == "at the limit"
    kept = planned(client, "CRM-2102", "2026-12-09")
    assert kept["start"] == "2026-12-09T07:00" and kept["flight_minutes"] == 360
    assert kept["changes"] == [{"by": WHO, "on": "2026-11-30", "reason": WHY["reason"],
                                "was": answer["planned_before"], "now": answer["planned_after"]}]


def test_the_same_change_twice_is_refused_and_a_second_one_is_added_to_the_first(client, store):
    path = duty_path("CRM-2102", "2026-12-09")
    accepted(client, path, {"start": "07:00", **WHY})
    refused(client, store, path, {"start": "07:00", **WHY}, "planned at those times already")
    accepted(client, path, {"start": "08:00", **WHY})
    assert [x["now"]["start"][11:] for x in planned(client, "CRM-2102", "2026-12-09")["changes"]] == ["07:00", "08:00"]


def test_a_duty_of_exactly_thirteen_hours_is_allowed_and_a_minute_more_is_refused(client, store):
    path = duty_path("CRM-2101", "2027-02-13")
    refused(client, store, path, {"end": "19:01", **WHY}, "CRR-1", "13:01", "DL-1 of 13:00 by 0:01")
    answer = accepted(client, path, {"end": "19:00", **WHY})
    assert answer["planned_before"]["end"] is None
    assert answer["crew_member_measured_again"]["standing"] == "at the limit"
    assert answer["crew_member_measured_again"]["facts"]["duties_without_end"] == 0


def test_what_cannot_be_told_is_refused(client, store):
    refused(client, store, duty_path("CRM-2101", "2027-02-13"), {"start": "07:00", **WHY}, "no end planned", "cannot be told")
    refused(client, store, duty_path("CRM-2101", "2027-02-16"), {"end": "16:00", **WHY},
            "the duty of 13 Feb 2027 has no end planned", "the rest before this duty cannot be told")


def test_the_rest_after_the_duty_is_measured_too(client, store):
    # CRM-2102 is planned on 8 Dec 2026 from 10:00 and on 9 Dec 2026 from 06:00
    path = duty_path("CRM-2102", "2026-12-08")
    refused(client, store, path, {"end": "18:01", **WHY}, "the rest after it, before the duty of 9 Dec 2026, is 11:59")
    accepted(client, path, {"end": "18:00", **WHY})


def test_a_duty_does_not_start_before_the_one_before_it_ends(client, store):
    duty = next(x for x in store.data["cr_planned_duties"] if (x["crew_id"], x["day"]) == ("CRM-2102", "2026-12-08"))
    duty["end"] = "2026-12-09T05:00"
    refused(client, store, duty_path("CRM-2102", "2026-12-09"), {"start": "04:00", **WHY}, "CRR-1",
            "the duty would start before the duty of 8 Dec 2026 ends")


def test_the_rest_across_the_turn_of_a_month_is_measured(client, store):
    # CRM-2101 is planned on 31 Dec 2026 on one roster and on 1 Jan 2027 on the next
    refused(client, store, duty_path("CRM-2101", "2026-12-31"), {"start": "08:00", "end": "18:01", **WHY},
            "before the duty of 1 Jan 2027, is 11:59")
    accepted(client, duty_path("CRM-2101", "2026-12-31"), {"start": "08:00", "end": "18:00", **WHY})


def test_a_duty_shorter_than_its_flight_time_is_refused(client, store):
    path = duty_path("CRM-2103", "2027-01-03")
    refused(client, store, path, {"start": "09:01", **WHY}, "CRR-1", "5:59", "planned flight time of 6:00")
    accepted(client, path, {"start": "09:00", **WHY})


def test_an_end_at_or_before_the_start_is_on_the_day_after(client, store):
    path = duty_path("CRM-2103", "2027-01-03")
    refused(client, store, path, {"end": "06:00", **WHY}, "the duty is 24:00")
    answer = accepted(client, path, {"start": "18:00", "end": "02:00", **WHY})
    assert answer["planned_after"] == {"start": "2027-01-03T18:00", "end": "2027-01-04T02:00"}
    assert planned_times("2026-12-31", "20:00", "20:00") == ("2026-12-31T20:00", "2027-01-01T20:00")


def test_a_duty_the_rosters_do_not_hold_is_404(client, store):
    body = {"end": "15:00", **WHY}
    refused(client, store, duty_path("CRM-2101", "2027-02-14"), body, "plans no duty", "14 Feb 2027", status=404)
    refused(client, store, duty_path("CRM-2199", "2026-12-09"), body, "CRM-2199", status=404)
    refused(client, store, duty_path("CRM-2101", "2027-06-01"), body, "June 2027", status=404)
    refused(client, store, duty_path("CRM-2101", "2027-01-01", month="2026-12"), body, "plans no duty", status=404)
    for odd in ("2027-02-30", "13", "2027-02-13T06:00", "9" * 400, "%C2%A0", "-"):
        refused(client, store, duty_path("CRM-2101", odd, month="2027-02"), body, status=404)
    for odd in ("2027-13", "2027", "%E0%A5%A8", "0" * 300):
        refused(client, store, duty_path("CRM-2101", "2027-02-13", month=odd), body, status=404)


def test_the_form_of_a_change(client, store):
    path = duty_path("CRM-2102", "2026-12-09")
    refused(client, store, path, dict(WHY), "a start, an end or both", status=422)
    for odd in ("7:00", "24:00", "07:60", "07:00Z", "07:00+01:00", "2026-12-09T07:00", "", 700, 10 ** 400, ["07:00"], True):
        refused(client, store, path, {"start": odd, **WHY}, "body.start", status=422)
    for blank in BLANKS:
        refused(client, store, path, {"start": "07:00", **WHY, "reason": blank}, "body.reason", status=422)
        refused(client, store, path, {"start": "07:00", **WHY, "changed_by": blank}, "body.changed_by", status=422)


# ------------------------------------------------------------------ a roster published
def test_a_roster_within_the_limits_is_published_once(client, store):
    body = save_check(client, "2027-01")
    others = [dict(store.data["cr_rosters"][m]) for m in ("2026-12", "2027-02")]
    answer = accepted(client, publication("2027-01"), body)
    assert answer["status"] == "published" and answer["publication"]["by"] == WHO
    assert answer["publication"]["on"] == "2026-11-30" and answer["publication"]["draft_version"] == 1
    refused(client, store, publication("2027-01"), {**body, "published_by": "Lorne Pettifer"}, "CRR-3", WHO, "30 Nov 2026")
    assert [store.data["cr_rosters"][m] for m in ("2026-12", "2027-02")] == others
    read = check(client, "2027-01")
    assert read["published"] is True and read["publication"]["by"] == WHO
    assert "published by Odette Harrow on 30 Nov 2026" in read["added_by_the_system"]["headline"]
    assert "not yet published" in check(client, "2026-12")["added_by_the_system"]["headline"]


def test_a_roster_with_a_rest_too_short_is_published_only_once_the_duty_is_moved(client, store):
    body = save_check(client, "2026-12")
    refused(client, store, publication("2026-12"), body, "CRR-3", "CRM-2102", "11:00", "over the limit of 12:00 by 1:00")
    accepted(client, duty_path("CRM-2102", "2026-12-09"), {"start": "07:00", **WHY})
    answer = accepted(client, publication("2026-12"), body)
    assert [k[:8] for k, v in answer["standing_by_item"].items() if v == "at the limit"] == ["CRM-2102", "CRM-2104"]
    refused(client, store, duty_path("CRM-2102", "2026-12-09"), {"start": "08:00", **WHY}, "CRR-2", WHO, "30 Nov 2026")


def test_a_roster_with_a_duty_without_an_end_is_published_only_once_it_has_one(client, store):
    body = save_check(client, "2027-02")
    refused(client, store, publication("2027-02"), body, "CRM-2101 cannot be told", "13 Feb 2027 has no end planned")
    accepted(client, duty_path("CRM-2101", "2027-02-13"), {"end": "19:00", **WHY})
    accepted(client, publication("2027-02"), body)


def test_the_live_duties_decide_and_not_the_saved_check(client, store):
    body = save_check(client, "2027-01")
    duty = next(x for x in store.data["cr_planned_duties"] if x["crew_id"] == "CRM-2101" and x["day"] == "2027-01-01")
    duty["end"] = "2027-01-01T19:01"
    refused(client, store, publication("2027-01"), body, "CRM-2101 is over a limit", "13:01")
    duty["end"] = "2027-01-01T19:00"
    accepted(client, publication("2027-01"), body)


def test_a_publication_needs_a_saved_check_and_a_roster(client, store):
    refused(client, store, publication("2027-01"), {"draft_version": 1, "published_by": WHO}, "none is saved")
    body = save_check(client, "2027-01")
    refused(client, store, publication("2027-01"), {**body, "draft_version": 2}, "version 2", "the one version saved is 1")
    refused(client, store, publication("2027-01"), {**body, "draft_version": 10 ** 30}, "has no saved roster rule check")
    refused(client, store, publication("2027-06"), body, "June 2027", status=404)
    for blank in BLANKS:
        refused(client, store, publication("2027-01"), {**body, "published_by": blank}, "body.published_by", status=422)
    accepted(client, publication("2027-01"), body)


def test_next_publishes_the_month_after_the_company_month(client):
    body = save_check(client, "next")
    accepted(client, duty_path("CRM-2102", "2026-12-09", month="next"), {"start": "07:00", **WHY})
    assert accepted(client, publication("next"), body)["id"] == "2026-12"


def test_a_qualification_that_runs_out_is_a_warning(client):
    answer = accepted(client, publication("2027-01"), save_check(client, "2027-01"))
    found = {(w["crew_id"], w["qualification"]): w for w in answer["qualification_warnings"]}
    assert list(found) == [("CRM-2101", "medical certificate"), ("CRM-2103", "recency"),
                           ("CRM-2104", "recurrent training"), ("CRM-2105", "medical certificate")]
    assert found["CRM-2101", "medical certificate"]["planned_duties"] == 11
    # valid up to and including 29 Jan 2027: only the duty of 30 Jan 2027 is after it
    assert (found["CRM-2103", "recency"]["planned_duties"], found["CRM-2103", "recency"]["first_duty"]) == (1, "2027-01-30")
    assert "no date of validity is recorded" in found["CRM-2105", "medical certificate"]["sentence"]
    assert check(client, "2027-01")["publication"]["qualification_warnings"] == [w["sentence"] for w in found.values()]
    doc = client.get("/crew/openapi.json").json()["paths"]["/crew-members/{crew_id}/qualification-expiry"]["get"]
    assert "a published one among them" in doc["description"]
    expiry = client.get("/crew/crew-members/CRM-2101/qualification-expiry", headers=H).json()
    assert "on the rosters after that day" in expiry["added_by_the_system"]["rows"][1]["sentence"]


def test_the_rules_are_listed(client):
    body = client.get("/crew/roster-rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ["CRR-1", "CRR-2", "CRR-3", "CRR-4"]
    assert all(r["title"] and r["text"] for r in body["items"])


# ------------------------------------------------------------------ any date
def the_cases_of_a_day(client, store, today):
    first, second, third = (month_ahead(today, k) for k in (1, 2, 3))
    bodies = {m: save_check(client, m) for m in (first, second, third)}
    refused(client, store, publication(first), bodies[first], "CRM-2102 is over a limit", "11:00")
    refused(client, store, duty_path("CRM-2102", f"{first}-09"), {"start": "06:59", **WHY}, "11:59")
    accepted(client, duty_path("CRM-2102", f"{first}-09"), {"start": "07:00", **WHY})
    accepted(client, publication(first), bodies[first])
    refused(client, store, duty_path("CRM-2102", f"{first}-09"), {"start": "08:00", **WHY}, "CRR-2")
    accepted(client, publication(second), bodies[second])
    refused(client, store, publication(second), bodies[second], "CRR-3", WHO)
    refused(client, store, publication(third), bodies[third], "CRM-2101 cannot be told")
    refused(client, store, duty_path("CRM-2101", f"{third}-13"), {"end": "19:01", **WHY}, "13:01")
    refused(client, store, duty_path("CRM-2101", f"{third}-14"), {"end": "19:00", **WHY}, "plans no duty", status=404)
    accepted(client, duty_path("CRM-2101", f"{third}-13"), {"end": "19:00", **WHY})
    accepted(client, publication(third), bodies[third])
    assert client.get("/crew/crew-members/CRM-2103", headers=H).status_code == 200


def arrivals_of_a_day(client, store, today, how_many=1):
    for _ in range(how_many):
        month = client.post("/admin/simulate/duty-record", headers=H).json()["item_id"]
        duty = store.data["cr_duties"][-1]
        assert duty["day"] < today.isoformat() and duty["day"][:7] == month
        read = client.get(f"/crew/duty-months/{month}/check", headers=H)
        assert read.status_code == 200, (today, read.text)
        row = next(r for r in read.json()["added_by_the_system"]["rows"] if r["source"] == duty["crew_id"])
        assert row["standing"] == "at the limit" and row["facts"]["longest_duty_minutes"] == 780, (today, row)


def test_the_cases_stand_on_every_date(client, store):
    for today in SOME_DAYS[::4] + [d for d in SOME_DAYS if d.isoformat() in ("2027-01-01", "2028-02-29", "2028-12-31")]:
        set_day(store, today)
        the_cases_of_a_day(client, store, today)
        arrivals_of_a_day(client, store, today)


# ------------------------------------------------------------------ the arrival of a duty record
def test_a_duty_record_that_arrives_is_exactly_on_the_limit(client, store):
    made = client.post("/admin/simulate/duty-record", headers=H).json()
    assert made["item_id"] == "2026-11" and "CRM-2104 First Officer Lisbet Varga" in made["message"]
    assert "29 Nov 2026 from 06:00 to 19:00" in made["message"]
    rows = client.get("/crew/duty-months/2026-11/check", headers=H).json()["added_by_the_system"]["rows"]
    assert [r["standing"] for r in rows] == ["over a limit", "within limits", "at the limit", "at the limit", "within limits"]
    assert "Longest duty 13:00 on 29 Nov 2026, exactly the limit of 13:00." in rows[3]["sentence"]
    duties = client.get("/crew/crew-members/CRM-2104", headers=H).json()["duties"]
    assert duties[-1]["day"] == "2026-11-29" and duties[-1]["end"] == "2026-11-29T19:00"


def test_duty_records_go_on_arriving_when_every_month_held_is_at_a_limit(client, store):
    from airline_demo.seed_crew import _new_duty_record
    seen = set()
    for n in range(150):
        _new_duty_record(store, n)
        duty = store.data["cr_duties"][-1]
        assert (duty["crew_id"], duty["day"]) not in seen
        seen.add((duty["crew_id"], duty["day"]))


@pytest.mark.parametrize("month", ["2026-12", "2027-01"])
def test_putting_the_system_back_takes_a_change_back(client, store, month):
    body = save_check(client, month)
    if month == "2026-12":
        accepted(client, duty_path("CRM-2102", "2026-12-09"), {"start": "07:00", **WHY})
    accepted(client, publication(month), body)
    client.post("/admin/reset/crew", headers=H)
    assert check(client, month)["published"] is False
    assert "changes" not in planned(client, "CRM-2102", month + "-0" + ("9" if month == "2026-12" else "2"))
