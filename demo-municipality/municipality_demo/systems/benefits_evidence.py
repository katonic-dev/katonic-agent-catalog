"""Benefits, part 2: the raw reads of a hardship assistance application and the sums it turns on. Registered on the
benefits app by benefits.build.

A reader that assesses an application itself reads it here: the application as received with the list of its evidence,
each document's words, and the applicant and each household member as the registry records them, with any vulnerability
flag. The assistance already paid and the eligibility rules with their thresholds and caps are read with the operations
of benefits.py. None of these reads measures a rule. One operation works out the figures: given the application and the
facts read off its evidence, it gives the whole months in the city for each date of residence, each income against the
threshold for the household, each savings figure against the limit, each payment to the household against the 12
months, the cap left for the kind, each evidence's age and whether income evidence is on or after the earliest date, the
applicant's age and the decision due date. It marks no rule.
"""

from __future__ import annotations

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_benefits import CAPS, INCOME, KINDS, OTHER, SAVINGS_CAP, month_year, threshold_for
from ..seed_benefits_evidence import document_of, documents_of
from ..seed_common import add_working_days, days_between, long_date, usd, whole_months_between
from ..seed_registry import identifier_of_number, premises_of, resident_of, vulnerability_of
from .given_text import Figure
from .licensing_inspections import read_date
from .licensing_shared import join, same_date_months_before

MINIMUM_MONTHS = 6


class EvidenceDate(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The document's id, for example HAE-7101-1.")
    dated: str = Field(..., min_length=1, description=(
        "The date the document's words give it: the date paid on a payslip, the last day of a bank statement's period, "
        "the day a tenancy begins, the date of a letter. As 2026-11-06, 6 Nov 2026 or 6 November 2026."))


class ResidenceDate(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the date, for example: the start of the tenancy "
                                                   "HAE-7123-2.")
    since: str = Field(..., min_length=1, description="The date since which the record says the applicant has lived in "
                                                      "the city, as 2026-09-16, 16 Sep 2026 or 16 September 2026.")


class IncomeReading(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the income, for example: the net pay on HAE-7101-1.")
    income_per_month_usd: Figure = Field(..., ge=0, description="The household income per month in USD, as the record gives it.")
    household_size: int | None = Field(None, ge=1, description="The size of the household to set it against. Empty for "
                                                                "the size the application gives.")


class SavingsReading(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the savings, for example: the closing balance on "
                                                   "HAE-7101-4.")
    savings_usd: Figure = Field(..., ge=0, description="The savings in USD, as the record gives them.")


class FiguresAsked(ForgivingModel):
    evidence: list[EvidenceDate] = Field(default_factory=list, description=(
        "Each document of the application with the date its words give it. A document with no date is left out."))
    residence: list[ResidenceDate] = Field(default_factory=list, description=(
        "Other dates of residence a document gives. The registry's date and the date the application gives are always "
        "worked out."))
    incomes: list[IncomeReading] = Field(default_factory=list, description=(
        "Other incomes a document gives. The income on the application is always worked out."))
    savings: list[SavingsReading] = Field(default_factory=list, description=(
        "Other savings a document gives. The savings on the application are always worked out."))


def from_application(iso: str, applied_on: str) -> str:
    """A day against the application date, in words: 10 days before it, or 10 days after it."""
    n = days_between(iso, applied_on)
    return f"{abs(n)} day{'' if abs(n) == 1 else 's'} {'after' if n < 0 else 'before'} the application date"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def application(application_id: str) -> dict:
        a = d().get("bn_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("assistance application", application_id, "The benefits system holds no assistance application "
                                                                       "with that id. Nothing else was looked up and nothing "
                                                                       "was saved.")
        return a

    def kind_words(a: dict) -> str:
        return a["kind"] if a.get("kind") != OTHER else f"other ({a.get('kind_in_own_words')})"

    def resident_row(r: dict) -> dict:
        prem = premises_of(d(), r.get("premises_id"))
        flag = vulnerability_of(d(), r["id"])
        return {"resident_id": r["id"], "name": r.get("name"), "address": r.get("address"),
                "premises_id": r.get("premises_id"),
                "premises_address": f"{prem['address']}, {prem['district']}" if prem else None,
                "date_of_birth": r.get("date_of_birth"), "in_city_since": r.get("in_city_since"),
                "personal_number": (r.get("personal_identifier") or {}).get("id") or identifier_of_number(r["id"]),
                "vulnerability_flag": bool(flag), "vulnerability_reason": (flag or {}).get("reason"),
                "sentence": (f"The registry flags {r['id']} {r.get('name')} as vulnerable: {flag['reason']}." if flag else
                             f"The registry records no vulnerability flag for {r['id']}.")}

    # ------------------------------------------------------------ the application and its evidence
    @reg(app, "get", "/applications/{application_id}/file", "get_assistance_application_file",
         "Get one assistance application as received, with the list of its evidence",
         "Read one hardship assistance application as the applicant sent it: the form (the applicant's resident id, the "
         "household with its size and members, each a resident id or a description, the household income per month and "
         "the savings the applicant declares in USD, the kind and the reason, the amount applied for and the amount "
         "awarded in words, the guardian where named and whether the guardian signed, the date of residence the "
         "applicant gives where there is one, and what the applicant says) and the list of its evidence, each with its id "
         "(HAE- and the application's number and place), its kind of evidence and its title. The words of each document "
         "come with the read of the document, or here with with_text set to true. Nothing is worked out and no rule is "
         "measured: the dates, names and amounts of the evidence are in the documents' words. Saved assessments are not "
         "part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_assistance_application_file(
            application_id: str = Path(..., description="The assistance application's id, for example HAA-7101."),
            with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        docs = [{k: v for k, v in x.items() if k != "application_id" and (with_text or k != "text")}
                for x in documents_of(d(), a)]
        claimed = a.get("residence_claimed_since")
        awarded = a.get("amount_awarded_usd")
        return {"id": a["id"], "status": a["status"], "applied_on": a["applied_on"],
                "applied_written_out": long_date(a["applied_on"]),
                "applicant_resident_id": a.get("applicant_resident_id"),
                "household": a.get("household"), "income_per_month_usd": a.get("income_per_month_usd"),
                "savings_usd": a.get("savings_usd"), "kind": a.get("kind"), "kind_in_own_words": a.get("kind_in_own_words"),
                "kind_in_words": kind_words(a), "reason": a.get("reason"),
                "amount_applied_for": usd(a["amount_applied_for_usd"]),
                "amount_awarded": usd(awarded) if awarded is not None else "none; the benefits officer decides",
                "guardian": a.get("guardian"),
                "residence_claimed_since": claimed,
                "residence_claimed_written_out": month_year(claimed) if claimed else None,
                "applicant_says": a.get("applicant_says", ""), "documents": docs,
                "drafts_on_file": {"eligibility_assessments": len(a.get("assessment_drafts", []))},
                "sentence": (f"{a['id']} as received, with {len(docs)} document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['document']}" for x in docs) + ".")}

    @reg(app, "get", "/evidence-documents/{document_id}", "get_evidence_document",
         "Get the words of one piece of evidence of an assistance application",
         "Read one document of a hardship assistance application, as the applicant sent it: its id, the application it "
         "belongs to, its kind of evidence (income, tenancy or ownership, residence, identity, savings, guardian), its "
         "title (payslip, bank statement, tenancy agreement, identity card, school enrolment letter, letter of the "
         "guardian) and its words as text. The words are the applicant's: the system reads nothing in them. A document id "
         "the system does not hold answers 404 with the id written out.")
    def get_evidence_document(document_id: str = Path(..., description="The document's id, for example HAE-7101-1.")):
        doc = document_of(d(), document_id)
        if doc is None:
            raise not_found("document", document_id, "The benefits system holds no document of an assistance application "
                                                      "with that id. Nothing else was looked up.")
        return doc

    # ------------------------------------------------------------ the registry, raw
    @reg(app, "get", "/resident-records/{resident_id}", "get_resident_record",
         "Get a resident as the registry records them, with any vulnerability flag",
         "Read one resident of the city register as the benefits system reads it: id, name, address, the premises id and "
         "its address, the date of birth, the date since which the registry holds the resident as living in the city, "
         "the personal number, the registry's vulnerability flag (yes or no) with its reason in the registry's own words, "
         "and a sentence on the flag. The flag is a record of the registry, never a judgement. Raw records: no age and no "
         "count of months is worked out here. An id the register does not hold answers 404 with the id written out.")
    def get_resident_record(resident_id: str = Path(..., description="The resident id, for example RES-3186.")):
        r = resident_of(d(), resident_id.strip().upper())
        if r is None:
            raise not_found("resident", resident_id, "The register holds no resident with that id. Nothing else was "
                                                     "looked up.")
        return resident_row(r)

    # ------------------------------------------------------------ the sums
    @reg(app, "post", "/applications/{application_id}/figures", "work_out_assistance_figures",
         "Work out the months, sums, ages and dates of an assistance application (reads only)",
         "Given a hardship assistance application and the facts read off its evidence (each document's date, and any "
         "other date of residence, income or savings a document gives), work out the figures the eligibility rules turn "
         "on. Residence: for the registry's date, the date the application gives and each other date sent, the whole "
         "months on the application date and whether they reach 6. Income: for the application's income and each other "
         "income sent, the threshold for the household size and the difference. Savings: for the application's savings "
         "and each other figure sent, the difference from the limit of USD 3,000.00 (savings of USD 3,000.00 exactly are "
         "not below it). Payments: each payment to a member of the household with the days before the application date, "
         "whether it is of the same kind and whether it falls inside the 12 months. The cap for the kind and what is left "
         "of it after the amount applied for, or that the rules give no cap. Evidence: each document's days before the "
         "application date and its age on the day of the check, and for income evidence whether it is dated on or after "
         "the earliest date allowed. The applicant's age on the application date. The decision due date: 5 working days "
         "after the application date where a member of the household has the registry's vulnerability flag, 15 "
         "otherwise. records_read names the records the sums were drawn from, with each household member's flag. Sums "
         "only: it marks no rule, saves nothing and changes nothing. A document id that is not a document of the "
         "application, or a date it cannot read, is refused with 422. An application id the system does not hold "
         "answers 404.")
    def work_out_assistance_figures(
            application_id: str = Path(..., description="The assistance application's id, for example HAA-7101."),
            body: FiguresAsked | None = Body(None)):
        a = application(application_id)
        body = body or FiguresAsked()
        day, on = today(), a["applied_on"]
        held = {x["document_id"]: x for x in documents_of(d(), a)}
        faults = [f"{x.document_id} is not a document of {a['id']}" for x in body.evidence
                  if x.document_id.strip().upper() not in held]
        dates = {}
        for x in body.evidence:
            iso = read_date(x.dated)
            if iso is None:
                faults.append(f"{x.dated} is not a date the system can read for {x.document_id}")
            dates[x.document_id.strip().upper()] = iso
        others = []
        for x in body.residence:
            iso = read_date(x.since)
            if iso is None:
                faults.append(f"{x.since} is not a date the system can read for {x.by}")
            others.append((x.by.strip(), iso))
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) +
                                ". Nothing was saved.")

        applicant = resident_of(d(), a.get("applicant_resident_id"))
        size = a["household"]["size"]

        # residence
        def residence(of: str, by: str, since: str | None) -> dict:
            if not since:
                return {"of": of, "by": by, "since": None, "whole_months": None, "at_least_6": None,
                        "sentence": f"By {by}, no date is held, so the months cannot be told."}
            months = whole_months_between(since, on)
            return {"of": of, "by": by, "since": since, "since_written_out": long_date(since), "whole_months": months,
                    "at_least_6": months >= MINIMUM_MONTHS,
                    "sentence": (f"By {by}, since {long_date(since)}: {months} whole month{'' if months == 1 else 's'} on "
                                 f"{long_date(on)}, the application date, {'6 or more' if months >= 6 else 'under 6'}.")}

        readings = [residence("registry", f"the registry, {a['applicant_resident_id']}",
                              (applicant or {}).get("in_city_since"))]
        if a.get("residence_claimed_since"):
            readings.append(residence("application", f"the application {a['id']}", a["residence_claimed_since"]))
        readings += [residence("evidence", by, iso) for by, iso in others]

        # income and savings
        def income(by: str, amount: float, people: int) -> dict:
            limit = threshold_for(people)
            diff = round(limit - amount, 2)
            gap = ("equal to the threshold" if diff == 0 else f"{usd(diff)} under the threshold" if diff > 0 else
                   f"{usd(-diff)} over the threshold")
            return {"by": by, "income_per_month_usd": amount, "household_size": people, "threshold_usd": limit,
                    "difference_usd": diff, "at_or_below_the_threshold": diff >= 0,
                    "sentence": f"By {by}, income {usd(amount)} a month for a household of {people}; the threshold is "
                                f"{usd(limit)}: {gap}."}

        incomes = [income(f"the application {a['id']}", a["income_per_month_usd"], size)]
        incomes += [income(x.by.strip(), x.income_per_month_usd, x.household_size or size) for x in body.incomes]

        def savings(by: str, amount: float) -> dict:
            below = amount < SAVINGS_CAP
            return {"by": by, "savings_usd": amount, "limit_usd": SAVINGS_CAP, "under_by_usd": round(SAVINGS_CAP - amount, 2),
                    "below_the_limit": below,
                    "sentence": f"By {by}, savings {usd(amount)}: "
                                + (f"{usd(round(SAVINGS_CAP - amount, 2))} below the limit of {usd(SAVINGS_CAP)}." if below
                                   else f"not below the limit of {usd(SAVINGS_CAP)}.")}

        saved = [savings(f"the application {a['id']}", a["savings_usd"])]
        saved += [savings(x.by.strip(), x.savings_usd) for x in body.savings]

        # payments to the household
        members = [m["resident_id"] for m in a["household"].get("members", []) if m.get("resident_id")]
        start = same_date_months_before(on, 12)
        pays = sorted((p for p in d().get("bn_payments", {}).values() if set(members) & set(p.get("household_resident_ids", []))),
                      key=lambda p: p["paid_on"], reverse=True)
        payments = []
        for p in pays:
            before = days_between(p["paid_on"], on)
            inside = start <= p["paid_on"] <= on
            same = p["kind"] == a["kind"]
            payments.append({"id": p["id"], "kind": p["kind"], "amount_usd": p["amount_usd"], "paid_on": p["paid_on"],
                             "paid_written_out": long_date(p["paid_on"]), "days_before_the_application": before,
                             "same_kind": same, "inside_the_12_months": inside,
                             "sentence": f"{p['id']}, {p['kind']}, {usd(p['amount_usd'])}, paid {long_date(p['paid_on'])}, "
                                         f"{from_application(p['paid_on'], on)}: "
                                         f"{'the same kind' if same else 'another kind'}, "
                                         f"{'inside' if inside else 'after' if before < 0 else 'before'} the 12 months."})

        # the cap
        amount = a["amount_applied_for_usd"]
        if a.get("kind") in CAPS:
            cap = CAPS[a["kind"]]
            left = round(cap - amount, 2)
            cap_part = {"kind": a["kind"], "cap_usd": cap, "amount_applied_for_usd": amount, "cap_left_usd": left,
                        "within_the_cap": left >= 0,
                        "sentence": f"{usd(amount)} applied for against the cap of {usd(cap)} for {a['kind']}: "
                                    + (f"{usd(left)} under the cap." if left >= 0 else f"{usd(-left)} over the cap.")}
        else:
            cap_part = {"kind": a.get("kind_in_own_words") or a.get("kind"), "cap_usd": None, "amount_applied_for_usd": amount,
                        "cap_left_usd": None, "within_the_cap": None,
                        "sentence": f"The rules give no cap for {a.get('kind_in_own_words') or a.get('kind')}: they give "
                                    f"caps only for {join(list(KINDS))}. Amount applied for {usd(amount)}."}

        # the evidence
        earliest = same_date_months_before(on, 3)
        evidence = []
        for ident, iso in dates.items():
            doc = held[ident]
            before = days_between(iso, on)
            is_income = doc["kind"] == INCOME
            item = {"document_id": ident, "document": doc["document"], "kind": doc["kind"], "dated": iso,
                    "dated_written_out": long_date(iso), "days_before_the_application": before,
                    "age_in_days_on_the_day_of_the_check": days_between(iso, day), "income_evidence": is_income,
                    "on_or_after_the_earliest_date": (earliest <= iso <= on) if is_income else None}
            item["sentence"] = (f"{ident}, the {doc['document']}, is dated {long_date(iso)}, "
                                + from_application(iso, on)
                                + ("." if not is_income or before < 0 else
                                   (": on or after " if item["on_or_after_the_earliest_date"] else ": before ")
                                   + f"{long_date(earliest)}, the earliest date income evidence may carry."))
            evidence.append(item)

        # the household, the applicant's age and the decision date
        household = []
        for m in a["household"].get("members", []):
            r = resident_of(d(), m.get("resident_id")) if m.get("resident_id") else None
            household.append({**resident_row(r), "relationship": m.get("relationship")} if r else
                             {"resident_id": None, "described": m.get("described"), "relationship": m.get("relationship"),
                              "vulnerability_flag": False, "sentence": "Not on the register."})
        flagged = [m["resident_id"] for m in household if m.get("vulnerability_flag")]
        age = whole_months_between(applicant["date_of_birth"], on) // 12 if applicant else None
        n = 5 if flagged else 15
        due = add_working_days(on, n)
        why = (f"the fast track, as {join(flagged)} in the household has a vulnerability flag in the registry" if flagged
               else "no member of the household has a vulnerability flag in the registry")
        guardian = (a.get("guardian") or {}).get("resident_id")
        prem = premises_of(d(), (applicant or {}).get("premises_id"))
        return {"application_id": a["id"], "day_of_the_check": long_date(day), "day_of_the_check_iso": day,
                "application_date": on, "application_date_written_out": long_date(on),
                "residence": {"minimum_months": MINIMUM_MONTHS, "readings": readings},
                "income": {"household_size": size, "readings": incomes},
                "savings": {"limit_usd": SAVINGS_CAP, "readings": saved},
                "payments": {"window_months": 12, "window_starts": start, "window_starts_written_out": long_date(start),
                             "items": payments},
                "cap": cap_part,
                "evidence": {"window_months": 3, "earliest_income_date": earliest,
                             "earliest_income_date_written_out": long_date(earliest), "items": evidence},
                "applicant": {"resident_id": a.get("applicant_resident_id"), "age_on_the_application_date": age,
                              "under_18": age is not None and age < 18,
                              "sentence": (f"{a.get('applicant_resident_id')} is aged {age} on the application date."
                                           if age is not None else "The registry holds no date of birth for the applicant.")},
                "decision": {"working_days": n, "fast_track": bool(flagged), "due_date": due,
                             "due_written_out": long_date(due),
                             "sentence": f"The decision is due by {long_date(due)}: {n} working days after the application "
                                         f"date, {long_date(on)}, {why}."},
                "records_read": {"applicant": resident_row(applicant) if applicant else None, "household": household,
                                 "vulnerable_members": flagged, "guardian_resident_id": guardian,
                                 "premises": ({"id": prem["id"], "address": f"{prem['address']}, {prem['district']}"}
                                              if prem else None),
                                 "payments": [p["id"] for p in payments]},
                "sentence": "Sums only, worked out for the application date and the day of the check. No rule is marked "
                            "and nothing was saved."}
