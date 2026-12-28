"""Licensing, part 2: building permit applications and the building rules BR-1 to BR-9, added to the licensing app.

For an application the system works out the plot coverage in percent to one decimal, each figure's margin against the
zone's limit (a figure exactly on a limit meets it), the parking spaces required, the storey count against BR-6, the
materials outside the heritage palette, and the last day of the comment period in working days. Each objection is given as received, with its objector, its
date and its points, and nothing about the objector's own circumstances is read or given. Where the application form
and the drawings give different figures, each is measured and neither is chosen. Nothing here issues a permit or
judges an objection.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import MERIDIA_HOLIDAYS, add_working_days, long_date
from ..seed_licensing_drawings import form_figures_of, sheets_of
from ..seed_licensing_permits import (COMMENT_WORKING_DAYS, HERITAGE_HEIGHT_M, HERITAGE_PALETTE, NOT_COVERED,
                                      PARKING_SQM_PER_SPACE, RULE_MATTERS, STRUCTURAL_WORK, ZONE_LIMITS,
                                      permit_document_of, permit_documents_of, permit_objection_of, permit_objections_of)
from ..seed_registry import name_of, premises_of
from .given_text import DraftedBy, Figure, NeededText, quoted_in
from .licensing_shared import clean_proposal, diff, fig, flat, join, one_place, received_only, words

DRAFTS = {"review_drafts": "building_permit_reviews"}
MARK = Literal["met", "not met", "does not apply", "disagree", "rules silent"]
PROPOSAL = Literal["for the building control officer to decide, every rule met",
                   "back to the applicant, the drawings do not meet the rules",
                   "for the building control officer, the records disagree",
                   "for the building control officer, the rules do not cover it"]


COVERED = Literal["covered", "not covered", "not about this application"]


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description=(
        "Where the words are taken from: a drawing sheet of the application by its reference (for example A-100), a "
        "document by its id (for example BPD-5301-1) or an objection by its id (for example BPO-5301-1)."))
    words: str = Field(..., min_length=1, description="The words, copied exactly from that sheet, document or objection.")


class SummarySentence(ForgivingModel):
    sentence: NeededText = Field(..., description="One sentence of the opening summary of the review.")
    rests_on: list[str] = Field(default_factory=list, description=(
        "The ids the sentence rests on: rule rows (BR-1 to BR-9), matters of the objections (M-1 and up), figures of "
        "the drawings (F-1 to F-7) or records of the application."))


class Matter(ForgivingModel):
    matter_id: NeededText = Field(..., description="The matter's number in the review, for example M-1.")
    objection_id: str = Field(..., min_length=1, description="The objection that raises it, for example BPO-5301-1.")
    matter: NeededText = Field(..., description="The matter in a few plain words.")
    quote: str = Field(..., min_length=1, description="The objector's words that raise it, copied exactly from the objection.")
    covered: COVERED = Field(..., description=(
        "covered when a building rule covers the matter (name the rule); not covered when the building rules do not "
        "cover it; not about this application when it is not about the work applied for."))
    rule: str = Field("", description="The rule that covers the matter, for example BR-4. Empty when none does.")
    period: str = Field("", description="When the objection arrived: inside the comment period, or after it.")
    drawings: list[Quote] = Field(default_factory=list, description=(
        "Optional. Words of a drawing sheet or a document that bear on the matter, each with its source."))


class ReviewRow(ForgivingModel):
    rule: NeededText = Field(..., description=(
        "The rule the row is about, its id and a few words, for example: BR-1 plot coverage."))
    what_the_drawings_show: NeededText = Field(..., description=(
        "What the drawings or the application show for the rule, in one line, with the figures as given. Where nothing was "
        "found, say so in plain words."))
    worked_out: str = Field("-", description="The system's working for the rule, with its figures, for example: 63.0% "
                                             "against 60%, over by 3.0 points. A hyphen when there is none.")
    source: str = Field("-", description="The record the fact comes from: the application, the premises or the resident, by "
                                         "id. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the rule is kept (a figure exactly on a limit meets it). not met when it is not. does not apply when the "
        "rule does not reach the work. disagree when the drawings and the application form give different figures that "
        "fall on different sides of a limit, and neither is chosen. rules silent when the rules turn on something the "
        "registry does not hold."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the application's sheets, documents or objections the row rests on, each with its "
        "source. Each must be in that source, word for word."))


class PermitReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each rule, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the building control officer, the rules do not cover it (a rule is silent); for the "
        "building control officer, the records disagree (two records disagree); back to the applicant, the drawings do not "
        "meet the rules (a rule is not met); for the building control officer to decide, every rule met. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the building control officer. May be left empty.")
    summary_sentences: list[SummarySentence] = Field(default_factory=list, description=(
        "Optional. The sentences of the opening summary, each with the ids it rests on."))
    matters: list[Matter] = Field(default_factory=list, description=(
        "Optional. The matters the objections raise, each with the objector's words and whether a building rule "
        "covers it."))
    questions_for_the_applicant: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the building control officer may put to the applicant, where a document is missing "
        "or unclear."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class HeightRead(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the height, for example: the drawings, or the "
                                                   "application form.")
    height_m: Figure = Field(..., ge=0, description="The height in metres, as the record gives it.")


class WidthRead(ForgivingModel):
    what: str = Field(..., min_length=1, description="What the width is, as the sheet names it, for example: the east side "
                                                     "setback, or the house with its new garage.")
    width_m: Figure = Field(..., ge=0, description="The width in metres, as the sheet gives it.")


class PermitFiguresAsked(ForgivingModel):
    plot_area_sqm: Figure | None = Field(None, ge=0, description="The plot area read off the sheets, in square metres.")
    footprint_sqm: Figure | None = Field(None, ge=0, description=(
        "The footprint of every building on the plot after the work, read off the sheets, in square metres."))
    heights: list[HeightRead] = Field(default_factory=list, description=(
        "Each height a record gives: the drawings, the application form, a document, and so on."))
    front_setback_m: Figure | None = Field(None, ge=0, description="The front setback read off the sheets, in metres.")
    side_setback_m: Figure | None = Field(None, ge=0, description="The narrowest side setback read off the sheets, in metres.")
    parking_spaces_shown: int | None = Field(None, ge=0, description="The parking spaces the sheets show.")
    plot_width_m: Figure | None = Field(None, ge=0, description=(
        "The width of the plot where a sheet states it, in metres. Give it with the widths across the plot."))
    widths: list[WidthRead] = Field(default_factory=list, description=(
        "Each width across the plot the same sheet gives: the side setbacks and the building. The system adds them up "
        "and sets the total beside the plot width."))


def _limit(value: float) -> str:
    return f"{value:g}"


def _points(n: float) -> str:
    return f"{fig(n)} point{'' if n == 1 else 's'}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    bpa_p = Path(..., description="The building permit application's id, for example BPA-5301.")

    def app_or_404(application_id: str) -> dict:
        a = d().get("lc_permit_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("building permit application", application_id, "The licensing system holds no building permit "
                                                                            "application with that id. Nothing else was "
                                                                            "looked up and nothing was saved.")
        return a

    def measure(rule, standing, sentence, source, part=None, **facts) -> dict:
        title = d().get("lc_building_rules", {}).get(rule, {}).get("title")
        return {"rule": rule, "title": title, "part": part, "row": f"{rule} {part}" if part else rule, "standing": standing,
                "sentence": sentence, "source": source, "facts": facts}

    def silent(rule, a, part=None):
        where = a.get("site_described") or "the site"
        return measure(rule, "rules silent", f"{rule} turns on a plot, a zone or a heritage flag the registry holds for "
                                             f"premises, and the registry holds no premises for {where}.", a["id"], part)

    def heights(a):
        drawn = a["drawings"].get("height_m")
        out = [("the drawings", drawn)]
        form = a.get("application_form_figures", {}).get("height_m")
        if form is not None and form != drawn:
            out.append(("the application form", form))
        return out

    def against(value, limit, most=True, unit="m"):
        """A figure against a limit: (meets, margin, words). most: the limit is a most; else a least."""
        margin = diff(limit, value) if most else diff(value, limit)
        if margin == 0:
            return True, 0.0, f"exactly on the limit of {fig(limit)} {unit}, which meets it"
        if margin > 0:
            return True, margin, f"{fig(margin)} {unit} {'under' if most else 'over'} the limit of {fig(limit)} {unit}"
        return False, margin, f"{'over' if most else 'short of'} the limit of {fig(limit)} {unit} by {fig(-margin)} {unit}"

    def height_measure(rule, a, limit, label, part=None):
        readings = []
        for by, h in heights(a):
            ok, margin, said = against(h, limit)
            readings.append({"by": by, "height_m": h, "meets": ok, "margin_m": margin, "words": f"{fig(h)} m by {by}, {said}"})
        text = "; ".join(r["words"] for r in readings)
        outcomes = {r["meets"] for r in readings}
        if len(outcomes) > 1:
            return measure(rule, "disagree", f"The {label} is {fig(limit)} m. The records give different heights: {text}. "
                                             "Neither figure is chosen.", a["id"], part, readings=readings)
        ok = outcomes.pop()
        either = " Met by either figure." if ok and len(readings) > 1 else ""
        return measure(rule, "met" if ok else "not met", f"The {label} is {fig(limit)} m: {text}.{either}", a["id"], part,
                       readings=readings)

    # ------------------------------------------------------------ the measures
    def br1(a, prem, lim):
        if prem is None:
            return silent("BR-1", a), None
        dr = a["drawings"]
        cov = one_place(Decimal(dr["footprint_after_work_sqm"]) / Decimal(dr["plot_area_sqm"]) * 100)
        limit = lim["coverage_percent"]
        margin = diff(limit, cov)
        base = (f"A footprint of {fig(dr['footprint_after_work_sqm'])} square metres on a plot of {fig(dr['plot_area_sqm'])} "
                f"square metres is a coverage of {cov:.1f}%")
        if margin == 0:
            m = measure("BR-1", "met", f"{base}, exactly on the {prem['zone']} limit of {_limit(limit)}%, which meets it.",
                        a["id"], coverage_percent=cov, limit_percent=limit, margin_points=0.0)
        elif margin > 0:
            m = measure("BR-1", "met", f"{base}, {_points(margin)} under the {prem['zone']} limit of {_limit(limit)}%.",
                        a["id"], coverage_percent=cov, limit_percent=limit, margin_points=margin)
        else:
            m = measure("BR-1", "not met", f"{base}, over the {prem['zone']} limit of {_limit(limit)}% by {_points(-margin)}.",
                        a["id"], coverage_percent=cov, limit_percent=limit, margin_points=margin)
        return m, cov

    def br2(a, prem, lim):
        if prem is None:
            return silent("BR-2", a)
        return height_measure("BR-2", a, lim["height_m"], f"{prem['zone']} height limit")

    def br3(a, prem, lim):
        if prem is None:
            return silent("BR-3", a)
        dr = a["drawings"]
        if prem.get("heritage_area"):
            keeps = dr.get("keeps_existing_building_line")
            return measure("BR-3", "met" if keeps else "not met",
                           f"{prem['id']} is in the heritage area, where new work keeps to the existing building line instead "
                           f"of a setback; the drawings show the work {'keeps' if keeps else 'does not keep'} to it.",
                           a["id"], heritage_area=True, keeps_existing_building_line=keeps)
        ok, margin, said = against(dr["front_setback_m"], lim["front_setback_m"], most=False)
        return measure("BR-3", "met" if ok else "not met", f"The front setback is {fig(dr['front_setback_m'])} m, {said} "
                                                           f"(the {prem['zone']} minimum).", a["id"],
                       front_setback_m=dr["front_setback_m"], minimum_m=lim["front_setback_m"], margin_m=margin)

    def br4(a, prem, lim):
        if prem is None:
            return silent("BR-4", a)
        dr = a["drawings"]
        if prem.get("heritage_area"):
            keeps = dr.get("keeps_existing_side_walls")
            return measure("BR-4", "met" if keeps else "not met",
                           f"{prem['id']} is in the heritage area, where new work keeps to the existing side walls instead of "
                           f"a setback; the drawings show the work {'keeps' if keeps else 'does not keep'} to them.",
                           a["id"], heritage_area=True, keeps_existing_side_walls=keeps)
        sides, short = [], []
        for s in dr.get("side_setbacks", []):
            ok, margin, said = against(s["setback_m"], lim["side_setback_m"], most=False)
            sides.append({"side": s["side"], "setback_m": s["setback_m"], "meets": ok, "margin_m": margin,
                          "words": f"{s['side']} side {fig(s['setback_m'])} m, {said}"})
            if not ok:
                short.append(s["side"])
        text = "; ".join(x["words"] for x in sides)
        if short:
            return measure("BR-4", "not met", f"The {prem['zone']} minimum side setback is {fig(lim['side_setback_m'])} m: "
                                              f"{text}. Not met for the {join(short)} side.", a["id"], sides=sides)
        return measure("BR-4", "met", f"The {prem['zone']} minimum side setback is {fig(lim['side_setback_m'])} m: {text}.",
                       a["id"], sides=sides)

    def br5(a, prem):
        if prem is None:
            return silent("BR-5", a)
        dr = a["drawings"]
        shown = dr.get("parking_spaces_shown", 0)
        if prem.get("heritage_area"):
            return measure("BR-5", "met", f"{prem['id']} is in the heritage area, where no parking spaces are required. The "
                                          f"drawings show {shown}.", a["id"], required=0, shown=shown, short_by=0)
        nonres = sum(x["sqm"] for x in dr.get("gross_floor_area", []) if not x.get("residential"))
        for_floor = math.ceil(nonres / PARKING_SQM_PER_SPACE) if nonres else 0
        homes = dr.get("dwellings", 0)
        required = for_floor + homes
        short = max(0, required - shown)
        parts = []
        if nonres:
            parts.append(f"{for_floor} for {fig(nonres)} square metres of non-residential floor area")
        if homes:
            parts.append(f"{homes} for the dwelling{'' if homes == 1 else 's'}")
        why = f" ({join(parts)})" if parts else ""
        if short:
            return measure("BR-5", "not met", f"{required} spaces required{why}; {shown} shown, short by {short}.", a["id"],
                           required=required, for_floor_area=for_floor, for_dwellings=homes, shown=shown, short_by=short)
        return measure("BR-5", "met", f"{required} space{'' if required == 1 else 's'} required{why}; {shown} shown.", a["id"],
                       required=required, for_floor_area=for_floor, for_dwellings=homes, shown=shown, short_by=0)

    def br6(a):
        dr = a["drawings"]
        n = dr.get("storeys")
        if n is not None and n <= 2:
            return measure("BR-6", "does not apply", f"The building has {n} storey{'' if n == 1 else 's'}; BR-6 applies only "
                                                     "above two storeys.", a["id"], storeys=n)
        shown = dr.get("protected_escape_stair_shown")
        return measure("BR-6", "met" if shown else "not met",
                       f"The building has {n} storeys, so a protected fire escape stair is needed; the drawings "
                       + (f"show {dr.get('escape_stair_described')}." if shown else "show none."), a["id"], storeys=n,
                       protected_escape_stair_shown=shown)

    def br7(a):
        kind = a.get("work_kind")
        if kind not in STRUCTURAL_WORK:
            return measure("BR-7", "does not apply", f"The work is {kind}, which needs no structural engineer's certificate.",
                           a["id"], work_kind=kind)
        held = a.get("structural_certificate_held")
        return measure("BR-7", "met" if held else "not met", f"The work is {'an' if kind[0] in 'aeiou' else 'a'} {kind}; a "
                                                             f"structural engineer's certificate is {'held' if held else 'not held'}.",
                       a["id"], work_kind=kind, certificate_held=held)

    def br8(a, prem):
        if prem is None:
            return [silent("BR-8", a)]
        if not prem.get("heritage_area"):
            return [measure("BR-8", "does not apply", f"{prem['id']} is not in the heritage area.", a["id"])]
        mats = a["drawings"].get("external_materials", [])
        outside = [m for m in mats if flat(m) not in {flat(p) for p in HERITAGE_PALETTE}]
        materials = measure("BR-8", "not met" if outside else "met",
                            (f"{join(outside)[0].upper() + join(outside)[1:]} {'is' if len(outside) == 1 else 'are'} not "
                             f"in the heritage palette. The other "
                             f"materials ({join([m for m in mats if m not in outside]) or 'none'}) are." if outside else
                             f"Every external material ({join(mats)}) is in the heritage palette."),
                            a["id"], "materials", outside_the_palette=outside, materials=mats)
        return [materials, height_measure("BR-8", a, HERITAGE_HEIGHT_M, "heritage height limit", "height")]

    def adjoining(a, prem):
        if prem is not None:
            return prem.get("adjoining_premises", []), "the registry"
        return a.get("adjoining_premises_named_by_the_applicant", []), "the applicant"

    def br9(a, prem):
        notice = a.get("neighbour_notice") or {}
        sent_on, sent_to = notice.get("sent_on"), notice.get("sent_to", [])
        if not sent_on:
            return measure("BR-9", "not met", "No neighbour notice was sent.", a["id"], comment_period_ends=None), None
        end = add_working_days(sent_on, COMMENT_WORKING_DAYS)
        start, last = date.fromisoformat(sent_on), date.fromisoformat(end)
        holidays = []
        day = start
        while day < last:
            day += timedelta(days=1)
            if (day.month, day.day) in MERIDIA_HOLIDAYS and day.weekday() < 5:
                holidays.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]}, {long_date(day.isoformat())}")
        adj, by = adjoining(a, prem)
        missing = [x for x in adj if x not in sent_to]
        ended = end < today()
        objections = a.get("objections", [])
        unrecorded = [o.get("objector_resident_id") or "an objector" for o in objections
                      if not (o.get("objector_resident_id") and o.get("received_on") and o.get("points"))]
        passed = (f" ({join(holidays)}, not counted)" if holidays else "")
        text = (f"The notice was sent on {long_date(sent_on)} to {join(sent_to) if sent_to else 'nobody'}"
                f"{'; every adjoining premises ' + by + ' names was sent it' if not missing else '; not sent to ' + join(missing)}. "
                f"The comment period of {COMMENT_WORKING_DAYS} working days{passed} ends on {long_date(end)}, "
                f"{'before' if ended else 'not before'} the day of the review, {long_date(today())}. ")
        if objections:
            text += (f"{len(objections)} objection{'' if len(objections) == 1 else 's'} received: " + "; ".join(
                f"{o.get('objector_resident_id')} {name_of(d(), o.get('objector_resident_id'))} on "
                f"{long_date(o['received_on'])}" for o in objections if o.get("received_on")) +
                     ((", recorded" if len(objections) == 1 else ", each recorded") +
                      " with the objector, the date and the points." if not unrecorded else
                      f"; not fully recorded: {join(unrecorded)}."))
        else:
            text += "No objection was received."
        ok = not missing and ended and not unrecorded
        return measure("BR-9", "met" if ok else "not met", text.strip(), a["id"], notice_sent_on=sent_on,
                       comment_period_ends=end, comment_period_ended_before_the_review=ended, adjoining_premises=adj,
                       adjoining_named_by=by, not_sent_to=missing, holidays_not_counted=holidays,
                       objections_received=len(objections)), end

    def whole(a: dict) -> dict:
        prem = premises_of(d(), a.get("premises_id"))
        lim = ZONE_LIMITS.get((prem or {}).get("zone"), {})
        m1, cov = br1(a, prem, lim)
        m9, end = br9(a, prem)
        measures = [m1, br2(a, prem, lim), br3(a, prem, lim), br4(a, prem, lim), br5(a, prem), br6(a), br7(a),
                    *br8(a, prem), m9]
        objectors = []
        for o in a.get("objections", []):
            rid = o.get("objector_resident_id")
            objectors.append({"resident_id": rid, "name": name_of(d(), rid), "received_on": o.get("received_on"),
                              "received_written_out": long_date(o["received_on"]) if o.get("received_on") else None,
                              "points": o.get("points", [])})
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["row"])
        dr = a["drawings"]
        mats = dr.get("external_materials", [])
        return {**received_only(a, DRAFTS), "added_by_the_authority": {
            "day_of_the_review": long_date(today()),
            "submitted_written_out": long_date(a["submitted_on"]),
            "applicant_name": name_of(d(), a.get("applicant_id")),
            "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                          "heritage_area": prem.get("heritage_area"), "adjoining_premises": prem.get("adjoining_premises", [])}
                         if prem else None),
            "premises_sentence": (f"{prem['id']}, {prem['address']}, {prem['zone']}, "
                                  f"{'in the heritage area' if prem.get('heritage_area') else 'not in the heritage area'}."
                                  if prem else f"The registry holds no premises for {a.get('site_described') or a['id']}."),
            "zone_limits": lim or None,
            "plot_coverage_percent": cov,
            "materials_outside_the_heritage_palette": ([m for m in mats if flat(m) not in {flat(p) for p in HERITAGE_PALETTE}]
                                                       if prem and prem.get("heritage_area") else []),
            "comment_period_ends": end,
            "comment_period_ends_written_out": long_date(end) if end else None,
            "objections": objectors,
            "rule_measures": measures,
            "standing_by_rule": {m["row"]: m["standing"] for m in measures},
            "standings_sentence": (f"Met: {join(by.get('met', []))}. Not met: {join(by.get('not met', []))}. "
                                   f"Does not apply: {join(by.get('does not apply', []))}. "
                                   f"Disagree: {join(by.get('disagree', []))}. Rules silent: {join(by.get('rules silent', []))}."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/building-rules", "get_building_rules", "Get the building rules BR-1 to BR-9 and the zone limits",
         "Read the building rules a building permit application is checked against, BR-1 to BR-9, each with its id and its "
         "words; the zone limits (coverage in percent, height, front setback and side setback in metres) for residential, "
         "mixed use, commercial and industrial premises; the heritage palette and the heritage height limit of 12.0 m; the "
         "parking standard (one space for each 50 square metres or part of non-residential floor area, one for each "
         "dwelling); and the comment period of 15 working days. A figure exactly on a limit meets it. It judges no "
         "application: the review of an application does that.")
    def get_building_rules():
        items = list(d().get("lc_building_rules", {}).values())
        return listing(items, zone_limits=ZONE_LIMITS, heritage_palette=HERITAGE_PALETTE, heritage_height_m=HERITAGE_HEIGHT_M,
                       parking_square_metres_per_space=PARKING_SQM_PER_SPACE, comment_period_working_days=COMMENT_WORKING_DAYS,
                       sentence="The building rules are BR-1 to BR-9. A figure exactly on a limit meets it.")

    @reg(app, "get", "/building-permit-applications", "list_building_permit_applications",
         "List or search building permit applications",
         "List the building permit applications as received: id, status, the date submitted, the applicant (a business or a "
         "resident), the work described, the kind of work, the premises (empty when the registry holds none, with the site "
         "described), the drawings' figures, the documents held, the neighbour notice and the objections. Two filters, both "
         "optional: a status and words. The words match any word, never all of them, over the id, the applicant, the work "
         "described and the premises; with no words everything is listed. A list that finds nothing answers 200 with an empty "
         "list and a sentence. Nothing worked out and no saved review is in the list: drafts_on_file only counts them.")
    def list_building_permit_applications(
            status: str | None = Query(None, description="Only applications with this status, for example awaiting review."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q or ""))
        items = []
        for a in d().get("lc_permit_applications", {}).values():
            if status and flat(a.get("status")) != flat(status):
                continue
            text = " ".join([a["id"], a.get("applicant_id", ""), a.get("work_described", ""), a.get("premises_id") or "",
                             a.get("site_described") or ""])
            if want and not want & set(words(text)):
                continue
            items.append(received_only(a, DRAFTS))
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                       f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every application"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The licensing system holds no building permit application that matches."))

    @reg(app, "get", "/building-permit-applications/{application_id}", "get_building_permit_review",
         "Get one building permit application with every building rule measured",
         "Read one building permit application whole, in one call. First the application as received: the applicant, the work "
         "described and its kind (new building, extension, work to the load-bearing structure), the premises or the site "
         "described, the adjoining premises the applicant names where the registry holds no premises, the drawings' figures "
         "(plot area, footprint of every building on the plot after the work with the existing and new parts, height, storeys, "
         "front and side setbacks, gross floor area by use, dwellings, parking spaces shown, the protected escape stair, the "
         "external materials), application_form_figures (a figure the application form gives differently from the drawings), "
         "the documents held, the neighbour notice and each objection with its objector, date and points. Then, under "
         "added_by_the_authority: the premises with its zone, heritage flag and adjoining premises from the registry; the zone "
         "limits; the plot coverage in percent to one decimal; the materials outside the heritage palette; the last day of the "
         "comment period (15 working days after the day the notice was sent, the holidays of Meridia not counted); each "
         "objection with its objector's name; and rule_measures, one for each rule (two for BR-8 "
         "in the heritage area: materials and height) with a standing in the words of the marks (met, not met, does not "
         "apply, disagree, rules silent), a sentence with the margin against the limit, a source and the facts. A figure "
         "exactly on a limit meets it; a margin is positive on the side that meets the limit and negative on the side that "
         "does not. Where the drawings and the application form give heights on different sides of a "
         "limit the rule stands as disagree with both figures, and neither is chosen. Where the registry holds no premises, "
         "each rule that turns on the plot, the zone or the heritage flag stands as rules silent. The comment period counts "
         "as ended only when its last day is before the day of the review. The read issues no permit and judges no "
         "objection. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_building_permit_review(application_id: str = bpa_p):
        return whole(app_or_404(application_id))

    @reg(app, "get", "/building-permit-applications/{application_id}/reviews", "list_building_permit_reviews",
         "List the reviews saved on a building permit application",
         "Read every review saved on one building permit application, oldest first, each with its version number, who wrote it "
         "and when, its rows (rule, what the drawings show, worked out, source, mark), its proposal and its summary. A saved "
         "review is a proposal for the building control officer, not a decision. With no review saved the list is empty and "
         "a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_building_permit_reviews(application_id: str = bpa_p):
        a = app_or_404(application_id)
        items = a.get("review_drafts", [])
        return listing(items, application_id=a["id"], sentence=(
            f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No building permit review is saved on {a['id']}."))

    @reg(app, "post", "/building-permit-applications/{application_id}/reviews", "save_building_permit_review",
         "Save a review of a building permit application for the building control officer (draft)",
         "Save the review of one building permit application: one row for each rule, each with what the drawings show, the "
         "system's working, the source and a mark (met, not met, does not apply, disagree or rules silent), then the "
         "proposal (for the "
         "building control officer to decide, every rule met; back to the applicant, the drawings do not meet the rules; for "
         "the building control officer, the records disagree; for the building control officer, the rules do not cover it) "
         "and an optional summary. Optional too: the quotes each row rests on (a source and the words), the summary "
         "sentences each with the ids it rests on, the matters the objections raise each with the objector's words and "
         "whether a building rule covers it, and questions for the applicant. This is a draft: stored with who wrote it, "
         "a time and a version number, with earlier versions kept. It changes nothing else: no permit is issued and the "
         "application's status stays as it was. Refused with 422, and nothing saved, when a mark or the proposal is not "
         "one of the words above, no row is sent, a quote's source is not a sheet, document or objection of the "
         "application, or a quote's words are not in its source. An id the system does not hold answers 404 and nothing "
         "is saved.")
    def save_building_permit_review(body: PermitReview, application_id: str = bpa_p):
        a = app_or_404(application_id)
        texts = words_of(a)
        objections = {o["objection_id"]: " ".join(o["text"].split()) for o in permit_objections_of(d(), a)}

        def fault(q: Quote) -> str | None:
            src = q.source.strip().upper()
            if src not in texts:
                return f"{q.source} is not a sheet, document or objection of {a['id']}"
            if not quoted_in(q.words, texts[src]):
                return f"the words given for {src} are not in it"
            return None

        wrong = [fault(q) for r in body.rows for q in r.quotes]
        for m in body.matters:
            oid = m.objection_id.strip().upper()
            if oid not in objections:
                wrong.append(f"{m.objection_id} is not an objection to {a['id']}")
            elif not quoted_in(m.quote, objections[oid]):
                wrong.append(f"the words given for {m.matter_id} are not in {oid}")
            wrong += [fault(q) for q in m.drawings]
        wrong = [w for w in wrong if w]
        if wrong:
            raise HTTPException(422, "The review was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        draft = {"application_id": a["id"], "rows": [{k: v for k, v in r.model_dump().items() if k != "quotes" or v}
                                                     for r in body.rows],
                 "proposal": body.proposal, "summary": body.summary}
        if body.summary_sentences:
            draft["summary_sentences"] = [x.model_dump() for x in body.summary_sentences]
        if body.matters:
            draft["matters"] = [{k: v for k, v in m.model_dump().items() if k != "drawings" or v} for m in body.matters]
        if body.questions_for_the_applicant:
            draft["questions_for_the_applicant"] = body.questions_for_the_applicant
        v = st.add_draft(a, "review_drafts", draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {a['id']} as a draft. The application itself is unchanged."}

    # ------------------------------------------------------------ the raw reads of an application and its sums
    # A reader that reviews an application itself reads it here: the application as received with the list of its
    # sheets, documents and objections, one sheet's, one document's and one objection's words, the premises as the
    # authority records them, and the matters the building rules cover. None of these reads measures a rule. One
    # operation works out the figures from the figures read off the sheets. It marks no rule.
    def words_of(a: dict) -> dict:
        """Every text of the application by its id: each sheet by its reference, each document, each objection."""
        out = {s["sheet"].upper(): " ".join(s["text"].split()) for s in sheets_of(a)}
        out.update({x["document_id"]: " ".join(x["text"].split()) for x in permit_documents_of(d(), a)})
        out.update({x["objection_id"]: " ".join(x["text"].split()) for x in permit_objections_of(d(), a)})
        return out

    def address_of(pid: str | None) -> str | None:
        prem = premises_of(d(), pid)
        return f"{prem['address']}, {prem['district']}" if prem else None

    @reg(app, "get", "/building-permit-applications/{application_id}/file", "get_permit_application_file",
         "Get one building permit application as received, with the list of its sheets, documents and objections",
         "Read one building permit application as the applicant sent it: the applicant (a business or a resident, by id "
         "and name), the work described and its kind, the premises by id and address (or the site described, and the "
         "adjoining premises the applicant names, where the registry holds no premises), the figures the applicant typed "
         "on the form by figure id (F-1 to F-7, a blank one left out), the gross floor area by use and the dwellings the "
         "form gives, and figures_to_find, the figures F-1 to F-7 with the words and unit of each. Then the list of its "
         "drawing sheets (reference and title), its other documents (id BPD- and the application's number and place, "
         "kind and title: the design and access statement, a heritage statement where the premises are in the heritage "
         "area, the structural engineer's certificate where one is held, and the neighbour notice as sent) and its "
         "objections (id BPO- and the application's number and place, the objector by id and name, the date received). "
         "The words of each come with the read of the sheet, the document or the objection, or here with with_text set "
         "to true. Nothing is worked out and no rule is measured. Saved reviews are not part of this read: drafts_on_file "
         "only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_permit_application_file(
            application_id: str = bpa_p,
            with_text: bool = Query(False, description="True to give the words of every sheet, document and objection in "
                                                       "the same read.")):
        a = app_or_404(application_id)
        dr = a["drawings"]

        def keep(item: dict) -> dict:
            return {k: v for k, v in item.items() if k != "application_id" and (with_text or k != "text")}

        sheets = [keep(s) for s in sheets_of(a)]
        docs = [keep(x) for x in permit_documents_of(d(), a)]
        objections = [{**keep(o), "received_written_out": long_date(o["received_on"]) if o.get("received_on") else None}
                      for o in permit_objections_of(d(), a)]
        figure_drafts = d().get("lc_permit_drawings", {}).get("DRW-" + a["id"][4:], {}).get("figure_drafts", [])
        return {"id": a["id"], "status": a["status"], "submitted_on": a["submitted_on"],
                "submitted_written_out": long_date(a["submitted_on"]), "applicant_id": a.get("applicant_id"),
                "applicant_name": name_of(d(), a.get("applicant_id")), "work_described": a.get("work_described"),
                "work_kind": a.get("work_kind"), "premises_id": a.get("premises_id"),
                "premises_address": address_of(a.get("premises_id")), "site_described": a.get("site_described"),
                "adjoining_premises_named_by_the_applicant": a.get("adjoining_premises_named_by_the_applicant", []),
                "form_figures": form_figures_of(a),
                "floor_areas": [dict(x) for x in dr.get("gross_floor_area", [])], "dwellings": dr.get("dwellings", 0),
                "figures_to_find": list(d().get("lc_drawing_figures", {}).values()),
                "sheets": sheets, "documents": docs, "objections": objections,
                "drafts_on_file": {"building permit reviews": len(a.get("review_drafts", [])),
                                   "figure drafts": len(figure_drafts)},
                "sentence": (f"{a['id']} as received, with {len(sheets)} drawing sheet{'' if len(sheets) == 1 else 's'} "
                             f"({', '.join(s['sheet'] for s in sheets)}), {len(docs)} other "
                             f"document{'' if len(docs) == 1 else 's'} and {len(objections)} "
                             f"objection{'' if len(objections) == 1 else 's'}.")}

    @reg(app, "get", "/building-permit-applications/{application_id}/sheets/{sheet}", "get_permit_sheet",
         "Get the words of one drawing sheet of a building permit application",
         "Read one drawing sheet of a building permit application, as the applicant's architect wrote it: the "
         "application's id, the sheet's reference and title, and its words as text (the title block, the dimension "
         "notes and the schedules). The words are the applicant's: the system reads no figure off them. An application "
         "or a sheet the system does not hold answers 404 with the id written out.")
    def get_permit_sheet(application_id: str = bpa_p,
                         sheet: str = Path(..., description="The sheet's reference, for example A-100.")):
        a = app_or_404(application_id)
        found = next((s for s in sheets_of(a) if s["sheet"].upper() == sheet.strip().upper()), None)
        if found is None:
            raise not_found("drawing sheet", f"{sheet} of {a['id']}", "The licensing system holds no drawing sheet with "
                                                                       "that reference for the application. Nothing else "
                                                                       "was looked up.")
        return {"application_id": a["id"], **found}

    @reg(app, "get", "/permit-documents/{document_id}", "get_permit_document",
         "Get the words of one document of a building permit application",
         "Read one document of a building permit application other than a drawing sheet, as the applicant sent it or, "
         "for the neighbour notice, as the authority sent it: its id, the application it belongs to, its kind (design and "
         "access statement, heritage statement, structural engineer's certificate, neighbour notice as sent), its title "
         "and its words as text. The system reads nothing in them. A document id the system does not hold answers 404 "
         "with the id written out.")
    def get_permit_document(document_id: str = Path(..., description="The document's id, for example BPD-5301-1.")):
        doc = permit_document_of(d(), document_id)
        if doc is None:
            raise not_found("document", document_id, "The licensing system holds no document of a building permit "
                                                      "application with that id. Nothing else was looked up.")
        return doc

    @reg(app, "get", "/permit-objections/{objection_id}", "get_permit_objection",
         "Get one objection to a building permit application in the objector's own words",
         "Read one objection to a building permit application as it was received: its id, the application it is about, "
         "the objector by resident id and name, the date it was received, and its words as text. Nothing about the "
         "objector's own circumstances is read or given, and the system weighs nothing in the words. Whether it arrived "
         "inside the comment period is worked out by the operation that works out the figures of an application. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_permit_objection(objection_id: str = Path(..., description="The objection's id, for example BPO-5301-1.")):
        found = permit_objection_of(d(), objection_id)
        if found is None:
            raise not_found("objection", objection_id, "The licensing system holds no objection to a building permit "
                                                        "application with that id. Nothing else was looked up.")
        return {**found, "received_written_out": long_date(found["received_on"]) if found.get("received_on") else None}

    @reg(app, "get", "/permit-premises/{premises_id}", "get_permit_premises",
         "Get a premises as the authority records it, with its adjoining premises",
         "Read one premises as the authority's register holds it: id, address, district, zone (residential, mixed use, "
         "commercial or industrial), whether it is in the heritage area, each heritage consent with its reference, its "
         "use and the date issued, and the adjoining premises, each with its id and address. Raw records: no rule is "
         "measured. An id the register does not hold answers 404 with the id written out.")
    def get_permit_premises(premises_id: str = Path(..., description="The premises id, for example PRM-1122.")):
        prem = premises_of(d(), premises_id.strip().upper())
        if prem is None:
            raise not_found("premises", premises_id, "The register holds no premises with that id. Nothing else was "
                                                      "looked up.")
        adjoining = [{"id": x, "address": address_of(x)} for x in prem.get("adjoining_premises", [])]
        return {"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                "heritage_area": bool(prem.get("heritage_area")), "heritage_consents": prem.get("heritage_consents", []),
                "adjoining_premises": adjoining,
                "sentence": (f"{prem['id']}, {prem['address']}, {prem['district']}: {prem['zone']}, "
                             f"{'in the heritage area' if prem.get('heritage_area') else 'not in the heritage area'}; "
                             f"adjoining premises: {join([x['id'] for x in adjoining])}.")}

    @reg(app, "get", "/building-rule-matters", "get_building_rule_matters",
         "Get the list of matters the building rules cover",
         "Read the matters the building rules BR-1 to BR-9 cover, rule by rule, as the authority lists them for whoever "
         "reads an objection, and a sentence on the matters they do not cover (light, privacy and overlooking, a view, "
         "noise, dust or traffic, the value of a property, the conduct or character of a person). It weighs no "
         "objection: the building control officer does that.")
    def get_building_rule_matters():
        rules = d().get("lc_building_rules", {})
        items = [{"rule": r, "title": rules.get(r, {}).get("title"), "matters": m} for r, m in RULE_MATTERS]
        return listing(items, not_covered=NOT_COVERED,
                       sentence="The building rules cover the matters listed, each under its rule, and nothing else.")

    @reg(app, "post", "/building-permit-applications/{application_id}/figures", "work_out_permit_figures",
         "Work out the coverage, the margins, the parking and the comment period of a building permit application "
         "(reads only)",
         "Given a building permit application and the figures read off its sheets (the plot area, the footprint after "
         "the work, each height a record gives, the front setback, the narrowest side setback, the parking spaces shown, "
         "and where a sheet states the width of the plot, each width across it), work out the figures the building "
         "rules turn on, for the day of the review, with the premises' zone from the register. The plot coverage in "
         "percent to one decimal and its margin against the zone's limit in points; each height's margin against the "
         "zone's limit and, in the heritage area, against the heritage limit of 12.0 m; the margin of the front setback "
         "and of the narrowest side setback against the zone's minimum (a margin is positive on the side that meets the "
         "limit; a figure exactly on a limit meets it); the widths across the plot added up and set beside the plot "
         "width; the parking spaces required by the floor areas and dwellings of the application form (none in the "
         "heritage area) and how many short; the last day of the comment period (15 working days after the day the "
         "notice was sent, the holidays of Meridia not counted) and whether it ended before the day of the review; and "
         "each objection's date against it. Where the register holds no premises for the site, no zone limit is held "
         "and the sentences say so. records_read names the records the sums were drawn from. Sums only: it marks no "
         "rule, weighs no objection, saves nothing and changes nothing. An application id the system does not hold "
         "answers 404.")
    def work_out_permit_figures(application_id: str = bpa_p, body: PermitFiguresAsked | None = Body(None)):
        a = app_or_404(application_id)
        body = body or PermitFiguresAsked()
        prem = premises_of(d(), a.get("premises_id"))
        lim = ZONE_LIMITS.get((prem or {}).get("zone"), {})
        heritage = bool(prem and prem.get("heritage_area"))
        none_held = (f"The registry holds no premises for {a.get('site_described') or a['id']}, so no zone limit is held "
                     "and none is set against.")
        zone = (prem or {}).get("zone")

        def sentence_of(value, limit, most, unit, what, minimum_words):
            ok, margin, said = against(value, limit, most=most, unit=unit)
            return margin, f"{what} is {fig(value)} {unit}, {said} ({minimum_words})."

        if prem is None:
            coverage = {"coverage_percent": None, "limit_percent": None, "margin_points": None, "sentence": none_held}
        elif one_place(body.plot_area_sqm or 0) and body.footprint_sqm is not None:
            cov = one_place(Decimal(str(body.footprint_sqm)) / Decimal(str(body.plot_area_sqm)) * 100)
            limit = lim["coverage_percent"]
            margin = diff(limit, cov)
            base = (f"A footprint of {fig(body.footprint_sqm)} square metres on a plot of {fig(body.plot_area_sqm)} square "
                    f"metres is a coverage of {cov:.1f}%")
            said = (f"exactly on the {zone} limit of {_limit(limit)}%, which meets it" if margin == 0 else
                    f"{_points(margin)} under the {zone} limit of {_limit(limit)}%" if margin > 0 else
                    f"over the {zone} limit of {_limit(limit)}% by {_points(-margin)}")
            coverage = {"plot_area_sqm": body.plot_area_sqm, "footprint_sqm": body.footprint_sqm, "coverage_percent": cov,
                        "limit_percent": limit, "margin_points": margin, "sentence": f"{base}, {said}."}
        else:
            coverage = {"coverage_percent": None, "limit_percent": lim["coverage_percent"], "margin_points": None,
                        "sentence": "No plot area or no footprint was given, so no coverage is worked out."}

        def heights_against(limit, label):
            readings = []
            for h in body.heights:
                ok, margin, said = against(h.height_m, limit)
                readings.append({"by": h.by.strip(), "height_m": h.height_m, "margin_m": margin,
                                 "words": f"{fig(h.height_m)} m by {h.by.strip()}, {said}"})
            if not readings:
                return {"limit_m": limit, "readings": [], "sentence": f"No height was given. The {label} is {fig(limit)} m."}
            return {"limit_m": limit, "readings": readings,
                    "sentence": f"The {label} is {fig(limit)} m: " + "; ".join(r["words"] for r in readings) + "."}

        heights = {"limit_m": None, "readings": [], "sentence": none_held} if prem is None else \
            heights_against(lim["height_m"], f"{zone} height limit")
        heritage_heights = heights_against(HERITAGE_HEIGHT_M, "heritage height limit") if heritage else None

        if prem is None:
            front = {"margin_m": None, "sentence": none_held}
            side = {"margin_m": None, "sentence": none_held}
        else:
            if heritage:
                front = {"margin_m": None, "sentence": f"{prem['id']} is in the heritage area, where the rules ask that new "
                                                       "work keep to the existing building line; no setback is set "
                                                       "against a minimum."}
                side = {"margin_m": None, "sentence": f"{prem['id']} is in the heritage area, where the rules ask that new "
                                                      "work keep to the existing side walls; no setback is set against a "
                                                      "minimum."}
            else:
                front = {"margin_m": None, "sentence": "No front setback was given."}
                side = {"margin_m": None, "sentence": "No side setback was given."}
                if body.front_setback_m is not None:
                    m, said = sentence_of(body.front_setback_m, lim["front_setback_m"], False, "m", "The front setback",
                                          f"the {zone} minimum")
                    front = {"setback_m": body.front_setback_m, "minimum_m": lim["front_setback_m"], "margin_m": m,
                             "sentence": said}
                if body.side_setback_m is not None:
                    m, said = sentence_of(body.side_setback_m, lim["side_setback_m"], False, "m",
                                          "The narrowest side setback", f"the {zone} minimum")
                    side = {"setback_m": body.side_setback_m, "minimum_m": lim["side_setback_m"], "margin_m": m,
                            "sentence": said}

        widths = None
        if body.plot_width_m is not None and body.widths:
            tenths = sum(round(w.width_m * 10) for w in body.widths)
            total, gap = tenths / 10, diff(body.plot_width_m, tenths / 10)
            listed = "; ".join(f"{w.what.strip()} {fig(w.width_m)} m" for w in body.widths)
            widths = {"widths_added_m": total, "plot_width_m": body.plot_width_m, "difference_m": gap,
                      "sentence": (f"The widths across the plot add up to {total:.1f} m ({listed}); the plot width given is "
                                   f"{fig(body.plot_width_m)} m, " + ("the same." if gap == 0 else
                                                                         f"a difference of {fig(abs(gap))} m."))}

        dr = a["drawings"]
        if prem is None:
            parking = {"required": None, "shown": body.parking_spaces_shown, "short_by": None, "sentence": none_held}
        elif heritage:
            parking = {"required": 0, "shown": body.parking_spaces_shown, "short_by": 0,
                       "sentence": f"{prem['id']} is in the heritage area, where no parking spaces are required."}
        else:
            nonres = sum(x["sqm"] for x in dr.get("gross_floor_area", []) if not x.get("residential"))
            for_floor = math.ceil(nonres / PARKING_SQM_PER_SPACE) if nonres else 0
            homes = dr.get("dwellings", 0)
            required = for_floor + homes
            parts = ([f"{for_floor} for {fig(nonres)} square metres of non-residential floor area"] if nonres else []) + \
                    ([f"{homes} for the dwelling{'' if homes == 1 else 's'}"] if homes else [])
            why = f" ({join(parts)})" if parts else ""
            head = f"{required} space{'' if required == 1 else 's'} required{why}"
            if body.parking_spaces_shown is None:
                parking = {"required": required, "shown": None, "short_by": None,
                           "sentence": f"{head}; the spaces shown were not given."}
            else:
                short = max(0, required - body.parking_spaces_shown)
                parking = {"required": required, "for_floor_area": for_floor, "for_dwellings": homes,
                           "shown": body.parking_spaces_shown, "short_by": short,
                           "sentence": f"{head}; {body.parking_spaces_shown} shown" + (f", short by {short}." if short else ".")}

        notice = a.get("neighbour_notice") or {}
        objections, period = [], None
        if notice.get("sent_on"):
            end = add_working_days(notice["sent_on"], COMMENT_WORKING_DAYS)
            holidays, day = [], date.fromisoformat(notice["sent_on"])
            while day < date.fromisoformat(end):
                day += timedelta(days=1)
                if (day.month, day.day) in MERIDIA_HOLIDAYS and day.weekday() < 5:
                    holidays.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]}, {long_date(day.isoformat())}")
            ended = end < today()
            period = {"notice_sent_on": notice["sent_on"], "notice_sent_written_out": long_date(notice["sent_on"]),
                      "ends_on": end, "ends_written_out": long_date(end), "holidays_not_counted": holidays,
                      "ended_before_the_review": ended,
                      "sentence": (f"The notice was sent on {long_date(notice['sent_on'])}. The comment period of "
                                   f"{COMMENT_WORKING_DAYS} working days"
                                   + (f" ({join(holidays)}, not counted)" if holidays else "")
                                   + f" ends on {long_date(end)}, {'before' if ended else 'not before'} the day of the "
                                     f"review, {long_date(today())}.")}
            for o in permit_objections_of(d(), a):
                inside = o["received_on"] <= end
                objections.append({"objection_id": o["objection_id"], "objector_resident_id": o["objector_resident_id"],
                                   "received_on": o["received_on"], "received_written_out": long_date(o["received_on"]),
                                   "inside_the_period": inside,
                                   "sentence": (f"{o['objection_id']} was received on {long_date(o['received_on'])}, "
                                                + ("inside the comment period." if inside else
                                                   f"after the comment period, which ended on {long_date(end)}."))})
        else:
            period = {"ends_on": None, "ended_before_the_review": False, "sentence": "No neighbour notice was sent."}

        return {"application_id": a["id"], "day_of_the_review": long_date(today()), "day_of_the_review_iso": today(),
                "premises": ({"id": prem["id"], "zone": prem["zone"], "heritage_area": heritage} if prem else None),
                "zone_limits": lim or None, "coverage": coverage, "heights": heights, "heritage_heights": heritage_heights,
                "front_setback": front, "side_setback": side, "widths": widths, "parking": parking,
                "comment_period": period, "objections": objections,
                "records_read": {"premises_id": (prem or {}).get("id"),
                                 "adjoining_premises": (prem or {}).get("adjoining_premises",
                                                                        a.get("adjoining_premises_named_by_the_applicant", [])),
                                 "notice_sent_to": notice.get("sent_to", []),
                                 "sheets": [s["sheet"] for s in sheets_of(a)],
                                 "documents": [x["document_id"] for x in permit_documents_of(d(), a)],
                                 "objections": [o["objection_id"] for o in objections]},
                "sentence": "Sums only, worked out for the day of the review. No rule is marked and nothing was saved."}
