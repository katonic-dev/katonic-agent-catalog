"""Records, the evaluations part: the evaluation policy CE-1 to CE-5, the questions and the comment themes, and the
module evaluations with their responses and comments. One read measures every rule for one evaluation and gives the
comments that may be summarised. Nothing here changes a module, a mark or a member of staff's record.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, one_place
from ..seed_records import course_of, staff_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("reported", "read with care", "withheld", "to the quality officer", "rules silent", "does not apply", "raised",
         "not raised")
PROPOSALS = ("for the quality officer, the rules do not cover it",
             "for the quality officer, a comment that names a person",
             "for the quality officer, too few responses to report",
             "for the module leader, results to read with care",
             "for the module leader, the summary is ready to read")
DRAFTS = {"summary_drafts": "course_evaluation_summaries"}
LEAST = 5
CARE_BELOW = 20.0
TITLES = ("Dr ", "Prof ")


def _bare(name: str) -> str:
    for t in TITLES:
        if name.startswith(t):
            return name[len(t):]
    return name


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def cev_or_404(ident: str) -> dict:
        r = d().get("rc_evaluations", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("course evaluation", ident.strip().upper(),
                            "The records system holds no course evaluation with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["rc_evaluation_rules"][rid]["title"], standing, sentence, source, **facts)

    def names_a_person(text: str) -> str | None:
        """'member of staff' or 'student' when the comment holds a whole name the register holds, else None."""
        low = text.lower()
        if any(_bare(s["name"]).lower() in low for s in d().get("rc_staff", {}).values()):
            return "a member of staff"
        if any(s["name"].lower() in low for s in d().get("rc_students", {}).values()):
            return "a student"
        return None

    def split(e):
        closed = e["survey_closed_on"]
        on_time = [r for r in e["responses"] if r["received_on"] <= closed]
        late = [r for r in e["responses"] if r["received_on"] > closed]
        return on_time, late

    def ce1(e, n):
        closed = long_date(e["survey_closed_on"])
        if n >= LEAST:
            return m("CE-1", "reported", f"{e['id']} has {plural(n, 'response')} received by the close on {closed}, at "
                                         f"least the {LEAST} the policy needs, so its results are reported.", e["id"],
                     responses=n)
        return m("CE-1", "withheld", f"{e['id']} has {plural(n, 'response')} received by the close on {closed}, fewer than "
                                     f"the {LEAST} the policy needs, so its results and its comments are withheld.", e["id"],
                 responses=n)

    def ce2(e, n):
        rate = round(100.0 * n / e["enrolled"], 1)
        said = f"{n} of the {e['enrolled']} students enrolled responded by the close, a response rate of {rate:.1f}%"
        if n < LEAST:
            return m("CE-2", "withheld", f"{said}. The results are withheld under CE-1.", e["id"], rate=rate)
        if rate < CARE_BELOW:
            return m("CE-2", "read with care", f"{said}, under 20%, so the results are reported with the words read with "
                                               "care.", e["id"], rate=rate)
        if rate == CARE_BELOW:
            return m("CE-2", "reported", f"{said}, exactly 20%, which is reported as it stands.", e["id"], rate=rate)
        return m("CE-2", "reported", f"{said}.", e["id"], rate=rate)

    def ce3(e, on_time):
        n = len(on_time)
        if n < LEAST:
            return m("CE-3", "withheld", f"The scores of the {plural(n, 'response')} are withheld under CE-1.", e["id"])
        parts, means = [], {}
        for q, qid in enumerate(sorted(d()["rc_evaluation_questions"])):
            scores = [r["scores"][q] for r in on_time]
            mean = one_place(Decimal(sum(scores)) / n)
            agree = (Decimal(100 * sum(1 for s in scores if s >= 4)) / n).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            means[qid] = mean
            parts.append(f"{qid} {d()['rc_evaluation_questions'][qid]['words'].rstrip('.')}, mean {mean:.1f} of 5 and "
                         f"{agree}% agree")
        return m("CE-3", "reported", f"From the {plural(n, 'response')} received by the close: {'; '.join(parts)}.", e["id"],
                 means=means)

    def ce4(e, n):
        if n < LEAST:
            return m("CE-4", "withheld", f"The {plural(len(e['comments']), 'comment')} on {e['id']} are withheld under "
                                         "CE-1 and are not read.", e["id"])
        named = [(c["id"], names_a_person(c["text"])) for c in e["comments"] if names_a_person(c["text"])]
        if named:
            return m("CE-4", "to the quality officer", f"{join(f'{i} names {who}' for i, who in named)}. "
                                                       f"{'It is' if len(named) == 1 else 'They are'} not summarised and "
                                                       f"{'goes' if len(named) == 1 else 'go'} to the quality officer by id; the words are not repeated.",
                     ", ".join(i for i, _ in named))
        return m("CE-4", "does not apply", f"No comment on {e['id']} names a member of staff or a student, so the rule "
                                           "does not apply.", e["id"])

    def ce5(e, on_time, late):
        closed = long_date(e["survey_closed_on"])
        if not late:
            return m("CE-5", "does not apply", f"Every response on {e['id']} was received by the close on {closed}, so the "
                                               "rule does not apply.", e["id"])
        return m("CE-5", "rules silent", f"{plural(len(late), 'response')} on {e['id']} "
                                         f"{'was' if len(late) == 1 else 'were'} received after the survey closed on "
                                         f"{closed}. The policy reports the responses received by the close and says "
                                         "nothing of late ones, so it holds nothing for the case; the scores are of the "
                                         f"{len(on_time)} received by the close.", e["id"], late=len(late))

    def whole(e: dict) -> dict:
        course = course_of(d(), e["course_id"]) or {}
        leader = staff_of(d(), course.get("leader_id")) or {}
        on_time, late = split(e)
        n = len(on_time)
        measures = [ce1(e, n), ce2(e, n), ce3(e, on_time), ce4(e, n), ce5(e, on_time, late)]
        to_theme = [] if n < LEAST else [{"id": c["id"], "text": c["text"]} for c in e["comments"]
                                         if not names_a_person(c["text"])]
        held_back = [] if n < LEAST else [c["id"] for c in e["comments"] if names_a_person(c["text"])]
        facts = [("module", f"{course.get('id')} {course.get('title')}"), ("term", e["term"]),
                 ("module leader", f"{leader.get('id')} {leader.get('name')}"),
                 ("survey closed", long_date(e["survey_closed_on"])), ("status:", e["status"])]
        held = received_only(e, DRAFTS)
        held["comments"] = [{"id": c["id"], "text": c["text"] if c["id"] not in held_back and n >= LEAST else
                             "(not shown: see CE-1 and CE-4)"} for c in e["comments"]]
        if n < LEAST:
            held["responses"] = [{**r, "scores": "(not shown: see CE-1)"} for r in e["responses"]]
        return {**held, "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            themes=[{"id": t["id"], "title": t["title"], "words": t["words"]}
                    for t in d()["rc_evaluation_themes"].values()],
            comments_to_theme=to_theme, comments_to_the_quality_officer=held_back,
            decision_note="The system changes no module and acts on no comment: the module leader and the quality "
                          "officer decide.")}

    @reg(app, "get", "/evaluations/policy", "get_evaluation_policy",
         "Get the evaluation policy, the questions and the comment themes",
         "Read the evaluation policy CE-1 to CE-5, each with its id, title and words, the questions EQ-1 to EQ-4, and the "
         "comment themes ET-1 to ET-6, each with its id, title and what it covers. It judges no evaluation.")
    def get_evaluation_policy():
        return listing(list(d().get("rc_evaluation_rules", {}).values()),
                       questions=list(d().get("rc_evaluation_questions", {}).values()),
                       themes=list(d().get("rc_evaluation_themes", {}).values()),
                       sentence="The evaluation policy is CE-1 to CE-5.")

    cev_p = Path(..., description="The course evaluation's id, for example CEV-5801.")

    @reg(app, "get", "/evaluations/{evaluation_id}/review", "get_course_evaluation_review",
         "Get one course evaluation with every rule measured",
         "Read one module evaluation whole, in one call, with each of CE-1 to CE-5 measured. First the evaluation as held: "
         "the module, the term, the students enrolled, the day the survey closed, each response with the day it was "
         "received and its scores, and the comments, except that scores and comments withheld under CE-1, and a comment "
         "naming a person under CE-4, are not shown. Then, under added_by_the_university: the day of the review; the "
         "facts the reply opens with (module, term, module leader, survey closed, status); measures, one for each rule with a standing in the words "
         "of the marks (reported, read with care, withheld, to the quality officer, rules silent, does not apply), a "
         "sentence with every count, rate and mean, and a source; the comment themes ET-1 to ET-6; the comments that may "
         "be summarised, each with its id and the student's words; and the ids of the comments for the quality officer. "
         "Exactly 5 responses are reported, and a rate of exactly 20% is reported as it stands. The read changes nothing. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_course_evaluation_review(evaluation_id: str = cev_p):
        return whole(cev_or_404(evaluation_id))

    draft_operations(app, st, path="/evaluations/{evaluation_id}/summaries", id_name="evaluation_id",
                     id_example="CEV-5801", record_or_404=cev_or_404, field="summary_drafts",
                     label="course_evaluation_summaries", what="course evaluation summary",
                     list_op="list_course_evaluation_summaries", save_op="save_course_evaluation_summary",
                     for_whom="module leader and the quality officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a rule of the policy or a theme", model_name="CourseEvaluationSummary",
                     unchanged="The evaluation is unchanged; nothing is published and no one is contacted.")
