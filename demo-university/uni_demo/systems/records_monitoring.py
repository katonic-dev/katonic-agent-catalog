"""Records, the programme monitoring part: the monitoring rules PMR-1 to PMR-6 and the annual monitoring reviews. One
read gives every section of a programme's yearly monitoring pack as counts, with the small-numbers rule applied. Nothing
here names a student or a member of staff, or writes the commentary: the programme leader does.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_monitoring import SMALL_MOST
from ..seed_records import programme_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("counts given", "small numbers", "no data", "actions done", "actions open")
PROPOSALS = ("for the programme leader, data to confirm",
             "for the programme leader, actions still open",
             "for the programme leader, the pack ready for commentary")
DRAFTS = {"pack_drafts": "programme_monitoring_packs"}


def shown(n: int) -> str:
    return "fewer than 5" if 1 <= n <= SMALL_MOST else str(n)


def held_counts(r: dict) -> dict:
    """The review as held, on a copy, with every count from 1 to 4 in words."""
    def small(n):
        return shown(n) if 1 <= n <= SMALL_MOST else n
    return {**r, **{k: r[k] and {name: small(n) for name, n in r[k].items()}
                    for k in ("enrolled", "progression", "awards")},
            "evaluation_themes": r["evaluation_themes"] and [{**t, "comments": small(t["comments"])}
                                                             for t in r["evaluation_themes"]]}


def _the(keys: list) -> str:
    return f"The count for {keys[0]} is" if len(keys) == 1 else f"The counts for {join(keys)} are"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def apm_or_404(ident: str) -> dict:
        r = d().get("rc_monitoring_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("monitoring review", ident.strip().upper(),
                            "The records system holds no monitoring review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def m(rid, standing, sentence, source):
        return measure(rid, d()["rc_monitoring_rules"][rid]["title"], standing, sentence, source)

    def counts(rid, counts_of: dict | None, lead: str, missing: str, source: str, tail: str = ""):
        if counts_of is None:
            return m(rid, "no data", missing, source)
        words = join([f"{k} {shown(n)}" for k, n in counts_of.items()])
        small = [k for k, n in counts_of.items() if 1 <= n <= SMALL_MOST]
        if small:
            return m(rid, "small numbers", f"{lead}: {words}{tail}. {_the(small)} from 1 to 4, so "
                                           f"{'it is' if len(small) == 1 else 'each is'} given as fewer than 5 under "
                                           "PMR-6.", source)
        exact = [k for k, n in counts_of.items() if n == SMALL_MOST + 1]
        note = (f" {_the(exact)} 5, which {'is' if len(exact) == 1 else 'are'} given as "
                f"{'it is' if len(exact) == 1 else 'they are'}." if exact else "")
        return m(rid, "counts given", f"{lead}: {words}{tail}.{note}", source)

    def whole(r: dict) -> dict:
        prog = programme_of(d(), r["programme_id"]) or {}
        g = r["progression"]
        total = sum(g.values())
        hidden = any(1 <= n <= SMALL_MOST for n in g.values())
        rate = ("; no rate of progression is given, as with the total it would show the count under 5" if hidden else
                f", a rate of progression of {round(100 * g['progressed'] / total)}% of {total}" if total else "")
        themes = r["evaluation_themes"]
        open_ = [a for a in r["earlier_actions"] if a["status"] != "done"]
        done = [a for a in r["earlier_actions"] if a["status"] == "done"]
        acts = "; ".join(f"{a['action']} {a['words']}, {a['status']}" for a in r["earlier_actions"])
        measures = [
            counts("PMR-1", r["enrolled"], f"Students enrolled in {r['year']}, by year of study", "", r["id"]),
            counts("PMR-2", g, "Students at the end of the year", "", r["id"], rate),
            counts("PMR-3", r["awards"], "Final-year awards by class",
                   f"The system holds no final-year awards for {r['programme_id']} in {r['year']}: the programme has "
                   "had no final-year students, so there are no awards to count.", r["id"]),
            (m("PMR-4", "no data", f"The system holds no course evaluation themes for {r['programme_id']} in "
                                   f"{r['year']}, so there is nothing to count.", r["id"]) if themes is None else
             counts("PMR-4", {t["theme"]: t["comments"] for t in themes}, "Comments on the course evaluations by theme",
                    "", r["id"])),
            (m("PMR-5", "actions open", f"{plural(len(open_), 'action')} of {len(r['earlier_actions'])} still open: "
                                        f"{acts}.", ", ".join(a["action"] for a in open_)) if open_ else
             m("PMR-5", "actions done", ("The 1 action is done" if len(done) == 1 else f"All {len(done)} actions are "
                                                                                    "done") + f": {acts}.", r["id"])),
        ]
        facts = [("programme", f"{r['programme_id']} {prog.get('name')}"), ("year", r["year"]),
                 ("students enrolled", shown(sum(r["enrolled"].values()))), ("status:", r["status"])]
        return {**received_only(held_counts(r), DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system gives counts only and names no student and no member of staff: the programme "
                          "leader writes the commentary.")}

    @reg(app, "get", "/monitoring/rules", "get_monitoring_rules", "Get the programme monitoring rules",
         "Read the programme monitoring rules PMR-1 to PMR-6, each with its id, title and words. It judges no review.")
    def get_monitoring_rules():
        return listing(list(d().get("rc_monitoring_rules", {}).values()),
                       sentence="The programme monitoring rules are PMR-1 to PMR-6.")

    apm_p = Path(..., description="The monitoring review's id, for example APM-7401.")

    @reg(app, "get", "/monitoring/{review_id}/review", "get_monitoring_review",
         "Get one annual monitoring review with every section counted",
         "Read one programme's annual monitoring review whole, in one call. First the review as held: the programme, the "
         "year, the students enrolled by year of study, the progression, the final-year awards, the themes of the course "
         "evaluations and the actions agreed the year before. Then, under added_by_the_university: the day of the review; "
         "the facts the reply opens with (programme, year, students enrolled, status); and measures, one for each section "
         "PMR-1 to PMR-5 in order, each with a standing in the words of the marks (counts given, small numbers or no data "
         "for PMR-1 to PMR-4; actions done or actions open for PMR-5), a sentence with every count, and a source. Every "
         "count from 1 to 4 is given as fewer than 5 under PMR-6, in the review as held too; a count of 5 is given as it is. "
         "No student and no member of staff is named. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_monitoring_review(review_id: str = apm_p):
        return whole(apm_or_404(review_id))

    draft_operations(app, st, path="/monitoring/{review_id}/packs", id_name="review_id", id_example="APM-7401",
                     record_or_404=apm_or_404, field="pack_drafts", label="programme_monitoring_packs",
                     what="programme monitoring pack", list_op="list_programme_monitoring_packs",
                     save_op="save_programme_monitoring_pack", for_whom="programme leader", marks=MARKS,
                     proposals=PROPOSALS, item_words="a section of the monitoring pack",
                     model_name="ProgrammeMonitoringPack",
                     unchanged="The programme is unchanged; the pack gives counts only and the commentary is the "
                               "programme leader's.")
