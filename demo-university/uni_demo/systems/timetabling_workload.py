"""Timetabling, the workload part: the workload model WM-1 to WM-4 and the draft workload allocations, each giving the
hours allocated to each member of a team by activity. One read measures every member of an allocation against the
model. Nothing here changes an allocation or a contract.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import school_of, staff_of
from ..seed_workload import ACTIVITIES, CONTRACTS, FULL_TIME_HOURS, HIGH, LOW, RESEARCH_AT_LEAST
from .shared import draft_operations, measure, received_only, worked

MARKS = ("within", "over", "under", "research short", "cannot tell", "rules silent")
PROPOSALS = ("for the head of school, the workload model does not cover it",
             "for the head of school, loads outside the range",
             "for the school manager, allocations to complete",
             "for the head of school, every load within the range")
DRAFTS = {"check_drafts": "workload_allocation_checks"}


def _h(n: float) -> str:
    return f"{n:,.0f} hours" if n != 1 else "1 hour"


def _fraction(f: float) -> str:
    return "full time" if f == 1.0 else f"at {f:g} of full time"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def wld_or_404(ident: str) -> dict:
        a = d().get("tt_workload_allocations", {}).get(ident.strip().upper())
        if a is None:
            raise not_found("workload allocation", ident.strip().upper(),
                            "The timetabling system holds no workload allocation with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return a

    def person(p: dict) -> dict:
        s = staff_of(d(), p["staff_id"]) or {}
        name = s.get("name", "")
        head = f"{p['staff_id']} {name}, {p['contract']}, {_fraction(p['fraction'])}"
        contracted = FULL_TIME_HOURS * p["fraction"]
        if p["contract"] not in CONTRACTS:
            given = sum(h for h in p["hours"].values() if h is not None)
            return measure(p["staff_id"], name, "rules silent",
                           f"{head}: {_h(given)} allocated. The workload model covers teaching and research and teaching "
                           f"only contracts and says nothing of a {p['contract']}'s, so it holds nothing for the case.",
                           p["staff_id"])
        missing = [a for a in ACTIVITIES if p["hours"].get(a) is None]
        if missing:
            given = sum(h for h in p["hours"].values() if h is not None)
            return measure(p["staff_id"], name, "cannot tell",
                           f"{head}: the hours for {' and '.join(missing)} are to be confirmed, so the load cannot be "
                           f"told; {_h(given)} are allocated so far against {_h(contracted)} contracted.", p["staff_id"])
        total = sum(p["hours"].values())
        share = round(100.0 * total / contracted, 6)
        said = f"{head}: {_h(total)} allocated against {_h(contracted)} contracted, {share:.1f}%"
        research = p["hours"]["research"]
        rshare = round(100.0 * research / contracted, 6)
        if share > HIGH:
            return measure(p["staff_id"], name, "over", f"{said}, above 110%.", p["staff_id"], share=share)
        if share < LOW:
            return measure(p["staff_id"], name, "under", f"{said}, below 90%.", p["staff_id"], share=share)
        edge = " exactly" if share in (LOW, HIGH) else ""
        said += f",{edge} within 90% to 110%"
        if p["contract"] == "teaching only":
            return measure(p["staff_id"], name, "within", f"{said}; the research rule does not apply to a teaching only "
                                                          "contract.", p["staff_id"], share=share)
        rsaid = f"research {_h(research)}, {rshare:.1f}%"
        if rshare < RESEARCH_AT_LEAST:
            return measure(p["staff_id"], name, "research short", f"{said}; {rsaid}, under the 20% the model sets for "
                                                                  "research.", p["staff_id"], share=share)
        return measure(p["staff_id"], name, "within", f"{said}; {rsaid}, at least the 20% the model sets.",
                       p["staff_id"], share=share)

    def whole(a: dict) -> dict:
        school = school_of(d(), a["school_id"]) or {}
        measures = [person(p) for p in a["staff"]]
        facts = [("allocation", f"{a['id']} {a['team']}"), ("school", f"{school.get('id')} {school.get('name')}"),
                 ("year", a["year"]), ("staff", str(len(a["staff"]))), ("status:", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system changes no allocation: the head of school decides, and the school manager "
                          "completes the hours.")}

    @reg(app, "get", "/workload/model", "get_workload_model", "Get the workload model",
         "Read the workload model WM-1 to WM-4, each with its id, title and words, the full-time hours, the range of the "
         "load and the least share for research. It judges no allocation.")
    def get_workload_model():
        return listing(list(d().get("tt_workload_rules", {}).values()), full_time_hours=FULL_TIME_HOURS,
                       range_percent=[LOW, HIGH], research_at_least_percent=RESEARCH_AT_LEAST,
                       sentence="The workload model is WM-1 to WM-4.")

    wld_p = Path(..., description="The workload allocation's id, for example WLD-6001.")

    @reg(app, "get", "/workload/{allocation_id}/review", "get_workload_allocation_review",
         "Get one workload allocation with every member measured",
         "Read one draft workload allocation whole, in one call, with each member of the team measured against the "
         "workload model. First the allocation as held: the school, the team, the year, and for each member the "
         "contract, the fraction of full time and the hours by activity (teaching, assessment, research, "
         "administration), where null means to be confirmed. Then, under added_by_the_university: the day of the review; "
         "the facts the reply opens with (allocation, school, year, staff, status); and measures, one for each member in "
         "the allocation's order with the staff id as the item, the name as the title, a standing in the words of the "
         "marks (within, over, under, research short, cannot tell, rules silent), a sentence with every total and share, "
         "and a source. Exactly 90% and exactly 110% are within the range, and exactly 20% research keeps to the model. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_workload_allocation_review(allocation_id: str = wld_p):
        return whole(wld_or_404(allocation_id))

    draft_operations(app, st, path="/workload/{allocation_id}/checks", id_name="allocation_id", id_example="WLD-6001",
                     record_or_404=wld_or_404, field="check_drafts", label="workload_allocation_checks",
                     what="workload allocation check", list_op="list_workload_allocation_checks",
                     save_op="save_workload_allocation_check", for_whom="head of school", marks=MARKS,
                     proposals=PROPOSALS, item_words="a member of staff",
                     model_name="WorkloadAllocationCheck",
                     unchanged="The allocation is unchanged; no hours are moved and no contract is changed.")
