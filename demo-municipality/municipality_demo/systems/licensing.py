"""Licensing, part 1: business licence applications and the licence rules LR-1 to LR-9. The other parts register their
operations on the same app: building permits (licensing_permits), inspection reports (licensing_inspections) and licence
renewals (licensing_renewals).

For an application the system measures each rule: each document held and in date, the zone table's answer, the heritage
consent, the applicant against the registry's owner, the days each debt is past its due date, any revocation inside the 24
months, the latest passed inspection inside the 12 months, the fee table's band and fee, and the premises against the
registry. Where the rules hold nothing for the kind or the premises, it says so. Nothing here grants, refuses or conditions
a licence.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_licensing import (DOCUMENTS_MUST_SHOW, FEE_BANDS, FLOOR_AREA_NOTE, FOOD, KINDS, REQUIRED_DOCUMENTS,
                              ZONES_ALLOWED, fee_for)
from ..seed_licensing_documents import documents_of
from ..seed_licensing_inspections import reports_at
from ..seed_licensing_renewals import licences_of_resident
from ..seed_registry import (business_of, businesses_owned_by, money_owed_by, name_of, owed_measure, premises_of,
                             resident_of)
from . import (licensing_documents, licensing_drawings, licensing_due, licensing_enforcement, licensing_inspections,
               licensing_permits, licensing_preapp, licensing_premises, licensing_renewals, licensing_visits)
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, flat, join, received_only, same_date_months_before, words

KEY = "licensing"
TITLE = "Licensing"
LINE = "Business licence applications and licences, building permit applications, inspection reports and their rules."

DRAFTS = {"check_drafts": "licence_application_checks"}
MARK = Literal["met", "not met", "disagree", "rules silent"]
PROPOSAL = Literal["for the licensing officer to decide, every rule met", "for the licensing officer to decide, a rule not met",
                   "back to the applicant for documents", "for the licensing officer, the records disagree",
                   "for the licensing manager, the rules do not cover it"]
RULE_IDS = [f"LR-{n}" for n in range(1, 10)]


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The document the words are taken from, by id, for example LAD-5101-4.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from the document.")


class CheckRow(ForgivingModel):
    rule: NeededText = Field(..., description=(
        "The rule the row is about, its id and a few words, for example: LR-1 documents held and in date."))
    what_the_application_shows: NeededText = Field(..., description=(
        "What the application and the records show for the rule, in one line, with the figures and dates as the system gave "
        "them. Where nothing was found, say so in plain words, for example: no inspection of the premises is held."))
    source: str = Field("-", description="The record the fact comes from: the application, the business, the premises, the "
                                         "inspection report, the licence or the money owed, by id. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the rule is kept. not met when it is not. disagree when two records give different figures for the rule "
        "and neither is chosen. rules silent when the rules hold nothing for the licence kind or the premises."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the application's documents the row rests on, each with the document's id. Each must be "
        "in that document, word for word."))


class LicenceCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each rule, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the licensing manager, the rules do not cover it (a rule is silent); for the licensing "
        "officer, the records disagree (two records disagree); back to the applicant for documents (LR-1 is the only rule "
        "not met); for the licensing officer to decide, a rule not met (another rule is not met); for the licensing officer "
        "to decide, every rule met. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the licensing officer. May be left empty.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the licensing officer may put to the applicant, where a document is missing or unclear."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The licensing system of the simulated authority. It holds business licence applications with their documents and "
        "the licence rules LR-1 to LR-9; licences with their conditions, expiry and renewal, and the renewal rules RN-1 to "
        "RN-7; building permit applications with the drawings' figures, the zone limits and the building rules BR-1 to BR-9; "
        "and inspection reports with their findings, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to "
        "FU-6. For each case one read measures every rule and gives the figures, the dates and a sentence for each, under "
        "added_by_the_authority. The saves are drafts for a named official: nothing here grants, refuses or revokes a licence, "
        "issues a permit, serves a notice, books a visit, renews a licence or records a lapse."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    lap_p = Path(..., description="The licence application's id, for example LAP-5101.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("lc_licence_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("licence application", application_id, "The licensing system holds no licence application with "
                                                                    "that id. Nothing else was looked up and nothing was saved.")
        return a

    def measure(rule, standing, sentence, source, **facts) -> dict:
        title = d().get("lc_licence_rules", {}).get(rule, {}).get("title")
        return {"rule": rule, "title": title, "standing": standing, "sentence": sentence, "source": source, "facts": facts}

    # ------------------------------------------------------------ the measures
    def documents(a):
        kind = a.get("licence_kind")
        out = []
        for doc in a.get("documents", []):
            exp = doc.get("expires_on")
            out.append({"document": doc["document"], "reference": doc.get("reference"), "expires_on": exp,
                        "expires_written_out": long_date(exp) if exp else None,
                        "in_date": None if exp is None else exp >= today(),
                        "required_for_the_kind": doc["document"] in REQUIRED_DOCUMENTS.get(kind, [])})
        return out

    def lr1(a, docs):
        kind = a.get("licence_kind")
        if kind not in REQUIRED_DOCUMENTS:
            return measure("LR-1", "rules silent", f"The licence rules name no licence kind called {kind}, so they list no "
                                                   "documents for it.", a["id"], documents_required=None)
        held = {x["document"]: x for x in docs}
        missing = [n for n in REQUIRED_DOCUMENTS[kind] if n not in held]
        expired = [held[n] for n in REQUIRED_DOCUMENTS[kind] if n in held and held[n]["in_date"] is False]
        problems = [f"the {n} is not held" for n in missing]
        problems += [f"the {x['document']} expired on {x['expires_written_out']}, before the day of the check, "
                     f"{long_date(today())}" for x in expired]
        facts = dict(documents_required=REQUIRED_DOCUMENTS[kind], missing=missing,
                     out_of_date=[x["document"] for x in expired])
        if problems:
            text = "; ".join(problems)
            return measure("LR-1", "not met", f"{a['id']}: {text[0].upper() + text[1:]}.", a["id"], **facts)
        return measure("LR-1", "met", f"{a['id']} holds every document a {kind} needs, each in date on "
                                      f"{long_date(today())}.", a["id"], **facts)

    def lr2(a, prem):
        kind = a.get("licence_kind")
        if kind not in ZONES_ALLOWED:
            return measure("LR-2", "rules silent", f"The zone table names no licence kind called {kind}.", a["id"],
                           zone=None, zones_allowed=None)
        if prem is None:
            return measure("LR-2", "rules silent", f"The registry holds no premises for {a['id']}, so the zone cannot be "
                                                   "told.", a["id"], zone=None, zones_allowed=ZONES_ALLOWED[kind])
        allowed = ZONES_ALLOWED[kind]
        ok = prem["zone"] in allowed
        return measure("LR-2", "met" if ok else "not met",
                       f"{prem['id']} is zoned {prem['zone']}; the zone table allows a {kind} in {join(allowed)} zones"
                       f"{'' if ok else ', so the ' + prem['zone'] + ' zone does not allow it'}.",
                       prem["id"], zone=prem["zone"], zones_allowed=allowed)

    def lr3(a, prem):
        if prem is None:
            return measure("LR-3", "rules silent", f"The registry holds no premises for {a['id']}, so whether it is in the "
                                                   "heritage area cannot be told.", a["id"], heritage_area=None)
        if not prem.get("heritage_area"):
            return measure("LR-3", "met", f"{prem['id']} is not in the heritage area, so no heritage consent is asked.",
                           prem["id"], heritage_area=False, consent=None)
        hits = [c for c in prem.get("heritage_consents", []) if flat(c.get("use")) == flat(a.get("activity"))]
        if hits:
            c = hits[0]
            return measure("LR-3", "met", f"{prem['id']} is in the heritage area and holds heritage consent {c['reference']} "
                                          f"for {c['use']} use, issued {long_date(c['issued_on'])}.", prem["id"],
                           heritage_area=True, consent=c["reference"])
        return measure("LR-3", "not met", f"{prem['id']} is in the heritage area and holds no heritage consent for "
                                          f"{a.get('activity')} use.", prem["id"], heritage_area=True, consent=None)

    def lr4(a, bus):
        owner = (bus or {}).get("owner_resident_id")
        applicant = a.get("applicant_resident_id")
        ok = bool(owner) and owner == applicant
        return measure("LR-4", "met" if ok else "not met",
                       f"The applicant is {applicant} {name_of(d(), applicant)}; the registry names {owner} "
                       f"{name_of(d(), owner)} as owner of {a['business_id']}{'' if ok else ', a different person'}.",
                       a["business_id"], applicant=applicant, registry_owner=owner)

    def lr5(a, bus, owed):
        past = [o for o in owed if o["standing"] == "unpaid past due"]
        others = [o for o in owed if o["standing"] != "unpaid past due"]
        tail = (" " + " ".join(o["sentence"] for o in others) + (" It does not count." if len(others) == 1 else
                                                                 " They do not count.")) if others else ""
        if past:
            return measure("LR-5", "not met", " ".join(o["sentence"] for o in past) + tail,
                           "; ".join(o["id"] for o in past), past_due=[o["id"] for o in past])
        if not owed:
            return measure("LR-5", "met", f"The registry holds no money owed by {a['business_id']} or its owner.",
                           a["business_id"], past_due=[])
        return measure("LR-5", "met", ("No money owed by the business or its owner is unpaid past its due date." + tail),
                       "; ".join(o["id"] for o in owed), past_due=[])

    def lr6(a, bus):
        owner = (bus or {}).get("owner_resident_id")
        start = same_date_months_before(today(), 24)
        lics = licences_of_resident(d(), owner, [b["id"] for b in businesses_owned_by(d(), owner)])
        revoked = [x for x in lics if x.get("revoked_on")]
        inside = [x for x in revoked if start <= x["revoked_on"] <= today()]
        window = f"The window of 24 months starts on {long_date(start)}."
        if inside:
            text = "; ".join(f"{x['id']} of {x['business_id']} {name_of(d(), x['business_id'])} was revoked on "
                             f"{long_date(x['revoked_on'])}" for x in inside)
            return measure("LR-6", "not met", f"{text}, inside the window. {window}", "; ".join(x["id"] for x in inside),
                           window_starts=start, revocations_inside=[x["id"] for x in inside])
        if revoked:
            def before(x):
                n = days_between(x["revoked_on"], start)
                return f"{n} day{'' if n == 1 else 's'} before the window"
            text = "; ".join(f"{x['id']} of {x['business_id']} {name_of(d(), x['business_id'])} was revoked on "
                             f"{long_date(x['revoked_on'])}, {before(x)}" for x in revoked)
            return measure("LR-6", "met", f"{text}. {window} It does not count.", "; ".join(x["id"] for x in revoked),
                           window_starts=start, revocations_inside=[])
        return measure("LR-6", "met", f"No licence held by {owner} {name_of(d(), owner)} was ever revoked. {window}",
                       owner or a["id"], window_starts=start, revocations_inside=[])

    def lr7(a, prem):
        kind = a.get("licence_kind")
        start = same_date_months_before(today(), 12)
        if kind not in KINDS:
            return measure("LR-7", "rules silent", f"The licence rules name no licence kind called {kind}, so they do not "
                                                   "say whether an inspection is needed.", a["id"], window_starts=start)
        if kind != FOOD:
            return measure("LR-7", "met", f"LR-7 asks for an inspection only for a food business licence; this is a {kind}.",
                           a["id"], window_starts=start)
        if prem is None:
            return measure("LR-7", "rules silent", f"The registry holds no premises for {a['id']}, so no inspection of the "
                                                   "premises can be looked for.", a["id"], window_starts=start)
        passed = [r for r in reports_at(d(), prem["id"]) if r.get("outcome") == "passed" and r["inspected_on"] <= today()]
        window = f"The window of 12 months starts on {long_date(start)}."
        if not passed:
            return measure("LR-7", "not met", f"No passed inspection of {prem['id']} is held. {window}", prem["id"],
                           window_starts=start, latest_passed=None)
        last = passed[0]
        ok = last["inspected_on"] >= start
        return measure("LR-7", "met" if ok else "not met",
                       f"The latest passed inspection of {prem['id']} is {last['id']} on {long_date(last['inspected_on'])}, "
                       f"{'inside' if ok else 'before'} the window. {window}", last["id"], window_starts=start,
                       latest_passed=last["id"])

    def lr8(a, docs):
        kind = a.get("licence_kind")
        fee = a.get("fee_paid_usd")
        if kind not in FEE_BANDS:
            return measure("LR-8", "rules silent", f"The fee table names no licence kind called {kind}, so it gives no fee. "
                                                   f"The fee paid is USD {fee:,}.", a["id"], fee_paid_usd=fee)
        plan = next((x for x in a.get("documents", []) if x.get("floor_area_sqm") is not None), None)
        figures = [("the application form", a["id"], a.get("floor_area_sqm"))]
        if plan and plan["floor_area_sqm"] != a.get("floor_area_sqm"):
            figures.append((f"the {plan['document']} attached", a["id"], plan["floor_area_sqm"]))
        readings = []
        for label, _, area in figures:
            band, due = fee_for(kind, area)
            readings.append({"by": label, "floor_area_sqm": area, "band": band, "fee_usd": due,
                             "short_by_usd": max(0, due - fee), "over_by_usd": max(0, fee - due)})

        def said(r):
            gap = ("which matches" if r["fee_usd"] == fee else f"short by USD {r['short_by_usd']:,}" if r["short_by_usd"]
                   else f"over by USD {r['over_by_usd']:,}")
            return f"by {r['by']}, {r['floor_area_sqm']} square metres, band {r['band']} and USD {r['fee_usd']:,}, {gap}"

        fees = {r["fee_usd"] for r in readings}
        if len(readings) > 1 and len(fees) > 1:
            return measure("LR-8", "disagree", f"The fee paid is USD {fee:,}. The floor area differs between the records: "
                                               + "; ".join(said(r) for r in readings) + ". Neither figure is chosen.",
                           a["id"], fee_paid_usd=fee, readings=readings)
        r = readings[0]
        ok = r["fee_usd"] == fee
        also = (f" The {plan['document']} gives {plan['floor_area_sqm']} square metres, in the same band."
                if len(readings) > 1 else "")
        return measure("LR-8", "met" if ok else "not met", f"The fee paid is USD {fee:,}; {said(r)}.{also}", a["id"],
                       fee_paid_usd=fee, readings=readings)

    def lr9(a, bus):
        named, held = a.get("premises_id"), (bus or {}).get("premises_id")
        if named is None:
            where = a.get("premises_described") or "no premises"
            return measure("LR-9", "rules silent", f"{a['id']} names no premises the registry holds ({where}), and the "
                                                   f"registry holds no premises for {a['business_id']}, so the rule has "
                                                   "nothing to compare.", a["id"], named=None, registry=held)
        ok = named == held
        return measure("LR-9", "met" if ok else "not met",
                       f"{a['id']} names {named}; the registry gives {held or 'no premises'} for {a['business_id']}"
                       f"{'' if ok else ', a different premises'}.", a["business_id"], named=named, registry=held)

    def whole(a: dict) -> dict:
        bus = business_of(d(), a.get("business_id"))
        owner = resident_of(d(), (bus or {}).get("owner_resident_id"))
        prem = premises_of(d(), a.get("premises_id"))
        docs = documents(a)
        owed = [owed_measure(o, today()) for o in money_owed_by(d(), a.get("business_id"), (bus or {}).get("owner_resident_id"))]
        lics = licences_of_resident(d(), (owner or {}).get("id"), [b["id"] for b in businesses_owned_by(d(), (owner or {}).get("id"))])
        inspections = [{"id": r["id"], "kind": r["kind"], "inspected_on": r["inspected_on"],
                        "inspected_written_out": long_date(r["inspected_on"]), "outcome": r["outcome"], "purpose": r.get("purpose")}
                       for r in reports_at(d(), (prem or {}).get("id"))]
        measures = [lr1(a, docs), lr2(a, prem), lr3(a, prem), lr4(a, bus), lr5(a, bus, owed), lr6(a, bus), lr7(a, prem),
                    lr8(a, docs), lr9(a, bus)]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["rule"])
        return {**received_only(a, DRAFTS), "added_by_the_authority": {
            "day_of_the_check": long_date(today()),
            "submitted_written_out": long_date(a["submitted_on"]),
            "business": ({"id": bus["id"], "trading_name": bus["trading_name"], "status": bus.get("status"),
                          "owner_resident_id": bus.get("owner_resident_id"), "premises_id": bus.get("premises_id")}
                         if bus else None),
            "owner": {"id": owner["id"], "name": owner["name"]} if owner else None,
            "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                          "heritage_area": prem.get("heritage_area"), "heritage_consents": prem.get("heritage_consents", [])}
                         if prem else None),
            "premises_sentence": (f"{prem['id']}, {prem['address']}, {prem['zone']}, "
                                  f"{'in the heritage area' if prem.get('heritage_area') else 'not in the heritage area'}."
                                  if prem else f"The registry holds no premises for {a['id']}."),
            "documents_measured": docs,
            "money_owed": owed,
            "owner_licences": [{"id": x["id"], "business_id": x["business_id"], "kind": x["kind"], "status": x["status"],
                                "revoked_on": x.get("revoked_on"),
                                "revoked_written_out": long_date(x["revoked_on"]) if x.get("revoked_on") else None,
                                "revocation_reason": x.get("revocation_reason")} for x in lics],
            "inspections_of_the_premises": inspections,
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "standings_sentence": (f"Met: {join(by.get('met', []))}. Not met: {join(by.get('not met', []))}. "
                                   f"Disagree: {join(by.get('disagree', []))}. Rules silent: {join(by.get('rules silent', []))}."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/licence-rules", "get_licence_rules", "Get the licence rules LR-1 to LR-9 and their tables",
         "Read the licence rules a business licence application is checked against, LR-1 to LR-9, each with its id, its title "
         "and its words; the three licence kinds the rules name (food business licence, general trading licence, light "
         "industrial licence); the documents each kind needs; the zones each kind is allowed in; and the fee table with its "
         "bands. documents_must_show says what each document must show to count as held for LR-1, and floor_area_note "
         "which floor areas LR-8 reads. A document whose expiry date is the day of the check is in date; a debt due on the "
         "day of the check is not past its due date; a revocation or an inspection on the same date 24 or 12 months before "
         "counts. It judges no application: the check of an application does that.")
    def get_licence_rules():
        items = list(d().get("lc_licence_rules", {}).values())
        return listing(items, licence_kinds=list(KINDS), documents_required=REQUIRED_DOCUMENTS, zones_allowed=ZONES_ALLOWED,
                       fee_table={k: [{"band": b, "fee_usd": f} for b, _, f in v] for k, v in FEE_BANDS.items()},
                       documents_must_show=DOCUMENTS_MUST_SHOW, floor_area_note=FLOOR_AREA_NOTE,
                       sentence="The licence rules are LR-1 to LR-9, for three licence kinds.")

    @reg(app, "get", "/licence-applications", "list_licence_applications", "List or search business licence applications",
         "List the business licence applications as received: id, status, the date submitted, the business, the applicant, "
         "the licence kind, the activity, the premises, the floor area, the fee paid and the documents. Two filters, both "
         "optional: a status and words. The words match any word, never all of them, over the id, the business id, the "
         "licence kind and the activity; with no words everything is listed. A list that finds nothing answers 200 with an "
         "empty list and a sentence. The list holds nothing worked out and no saved check: drafts_on_file only counts them.")
    def list_licence_applications(
            status: str | None = Query(None, description="Only applications with this status, for example awaiting check."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q or ""))
        items = []
        for a in d().get("lc_licence_applications", {}).values():
            if status and flat(a.get("status")) != flat(status):
                continue
            if want and not want & set(words(" ".join([a["id"], a.get("business_id", ""), a.get("licence_kind", ""),
                                                       a.get("activity", "")]))):
                continue
            items.append(received_only(a, DRAFTS))
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                       f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every application"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The licensing system holds no licence application that matches."))

    @reg(app, "get", "/licence-applications/{application_id}", "get_licence_application",
         "Get one business licence application as received",
         "Read one business licence application as the applicant sent it: id, status, submitted_on, business_id, the applicant "
         "(a resident id), the licence kind, the activity, the premises id (empty when the application names none, with "
         "premises_described saying where), floor_area_sqm as the application form gives it, fee_paid_usd, each document "
         "with its reference and expiry date (a floor plan also gives its own floor area), and what the applicant says. "
         "Nothing is worked out here: the check of the application measures each rule. Saved checks are not part of this "
         "read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_licence_application(application_id: str = lap_p):
        return received_only(app_or_404(application_id), DRAFTS)

    @reg(app, "get", "/licence-applications/{application_id}/check", "get_licence_application_check",
         "Get one licence application with every licence rule measured",
         "Read one business licence application whole, in one call, with each of LR-1 to LR-9 measured. First the application "
         "as received (as in the read of the application). Then, under added_by_the_authority: the day of the check; the "
         "business, its owner and its premises from the registry, with the premises' zone, heritage flag and heritage "
         "consents; each document measured (in date or not on the day of the check; a document whose expiry date is the day "
         "of the check is in date); every entry of money owed by the business or its owner with its standing and the days "
         "past its due date (a debt due on the day of the check is not past its due date); the owner's licences for any "
         "business, with any revocation; the inspections of the premises; and rule_measures, one for each rule with a "
         "standing in the words of the marks (met, not met, disagree, rules silent), a sentence, a source and the facts it "
         "turns on. LR-6 and LR-7 count a revocation or an inspection on or after the same date 24 or 12 months before the "
         "day of the check. LR-8 gives the fee table's band and fee for the floor area; where the application form and the "
         "floor plan give different areas that fall in different bands, it stands as disagree with both figures and chooses "
         "neither. Where the rules hold nothing for the licence kind or the premises, the rule stands as rules silent with "
         "the system's sentence. standings_sentence lists the rules by standing. The read grants, refuses and conditions "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_licence_application_check(application_id: str = lap_p):
        return whole(app_or_404(application_id))

    @reg(app, "get", "/licence-applications/{application_id}/checks", "list_licence_application_checks",
         "List the checks saved on a licence application",
         "Read every check saved on one business licence application, oldest first, each with its version number, who wrote "
         "it and when, its rows (rule, what the application shows, source, mark), its proposal and its summary. A saved check "
         "is a proposal for the licensing officer, not a decision. With no check saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_licence_application_checks(application_id: str = lap_p):
        a = app_or_404(application_id)
        items = a.get("check_drafts", [])
        return listing(items, application_id=a["id"], sentence=(
            f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No licence application check is saved on {a['id']}."))

    @reg(app, "post", "/licence-applications/{application_id}/checks", "save_licence_application_check",
         "Save a check of a licence application for the licensing officer (draft)",
         "Save the check of one business licence application: one row for each rule, each with what the application shows, "
         "the source and a mark (met, not met, disagree, rules silent), then the proposal (for the licensing officer to "
         "decide, every rule met; for the licensing officer to decide, a rule not met; back to the applicant for documents; "
         "for the licensing officer, the records disagree; for the licensing manager, the rules do not cover it) and an "
         "optional summary. A row may carry the words of the application's documents it rests on (quotes, each with the "
         "document's id), and the check may carry questions for the applicant. This is a draft: stored with who wrote it, "
         "a time and a version number, with earlier versions kept. It changes nothing else: the application's status stays "
         "as it was and no licence is granted, refused or conditioned. Refused with 422, and nothing saved, when a mark or "
         "the proposal is not one of the words above, no row is sent, or a quote is not in the document it names. An id "
         "the system does not hold answers 404 and nothing is saved.")
    def save_licence_application_check(body: LicenceCheck, application_id: str = lap_p):
        a = app_or_404(application_id)
        texts = {x["document_id"]: " ".join(x["text"].split()) for x in documents_of(d(), a)}
        wrong = [f"{q.source} is not a document of {a['id']}" if q.source.strip().upper() not in texts else
                 f"the words given for {q.source.strip().upper()} are not in it"
                 for r in body.rows for q in r.quotes
                 if q.source.strip().upper() not in texts
                 or not quoted_in(q.words, texts[q.source.strip().upper()])]
        if wrong:
            raise HTTPException(422, "The check was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        rows = [{k: v for k, v in r.model_dump().items() if k != "quotes" or v} for r in body.rows]
        draft = {"application_id": a["id"], "rows": rows, "proposal": body.proposal, "summary": body.summary}
        if body.questions_for_the_applicant:
            draft["questions_for_the_applicant"] = body.questions_for_the_applicant
        v = st.add_draft(a, "check_drafts", draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {a['id']} as a draft. The application itself is unchanged."}

    licensing_permits.register(app, ctx)
    licensing_inspections.register(app, ctx)
    licensing_renewals.register(app, ctx)
    licensing_enforcement.register(app, ctx)
    licensing_visits.register(app, ctx)
    licensing_drawings.register(app, ctx)
    licensing_due.register(app, ctx)
    licensing_premises.register(app, ctx)
    licensing_documents.register(app, ctx)
    licensing_preapp.register(app, ctx)
    from . import licensing_setup; licensing_setup.register(app, ctx)  # noqa: E702 (reads seed_licensing_setup)
    return app
