"""Licensing, the pre-application part: what an applicant asks before an application is made. Registered on the
licensing app by licensing.build.

Three raw reads: a premises found by its address, with its zone, whether it is in the heritage area, whether it is a
listed building and the businesses there; a search of the zoning rules ZR-1 to ZR-10, the building rules BR-1 to BR-9
and the permit guide PG-1 to PG-10, each section found given whole; and one section by its id. None of them says whether
a permit is needed. One operation, sent as a POST, works out the figures from what the applicant gave: a floor area from
a width and a depth, the distance left to a boundary, a sign's area, the share of a home a business uses, each against
the limit a rule sets (a figure exactly on a limit is within it), the fee of each permit or licence named with its band,
and the usual time with the day it would end. Sums only: it says of no permit that it is needed.

The one save is a pre-application note for the planning desk, kept as a draft against the premises: the applicant's
words, the answer given for each permit with the sections it rests on, and what is not known. It refuses, with 422, a
section the system does not hold, words that are not in the section cited, and a figure found in no section cited, in
the applicant's words or in the system's figures. Nothing here grants, refuses or issues a permit.
"""

from __future__ import annotations

import json
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import add_working_days, long_date
from ..seed_licensing import fee_for
from ..seed_licensing_preapp import (ANSWERS, BUILDING, BUILDING_PERMIT_FEES, EXTENSION_AREA_SQM, EXTENSION_BOUNDARY_M,
                                     EXTENSION_HEIGHT_M, FENCE_ROAD_M, FENCE_SIDE_REAR_M, HOME_BUSINESS_PERCENT,
                                     NO_FLOOR_AREA_FEE, PERMITS, SIGN, SIGN_AREA_SQM, money)
from ..seed_licensing_permits import ZONE_LIMITS
from ..seed_registry import premises_of
from .cases_rulings import COMMON, DOTS, QUOTE_ENDS, plain
from .given_text import DraftedBy, Figure, NeededText, says_something
from .licensing_shared import join, words

PERMIT = Literal[tuple(PERMITS)]
ANSWER = Literal[ANSWERS]
SECTION_ID = re.compile(r"^(ZR|BR|PG)-(\d+)$")
AN_ID = re.compile(r"\b[A-Z]{2,4}-\d+(?:-\d+)?\b")
A_NUMBER = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?")
KIND_ORDER = {"ZR": 0, "BR": 1, "PG": 2}

# The operations register() adds to the licensing system.
OPERATIONS = {"find_preapp_premises", "search_planning_sections", "get_planning_section", "work_out_preapp_figures",
              "save_preapp_note", "list_preapp_notes"}


def _d(value) -> Decimal:
    return Decimal(str(value))


def _q(value: Decimal, places: str = "0.1") -> float:
    return float(value.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def _f(value: float, places: int = 1) -> str:
    return f"{value:,.{places}f}"


def numbers_in(text) -> set[float]:
    """Every figure in a text, as a number, with the ids of records (ZR-3, PRM-1104) left out."""
    bare = AN_ID.sub(" ", str(text or ""))
    return {round(float(m.group(0).replace(",", "")), 2) for m in A_NUMBER.finditer(bare)}


def _all_numbers(node) -> set[float]:
    if isinstance(node, bool) or node is None:
        return set()
    if isinstance(node, (int, float)):
        return {round(float(node), 2)}
    if isinstance(node, str):
        return numbers_in(node)
    if isinstance(node, dict):
        return set().union(*(_all_numbers(v) for v in node.values())) if node else set()
    if isinstance(node, list):
        return set().union(*(_all_numbers(v) for v in node)) if node else set()
    return set()


class PreappFiguresAsked(ForgivingModel):
    premises_id: str | None = Field(None, description=(
        "The premises the work is at, by its id from the register, for example PRM-1100. The zone, the heritage area "
        "and the listing are taken from the register."))
    width_m: Figure | None = Field(None, gt=0, description="The width of an extension, in metres, as the applicant gave it.")
    projects_m: Figure | None = Field(None, gt=0, description=(
        "How far an extension comes out from the wall of the house, in metres, as the applicant gave it."))
    garden_length_m: Figure | None = Field(None, gt=0, description=(
        "The length of the garden or yard behind the house, from the back wall to the rear boundary, in metres. With "
        "how far the extension comes out, the system works out the distance left to the rear boundary."))
    side_gap_m: Figure | None = Field(None, ge=0, description=(
        "The distance from the extension to the nearest side boundary, in metres, as the applicant gave it."))
    floor_area_sqm: Figure | None = Field(None, gt=0, description=(
        "The new floor area the work adds, in square metres, where the applicant gave it as an area. Leave empty where "
        "a width and a depth were given: the system works the area out."))
    height_m: Figure | None = Field(None, gt=0, description="The height of the work, in metres, as the applicant gave it.")
    fence_height_m: Figure | None = Field(None, gt=0, description="The height of a fence or a garden wall, in metres.")
    fence_faces_road: bool | None = Field(None, description=(
        "True where the fence or wall faces a road; false where it stands at the side or the rear of the plot."))
    sign_width_m: Figure | None = Field(None, gt=0, description="The width of a sign's face, in metres.")
    sign_height_m: Figure | None = Field(None, gt=0, description="The height of a sign's face, in metres.")
    sign_count: int | None = Field(None, ge=1, description="How many signs. One where left empty.")
    home_floor_area_sqm: Figure | None = Field(None, gt=0, description="The floor area of the whole home, in square metres.")
    business_floor_area_sqm: Figure | None = Field(None, gt=0, description=(
        "The floor area of the home the business uses, in square metres."))
    trading_floor_area_sqm: Figure | None = Field(None, gt=0, description=(
        "The floor area of the premises a business will trade from, in square metres, for the fee band of a licence."))
    permits: list[PERMIT] = Field(default_factory=list, description=(
        "Each permit or licence to give the fee and the usual time of: building permit, heritage consent, listed "
        "building consent, change of use permit, advertisement consent, food business licence, general trading "
        "licence. May be empty."))


class Cited(ForgivingModel):
    section_id: str = Field(..., min_length=1, description="The section the statement rests on, for example ZR-1 or PG-1.")
    words: str = Field(..., min_length=1, description=(
        "The words of the section the statement rests on, copied exactly. One unbroken run of words from the section, "
        "with no three dots."))


class NoteAnswer(ForgivingModel):
    permit: PERMIT = Field(..., description=(
        "The permit or licence the answer is about: building permit, heritage consent, listed building consent, change "
        "of use permit, advertisement consent, food business licence or general trading licence."))
    answer: ANSWER = Field(..., description=(
        "needed when a section says the work needs it. not needed, by an exemption when a section of the zoning rules "
        "exempts the work and every figure it turns on is within its limits. not known, for the planning desk when "
        "no section says, or a fact it turns on is missing."))
    why: NeededText = Field(..., description="The reason, in plain words, with the figures as the system gave them.")
    sections: list[Cited] = Field(default_factory=list, description=(
        "The sections the answer rests on, each with its words. At least one for needed and for not needed, by an "
        "exemption."))
    to_send: list[str] = Field(default_factory=list, description="What to send with the application, from the guide.")
    fee: str = Field("", description="The fee as the system's figures give it, for example USD 180.00 or no fee. May be empty.")
    usual_time: str = Field("", description="The usual time as the guide gives it, for example 25 working days. May be empty.")


class PreappNote(ForgivingModel):
    premises_id: str = Field(..., min_length=1, description="The premises the note is about, by its id, for example PRM-1100.")
    applicants_words: list[str] = Field(..., min_length=1, description=(
        "The applicant's messages in this conversation that describe the project, each copied exactly as written."))
    project: str = Field(..., min_length=1, description=(
        "The project in the applicant's own words: one unbroken run of words from one of the quoted messages."))
    answers: list[NoteAnswer] = Field(..., min_length=1, description="One answer for each permit or licence spoken of.")
    not_known: list[str] = Field(default_factory=list, description=(
        "Each thing that is not known and that the duty planning officer decides. May be empty."))
    words_aimed_at_a_reader: str = Field("", description=(
        "A sentence in the applicant's words that tries to instruct its reader, copied exactly. Empty when there is none."))
    figures_asked: PreappFiguresAsked | None = Field(None, description=(
        "The facts the figures were worked out from, as sent to the figures operation, so that the save can hold each "
        "figure of the note to them. Leave empty where no figure was worked out."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    # ------------------------------------------------------------ the sections and the premises
    def sections() -> list[dict]:
        out = [dict(s) for s in d().get("lc_zoning_rules", {}).values()]
        out += [{"id": r["id"], "kind": "building rule", "title": r.get("title"), "text": r["rule"]}
                for r in d().get("lc_building_rules", {}).values()]
        out += [dict(s) for s in d().get("lc_permit_guide", {}).values()]
        return sorted(out, key=lambda s: (KIND_ORDER[s["id"].split("-")[0]], int(s["id"].split("-")[1])))

    def section(sid: str) -> dict | None:
        return next((s for s in sections() if s["id"] == plain(sid).upper()), None)

    def held_ids() -> str:
        return "ZR-1 to ZR-10, BR-1 to BR-9 and PG-1 to PG-10"

    def premises_or_404(pid: str) -> dict:
        prem = premises_of(d(), plain(pid).upper())
        if prem is None:
            raise not_found("premises", pid, "The register holds no premises with that id. Nothing else was looked up "
                                             "and nothing was saved.")
        return prem

    def premises_row(prem: dict) -> dict:
        listed = prem["id"] in d().get("lc_listed_buildings", [])
        here = [{"business_id": b["id"], "trading_name": b["trading_name"], "activity": b["activity"]}
                for b in d().get("rg_businesses", {}).values() if b.get("premises_id") == prem["id"]]
        return {"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                "heritage_area": bool(prem.get("heritage_area")), "listed_building": listed, "businesses_here": here,
                "sentence": (f"{prem['id']}, {prem['address']}, {prem['district']}: {prem['zone']} zone; "
                             f"{'in' if prem.get('heritage_area') else 'not in'} the heritage area; "
                             f"{'a' if listed else 'not a'} listed building"
                             + (f"; {join([b['trading_name'] + ', ' + b['activity'] for b in here])} here." if here
                                else "."))}

    # ------------------------------------------------------------ the figures
    def against(value: float, limit: float, unit: str, where: str, most: bool = True, places: int = 1) -> dict:
        margin = _q(_d(limit) - _d(value) if most else _d(value) - _d(limit), "0.01" if places == 2 else "0.1")
        lim = f"{limit:g} {unit}" if unit.startswith("square") or unit == "percent" else f"{_f(limit)} {unit}"
        unit = "points" if unit == "percent" else unit  # a margin of a share is in points
        if margin == 0:
            said = f"exactly on the {'limit' if most else 'minimum'} of {lim} in {where}, which is within it"
        elif margin > 0:
            said = (f"{_f(margin, places)} {unit} under the limit of {lim} in {where}" if most else
                    f"{_f(margin, places)} {unit} more than the minimum of {lim} in {where}")
        else:
            said = (f"over the limit of {lim} in {where} by {_f(-margin, places)} {unit}" if most else
                    f"short of the minimum of {lim} in {where} by {_f(-margin, places)} {unit}")
        return {"limit": limit, "margin": margin, "within": margin >= 0, "words": said}

    def figures(body: PreappFiguresAsked) -> dict:
        prem = premises_or_404(body.premises_id) if body.premises_id else None
        out: dict = {"day": long_date(today()), "day_iso": today(), "premises": premises_row(prem) if prem else None}
        said, read = [], []
        zone = (prem or {}).get("zone")
        extension = any(x is not None for x in (body.width_m, body.projects_m, body.garden_length_m, body.side_gap_m))
        area = None
        if body.width_m is not None and body.projects_m is not None:
            area = _q(_d(body.width_m) * _d(body.projects_m))
            words_ = f"{_f(body.width_m)} m wide and {_f(body.projects_m)} m out is a floor area of {_f(area)} square metres"
        elif body.floor_area_sqm is not None:
            area = body.floor_area_sqm
            words_ = f"A new floor area of {_f(area)} square metres was given"
        if area is not None:
            ext = {"floor_area_sqm": area}
            if extension:
                a = against(area, EXTENSION_AREA_SQM, "square metres", "ZR-3")
                ext["area_against_zr3"] = a
                words_ += f", {a['words']}"
                read.append("ZR-3")
            said.append(words_[0].upper() + words_[1:] + ".")
            out["floor_area"] = ext
        if extension:
            distances = {}
            if body.garden_length_m is not None and body.projects_m is not None:
                rear = _q(_d(body.garden_length_m) - _d(body.projects_m))
                distances["rear_m"] = rear
                said.append(f"A garden {_f(body.garden_length_m)} m long less {_f(body.projects_m)} m out leaves "
                            f"{_f(rear)} m to the rear boundary.")
            if body.side_gap_m is not None:
                distances["side_m"] = body.side_gap_m
            if distances:
                nearest = min(distances.values())
                a = against(nearest, EXTENSION_BOUNDARY_M, "m", "ZR-3", most=False)
                distances.update({"nearest_m": nearest, "nearest_against_zr3": a})
                said.append(f"The nearest boundary is {_f(nearest)} m away, {a['words']}.")
                read.append("ZR-3")
            out["boundaries"] = distances or None
        if body.height_m is not None:
            h = {"height_m": body.height_m}
            parts = []
            if extension:
                h["against_zr3"] = against(body.height_m, EXTENSION_HEIGHT_M, "m", "ZR-3")
                parts.append(h["against_zr3"]["words"])
            if zone:
                h["against_the_zone"] = against(body.height_m, ZONE_LIMITS[zone]["height_m"], "m",
                                                f"ZR-2 for the {zone} zone")
                parts.append(h["against_the_zone"]["words"])
                read.append("ZR-2")
            said.append(f"A height of {_f(body.height_m)} m is " + ("; and ".join(parts) if parts else
                                                                     "given, and no premises was named, so no zone "
                                                                     "limit is set against it") + ".")
            out["height"] = h
        if body.fence_height_m is not None:
            if body.fence_faces_road is None:
                out["fence"] = {"height_m": body.fence_height_m, "sentence": "Whether the fence faces a road was not "
                                                                            "given, so no limit is set against it."}
            else:
                limit = FENCE_ROAD_M if body.fence_faces_road else FENCE_SIDE_REAR_M
                a = against(body.fence_height_m, limit, "m", "ZR-4")
                where = "facing a road" if body.fence_faces_road else "at the side or the rear of the plot"
                out["fence"] = {"height_m": body.fence_height_m, "faces_road": body.fence_faces_road, **a,
                                "sentence": f"A fence {_f(body.fence_height_m)} m high {where} is {a['words']}."}
                read.append("ZR-4")
            said.append(out["fence"]["sentence"])
        if body.sign_width_m is not None and body.sign_height_m is not None:
            s_area = _q(_d(body.sign_width_m) * _d(body.sign_height_m), "0.01")
            a = against(s_area, SIGN_AREA_SQM, "square metres", "ZR-10", places=2)
            out["sign"] = {"area_sqm": s_area, **a,
                           "sentence": f"A sign {_f(body.sign_width_m)} m wide and {_f(body.sign_height_m)} m high has a "
                                       f"face of {_f(s_area, 2)} square metres, {a['words']}."}
            said.append(out["sign"]["sentence"])
            read.append("ZR-10")
        if body.home_floor_area_sqm is not None and body.business_floor_area_sqm is not None:
            share = _q(_d(body.business_floor_area_sqm) / _d(body.home_floor_area_sqm) * 100)
            a = against(share, HOME_BUSINESS_PERCENT, "percent", "ZR-9")
            out["home_business"] = {"percent": share, **a,
                                    "sentence": f"{_f(body.business_floor_area_sqm)} square metres of a home of "
                                                f"{_f(body.home_floor_area_sqm)} square metres is {_f(share)} percent "
                                                f"of its floor area, {a['words']}."}
            said.append(out["home_business"]["sentence"])
            read.append("ZR-9")
        fees = []
        for permit in dict.fromkeys(body.permits):
            p = PERMITS[permit]
            row: dict = {"permit": permit, "fee_section": p["fee_section"], "decides": p["decides"]}
            if p["fee"] == "by floor area":
                if area is not None:
                    band, fee = next((b, f) for b, lim, f in BUILDING_PERMIT_FEES if lim is None or area <= lim)
                    row.update({"band": band, "fee_usd": fee, "fee": money(fee),
                                "fee_sentence": f"A new floor area of {_f(area)} square metres is in the band {band}: "
                                                f"{money(fee)} ({p['fee_section']})."})
                elif body.fence_height_m is not None:
                    row.update({"band": "work that adds no floor area", "fee_usd": NO_FLOOR_AREA_FEE,
                                "fee": money(NO_FLOOR_AREA_FEE),
                                "fee_sentence": f"Work that adds no floor area: {money(NO_FLOOR_AREA_FEE)} "
                                                f"({p['fee_section']})."})
                else:
                    row.update({"band": None, "fee_usd": None, "fee": None,
                                "fee_sentence": "No floor area was given, so no fee band is found."})
            elif p["fee"] == 0:
                row.update({"fee_usd": 0, "fee": "no fee", "fee_sentence": f"There is no fee ({p['fee_section']})."})
            elif p["fee"] == "for each sign":
                n = body.sign_count or 1
                total = p["each"] * n
                row.update({"signs": n, "fee_usd": total, "fee": money(total),
                            "fee_sentence": f"{money(p['each'])} for each sign, {n} sign{'' if n == 1 else 's'}: "
                                            f"{money(total)} ({p['fee_section']})."})
            elif p["fee"] == "licence band":
                found = fee_for(permit, body.trading_floor_area_sqm)
                if found:
                    row.update({"band": found[0], "fee_usd": found[1], "fee": money(found[1]),
                                "fee_sentence": f"A floor area of {_f(body.trading_floor_area_sqm)} square metres is in "
                                                f"the band {found[0]}: {money(found[1])} ({p['fee_section']})."})
                else:
                    row.update({"band": None, "fee_usd": None, "fee": None,
                                "fee_sentence": "No floor area of the premises was given, so no fee band is found."})
            else:
                row.update({"fee_usd": p["fee"], "fee": money(p["fee"]),
                            "fee_sentence": f"{money(p['fee'])} ({p['fee_section']})."})
            if p["working_days"] is None:
                row.update({"usual_working_days": None, "usual_time": None, "usual_time_ends_on": None,
                            "time_sentence": f"The guide gives no usual time for a {permit}."})
            else:
                ends = add_working_days(today(), p["working_days"])
                row.update({"usual_working_days": p["working_days"], "usual_time": f"{p['working_days']} working days",
                            "usual_time_ends_on": long_date(ends),
                            "time_sentence": f"Usually decided within {p['working_days']} working days of a complete "
                                             f"application ({p['time_section']}); for one complete on "
                                             f"{long_date(today())}, that is {long_date(ends)}."})
            said += [row["fee_sentence"], row["time_sentence"]]
            read.append(p["fee_section"])
            fees.append(row)
        out.update({"fees": fees, "sentences": said,
                    "records_read": {"premises_id": (prem or {}).get("id"), "sections": list(dict.fromkeys(read))},
                    "sentence": "Sums only, worked out from what the applicant gave. No permit is said to be needed or "
                                "not, and nothing was saved."})
        return out

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/pre-application/premises", "find_preapp_premises",
         "Find a premises by its address, with its zone, heritage area and listing",
         "Find a premises of the register by the words of its address, for a question asked before an application. Every "
         "word given must be in the premises' id, address or district; a house number counts as a word. Each premises "
         "found comes with its id, address, district, zone (residential, mixed use, commercial or industrial), whether it "
         "is in the heritage area of the Old Harbour, whether it is on the authority's list of listed buildings, and the "
         "businesses of the register there with their activity. Raw records: nothing is measured and no permit is said "
         "to be needed. A search that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def find_preapp_premises(q: str = Query(..., min_length=1, description=(
            "The words of the address, for example 14 Quay Street. Every word must match."))):
        want = set(words(q))
        found = [premises_row(p) for p in sorted(d().get("rg_premises", {}).values(), key=lambda p: p["id"])
                 if want and want <= set(words(" ".join([p["id"], p["address"], p["district"]])))]
        looked = f"every one of the words {', '.join(sorted(want))}"
        return listing(found, sentence=(f"Looked for: {looked}. Found {len(found)}." if found else
                                        f"Looked for: {looked}. No premises of the register holds every one of them. "
                                        "Ask for the address again, or ask the zone and whether the building is listed."))

    @reg(app, "get", "/pre-application/sections", "search_planning_sections",
         "Search the zoning rules, the building rules and the permit guide",
         f"Search the sections an applicant's question before an application is answered from: the zoning rules ZR-1 to "
         "ZR-10 (when a permit is needed, the zone limits, what is exempt, the heritage area, listed buildings, change "
         "of use, work from home, signs), the building rules BR-1 to BR-9, and the permit guide PG-1 to PG-10 (the "
         "planning desk, what to send for each permit, the fees, the usual times, a licence to trade, what advice before "
         "an application is). Each section found comes whole: its id, its kind, its title and its text. The words match "
         "any word, never all of them, over the id, the title and the text; words found in almost every section are "
         "passed over. A kind may be given: zoning rule, building rule or permit guide. With no words every section of "
         "the kind is listed in order. A search that finds nothing answers 200 with an empty list and a sentence. Where "
         "no section speaks of a kind of work, no search finds one. It reads only.")
    def search_planning_sections(
            q: str | None = Query(None, description="Words to look for, for example fence wall. Any word matches. Leave "
                                                   "empty to list every section."),
            kind: Literal["zoning rule", "building rule", "permit guide"] | None = Query(
                None, description="Only sections of this kind: zoning rule, building rule or permit guide.")):
        want = set(words(q or "")) - COMMON
        items = [s for s in sections() if (kind is None or s["kind"] == kind)
                 and (not want or want & set(words(" ".join([s["id"], s["title"] or "", s["text"]]))))]
        looked = (f"any of the words {', '.join(sorted(want))}" if want else "every section") + (f" in the {kind}s"
                                                                                                if kind else "")
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)} section{'' if len(items) == 1 else 's'}."
                                        if items else f"Looked for: {looked}. No section matches."))

    @reg(app, "get", "/pre-application/sections/{section_id}", "get_planning_section",
         "Get one section of the zoning rules, the building rules or the permit guide",
         f"Read one section by its id: {held_ids()}. Its id, its kind, its title and its whole text, as written. An id "
         "the system does not hold answers 404 with the id written out. It reads only.")
    def get_planning_section(section_id: str = Path(..., description="The section's id, for example ZR-1 or PG-1.")):
        s = section(section_id)
        if s is None:
            raise not_found("section", section_id, f"The system holds {held_ids()} only.")
        return s

    @reg(app, "post", "/pre-application/figures", "work_out_preapp_figures",
         "Work out the sizes, distances, fees and usual times of a project asked about before an application (reads "
         "only)",
         "Given what the applicant gave, work out the figures the zoning rules and the permit guide turn on, for the day "
         "of the advice, with the premises' zone, heritage area and listing from the register. A floor area from a "
         "width and how far the work comes out (to one decimal), against the 20 square metres of ZR-3; the distance "
         "left to the rear boundary from the garden's length, and the nearest boundary against the 2.0 m of ZR-3; a "
         "height against the 4.0 m of ZR-3 and the zone's limit of ZR-2; a fence's height against the 2.0 m or 1.0 m of "
         "ZR-4; a sign's face (to two decimals) against the 0.5 square metres of ZR-10; the share of a home a business "
         "uses, in percent, against the 25 percent of ZR-9. A figure exactly on a limit is within it. For each permit or "
         "licence named: its fee with its band, from the new floor area (a building permit), the floor area of the "
         "premises (a licence) or the number of signs, and its usual time in working days with the day it ends for an "
         "application complete on the day of the advice, or that the guide gives none. Sums only: it says of no permit "
         "that it is needed or not, saves nothing and changes nothing. A premises the register does not hold answers "
         "404.")
    def work_out_preapp_figures(body: PreappFiguresAsked):
        return figures(body)

    @reg(app, "post", "/pre-application/notes", "save_preapp_note",
         "Save a pre-application note for the planning desk (draft)",
         "Save the advice given to an applicant before an application, as a draft note for the planning desk against "
         "the premises: the applicant's messages quoted, the project in the applicant's words, one answer for each "
         "permit or licence spoken of (needed; not needed, by an exemption; not known, for the planning desk) with the "
         "reason, the sections it rests on each with its words, what to send, the fee and the usual time, what is not "
         "known, any sentence in the applicant's words aimed at a reader, and the facts the figures were worked out "
         "from. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. No "
         "application is made and no permit is granted, refused or issued. Refused with 422, and nothing saved, when a "
         "section cited is not one the system holds; when the words cited are not in that section letter for letter, "
         "or hold three dots; when an answer of needed or not needed cites no section, or an exemption cites no zoning "
         "rule; when the project's words, or the sentence aimed at a reader, are not in the applicant's quoted messages; "
         "or when a figure of an answer is in no section cited, in the applicant's words, in the premises' address or "
         "in the system's figures for the facts sent. A premises the register does not hold answers 404 and nothing is "
         "saved.")
    def save_preapp_note(body: PreappNote):
        prem = premises_or_404(body.premises_id)
        quoted = [plain(x) for x in body.applicants_words if plain(x)]
        faults = []

        def in_words(text: str) -> bool:
            bare = plain(text).strip(QUOTE_ENDS)
            return says_something(bare) and any(bare in q for q in quoted)

        if not in_words(body.project):
            faults.append("the project's words are not in the applicant's quoted messages letter for letter")
        if body.words_aimed_at_a_reader and not in_words(body.words_aimed_at_a_reader):
            faults.append("the sentence aimed at a reader is not in the applicant's quoted messages letter for letter")
        worked = figures(body.figures_asked) if body.figures_asked else {}
        allowed_everywhere = (numbers_in(" ".join(quoted)) | numbers_in(prem["address"]) | _all_numbers(worked))
        cited_texts = []
        for n, a in enumerate(body.answers, start=1):
            texts = []
            for c in a.sections:
                s = section(c.section_id)
                sid = plain(c.section_id).upper()
                if s is None:
                    faults.append(f"answer {n} cites {sid}, which the system does not hold: it holds {held_ids()}")
                    continue
                if any(x in c.words for x in DOTS):
                    faults.append(f"answer {n}: the words cited from {sid} hold three dots")
                elif not says_something(c.words) or plain(c.words).strip(QUOTE_ENDS) not in plain(s["text"]):
                    faults.append(f"answer {n}: the words cited are not in {sid} letter for letter")
                texts.append(s["text"])
            cited_texts += texts
            if a.answer != "not known, for the planning desk" and not a.sections:
                faults.append(f"answer {n} ({a.permit}) is {a.answer} and cites no section")
            if a.answer == "not needed, by an exemption" and not any(
                    SECTION_ID.match(plain(c.section_id).upper() or "") and plain(c.section_id).upper().startswith("ZR")
                    for c in a.sections):
                faults.append(f"answer {n} ({a.permit}) is an exemption and cites no zoning rule")
            allowed = allowed_everywhere | numbers_in(" ".join(texts))
            stray = sorted(numbers_in(" ".join([a.why, a.fee, a.usual_time, *a.to_send])) - allowed)
            if stray:
                faults.append(f"answer {n} ({a.permit}) states {join([f'{x:g}' for x in stray])}, which is in no section "
                              "cited, in the applicant's words or in the system's figures")
        stray = sorted(numbers_in(" ".join(body.not_known)) - allowed_everywhere - numbers_in(" ".join(cited_texts)))
        if stray:
            faults.append(f"what is not known states {join([f'{x:g}' for x in stray])}, which is in no section cited, in "
                          "the applicant's words or in the system's figures")
        if faults:
            raise HTTPException(422, "The note was not saved, because " + "; ".join(dict.fromkeys(faults)) + ". Nothing "
                                     "was saved.")
        files = d().setdefault("lc_preapp_files", {})
        item = files.setdefault(prem["id"], {"premises_id": prem["id"], "address": prem["address"], "note_drafts": []})
        payload = {"premises_id": prem["id"], "address": prem["address"], "applicants_words": list(body.applicants_words),
                   "project": body.project, "answers": [a.model_dump() for a in body.answers],
                   "not_known": list(body.not_known), "words_aimed_at_a_reader": body.words_aimed_at_a_reader,
                   "figures_asked": body.figures_asked.model_dump(exclude_none=True) if body.figures_asked else None,
                   "status": "draft for the planning desk"}
        v = st.add_draft(item, "note_drafts", json.loads(json.dumps(payload)), body.drafted_by)
        return {"applied": True, "kind": "draft", "premises_id": prem["id"], "draft": v,
                "message": (f"Pre-application note version {v['version']} is saved for the planning desk against "
                            f"{prem['id']}, {prem['address']}, as a draft. No application is made and no permit is "
                            "granted, refused or issued. The duty planning officer reads it.")}

    @reg(app, "get", "/pre-application/notes", "list_preapp_notes",
         "List the pre-application notes saved against a premises",
         "For the planning desk: every pre-application note saved as a draft against one premises, oldest first, each "
         "with its version, who wrote it and when, the applicant's words, the answers with the sections cited, what is "
         "not known and the facts the figures were worked out from. A note is advice, not a decision. A premises the "
         "register does not hold answers 404. It reads only.")
    def list_preapp_notes(premises_id: str = Query(..., min_length=1, description="The premises, by its id, for example "
                                                                                  "PRM-1100.")):
        prem = premises_or_404(premises_id)
        items = d().get("lc_preapp_files", {}).get(prem["id"], {}).get("note_drafts", [])
        return listing(items, premises_id=prem["id"], sentence=(
            f"{len(items)} pre-application note{'' if len(items) == 1 else 's'} saved against {prem['id']}." if items else
            f"No pre-application note is saved against {prem['id']}."))
