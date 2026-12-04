"""Records, the student outcomes part: the outcome rules OTH-1 to OTH-5, the register's counts of each programme's
entrants by status and the outcome reports. One read sets each programme's continuation and completion rates against
the thresholds. Nothing here names a student or changes a programme: the quality committee decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_outcomes import FEWEST, THRESHOLDS
from ..seed_records import programme_of, school_of
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("at or above", "below", "too few to judge", "cannot tell")
PROPOSALS = ("for the quality committee, programmes below a threshold",
             "for the planning office, statuses to confirm",
             "for the quality committee, every programme at or above")
DRAFTS = {"report_drafts": "student_outcomes_reports"}


def pct(x: float) -> str:
    return f"{x:.1f}%"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def otr_or_404(ident: str) -> dict:
        r = d().get("rc_outcome_reports", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("outcome report", ident.strip().upper(),
                            "The records system holds no outcome report with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def rate(name, counts, good, threshold):
        n = sum(counts.values())
        yes = sum(counts[k] for k in good)
        low, high = 100 * yes / n, 100 * (yes + counts["unknown"]) / n
        said = f"{name} {pct(low)} ({yes} of {n} entrants)"
        if counts["unknown"]:
            said = (f"{name} {pct(low)} to {pct(high)} ({yes} of {n} entrants, {counts['unknown']} with no status "
                    "recorded)")
        if n < FEWEST:
            return "too few to judge", f"{said}, on fewer than {FEWEST} entrants, so not set against the threshold of {pct(threshold)}"
        if low < threshold <= high:
            return "cannot tell", f"{said}, which could be on either side of the threshold of {pct(threshold)}"
        if low < threshold:
            return "below", f"{said}, below the threshold of {pct(threshold)} by {threshold - low:.1f} percentage points"
        if low == threshold:
            return "at or above", f"{said}, exactly at the threshold of {pct(threshold)}, which is not below it"
        return "at or above", f"{said}, above the threshold of {pct(threshold)}"

    def row(prog_id: str, mode: str) -> dict:
        prog = programme_of(d(), prog_id) or {}
        c = d()["rc_outcome_cohorts"][f"outcomes of {prog_id} {mode}"]
        cont, comp = THRESHOLDS[mode]
        a = rate("continuation", c["continuation_entrants_2024_to_2025"], ("still studying", "qualified"), cont)
        b = rate("completion", c["completion_entrants_2021_to_2022"], ("qualified",), comp)
        order = ("below", "cannot tell", "too few to judge", "at or above")
        standing = min((a[0], b[0]), key=order.index)
        return measure(prog_id, prog.get("name", ""), standing, f"{prog_id} {prog.get('name')}, {mode}: {a[1]}; {b[1]}.",
                       f"outcomes of {prog_id} {mode}")

    def whole(r: dict) -> dict:
        school = school_of(d(), r["school_id"]) or {}
        measures = [row(p, r["mode"]) for p in r["programmes"]]
        cont, comp = THRESHOLDS[r["mode"]]
        facts = [("school", f"{r['school_id']} {school.get('name')}"), ("mode", r["mode"]),
                 ("thresholds", f"continuation {pct(cont)}, completion {pct(comp)}"),
                 ("programmes", join(r["programmes"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            cohorts=[d()["rc_outcome_cohorts"][f"outcomes of {p} {r['mode']}"] for p in r["programmes"]],
            decision_note="The system gives counts and rates only, names no student and changes no programme: the "
                          "quality committee decides.")}

    @reg(app, "get", "/outcomes/rules", "get_outcome_rules", "Get the student outcome rules",
         "Read the student outcome rules OTH-1 to OTH-5, each with its id, title and words. It judges no programme.")
    def get_outcome_rules():
        return listing(list(d().get("rc_outcome_rules", {}).values()),
                       sentence="The student outcome rules are OTH-1 to OTH-5.")

    otr_p = Path(..., description="The outcome report's id, for example OTR-7501.")

    @reg(app, "get", "/outcomes/{report_id}/review", "get_outcome_review",
         "Get one outcome report with every programme set against the thresholds",
         "Read one outcome report whole, in one call. First the report as held: the school, the mode of study and its "
         "programmes. Then, under added_by_the_university: the day of the review; the facts the reply opens with (school, "
         "mode, thresholds, programmes, status); the register's counts of each programme's entrants by status; and "
         "measures, one for each programme in the report's order, each with a standing in the words of the marks (at or "
         "above, below, too few to judge, cannot tell), a sentence with the continuation and completion rates, the "
         "entrants they are on and the thresholds, and a source. A rate exactly at the threshold is not below it. No "
         "student is named. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_outcome_review(report_id: str = otr_p):
        return whole(otr_or_404(report_id))

    draft_operations(app, st, path="/outcomes/{report_id}/reports", id_name="report_id", id_example="OTR-7501",
                     record_or_404=otr_or_404, field="report_drafts", label="student_outcomes_reports",
                     what="student outcomes threshold report", list_op="list_student_outcomes_reports",
                     save_op="save_student_outcomes_report", for_whom="quality committee", marks=MARKS,
                     proposals=PROPOSALS, item_words="a programme", model_name="StudentOutcomesReport",
                     unchanged="No programme is changed; the report gives counts and rates only and names no student.")
