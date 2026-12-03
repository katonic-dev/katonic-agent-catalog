"""Housing: applications to join the social housing register, the eligibility and priority rules HR-1 to HR-6, the
income limits, the savings cap and the bedroom standard.

For an application the system measures each rule: whole months in the city on the application date by the registry's
date, the income against the limit for the household size, the savings against the cap, the proof held, and the proof of
the priority claimed, with the bedrooms the household needs by the bedroom standard against the bedrooms it has. It works
out the priority band and lists the proof still needed. Nothing here accepts, refuses or places an applicant.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import long_date, usd, whole_months_between
from ..seed_housing import (ADDRESS, BEDROOM_STANDARD, HOMELESS, IDENTITY, INCOME_LIMITS, LOCAL_MONTHS, MEDICAL,
                            MEDICAL_PROOF, NONE, NOTICE, OVERCROWDED, SAVINGS_CAP)
from ..seed_registry import resident_of
from .licensing_shared import clean_proposal, flat, received_only
from .review_shared import measure, plural, standings_sentence

KEY = "housing"
TITLE = "Housing"
LINE = ("Applications to the social housing register, the eligibility and priority rules HR-1 to HR-6, the income limits, "
        "the savings cap and the bedroom standard.")

DRAFTS = {"check_drafts": "housing_application_checks"}
MARK = Literal["recorded", "met", "not met", "missing", "cannot tell", "does not apply"]
PROPOSAL = Literal["for the housing officer, the rules are met", "back to the applicant for proof",
                   "for the housing officer, a rule is not met", "for the housing officer, the records cannot settle a rule"]


def income_limit(size: int) -> float:
    return INCOME_LIMITS[min(max(1, size), 4)]


def bedrooms_needed(members: list[dict]) -> int:
    adults = [m for m in members if m["age"] >= 18]
    couple = any(m["relationship"] == "partner" for m in adults)
    children = len(members) - len(adults)
    return 1 + (len(adults) - (2 if couple else 1)) + (children + 1) // 2


class CheckRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="The rule the row is about, its id and title, or the priority band.")
    what_the_application_shows: str = Field(..., min_length=1, description="What the application and the records show, in one line.")
    source: str = Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")
    mark: MARK = Field(..., description="recorded for the priority band; otherwise the rule's standing: met, not met, "
                                        "missing, cannot tell or does not apply.")


class HousingApplicationCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="The rows of the table, in order.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description=(
        "Numbered requests for the proof still needed. Empty when there is none."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the housing officer, the records cannot settle a rule; for the housing officer, a "
        "rule is not met; back to the applicant for proof; for the housing officer, the rules are met. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the housing officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The housing system of the simulated authority. It holds applications to join the social housing register (HRA-) "
        "with the applicant (a resident of the registry), the household, the income, the savings, the bedrooms of the "
        "current home, the priority claimed and each piece of proof with its date; and the rules HR-1 to HR-6. One read "
        "measures every rule, works out the priority band and lists the proof still needed. The save is a draft for the "
        "housing officer: nothing here accepts, refuses or places an applicant."))
    st = ctx.store

    def d() -> dict:
        return st.data

    app_p = Path(..., description="The application's id, for example HRA-4301.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("hs_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("housing application", application_id, "The housing system holds no housing application with "
                                                                    "that id. Nothing else was looked up and nothing was saved.")
        return a

    def m(rule, standing, sentence, source, **facts):
        return measure(d().get("hs_rules", {}), rule, standing, sentence, source, **facts)

    def held(a, kind):
        return next((p for p in a["proof"] if p["kind"] == kind), None)

    def hr1(a, applicant):
        since = (applicant or {}).get("in_city_since")
        who = a["applicant_resident_id"]
        if not since:
            return m("HR-1", "cannot tell", f"The registry holds no date since which {who} has lived in the city, so the "
                                            "months cannot be told.", who, months=None)
        n = whole_months_between(since, a["applied_on"])
        base = (f"By the registry, {who} has lived in the city since {long_date(since)}: {n} whole months on "
                f"{long_date(a['applied_on'])}, the application date")
        if n >= LOCAL_MONTHS:
            exact = ", exactly 24 whole months, which is met" if n == LOCAL_MONTHS else ""
            return m("HR-1", "met", f"{base}{exact}.", who, months=n)
        return m("HR-1", "not met", f"{base}, under 24.", who, months=n)

    def hr2(a):
        size, income = a["household"]["size"], a["income_per_month_usd"]
        limit = income_limit(size)
        diff = round(limit - income, 2)
        base = f"Income {usd(income)} a month for a household of {size}; the limit is {usd(limit)}"
        if diff == 0:
            return m("HR-2", "met", f"{base}, difference {usd(0)}. Income equal to the limit is met.", a["id"])
        if diff > 0:
            return m("HR-2", "met", f"{base}: {usd(diff)} under the limit.", a["id"])
        return m("HR-2", "not met", f"{base}: {usd(-diff)} over the limit.", a["id"])

    def hr3(a):
        s = a["savings_usd"]
        ok = s < SAVINGS_CAP
        return m("HR-3", "met" if ok else "not met",
                 f"Savings {usd(s)}, {'below' if ok else 'not below'} the cap of {usd(SAVINGS_CAP)}.", a["id"])

    def proof_rule(a, rule, kind, words):
        p = held(a, kind)
        if p:
            article = "An" if p["document"][:1] in "aeiou" else "A"
            return m(rule, "met", f"{article} {p['document']} dated {long_date(p['dated'])} is held as {kind}.", a["id"])
        return m(rule, "missing", f"No {words} is held.", a["id"])

    def hr6(a, need):
        claimed = a["priority_claimed"]
        if claimed == NONE:
            return m("HR-6", "does not apply", "No priority is claimed.", a["id"])
        if claimed == OVERCROWDED:
            short = need - a["bedrooms_now"]
            base = (f"Overcrowding is claimed. By the bedroom standard the household of {a['household']['size']} needs "
                    f"{plural(need, 'bedroom')} and the current home has {a['bedrooms_now']}")
            if short > 0:
                return m("HR-6", "met", f"{base}: {plural(short, 'bedroom')} short.", a["id"], short=short)
            return m("HR-6", "not met", f"{base}: none short.", a["id"], short=0)
        kind = NOTICE if claimed == HOMELESS else MEDICAL_PROOF
        p = held(a, kind)
        if p:
            return m("HR-6", "met", f"{claimed[0].upper()}{claimed[1:]} is claimed, and a {p['document']} dated "
                                    f"{long_date(p['dated'])} is held.", a["id"])
        return m("HR-6", "missing", f"{claimed[0].upper()}{claimed[1:]} is claimed, and no {kind.removeprefix('a ')} is held.", a["id"])

    def band(a, hr6m):
        claimed = a["priority_claimed"]
        if claimed == HOMELESS and hr6m["standing"] == "met":
            return "A", "Band A: homelessness, with a notice to quit held."
        if claimed in (OVERCROWDED, MEDICAL) and hr6m["standing"] == "met":
            return "B", f"Band B: {claimed}, with the proof the rules ask for."
        if claimed == NONE:
            return "C", "Band C: no priority is claimed."
        return "C", f"Band C until the proof of {claimed} is held or found."

    def check(a: dict) -> dict:
        applicant = resident_of(d(), a["applicant_resident_id"])
        need = bedrooms_needed(a["household"]["members"])
        measures = [hr1(a, applicant), hr2(a), hr3(a), proof_rule(a, "HR-4", IDENTITY, "proof of identity"),
                    proof_rule(a, "HR-5", ADDRESS, "proof of current address"), hr6(a, need)]
        letter, band_sentence = band(a, measures[5])
        needed = []
        if measures[3]["standing"] == "missing":
            needed.append("proof of the applicant's identity")
        if measures[4]["standing"] == "missing":
            needed.append("proof of the household's current address")
        if measures[5]["standing"] == "missing":
            needed.append(NOTICE if a["priority_claimed"] == HOMELESS else MEDICAL_PROOF)
        return {**received_only(a, DRAFTS), "added_by_the_authority": {
            "day_of_the_check": long_date(st.settings.municipality_today.isoformat()),
            "applied_written_out": long_date(a["applied_on"]),
            "applicant_on_the_register": applicant is not None,
            "bedrooms_needed": need,
            "bedroom_standard": BEDROOM_STANDARD,
            "priority_band": letter,
            "band_sentence": band_sentence,
            "rule_measures": measures,
            "standing_by_rule": {x["rule"]: x["standing"] for x in measures},
            "standings_sentence": standings_sentence(measures),
            "proof_needed": needed,
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/housing-rules", "get_housing_rules", "Get the housing register rules HR-1 to HR-6",
         "Read the rules an application to the social housing register is checked against, HR-1 to HR-6, each with its id, "
         "title and words; the income limits by household size; the savings cap of USD 16,000.00; and the bedroom standard. "
         "On a limit: exactly 24 whole months is met; income equal to the limit is met; savings of USD 16,000.00 exactly are "
         "not below the cap. It judges no application.")
    def get_housing_rules():
        return listing(list(d().get("hs_rules", {}).values()), income_limits_usd={str(k): v for k, v in INCOME_LIMITS.items()},
                       savings_cap_usd=SAVINGS_CAP, bedroom_standard=BEDROOM_STANDARD,
                       sentence="The housing register rules are HR-1 to HR-6.")

    @reg(app, "get", "/applications", "list_housing_applications", "List housing applications",
         "List the applications to the social housing register as received: id, status, the date applied, the applicant, "
         "the household, the income, the savings, the bedrooms of the current home, the priority claimed and the proof. One "
         "filter, optional: status. A list that finds nothing answers 200 with an empty list and a sentence. Saved checks are "
         "not listed: drafts_on_file only counts them.")
    def list_housing_applications(status: str | None = Query(None, description="Only applications with this status.")):
        items = [received_only(a, DRAFTS) for a in d().get("hs_applications", {}).values()
                 if not status or flat(a["status"]) == flat(status)]
        return listing(items, sentence=f"Found {len(items)}." if items else "The housing system holds no application that matches.")

    @reg(app, "get", "/applications/{application_id}", "get_housing_application", "Get one housing application as received",
         "Read one application to the social housing register as the applicant sent it: id, status, the date applied, the "
         "applicant (a resident id), the household with each member's relationship and age, the income per month and the "
         "savings in USD, the bedrooms of the current home, the priority claimed, each piece of proof with its kind, document "
         "and date, and what the applicant says. Nothing is worked out here: the check measures each rule. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_housing_application(application_id: str = app_p):
        return received_only(app_or_404(application_id), DRAFTS)

    @reg(app, "get", "/applications/{application_id}/check", "get_housing_application_check",
         "Get one housing application with every rule measured",
         "Read one application to the social housing register whole, in one call, with each of HR-1 to HR-6 measured. First "
         "the application as received. Then, under added_by_the_authority: the date applied written out, whether the "
         "applicant is on the registry, the bedrooms the household needs by the bedroom standard, the priority band (A, B or "
         "C) with a sentence, and rule_measures, one for each rule with a standing (met, not met, missing, cannot tell, does "
         "not apply), a sentence, a source and the facts. HR-1 stands as cannot tell where the registry holds no date since "
         "which the applicant has lived in the city. proof_needed lists the proof to ask the applicant for. It accepts "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_housing_application_check(application_id: str = app_p):
        return check(app_or_404(application_id))

    @reg(app, "get", "/applications/{application_id}/checks", "list_housing_application_checks",
         "List the checks saved on a housing application",
         "Read every check saved on one application, oldest first, each with its version number, who wrote it and when, its "
         "rows (rule, what the application shows, source, mark), its questions for the applicant, its proposal and its "
         "summary. A saved check is a draft for the housing officer, not a decision. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_housing_application_checks(application_id: str = app_p):
        a = app_or_404(application_id)
        items = a.get("check_drafts", [])
        return listing(items, application_id=a["id"], sentence=(
            f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No check is saved on {a['id']}."))

    @reg(app, "post", "/applications/{application_id}/checks", "save_housing_application_check",
         "Save a check of a housing application for the housing officer (draft)",
         "Save the check of one application to the social housing register: the priority band and one row for each rule, "
         "each with what the application shows, the source and a mark (recorded, met, not met, missing, cannot tell, does "
         "not apply), any numbered questions for the applicant, the proposal (for the housing officer, the rules are met; "
         "back to the applicant for proof; for the housing officer, a rule is not met; for the housing officer, the records "
         "cannot settle a rule) and an optional summary. This is a draft: stored with who wrote it, a time and a version "
         "number, earlier versions kept. It changes nothing else: the application stays as it was. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the system does "
         "not hold answers 404 and nothing is saved.")
    def save_housing_application_check(body: HousingApplicationCheck, application_id: str = app_p):
        a = app_or_404(application_id)
        v = st.add_draft(a, "check_drafts", {"application_id": a["id"], "rows": [r.model_dump() for r in body.rows],
                                              "questions_for_the_applicant": body.questions_for_the_applicant,
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": (f"Check version {v['version']} is saved on {a['id']} as a draft. The application itself is "
                            "unchanged and no one was accepted, refused or placed.")}

    return app
