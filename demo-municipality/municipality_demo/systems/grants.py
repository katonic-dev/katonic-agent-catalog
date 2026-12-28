"""Grants: the Port Ilvane Community and Environment Fund (grant programme PICEF), its rounds, the grant applications with
their budgets, the fund criteria GC-1 to GC-9 and the grant reports owed by earlier recipients.

For an application the system measures each criterion: the legal form against the round's two lists, the district of
each site, the amount against the cap and the difference, the match funding as a percentage of the project cost to one
decimal and any shortfall, the sum of the budget lines and its difference from the project cost, the planned dates against
the window and the days outside it, each report's days overdue, each debt's days past its due date, and each declared
staff member with whether they sit on the round's panel. Nothing here awards a grant.

The documents each application was sent with are held as text, with raw reads of the applicant's records and one
operation that works out the sums: see grants_documents.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, is_working_day, long_date, long_time, usd
from ..seed_grants import DISTRICTS
from ..seed_grants_documents import documents_of
from ..seed_registry import business_of, money_owed_by, owed_measure, premises_of, resident_of
from . import grants_claims, grants_documents, grants_monitoring
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, flat, join, words

KEY = "grants"
TITLE = "Grants"
LINE = "The community and environment grant fund, its rounds, applications, criteria and grant reports owed."

DRAFTS = {"screening_drafts": "grant_screenings"}
MARK = Literal["met", "not met", "disagree", "rules silent", "keep off the panel", "recorded"]
PROPOSAL = Literal["for the grants panel, every criterion met", "for the grants panel, a criterion not met",
                   "back to the applicant, the budget does not add up", "for the grants panel secretary, the records disagree",
                   "for the grants manager, the criteria do not cover it"]
CENT = Decimal("0.01")


def received_only(record: dict) -> dict:
    return {**{k: v for k, v in record.items() if k not in DRAFTS},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in DRAFTS.items()}}


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def _dec(x) -> Decimal:
    return Decimal(str(x))


def _money(x: Decimal) -> float:
    return float(x.quantize(CENT, rounding=ROUND_HALF_UP))


def _bare(form: str) -> str:
    text = flat(form)
    for article in ("a ", "an "):
        if text.startswith(article):
            return text[len(article):]
    return text


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The document the words are taken from, by id, for example GAD-8101-2.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from the document.")


class ScreeningRow(ForgivingModel):
    criterion: NeededText = Field(..., description=(
        "The criterion the row is about, its id and a few words, for example: GC-4 match funding. The first two rows may be "
        "the amount applied for and the amount awarded; a declared staff member under GC-9 takes a row of their own."))
    what_the_application_shows: NeededText = Field(..., description=(
        "What the application and the records show for the criterion, in one line, with the figures and dates as the "
        "system gave them. Where nothing was found, say so in plain words, for example: no grant report is owed."))
    source: str = Field("-", description="The record the fact comes from, by id: the application, the round, a report, a "
                                         "debt, a declaration. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the criterion is kept; not met when it is not; disagree when two records give different facts and "
        "neither is chosen; rules silent when the criteria hold nothing for the case; for GC-9, keep off the panel when the "
        "declared staff member sits on the round's panel, recorded when they do not."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the application's documents the row rests on, each with the document's id. Each must be "
        "in that document, word for word."))


class GrantScreening(ForgivingModel):
    rows: list[ScreeningRow] = Field(..., min_length=1, description="One row for each criterion, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the grants manager, the criteria do not cover it (a criterion is silent); for the "
        "grants panel secretary, the records disagree; back to the applicant, the budget does not add up (GC-5 the only "
        "criterion not met); for the grants panel, a criterion not met; for the grants panel, every criterion met. GC-9 "
        "never changes the proposal. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the grants panel secretary. May be left empty.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the grants panel secretary may put to the applicant, where a document is missing or "
        "unclear."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The grants system of the simulated authority, in the words of 360Giving (grant programme, funding organisation, "
        "recipient organisation, amount applied for, amount awarded, planned dates), without any claim of conformance. It "
        "holds the Port Ilvane Community and Environment Fund (grant programme PICEF) and its rounds GRD-81 to GRD-85 with "
        "their caps, match funding minimum, project window, admitted and excluded applicant types and panel; the grant "
        "applications (GAP-) with the project sites, planned dates, project cost, amount applied for, match funding, budget "
        "lines, documents and the amount awarded (none until the panel decides); the fund criteria GC-1 to GC-9; and the "
        "grant reports owed by earlier recipients (GRP-). For each application one read measures every criterion under "
        "added_by_the_authority. Each application's documents are held as text (GAD-), with raw reads of the applicant's "
        "records and one operation that works out the sums and saves nothing. The save is a draft for the grants panel "
        "secretary: nothing here awards a grant."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    app_p = Path(..., description="The grant application's id, for example GAP-8101.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("gr_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("grant application", application_id, "The grants system holds no grant application with that "
                                                                 "id. Nothing else was looked up and nothing was saved.")
        return a

    def round_of(a: dict) -> dict:
        return d().get("gr_rounds", {}).get(a.get("round_id"), {})

    def panel_ids(rnd: dict) -> list[str]:
        p = rnd.get("panel") or {}
        return [x for x in [p.get("chair"), *p.get("members", [])] if x]

    def staff_name(sid: str | None) -> str | None:
        return d().get("rg_staff", {}).get(sid or "", {}).get("name")

    def round_view(rnd: dict) -> dict:
        p = rnd.get("panel") or {}
        return {**rnd, "added_by_the_authority": {
            "opens_written_out": long_time(rnd["opens_at"]), "closes_written_out": long_time(rnd["closes_at"]),
            "cap": usd(rnd["cap_usd"]),
            "project_window_written_out": f"{long_date(rnd['project_window_start'])} to {long_date(rnd['project_window_end'])}",
            "panel_named": [{"staff_id": s, "name": staff_name(s), "role": "chair" if s == p.get("chair") else "member"}
                            for s in panel_ids(rnd)],
            "secretary_named": {"staff_id": p.get("secretary"), "name": staff_name(p.get("secretary"))},
        }}

    def measure(cid, standing, sentence, source, **facts) -> dict:
        title = d().get("gr_criteria", {}).get(cid, {}).get("title")
        return {"criterion": cid, "title": title, "standing": standing, "sentence": sentence, "source": source,
                "facts": facts}

    # ------------------------------------------------------------ the measures
    def gc1(a, bus, rnd):
        form = (bus or {}).get("legal_form")
        admitted, excluded = rnd.get("admitted_applicant_types", []), rnd.get("excluded_applicant_types", [])
        if not form:
            return measure("GC-1", "rules silent", f"The registry holds no legal form for {a['recipient_organisation_id']}, "
                                                   "so the criterion cannot be told.", a["recipient_organisation_id"],
                           legal_form=None)
        if _bare(form) in [_bare(x) for x in admitted]:
            return measure("GC-1", "met", f"Legal form {form}: on the round's admitted list ({join(admitted)}).",
                           a["recipient_organisation_id"], legal_form=form, on_list="admitted")
        if _bare(form) in [_bare(x) for x in excluded]:
            return measure("GC-1", "not met", f"Legal form {form}: on the round's excluded list ({join(excluded)}).",
                           a["recipient_organisation_id"], legal_form=form, on_list="excluded")
        return measure("GC-1", "rules silent",
                       f"Legal form {form}, in the applicant's own words: on neither the round's admitted list "
                       f"({join(admitted)}) nor its excluded list ({join(excluded)}). The criteria say nothing of a form on "
                       "neither list.", a["recipient_organisation_id"], legal_form=form, on_list="neither")

    def gc2(a):
        sites, bad = [], []
        for pid in a.get("project_sites", []):
            p = premises_of(d(), pid)
            ok = bool(p) and p.get("district") in DISTRICTS
            sites.append({"premises_id": pid, "address": (p or {}).get("address"), "district": (p or {}).get("district"),
                          "held_by_the_registry": bool(p), "in_a_district_of_the_city": ok})
            if not ok:
                bad.append(pid)
        if not sites:
            return measure("GC-2", "not met", "The application names no project site.", a["id"], sites=[])
        text = "; ".join(f"{s['premises_id']}, {s['address']}, {s['district']}" if s["held_by_the_registry"] else
                         f"{s['premises_id']}, not held by the registry" for s in sites)
        if bad:
            return measure("GC-2", "not met", f"Project sites: {text}. Not a premises of the registry in one of the five "
                                              f"districts: {join(bad)}.", a["id"], sites=sites)
        return measure("GC-2", "met", f"Project sites: {text}. Every site is a premises of the registry in one of the five "
                                      "districts.", a["id"], sites=sites)

    def gc3(a, rnd):
        cap, amount = _dec(rnd["cap_usd"]), _dec(a["amount_applied_for_usd"])
        under = cap - amount
        if amount <= cap:
            exact = " An amount equal to the cap meets it." if amount == cap else ""
            return measure("GC-3", "met", f"Amount applied for {usd(amount)}, {usd(under)} under the cap of {usd(cap)}.{exact}",
                           rnd["id"], amount_usd=float(amount), cap_usd=float(cap), under_the_cap_usd=_money(under))
        return measure("GC-3", "not met", f"Amount applied for {usd(amount)}, {usd(-under)} over the cap of {usd(cap)}.",
                       rnd["id"], amount_usd=float(amount), cap_usd=float(cap), over_the_cap_usd=_money(-under))

    def gc4(a, rnd):
        cost = _dec(a["project_cost_usd"])
        match = sum((_dec(m["amount_usd"]) for m in a.get("match_funding", [])), Decimal(0))
        minimum = _dec(rnd["match_funding_minimum_percent"])
        needed = cost * minimum / 100
        percent = (match * 100 / cost).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) if cost else None
        short = max(Decimal(0), needed - match)
        sources = "; ".join(f"{m['source']} {usd(m['amount_usd'])}" for m in a.get("match_funding", [])) or "none"
        facts = dict(match_funding_usd=_money(match), project_cost_usd=float(cost), percent_of_cost=float(percent),
                     minimum_percent=float(minimum), minimum_usd=_money(needed), shortfall_usd=_money(short))
        head = (f"Match funding {usd(match)} ({sources}) is {percent}% of the project cost of {usd(cost)}; the minimum is "
                f"{rnd['match_funding_minimum_percent']}%, {usd(needed)}")
        if match >= needed:
            exact = " A percentage exactly on the minimum meets it." if match == needed else ""
            return measure("GC-4", "met", f"{head}, shortfall {usd(short)}.{exact}", rnd["id"], **facts)
        return measure("GC-4", "not met", f"{head}. It is {usd(short)} short of the {usd(needed)} the minimum asks.",
                       rnd["id"], **facts)

    def gc5(a):
        cost = _dec(a["project_cost_usd"])
        total = sum((_dec(x["amount_usd"]) for x in a.get("budget_lines", [])), Decimal(0))
        difference = total - cost
        facts = dict(sum_of_lines_usd=_money(total), project_cost_usd=float(cost), difference_usd=_money(difference))
        if difference == 0:
            return measure("GC-5", "met", f"The budget lines add up to {usd(total)}, the project cost; difference "
                                          f"{usd(0)}.", a["id"], **facts)
        way = "short of" if difference < 0 else "over"
        return measure("GC-5", "not met", f"The budget lines add up to {usd(total)}, {usd(abs(difference))} {way} the "
                                          f"project cost of {usd(cost)}.", a["id"], **facts)

    def date_against_window(iso, rnd):
        first, last = rnd["project_window_start"], rnd["project_window_end"]
        if iso < first:
            n = days_between(iso, first)
            return False, f"{long_date(iso)}, {_days(n)} before the window's first day, {long_date(first)}", -n
        if iso > last:
            n = days_between(last, iso)
            return False, f"{long_date(iso)}, {_days(n)} after the window's last day, {long_date(last)}", n
        edge = (" on the window's first day, which is inside" if iso == first else
                " on the window's last day, which is inside" if iso == last else ", inside")
        return True, f"{long_date(iso)}{edge}", 0

    def gc6(a, rnd):
        window = f"{long_date(rnd['project_window_start'])} to {long_date(rnd['project_window_end'])}"
        accounts = [("the application form", a["id"], a["planned_dates"])]
        for doc in a.get("documents", []):
            if doc.get("planned_dates"):
                accounts.append((f"the {doc['title']} attached", a["id"], doc["planned_dates"]))
        measured = []
        for label, src, dates in accounts:
            s_ok, s_text, s_out = date_against_window(dates["start"], rnd)
            e_ok, e_text, e_out = date_against_window(dates["end"], rnd)
            measured.append({"record": label, "start": dates["start"], "end": dates["end"], "start_inside": s_ok,
                             "end_inside": e_ok, "start_days_outside": s_out, "end_days_outside": e_out,
                             "sentence": f"By {label}: start {s_text}; end {e_text}."})
        standings = {m["start_inside"] and m["end_inside"] for m in measured}
        text = " ".join(m["sentence"] for m in measured)
        if len(standings) > 1:
            return measure("GC-6", "disagree", f"Project window {window}. {text} The records disagree. Each stands after "
                                               "the record that gives it; neither is chosen.", a["id"], accounts=measured)
        if standings == {True}:
            return measure("GC-6", "met", f"Project window {window}. {text}", a["id"], accounts=measured)
        return measure("GC-6", "not met", f"Project window {window}. {text}", a["id"], accounts=measured)

    def report_measures(a):
        out = []
        for r in d().get("gr_reports", {}).values():
            if r.get("recipient_organisation_id") != a["recipient_organisation_id"]:
                continue
            due, got = r["due_on"], r.get("received_on")
            if got:
                late = days_between(due, got)
                standing = "received"
                text = (f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, received {long_date(got)}"
                        + (f", {_days(late)} after its due date: a report received late is not overdue." if late > 0 else
                           ", on time."))
                overdue = 0
            elif due < today():
                overdue = days_between(due, today())
                standing = "overdue"
                text = (f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, not received: {_days(overdue)} "
                        "overdue.")
            elif due == today():
                overdue, standing = 0, "due on the day of the screening"
                text = (f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, the day of the screening, not yet "
                        "received: a report due on the day of the screening is not overdue.")
            else:
                overdue, standing = 0, "not yet due"
                text = f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, not yet due."
            out.append({**r, "due_written_out": long_date(due),
                        "received_written_out": long_date(got) if got else None, "standing": standing,
                        "days_overdue": overdue, "sentence": text})
        return out

    def gc7(a, reports):
        if not reports:
            return measure("GC-7", "met", f"No grant report is owed by {a['recipient_organisation_id']} on an earlier grant.",
                           a["recipient_organisation_id"], reports=[])
        overdue = [r for r in reports if r["standing"] == "overdue"]
        text = " ".join(r["sentence"] for r in reports)
        return measure("GC-7", "not met" if overdue else "met", text, join([r["id"] for r in reports]),
                       reports=[r["id"] for r in reports], overdue=[r["id"] for r in overdue])

    def gc8(a, owed):
        if not owed:
            return measure("GC-8", "met", f"No money owed to the authority by {a['recipient_organisation_id']} or its owner "
                                          "is held.", a["recipient_organisation_id"], entries=[])
        past = [o for o in owed if o["standing"] == "unpaid past due"]
        text = " ".join(o["sentence"] for o in owed)
        return measure("GC-8", "not met" if past else "met", text, join([o["id"] for o in owed]),
                       entries=[o["id"] for o in owed], unpaid_past_due=[o["id"] for o in past])

    def declarations_for(a, bus, rnd):
        """Declarations naming the applicant by its id, or its owner or a beneficial owner by identifier."""
        people = []
        owner = resident_of(d(), (bus or {}).get("owner_resident_id"))
        if owner:
            people.append(("its owner of record", owner.get("id"), owner.get("name"), owner.get("personal_identifier")))
        for o in (bus or {}).get("beneficial_owners", []):
            res = resident_of(d(), o.get("resident_id"))
            ident = (res or {}).get("personal_identifier") or o.get("personal_identifier")
            people.append(("a beneficial owner", o.get("resident_id"), (res or {}).get("name") or o.get("name"), ident))
        panel = panel_ids(rnd)
        out = []
        for dec in d().get("rg_interest_declarations", {}).values():
            why = None
            if dec.get("business_id") and dec["business_id"] == a["recipient_organisation_id"]:
                why = f"names {a['recipient_organisation_id']}"
            elif dec.get("person_identifier"):
                for role, rid, name, ident in people:
                    if ident and (ident.get("scheme"), ident.get("id")) == (dec["person_identifier"]["scheme"],
                                                                            dec["person_identifier"]["id"]):
                        why = (f"names {name}, {dec['person_identifier']['scheme']} {dec['person_identifier']['id']}, "
                               f"{role} ({rid or 'not a resident'})")
                        break
            if not why:
                continue
            on_panel = dec["staff_id"] in panel
            name = staff_name(dec["staff_id"])
            mark = "keep off the panel" if on_panel else "recorded"
            out.append({"declaration_id": dec["id"], "staff_id": dec["staff_id"], "staff_name": name,
                        "interest": dec.get("interest"), "declared_on": dec.get("declared_on"),
                        "declared_written_out": long_date(dec["declared_on"]), "sits_on_the_round_panel": on_panel,
                        "mark_worked_out": mark,
                        "sentence": (f"{dec['id']}: {dec['staff_id']} {name} declared on {long_date(dec['declared_on'])} "
                                     f"an interest, {dec.get('interest')}; it {why}. {dec['staff_id']} "
                                     + (f"sits on the panel of {rnd['id']}: keep off the panel for this application."
                                        if on_panel else f"does not sit on the panel of {rnd['id']}: recorded."))})
        return out

    def gc9(a, decs):
        if not decs:
            return measure("GC-9", "met", f"No interest declaration names {a['recipient_organisation_id']}, its owner of "
                                          "record or a beneficial owner.", a["recipient_organisation_id"], declared_staff=[])
        standing = "keep off the panel" if any(x["sits_on_the_round_panel"] for x in decs) else "recorded"
        return measure("GC-9", standing, " ".join(x["sentence"] for x in decs) + " This criterion never counts against the "
                                                                                 "applicant: it changes who decides.",
                       join([x["declaration_id"] for x in decs]), declared_staff=[x["staff_id"] for x in decs])

    def screening(a: dict) -> dict:
        rnd = round_of(a)
        bus = business_of(d(), a.get("recipient_organisation_id")) or {}
        owner = resident_of(d(), bus.get("owner_resident_id")) or {}
        reports = report_measures(a)
        owed = [owed_measure(o, today()) for o in money_owed_by(d(), a["recipient_organisation_id"],
                                                                bus.get("owner_resident_id"))]
        decs = declarations_for(a, bus, rnd)
        measures = [gc1(a, bus, rnd), gc2(a), gc3(a, rnd), gc4(a, rnd), gc5(a), gc6(a, rnd), gc7(a, reports),
                    gc8(a, owed), gc9(a, decs)]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["criterion"])
        silent = [m for m in measures if m["standing"] == "rules silent"]
        owners = []
        for o in bus.get("beneficial_owners", []):
            res = resident_of(d(), o.get("resident_id")) or {}
            owners.append({"resident_id": o.get("resident_id"), "name": res.get("name") or o.get("name"),
                           "share_percent": o.get("share_percent"),
                           "personal_identifier": res.get("personal_identifier") or o.get("personal_identifier")})
        awarded = a.get("amount_awarded_usd")
        return {**received_only(a), "round": round_view(rnd) if rnd else None, "added_by_the_authority": {
            "day_of_the_screening": long_date(today()),
            "applicant": ({"id": bus["id"], "trading_name": bus.get("trading_name"), "legal_form": bus.get("legal_form"),
                           "owner_of_record": {"resident_id": owner.get("id"), "name": owner.get("name"),
                                               "basis": bus.get("owner_of_record_basis"),
                                               "personal_identifier": owner.get("personal_identifier")} if owner else None,
                           "beneficial_owners": owners} if bus else None),
            "submitted_written_out": long_time(a["submitted_at"]),
            "planned_dates_written_out": f"{long_date(a['planned_dates']['start'])} to {long_date(a['planned_dates']['end'])}",
            "amount_applied_for": usd(a["amount_applied_for_usd"]),
            "amount_awarded": usd(awarded) if awarded is not None else "none; the grants panel decides",
            "grant_reports_owed": reports,
            "money_owed_by_the_applicant_or_its_owner": owed,
            "interest_declarations": decs,
            "criterion_measures": measures,
            "standing_by_criterion": {m["criterion"]: m["standing"] for m in measures},
            "standings_sentence": "; ".join(f"{s[0].upper() + s[1:]}: {join(c)}" for s, c in by.items()) + ".",
            "criteria_silent_sentence": (" ".join(m["sentence"] for m in silent) if silent else
                                         "The criteria cover every point of this application."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/criteria", "get_fund_criteria", "Get the fund and its criteria GC-1 to GC-9",
         "Read the Port Ilvane Community and Environment Fund (grant programme PICEF) and the fund criteria GC-1 to GC-9, "
         "each with its id, title and words. On a limit: an amount equal to the cap meets GC-3; match funding exactly on the "
         "minimum percentage meets GC-4; a budget difference of USD 0.00 meets GC-5; a date on the project window's first or "
         "last day is inside (GC-6); a report received late is not overdue and a report due on the day of the screening is "
         "not overdue (GC-7); a debt due on the day of the screening is not past its due date (GC-8). GC-9 never counts "
         "against the applicant. It judges no application.")
    def get_fund_criteria():
        items = list(d().get("gr_criteria", {}).values())
        fund = next(iter(d().get("gr_fund", {}).values()), None)
        return listing(items, fund=fund, sentence="The fund criteria are GC-1 to GC-9.")

    @reg(app, "get", "/rounds", "list_grant_rounds", "List the rounds of the fund",
         "List the fund's rounds GRD-81 to GRD-85: id, title, opening and closing date and time, status (open, closed, "
         "decided), the cap for one application in USD, the match funding minimum as a percentage of the project cost, the "
         "project window (first and last day), the admitted and excluded applicant types, the panel (chair and members) and "
         "the secretary, and for a decided round the date decided and any publication date set. It reads only.")
    def list_grant_rounds():
        items = [round_view(r) for r in d().get("gr_rounds", {}).values()]
        return listing(items, sentence=f"The fund holds {len(items)} rounds.")

    @reg(app, "get", "/rounds/{round_id}", "get_grant_round", "Get one round of the fund",
         "Read one round: id, title, opening and closing date and time, status, cap in USD, match funding minimum percentage, "
         "project window, admitted and excluded applicant types, the panel and the secretary, and under "
         "added_by_the_authority the dates written out and the panel by name. An id the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def get_grant_round(round_id: str = Path(..., description="The round's id, for example GRD-84.")):
        r = d().get("gr_rounds", {}).get(round_id.strip().upper())
        if r is None:
            raise not_found("grant round", round_id, "The grants system holds no round with that id.")
        return round_view(r)

    @reg(app, "get", "/applications", "list_grant_applications",
         "List grant applications by round, by the day their round closed, or by words",
         "List grant applications as received: id, round, status (submitted, withdrawn, awarded), the recipient "
         "organisation (a business of the registry), title, project sites, planned dates, project cost, amount applied for "
         "and amount awarded (empty until the panel decides). Filters, all optional: round_id; closed_on, a date as "
         "YYYY-MM-DD or the words 'working day before', which the system turns into the working day before the authority "
         "date (Saturdays, Sundays and the holidays of Meridia passed over); status; and words, matching any word over the "
         "id, the title and the recipient. With closed_on, only the rounds whose closing date is that day are read, and only "
         "their submitted applications are listed unless a status is given: a withdrawn application is not listed. The "
         "answer gives the day worked out and the rounds that closed then; when no round closed that day the list is empty "
         "and a sentence says there is nothing to screen. It reads only. Saved screenings are not listed: drafts_on_file "
         "only counts them.")
    def list_grant_applications(
            round_id: str | None = Query(None, description="Only applications of this round, for example GRD-84."),
            closed_on: str | None = Query(None, description="A date as YYYY-MM-DD, or the words working day before."),
            status: str | None = Query(None, description="Only applications with this status, for example submitted."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        rounds = d().get("gr_rounds", {})
        day = None
        extra: dict = {}
        if closed_on:
            if "working day before" in flat(closed_on):
                x = date.fromisoformat(today()) - timedelta(days=1)
                while not is_working_day(x):
                    x -= timedelta(days=1)
                day = x.isoformat()
            else:
                try:
                    day = date.fromisoformat(closed_on.strip()[:10]).isoformat()
                except ValueError:
                    from fastapi import HTTPException
                    raise HTTPException(422, f"closed_on must be a date as YYYY-MM-DD or the words working day before; "
                                             f"{closed_on} is neither. Nothing was listed.")
            closed = [r["id"] for r in rounds.values() if r["closes_at"][:10] == day]
            extra = {"closed_on": day, "closed_on_written_out": long_date(day), "rounds_closed_that_day": closed}
        want = set(words(q or ""))
        items = []
        for a in d().get("gr_applications", {}).values():
            if round_id and a.get("round_id") != round_id.strip().upper():
                continue
            if day is not None and a.get("round_id") not in extra["rounds_closed_that_day"]:
                continue
            if status and flat(a.get("status")) != flat(status):
                continue
            if day is not None and not status and a.get("status") != "submitted":
                continue
            bus = business_of(d(), a.get("recipient_organisation_id")) or {}
            text = " ".join([a["id"], a.get("title", ""), a.get("recipient_organisation_id", ""), bus.get("trading_name", "")])
            if want and not want & set(words(text)):
                continue
            items.append(received_only(a))
        if day is not None:
            if not extra["rounds_closed_that_day"]:
                sentence = f"No round closed on {long_date(day)}. There is nothing to screen."
            else:
                sentence = (f"Rounds that closed on {long_date(day)}: {join(extra['rounds_closed_that_day'])}. "
                            f"{'Submitted applications' if not status else 'Applications'}: "
                            f"{join([i['id'] for i in items]) if items else 'none'}."
                            + ("" if status else " A withdrawn application is not listed."))
            return listing(items, **extra, sentence=sentence)
        looked = "; ".join(x for x in (f"round {round_id}" if round_id else "", f"status {status}" if status else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every application"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The grants system holds no grant application that matches."))

    @reg(app, "get", "/applications/{application_id}", "get_grant_application", "Get one grant application as received",
         "Read one grant application as the applicant sent it: id, round, grant programme, recipient organisation (a business "
         "of the registry), status, title, description, project sites (premises of the registry), planned dates (start and "
         "end), project cost, amount applied for, match funding with each source, budget lines, the amount awarded (empty "
         "until the grants panel decides), the date and time submitted and the documents attached (a document may give "
         "planned dates of its own). Nothing is worked out here: the screening measures each criterion. Saved screenings are "
         "not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_grant_application(application_id: str = app_p):
        return received_only(app_or_404(application_id))

    @reg(app, "get", "/applications/{application_id}/screening", "get_grant_application_screening",
         "Get one grant application with every fund criterion measured",
         "Read one grant application whole, in one call, with each of GC-1 to GC-9 measured. First the application as "
         "received and its round (cap, match funding minimum, project window, admitted and excluded applicant types, panel). "
         "Then, under added_by_the_authority: the applicant from the registry with its legal form, owner of record and "
         "beneficial owners, each with the personal identifier's scheme and id; the amount applied for and the amount awarded "
         "(none until the grants panel decides); each grant report owed by the applicant on an earlier grant, with its "
         "standing (received, overdue, due on the day of the screening, not yet due) and days overdue; each entry of money "
         "owed by the applicant or its owner with its days past due; each interest declaration naming the applicant by its "
         "id, or its owner or a beneficial owner by identifier (scheme and id), with the staff member and whether they sit on "
         "the round's panel; and criterion_measures, one for each criterion with a standing in the words of the marks (met, "
         "not met, disagree, rules silent; for GC-9 keep off the panel, recorded, or met when no declaration names the "
         "applicant), a sentence, a source and the facts it turns on. On a limit: an amount equal to the cap meets GC-3; "
         "match funding exactly on the minimum meets GC-4, the percentage given to one decimal from exact figures; a budget "
         "difference of USD 0.00 meets GC-5; a date on the window's first or last day is inside; GC-6 stands as disagree "
         "when the application form and a document attached give planned dates that fall on either side of the window; a "
         "report received late is not overdue; a debt or report due on the day of the screening is not past due. GC-1 stands "
         "as rules silent for a legal form on neither of the round's lists. It awards nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_grant_application_screening(application_id: str = app_p):
        return screening(app_or_404(application_id))

    @reg(app, "get", "/applications/{application_id}/screenings", "list_grant_screenings",
         "List the screenings saved on a grant application",
         "Read every screening saved on one grant application, oldest first, each with its version number, who wrote it and "
         "when, its rows (criterion, what the application shows, source, mark), its proposal and its summary. A saved "
         "screening is a proposal for the grants panel secretary, not a decision. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_grant_screenings(application_id: str = app_p):
        a = app_or_404(application_id)
        items = a.get("screening_drafts", [])
        return listing(items, application_id=a["id"], sentence=(
            f"{len(items)} saved screening{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No screening is saved on {a['id']}."))

    @reg(app, "post", "/applications/{application_id}/screenings", "save_grant_screening",
         "Save a grant screening for the grants panel secretary (draft)",
         "Save the screening of one grant application: one row for each criterion, each with what the application shows, "
         "the source and a mark (met, not met, disagree, rules silent, keep off the panel, recorded), the proposal (for the "
         "grants panel, every criterion met; for the grants panel, a criterion not met; back to the applicant, the budget "
         "does not add up; for the grants panel secretary, the records disagree; for the grants manager, the criteria do not "
         "cover it) and an optional summary. A row may carry the words of the application's documents it rests on (quotes, "
         "each with the document's id), and the screening may carry questions for the applicant. This is a draft: stored "
         "with who wrote it, a time and a version number, earlier versions kept. It changes nothing else: the "
         "application's status and the amount awarded stay as they were, and nothing is awarded. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above, no row is sent, or a quote is not in "
         "the document it names. An id the system does not hold answers 404 and nothing is saved.")
    def save_grant_screening(body: GrantScreening, application_id: str = app_p):
        a = app_or_404(application_id)
        texts = {x["document_id"]: " ".join(x["text"].split()) for x in documents_of(d(), a, st.settings.municipality_today)}
        wrong = [f"{q.source} is not a document of {a['id']}" if q.source.strip().upper() not in texts else
                 f"the words given for {q.source.strip().upper()} are not in it"
                 for r in body.rows for q in r.quotes
                 if q.source.strip().upper() not in texts
                 or not quoted_in(q.words, texts[q.source.strip().upper()])]
        if wrong:
            raise HTTPException(422, "The screening was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        draft = {"application_id": a["id"], "rows": [{k: v for k, v in r.model_dump().items() if k != "quotes" or v}
                                                     for r in body.rows],
                 "proposal": body.proposal, "summary": body.summary}
        if body.questions_for_the_applicant:
            draft["questions_for_the_applicant"] = body.questions_for_the_applicant
        v = st.add_draft(a, "screening_drafts", draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": (f"Screening version {v['version']} is saved on {a['id']} as a draft. The application itself is "
                            "unchanged and nothing was awarded.")}

    @reg(app, "get", "/reports", "list_grant_reports", "List the grant reports owed by earlier recipients",
         "List the grant reports owed (GRP-): id, the grant application it is owed on, the recipient organisation, the kind, "
         "the due date and the date received (empty when not received), and worked out for the authority date the standing "
         "(received, overdue, due on the day, not yet due) and the days overdue. A report received late is not overdue. One "
         "filter, optional: a recipient organisation id. A list that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_grant_reports(recipient_id: str | None = Query(None, description="A business id, for example BUS-2150.")):
        want = recipient_id.strip().upper() if recipient_id else ""
        recipients = []
        for r in d().get("gr_reports", {}).values():
            if (not want or r.get("recipient_organisation_id") == want) and r["recipient_organisation_id"] not in recipients:
                recipients.append(r["recipient_organisation_id"])
        unique = [m for rid in recipients for m in report_measures({"recipient_organisation_id": rid})]
        looked = f"recipient {want}" if want else "every report"
        return listing(unique, sentence=(f"Looked for: {looked}. Found {len(unique)}." if unique else
                                         f"Looked for: {looked}. The grants system holds no grant report that matches."))

    grants_documents.register(app, ctx)
    grants_monitoring.register(app, ctx)
    grants_claims.register(app, ctx)
    return app
