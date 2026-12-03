"""Legal, Regulatory Change Impact Note, registered on the legal app: one whole-case read that works out every rule
(rule_measures in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save of a
draft. Nothing here changes a policy."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from ..seed_legal_regulatory import TOPICS
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING
WINDOW = 90

RG_MARKS = ["within 90 days", "later", "in force", "not recorded", "touched", "no policy", "rules silent"]
RG_PROPOSALS = ["for the general counsel, the rules do not cover it", "for the general counsel, a record is incomplete",
                "for the general counsel, a topic no policy covers", "for the general counsel, in force within 90 days",
                "for the general counsel, policies to review", "for the general counsel, no policy touched"]


def rg_check(d: dict, today: date, g: dict) -> dict:
    rows = []
    when = g.get("in_force_on")
    if not when:
        rows.append(measure("In force date", "RG-5", "not recorded", f"Published {long_date(g['published_on'])}; in force "
                            f"{g.get('in_force_words') or 'on a date not given'}. The record gives no in-force date, so "
                            "when the change applies cannot be told (RG-5).", "the rule change"))
    else:
        n = ahead(today, when)
        st = "in force" if n < 0 else "within 90 days" if n <= WINDOW else "later"
        edge = ", exactly 90 days" if n == WINDOW else ""
        rows.append(measure("In force date", "RG-4", st, f"Published {long_date(g['published_on'])}; in force "
                            f"{long_date(when)}, {ahead_words(n)}{edge}.", "the rule change", in_force_on=when, days=n))
    policies = sorted(d.get("lg_policy_register", {}).values(), key=lambda p: p["id"])
    touched, gaps, outside = [], [], []
    for p in policies:
        by = [s for s in g["sections"] if set(s["topics"]) & set(p["topics"])]
        if by:
            touched.append(p["id"])
            rows.append(measure(f"{p['id']}, {p['title']}", "RG-2", "touched",
                                f"Touched by {join(s['ref'] + ', ' + s['title'] + ' (' + ', '.join(sorted(set(s['topics']) & set(p['topics']))) + ')' for s in by)}. "
                                f"Owner {named(d, p['owner_id'])}; next review {long_date(p['next_review'])}.",
                                "the policy register", policy_id=p["id"]))
    for s in g["sections"]:
        known = [t for t in s["topics"] if t in TOPICS]
        unknown = [t for t in s["topics"] if t not in TOPICS]
        if unknown:
            outside.append(s["ref"])
            rows.append(measure(f"Outside the topic list, {s['ref']}", "RG-1, RG-6", "rules silent",
                                f"{s['ref'][0].upper() + s['ref'][1:]}, {s['title']}, names the topic "
                                f"{join(unknown)}, which is not on the topic list; {SILENT} (RG-6).", "the rule change"))
        elif known and not any(set(known) & set(p["topics"]) for p in policies):
            gaps.append(s["ref"])
            rows.append(measure(f"No policy, {s['ref']}", "RG-3", "no policy",
                                f"{s['ref'][0].upper() + s['ref'][1:]}, {s['title']}, names the topic {join(known)}; no "
                                "policy of the register covers it.", "the policy register"))
    proposal = first_that_applies([x["standing"] for x in rows],
                                  [(("rules silent",), RG_PROPOSALS[0]), (("not recorded",), RG_PROPOSALS[1]),
                                   (("no policy",), RG_PROPOSALS[2]), (("within 90 days", "in force"), RG_PROPOSALS[3]),
                                   (("touched",), RG_PROPOSALS[4])], RG_PROPOSALS[5])
    return {"rows": rows, "proposal": proposal, "policies_touched": touched, "sections_without_a_policy": gaps,
            "sections_outside_the_list": outside}


ImpactDraft = draft_model("RegulatoryChangeNote", ROW_COLUMNS, RG_MARKS, RG_PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    def held(record_set, ident, kind, hint):
        return held_record(d(), record_set, ident, kind, hint)

    def written(added: dict, **dates) -> dict:
        return written_out(added, **dates)

    rgc_p = Path(..., description="The rule change's id, for example RGC-5401.")

    def change_of(ident):
        return held("lg_rule_changes", ident, "rule change", "Rule changes are RGC-5401 to RGC-5498.")

    @reg(app, "get", "/rule-changes", "list_rule_changes", "List the rule changes logged",
         "List the rule changes logged by the legal team, each with its title, regulator, the day published, the "
         "in-force date and its sections with their topics. It reads only.")
    def list_rule_changes():
        items = list(d().get("lg_rule_changes", {}).values())
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'rule change')}."}

    @reg(app, "get", "/policy-register", "list_policy_register", "List the policy register",
         "List the company's policies, each with its id, title, owner, topics from the topic list and next review date. "
         "Filters, optional: words (any word of the title or a topic). It reads only.")
    def list_policy_register(words: str | None = Query(None, description="Words to look for.")):
        items = [p for p in d().get("lg_policy_register", {}).values() if any_word(words, p["title"], " ".join(p["topics"]))]
        return {"count": len(items), "items": items, "topic_list": TOPICS,
                "sentence": f"Found {plural(len(items), 'policy', 'policies')}." if items else "No policy held matches."}

    @reg(app, "get", "/regulatory-change-impacts/{change_id}", "get_regulatory_change_impact",
         "Get a rule change with the policies it touches worked out",
         "Read one rule change, whole, in one call: its title, regulator, the day published, the in-force date (or the "
         "words the record gives where none is set) and each section with its topics; the policies of the register it "
         "touches, each with its owner, topics and next review date. Then under added_by_the_company: rule_measures in "
         "the order of the table (In force date; one row for each policy touched, in the register's order; one row for "
         "each section no policy covers; one row for each section whose topic is not on the topic list), each with a "
         "standing in the words of the marks (within 90 days, later, in force, not recorded, touched, no policy, rules "
         "silent), standings_sentence, the policies touched, the sections without a policy, the sections outside the "
         "list and proposal_the_rules_give. Exactly 90 days ahead is within 90 days. A rule change not held answers 404. "
         "It changes no policy.")
    def get_regulatory_change_impact(change_id: str = rgc_p):
        g = change_of(change_id)
        r = rg_check(d(), today(), g)
        return read_answer(g, {"check_drafts": "regulatory change notes"},
                           written({"rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                                    "policies_touched": r["policies_touched"],
                                    "sections_without_a_policy": r["sections_without_a_policy"],
                                    "sections_outside_the_list": r["sections_outside_the_list"]},
                                   published=g["published_on"]),
                           policies=[{**d()["lg_policy_register"][p], "owner": named(d(), d()["lg_policy_register"][p]["owner_id"])}
                                     for p in r["policies_touched"]], logged_by_name=named(d(), g["logged_by"]))

    @reg(app, "get", "/regulatory-change-impacts/{change_id}/reviews", "list_regulatory_change_notes",
         "List the regulatory change notes saved on a rule change",
         "Read every regulatory change note saved on one rule change, oldest first, with version, author, time, rows, "
         "proposal and summary. With none saved the list is empty and a sentence says so. A rule change not held answers "
         "404.")
    def list_regulatory_change_notes(change_id: str = rgc_p):
        g = change_of(change_id)
        return drafts_listing(g.get("check_drafts", []), g["id"], "regulatory change note")

    @reg(app, "post", "/regulatory-change-impacts/{change_id}/reviews", "save_regulatory_change_note",
         "Save a regulatory change note for the general counsel (draft)",
         "Save the impact note of one rule change: the rows in the order of the table, each with the check, what the "
         "records show, the rule and a mark (within 90 days, later, in force, not recorded, touched, no policy, rules "
         "silent), the proposal and an optional summary. A draft kept on the rule change. It changes no policy. Refused "
         "with 422 when a mark or the proposal is not one of the words given; 404 for a rule change not held.")
    def save_regulatory_change_note(body: ImpactDraft, change_id: str = rgc_p):
        g = change_of(change_id)
        return save_draft(st, g, "check_drafts", body, "change_id", g["id"], "Regulatory change note",
                          "No policy was changed.")
