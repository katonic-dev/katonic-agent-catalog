"""Licensing, part 10: the raw reads of a business licence application and the sums it turns on. Registered on the
licensing app by licensing.build.

A reader that checks an application itself reads it here: the application as received with the list of its documents,
each document's words, the business with its owner and its premises as the authority records them, the money owed by a
business or a person, a person's licences with any revocation, and the inspections of a premises. None of these reads
measures a rule. One operation works out the figures: given the facts read off the documents, it gives each document in
date or not on the day of the check, the days each debt is past its due date, the months since each revocation and each
inspection with the window it falls in or before, and the fee table's band and fee for each floor area. It marks no rule.
"""

from __future__ import annotations

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, whole_months_between
from ..seed_licensing import FEE_BANDS, fee_for
from ..seed_licensing_documents import document_of, documents_of
from ..seed_licensing_inspections import reports_at
from ..seed_licensing_renewals import licences_of_resident
from ..seed_registry import business_of, businesses_owned_by, money_owed_by, name_of, premises_of, resident_of
from .given_text import Figure
from .licensing_inspections import read_date
from .licensing_shared import same_date_months_before

class DocumentExpiry(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The document's id, for example LAD-5101-4.")
    expires_on: str = Field(..., min_length=1, description=(
        "The date the document's words give as its end: the date of expiry, the end of the term or of the period of "
        "cover, or the date it is valid until. As 2027-06-18, 18 Jun 2027 or 18 June 2027."))


class FloorArea(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the area, for example: the application form, or "
                                                   "the stated total of LAD-5104-4.")
    floor_area_sqm: Figure = Field(..., ge=0, description="The floor area in square metres, as the record gives it.")


class Room(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The floor plan's id, for example LAD-5123-4.")
    room: str = Field("", description="The room's name as the plan writes it.")
    area_sqm: Figure = Field(..., ge=0, description="The room's area in square metres, as the plan gives it.")


class FiguresAsked(ForgivingModel):
    documents: list[DocumentExpiry] = Field(default_factory=list, description=(
        "Each document with the end date its words give. A document with no end date is left out."))
    floor_areas: list[FloorArea] = Field(default_factory=list, description=(
        "Each floor area a record gives: the application form, a floor plan's stated total, and so on."))
    rooms: list[Room] = Field(default_factory=list, description=(
        "The rooms of a floor plan's schedule of areas, one item for each room. The system adds them up for each plan "
        "and gives the band and fee of the total too."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def application(application_id: str) -> dict:
        a = d().get("lc_licence_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("licence application", application_id, "The licensing system holds no licence application with "
                                                                    "that id. Nothing else was looked up and nothing was saved.")
        return a

    def address(prem: dict | None) -> str | None:
        return f"{prem['address']}, {prem['district']}" if prem else None

    # ------------------------------------------------------------ the application and its documents
    @reg(app, "get", "/licence-applications/{application_id}/file", "get_licence_application_file",
         "Get one licence application as received, with the list of its documents",
         "Read one business licence application as the applicant sent it: the form (business id and the name the "
         "applicant gives it, the applicant's resident id and name, the licence kind, the activity, the premises id and "
         "address, or where the applicant means to trade when the application names no premises, the floor area the form "
         "gives, the fee paid, what the applicant says) and the list of its documents, each with its id (LAD- and the "
         "application's number and place), its kind and its title. The words of each document come with the read of the "
         "document, or here with with_text set to true. Nothing is worked out and no rule is measured: the expiry dates and "
         "the floor plan's areas are in the documents' words. Saved checks are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out.")
    def get_licence_application_file(
            application_id: str = Path(..., description="The licence application's id, for example LAP-5101."),
            with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        bus = business_of(d(), a.get("business_id"))
        applicant = resident_of(d(), a.get("applicant_resident_id"))
        prem = premises_of(d(), a.get("premises_id"))
        docs = [{k: v for k, v in x.items() if k != "application_id" and (with_text or k != "text")}
                for x in documents_of(d(), a)]
        return {"id": a["id"], "status": a["status"], "submitted_on": a["submitted_on"],
                "submitted_written_out": long_date(a["submitted_on"]),
                "business_id": a.get("business_id"), "business_name": (bus or {}).get("trading_name"),
                "applicant_resident_id": a.get("applicant_resident_id"), "applicant_name": (applicant or {}).get("name"),
                "licence_kind": a.get("licence_kind"), "activity": a.get("activity"),
                "premises_id": a.get("premises_id"), "premises_address": address(prem),
                "premises_described": a.get("premises_described"),
                "floor_area_sqm": a.get("floor_area_sqm"), "fee_paid_usd": a.get("fee_paid_usd"),
                "applicant_says": a.get("applicant_says", ""), "documents": docs,
                "drafts_on_file": {"licence_application_checks": len(a.get("check_drafts", []))},
                "sentence": (f"{a['id']} as received, with {len(docs)} document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['document']}" for x in docs) + ".")}

    @reg(app, "get", "/application-documents/{document_id}", "get_application_document",
         "Get the words of one document of a licence application",
         "Read one document of a business licence application, as the applicant sent it: its id, the application it "
         "belongs to, its kind (proof of identity of the owner, lease or title, public liability insurance, food hygiene "
         "certificate of the person in charge, floor plan, waste disposal contract), its title and its words as text. "
         "The words are the applicant's: the system reads nothing in them. A document id the system does not hold "
         "answers 404 with the id written out.")
    def get_application_document(document_id: str = Path(..., description="The document's id, for example LAD-5101-4.")):
        doc = document_of(d(), document_id)
        if doc is None:
            raise not_found("document", document_id, "The licensing system holds no document of a licence application with "
                                                      "that id. Nothing else was looked up.")
        return doc

    # ------------------------------------------------------------ the records, raw
    @reg(app, "get", "/business-records/{business_id}", "get_business_record",
         "Get a business with its owner and its premises as the authority records them",
         "Read one business as the authority's register holds it: id, trading name, activity, kind, status, the date "
         "registered, the owner of record (resident id, name, address, personal number, and on what basis the person is "
         "the owner), the beneficial owners with their shares, the history of the business, and the premises the business "
         "trades from with its address, district, zone, whether it is in the heritage area and each heritage consent with "
         "its reference, its use and the date issued. Raw records: no rule is measured. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_business_record(business_id: str = Path(..., description="The business id, for example BUS-2101.")):
        bus = business_of(d(), business_id.strip().upper())
        if bus is None:
            raise not_found("business", business_id, "The register holds no business with that id. Nothing else was looked up.")
        owner = resident_of(d(), bus.get("owner_resident_id"))
        prem = premises_of(d(), bus.get("premises_id"))
        return {"id": bus["id"], "trading_name": bus["trading_name"], "activity": bus.get("activity"), "kind": bus.get("kind"),
                "status": bus.get("status"), "registered_on": bus.get("registered_on"),
                "owner": ({"resident_id": owner["id"], "name": owner["name"], "address": owner.get("address"),
                           "personal_number": (owner.get("personal_identifier") or {}).get("id"),
                           "basis": bus.get("owner_of_record_basis")} if owner else None),
                "beneficial_owners": [{"resident_id": o.get("resident_id"),
                                       "name": name_of(d(), o.get("resident_id")) or o.get("name"),
                                       "share_percent": o.get("share_percent")} for o in bus.get("beneficial_owners", [])],
                "history": bus.get("history", []),
                "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"],
                              "zone": prem["zone"], "heritage_area": prem.get("heritage_area"),
                              "heritage_consents": prem.get("heritage_consents", [])} if prem else None),
                "sentence": (f"{bus['id']} {bus['trading_name']}, owner of record "
                             f"{(owner or {}).get('id', 'none')} {(owner or {}).get('name', '')}".rstrip() + ", "
                             + (f"trading from {prem['id']}, {prem['address']}." if prem else "with no premises on the register."))}

    @reg(app, "get", "/money-owed-records", "list_money_owed_records", "List the money owed by a business or a person",
         "List every entry of money owed to the authority by one party, as the register holds it, paid or not: id, the "
         "party, the kind (fine or unpaid fee), the amount in USD, the date due, whether it is paid and when, and the "
         "reason. A business id also lists the money owed by the business's owner. Raw records: the days past a due date "
         "are worked out by the operation that works out the figures of an application. A party with nothing owed answers "
         "200 with an empty list and a sentence.")
    def list_money_owed_records(party_id: str = Query(..., description="A business or resident id, for example BUS-2121 or RES-3123.")):
        want = party_id.strip().upper()
        bus = business_of(d(), want)
        parties = [want] + ([bus["owner_resident_id"]] if bus and bus.get("owner_resident_id") else [])
        items = [{**o, "party_name": name_of(d(), o.get("party_id"))} for o in money_owed_by(d(), *parties)]
        looked = " and ".join(parties)
        return listing(items, sentence=(f"Money owed by {looked}: {len(items)} entr{'y' if len(items) == 1 else 'ies'}." if items
                                        else f"The register holds no money owed by {looked}."))

    @reg(app, "get", "/licence-records", "list_person_licences", "List a person's licences, with any revocation",
         "List every licence whose holder is the resident, or whose business the resident owns: id, business, licence "
         "kind, premises, status, the dates issued and expiring, and the date of any revocation with its reason. Raw "
         "records: how long ago a revocation was is worked out by the operation that works out the figures of an "
         "application. A resident with no licence answers 200 with an empty list and a sentence.")
    def list_person_licences(resident_id: str = Query(..., description="The resident id, for example RES-3121.")):
        want = resident_id.strip().upper()
        lics = licences_of_resident(d(), want, [b["id"] for b in businesses_owned_by(d(), want)])
        items = [{"id": x["id"], "business_id": x.get("business_id"), "business_name": name_of(d(), x.get("business_id")),
                  "kind": x.get("kind"), "premises_id": x.get("premises_id"), "status": x.get("status"),
                  "issued_on": x.get("issued_on"), "expires_on": x.get("expires_on"), "revoked_on": x.get("revoked_on"),
                  "revocation_reason": x.get("revocation_reason")} for x in lics]
        return listing(items, sentence=(f"{len(items)} licence{'' if len(items) == 1 else 's'} held by {want} or a business "
                                        f"{want} owns." if items else f"The licensing system holds no licence of {want} or "
                                                                     f"of a business {want} owns."))

    @reg(app, "get", "/premises-inspections", "list_premises_inspections", "List the inspections of a premises",
         "List every inspection report of one premises, latest first: id, kind (food or building), the date inspected, "
         "the outcome (passed, or findings), the purpose and the business. Raw records: how long ago an inspection was is "
         "worked out by the operation that works out the figures of an application. A premises with no inspection answers "
         "200 with an empty list and a sentence.")
    def list_premises_inspections(premises_id: str = Query(..., description="The premises id, for example PRM-1104.")):
        want = premises_id.strip().upper()
        items = [{"id": r["id"], "kind": r.get("kind"), "inspected_on": r.get("inspected_on"), "outcome": r.get("outcome"),
                  "purpose": r.get("purpose"), "business_id": r.get("business_id")} for r in reports_at(d(), want)]
        return listing(items, sentence=(f"{len(items)} inspection report{'' if len(items) == 1 else 's'} of {want}." if items
                                        else f"The licensing system holds no inspection report of {want}."))

    # ------------------------------------------------------------ the sums
    @reg(app, "post", "/licence-applications/{application_id}/figures", "work_out_licence_figures",
         "Work out the dates, days, months and fees of a licence application (reads only)",
         "Given a business licence application and the facts read off its documents (each document's end date, each "
         "floor area a record gives, the rooms of a floor plan), work out the figures the licence rules turn on, for the "
         "day of the check. For each document: in date or not, with the days between its end date and the day of the "
         "check (a document whose end date is the day of the check is in date). For each entry of money owed by the "
         "business or its owner: the days past its due date (a debt due on the day of the check is not past due; a paid "
         "debt is not past due). For each licence of the owner that was revoked: the whole months since, the first day of "
         "the window of 24 months, and whether the revocation falls inside it or how many days before it. For each "
         "inspection of the premises named: the whole months since, the first day of the window of 12 months, and whether "
         "it falls inside. For a floor plan's rooms: their total. For each floor area and each total: the fee table's "
         "band and fee for the licence kind, and how far the fee paid is short or over. records_read names the records the "
         "sums were drawn from. Sums only: it marks no rule, saves nothing and changes nothing. A document id that is not "
         "a document of the application, or a date it cannot read, is refused with 422. An application id the system does "
         "not hold answers 404.")
    def work_out_licence_figures(
            application_id: str = Path(..., description="The licence application's id, for example LAP-5101."),
            body: FiguresAsked | None = Body(None)):
        a = application(application_id)
        body = body or FiguresAsked()
        day = today()
        held = {x["document_id"]: x for x in documents_of(d(), a)}
        faults = [f"{x.document_id} is not a document of {a['id']}" for x in list(body.documents) + list(body.rooms)
                  if x.document_id.strip().upper() not in held]
        dates = {}
        for x in body.documents:
            iso = read_date(x.expires_on)
            if iso is None:
                faults.append(f"{x.expires_on} is not a date the system can read for {x.document_id}")
            dates[x.document_id.strip().upper()] = iso
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(faults) + ". Nothing was saved.")

        documents = []
        for ident, iso in dates.items():
            days = days_between(day, iso)
            in_date = iso >= day
            when = ("the day of the check" if days == 0 else
                    f"{abs(days):,} day{'' if abs(days) == 1 else 's'} {'after' if days > 0 else 'before'} the day of the check")
            documents.append({"document_id": ident, "document": held[ident]["document"], "expires_on": iso,
                              "expires_written_out": long_date(iso), "days_after_the_check": days, "in_date": in_date,
                              "sentence": f"{ident}, the {held[ident]['document']}, ends on {long_date(iso)}, {when}, "
                                          f"{long_date(day)}: {'in date' if in_date else 'not in date'}."})

        bus = business_of(d(), a.get("business_id"))
        owner_id = (bus or {}).get("owner_resident_id")
        owed = []
        for o in money_owed_by(d(), a.get("business_id"), owner_id):
            past = 0 if o.get("paid") else max(0, days_between(o["due_on"], day))
            what = f"{o['id']}, {'an' if o['kind'][:1] in 'aeiou' else 'a'} {o['kind']} of USD {o['amount_usd']:,} due {long_date(o['due_on'])}"
            text = (f"{what}, was paid on {long_date(o['paid_on'])}: not past due." if o.get("paid") else
                    f"{what}, is unpaid and {past} day{'' if past == 1 else 's'} past its due date." if past else
                    f"{what}, is unpaid and not past its due date on {long_date(day)}.")
            owed.append({"id": o["id"], "party_id": o.get("party_id"), "amount_usd": o.get("amount_usd"),
                         "due_on": o["due_on"], "paid": bool(o.get("paid")), "paid_on": o.get("paid_on"),
                         "days_past_due": past, "past_due": past > 0, "sentence": text})

        def window(months: int, items: list, when_key: str, what) -> dict:
            start = same_date_months_before(day, months)
            out = []
            for x in items:
                on = x[when_key]
                inside = start <= on <= day
                since = whole_months_between(on, day)
                before = 0 if inside else days_between(on, start)
                where = (f"inside the window that starts on {long_date(start)}" if inside else
                         f"{before} day{'' if before == 1 else 's'} before the window that starts on {long_date(start)}")
                out.append({**what(x), "on": on, "on_written_out": long_date(on),
                            "whole_months_since": since, "inside_the_window": inside,
                            "days_before_the_window": before,
                            "sentence": f"{what(x)['sentence_start']} on {long_date(on)}, {since} whole "
                                        f"month{'' if since == 1 else 's'} before the day of the check, {where}."})
            for x in out:
                x.pop("sentence_start")
            return {"window_months": months, "window_starts": start, "window_starts_written_out": long_date(start),
                    "items": out}

        lics = licences_of_resident(d(), owner_id, [b["id"] for b in businesses_owned_by(d(), owner_id)])
        revocations = window(24, [x for x in lics if x.get("revoked_on") and x["revoked_on"] <= day], "revoked_on",
                             lambda x: {"id": x["id"], "business_id": x.get("business_id"),
                                        "sentence_start": f"{x['id']} of {x.get('business_id')} was revoked"})
        prem = premises_of(d(), a.get("premises_id"))
        inspections = window(12, [r for r in reports_at(d(), (prem or {}).get("id")) if r["inspected_on"] <= day],
                             "inspected_on",
                             lambda r: {"id": r["id"], "kind": r.get("kind"), "outcome": r.get("outcome"),
                                        "sentence_start": f"{r['id']}, a {r.get('kind')} inspection with the outcome "
                                                          f"{r.get('outcome')}, was made"})

        rooms = []
        for ident in dict.fromkeys(x.document_id.strip().upper() for x in body.rooms):
            mine = [x for x in body.rooms if x.document_id.strip().upper() == ident]
            tenths = sum(round(x.area_sqm * 10) for x in mine)
            total = tenths / 10
            rooms.append({"document_id": ident, "rooms_counted": len(mine), "total_sqm": total,
                          "sentence": f"The {len(mine)} rooms of {ident} add up to {total:.1f} square metres."})

        kind, paid = a.get("licence_kind"), a.get("fee_paid_usd")
        areas = [(x.by.strip(), x.floor_area_sqm) for x in body.floor_areas] + [
            (f"the rooms of {r['document_id']} added up", r["total_sqm"]) for r in rooms]
        readings = []
        if kind in FEE_BANDS:
            for by, area in areas:
                band, fee = fee_for(kind, area)
                gap = ("which matches the fee paid" if fee == paid else f"short by USD {fee - paid:,}" if fee > paid
                       else f"over by USD {paid - fee:,}")
                shown = f"{area:g}"
                readings.append({"by": by, "floor_area_sqm": area, "band": band, "fee_usd": fee,
                                 "short_by_usd": max(0, fee - paid), "over_by_usd": max(0, paid - fee),
                                 "sentence": f"By {by}, {shown} square metres: band {band}, USD {fee:,}, {gap} "
                                             f"(USD {paid:,})."})
        fees = {"licence_kind": kind, "fee_paid_usd": paid, "in_the_fee_table": kind in FEE_BANDS,
                "table": [{"band": b, "fee_usd": f} for b, _, f in FEE_BANDS.get(kind, [])],
                "readings": readings,
                "sentence": (f"The fee table gives {len(readings)} reading{'' if len(readings) == 1 else 's'} for a {kind}; "
                             f"the fee paid is USD {paid:,}." if kind in FEE_BANDS else
                             f"The fee table names no licence kind called {kind}, so it gives no fee. The fee paid is "
                             f"USD {paid:,}.")}
        return {"application_id": a["id"], "day_of_the_check": long_date(day), "day_of_the_check_iso": day,
                "documents": documents, "money_owed": owed, "revocations": revocations, "inspections": inspections,
                "rooms": rooms, "fees": fees,
                "records_read": {"business_id": a.get("business_id"), "owner_resident_id": owner_id,
                                 "business_premises_id": (bus or {}).get("premises_id"),
                                 "premises_named": a.get("premises_id"),
                                 "heritage_consents": [{"reference": c["reference"], "use": c.get("use"), "issued_on": c.get("issued_on")}
                                                       for c in (prem or {}).get("heritage_consents", [])],
                                 "licences": [x["id"] for x in lics], "inspections": [x["id"] for x in inspections["items"]],
                                 "money_owed": [o["id"] for o in owed]},
                "sentence": "Sums only, worked out for the day of the check. No rule is marked and nothing was saved."}
