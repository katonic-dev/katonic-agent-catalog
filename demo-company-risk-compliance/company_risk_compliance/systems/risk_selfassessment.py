"""Risk system, the self-assessment part: the pre-read rules RX-SA-1 to RX-SA-6 and the self-assessments of the risk
units. One read gives the whole pre-read of a self-assessment: one line for each risk of the unit's register, with the
rating of the last self-assessment, what changed since (incidents, indicators, issues, test results) and the gaps of
the register. Nothing here rates a risk or changes the register.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, usd
from ..seed_register import named
from ..seed_risk_selfassessment import REVIEW_EVERY
from .shared import draft_operations, join, measure, plural, received_only, words, worked

MARKS = ("register gap", "new", "changed", "no change")
PROPOSALS = ("for the unit head, settle the register gaps before the ratings are set",
             "for the unit head, a risk added since the last self-assessment needs its first rating",
             "for the unit head, read what changed before setting each rating",
             "for the unit head, nothing changed since the last self-assessment: set each rating at the workshop")
DRAFTS = {"pre_read_drafts": "self_assessment_pre_reads"}
PLAIN = {"a", "an", "the", "of", "to", "in", "at", "by", "for"}


def number(ident: str) -> int:
    return int(ident.split("-")[1])


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def assessment_or_404(ident: str) -> dict:
        r = d().get("rk_self_assessments", {}).get(ident.strip().upper())
        if r is None or r.get("status") == "held":
            raise not_found("self-assessment", ident.strip().upper(),
                            "The risk system holds no open self-assessment with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def title_words(title: str) -> set:
        return {w for w in words(title) if w not in PLAIN}

    def one(risk: dict, last: dict) -> dict:
        held = last["held_on"]
        changes, notes, gaps, sources = [], [], [], []
        for inc in sorted(d().get("rk_incidents", {}).values(), key=lambda i: i["logged_on"]):
            if inc["risk_id"] != risk["id"] or inc["logged_on"] > today():
                continue
            if inc["logged_on"] > held:
                loss = f", with a loss of {usd(inc['loss_usd'])}" if inc["loss_usd"] else ""
                changes.append(f"the incident {inc['id']}, {inc['title']}, was logged on {long_date(inc['logged_on'])}{loss}")
                sources.append(inc["id"])
            elif inc["logged_on"] == held:
                notes.append(f"The incident {inc['id']}, {inc['title']}, was logged on the day of the last "
                             "self-assessment, so it was in it (RX-SA-1).")
        for k in sorted(d().get("rk_indicators", {}).values(), key=lambda k: number(k["id"])):
            if k["risk_id"] != risk["id"]:
                continue
            readings = [r for r in k["readings"] if r["on"] <= today()]
            before = [r for r in readings if r["on"] <= held]
            if not readings or not before:
                continue
            was, now, line = before[-1]["value"], readings[-1]["value"], k["threshold"]
            sources.append(k["id"])
            if (was > line) != (now > line):
                where = f"over its threshold of {line}" if now > line else f"back to its threshold of {line} or under"
                changes.append(f"the indicator {k['id']}, {k['title']}, went from {was} at the last self-assessment to "
                               f"{now} on {long_date(readings[-1]['on'])}, {where}")
            elif now == line:
                notes.append(f"The indicator {k['id']}, {k['title']}, went from {was} to {now}, at its threshold of "
                             f"{line}, which is not over it (RX-SA-1).")
            else:
                side = f"over its threshold of {line} both times" if now > line else f"under its threshold of {line}"
                notes.append(f"The indicator {k['id']}, {k['title']}, was {was} at the last self-assessment and is "
                             f"{now} now, {side}.")
        for i in sorted(d().get("ct_issues", {}).values(), key=lambda i: number(i["id"])):
            if i["control_id"] not in risk["control_ids"]:
                continue
            opened = held < i["opened_on"] <= today()
            closed = bool(i["closed_on"]) and held < i["closed_on"] <= today()
            if opened and closed:
                changes.append(f"the issue {i['id']}, {i['title']}, was opened on {long_date(i['opened_on'])} and "
                               f"closed on {long_date(i['closed_on'])}")
            elif opened:
                changes.append(f"the issue {i['id']}, {i['title']}, was opened on {long_date(i['opened_on'])} and is "
                               "still open")
            elif closed:
                changes.append(f"the issue {i['id']}, {i['title']}, opened on {long_date(i['opened_on'])}, was closed "
                               f"on {long_date(i['closed_on'])}")
            else:
                continue
            sources.append(i["id"])
        for t in sorted(d().get("ct_test_results", {}).values(), key=lambda t: t["tested_on"]):
            if t["control_id"] not in risk["control_ids"] or t["tested_on"] > today():
                continue
            if t["tested_on"] > held:
                changes.append(f"the test {t['id']} of {t['control_id']} on {long_date(t['tested_on'])} recorded "
                               f"\"{t['result']}\"")
                sources.append(t["id"])
            else:
                notes.append(f"The test {t['id']} of {t['control_id']} on {long_date(t['tested_on'])} was before the "
                             "last self-assessment, so it is not a change (RX-SA-1).")
        if risk["owner_id"] not in d().get("rg_employees", {}):
            gaps.append(f"the owner on file, {risk['owner_id']}, is not in the company's register of employees (RX-SA-2)")
        age = days_between(risk["last_reviewed_on"], today())
        if age > REVIEW_EVERY:
            gaps.append(f"the last review was on {long_date(risk['last_reviewed_on'])}, so it is "
                        f"{plural(age - REVIEW_EVERY, 'day')} overdue (RX-SA-3)")
        elif age == REVIEW_EVERY:
            notes.append(f"The last review was on {long_date(risk['last_reviewed_on'])}, so the next falls due on the day "
                         "of the pre-read and is not yet overdue (RX-SA-3).")
        if not risk["control_ids"]:
            gaps.append("no control of the control library treats it (RX-SA-4)")
        for other in sorted(d().get("rk_risks", {}).values(), key=lambda r: number(r["id"])):
            if (other["id"] != risk["id"] and other["unit_id"] == risk["unit_id"] and other["status"] == "open"
                    and title_words(other["title"]) == title_words(risk["title"])):
                gaps.append(f"{other['id']}, {other['title']}, has the same title words, so the two are a possible "
                            "duplicate (RX-SA-5)")
                sources.append(other["id"])
        rating = last["ratings"].get(risk["id"])
        controls = join(risk["control_ids"]) if risk["control_ids"] else "none"
        parts = [f"Owner {named(d(), risk['owner_id'])}; controls {controls}."]
        if rating:
            parts.append(f"Rated {rating} at the last self-assessment, {last['id']} of {long_date(held)}.")
        else:
            parts.append(f"Added to the register on {long_date(risk['added_on'])}, after the last self-assessment, "
                         f"{last['id']} of {long_date(held)}, so it has no rating yet.")
        parts.append(f"Since then, {'; '.join(changes)}." if changes else
                     "Nothing changed since then: no incident, issue or test result, and no indicator crossed its "
                     "threshold.")
        parts += notes
        if gaps:
            parts.append(f"Register gaps: {'; '.join(gaps)}.")
        standing = "register gap" if gaps else "new" if not rating else "changed" if changes else "no change"
        return measure(risk["id"], risk["title"], standing, " ".join(parts), join(sources) if sources else risk["id"],
                       changes=len(changes), gaps=len(gaps), last_rating=rating or "none")

    def whole(r: dict) -> dict:
        last = d()["rk_self_assessments"][r["last_self_assessment_id"]]
        unit = d()["rk_units"][r["unit_id"]]
        risks = sorted((k for k in d().get("rk_risks", {}).values()
                        if k["unit_id"] == r["unit_id"] and k["status"] == "open"), key=lambda k: number(k["id"]))
        measures = [one(k, last) for k in risks]
        changed = sum(1 for m in measures if m["facts"]["changes"])
        gapped = sum(1 for m in measures if m["facts"]["gaps"])
        facts = [("risk unit", f"{unit['id']} {unit['name']}"), ("unit head", named(d(), unit["head_id"])),
                 ("last self-assessment", f"{last['id']}, held {long_date(last['held_on'])}"),
                 ("opened on", long_date(r["opened_on"])), ("risks in the register", str(len(measures))),
                 ("risks with a change", str(changed) if changed else "none"),
                 ("risks with a register gap", str(gapped) if gapped else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system sets no rating and changes no risk: the unit head rates each risk.")}

    @reg(app, "get", "/self-assessments/rules", "get_self_assessment_rules", "Get the self-assessment pre-read rules",
         "Read the pre-read rules RX-SA-1 to RX-SA-6, each with its id, title and words: what counts as a change since "
         "the last self-assessment, and the gaps of the register (owner, review, control, duplicate). It rates no risk.")
    def get_self_assessment_rules():
        return listing(list(d().get("rk_self_assessment_rules", {}).values()), review_every_days=REVIEW_EVERY,
                       sentence="The pre-read rules are RX-SA-1 to RX-SA-6.")

    @reg(app, "get", "/self-assessments", "list_self_assessments", "List the self-assessments",
         "List the self-assessments of the risk units: id, the risk unit (unit_id), the day held (held_on) with the "
         "ratings set, or the day opened (opened_on) with the last self-assessment, and status. One held by "
         "set_self_assessment_ratings has its decision as well, and held_order, its place in the order they were held. One "
         "with a saved pre-read gives the count, drafts_on_file, and not the pre-read. No filter. It reads only.")
    def list_self_assessments():
        items = [received_only(r, DRAFTS) if any(r.get(field) for field in DRAFTS) else r
                 for r in d().get("rk_self_assessments", {}).values()]
        return listing(items, sentence=f"The risk system holds {plural(len(items), 'self-assessment')}.")

    sid_p = Path(..., description="The self-assessment's id, for example RXW-3101.")

    @reg(app, "get", "/self-assessments/{self_assessment_id}/review", "get_self_assessment_review",
         "Get one self-assessment with the whole pre-read",
         "Read one open self-assessment whole, in one call, with the pre-read worked out. First the self-assessment as "
         "opened: the risk unit, the day it was opened and the last self-assessment held. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (risk unit, unit head, last "
         "self-assessment, opened on, risks in the register, risks with a change, risks with a register gap, status); "
         "and measures, one for each open risk of the unit in the register's order, each with a standing in the words "
         "of the marks (register gap, new, changed, no change), a sentence with the owner, the controls, the rating of "
         "the last self-assessment, what changed since and the gaps of the register, and a source. A record of the day "
         "of the last self-assessment was in it; a reading at its threshold is not over it; a review that falls due on "
         "the day of the pre-read is not yet overdue. The read sets no rating. An id the system does not hold answers "
         "404 with the id written out.")
    def get_self_assessment_review(self_assessment_id: str = sid_p):
        return whole(assessment_or_404(self_assessment_id))

    draft_operations(app, st, path="/self-assessments/{self_assessment_id}/pre-reads", id_name="self_assessment_id",
                     id_example="RXW-3101", record_or_404=assessment_or_404, field="pre_read_drafts",
                     label="self_assessment_pre_reads", what="self-assessment pre-read",
                     list_op="list_self_assessment_pre_reads", save_op="save_self_assessment_pre_read",
                     for_whom="unit head", marks=MARKS, proposals=PROPOSALS, item_words="a risk of the unit's register",
                     model_name="SelfAssessmentPreRead",
                     unchanged="The self-assessment and the risk register are unchanged; no rating is set and no risk is "
                               "changed.")
