"""Benefits: hardship assistance applications with the household, income, savings and evidence, the eligibility rules
EL-1 to EL-9, and the assistance already paid.

For an application the system measures each rule: whole months in the city on the application date by the registry's
date, the income threshold for the household size and the difference, the savings against the cap, the last payment of
the same kind to the household and the days since it, the cap for the kind and the difference, each evidence's age in days
and the earliest date it may carry, the applicant's age, and the decision due date. Where the rules hold nothing for the
kind, or two records disagree, it says so. Nothing here awards or refuses assistance.

benefits_evidence adds the raw reads a reader assesses an application with: the application with the words of its
evidence, the registry's record of a resident, and the operation that works out the figures without marking a rule.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_benefits import (CAPS, HOME, INCOME, KINDS, OTHER, RESIDENCE, SAVINGS_CAP, THRESHOLDS, month_year,
                             threshold_for)
from ..seed_benefits_evidence import documents_of
from ..seed_common import add_working_days, days_between, long_date, usd, whole_months_between
from ..seed_registry import premises_of, resident_of, vulnerability_of
from . import benefits_evidence
from .benefits_evidence import from_application
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, flat, join, same_date_months_before, words

KEY = "benefits"
TITLE = "Benefits"
LINE = "Hardship assistance applications, the eligibility rules EL-1 to EL-9 and the assistance already paid."

DRAFTS = {"assessment_drafts": "eligibility_assessments"}
MARK = Literal["met", "not met", "missing", "disagree", "rules silent", "does not apply", "recorded"]
PROPOSAL = Literal["for the benefits officer, the rules are met", "back to the applicant for evidence",
                   "for the benefits officer, a rule is not met", "for the benefits officer, the records disagree",
                   "for the team leader, the rules do not cover it"]


def received_only(record: dict) -> dict:
    return {**{k: v for k, v in record.items() if k not in DRAFTS},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in DRAFTS.items()}}


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def _months(n: int) -> str:
    return f"{n} whole month{'' if n == 1 else 's'}"


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The document the words are taken from, by id, for example HAE-7121-1.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from the document.")


class AssessmentRow(ForgivingModel):
    rule: NeededText = Field(..., description=(
        "The rule the row is about, its id and a few words, for example: EL-2 household income. The first row may be the "
        "amount applied for and the amount awarded."))
    what_the_application_shows: NeededText = Field(..., description=(
        "What the application and the records show for the rule, in one line, with the figures and dates as the system gave "
        "them. Where nothing was found, say so in plain words, for example: no tenancy or ownership evidence is held."))
    source: str = Field("-", description="The record the fact comes from, by id: the application, a payment, the resident. A "
                                         "hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "recorded for a row that sets out a record and is no rule, such as the amount applied for or a vulnerable household member with the registry's reason; met when the rule is kept; not met when it is not; missing when evidence is not held or is out of date; disagree "
        "when two records give different facts for the rule and neither is chosen; rules silent when the rules hold nothing "
        "for the case; does not apply when the rule is not for this applicant."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the application's evidence the row rests on, each with the document's id. Each must be "
        "in that document, word for word."))


class EligibilityAssessment(ForgivingModel):
    rows: list[AssessmentRow] = Field(..., min_length=1, description="One row for each rule, in the order of the table.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description=(
        "Numbered questions for the applicant where evidence is missing or a fact is absent. Empty when there is none."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the team leader, the rules do not cover it (a rule is silent); for the benefits "
        "officer, the records disagree; back to the applicant for evidence (EL-6 or EL-7 missing); for the benefits officer, "
        "a rule is not met; for the benefits officer, the rules are met. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the benefits officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The benefits system of the simulated authority. It holds hardship assistance applications with the household (size "
        "and members), the household income per month, the savings, the kind of assistance and the reason as closed codes, "
        "the amount applied for, the amount awarded (none until the benefits officer decides) and each piece of evidence "
        "with its date; the eligibility rules EL-1 to EL-9; and the assistance already paid (PAY-). For each application one "
        "read measures every rule and gives the figures, the dates and a sentence for each, under added_by_the_authority. "
        "The save is a draft for the benefits officer: nothing here awards, refuses or pays assistance."))
    st = ctx.store

    def d() -> dict:
        return st.data

    app_p = Path(..., description="The application's id, for example HAA-7101.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("bn_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("assistance application", application_id, "The benefits system holds no assistance application "
                                                                       "with that id. Nothing else was looked up and nothing "
                                                                       "was saved.")
        return a

    def measure(rule, standing, sentence, source, **facts) -> dict:
        title = d().get("bn_rules", {}).get(rule, {}).get("title")
        return {"rule": rule, "title": title, "standing": standing, "sentence": sentence, "source": source, "facts": facts}

    def household_ids(a: dict) -> list[str]:
        return [m["resident_id"] for m in a.get("household", {}).get("members", []) if m.get("resident_id")]

    def payments_to(a: dict) -> list[dict]:
        ids = set(household_ids(a))
        out = [p for p in d().get("bn_payments", {}).values() if ids & set(p.get("household_resident_ids", []))]
        return sorted(out, key=lambda p: p["paid_on"], reverse=True)

    def kind_words(a: dict) -> str:
        return a["kind"] if a.get("kind") != OTHER else f"other ({a.get('kind_in_own_words')})"

    # ------------------------------------------------------------ the measures
    def el1(a, applicant):
        on = a["applied_on"]
        since = (applicant or {}).get("in_city_since")
        claimed = a.get("residence_claimed_since")
        if not since:
            return measure("EL-1", "missing", f"The registry holds no date since which {a['applicant_resident_id']} has "
                                              "lived in the city, so the months cannot be told.", a["applicant_resident_id"],
                           months_by_registry=None)
        months = whole_months_between(since, on)
        reg_text = (f"By the registry, {a['applicant_resident_id']} has lived in the city since {long_date(since)}: "
                    f"{_months(months)} on {long_date(on)}, the application date")
        if months >= 6:
            exact = ", exactly 6 whole months, which is met" if months == 6 else ""
            return measure("EL-1", "met", f"{reg_text}{exact}.", a["applicant_resident_id"], months_by_registry=months,
                           in_city_since=since)
        if claimed and whole_months_between(claimed, on) >= 6:
            ev = next((e for e in a.get("evidence", []) if e["kind"] == RESIDENCE), None)
            by = f"the application and its {ev['document']} dated {long_date(ev['dated'])}" if ev else "the application"
            claimed_months = whole_months_between(claimed, on)
            return measure("EL-1", "disagree",
                           f"{reg_text}, under 6. By {by}, since {month_year(claimed)}: {_months(claimed_months)}. The two "
                           "records disagree. Neither is chosen.",
                           f"{a['applicant_resident_id']}; {a['id']}", months_by_registry=months,
                           months_by_the_application=claimed_months, in_city_since=since, claimed_since=claimed)
        return measure("EL-1", "not met", f"{reg_text}, under 6.", a["applicant_resident_id"], months_by_registry=months,
                       in_city_since=since)

    def el2(a):
        size = a["household"]["size"]
        limit = threshold_for(size)
        income = a["income_per_month_usd"]
        diff = round(limit - income, 2)
        base = (f"Income {usd(income)} a month for a household of {size}; the threshold is {usd(limit)}")
        if diff == 0:
            return measure("EL-2", "met", f"{base}, difference {usd(0)}. Income equal to the threshold is met.", a["id"],
                           threshold_usd=limit, difference_usd=0.0, under_by_usd=0.0)
        if diff > 0:
            return measure("EL-2", "met", f"{base}: {usd(diff)} under the threshold.", a["id"], threshold_usd=limit,
                           difference_usd=diff, under_by_usd=diff)
        return measure("EL-2", "not met", f"{base}: {usd(-diff)} over the threshold.", a["id"], threshold_usd=limit,
                       difference_usd=diff, over_by_usd=-diff)

    def el3(a):
        s = a["savings_usd"]
        ok = s < SAVINGS_CAP
        tail = ("below the cap of USD 3,000.00" if ok else
                "not below the cap of USD 3,000.00" + (" (savings of USD 3,000.00 exactly are not below)" if s == SAVINGS_CAP
                                                       else ""))
        return measure("EL-3", "met" if ok else "not met", f"Savings {usd(s)}, {tail}.", a["id"], savings_usd=s,
                       cap_usd=SAVINGS_CAP, under_by_usd=round(SAVINGS_CAP - s, 2))

    def el4(a, pays):
        on = a["applied_on"]
        start = same_date_months_before(on, 12)
        later = [p for p in pays if p["paid_on"] > on]
        same = [p for p in pays if p["kind"] == a["kind"] and p not in later]
        other = [p for p in pays if p["kind"] != a["kind"] and p not in later]
        inside = [p for p in same if start <= p["paid_on"]]

        def said(p):
            return (f"{p['id']}, {p['kind']}, {usd(p['amount_usd'])}, paid {long_date(p['paid_on'])}, "
                    f"{from_application(p['paid_on'], on)}")

        window = f"The 12 months start on {long_date(start)}."
        tail = (" " + "; ".join(said(p) for p in other) + (": another kind, which does not count." if len(other) == 1
                                                           else ": other kinds, which do not count.")) if other else ""
        tail += (" " + "; ".join(said(p) for p in later) + ": not before the application, so not counted.") if later else ""
        last = same[0] if same else None
        facts = dict(window_starts=start, last_same_kind=last["id"] if last else None,
                     days_since_last_same_kind=days_between(last["paid_on"], on) if last else None,
                     other_kinds=[p["id"] for p in other])
        if inside:
            return measure("EL-4", "not met", f"{said(inside[0])}, the same kind, inside the 12 months. {window}{tail}",
                           inside[0]["id"], **facts)
        if same:
            return measure("EL-4", "met", f"{said(same[0])}, the same kind, before the 12 months. {window}{tail}",
                           same[0]["id"], **facts)
        if other:
            return measure("EL-4", "met", f"No assistance of the same kind was paid to the household.{tail} {window}",
                           "; ".join(p["id"] for p in other), **facts)
        if later:
            return measure("EL-4", "met", f"No assistance was paid to the household before the application.{tail} {window}",
                           "; ".join(p["id"] for p in later), **facts)
        return measure("EL-4", "met", f"No assistance was ever paid to the household. {window}", a["id"], **facts)

    def el5(a):
        amount = a["amount_applied_for_usd"]
        if a.get("kind") not in CAPS:
            return measure("EL-5", "rules silent",
                           f"The rules give no cap for {a.get('kind_in_own_words') or a.get('kind')}: they give caps only for "
                           f"{join(list(KINDS))}. Amount applied for {usd(amount)}.", a["id"], cap_usd=None)
        cap = CAPS[a["kind"]]
        diff = round(cap - amount, 2)
        if diff >= 0:
            return measure("EL-5", "met", f"{usd(amount)} applied for, {usd(diff)} under the cap of {usd(cap)} for "
                                          f"{a['kind']}.", a["id"], cap_usd=cap, under_by_usd=diff)
        return measure("EL-5", "not met", f"{usd(amount)} applied for, {usd(-diff)} over the cap of {usd(cap)} for "
                                          f"{a['kind']}.", a["id"], cap_usd=cap, over_by_usd=-diff)

    def evidence_measured(a):
        on = a["applied_on"]
        earliest = same_date_months_before(on, 3)
        out = []
        for e in a.get("evidence", []):
            age = days_between(e["dated"], on)
            out.append({**e, "dated_written_out": long_date(e["dated"]), "age_in_days": age,
                        "earliest_date_allowed": earliest if e["kind"] == INCOME else None,
                        "in_date": (earliest <= e["dated"] <= on) if e["kind"] == INCOME else None})
        return out, earliest

    def el6(a, ev, earliest):
        inc = sorted((e for e in ev if e["kind"] == INCOME), key=lambda e: e["dated"], reverse=True)
        floor = f"Income evidence must be dated on or after {long_date(earliest)}."
        if not inc:
            return measure("EL-6", "missing", f"No income evidence is held. {floor}", a["id"], earliest_date=earliest)
        e = inc[0]
        said = f"The {e['document']} is dated {e['dated_written_out']}, {_days(e['age_in_days'])} old on the application date"
        if e["in_date"]:
            return measure("EL-6", "met", f"{said}. {floor}", a["id"], earliest_date=earliest, age_in_days=e["age_in_days"])
        return measure("EL-6", "missing", f"{said}, too old. {floor}", a["id"], earliest_date=earliest,
                       age_in_days=e["age_in_days"])

    def el7(a, applicant, ev):
        home = (applicant or {}).get("premises_id")
        prem = premises_of(d(), home)
        where = f"{prem['address']} ({prem['id']})" if prem else "the applicant's address"
        held = [e for e in ev if e["kind"] == HOME and e.get("address_id") and e["address_id"] == home]
        if held:
            e = held[0]
            whose = (f", in the name of {e['in_name_of']}" if e.get("in_name_of") and
                     e["in_name_of"] != a["applicant_resident_id"] else "")
            return measure("EL-7", "met", f"A {e['document']} for {where} is held{whose}, dated {e['dated_written_out']}.",
                           a["id"], address=where)
        return measure("EL-7", "missing", f"No tenancy agreement or proof of ownership for {where} is held.", a["id"],
                       address=where)

    def el8(a, applicant):
        on = a["applied_on"]
        if not applicant:
            return measure("EL-8", "missing", "The registry holds no date of birth for the applicant.", a["id"], age=None)
        age = whole_months_between(applicant["date_of_birth"], on) // 12
        if age >= 18:
            return measure("EL-8", "does not apply", f"The applicant is aged {age} on the application date.",
                           applicant["id"], age=age)
        g = a.get("guardian") or {}
        if g.get("named") and g.get("signed"):
            return measure("EL-8", "met", f"The applicant is aged {age} on the application date; the guardian "
                                          f"{g['resident_id']} is named and signed the application.",
                           f"{a['id']}; {g['resident_id']}", age=age, guardian=g.get("resident_id"))
        what = "no guardian is named" if not g.get("named") else "the guardian did not sign the application"
        return measure("EL-8", "not met", f"The applicant is aged {age} on the application date and {what}.", a["id"],
                       age=age)

    def el9(a, flagged):
        on = a["applied_on"]
        n = 5 if flagged else 15
        due = add_working_days(on, n)
        why = (f"the fast track, as {join([f['resident_id'] for f in flagged])} in the household has a vulnerability flag in "
               "the registry" if flagged else "no member of the household has a vulnerability flag in the registry")
        return measure("EL-9", "met", f"The decision is due by {long_date(due)}: {n} working days after the application "
                                      f"date, {long_date(on)}, {why}.", a["id"], due_date=due, working_days=n,
                       fast_track=bool(flagged))

    def assessment(a: dict) -> dict:
        applicant = resident_of(d(), a.get("applicant_resident_id"))
        members = []
        for m in a.get("household", {}).get("members", []):
            r = resident_of(d(), m.get("resident_id")) if m.get("resident_id") else None
            flag = vulnerability_of(d(), m.get("resident_id")) if r else None
            members.append({**m, "name": (r or {}).get("name"), "vulnerability": flag,
                            "vulnerability_sentence": (f"The registry flags {flag['resident_id']} {flag['name']} as "
                                                       f"vulnerable: {flag['reason']}." if flag else
                                                       ("The registry records no vulnerability flag." if r else
                                                        "Not on the register."))})
        flagged = [m["vulnerability"] for m in members if m["vulnerability"]]
        pays = payments_to(a)
        ev, earliest = evidence_measured(a)
        measures = [el1(a, applicant), el2(a), el3(a), el4(a, pays), el5(a), el6(a, ev, earliest),
                    el7(a, applicant, ev), el8(a, applicant), el9(a, flagged)]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["rule"])
        needed = []
        if measures[5]["standing"] == "missing":
            needed.append(f"income evidence dated on or after {long_date(earliest)}")
        if measures[6]["standing"] == "missing":
            needed.append(f"a tenancy agreement or proof of ownership for {measures[6]['facts']['address']}")
        age = measures[7]["facts"].get("age")
        awarded = a.get("amount_awarded_usd")
        return {**received_only(a), "added_by_the_authority": {
            "day_of_the_assessment": long_date(st.settings.municipality_today.isoformat()),
            "applied_written_out": long_date(a["applied_on"]),
            "kind_in_words": kind_words(a),
            "applicant": ({"id": applicant["id"], "name": applicant["name"], "address": applicant["address"],
                           "premises_id": applicant.get("premises_id"), "in_city_since": applicant.get("in_city_since"),
                           "date_of_birth": applicant["date_of_birth"]} if applicant else None),
            "applicant_age": age,
            "household_members": members,
            "vulnerable_members": flagged,
            "vulnerability_sentence": (" ".join(f"The registry flags {f['resident_id']} {f['name']} as vulnerable: "
                                                f"{f['reason']}." for f in flagged) if flagged else
                                       "No member of the household has a vulnerability flag in the registry."),
            "payments_to_the_household": [{**p, "paid_written_out": long_date(p["paid_on"]),
                                           "days_before_the_application": days_between(p["paid_on"], a["applied_on"])}
                                          for p in pays],
            "evidence_measured": ev,
            "income_thresholds": {**{f"{k} {'person' if k == 1 else 'people'}": v for k, v in THRESHOLDS.items()},
                                  "each further person": 300.0},
            "amount_applied_for": usd(a["amount_applied_for_usd"]),
            "amount_awarded": (usd(awarded) if awarded is not None else "none; the benefits officer decides"),
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "standings_sentence": "; ".join(f"{s.capitalize()}: {join(r)}" for s, r in by.items()) + ".",
            "evidence_needed": needed,
            "evidence_needed_sentence": (f"Evidence needed: {'; '.join(needed)}." if needed else
                                         "No evidence is missing or out of date."),
            "decision_due": measures[8]["facts"]["due_date"],
            "decision_due_written_out": long_date(measures[8]["facts"]["due_date"]),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/eligibility-rules", "get_eligibility_rules", "Get the eligibility rules EL-1 to EL-9",
         "Read the eligibility rules a hardship assistance application is checked against, EL-1 to EL-9, each with its id, "
         "title and words; the kinds of assistance (help with utility bills; food and essential items; rent arrears; "
         "essential household goods; anything else is held under other), the reasons (financial hardship; loss of income; "
         "disability; emergency), the income thresholds by household size, the savings cap and the cap for each kind. On a "
         "limit: exactly 6 whole months is met; income equal to the threshold is met; savings of USD 3,000.00 exactly are not "
         "below the cap; evidence dated on the same day of the month three months before is in date. It judges no "
         "application.")
    def get_eligibility_rules():
        items = list(d().get("bn_rules", {}).values())
        return listing(items, kinds=list(KINDS) + [OTHER], reasons=["financial hardship", "loss of income", "disability",
                                                                     "emergency"],
                       income_thresholds_usd={str(k): v for k, v in THRESHOLDS.items()}, each_further_person_usd=300.0,
                       savings_cap_usd=SAVINGS_CAP, caps_usd=CAPS, sentence="The eligibility rules are EL-1 to EL-9.")

    @reg(app, "get", "/applications", "list_assistance_applications", "List or search hardship assistance applications",
         "List the hardship assistance applications as received: id, status (submitted, decided, withdrawn), the date "
         "applied, the applicant, the household, the income and savings, the kind and reason, the amount applied for and the "
         "amount awarded (empty until decided). Filters, all optional: status, applicant and words. The words match any word, "
         "never all of them, over the id, the applicant, the kind, the reason and what the applicant says; with no words "
         "everything is listed. A list that finds nothing answers 200 with an empty list and a sentence. Saved assessments "
         "are not listed: drafts_on_file only counts them.")
    def list_assistance_applications(
            status: str | None = Query(None, description="Only applications with this status, for example submitted."),
            applicant_id: str | None = Query(None, description="Only applications from this resident, for example RES-3186."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q or ""))
        items = []
        for a in d().get("bn_applications", {}).values():
            if status and flat(a.get("status")) != flat(status):
                continue
            if applicant_id and a.get("applicant_resident_id") != applicant_id.strip().upper():
                continue
            text = " ".join([a["id"], a.get("applicant_resident_id", ""), a.get("kind", ""), a.get("kind_in_own_words") or "",
                             a.get("reason", ""), a.get("applicant_says", "")])
            if want and not want & set(words(text)):
                continue
            items.append(received_only(a))
        looked = "; ".join(x for x in (f"status {status}" if status else "", f"applicant {applicant_id}" if applicant_id else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every application"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The benefits system holds no assistance application that "
                                        "matches."))

    @reg(app, "get", "/applications/{application_id}", "get_assistance_application",
         "Get one hardship assistance application as received",
         "Read one hardship assistance application as the applicant sent it: id, status, applied_on, the applicant (a "
         "resident id), the household (size and members, each a resident id or a description), the household income per "
         "month and the savings in USD, the kind and the reason (for kind other, the applicant's own words), the amount "
         "applied for, the amount awarded (empty until the benefits officer decides), each piece of evidence with its kind, "
         "document, date and whose name it is in, the guardian where named, any date of residence the applicant gives, and "
         "what the applicant says. Nothing is worked out here: the assessment measures each rule. Saved assessments are not "
         "part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_assistance_application(application_id: str = app_p):
        return received_only(app_or_404(application_id))

    @reg(app, "get", "/applications/{application_id}/assessment", "get_assistance_assessment",
         "Get one application with every eligibility rule measured",
         "Read one hardship assistance application whole, in one call, with each of EL-1 to EL-9 measured. First the "
         "application as received. Then, under added_by_the_authority: the applicant from the registry with the date since "
         "which the registry holds them as living in the city and the applicant's age; each household member with any "
         "vulnerability flag and the registry's reason; the assistance already paid to the household with the days before "
         "the application date; each evidence with its age in days and, for income evidence, the earliest date it may carry; "
         "the amount applied for and the amount awarded (none until the benefits officer decides); and rule_measures, one for "
         "each rule with a standing in the words of the marks (met, not met, missing, disagree, rules silent, does not "
         "apply), a sentence, a source and the facts it turns on. On a limit: exactly 6 whole months is met; income equal to "
         "the threshold is met; savings of USD 3,000.00 exactly are not below the cap; a payment of the same kind on or after "
         "the same date 12 months before the application date counts, and a payment of another kind never counts; income "
         "evidence dated on or after the same day of the month three months before is in date. EL-1 stands as disagree when "
         "the registry's date gives under 6 months and the application's own date gives 6 or more; EL-5 stands as rules "
         "silent for a kind with no cap. EL-6 or EL-7 stand as missing when evidence is out of date or not held, and "
         "evidence_needed lists what to ask for. EL-9 gives the decision due date: 5 working days on the fast track (a member "
         "of the household with a vulnerability flag), 15 otherwise. It awards nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_assistance_assessment(application_id: str = app_p):
        return assessment(app_or_404(application_id))

    @reg(app, "get", "/applications/{application_id}/assessments", "list_eligibility_assessments",
         "List the assessments saved on an application",
         "Read every eligibility assessment saved on one application, oldest first, each with its version number, who wrote "
         "it and when, its rows (rule, what the application shows, source, mark), its questions for the applicant, its "
         "proposal and its summary. A saved assessment is a proposal for the benefits officer, not a decision. With none saved "
         "the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_eligibility_assessments(application_id: str = app_p):
        a = app_or_404(application_id)
        items = a.get("assessment_drafts", [])
        return listing(items, application_id=a["id"], sentence=(
            f"{len(items)} saved assessment{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No eligibility assessment is saved on {a['id']}."))

    @reg(app, "post", "/applications/{application_id}/assessments", "save_eligibility_assessment",
         "Save an eligibility assessment for the benefits officer (draft)",
         "Save the eligibility assessment of one application: one row for each rule, each with what the application shows, "
         "the source and a mark (met, not met, missing, disagree, rules silent, does not apply), any numbered questions for "
         "the applicant, the proposal (for the benefits officer, the rules are met; back to the applicant for evidence; for "
         "the benefits officer, a rule is not met; for the benefits officer, the records disagree; for the team leader, the "
         "rules do not cover it) and an optional summary. A row may carry the words of the application's evidence it rests "
         "on (quotes, each with the document's id). This is a draft: stored with who wrote it, a time and a version "
         "number, earlier versions kept. It changes nothing else: the application's status and the amount awarded stay as "
         "they were, and nothing is awarded or paid. Refused with 422, and nothing saved, when a mark or the proposal is not "
         "one of the words above, no row is sent, or a quote is not in the document it names. An id the system does not "
         "hold answers 404 and nothing is saved.")
    def save_eligibility_assessment(body: EligibilityAssessment, application_id: str = app_p):
        a = app_or_404(application_id)
        texts = {x["document_id"]: " ".join(x["text"].split()) for x in documents_of(d(), a)}
        wrong = [f"{q.source} is not a document of {a['id']}" if q.source.strip().upper() not in texts else
                 f"the words given for {q.source.strip().upper()} are not in it"
                 for r in body.rows for q in r.quotes
                 if q.source.strip().upper() not in texts
                 or not quoted_in(q.words, texts[q.source.strip().upper()])]
        if wrong:
            raise HTTPException(422, "The assessment was not saved: " + "; ".join(dict.fromkeys(wrong)) +
                                ". Nothing was saved.")
        rows = [{k: v for k, v in r.model_dump().items() if k != "quotes" or v} for r in body.rows]
        v = st.add_draft(a, "assessment_drafts", {"application_id": a["id"], "rows": rows,
                                                  "questions_for_the_applicant": body.questions_for_the_applicant,
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": (f"Assessment version {v['version']} is saved on {a['id']} as a draft. The application itself is "
                            "unchanged and nothing was awarded.")}

    @reg(app, "get", "/payments", "list_assistance_payments", "List the assistance already paid",
         "List the assistance payments: id, the application it was paid under (empty when it is older than the applications "
         "this system keeps), the resident paid, the household it was paid to, the kind, the amount in USD and the date "
         "paid. One filter, optional: a resident, matching any payment to a household the resident belongs to. A list that "
         "finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_assistance_payments(resident_id: str | None = Query(None, description="A resident id, for example RES-3183.")):
        want = resident_id.strip().upper() if resident_id else ""
        items = [{**p, "paid_written_out": long_date(p["paid_on"])} for p in d().get("bn_payments", {}).values()
                 if not want or want in p.get("household_resident_ids", [])]
        looked = f"resident {want}" if want else "every payment"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The benefits system holds no payment that matches."))

    @reg(app, "get", "/payments/{payment_id}", "get_assistance_payment", "Get one assistance payment",
         "Read one assistance payment: id, the application, the resident paid, the household, the kind, the amount in USD and "
         "the date paid, written out. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_assistance_payment(payment_id: str = Path(..., description="The payment's id, for example PAY-7203.")):
        p = d().get("bn_payments", {}).get(payment_id.strip().upper())
        if p is None:
            raise not_found("assistance payment", payment_id, "The benefits system holds no payment with that id.")
        return {**p, "paid_written_out": long_date(p["paid_on"])}

    benefits_evidence.register(app, ctx)
    return app
