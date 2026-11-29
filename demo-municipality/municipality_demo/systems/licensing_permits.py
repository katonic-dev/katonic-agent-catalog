"""Licensing, part 2: building permit applications and the building rules BR-1 to BR-9, added to the licensing app.

For an application the system works out the plot coverage in percent to one decimal, each figure's margin against the
zone's limit (a figure exactly on a limit meets it), the parking spaces required, the storey count against BR-6, the
materials outside the heritage palette, the last day of the comment period in working days, and for each objector who is a
resident the registry's vulnerability flag. Where the application form and the drawings give different figures, each is
measured and neither is chosen. Nothing here issues a permit or judges an objection.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import MERIDIA_HOLIDAYS, add_working_days, long_date
from ..seed_licensing_permits import (COMMENT_WORKING_DAYS, HERITAGE_HEIGHT_M, HERITAGE_PALETTE, PARKING_SQM_PER_SPACE,
                                      STRUCTURAL_WORK, ZONE_LIMITS)
from ..seed_registry import name_of, premises_of, vulnerability_of
from .licensing_shared import clean_proposal, diff, fig, flat, join, one_place, received_only, words

DRAFTS = {"review_drafts": "building_permit_reviews"}
MARK = Literal["met", "not met", "does not apply", "disagree", "rules silent", "vulnerable resident"]
PROPOSAL = Literal["for the building control officer to decide, every rule met",
                   "back to the applicant, the drawings do not meet the rules",
                   "for the building control officer, the records disagree",
                   "for the building control officer, the rules do not cover it"]


class ReviewRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description=(
        "The rule the row is about, its id and a few words, for example: BR-1 plot coverage. For the row of its own that "
        "names an objector with a vulnerability flag, the objector, for example: objector RES-3131."))
    what_the_drawings_show: str = Field(..., min_length=1, description=(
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
        "registry does not hold. vulnerable resident for the row of its own that names an objector with the registry's "
        "vulnerability flag."))


class PermitReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each rule, in the order of the table, and a "
                                                                 "row of its own for each objector with a vulnerability flag.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the building control officer, the rules do not cover it (a rule is silent); for the "
        "building control officer, the records disagree (two records disagree); back to the applicant, the drawings do not "
        "meet the rules (a rule is not met); for the building control officer to decide, every rule met. A vulnerable "
        "objector does not change the proposal. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the building control officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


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
            flag = vulnerability_of(d(), rid)
            objectors.append({"resident_id": rid, "name": name_of(d(), rid), "received_on": o.get("received_on"),
                              "received_written_out": long_date(o["received_on"]) if o.get("received_on") else None,
                              "points": o.get("points", []), "vulnerability_flag": flag is not None,
                              "vulnerability_reason": (flag or {}).get("reason")})
        vulnerable = [{"resident_id": o["resident_id"], "name": o["name"], "reason": o["vulnerability_reason"],
                       "sentence": f"{o['resident_id']} {o['name']}, an objector, has the registry's vulnerability flag: "
                                   f"{o['vulnerability_reason']}."} for o in objectors if o["vulnerability_flag"]]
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
            "objectors_with_a_vulnerability_flag": vulnerable,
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
         "objector with the registry's vulnerability flag and its reason; and rule_measures, one for each rule (two for BR-8 "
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
         "system's working, the source and a mark (met, not met, does not apply, disagree, rules silent, or vulnerable "
         "resident for the row of its own that names an objector with a vulnerability flag), then the proposal (for the "
         "building control officer to decide, every rule met; back to the applicant, the drawings do not meet the rules; for "
         "the building control officer, the records disagree; for the building control officer, the rules do not cover it) "
         "and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier "
         "versions kept. It changes nothing else: no permit is issued and the application's status stays as it was. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_building_permit_review(body: PermitReview, application_id: str = bpa_p):
        a = app_or_404(application_id)
        v = st.add_draft(a, "review_drafts", {"application_id": a["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "application_id": a["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {a['id']} as a draft. The application itself is unchanged."}
