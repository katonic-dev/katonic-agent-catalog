"""Procurement, part 3: the raw reads of a supplier checked before an award, and the figures the check turns on. Registered
on the procurement app by procurement.build.

A reader that checks a supplier itself reads it here: the check as asked for with the list of the supplier's papers, each
paper's words, the tender's requirements that bear on the supplier, a search of the debarment list by name and by
registered number, one debarment entry, the supplier as the authority records it, the supplier's contracts with their
milestones and the letters on file, the money owed by the supplier or its owner, and a search of the staff interest
declarations by identifier and by name. None of these reads measures a rule, and no search says that an entry or a
declaration is the supplier or its owner. One operation works out the figures: given the facts read off the papers, it
gives each expiry date against the day of the check and the planned award date, each cover against the tender's minimum,
the days a debt is past its due date, the late milestones and the months since a termination in the 36 months, and for each
owner the declarations that hold the same identifier, with a declaration that matches by name alone listed apart. It marks
no rule.
"""

from __future__ import annotations

import re

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, whole_months_between
from ..seed_procurement_papers import paper_of, papers_of, registered
from ..seed_registry import business_of, money_owed_by, name_of, owed_measure, premises_of, resident_of
from .given_text import Figure, SignedFigure
from .licensing_inspections import read_date
from .licensing_shared import join, same_date_months_before

SET_ASIDE = {"ltd", "limited", "plc", "the", "a/s", "and", "&", "co", "company"}
LATE_LIMIT = 3


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def _months(n: int) -> str:
    return f"{n} month{'' if n == 1 else 's'}"


def _usd0(x) -> str:
    return f"USD {x:,.0f}"


def name_words(name: str) -> list[str]:
    """The words of a name, in lower case, with Ltd, Limited and the like set aside."""
    words = re.findall(r"[a-z0-9/&'-]+", (name or "").lower().replace(",", " ").replace(".", " "))
    return [w for w in words if w not in SET_ASIDE]


def how_alike(searched: str, listed: str) -> str | None:
    """How a listed name is like the name searched: the same name once Ltd and the like are set aside, or a name alike that
    shares its first word or two of its words. None when it is neither."""
    a, b = name_words(searched), name_words(listed)
    if not a or not b:
        return None
    if a == b:
        return "the same name"
    shared = [w for w in re.findall(r"[A-Za-z0-9/&'-]+", listed) if w.lower() in a and w.lower() not in SET_ASIDE]
    if a[0] == b[0] or len(shared) >= 2:
        return f"a name alike: it shares the word{'s' if len(shared) > 1 else ''} {' '.join(shared)}"
    return None


def identifier_of(text: str) -> tuple[str, str] | None:
    """MPR 5520-1987 as ("MPR", "5520-1987"); None when the text is not a scheme and an id."""
    found = re.fullmatch(r"\s*([A-Za-z]{2,5})[\s:]+([0-9A-Za-z][0-9A-Za-z-]*)\s*", text or "")
    return (found.group(1).upper(), found.group(2).upper()) if found else None


def same_name(a: str | None, b: str | None) -> bool:
    return bool(a and b) and " ".join(a.lower().split()) == " ".join(b.lower().split())


class ExpiryDate(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper the date is read from, for example SDP-2108-1.")
    date: str = Field(..., min_length=1, description="The day the paper is valid until or its cover ends, as the paper "
                                                     "gives it: 30 March 2027, 30 Mar 2027 or 2027-03-30.")


class CoverAsRead(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The certificate of insurance, for example SDP-2108-2.")
    cover: str = Field(..., min_length=1, description="The cover as the schedule names it, for example: Public liability.")
    sum_usd: Figure = Field(..., ge=0, description="The sum of the cover, in USD, as the schedule gives it.")


class OwnerAsWritten(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The supplier declaration, for example SDP-2108-3.")
    name: str = Field(..., min_length=1, description="The owner's name as the declaration writes it.")
    identifier: str = Field("", description="The identifier as the declaration writes it, scheme and id, for example "
                                            "MPR 5520-1987. Empty where it gives none.")
    share_percent: SignedFigure | None = Field(None, description="The share as the declaration gives it, in per cent.")


class NameAsWritten(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper the name is read from, for example SDP-2108-3.")
    name: str = Field(..., min_length=1, description="A name the supplier goes by: its legal name, a trading name or a "
                                                     "former name.")


class NumberAsWritten(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper the number is read from, for example SDP-2108-3.")
    registered_number: str = Field(..., min_length=1, description="The registered number as the paper writes it, for "
                                                                  "example MC-310874.")


class LateCount(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper that gives its own count, for example a close-out "
                                                         "report, SDP-2158-8.")
    contract_id: str = Field(..., min_length=1, description="The contract the count is for, for example CON-9310.")
    late: int = Field(..., ge=0, description="The count of milestones delivered late, as the paper gives it.")


class FiguresAsked(ForgivingModel):
    tender_id: str = Field(..., min_length=1, description="The tender the check is for, for example TND-9101.")
    expiry_dates: list[ExpiryDate] = Field(default_factory=list, description=(
        "Each day a paper is valid until or its cover ends: the tax clearance certificate, the certificate of insurance."))
    covers: list[CoverAsRead] = Field(default_factory=list, description="Each cover of the schedule of insurance, with its sum.")
    owners: list[OwnerAsWritten] = Field(default_factory=list, description=(
        "Each beneficial owner as the supplier declaration writes it, with the identifier as written."))
    names: list[NameAsWritten] = Field(default_factory=list, description=(
        "Each name the supplier goes by on its papers, to look up on the debarment list."))
    registered_numbers: list[NumberAsWritten] = Field(default_factory=list, description=(
        "Each registered number the papers give, to look up on the debarment list."))
    late_counts: list[LateCount] = Field(default_factory=list, description=(
        "A count of late milestones a paper gives for a contract, beside the performance record's."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    tender_or_404 = app.state.tender_or_404
    sup_p = Path(..., description="The supplier's id: a business of the registry, for example BUS-2108.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def supplier_or_404(supplier_id: str) -> dict:
        b = business_of(d(), supplier_id.strip().upper())
        if b is None:
            raise not_found("supplier", supplier_id, "The registry holds no business with that id, so the procurement system "
                                                     "holds no supplier by it. Nothing else was looked up and nothing was "
                                                     "saved.")
        return b

    def papers(b: dict) -> list[dict]:
        return papers_of(d(), b["id"], st.settings.municipality_today)

    def award_planned(t: dict) -> str | None:
        return next((p["award_planned_on"] for p in d().get("pr_award_plans", []) if p["tender_id"] == t["id"]), None)

    def committee(t: dict) -> list[dict]:
        com = t.get("evaluation_committee") or {}
        ids = [x for x in [com.get("chair"), *com.get("members", [])] if x]
        return [{"staff_id": s, "name": name_of(d(), s), "role": "chair" if s == com.get("chair") else "evaluator"}
                for s in ids]

    def identifier_text(ident: dict | None) -> str | None:
        return f"{ident['scheme']} {ident['id']}" if ident else None

    def declaration_view(dec: dict) -> dict:
        return {"declaration_id": dec["id"], "staff_id": dec["staff_id"], "staff_name": name_of(d(), dec["staff_id"]),
                "person_name": dec.get("person_name"), "identifier": identifier_text(dec.get("person_identifier")),
                "business_id": dec.get("business_id"), "interest": dec.get("interest"), "declared_on": dec.get("declared_on"),
                "declared_written_out": long_date(dec["declared_on"])}

    def entry_view(e: dict) -> dict:
        return {"id": e["id"], "name_listed": e.get("name_listed"),
                "registered_number_listed": e.get("registered_number_listed") or "not recorded",
                "start_date": e["start_date"], "end_date": e["end_date"], "start_written_out": long_date(e["start_date"]),
                "end_written_out": long_date(e["end_date"]), "reason_recorded": e.get("reason_recorded")}

    def search_entries(name: str = "", number: str = "") -> list[dict]:
        out = []
        for e in d().get("pr_debarments", {}).values():
            ways = []
            alike = how_alike(name, e.get("name_listed") or "") if name else None
            if alike:
                ways.append(f"the name {name.strip()}: {alike}")
            listed = (e.get("registered_number_listed") or "").upper()
            if number and listed and listed == number.strip().upper():
                ways.append(f"the number {number.strip().upper()}: the same registered number")
            if ways:
                out.append({**entry_view(e), "found_by": "; ".join(ways)})
        return out

    def state_on(e: dict, day: str) -> str:
        return ("active" if e["start_date"] <= day <= e["end_date"] else
                "expired" if e["end_date"] < day else "not yet started")

    # ------------------------------------------------------------ the check as asked for, and the papers
    @reg(app, "get", "/suppliers/{supplier_id}/check-file", "get_supplier_check_file",
         "Get the check of a supplier for a tender as asked for, with the list of its papers",
         "Read the check before an award as it was asked for: the supplier (a business of the registry, by id and trading "
         "name), the tender (id and title), the day the award is planned, the supplier's bids on the tender, and the list "
         "of the supplier's papers, each with its id (SDP-, the supplier's number and its place), its kind (tax clearance "
         "certificate, tax residence letter, insurance certificate, supplier declaration, covering letter, late milestone "
         "notice, termination letter, completion certificate, close-out report), its title and the contract it is about "
         "where there is one. The words of each paper come with the read of the paper, or here with with_text set to true. "
         "Nothing is worked out and no rule is measured. Saved checks are not part of this read: drafts_on_file only "
         "counts them. A supplier the registry does not hold, or a tender the system does not hold, answers 404 with the id "
         "written out.")
    def get_supplier_check_file(
            supplier_id: str = sup_p,
            tender_id: str = Query(..., description="The tender the check is for, for example TND-9101."),
            with_text: bool = Query(False, description="True to give the words of every paper in the same read.")):
        b = supplier_or_404(supplier_id)
        t = tender_or_404(tender_id)
        items = [{k: v for k, v in x.items() if k != "supplier_id" and (with_text or k != "text")} for x in papers(b)]
        bids = [x["id"] for x in d().get("pr_bids", {}).values()
                if x.get("tender_id") == t["id"] and x.get("tenderer", {}).get("id") == b["id"]]
        planned = award_planned(t)
        holder = d().get("pr_due_diligence_checks", {}).get(f"{b['id']}|{t['id']}", {})
        return {"supplier_id": b["id"], "supplier_name": b.get("trading_name"), "tender_id": t["id"],
                "tender_title": t.get("title"), "award_planned_on": planned,
                "award_planned_written_out": long_date(planned) if planned else None,
                "bids_on_the_tender": bids, "papers": items,
                "drafts_on_file": {"due_diligence_checks": len(holder.get("check_drafts", []))},
                "sentence": (f"The check of {b['id']} for {t['id']} as asked for, with {len(items)} papers: "
                             + "; ".join(f"{x['paper_id']} {x['paper']}" for x in items) + ".")}

    @reg(app, "get", "/supplier-papers/{paper_id}", "get_supplier_paper", "Get the words of one paper of a supplier",
         "Read one paper of a supplier as it was sent or filed: its id, the supplier, its kind, its title, the contract it "
         "is about where there is one, and its words as text. The words are the supplier's, or those of a letter on file: "
         "the system reads nothing in them. A paper id the system does not hold answers 404 with the id written out.")
    def get_supplier_paper(paper_id: str = Path(..., description="The paper's id, for example SDP-2108-2.")):
        paper = paper_of(d(), paper_id, st.settings.municipality_today)
        if paper is None:
            raise not_found("paper", paper_id, "The procurement system holds no paper of a supplier with that id. Nothing "
                                               "else was looked up.")
        return paper

    @reg(app, "get", "/tenders/{tender_id}/requirements", "get_tender_requirements",
         "Get what a tender asks of a supplier",
         "Read what one tender asks of a supplier before an award: the tender's id and title, the minimum public liability "
         "insurance cover it asks for in USD, the documents it requires, the day the award is planned, and the evaluation "
         "committee, each member by staff id and name with the chair named. Raw records: no rule is measured. A tender the "
         "system does not hold answers 404 with the id written out.")
    def get_tender_requirements(tender_id: str = Path(..., description="The tender's id, for example TND-9101.")):
        t = tender_or_404(tender_id)
        planned = award_planned(t)
        return {"tender_id": t["id"], "title": t.get("title"),
                "minimum_public_liability_cover_usd": t.get("minimum_insurance_cover_usd"),
                "documents_required": list(t.get("documents_required", [])), "award_planned_on": planned,
                "award_planned_written_out": long_date(planned) if planned else None,
                "evaluation_committee": committee(t),
                "sentence": (f"{t['id']} asks for public liability cover of at least "
                             f"{_usd0(t.get('minimum_insurance_cover_usd') or 0)}.")}

    # ------------------------------------------------------------ the records, raw
    @reg(app, "get", "/debarment-search", "search_debarment_list", "Search the debarment list by name or registered number",
         "Search the debarment list (DEB-) by a name, by a registered number, or by both. A name finds every entry whose "
         "listed name is the same once Ltd and the like are set aside, or alike: sharing its first word or two of its "
         "words. A number finds every entry listed under the same registered number. Each entry is given with the name and "
         "the number it is listed under, its start date and end date, the reason as recorded, and how it was found. The "
         "search never says that an entry is the supplier: a name alike is only a name alike. Whether an entry is active on "
         "a day is worked out by the operation that works out the figures of a check. Nothing found answers 200 with an "
         "empty list and a sentence.")
    def search_debarment_list(
            name: str | None = Query(None, description="A name to look for, for example Northgate Civil Works Ltd."),
            registered_number: str | None = Query(None, description="A registered number, for example MC-310874.")):
        if not (name or registered_number):
            raise HTTPException(422, "Give a name, a registered number or both. Nothing was looked up.")
        items = search_entries(name or "", registered_number or "")
        looked = " and ".join(x for x in (f"the name {name}" if name else "",
                                          f"the number {registered_number}" if registered_number else "") if x)
        return listing(items, sentence=(f"Looked for {looked}. Found {len(items)}." if items else
                                        f"Looked for {looked}. The debarment list holds no entry with that name, a name "
                                        "alike or that number."))

    @reg(app, "get", "/debarments/{entry_id}", "get_debarment_entry", "Get one entry of the debarment list",
         "Read one entry of the debarment list: its id, the name and the registered number it is listed under, its start "
         "date and end date, and the reason as recorded. Raw record: whether it is active on a day is not worked out here. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_debarment_entry(entry_id: str = Path(..., description="The entry's id, for example DEB-93.")):
        e = d().get("pr_debarments", {}).get(entry_id.strip().upper())
        if e is None:
            raise not_found("debarment entry", entry_id, "The debarment list holds no entry with that id.")
        return entry_view(e)

    def recorded_owners(b: dict) -> list[dict]:
        owners = []
        for o in b.get("beneficial_owners", []):
            res = resident_of(d(), o.get("resident_id")) or {}
            owners.append({"resident_id": o.get("resident_id"), "name": res.get("name") or o.get("name"),
                           "share_percent": o.get("share_percent"),
                           "identifier": identifier_text(res.get("personal_identifier") or o.get("personal_identifier"))})
        return owners

    @reg(app, "get", "/supplier-records/{supplier_id}", "get_supplier_record", "Get a supplier as the authority records it",
         "Read one supplier as the authority records it: id, trading name, the name and the number it is registered under, "
         "legal form, the country it is registered in where it is not Meridia, status, the owner of record (resident id, "
         "name, on what basis, and the personal identifier's scheme and id), each beneficial owner with the share and the "
         "identifier, and the premises it trades from. Raw records: no rule is measured. A supplier the registry does not "
         "hold answers 404 with the id written out.")
    def get_supplier_record(supplier_id: str = sup_p):
        b = supplier_or_404(supplier_id)
        owner = resident_of(d(), b.get("owner_resident_id"))
        prem = premises_of(d(), b.get("premises_id"))
        name, number = registered(d(), b["id"])
        owners = recorded_owners(b)
        return {"id": b["id"], "trading_name": b.get("trading_name"), "registered_name": name, "registered_number": number,
                "legal_form": b.get("legal_form"), "registered_in": b.get("registered_in"), "status": b.get("status"),
                "owner_of_record": ({"resident_id": owner["id"], "name": owner["name"], "basis": b.get("owner_of_record_basis"),
                                     "identifier": identifier_text(owner.get("personal_identifier"))} if owner else None),
                "beneficial_owners": owners,
                "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"]} if prem else None),
                "sentence": f"{b['id']} {b.get('trading_name')}, registered as {name}, {number}."}

    @reg(app, "get", "/supplier-contracts", "list_supplier_contracts",
         "List a supplier's contracts with the authority, with their milestones and letters",
         "List the contracts of one supplier with the authority (CON-): id, title, tender where one is held, value, period, "
         "status (completed or terminated), each milestone with its due date and the date delivered (empty when not "
         "delivered), any termination with its date, whether the record gives it as for the supplier's default and the "
         "reason as recorded, and the letters on file for the contract by paper id and kind. Raw records: which milestones "
         "were late in the 36 months, and the months since a termination, are worked out by the operation that works out "
         "the figures of a check. A supplier with no contract answers 200 with an empty list and a sentence.")
    def list_supplier_contracts(supplier_id: str = Query(..., description="The supplier's id, for example BUS-2108.")):
        b = supplier_or_404(supplier_id)
        held = papers(b)
        items = []
        for c in sorted((c for c in d().get("pr_contracts", {}).values() if c.get("supplier_id") == b["id"]),
                        key=lambda c: c["id"]):
            items.append({"id": c["id"], "title": c["title"], "tender_id": c.get("tender_id"), "value_usd": c.get("value_usd"),
                          "period": dict(c.get("period") or {}), "status": c.get("status"),
                          "milestones": [{"number": m["number"], "title": m["title"], "due_on": m["due_on"],
                                          "delivered_on": m.get("delivered_on")} for m in c.get("milestones", [])],
                          "termination": dict(c["termination"]) if c.get("termination") else None,
                          "letters": [{"paper_id": p["paper_id"], "paper": p["paper"]} for p in held
                                      if p.get("contract_id") == c["id"]]})
        return listing(items, sentence=(f"{b['id']} holds {len(items)} contract{'' if len(items) == 1 else 's'} with the "
                                        "authority." if items else f"{b['id']} holds no contract with the authority."))

    @reg(app, "get", "/supplier-money-owed", "list_supplier_money_owed", "List the money owed by a supplier or its owner",
         "List every entry of money owed to the authority by one supplier and by its owner of record, as the register holds "
         "it, paid or not: id, the party, the kind, the amount in USD, the date due, whether it is paid and when, and the "
         "reason. Raw records: the days past a due date are worked out by the operation that works out the figures of a "
         "check. Nothing owed answers 200 with an empty list and a sentence.")
    def list_supplier_money_owed(party_id: str = Query(..., description="The supplier's id, for example BUS-2155.")):
        b = supplier_or_404(party_id)
        parties = [b["id"]] + ([b["owner_resident_id"]] if b.get("owner_resident_id") else [])
        items = [{**o, "party_name": name_of(d(), o.get("party_id"))} for o in money_owed_by(d(), *parties)]
        looked = " and ".join(parties)
        return listing(items, sentence=(f"Money owed by {looked}: {len(items)} entr{'y' if len(items) == 1 else 'ies'}." if items
                                        else f"The register holds no money owed by {looked}."))

    @reg(app, "get", "/interest-declaration-search", "search_interest_declarations",
         "Search the staff interest declarations by identifier and by name",
         "Search the interest declarations of the authority's staff by a personal identifier (scheme and id, for example "
         "MPR 5520-1987), by a person's name, or by both. Each declaration found is given with the staff member by id and "
         "name, the person or business it names, the identifier it gives, the interest and the day declared, and how it was "
         "found: the same identifier, or the same name. A declaration found by name alone is a name alike and not a match: "
         "the search says so and never says that the person is the same. Whether the staff member sits on a tender's "
         "evaluation committee is in the tender's requirements. Nothing found answers 200 with an empty list and a sentence.")
    def search_interest_declarations(
            identifier: str | None = Query(None, description="Scheme and id, for example MPR 5520-1987."),
            name: str | None = Query(None, description="A person's name, for example Nessa Halleran.")):
        if not (identifier or name):
            raise HTTPException(422, "Give an identifier, a name or both. Nothing was looked up.")
        want = identifier_of(identifier or "")
        if identifier and want is None:
            raise HTTPException(422, f"{identifier} is not a scheme and an id, such as MPR 5520-1987. Nothing was looked up.")
        items = []
        for dec in d().get("rg_interest_declarations", {}).values():
            ident = dec.get("person_identifier")
            same_id = bool(want and ident and (ident["scheme"].upper(), ident["id"].upper()) == want)
            if same_id:
                items.append({**declaration_view(dec), "found_by": "the same identifier"})
            elif name and same_name(name, dec.get("person_name")):
                items.append({**declaration_view(dec), "found_by": "the same name, with another identifier or none: a "
                                                                   "name alike, not a match"})
        return listing(items, sentence=(f"Found {len(items)} declaration{'' if len(items) == 1 else 's'}." if items else
                                        "No interest declaration holds that identifier or that name."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/suppliers/{supplier_id}/due-diligence-figures", "work_out_due_diligence_figures",
         "Work out the dates, sums, days, counts and look-ups of a supplier check (reads only)",
         "Given a supplier, the tender and the facts read off the supplier's papers (each expiry date, each cover and its "
         "sum, each owner with the identifier as written, each name and registered number the papers give, and any count of "
         "late milestones a paper gives), work out the figures the due diligence rules turn on, for the day of the check. "
         "Each expiry date against the day of the check (a paper valid until the day of the check is in date) and against "
         "the day the award is planned. Each cover against the tender's minimum (cover equal to the minimum is at least "
         "it). Each debarment entry the names and numbers find, with how it was found and whether it is active on the day "
         "of the check and on the planned award day (an entry runs to the end of its end date). Each entry of money owed by "
         "the supplier or its owner with the days past its due date (a debt due on the day of the check is not past due). "
         "Each termination with the months since it and whether it falls in the 36 months up to the day of the check (on or "
         "after the same date 36 months before), with the record's reason. The milestones delivered late in the 36 months "
         "by the performance record, and the count in all where a paper gives its own count for a contract. For each owner "
         "as written, the declarations that hold the same identifier, each with the staff member and whether they sit on "
         "the tender's evaluation committee, and apart, the declarations that match by name alone: a name alike, not a "
         "match. Sums and look-ups only: it marks no rule, saves nothing and changes nothing. A paper that is not the "
         "supplier's, or a date it cannot read, is refused with 422. A supplier or a tender the system does not hold "
         "answers 404.")
    def work_out_due_diligence_figures(supplier_id: str = sup_p, body: FiguresAsked = Body(...)):
        b = supplier_or_404(supplier_id)
        t = tender_or_404(body.tender_id)
        held = {p["paper_id"]: p for p in papers(b)}
        given = (list(body.expiry_dates) + list(body.covers) + list(body.owners) + list(body.names)
                 + list(body.registered_numbers) + list(body.late_counts))
        faults = [f"{x.paper_id} is not a paper of {b['id']}" for x in given if x.paper_id.strip().upper() not in held]
        read = []
        for x in body.expiry_dates:
            iso = read_date(x.date)
            if iso is None:
                faults.append(f"the date given for {x.paper_id} is not a date the system can read")
            read.append((x.paper_id.strip().upper(), iso))
        contracts = {c["id"]: c for c in d().get("pr_contracts", {}).values() if c.get("supplier_id") == b["id"]}
        faults += [f"{x.contract_id} is not a contract of {b['id']}" for x in body.late_counts
                   if x.contract_id.strip().upper() not in contracts]
        faults += [f"{x.identifier} is not a scheme and an id" for x in body.owners
                   if x.identifier.strip() and identifier_of(x.identifier) is None]
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) + ". Nothing was saved.")
        day = today()
        award = award_planned(t)
        start = same_date_months_before(day, 36)

        # the expiry dates
        dates = []
        for pid, iso in read:
            kind = held[pid]["paper"]
            on_day = iso >= day
            if iso == day:
                first = "the day of the check, and is in date on it"
            elif on_day:
                first = f"in date on the day of the check, {_days(days_between(day, iso))} left"
            else:
                first = f"expired {_days(days_between(iso, day))} before the day of the check"
            on_award = bool(award) and iso >= award
            if not award:
                second = "no award day is planned"
            elif on_award:
                second = f"in date on the planned award day, {long_date(award)}"
            else:
                second = f"not in date on the planned award day, {long_date(award)}: it ends {_days(days_between(iso, award))} before it"
            dates.append({"paper_id": pid, "paper": kind, "date": iso, "date_written_out": long_date(iso),
                          "in_date_on_the_day_of_the_check": on_day,
                          "days_left": days_between(day, iso) if on_day else 0,
                          "days_expired": days_between(iso, day) if not on_day else 0,
                          "in_date_on_the_award_day": on_award,
                          "days_short_of_the_award_day": days_between(iso, award) if award and not on_award else 0,
                          "sentence": f"{pid} ({kind}), valid until {long_date(iso)}: {first}; {second}."})

        # the covers
        minimum = t.get("minimum_insurance_cover_usd") or 0
        covers = []
        for x in body.covers:
            enough = x.sum_usd >= minimum
            said = (f"equal to the tender's minimum of {_usd0(minimum)}, which is at least it" if x.sum_usd == minimum else
                    f"{'at least' if enough else 'under'} the tender's minimum of {_usd0(minimum)}")
            covers.append({"paper_id": x.paper_id.strip().upper(), "cover": x.cover.strip(), "sum_usd": x.sum_usd,
                           "minimum_usd": minimum, "at_least_the_minimum": enough,
                           "sentence": f"{x.paper_id.strip().upper()}, {x.cover.strip()}: {_usd0(x.sum_usd)}, {said}."})

        # the debarment list
        debarment, seen = [], set()
        asked = ([("name", x.name.strip(), x.paper_id.strip().upper(), search_entries(name=x.name)) for x in body.names]
                 + [("number", x.registered_number.strip(), x.paper_id.strip().upper(),
                     search_entries(number=x.registered_number)) for x in body.registered_numbers])
        for what, value, pid, found in asked:
            entries = []
            for e in found:
                raw = d()["pr_debarments"][e["id"]]
                state, at_award = state_on(raw, day), (state_on(raw, award) if award else None)
                entries.append({**e, "state_on_the_day_of_the_check": state, "active_on_the_award_day": at_award == "active",
                                "sentence": (f"{e['id']}, listed as {e['name_listed']}, registered number "
                                             f"{e['registered_number_listed']}, "
                                             f"{e['start_written_out']} to {e['end_written_out']}, reason recorded "
                                             f"\"{e['reason_recorded']}\": found by {e['found_by']}; {state} on the day "
                                             "of the check.")})
                seen.add(e["id"])
            debarment.append({"searched": what, "value": value, "paper_id": pid, "entries": entries,
                              "sentence": (f"The {what} {value} ({pid}) finds " + (" ".join(x["sentence"] for x in entries)
                                                                                   if entries else "no entry.") )})

        # the money owed
        owed = [owed_measure(o, day) for o in money_owed_by(d(), b["id"], b.get("owner_resident_id"))]
        for o in owed:
            o["past_due"] = o["standing"] == "unpaid past due"

        # the terminations and the late milestones
        terminations, late_by_contract = [], {}
        for c in sorted(contracts.values(), key=lambda c: c["id"]):
            term = c.get("termination")
            if term:
                inside = term["terminated_on"] >= start
                n = whole_months_between(term["terminated_on"], day)
                terminations.append({"contract_id": c["id"], "terminated_on": term["terminated_on"],
                                     "terminated_written_out": long_date(term["terminated_on"]), "months_since": n,
                                     "inside_the_36_months": inside,
                                     "for_supplier_default_by_the_record": bool(term.get("for_supplier_default")),
                                     "reason_recorded": term.get("reason_recorded"),
                                     "sentence": (f"{c['id']} ({c['title']}) was terminated on "
                                                  f"{long_date(term['terminated_on'])}, {_months(n)} before the day of the "
                                                  f"check: {'inside' if inside else 'outside'} the 36 months from "
                                                  f"{long_date(start)}. The record gives the reason \"{term.get('reason_recorded')}\".")})
            late_by_contract[c["id"]] = [
                {"contract_id": c["id"], "number": m["number"], "title": m["title"], "due_on": m["due_on"],
                 "delivered_on": m["delivered_on"], "days_late": days_between(m["due_on"], m["delivered_on"])}
                for m in c.get("milestones", [])
                if m.get("delivered_on") and m["delivered_on"] > m["due_on"] and m["delivered_on"] >= start]
        n = sum(len(v) for v in late_by_contract.values())
        each = "; ".join(f"{cid}, {len(v)} late of {len(contracts[cid]['milestones'])}" for cid, v in late_by_contract.items())
        others = []
        for x in body.late_counts:
            cid = x.contract_id.strip().upper()
            total = n - len(late_by_contract.get(cid, [])) + x.late
            others.append({"paper_id": x.paper_id.strip().upper(), "contract_id": cid, "late_on_the_contract": x.late,
                           "late_in_all": total, "under_the_limit": total < LATE_LIMIT,
                           "sentence": (f"By {x.paper_id.strip().upper()}: {x.late} late on {cid}, so {total} in all: "
                                        f"{'under 3' if total < LATE_LIMIT else 'exactly 3' if total == LATE_LIMIT else '3 or more'}.")})
        milestones = {"by_the_performance_record": n, "under_the_limit": n < LATE_LIMIT,
                      "late": [m for v in late_by_contract.values() for m in v], "by_other_papers": others,
                      "sentence": (f"By the performance record: {n} milestone{'' if n == 1 else 's'} delivered late in the "
                                   f"36 months from {long_date(start)}" + (f" ({each})" if each else ", no contract held")
                                   + f": {'under 3' if n < LATE_LIMIT else 'exactly 3' if n == LATE_LIMIT else '3 or more'}."
                                   + "".join(" " + o["sentence"] for o in others))}

        # the owners and the declarations
        on_committee = {m["staff_id"] for m in committee(t)}
        owners = []
        for x in body.owners:
            want = identifier_of(x.identifier) if x.identifier.strip() else None
            same, alike = [], []
            for dec in d().get("rg_interest_declarations", {}).values():
                ident = dec.get("person_identifier")
                view = {**declaration_view(dec), "sits_on_the_evaluation_committee": dec["staff_id"] in on_committee}
                if want and ident and (ident["scheme"].upper(), ident["id"].upper()) == want:
                    same.append(view)
                elif same_name(x.name, dec.get("person_name")):
                    alike.append(view)
            written = x.identifier.strip() or "no identifier"
            parts = [f"{d_['declaration_id']}: {d_['staff_id']} {d_['staff_name']} declared an interest in "
                     f"{d_['person_name']}, {d_['identifier']}, the same identifier. {d_['staff_id']} "
                     + ("sits" if d_["sits_on_the_evaluation_committee"] else "does not sit")
                     + f" on the evaluation committee of {t['id']}." for d_ in same]
            parts += [f"{d_['declaration_id']}: {d_['staff_id']} {d_['staff_name']} declared an interest in "
                      f"\"{d_['person_name']}\", {d_['identifier'] or 'no identifier'}: the same name with another "
                      "identifier, a name alike and not a match." for d_ in alike]
            owners.append({"paper_id": x.paper_id.strip().upper(), "name": x.name.strip(), "identifier_as_written": written,
                           "share_percent": x.share_percent, "same_identifier": same, "name_alike_not_a_match": alike,
                           "sentence": (f"{x.name.strip()}, {written}: " + (" ".join(parts) if parts else
                                                                           "no declaration holds that identifier or that "
                                                                           "name."))})

        owner = resident_of(d(), b.get("owner_resident_id"))
        return {"supplier_id": b["id"], "tender_id": t["id"], "day_of_the_check": long_date(day), "day_of_the_check_iso": day,
                "award_planned_on": award, "award_planned_written_out": long_date(award) if award else None,
                "thirty_six_months_from": start, "thirty_six_months_from_written_out": long_date(start),
                "expiry_dates": dates, "covers": covers, "debarment": debarment, "money_owed": owed,
                "terminations": terminations, "milestones": milestones, "owners": owners,
                "records_read": {"supplier_id": b["id"], "supplier_name": b.get("trading_name"),
                                 "owner_resident_id": (owner or {}).get("id"),
                                 "beneficial_owner_ids": [o.get("resident_id") for o in b.get("beneficial_owners", [])
                                                          if o.get("resident_id")],
                                 "beneficial_owners": recorded_owners(b),
                                 "contracts_held": [{"id": c["id"], "title": c["title"], "status": c.get("status"),
                                                     "value_usd": c.get("value_usd"), "period": dict(c.get("period") or {}),
                                                     "milestones": len(c.get("milestones", []))}
                                                    for c in sorted(contracts.values(), key=lambda c: c["id"])],
                                 "bids": [x["id"] for x in d().get("pr_bids", {}).values()
                                          if x.get("tender_id") == t["id"] and x.get("tenderer", {}).get("id") == b["id"]],
                                 "contracts": sorted(contracts), "money_owed": [o["id"] for o in owed],
                                 "debarment_entries": sorted(seen), "evaluation_committee": committee(t),
                                 "minimum_cover_usd": minimum},
                "sentence": "Sums and look-ups only, worked out for the day of the check. No rule is marked and nothing was saved."}
