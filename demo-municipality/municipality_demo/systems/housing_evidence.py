"""Housing, part 2: the raw reads of an application to the social housing register and the sums it turns on. Registered
on the housing app by housing.build.

A reader that checks an application itself reads it here: the application as received with the list of its documents,
the words of the application form and of each piece of proof, the allocation rules as text, the applicant as the
registry records them with any vulnerability flag, and the applicant's earlier applications to the register. None of
these reads measures a rule. One operation works out the figures: given the facts read off the documents (the household
with each member's date of birth, the income lines, the dates of residence or of work, the dates a notice ends and the
needs found), it gives each member's age on the day of the check, the bedrooms the bedroom standard gives the household,
each income against the limit, the whole months and years of local connection, the days to the end of each notice and
the band the rules' table gives for each need, each with its conditions as the rules word them. It marks no rule.
"""

from __future__ import annotations

from datetime import date

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, usd, whole_months_between
from ..seed_housing import (BEDROOM_STANDARD, HOMELESS, LOCAL_MONTHS, MEDICAL, MEDICAL_PROOF, NONE, NOTICE, OVERCROWDED,
                            SAVINGS_CAP)
from ..seed_housing_evidence import ALLOCATION_RULES, NOTICE_DAYS, document_of, documents_of, members_of
from ..seed_registry import premises_of, resident_of, vulnerability_of
from .given_text import Figure
from .licensing_inspections import read_date
from .review_shared import plural

PER = {"month": 1.0, "week": 52 / 12, "2 weeks": 26 / 12, "4 weeks": 13 / 12, "year": 1 / 12}
PER_WORDS = {"month": "a month", "week": "a week", "2 weeks": "every 2 weeks", "4 weeks": "every 4 weeks",
             "year": "a year"}
NEEDS = (HOMELESS, OVERCROWDED, MEDICAL)
TABLE = {HOMELESS: ("A", "homelessness, backed by a notice to quit that ends within 56 days of the day of the check"),
         OVERCROWDED: ("B", "overcrowding by at least one bedroom by the bedroom standard"),
         MEDICAL: ("B", "a medical need, backed by medical evidence: a medical evidence form, or a letter from a doctor "
                        "or another health professional")}
PARTNERS = ("partner", "wife", "husband", "spouse")


class MemberRead(ForgivingModel):
    name: str = Field(..., min_length=1, description="The person's name, as the document writes it.")
    relationship: str = Field("", description="The person's relationship to the applicant, for example partner, child, "
                                              "mother, or applicant for the applicant.")
    born: str | None = Field(None, description="The date of birth as the document writes it, as 2026-11-06, 6 Nov 2026 "
                                               "or 6 November 2026. Empty when no document gives it.")
    by: str = Field("", description="Which document gives the person, for example: the household list of HRD-4301-1.")


class IncomeLine(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which document gives the income, for example: the net pay of "
                                                   "HRD-4301-4, paid 10 Nov 2026.")
    amount_usd: Figure = Field(..., ge=0, description="The amount in USD, as the document gives it.")
    per: str = Field("month", description="How often it is paid: month, week, 2 weeks, 4 weeks or year.")


class ConnectionDate(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which document gives the date, for example: the employer's letter "
                                                   "HRD-4325-5.")
    since: str = Field(..., min_length=1, description="The date since which the document says the applicant has lived "
                                                      "or worked in the place, as 2023-03-02, 2 Mar 2023 or 2 March 2023.")
    of: str = Field("residence", description="residence for a date of living in the city; work for a date of work.")


class NoticeDate(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which document gives the date, for example: the notice to quit "
                                                   "HRD-4304-4.")
    ends: str = Field(..., min_length=1, description="The date the home must be left by, as 2026-12-19, 19 Dec 2026 or "
                                                     "19 December 2026.")


class NeedFound(ForgivingModel):
    need: str = Field(..., min_length=1, description="The need found: homelessness, overcrowding or a medical need.")
    by: str = Field(..., min_length=1, description="The id of the document that shows the need, for example HRD-4304-4.")


class HousingFiguresAsked(ForgivingModel):
    members: list[MemberRead] = Field(default_factory=list, description=(
        "Every person the documents show will live in the new home, the applicant first. The household the form lists "
        "is always worked out; these give the household as read."))
    incomes: list[IncomeLine] = Field(default_factory=list, description=(
        "Each income a document gives. The income on the form is always worked out."))
    residence: list[ConnectionDate] = Field(default_factory=list, description=(
        "Each other date of living or working in the city a document gives. The registry's date is always worked out."))
    notices: list[NoticeDate] = Field(default_factory=list, description="Each date a document gives for leaving the home.")
    needs: list[NeedFound] = Field(default_factory=list, description=(
        "Each need for priority the documents show, with the document that shows it."))


def per_of(text: str) -> str | None:
    """month, week, 2 weeks, 4 weeks or year from the words a document or a caller uses; None when it is none of them."""
    t = " ".join(str(text or "").lower().replace("-", " ").split())
    if any(w in t for w in ("two weeks", "2 weeks", "fortnight")):
        return "2 weeks"
    if any(w in t for w in ("four weeks", "4 weeks")):
        return "4 weeks"
    for word, per in (("week", "week"), ("month", "month"), ("year", "year"), ("annual", "year")):
        if word in t:
            return per
    return None


def age_on(born: str, day: str) -> int:
    b, d = date.fromisoformat(born), date.fromisoformat(day)
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))


def register(app, ctx: Ctx) -> None:
    from .housing import bedrooms_needed, income_limit  # housing registers this module, so the import waits for it

    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.municipality_today

    def application(application_id: str) -> dict:
        a = d().get("hs_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("housing application", application_id, "The housing system holds no housing application with "
                                                                    "that id. Nothing else was looked up and nothing was "
                                                                    "saved.")
        return a

    def earlier_of(resident_id: str) -> list[dict]:
        rows = sorted((e for e in d().get("hs_earlier", {}).values() if e["applicant_resident_id"] == resident_id),
                      key=lambda e: e["applied_on"])
        return [{**e, "applied_written_out": long_date(e["applied_on"]), "closed_written_out": long_date(e["closed_on"]),
                 "sentence": f"{e['id']}, applied {long_date(e['applied_on'])}, a household of {e['household_size']}, "
                             f"priority claimed {e['priority_claimed']}: {e['outcome']}, {long_date(e['closed_on'])}."}
                for e in rows]

    def resident_row(r: dict) -> dict:
        prem = premises_of(d(), r.get("premises_id"))
        flag = vulnerability_of(d(), r["id"])
        return {"resident_id": r["id"], "name": r.get("name"), "address": r.get("address"),
                "premises_id": r.get("premises_id"),
                "premises_address": f"{prem['address']}, {prem['district']}" if prem else None,
                "date_of_birth": r.get("date_of_birth"), "in_city_since": r.get("in_city_since"),
                "vulnerability_flag": bool(flag), "vulnerability_reason": (flag or {}).get("reason"),
                "sentence": (f"The registry flags {r['id']} as vulnerable: {flag['reason']}." if flag else
                             f"The registry records no vulnerability flag for {r['id']}.")}

    # ------------------------------------------------------------ the application and its documents
    @reg(app, "get", "/applications/{application_id}/file", "get_housing_application_file",
         "Get one housing application as received, with the list of its documents",
         "Read one application to the social housing register as the applicant sent it: the applicant's resident id, the "
         "household the form lists (each member's name, relationship and date of birth), the household income per month "
         "and the savings the applicant declares in USD, the bedrooms of the current home, the priority claimed, and the "
         "list of its documents, each with its id (HRD- and the application's number and place; place 1 is the "
         "application form), its kind of proof and its title. The words of each document come with the read of the "
         "document, or here with with_text set to true. The form's own answers, in the applicant's words, are in the "
         "words of the application form. Nothing is worked out and no rule is measured. Saved checks are not part of "
         "this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_housing_application_file(
            application_id: str = Path(..., description="The housing application's id, for example HRA-4301."),
            with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        docs = [{k: v for k, v in x.items() if k != "application_id" and (with_text or k != "text")}
                for x in documents_of(today(), d(), a)]
        members = members_of(today(), d(), a)
        return {"id": a["id"], "status": a["status"], "applied_on": a["applied_on"],
                "applied_written_out": long_date(a["applied_on"]),
                "applicant_resident_id": a["applicant_resident_id"],
                "household": {"size": a["household"]["size"], "members": members},
                "income_per_month_usd": a["income_per_month_usd"], "savings_usd": a["savings_usd"],
                "bedrooms_now": a["bedrooms_now"], "priority_claimed": a["priority_claimed"],
                "documents": docs, "drafts_on_file": {"housing_application_checks": len(a.get("check_drafts", []))},
                "sentence": (f"{a['id']} as received, with {len(docs)} documents: "
                             + "; ".join(f"{x['document_id']} {x['document']}" for x in docs) + ".")}

    @reg(app, "get", "/documents/{document_id}", "get_housing_document",
         "Get the words of one document of a housing application",
         "Read one document of an application to the social housing register, as the applicant sent it: its id, the "
         "application it belongs to, its kind of proof (the application form, proof of identity, proof of current "
         "address, proof of income, a notice to quit, a medical evidence form, proof of local connection), its title and "
         "its words as text. The words are the applicant's and their writers': the system reads nothing in them. A "
         "document id the system does not hold answers 404 with the id written out.")
    def get_housing_document(document_id: str = Path(..., description="The document's id, for example HRD-4301-1.")):
        doc = document_of(today(), d(), document_id)
        if doc is None:
            raise not_found("document", document_id, "The housing system holds no document of a housing application with "
                                                      "that id. Nothing else was looked up.")
        return doc

    @reg(app, "get", "/allocation-rules", "get_housing_allocation_rules", "Get the housing allocation rules as text",
         "Read the allocation rules of the social housing register, whole, as the authority publishes them: the rules HR-1 "
         "to HR-6 with what counts for each (local connection by residence or by work in the city, the income limits by "
         "household size and how pay that is not monthly is counted, the savings cap, the proof of identity, of address "
         "and of each priority), the bedroom standard, the band table A to C with the conditions of each band, and what "
         "is not part of the check. It judges no application.")
    def get_housing_allocation_rules():
        return {"title": "The housing allocation rules", "rules": ["HR-1", "HR-2", "HR-3", "HR-4", "HR-5", "HR-6"],
                "text": ALLOCATION_RULES}

    # ------------------------------------------------------------ the registry and earlier applications, raw
    @reg(app, "get", "/applicant-records/{resident_id}", "get_housing_applicant_record",
         "Get an applicant as the registry records them, with any vulnerability flag",
         "Read one resident of the city register as the housing system reads it: id, name, address, the premises id and "
         "its address, the date of birth, the date since which the registry holds the resident as living in the city, the "
         "registry's vulnerability flag (yes or no) with its reason in the registry's own words, and a sentence on the "
         "flag. The flag is a record of the registry, never a judgement. Raw records: no age and no count of months is "
         "worked out here. An id the register does not hold answers 404 with the id written out.")
    def get_housing_applicant_record(resident_id: str = Path(..., description="The resident id, for example RES-3190.")):
        r = resident_of(d(), resident_id.strip().upper())
        if r is None:
            raise not_found("resident", resident_id, "The register holds no resident with that id. Nothing else was "
                                                     "looked up.")
        return resident_row(r)

    @reg(app, "get", "/applicant-records/{resident_id}/earlier-applications", "list_earlier_housing_applications",
         "List a resident's earlier applications to the housing register",
         "Read the applications to the social housing register a resident made before, oldest first, each with its id, "
         "the date applied, the household size, the priority claimed, how it ended in the housing officer's words and "
         "when. Applications still open are not listed. With none, the list is empty and a sentence says so. An id the "
         "register does not hold answers 404 with the id written out.")
    def list_earlier_housing_applications(
            resident_id: str = Path(..., description="The resident id, for example RES-3190.")):
        rid = resident_id.strip().upper()
        if resident_of(d(), rid) is None:
            raise not_found("resident", resident_id, "The register holds no resident with that id. Nothing else was "
                                                     "looked up.")
        items = earlier_of(rid)
        return listing(items, resident_id=rid, sentence=(
            f"{plural(len(items), 'earlier application')} by {rid}." if items else
            f"The housing system holds no earlier application by {rid}."))

    # ------------------------------------------------------------ the sums
    @reg(app, "post", "/applications/{application_id}/figures", "work_out_housing_figures",
         "Work out the ages, bedrooms, sums, months, days and band of a housing application (reads only)",
         "Given an application to the social housing register and the facts read off its documents, work out the figures "
         "the allocation rules turn on. The household: for the household the form lists and for the household as read "
         "(members sent), each member's age on the day of the check, the bedrooms the bedroom standard gives and the "
         "bedrooms short of the current home. Income: the form's income against the limit for the household size the form "
         "lists and, where the household as read is of another size, for that size too; each income line sent, counted "
         "as a month (weekly pay times 52 divided by 12, every 2 weeks times 26 divided by 12, every 4 weeks times 13 "
         "divided by 12), against the limit. Savings against the cap of USD 16,000.00. Local connection: for the "
         "registry's date and each date of living or working in the city sent, the whole months and years on the "
         "application date and whether they reach 24. Notices: for each date sent, the days from the day of the check to "
         "it and whether it falls within 56 days. The band: for each need sent, the band the rules' table gives with its "
         "conditions as the rules word them and whether they hold, and the band of the household. records_read names the "
         "applicant as the registry records them with any vulnerability flag, the earlier applications and the documents. "
         "Sums and table look-ups only: it marks no rule, bands no one, saves nothing and changes nothing. A need that is "
         "none of homelessness, overcrowding or a medical need, a document that is not one of the application's, a "
         "frequency or a date it cannot read is refused with 422. An application id the system does not hold answers 404.")
    def work_out_housing_figures(
            application_id: str = Path(..., description="The housing application's id, for example HRA-4301."),
            body: HousingFiguresAsked | None = Body(None)):
        a = application(application_id)
        body = body or HousingFiguresAsked()
        day, on = today().isoformat(), a["applied_on"]
        docs = {x["document_id"]: x for x in documents_of(today(), d(), a)}
        faults = []
        members = []
        for m in body.members:
            iso = read_date(m.born) if m.born else None
            if m.born and iso is None:
                faults.append(f"{m.born} is not a date the system can read for {m.name}")
            members.append((m, iso))
        lines = []
        for x in body.incomes:
            per = per_of(x.per)
            if per is None:
                faults.append(f"{x.per} is not a frequency the system can read for {x.by}")
            lines.append((x, per))
        dates = []
        for x in body.residence:
            iso = read_date(x.since)
            if iso is None:
                faults.append(f"{x.since} is not a date the system can read for {x.by}")
            dates.append((x, iso))
        notices = []
        for x in body.notices:
            iso = read_date(x.ends)
            if iso is None:
                faults.append(f"{x.ends} is not a date the system can read for {x.by}")
            notices.append((x, iso))
        for x in body.needs:
            if " ".join(x.need.lower().split()) not in NEEDS:
                faults.append(f"{x.need} is not a need of the band table: homelessness, overcrowding or a medical need")
            if x.by.strip().upper() not in docs:
                faults.append(f"{x.by} is not a document of {a['id']}")
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) +
                                ". Nothing was saved.")

        # the household, as listed and as read
        def household(people: list[dict], by: str) -> dict:
            unknown = [p["name"] for p in people if p.get("age") is None]
            out = {"by": by, "size": len(people), "members": people, "bedrooms_now": a["bedrooms_now"]}
            if unknown:
                return {**out, "bedrooms_needed": None, "bedrooms_short": None,
                        "sentence": f"By {by}, a household of {len(people)}: the bedrooms cannot be told, as no date of "
                                    f"birth is given for {', '.join(unknown)}."}
            need = bedrooms_needed([{"relationship": p["standard_relationship"], "age": p["age"]} for p in people])
            short = need - a["bedrooms_now"]
            return {**out, "bedrooms_needed": need, "bedrooms_short": max(short, 0),
                    "sentence": f"By {by}, by the bedroom standard the household of {len(people)} needs "
                                f"{plural(need, 'bedroom')} and the current home has {a['bedrooms_now']}: "
                                + (f"{plural(short, 'bedroom')} short." if short > 0 else "none short.")}

        listed_people = []
        for m, seed in zip(members_of(today(), d(), a), a["household"]["members"]):
            listed_people.append({"name": m["name"], "relationship": m["relationship"], "born": m["born"],
                                  "age_on_the_day_of_the_check": age_on(m["born"], day) if m["born"] else seed["age"],
                                  "age": seed["age"],
                                  "under_18": seed["age"] < 18, "standard_relationship": seed["relationship"]})
        listed = household(listed_people, f"the household the form {a['id']} lists")
        as_read = None
        if members:
            people = []
            for k, (m, iso) in enumerate(members):
                age = age_on(iso, day) if iso else None
                rel = "applicant" if k == 0 else ("partner" if any(w in m.relationship.lower() for w in PARTNERS)
                                                  else m.relationship or "member")
                people.append({"name": m.name, "relationship": m.relationship, "born": iso, "by": m.by,
                               "age_on_the_day_of_the_check": age, "age": age,
                               "under_18": age is not None and age < 18, "standard_relationship": rel})
            as_read = household(people, "the household as read")
        for part in (listed, as_read):
            for p in (part or {}).get("members", []):
                p.pop("age", None)
                p.pop("standard_relationship", None)

        # income and savings
        def income(of: str, by: str, monthly: float, size: int, amount: float | None = None, per: str = "month") -> dict:
            limit = income_limit(size)
            diff = round(limit - monthly, 2)
            gap = (f"{usd(0)}, equal to the limit" if diff == 0 else f"{usd(diff)} under the limit" if diff > 0 else
                   f"{usd(-diff)} over the limit")
            told = f" ({usd(amount)} {PER_WORDS[per]})" if per != "month" else ""
            return {"of": of, "by": by, "amount_usd": amount if amount is not None else monthly, "per": per,
                    "income_per_month_usd": monthly, "household_size": size, "limit_usd": limit, "difference_usd": diff,
                    "at_or_below_the_limit": diff >= 0,
                    "sentence": f"By {by}, income {usd(monthly)} a month{told} for a household of {size}; the limit is "
                                f"{usd(limit)}: {gap}."}

        size = a["household"]["size"]
        incomes = [income("application", f"the application {a['id']}", a["income_per_month_usd"], size)]
        if as_read and as_read["size"] != size:
            incomes.append(income("application, household as read", f"the application {a['id']} with the household as "
                                  "read", a["income_per_month_usd"], as_read["size"]))
        for x, per in lines:
            incomes.append(income("evidence", x.by.strip(), round(x.amount_usd * PER[per], 2), size, x.amount_usd, per))
        below = a["savings_usd"] < SAVINGS_CAP
        savings = {"cap_usd": SAVINGS_CAP, "readings": [{
            "by": f"the application {a['id']}", "savings_usd": a["savings_usd"], "below_the_cap": below,
            "sentence": f"Savings {usd(a['savings_usd'])}, {'below' if below else 'not below'} the cap of "
                        f"{usd(SAVINGS_CAP)}."}]}

        # local connection
        applicant = resident_of(d(), a["applicant_resident_id"])

        def connection(of: str, by: str, since: str | None) -> dict:
            verb = "worked in" if of == "work" else "lived in"
            if not since:
                return {"of": of, "by": by, "since": None, "whole_months": None, "whole_years": None, "at_least_24": None,
                        "sentence": f"By {by}, no date is held, so the months cannot be told."}
            n = whole_months_between(since, on)
            return {"of": of, "by": by, "since": since, "since_written_out": long_date(since), "whole_months": n,
                    "whole_years": n // 12, "at_least_24": n >= LOCAL_MONTHS,
                    "sentence": f"By {by}, {verb} the place since {long_date(since)}: {plural(n, 'whole month')}, "
                                f"{plural(n // 12, 'whole year')}, on {long_date(on)}, the application date, "
                                f"{'24 or more' if n >= LOCAL_MONTHS else 'under 24'}."}

        readings = [connection("registry", f"the registry, {a['applicant_resident_id']}",
                               (applicant or {}).get("in_city_since"))]
        readings += [connection("work" if x.of.strip().lower() == "work" else "residence", x.by.strip(), iso)
                     for x, iso in dates]

        # notices
        ends = []
        for x, iso in notices:
            n = days_between(day, iso)
            within = n <= NOTICE_DAYS
            when = (f"{plural(n, 'day')} after {long_date(day)}, the day of the check" if n >= 0 else
                    f"{plural(-n, 'day')} before {long_date(day)}, the day of the check: it has ended")
            ends.append({"by": x.by.strip(), "ends": iso, "ends_written_out": long_date(iso), "days_to_the_end": n,
                         "within_56_days": within,
                         "sentence": f"By {x.by.strip()}, the home must be left on or before {long_date(iso)}: {when}, "
                                     f"{'within' if within else 'more than'} 56 days."})

        # the band
        rows = []
        for x in body.needs:
            need, doc = " ".join(x.need.lower().split()), x.by.strip().upper()
            letter, words = TABLE[need]
            if need == HOMELESS:
                read = [e for e in ends if doc in e["by"].upper()]
                holds = docs[doc]["kind"] == NOTICE and any(e["within_56_days"] for e in read)
                why = ("it is a notice to quit and it ends within 56 days" if holds else
                       f"{doc} is not a notice to quit" if docs[doc]["kind"] != NOTICE else
                       "no date sent for it falls within 56 days" if read else "no date it ends was sent with it")
            elif need == MEDICAL:
                holds = docs[doc]["kind"] == MEDICAL_PROOF
                why = "it is medical evidence" if holds else f"{doc} is not medical evidence"
            else:
                house = as_read if as_read and as_read["bedrooms_needed"] is not None else listed
                holds = (house["bedrooms_short"] or 0) >= 1
                why = house["sentence"]
            rows.append({"need": need, "by": doc, "band": letter if holds else "C", "conditions": words, "holds": holds,
                         "sentence": f"{need[:1].upper()}{need[1:]}, shown by {doc}: Band {letter} asks for {words}; "
                                     f"{'the conditions hold' if holds else 'the conditions do not hold'}: {why}."})
        best = sorted((r for r in rows if r["holds"]), key=lambda r: r["band"])
        claimed = a["priority_claimed"]
        if best and best[0]["band"] == "A":
            band, sentence = "A", "Band A: homelessness, with a notice to quit held."
        elif best:
            band, sentence = "B", f"Band B: {best[0]['need']}, with the proof the rules ask for."
        elif claimed == NONE:
            band, sentence = "C", "Band C: no priority is claimed."
        else:
            band, sentence = "C", f"Band C until the proof of {claimed} is held or found."

        prem = premises_of(d(), (applicant or {}).get("premises_id"))
        return {"application_id": a["id"], "day_of_the_check": long_date(day), "day_of_the_check_iso": day,
                "application_date": on, "application_date_written_out": long_date(on),
                "household": {"standard": BEDROOM_STANDARD, "listed": listed, "as_read": as_read},
                "income": {"readings": incomes},
                "savings": savings,
                "connection": {"minimum_months": LOCAL_MONTHS, "readings": readings},
                "notices": {"window_days": NOTICE_DAYS, "readings": ends},
                "band": {"priority_claimed": claimed, "needs": rows, "band": band, "sentence": sentence},
                "records_read": {"applicant": resident_row(applicant) if applicant else None,
                                 "premises": ({"id": prem["id"], "address": f"{prem['address']}, {prem['district']}"}
                                              if prem else None),
                                 "earlier_applications": [{"id": e["id"], "sentence": e["sentence"]}
                                                          for e in earlier_of(a["applicant_resident_id"])],
                                 "documents": [{"document_id": k, "kind": v["kind"], "document": v["document"]}
                                               for k, v in docs.items()]},
                "sentence": "Sums and table look-ups only, worked out for the application date and the day of the check. "
                            "No rule is marked, no one is banded and nothing was saved."}
