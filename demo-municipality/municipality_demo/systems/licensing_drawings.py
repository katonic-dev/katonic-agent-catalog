"""Licensing, part 7: the drawing sheets of a building permit application, read for their figures, added to the licensing
app.

For a building permit application the system gives, in one read, the words on each drawing sheet the applicant submitted,
the figures to find (F-1 to F-7, each with its unit) and the figures the applicant gave on the application form, a blank
one left out. What it cannot do is read a figure off a sheet: the sheets are the architect's own words. A saved draft sets
each figure as the drawings show it beside the form's. Nothing here accepts an application, measures a building rule or
changes a figure on the application.
"""

from __future__ import annotations

from fastapi import HTTPException

from ..common import Ctx
from ..seed_common import long_date
from ..seed_registry import name_of
from .case_files import case_file_operations, draft_body, drafts_left_out

FIELD = "figure_drafts"
STANDINGS = ("same as the form", "differs from the form", "not on the form", "not shown on the drawings")
PROPOSALS = ("for the building control officer, figures on the drawings differ from the form: check them before the review",
             "for the building control officer, figures are not shown on the drawings: ask the applicant",
             "for the building control officer, the figures are ready to check")

FiguresDraft = draft_body(
    "DrawingFiguresDraft",
    part_words="one row for each figure F-1 to F-7, named by its id and words.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: figures differ from the form (any row is differs from the form); figures are "
                   "not shown on the drawings (any row is not shown on the drawings); otherwise the figures are ready to "
                   "check."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        # The set is keyed DRW- and the number, so that no key is an id another record set holds; each record keeps
        # the application's id.
        ident = ident.upper()
        r = d().get("lc_permit_drawings", {}).get("DRW-" + ident[4:]) if ident.startswith("BPA-") else None
        if r is None and ident in d().get("lc_permit_applications", {}):
            raise HTTPException(404, f"The licensing system holds no drawing sheets for {ident}. Nothing else was looked up "
                                     "and nothing was saved.")
        return r

    def whole(r: dict) -> dict:
        data = d()
        a = data.get("lc_permit_applications", {}).get(r["id"], {})
        figures = list(data.get("lc_drawing_figures", {}).values())
        where = a.get("premises_id") or a.get("site_described")
        blank = [f["id"] for f in figures if f["id"] not in r["form_figures"]]
        return {**drafts_left_out(r, FIELD, "figure drafts"),
                "applicant_id": a.get("applicant_id"), "applicant_name": name_of(data, a.get("applicant_id")),
                "work_described": a.get("work_described"), "work_kind": a.get("work_kind"), "where": where,
                "submitted_on": a.get("submitted_on"), "figures_to_find": figures,
                "added_by_the_authority": {
                    "case_line": (f"{r['id']}, {a.get('work_kind')} at {where}, submitted on "
                                  f"{long_date(a.get('submitted_on'))} by {a.get('applicant_id')} "
                                  f"{name_of(data, a.get('applicant_id'))}."),
                    "for_whom": "the building control officer",
                    "sentence": (f"{len(r['sheets'])} drawing sheets: {', '.join(s['sheet'] for s in r['sheets'])}. The form "
                                 f"gives {len(figures) - len(blank)} of the {len(figures)} figures"
                                 + (f"; it leaves {', '.join(blank)} blank." if blank else ".")),
                }}

    case_file_operations(
        app, st, base="/permit-drawings", param="application_id", example="BPA-5301", noun="building permit application",
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=FiguresDraft,
        read_op="get_permit_drawings", read_summary="Get the drawing sheets and form figures of a building permit application",
        read_description=(
            "Read the drawing sheets of one building permit application, in one call, to find its figures. The application's "
            "id, the applicant, the work described and where; sheets, each with its reference, its title and the words on "
            "it as the architect wrote them (title block, dimension notes and schedules); figures_to_find, the figures F-1 "
            "to F-7 with the words and unit of each (plot area, footprint after the work, height, storeys, front setback, "
            "narrowest side setback, parking spaces); and form_figures, the figures the applicant gave on the application "
            "form by figure id, a blank one left out. Then, under added_by_the_authority: case_line, for_whom and a "
            "sentence. The system does not read a figure off a sheet. The read accepts nothing, measures no rule and "
            "changes no figure. Saved figure drafts are not part of this read: drafts_on_file only counts them. An id the "
            "system holds no drawing sheets for answers 404 with the id written out."),
        list_op="list_drawing_figure_drafts", list_summary="List the figure drafts saved on a building permit application",
        save_op="save_drawing_figures",
        save_summary="Save the figures read off the drawings beside the form's, for the building control officer (draft)",
        save_description=(
            "Save the figures of one building permit application as the drawings show them: one row for each figure F-1 "
            "to F-7, each with what the drawings show (the value, the sheet and the sentence it is read from, and the "
            "form's figure), the sheet as the source and the standing (same as the form, differs from the form, not on "
            "the form, not shown on the drawings), then the proposal (for the building control officer: figures on the "
            "drawings differ from the form, check them before the review; figures are not shown on the drawings, ask the "
            "applicant; or the figures are ready to check) and an optional summary. This is a draft: stored with who wrote "
            "it, a time and a version number, with earlier versions kept. It changes nothing else: the application, its "
            "figures and its review stay as they are. Refused with 422, and nothing saved, when a standing or the proposal "
            "is not one of the words above or no row is sent. An id the system does not hold answers 404 and nothing is "
            "saved."),
        draft_noun="figure draft", unchanged="The application and its figures are unchanged.")
