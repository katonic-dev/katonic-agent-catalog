"""Records, the sponsorship part: the reporting rules SPD-1 to SPD-4, the sponsored students' events and the reporting
reviews. One read measures every event of a review: whether it is reportable and the day it must be reported by.
Nothing here reports to the immigration authority or judges a student: the sponsor compliance officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import add_working_days, long_date
from ..seed_records import school_of, student_of
from ..seed_sponsorship import REPORT_WORKING_DAYS, REPORTABLE
from .shared import draft_operations, measure, received_only, worked

MARKS = ("report due", "overdue", "reported", "reported late", "not reportable", "cannot tell")
PROPOSALS = ("for the sponsor compliance officer, reports overdue",
             "for the sponsor compliance officer, a report made late",
             "for the sponsor compliance officer, an event day to confirm",
             "for the sponsor compliance officer, reports due",
             "for the sponsor compliance officer, nothing to report")
DRAFTS = {"list_drafts": "sponsor_reporting_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("rc_sponsor_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reporting review", ident.strip().upper(),
                            "The records system holds no reporting review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def event_row(e):
        today = st.settings.university_today.isoformat()
        stu = student_of(d(), e["student_id"]) or {}
        title = f"{e['student_id']} {stu.get('name')}, {e['kind']}"
        said = f"{e['student_id']} {stu.get('name')}: {e['kind']}"
        if e["kind"] not in REPORTABLE:
            return measure(e["id"], title, "not reportable", f"{said}, recorded on {long_date(e['recorded_on'])}. A "
                           f"{e['kind']} is not reportable under SPD-3.", e["id"])
        if not e["takes_effect_on"]:
            return measure(e["id"], title, "cannot tell", f"{said}, recorded on {long_date(e['recorded_on'])} without the "
                           "day it takes effect, so under SPD-4 no deadline can be given until the day is recorded.", e["id"])
        due = add_working_days(e["takes_effect_on"], REPORT_WORKING_DAYS)
        said += (f", taking effect on {long_date(e['takes_effect_on'])}. Under SPD-2 it must be reported by "
                 f"{long_date(due)}, the {REPORT_WORKING_DAYS}th working day after")
        if e["reported_on"]:
            if e["reported_on"] <= due:
                return measure(e["id"], title, "reported", f"{said}; it was reported on {long_date(e['reported_on'])}, "
                               "in time.", e["id"], due=due)
            return measure(e["id"], title, "reported late", f"{said}; it was reported on {long_date(e['reported_on'])}, "
                           "after that day.", e["id"], due=due)
        if due < today:
            return measure(e["id"], title, "overdue", f"{said}; it is not reported, and that day has passed.", e["id"],
                           due=due)
        on = "; that day is today and it is not yet reported" if due == today else "; it is not yet reported"
        return measure(e["id"], title, "report due", f"{said}{on}.", e["id"], due=due)

    def whole(r: dict) -> dict:
        school = school_of(d(), r["school_id"]) or {}
        events = [d()["rc_sponsor_events"][i] for i in r["event_ids"]]
        measures = [event_row(e) for e in events]
        facts = [("school", f"{school.get('id')} {school.get('name')}"), ("month", r["month"]),
                 ("events", str(len(events))), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system reports nothing to the immigration authority and judges no student: the sponsor "
                          "compliance officer decides.")}

    @reg(app, "get", "/sponsorship/rules", "get_sponsor_reporting_rules", "Get the sponsor reporting rules",
         "Read the reporting rules SPD-1 to SPD-4, each with its id, title and words, and the sponsored students. It "
         "judges no review.")
    def get_sponsor_reporting_rules():
        return listing(list(d().get("rc_sponsor_rules", {}).values()),
                       sponsored_students=list(d().get("rc_sponsored_students", {}).values()),
                       sentence="The sponsor reporting rules are SPD-1 to SPD-4.")

    sps_p = Path(..., description="The reporting review's id, for example SPS-7001.")

    @reg(app, "get", "/sponsorship/reviews/{review_id}/review", "get_sponsor_reporting_review",
         "Get one reporting review with every event measured",
         "Read one reporting review whole, in one call. First the review as held: the school, the month and the events "
         "recorded on its sponsored students' studies. Then, under added_by_the_university: the day of the review; the "
         "facts the reply opens with (school, month, events, status); and measures, one for each event in the review's "
         "order, each with a standing in the words of the marks (report due, overdue, reported, reported late, not "
         "reportable, cannot tell), a sentence with the kind of event, the day it takes effect, the day it must be "
         "reported by and the day it was reported, and a source. A report on the 10th working day is in time. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_sponsor_reporting_review(review_id: str = sps_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/sponsorship/reviews/{review_id}/lists", id_name="review_id", id_example="SPS-7001",
                     record_or_404=review_or_404, field="list_drafts", label="sponsor_reporting_lists",
                     what="sponsor reporting list", list_op="list_sponsor_reporting_lists",
                     save_op="save_sponsor_reporting_list", for_whom="sponsor compliance officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an event recorded on a sponsored student's studies",
                     model_name="SponsorReportingList",
                     unchanged="The review is unchanged; nothing is reported to the immigration authority and no student "
                               "is judged.")
