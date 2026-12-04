"""Records, the data return part: the validation rules DVR-1 to DVR-5 of the statutory student data return and the
return checks. One read validates every record of a check against every rule, with the field and the rule for each
failure. Nothing here submits the return or edits a record: the data returns officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_data_returns import (DOMICILES, FEE_STATUSES, FIELDS, HIGHEST_CREDITS, MODES, MOST_CREDITS,
                                 QUALIFICATIONS)
from ..seed_records import programme_of, school_of, student_of
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("passes", "fails", "warning")
PROPOSALS = ("for the data returns officer, records that fail",
             "for the data returns officer, warnings that need a reason",
             "for the data returns officer, every record passes")
DRAFTS = {"check_drafts": "data_return_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def drt_or_404(ident: str) -> dict:
        r = d().get("rc_return_checks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("return check", ident.strip().upper(),
                            "The records system holds no return check with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def findings(r: dict) -> tuple[list, list]:
        fails, warns = [], []
        missing = [f for f in FIELDS if r.get(f) in (None, "")]
        for f in missing:
            fails.append(f"{f} has no value (DVR-1)")
        codes = (("domicile", list(DOMICILES)), ("mode", list(MODES)), ("fee_status", list(FEE_STATUSES)),
                 ("entry_qualification", list(QUALIFICATIONS)))
        for f, allowed in codes:
            if f not in missing and r[f] not in allowed:
                fails.append(f"{f} {r[f]} is not a valid code (DVR-2)")
        prog = programme_of(d(), r.get("programme_id"))
        if "programme_id" not in missing and prog is None:
            fails.append(f"programme_id {r['programme_id']} is not a programme the records system holds (DVR-3)")
        elif prog and "year_of_study" not in missing and not 1 <= r["year_of_study"] <= prog["years"]:
            fails.append(f"year_of_study {r['year_of_study']} is beyond the {prog['years']} years of {prog['id']} "
                         "(DVR-3)")
        if "credits" not in missing and r.get("mode") in MODES:
            most = MOST_CREDITS[r["mode"]]
            if r["mode"] == "FT" and most < r["credits"] <= HIGHEST_CREDITS:
                warns.append(f"credits {r['credits']} is above the full-time load of {most}, so it needs a reason "
                             "(DVR-4)")
            elif r["credits"] > most:
                fails.append(f"credits {r['credits']} is above the {'full-time' if r['mode'] == 'FT' else 'part-time'} "
                             f"limit of {HIGHEST_CREDITS if r['mode'] == 'FT' else most} (DVR-4)")
        pair = {"D01": "home", "D02": "international"}
        if r.get("domicile") in pair and r.get("fee_status") in FEE_STATUSES and pair[r["domicile"]] != r["fee_status"]:
            fails.append(f"fee_status {r['fee_status']} does not agree with domicile {r['domicile']} "
                         f"({DOMICILES[r['domicile']]}), which has the {pair[r['domicile']]} fee status (DVR-5)")
        return fails, warns

    def row(r: dict) -> dict:
        stu = student_of(d(), r["student_id"]) or {}
        fails, warns = findings(r)
        head = f"{r['student_id']} {stu.get('name')}, {r.get('programme_id')} year {r.get('year_of_study')}"
        if fails:
            more = f"; and a warning: {'; '.join(warns)}" if warns else ""
            return measure(r["student_id"], stu.get("name", ""), "fails",
                           f"{head}: {plural(len(fails), 'failure')}: {'; '.join(fails)}{more}.", r["student_id"])
        if warns:
            return measure(r["student_id"], stu.get("name", ""), "warning", f"{head}: {'; '.join(warns)}.",
                           r["student_id"])
        exact = (f" The full-time load of exactly {MOST_CREDITS['FT']} credits passes."
                 if r["mode"] == "FT" and r["credits"] == MOST_CREDITS["FT"] else "")
        return measure(r["student_id"], stu.get("name", ""), "passes",
                       f"{head}: every field passes DVR-1 to DVR-5.{exact}", r["student_id"])

    def whole(c: dict) -> dict:
        school = school_of(d(), c["school_id"]) or {}
        measures = [row(r) for r in c["records"]]
        facts = [("return", c["return"]), ("school", f"{c['school_id']} {school.get('name')}"),
                 ("records", str(len(c["records"]))), ("status:", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            code_lists={"domicile": DOMICILES, "mode": list(MODES), "fee_status": list(FEE_STATUSES),
                        "entry_qualification": list(QUALIFICATIONS)},
            decision_note="The system submits nothing and edits no record: the data returns officer decides.")}

    @reg(app, "get", "/data-returns/rules", "get_data_return_rules", "Get the data return validation rules",
         "Read the validation rules DVR-1 to DVR-5 of the student data return, each with its id, title and words. It "
         "judges no record.")
    def get_data_return_rules():
        return listing(list(d().get("rc_return_rules", {}).values()),
                       sentence="The data return validation rules are DVR-1 to DVR-5.")

    drt_p = Path(..., description="The return check's id, for example DRT-7601.")

    @reg(app, "get", "/data-returns/{check_id}/review", "get_data_return_review",
         "Get one return check with every record validated",
         "Read one return check whole, in one call. First the check as held: the return, the school and the records as "
         "extracted, each with its student, programme, year of study, mode, fee status, domicile, entry qualification "
         "and credits. Then, under added_by_the_university: the day of the review; the facts the reply opens with "
         "(return, school, records, status); the code lists; and measures, one for each record in the check's order, "
         "each with the student as its title, a standing in the words of the marks (passes, fails, warning), a sentence "
         "that names every field that fails or warns and the rule, and a source. A full-time load of exactly 120 credits "
         "passes. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_data_return_review(check_id: str = drt_p):
        return whole(drt_or_404(check_id))

    draft_operations(app, st, path="/data-returns/{check_id}/checks", id_name="check_id", id_example="DRT-7601",
                     record_or_404=drt_or_404, field="check_drafts", label="data_return_checks",
                     what="student data return check", list_op="list_data_return_checks",
                     save_op="save_data_return_check", for_whom="data returns officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a record of the return", model_name="DataReturnCheck",
                     unchanged="The return is not submitted and no record is edited.")
