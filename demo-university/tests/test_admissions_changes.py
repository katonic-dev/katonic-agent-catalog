"""The changes of the admissions system, held to the Decisions part of its scenario page: the award of transfer credit and
the decision on a conditional offer, with the arrival of results."""
import copy
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from uni_demo.app import create_app
from uni_demo.seed import build_all
from uni_demo.seed_common import long_date

BLANKS = ["", "   ", "\t\n", "\u00a0", "\u200b \ufeff", "\u3164", "\u2800 \u115f\u1160", "\uffa0", "\u0301 \ufe0f"]
# Every kind of day: a month end, 1 January, weekends, public holidays, 29 February, the first days of April.
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-03-09", "2027-04-01", "2027-04-04",
         "2027-06-22", "2027-10-12", "2027-11-30", "2028-01-20", "2028-02-29", "2028-03-01", "2028-04-02", "2028-12-31"]
ARRIVAL = "/admin/simulate/offer-results-received"
ALL_SIX = ["CVC 101", "CVC 102", "CVC 103", "CVC 104", "CVC 105", "CVC 106"]
AWARD, OFFER = "No credit was awarded.", "Nothing was changed."


class Admissions:
    """The two changes, each with what a correct call holds, so that a test says only what differs."""

    def __init__(self, client, store):
        self.c, self.st = client, store

    def review(self, ident):
        r = self.c.get(f"/admissions/{self.base(ident)}/{ident}/review", headers=H)
        assert r.status_code == 200, r.text
        return r.json()

    @staticmethod
    def base(ident):
        return "offers" if ident.startswith("OFC") else "transfer-credit/requests"

    def draft(self, ident, wrong=(), drop=()):
        """Save the draft an agent would: one row for each measure, its mark the standing, except the marks in wrong."""
        rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
                 "mark": dict(wrong).get(m["item"], m["standing"])}
                for m in self.review(ident)["added_by_the_university"]["measures"] if m["item"] not in drop]
        kind, proposal = (("checks", "for the admissions officer, a result to confirm") if ident.startswith("OFC")
                          else ("evaluations", "for the registrar, credit over the limit"))
        r = self.c.post(f"/admissions/{self.base(ident)}/{ident}/{kind}", headers=H, json={"rows": rows, "proposal": proposal})
        assert r.status_code == 200, r.text
        return r.json()["draft"]["version"]

    def award(self, ident, *courses, **body):
        return self.c.post(f"/admissions/transfer-credit/requests/{ident}/award", headers=H,
                           json={"courses": list(courses), "draft_version": 1, "awarded_by": "STF-418", **body})

    def decide(self, ident, decision, **body):
        return self.c.post(f"/admissions/offers/{ident}/decision", headers=H,
                           json={"decision": decision, "draft_version": 1, "decided_by": "STF-402",
                                 "reason": "A condition is not met." if decision == "withdraw" else "", **body})

    def arrive(self):
        r = self.c.post(ARRIVAL, headers=H)
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture()
def adm(app):
    with TestClient(app) as client:
        yield Admissions(client, app.state.ctx.store)


def refused(adm, call, status, *words, ending=None):
    """Make the call, and check that it is refused with these words and that no record is any different."""
    before, counters = copy.deepcopy(adm.st.data), dict(adm.st.counters)
    r = call()
    assert r.status_code == status, r.text
    body = r.json()
    assert body["applied"] is False
    assert body["detail"].endswith(ending or (AWARD, OFFER)), body
    for w in words:
        assert w in body["detail"], (w, body["detail"])
    assert adm.st.data == before and adm.st.counters == counters


def done(r):
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


# ------------------------------------------------------------------ 10 the award of transfer credit
def test_tcr_6201_is_awarded_60_credits_once_and_the_read_shows_it(adm):
    adm.draft("TCR-6201")
    body = done(adm.award("tcr-6201 ", "bwc  130", " BWC 110", "BWC 120"))
    assert body["credits_awarded"] == 60
    assert body["message"] == ("60 credits are awarded on TCR-6201 by STF-418 Dr Callum Ansty on 30 Nov 2026: BWC 110 for "
                               "MOD-301, BWC 120 for MOD-311 and BWC 130 for MOD-302.")
    held = adm.review("TCR-6201")
    assert held["status"] == "credit awarded" and held["award"]["by"] == "STF-418" and held["award"]["on"] == TODAY
    assert sum(c["credits"] for c in held["award"]["courses"]) == held["award"]["credits_awarded"] == 60
    assert held["added_by_the_university"]["standing_by_item"]["TCE-5"] == "within the limit"
    for again in (["BWC 110"], ["BWC 110", "BWC 120", "BWC 130"]):
        refused(adm, lambda: adm.award("TCR-6201", *again), 409, "Credit was awarded on TCR-6201 by STF-418", "done once",
                ending=AWARD)


def test_tcr_6202_the_low_grade_and_the_course_not_in_the_table_stop_an_award(adm):
    adm.draft("TCR-6202")
    refused(adm, lambda: adm.award("TCR-6202", "TIT 201", "TIT 205"), 409, "the grade 58 is below the minimum of 65 (TCE-2)")
    refused(adm, lambda: adm.award("TCR-6202", "TIT 220", reason="Close enough."), 409, "TCE-1")
    body = done(adm.award("TCR-6202", "TIT 201"))
    assert body["credits_awarded"] == 20 and body["message"].endswith("No credit is awarded for TIT 205 and TIT 220.")
    assert body["transfer_credit_request"]["award"]["courses_left_out"] == ["TIT 205", "TIT 220"]


def test_tcr_6203_a_course_without_a_grade_is_not_credited_even_with_a_reason(adm):
    adm.draft("TCR-6203")
    refused(adm, lambda: adm.award("TCR-6203", "TIT 210"), 409, "TCE-6", "no grade")
    refused(adm, lambda: adm.award("TCR-6203", "TIT 201", "TIT 210", reason="He was good."), 409, "TCE-6")
    adm.st.data["ad_transfer_requests"]["TCR-6203"]["courses"][1].update(grade=80, credits=None)
    adm.draft("TCR-6203")
    refused(adm, lambda: adm.award("TCR-6203", "TIT 210", draft_version=2), 409, "TCE-6", "no credits")


def test_tcr_6204_a_pass_grade_needs_the_registrars_reason(adm):
    adm.draft("TCR-6204")
    for blank in BLANKS:
        refused(adm, lambda: adm.award("TCR-6204", "BWC 120", reason=blank), 409, "graded pass", "ADR-5", "gives a reason")
    held = done(adm.award("TCR-6204", "BWC 120", reason=" The syllabus was read. "))["transfer_credit_request"]
    assert held["award"]["reason"] == "The syllabus was read." and held["award"]["credits_awarded"] == 20
    assert held["award"]["courses"][0]["standing"] == "rules silent"


def test_a_pass_grade_does_not_lift_the_rules_on_credits_and_recency(adm):
    course = adm.st.data["ad_transfer_requests"]["TCR-6204"]["courses"][1]
    adm.draft("TCR-6204")
    course["credits"] = 10
    refused(adm, lambda: adm.award("TCR-6204", "BWC 120", reason="Read."), 409, "10 credits are fewer", "TCE-3")
    course.update(credits=20, completed_on="2010-01-01")
    refused(adm, lambda: adm.award("TCR-6204", "BWC 120", reason="Read."), 409, "TCE-4")


def test_exactly_seven_years_and_exactly_the_modules_credits_are_enough_and_one_step_over_is_not(adm):
    request = adm.st.data["ad_transfer_requests"]["TCR-6201"]
    request["received_on"] = "2026-11-18"
    request["courses"][0]["completed_on"] = "2019-11-17"
    request["courses"][1]["credits"] = 19
    adm.draft("TCR-6201")
    refused(adm, lambda: adm.award("TCR-6201", "BWC 110"), 409, "TCE-4")
    refused(adm, lambda: adm.award("TCR-6201", "BWC 120"), 409, "TCE-3")
    request["courses"][0]["completed_on"] = "2019-11-18"
    request["courses"][1]["credits"] = 20
    adm.draft("TCR-6201")
    done(adm.award("TCR-6201", "BWC 110", "BWC 120", draft_version=2))


def test_tcr_6205_exactly_120_credits_is_within_the_limit(adm):
    adm.draft("TCR-6205")
    refused(adm, lambda: adm.award("TCR-6205", *ALL_SIX), 409, "TCE-5", "160 credits, 40 more")
    refused(adm, lambda: adm.award("TCR-6205", *ALL_SIX[1:]), 409, "140 credits, 20 more")
    body = done(adm.award("TCR-6205", *ALL_SIX[:5]))
    assert body["credits_awarded"] == 120 and "120 credits, exactly the limit, are awarded" in body["message"]


def test_the_courses_are_named_once_and_belong_to_the_request(adm):
    adm.draft("TCR-6201")
    refused(adm, lambda: adm.award("TCR-6201", "BWC 110", "TIT 201"), 409, "TIT 201 is not a course of TCR-6201", "ADR-5")
    refused(adm, lambda: adm.award("TCR-6201", "TCE-5"), 409, "TCE-5 is not a course")
    refused(adm, lambda: adm.award("TCR-6201", "BWC 110", "bwc 110 "), 422, "BWC 110 more than once")
    for blank in BLANKS:
        refused(adm, lambda: adm.award("TCR-6201", "BWC 110", blank), 422, "holds a blank")
    assert adm.award("TCR-6201").status_code == 422


# ------------------------------------------------------------------ 12 the decision on a conditional offer
def test_ofc_6501_is_not_withdrawn_and_is_confirmed_once(adm):
    adm.draft("OFC-6501")
    refused(adm, lambda: adm.decide("OFC-6501", "withdraw"), 409, "ADR-4", "every condition, C1, C2 and C3, is met")
    body = done(adm.decide("ofc-6501 ", "Confirm"))
    assert body["message"] == "OFC-6501 is confirmed by STF-402 Tobiah Crane on 30 Nov 2026: every condition is met."
    held = adm.review("OFC-6501")
    assert held["status"] == "confirmed" and held["decision"]["by"] == "STF-402" and held["decision"]["rests_on"] == []
    for again in ("confirm", "withdraw"):
        refused(adm, lambda: adm.decide("OFC-6501", again), 409, "OFC-6501 was confirmed by STF-402 Tobiah Crane")


@pytest.mark.parametrize("ident, condition, words", [("OFC-6502", "C1", "6 below the minimum"),
                                                     ("OFC-6504", "C2", "5.5 in the lowest component is below 6.0")])
def test_an_offer_with_a_condition_not_met_is_withdrawn_and_not_confirmed(adm, ident, condition, words):
    adm.draft(ident)
    refused(adm, lambda: adm.decide(ident, "confirm"), 409, "ADR-3", words)
    for blank in BLANKS:
        refused(adm, lambda: adm.decide(ident, "withdraw", reason=blank), 422, "reason is blank")
    body = done(adm.decide(ident, "withdraw", reason=" Not met. "))
    assert body["message"].endswith(f"because {condition} is not met.")
    held = body["conditional_offer"]
    assert held["status"] == "withdrawn" and held["decision"]["rests_on"] == [condition]
    assert held["decision"]["reason"] == "Not met."
    refused(adm, lambda: adm.decide(ident, "confirm"), 409, f"{ident} was withdrawn")


@pytest.mark.parametrize("ident, words", [("OFC-6503", ("no result in Biology", "No English test score")),
                                          ("OFC-6505", ("under a remark request",))])
def test_a_result_awaited_or_not_confirmed_holds_both_decisions(adm, ident, words):
    adm.draft(ident)
    for decision in ("confirm", "withdraw"):
        refused(adm, lambda: adm.decide(ident, decision), 409, "ADR-4", *words)


def test_a_condition_not_met_does_not_open_an_offer_that_still_awaits_a_result(adm):
    adm.st.data["ad_conditional_offers"]["OFC-6503"]["results_received"]["overall"] = 40
    adm.draft("OFC-6503")
    refused(adm, lambda: adm.decide("OFC-6503", "withdraw"), 409, "ADR-4", "still awaited")


def test_an_english_test_taken_exactly_two_years_before_the_start_is_in_time_and_a_day_more_is_not(adm):
    offer = adm.st.data["ad_conditional_offers"]["OFC-6501"]
    start = date.fromisoformat(offer["programme_starts_on"])
    offer["english_test_received"]["taken_on"] = start.replace(year=start.year - 2, day=start.day - 1).isoformat()
    adm.draft("OFC-6501")
    refused(adm, lambda: adm.decide("OFC-6501", "confirm"), 409, "ADR-3", "more than 2 years")
    offer["english_test_received"]["taken_on"] = start.replace(year=start.year - 2).isoformat()
    adm.draft("OFC-6501")
    done(adm.decide("OFC-6501", "confirm", draft_version=2))


# ------------------------------------------------------------------ the person, the draft, odd input
def calls_of(adm):
    """One good call of each change: the call, the field of the person, and the ending of a refusal."""
    adm.draft("TCR-6201"), adm.draft("OFC-6501")
    return [(lambda **b: adm.award("TCR-6201", "BWC 110", **b), "awarded_by", AWARD),
            (lambda **b: adm.decide("OFC-6501", "confirm", **b), "decided_by", OFFER)]


def test_the_person_is_one_the_register_holds_with_the_right_role(adm):
    for call, field, ending in calls_of(adm):
        for blank in BLANKS:
            refused(adm, lambda: call(**{field: blank}), 422, f"{field} is blank", ending=ending)
        refused(adm, lambda: call(**{field: "STF-999"}), 404, "No member of staff with id STF-999", ending=ending)
        refused(adm, lambda: call(**{field: "Tobiah Crane"}), 404, ending=ending)
        for other in {"STF-402", "STF-418", "STF-404"} - {"STF-418" if field == "awarded_by" else "STF-402"}:
            refused(adm, lambda: call(**{field: other}), 409, "holds the role of", ending=ending)
        done(call())


def test_a_draft_that_is_not_saved_or_does_not_agree_is_refused(adm):
    refused(adm, lambda: adm.award("TCR-6202", "TIT 201"), 409, "No transfer credit evaluation is saved on TCR-6202")
    refused(adm, lambda: adm.decide("OFC-6502", "withdraw"), 409, "No offer conditions check is saved on OFC-6502")
    adm.draft("TCR-6202", {"TIT 205": "proposed match"}), adm.draft("OFC-6502", {"C1": "met"})
    refused(adm, lambda: adm.award("TCR-6202", "TIT 201"), 409,
            "Version 1 marks TIT 205 proposed match; the records show not met.", "Save a new transfer credit evaluation")
    refused(adm, lambda: adm.decide("OFC-6502", "confirm"), 409, "Version 1 marks C1 met; the records show not met.")
    adm.draft("TCR-6202", drop=["TIT 220"]), adm.draft("OFC-6502", drop=["C2"])
    refused(adm, lambda: adm.award("TCR-6202", "TIT 201", draft_version=2), 409, "has no row for TIT 220")
    refused(adm, lambda: adm.decide("OFC-6502", "withdraw", draft_version=2), 409, "has no row for C2")
    for version in (3, 10**30):
        refused(adm, lambda: adm.award("TCR-6202", "TIT 201", draft_version=version), 409, "holds 2 versions")
    adm.draft("TCR-6202"), adm.draft("OFC-6502")
    done(adm.award("TCR-6202", "TIT 201", draft_version=3))
    done(adm.decide("OFC-6502", "withdraw", draft_version=3))


def test_odd_input_is_a_4xx_and_changes_nothing(adm):
    before = copy.deepcopy(adm.st.data)
    good = {"/admissions/transfer-credit/requests/%s/award": ("TCR-6201", {"courses": ["BWC 110"], "draft_version": 1,
                                                                          "awarded_by": "STF-418"}),
            "/admissions/offers/%s/decision": ("OFC-6501", {"decision": "confirm", "draft_version": 1,
                                                            "decided_by": "STF-402"})}
    for path, (ident, body) in good.items():
        for unknown in ("NOPE", "%20", "OFC-%F0%9F%98%80", "9" * 400):
            assert adm.c.post(path % unknown, headers=H, json=body).status_code == 404, (path, unknown)
        bodies = [None, [], "text", 7, [body], {}, {**body, "another": 1}, {**body, "reason": None}, {**body, "reason": {}}]
        for field in body:
            bodies += [{k: v for k, v in body.items() if k != field}]
            bodies += [{**body, field: v} for v in (None, [], {}, [None], [7], {"a": 1}, 2.5, "", "no such thing", 10**40)]
        bodies += [{**body, "draft_version": v} for v in (0, -1, 1.5, "x", 1e300)]
        for odd in bodies:
            r = adm.c.post(path % ident, headers=H, json=odd)
            assert 400 <= r.status_code < 500 and r.json()["applied"] is False, (path, odd, r.text)
    assert adm.st.data == before


# ------------------------------------------------------------------ the arrival, the counts, the reset and the page
def test_the_results_arrive_and_the_offers_that_waited_are_decided(adm):
    adm.draft("OFC-6503"), adm.draft("OFC-6505")
    assert adm.arrive()["item_id"] == "OFC-6503"
    assert set(adm.review("OFC-6503")["added_by_the_university"]["standing_by_item"].values()) == {"met"}
    refused(adm, lambda: adm.decide("OFC-6503", "confirm"), 409, "Version 1 marks C2 still awaited; the records show met.")
    adm.draft("OFC-6503")
    done(adm.decide("OFC-6503", "confirm", draft_version=2))
    assert adm.arrive()["item_id"] == "OFC-6505"
    assert adm.review("OFC-6505")["added_by_the_university"]["standing_by_item"] == {"C1": "not met", "C2": "not met"}
    adm.draft("OFC-6505")
    refused(adm, lambda: adm.decide("OFC-6505", "confirm", draft_version=2), 409, "69, 1 below the minimum")
    assert "C1 and C2 are not met" in done(adm.decide("OFC-6505", "withdraw", draft_version=2))["message"]
    held = {i: copy.deepcopy(adm.st.data["ad_conditional_offers"][i]) for i in ("OFC-6503", "OFC-6505")}
    got = [adm.arrive()["item_id"] for _ in range(6)]
    assert got == [f"OFC-{n}" for n in range(6570, 6576)]
    assert {i: adm.st.data["ad_conditional_offers"][i] for i in held} == held
    for n, ident in enumerate(got):
        adm.draft(ident)
        wanted, other = ("confirm", "withdraw") if n % 2 == 0 else ("withdraw", "confirm")
        refused(adm, lambda: adm.decide(ident, other), 409)
        done(adm.decide(ident, wanted))


def test_an_arrival_shares_nothing_with_the_one_before_it(adm):
    for _ in range(6):
        adm.arrive()
    offers = adm.st.data["ad_conditional_offers"]
    offers["OFC-6570"]["conditions"][0]["minimum"] = 1
    offers["OFC-6570"]["results_received"]["subjects"]["Mathematics"] = 1
    assert offers["OFC-6572"]["conditions"][0]["minimum"] == 72
    assert offers["OFC-6572"]["results_received"]["subjects"]["Mathematics"] == 70


def test_the_counts_leave_out_what_is_decided(adm):
    offers, requests = "conditional offers awaiting the admissions officer", "transfer credit requests awaiting the registrar"
    assert (adm.st.counts()[offers], adm.st.counts()[requests]) == (5, 5)
    for call, _, _ in calls_of(adm):
        done(call())
    assert (adm.st.counts()[offers], adm.st.counts()[requests]) == (4, 4)


def test_putting_the_system_back_undoes_the_changes_and_the_arrivals(adm):
    for call, _, _ in calls_of(adm):
        done(call())
    for _ in range(3):
        adm.arrive()
    assert adm.c.post("/admin/reset/admissions", headers=H).json()["applied"] is True
    assert adm.st.data == build_all(date.fromisoformat(TODAY))
    assert adm.arrive()["item_id"] == "OFC-6503"


def test_the_page_names_the_two_changes_the_arrival_and_the_rules_as_they_are(adm):
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "admissions.md").read_text(encoding="utf-8")
    part = page.split("### Decisions")[1]
    for name in ("award_transfer_credit", "decide_conditional_offer", "offer-results-received"):
        assert f"`{name}`" in part
    for rule in adm.st.data["ad_decision_rules"].values():
        assert f"| {rule['id']} | {rule['title']} | {rule['words']} |" in part
    for staff in ("STF-402", "STF-418"):
        person = adm.c.get(f"/records/staff/{staff}", headers=H).json()
        assert f"{person['role']}, {staff} {person['name']}" in part


# ------------------------------------------------------------------ every case on other days
@pytest.mark.parametrize("today", DATES)
def test_every_planted_case_stands_on_any_day(today):
    app = create_app(make_env(UNI_TODAY=today))
    with TestClient(app) as client:
        adm = Admissions(client, app.state.ctx.store)
        for n in range(1, 6):
            adm.draft(f"TCR-620{n}"), adm.draft(f"OFC-650{n}")
        first = done(adm.award("TCR-6201", "BWC 110", "BWC 120", "BWC 130"))
        assert first["credits_awarded"] == 60 and f"on {long_date(today)}" in first["message"]
        refused(adm, lambda: adm.award("TCR-6202", "TIT 201", "TIT 205"), 409, "TCE-2")
        assert done(adm.award("TCR-6202", "TIT 201"))["credits_awarded"] == 20
        refused(adm, lambda: adm.award("TCR-6203", "TIT 210"), 409, "TCE-6")
        refused(adm, lambda: adm.award("TCR-6204", "BWC 120"), 409, "ADR-5")
        assert done(adm.award("TCR-6204", "BWC 120", reason="x"))["credits_awarded"] == 20
        refused(adm, lambda: adm.award("TCR-6205", *ALL_SIX), 409, "TCE-5")
        assert done(adm.award("TCR-6205", *ALL_SIX[:5]))["credits_awarded"] == 120

        refused(adm, lambda: adm.decide("OFC-6501", "withdraw"), 409, "ADR-4")
        done(adm.decide("OFC-6501", "confirm"))
        for ident in ("OFC-6502", "OFC-6504"):
            refused(adm, lambda: adm.decide(ident, "confirm"), 409, "ADR-3")
            done(adm.decide(ident, "withdraw"))
        for ident in ("OFC-6503", "OFC-6505"):
            for decision in ("confirm", "withdraw"):
                refused(adm, lambda: adm.decide(ident, decision), 409, "ADR-4")
        assert [adm.arrive()["item_id"] for _ in range(4)] == ["OFC-6503", "OFC-6505", "OFC-6570", "OFC-6571"]
        for ident, decision, version in (("OFC-6503", "confirm", 2), ("OFC-6505", "withdraw", 2), ("OFC-6570", "confirm", 1),
                                         ("OFC-6571", "withdraw", 1)):
            assert adm.draft(ident) == version
            done(adm.decide(ident, decision, draft_version=version))
