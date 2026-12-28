"""Licensing, the business setup part: a resident who wants to open a business asks the business support desk what the
business needs. Registered on the licensing app by licensing.build.

Three raw reads: an enquiry with the resident's own words and the documents the resident has sent (with with_texts, also
the premises as the setup desk records them and the words of every rule a setup pack may cite); a premises with its zone,
the heritage area, the listing, the use last recorded, the floor area and its history in the inspectors' words; and the
business setup guide BSG-1 to BSG-7. None of them says what a business needs. One operation, sent as a POST, works out
the figures of a plan: for each step its fee with its band, its usual time, the earliest day it can start given the
steps it waits on and the day it usually ends, and the total of the fees. Sums only: it says of no step that it is
needed.

The one save is a setup pack, a draft for the named business support officer, kept against the enquiry. It refuses, with
422, an id the system does not hold for the enquiry and words that are not in the record or the section they are cited
from. Nothing here applies for, grants, books or sends anything.
"""

from __future__ import annotations

import json
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import add_working_days, long_date
from ..seed_licensing import fee_for
from ..seed_licensing_preapp import BUILDING_PERMIT_FEES, NO_FLOOR_AREA_FEE, PERMITS, money
from ..seed_licensing_setup import (BUILDING, CHANGE, HOME, HOME_WORKING_DAYS, INSPECTION, INSPECTION_WORKING_DAYS,
                                    LICENCE, LICENCE_KINDS, LICENCE_WORKING_DAYS, OFFICER, OFFICER_ROLE, PROPOSALS, SIGN,
                                    STEPS)
from ..seed_registry import premises_of
from .cases_rulings import DOTS, QUOTE_ENDS, plain
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import join

STEP = Literal[STEPS]
MARK = Literal["needed", "not needed", "not known", "held", "missing", "to send", "to look at", "open finding",
               "disagree", "rules silent", "recorded", "worked out"]
PROPOSAL = Literal[PROPOSALS]

# The operations register() adds to the licensing system.
OPERATIONS = {"get_business_setup_enquiry", "get_setup_premises", "get_setup_guide", "work_out_setup_figures",
              "save_setup_pack", "list_setup_packs"}


class StepAsked(ForgivingModel):
    step: STEP = Field(..., description=(
        "The step: licence, change of use permit, building permit, advertisement consent or pre-opening inspection."))
    kind: str = Field("", description=(
        "For the licence only: food business licence, general trading licence, light industrial licence or home food "
        "business registration. Empty for the other steps."))
    after: list[STEP] = Field(default_factory=list, description=(
        "The steps this step waits on, each one of the steps sent. Empty where it waits on none."))


class SetupFiguresAsked(ForgivingModel):
    steps: list[StepAsked] = Field(default_factory=list, description=(
        "Each step of the plan that is needed, once, with the steps it waits on. May be empty, where the plan holds no "
        "step that is needed."))


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description=(
        "The record or section the words are taken from, by id: the enquiry, a document sent, the premises, a record of "
        "its history, or a section such as ZR-8, PG-7, LR-1, IS-5 or BSG-5."))
    words: str = Field(..., min_length=1, description="The words, copied exactly from that record or section.")


class PackRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the pack the row belongs to, for example Plan, Licence checklist, Permit checklist, Inspection, "
        "Order, fee and time."))
    step: str = Field("-", description="The step the row is about, or a hyphen.")
    what: NeededText = Field(..., description="What the pack shows, in one line.")
    source: str = Field("-", description="The ids the row rests on, joined with a semicolon, or a hyphen.")
    mark: MARK = Field(..., description=(
        "needed, not needed or not known for a step of the plan; held or missing for a document; to send for what "
        "goes with an application; to look at for the inspection; open finding for a finding left open at the premises; "
        "disagree where the plan and a specialist differ; rules silent where the rules do not say; recorded for words "
        "aimed at a reader; worked out for a figure of the system."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words the row rests on, each with its source. Each must be in that source, letter for letter."))


class SetupPack(ForgivingModel):
    rows: list[PackRow] = Field(..., min_length=1, description="The rows of the pack, in order.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: back to the resident, the enquiry says too little; for the business support officer, "
        "the plan and a specialist disagree; for the business support officer, the rules do not cover it; for the "
        "business support officer, an open finding at the premises blocks opening; for the business support officer, "
        "the setup pack is complete."))
    summary: str = Field("", description="The few lines of summary for the business support officer. May be empty.")
    questions_for_the_resident: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the business support officer may put to the resident."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def enquiry_or_404(eid: str) -> dict:
        e = d().get("lc_setup_enquiries", {}).get(plain(eid).upper())
        if e is None:
            raise not_found("business setup enquiry", eid, "The licensing system holds no business setup enquiry with "
                                                           "that id. Nothing else was looked up and nothing was saved.")
        return e

    def premises_view(pid: str) -> dict | None:
        prem = premises_of(d(), pid)
        if prem is None:
            return None
        listed = prem["id"] in d().get("lc_listed_buildings", [])
        rec = next((p for p in d().get("lc_setup_premises", []) if p["premises_id"] == prem["id"]), None)
        sentence = (f"{prem['id']}, {prem['address']}, {prem['district']}: {prem['zone']} zone; "
                    f"{'in' if prem.get('heritage_area') else 'not in'} the heritage area; "
                    f"{'a' if listed else 'not a'} listed building.")
        return {"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                "heritage_area": bool(prem.get("heritage_area")), "listed_building": listed, "sentence": sentence,
                "use_last_recorded": (rec or {}).get("use_last_recorded"), "floor_area_sqm": (rec or {}).get("floor_area_sqm"),
                "record": (rec or {}).get("record") or "The setup desk holds no record of the use of these premises.",
                "history": [dict(h) for h in (rec or {}).get("history", [])]}

    def rule_texts() -> dict:
        out = {}
        for s in d().get("lc_zoning_rules", {}).values():
            out[s["id"]] = s["text"]
        for r in d().get("lc_building_rules", {}).values():
            out[r["id"]] = r["rule"]
        for s in d().get("lc_permit_guide", {}).values():
            out[s["id"]] = s["text"]
        for r in d().get("lc_licence_rules", {}).values():
            out[r["id"]] = r["rule"]
        for i in d().get("lc_inspection_standard", {}).values():
            out[i["id"]] = f"{i['item']} {i.get('covers') or ''}".strip()
        for s in d().get("lc_setup_guide", {}).values():
            out[s["id"]] = s["text"]
        return out

    def texts_of(e: dict) -> dict:
        """The words of every record and section a setup pack for this enquiry may cite, by id."""
        out = {e["id"]: e["description"]}
        out.update({x["document_id"]: x["text"] for x in e["documents"]})
        prem = premises_view(e["premises_id"]) if e.get("premises_id") else None
        if prem:
            out[prem["id"]] = prem["sentence"] + " " + prem["record"]
            out.update({h["id"]: h["text"] for h in prem["history"]})
        out.update(rule_texts())
        return out

    def enquiry_view(e: dict, with_texts: bool) -> dict:
        out = {k: v for k, v in e.items() if k not in ("documents",)}
        out["documents"] = [dict(x) for x in e["documents"]]
        out["officer"] = f"{e['officer']}, {OFFICER_ROLE}"
        out["packs_on_file"] = len(d().get("lc_setup_packs", {}).get(e["id"], {}).get("pack_drafts", []))
        if with_texts:
            out["premises"] = premises_view(e["premises_id"]) if e.get("premises_id") else None
            out["rules"] = rule_texts()
        out["sentence"] = (f"{e['id']}, received on {e['received_written_out']}: the resident's own words and "
                           f"{len(e['documents'])} document{'' if len(e['documents']) == 1 else 's'} sent. Raw records: "
                           "nothing is measured and no step is said to be needed.")
        return out

    # ------------------------------------------------------------ the figures
    def step_figures(e: dict, s: StepAsked) -> dict:
        row: dict = {"step": s.step, "kind": s.kind or "", "after": list(dict.fromkeys(s.after))}
        if s.step == LICENCE:
            if s.kind == HOME:
                row.update(fee_usd=0, fee="no fee", band=None, fee_section="BSG-6", usual_working_days=HOME_WORKING_DAYS,
                           time_section="BSG-6")
            else:
                found = fee_for(s.kind, e.get("trading_floor_area_sqm"))
                row.update(fee_usd=found[1] if found else None, fee=money(found[1]) if found else None,
                           band=found[0] if found else None, fee_section="LR-8",
                           usual_working_days=LICENCE_WORKING_DAYS, time_section="BSG-2")
        elif s.step == CHANGE:
            p = PERMITS["change of use permit"]
            row.update(fee_usd=p["fee"], fee=money(p["fee"]), band=None, fee_section="PG-7",
                       usual_working_days=p["working_days"], time_section="PG-7")
        elif s.step == BUILDING:
            area = e.get("new_floor_area_sqm") or 0
            if area:
                band, fee = next((b, f) for b, lim, f in BUILDING_PERMIT_FEES if lim is None or area <= lim)
            else:
                band, fee = "work that adds no floor area", NO_FLOOR_AREA_FEE
            row.update(fee_usd=fee, fee=money(fee), band=band, fee_section="PG-3",
                       usual_working_days=PERMITS["building permit"]["working_days"], time_section="PG-4")
        elif s.step == SIGN:
            n = max(1, int(e.get("signs") or 1))
            each = PERMITS["advertisement consent"]["each"]
            row.update(fee_usd=each * n, fee=money(each * n), band=f"{n} sign{'' if n == 1 else 's'}",
                       fee_section="PG-8", usual_working_days=PERMITS["advertisement consent"]["working_days"],
                       time_section="PG-8")
        else:
            row.update(fee_usd=0, fee="no fee", band=None, fee_section="BSG-5",
                       usual_working_days=INSPECTION_WORKING_DAYS, time_section="BSG-5")
        return row

    def figures(e: dict, body: SetupFiguresAsked) -> dict:
        faults = []
        names = [s.step for s in body.steps]
        twice = sorted({n for n in names if names.count(n) > 1})
        if twice:
            faults.append(f"{join(twice)} {'is' if len(twice) == 1 else 'are'} sent twice")
        for s in body.steps:
            if s.step == LICENCE and s.kind not in LICENCE_KINDS:
                faults.append(f"the licence's kind is {s.kind or 'empty'}, which is not one of {join(list(LICENCE_KINDS))}")
            if s.step != LICENCE and s.kind:
                faults.append(f"the {s.step} has a kind; only the licence has one")
            for a in s.after:
                if a == s.step:
                    faults.append(f"the {s.step} waits on itself")
                elif a not in names:
                    faults.append(f"the {s.step} waits on the {a}, which is not one of the steps sent")
        if faults:
            raise HTTPException(422, "No figures were worked out, because " + "; ".join(faults) + ".")
        rows = {s.step: step_figures(e, s) for s in body.steps}
        done: dict = {}
        order = []
        while len(done) < len(rows):
            ready = [n for n in names if n not in done and all(a in done for a in rows[n]["after"])]
            if not ready:
                raise HTTPException(422, "No figures were worked out, because the steps wait on each other in a ring: "
                                         + join([n for n in names if n not in done]) + ".")
            for n in ready:
                r = rows[n]
                start = max([done[a]["usual_end_iso"] for a in r["after"]] or [today()])
                end = add_working_days(start, r["usual_working_days"])
                r.update(earliest_start_iso=start, earliest_start=long_date(start), usual_end_iso=end,
                         usual_end=long_date(end))
                waits = (f"waits on {join(['the ' + a for a in r['after']])}, so it can start on {long_date(start)}" if r["after"] else
                         f"waits on no other step, so it can start on {long_date(start)}, the day of the figures")
                fee = (f"{r['fee']} ({r['fee_section']}{', ' + r['band'] if r['band'] else ''})" if r["fee"] else
                       "no fee band is found: the enquiry gives no floor area")
                r["sentence"] = (f"The {n}{' (' + r['kind'] + ')' if r['kind'] else ''}: {fee}; usually "
                                 f"{r['usual_working_days']} working days ({r['time_section']}); it {waits}, and usually "
                                 f"ends on {long_date(end)}.")
                done[n] = r
                order.append(n)
        total = sum(r["fee_usd"] or 0 for r in rows.values())
        last = max([r["usual_end_iso"] for r in rows.values()] or [None], key=lambda x: x or "")
        return {"enquiry_id": e["id"], "day": long_date(today()), "day_iso": today(),
                "steps": [rows[n] for n in order], "order": order, "total_fee_usd": total, "total_fee": money(total),
                "last_step_ends_iso": last, "last_step_ends": long_date(last) if last else None,
                "sentence": (f"{len(order)} step{'' if len(order) == 1 else 's'}, fees {money(total)} in all"
                             + (f"; the last usually ends on {long_date(last)}." if last else "; no step is sent.")
                             + " Sums only, worked out from the steps sent and the enquiry's floor area and signs: no "
                               "step is said to be needed, and nothing was saved.")}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/business-setup/enquiries/{enquiry_id}", "get_business_setup_enquiry",
         "Get a business setup enquiry with the resident's own words and the documents sent",
         "Read one enquiry from a resident who wants to open a business: its id, the day it was received, the resident's "
         "name, the premises named (by id, or none), the business as the form names it, the resident's own words as "
         "written, the floor area of the premises the form gives for the fee band of a licence, the new floor area of any "
         "work and the number of signs, the business support officer it is for, and each document the resident has sent "
         "with its id (BSD- and numbers), its kind and its words. With with_texts, also the premises as the setup desk "
         "records them, with their history, and the words of every section a setup pack may cite: the zoning rules, the "
         "building rules, the permit guide, the licence rules, the inspection standard and the business setup guide. Raw "
         "records: nothing is measured and no step is said to be needed. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_business_setup_enquiry(
            enquiry_id: str = Path(..., description="The enquiry's id, for example BSE-6100."),
            with_texts: bool = Query(False, description=(
                "True to add the premises as recorded and the words of every section a setup pack may cite."))):
        return enquiry_view(enquiry_or_404(enquiry_id), with_texts)

    @reg(app, "get", "/business-setup/premises/{premises_id}", "get_setup_premises",
         "Get a premises as the business setup desk records it, with its history",
         "Read one premises of the register for a business setup enquiry: its id, address, district, zone (residential, "
         "mixed use, commercial or industrial), whether it is in the heritage area of the Old Harbour, whether it is a "
         "listed building, the use last recorded with the last occupier and the floor area, in the record's words, and "
         "the history of the premises: each inspection, re-visit, notice or note with its id (BSH- and numbers), its "
         "date and the inspector's words. Raw records: whether a finding is still open is in the words, and no step is "
         "said to be needed. A premises the register does not hold answers 404. It reads only.")
    def get_setup_premises(premises_id: str = Path(..., description="The premises' id, for example PRM-1100.")):
        view = premises_view(plain(premises_id).upper())
        if view is None:
            raise not_found("premises", premises_id, "The register holds no premises with that id. Nothing else was "
                                                     "looked up and nothing was saved.")
        return view

    @reg(app, "get", "/business-setup/guide", "get_setup_guide", "Get the business setup guide BSG-1 to BSG-7",
         "Read the business setup guide, each section whole with its id, title and text: BSG-1 the business support desk "
         "and what a setup pack is; BSG-2 a licence to trade, when it is applied for and how long it usually takes; "
         "BSG-3 shopfronts and kitchen extraction; BSG-4 signs in the heritage area and what comes first; BSG-5 the "
         "pre-opening inspection, what it looks at, when it is booked and how long it usually takes; BSG-6 food made at "
         "home; BSG-7 findings left open at the premises. The zoning rules and the permit guide are read with their own "
         "operations, and the licence rules and the inspection standard with theirs. It reads only.")
    def get_setup_guide():
        return listing(list(d().get("lc_setup_guide", {}).values()),
                       sentence="The business setup guide is BSG-1 to BSG-7.")

    @reg(app, "post", "/business-setup/enquiries/{enquiry_id}/figures", "work_out_setup_figures",
         "Work out the fees, usual times and earliest start of each step of a business setup plan (reads only)",
         "Given the steps of a plan that are needed, each with the steps it waits on, work out for the day of the "
         "figures: the fee of each step with its band and section (a licence by the kind and the enquiry's floor area in "
         "the fee table of LR-8, or no fee for a home food business registration; a change of use permit USD 450.00 "
         "(PG-7); a building permit by the new floor area of the work, or USD 120.00 for work that adds no floor area "
         "(PG-3); advertisement consent USD 95.00 for each sign (PG-8); the pre-opening inspection no fee (BSG-5)); its "
         "usual time in working days with its section (a licence 20 (BSG-2), a home food business registration 5 "
         "(BSG-6), a change of use permit 30 (PG-7), a building permit 25 (PG-4), advertisement consent 15 (PG-8), the "
         "pre-opening inspection 10 (BSG-5)); the earliest day it can start, the day of the figures where it waits on "
         "nothing, else the latest day a step it waits on usually ends; the day it usually ends; the order of the steps; "
         "and the total of the fees. Sums only: it says of no step that it is needed, saves nothing and changes "
         "nothing. Refused with 422 for a step sent twice, a licence with no kind of the list, a step that waits on "
         "itself or on a step not sent, or steps that wait on each other in a ring. An enquiry the system does not hold "
         "answers 404.")
    def work_out_setup_figures(body: SetupFiguresAsked,
                               enquiry_id: str = Path(..., description="The enquiry's id, for example BSE-6100.")):
        return figures(enquiry_or_404(enquiry_id), body)

    @reg(app, "post", "/business-setup/enquiries/{enquiry_id}/packs", "save_setup_pack",
         "Save a setup pack for the business support officer (draft)",
         "Save the setup pack prepared for a business setup enquiry, as a draft for the named business support officer: "
         "the rows (the plan, the checklists, the order, the fees and times, each with its mark, its sources and the "
         "words it rests on), the proposal, the summary and the questions for the resident. This is a draft: stored with "
         "who wrote it, a time and a version number, earlier versions kept. Nothing is applied for, granted, booked or "
         "sent, and the enquiry is unchanged. Refused with 422, and nothing saved, when a row names an id the system does "
         "not hold for the enquiry (its documents, its premises and their history, and the sections ZR, BR, PG, LR, IS "
         "and BSG), or when the words of a quote are not in the record or section it names letter for letter, or hold "
         "three dots. An enquiry the system does not hold answers 404.")
    def save_setup_pack(body: SetupPack, enquiry_id: str = Path(..., description="The enquiry's id, for example BSE-6100.")):
        e = enquiry_or_404(enquiry_id)
        texts = texts_of(e)
        faults = []
        for n, row in enumerate(body.rows, start=1):
            for ident in [plain(x).upper() for x in row.source.split(";") if plain(x) and plain(x) != "-"]:
                if ident not in texts:
                    faults.append(f"row {n} names {ident}, which the system does not hold for {e['id']}")
            for q in row.quotes:
                src = plain(q.source).upper()
                if src not in texts:
                    faults.append(f"row {n} quotes {src}, which the system does not hold for {e['id']}")
                elif any(x in q.words for x in DOTS):
                    faults.append(f"row {n}: the words quoted from {src} hold three dots")
                elif not says_something(q.words) or plain(q.words).strip(QUOTE_ENDS) not in plain(texts[src]):
                    faults.append(f"row {n}: the words quoted are not in {src} letter for letter")
        if faults:
            raise HTTPException(422, "The setup pack was not saved, because " + "; ".join(dict.fromkeys(faults))
                                     + ". Nothing was saved.")
        packs = d().setdefault("lc_setup_packs", {})
        item = packs.setdefault(e["id"], {"enquiry_id": e["id"], "pack_drafts": []})
        payload = {"enquiry_id": e["id"], "for": f"{OFFICER}, {OFFICER_ROLE}",
                   "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal, "summary": body.summary,
                   "questions_for_the_resident": list(body.questions_for_the_resident),
                   "status": "draft for the business support officer"}
        v = st.add_draft(item, "pack_drafts", json.loads(json.dumps(payload)), body.drafted_by)
        return {"applied": True, "kind": "draft", "enquiry_id": e["id"], "draft": v,
                "message": (f"Setup pack version {v['version']} is saved for {OFFICER}, {OFFICER_ROLE}, against "
                            f"{e['id']}, as a draft. Nothing is applied for, granted, booked or sent.")}

    @reg(app, "get", "/business-setup/enquiries/{enquiry_id}/packs", "list_setup_packs",
         "List the setup packs saved for a business setup enquiry",
         "For the business support officer: every setup pack saved as a draft for one enquiry, oldest first, each with "
         "its version, who wrote it and when, the rows, the proposal, the summary and the questions for the resident. A "
         "pack is advice, not a decision. An enquiry the system does not hold answers 404. It reads only.")
    def list_setup_packs(enquiry_id: str = Path(..., description="The enquiry's id, for example BSE-6100.")):
        e = enquiry_or_404(enquiry_id)
        items = d().get("lc_setup_packs", {}).get(e["id"], {}).get("pack_drafts", [])
        return listing(items, enquiry_id=e["id"], sentence=(
            f"{len(items)} setup pack{'' if len(items) == 1 else 's'} saved for {e['id']}." if items else
            f"No setup pack is saved for {e['id']}."))
