"""Inpatient, part 5: the rota weeks, the staffing establishment and the rota rules RS-1 to RS-4, registered on the
inpatient app.

For a week the system sets out each ward at each grade against its establishment: every shift filled (bank and agency
staff counting at their own grade); the shifts left short, each with the staff on it of its own grade, a healthcare
assistant on a registered nurse's shift never counting toward it; or, where the ward's rota is not published, that the
shifts cannot be checked. The review books no one. One change covers an unfilled shift with bank or agency staff of the
grade left short, in the name of the staffing manager (AU-17).
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_registry import name_of
from ..seed_rota import GRADES, SHIFTS, WARD_IDS, establishment_key
from .check_shared import as_date, check_models, register_check, week_end, week_key
from .decisions import CHANGED, ChangeModel, RealDate, StaffId, Text, WholeNumber, holder, refused, signed
from .flow_shared import join, plural, received_only

DRAFTS = {"rota_drafts": "rota_gap_reviews"}
MARKS = ("filled", "unfilled", "cannot tell")
PROPOSALS = ("for the staffing manager, every shift filled", "for the staffing manager, unfilled shifts to cover",
             "for the staffing manager, a rota to settle first")

Review = check_models(
    "RotaGapReview", MARKS, PROPOSALS,
    item_doc="The ward and the grade, for example: WRD-31 Kestrel Ward, registered nurses.",
    proposal_doc="The first that applies: for the staffing manager, unfilled shifts to cover (any unfilled); for the "
                 "staffing manager, a rota to settle first (any cannot tell); for the staffing manager, every shift filled.",
    rows_doc="One row for each ward and grade, the wards in order, registered nurses before healthcare assistants.")


class ShiftCover(ChangeModel):
    covered_by: StaffId = Field(..., description="The staff id of the staffing manager, who covers the shift: STF-9908.")
    ward_id: Text = Field(..., description="The ward's id, for example WRD-31.")
    date: RealDate = Field(..., description="The day of the shift, a day of the week named, for example 2026-12-15.")
    shift: Literal[SHIFTS] = Field(..., description="early, late or night.")  # type: ignore[valid-type]
    grade: Literal[GRADES] = Field(..., description=(  # type: ignore[valid-type]
        "The grade of the staff who cover the shift, the grade left short: registered nurse or healthcare assistant."))
    number: WholeNumber = Field(..., description="How many staff cover it, from 1 to the number short.")
    source: Literal["bank", "agency"] = Field(..., description="Where the staff come from: bank or agency.")


def not_held(k: str) -> str:
    if as_date(k):
        return f"The inpatient system holds no rota for the week of {long_date(k)} to {long_date(week_end(k))}."
    return "That is not a date. Give the week by any of its days, for example 2026-12-14 or 14 Dec 2026."


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def needs(ward_id, grade) -> str:
        n = d()["ip_staffing_establishment"][establishment_key(ward_id)][grade]
        return f"The establishment: {n['early']} on each early, {n['late']} on each late and {n['night']} on each night shift."

    def row(w: dict, ward_id: str, grade: str) -> dict:
        item = f"{ward_id} {name_of(d(), ward_id)}, {grade}s"
        facts = {"ward_id": ward_id, "grade": grade, "published": ward_id in w["published_ward_ids"], "gaps": [],
                 "bank_or_agency": []}
        if not facts["published"]:
            return {"item": item, "standing": "cannot tell", "source": "the rota", "facts": facts,
                    "sentence": f"The rota of {name_of(d(), ward_id)} for the week is not published, so its shifts cannot be "
                                "checked (RS-4)."}
        est = d()["ip_staffing_establishment"][establishment_key(ward_id)][grade]
        notes = []
        for s in [x for x in w["shifts_not_as_establishment"] if x["ward_id"] == ward_id and x["grade"] == grade]:
            required, own = est[s["shift"]], s["own_grade_on_it"]
            when = f"the {s['shift']} of {long_date(s['date'])}"
            if own < required:
                facts["gaps"].append({"date": s["date"], "shift": s["shift"], "required": required, "counted": own,
                                      "short": required - own})
                text = f"{when}: {required} needed, {own} on it"
                if s["lower_grade_on_it"]:
                    text += (f" and {plural(s['lower_grade_on_it'], 'healthcare assistant')}, who does not count toward "
                             "the registered nurse establishment (RS-3)")
                notes.append(f"{text}; {required - own} short")
            if s["bank_or_agency"]:
                facts["bank_or_agency"].append({"date": s["date"], "shift": s["shift"], "count": s["bank_or_agency"]})
                if own >= required:
                    notes.append(f"{when} is filled with {plural(s['bank_or_agency'], 'bank or agency ' + grade)}, who "
                                 f"{'counts' if s['bank_or_agency'] == 1 else 'count'} at their own grade (RS-2)")
        if facts["gaps"]:
            return {"item": item, "standing": "unfilled", "source": "the rota; the establishment", "facts": facts,
                    "sentence": f"{needs(ward_id, grade)} Unfilled: " + "; ".join(n for n in notes if "short" in n) + "."
                                + "".join(f" Also: {n}." for n in notes if "short" not in n)}
        extra = "".join(f" {n[0].upper()}{n[1:]}." for n in notes)
        return {"item": item, "standing": "filled", "source": "the rota; the establishment", "facts": facts,
                "sentence": f"{needs(ward_id, grade)} Every shift of the week is filled.{extra}"}

    def measure(w: dict) -> dict:
        rows = [row(w, ward_id, grade) for ward_id in WARD_IDS for grade in GRADES]
        unpublished = [f"{x} {name_of(d(), x)}" for x in WARD_IDS if x not in w["published_ward_ids"]]
        return {"week_written_out": f"{long_date(w['week_starts'])} to {long_date(w['week_ends'])}",
                "heading": (f"The rota of the week of {long_date(w['week_starts'])} to {long_date(w['week_ends'])}: "
                            f"{plural(len(WARD_IDS), 'ward')} at {plural(len(GRADES), 'grade')}, "
                            f"{len(SHIFTS)} shifts a day; "
                            + (f"not published for {join(unpublished)}." if unpublished else "published for every ward.")),
                "rows": rows}

    @reg(app, "get", "/staffing-establishment", "get_staffing_establishment", "Get each ward's staffing establishment",
         "Read the staff each ward's early, late and night shift needs at each grade (registered nurse, healthcare "
         "assistant). It judges no rota: the review read does that.")
    def get_staffing_establishment():
        items = list(d().get("ip_staffing_establishment", {}).values())
        return listing(items, sentence=f"The establishment of {plural(len(items), 'ward')}.")

    @reg(app, "get", "/rota-weeks", "list_rota_weeks", "List the rota weeks held",
         "List the rota weeks the inpatient system holds, each named by its first day (id, week_starts, week_ends), with "
         "the wards whose rota is published and the shifts not staffed exactly as the establishment asks. A shift covered by "
         "the staffing manager holds each cover, with who made it and when. Nothing is worked out and no saved review is shown: "
         "drafts_on_file only counts them. It reads only.")
    def list_rota_weeks():
        items = [received_only(w, DRAFTS) for w in d().get("ip_rota_weeks", {}).values()]
        return listing(items, sentence=f"The inpatient system holds {plural(len(items), 'rota week')}.")

    register_check(
        app, ctx, system="inpatient", kind="rota week", record_set="ip_rota_weeks", id_field="week",
        id_example="2026-12-14", path="rota-weeks", key_of=week_key,
        not_held=not_held,
        rules_set="ip_rota_rules", rules_path="rota-rules", rules_op="get_rota_rules",
        rules_title="Get the rota rules RS-1 to RS-4",
        rules_text="Read the rules a rota week is reviewed against, RS-1 to RS-4, each with its id, title and words. It "
                   "judges no rota: the review read does that.",
        read_path="gap-review", read_op="get_rota_gap_review",
        read_title="Get one rota week with every ward and grade measured",
        read_text="Read one rota week whole, in one call. The week is named by any of its days (YYYY-MM-DD or 14 Dec 2026) "
                  "and read from its first day. First the week as received. Then, under added_by_the_organisation: the day "
                  "of the check; the week written out; a heading sentence; and rows, one for each ward and grade, each with "
                  "the ward and grade (item), a standing (filled, unfilled, cannot tell), a sentence that gives the "
                  "establishment and each shift left short, a source and the facts; and standing_by_item. Bank and agency "
                  "staff count at their own grade; a healthcare assistant never counts toward a registered nurse's shift; "
                  "a ward whose rota is not published cannot be checked. The read books no one. A week with no rota answers "
                  "404 with the week written out.",
        measure=measure, drafts_path="gap-reviews", drafts_field="rota_drafts", drafts_label="rota_gap_reviews",
        draft_word="rota gap review",
        list_drafts_op="list_rota_gap_reviews", list_drafts_title="List the gap reviews saved on a rota week",
        list_drafts_text="Read every rota gap review saved on one rota week, oldest first, each with its version, who wrote "
                         "it and when, its rows (item, what the records show, source, mark), its proposal and its summary. "
                         "With none saved the list is empty and a sentence says so. A week with no rota answers 404.",
        save_op="save_rota_gap_review", save_title="Save a rota gap review for the staffing manager (draft)",
        save_text="Save the gap review of one rota week: one row for each ward and grade, each with what the records show, "
                  "the source and a mark (filled, unfilled, cannot tell), then the proposal (for the staffing manager, every "
                  "shift filled; for the staffing manager, unfilled shifts to cover; for the staffing manager, a rota to "
                  "settle first) and an optional summary. This is a draft: stored with who wrote it, a time and a version "
                  "number, with earlier versions kept. It changes nothing else: no one is booked or asked for a shift. "
                  "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row "
                  "is sent. A week with no rota answers 404 and nothing is saved.",
        body_model=Review, unchanged="The rota itself is unchanged.")

    @reg(app, "post", "/rota-weeks/{week}/cover", "cover_unfilled_shift", "Cover an unfilled shift (change)",
         "Record that the staffing manager (covered_by, a staff id) covers an unfilled shift of one rota week with bank or agency "
         "staff. The week is named by any of its days; the shift by its ward, its date, early, late or night, and the grade left "
         "short. The number is added to the staff of that grade on the shift and to its bank or agency staff, who count at their "
         "own grade (RS-2), and each cover is kept on the shift with who made it and when. A shift two or more short may be "
         "covered in parts, up to the number short. The establishment and the saved reviews stay as they are. Refused with 404 "
         "for a week, a ward or a member of staff that is not held. Refused with 409 when the person is not the staffing manager "
         "(AU-1, AU-17); the date is not in the week; the ward's rota for the week is not published (RS-4); the day is before the "
         "organisation's day; the shift is filled at that grade (RS-2), or is short at the other grade only (RS-3); or the "
         "number is more than the number short (AU-17). Refused with 422 when a field is missing or blank, the date is not one of "
         "the calendar, the shift, the grade or the source is not one of the words, or the number is not a whole number from 1. A "
         "refusal says that nothing was changed.")
    def cover_unfilled_shift(body: ShiftCover, week: str = Path(..., description=(
            "The rota week, by any of its days, for example 2026-12-14."))):
        with st.lock:
            key = week_key(week)
            w = d().get("ip_rota_weeks", {}).get(key) if key else None
            if w is None:
                shown = key or week.strip().upper()
                raise not_found("rota week", shown, f"{not_held(shown)} {CHANGED}")
            person = holder(d(), body.covered_by, "AU-17")
            ward_id = body.ward_id.strip().upper()
            if ward_id not in WARD_IDS:
                raise not_found("ward", ward_id, f"The rota holds the wards {join(WARD_IDS)}. {CHANGED}")
            ward = f"{ward_id} {name_of(d(), ward_id)}"
            if not w["week_starts"] <= body.date <= w["week_ends"]:
                raise refused(f"{long_date(body.date)} is not in the week of {long_date(w['week_starts'])} to "
                              f"{long_date(w['week_ends'])}.")
            now = row(w, ward_id, body.grade)
            if not now["facts"]["published"]:
                raise refused(f"{now['sentence']} A shift is covered on a published rota (AU-17).")
            on = st.settings.health_today.isoformat()
            if body.date < on:
                raise refused(f"{long_date(body.date)} is before the organisation's day, {long_date(on)}. A shift of a day past is "
                              "not covered.")

            def short_of(r: dict) -> int:
                return next((g["short"] for g in r["facts"]["gaps"] if (g["date"], g["shift"]) == (body.date, body.shift)), 0)

            when, short = f"The {body.shift} of {long_date(body.date)} on {ward}", short_of(now)
            if not short:
                other = next(g for g in GRADES if g != body.grade)
                if short_of(row(w, ward_id, other)):
                    raise refused(f"{when} is short of a {other}, not of a {body.grade}. A member of staff counts only toward "
                                  f"their own grade (RS-3, AU-17). {row(w, ward_id, other)['sentence']}")
                raise refused(f"{when} is filled at the grade {body.grade}, so there is nothing to cover (RS-2). "
                              f"{now['sentence']}")
            if body.number > short:
                raise refused(f"{when} is {short} short at the grade {body.grade}, and the number sent is more than that. A shift "
                              f"is covered up to the number short (AU-17). {now['sentence']}")
            s = next(x for x in w["shifts_not_as_establishment"] if (x["ward_id"], x["date"], x["shift"], x["grade"]) ==
                     (ward_id, body.date, body.shift, body.grade))
            s["own_grade_on_it"] += body.number
            s["bank_or_agency"] += body.number
            s.setdefault("covers", []).append(signed(st, person, body.note, number=body.number, source=body.source))
            st.save()
            now = row(w, ward_id, body.grade)
            left = short_of(now)
            return {"applied": True, "kind": "change", "week": w["id"], "shift": s, "row": now,
                    "message": (f"{when} is covered with {plural(body.number, body.source + ' ' + body.grade)} by {person['id']} "
                                f"{person['name']}. " + (f"It is still {left} short." if left else "The shift is filled."))}
