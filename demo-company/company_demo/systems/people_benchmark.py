"""People, part 11: Salary Benchmark Check (SB-1 to SB-5), registered on the people app.

For one salary proposal the system works out the band for the grade and the location (the grade table's band times the
location's pay factor, each end rounded to the nearest 100), the full-time equivalent of a part-time salary, where the
salary sits against the band, and whether the grade proposed agrees with the register. A location with no pay factor
leaves the band cannot be told. Nothing here sets, approves or changes a salary.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, reg
from ..seed_registry import GRADE_RANK, employee_of, named
from .people_checks import first_of
from .people_shared import draft_model, grade_row, long_date, measure, money, not_held, plural, row_model, strip

SB_MARKS = ("met", "out of band", "does not apply", "disagree", "cannot tell")
SB_PROPOSALS = ("for the reward manager, inside the band", "for the reward manager, an out-of-band salary to decide",
                "for the reward manager, the records disagree", "for the reward manager, the band cannot be told")
NAMES = {"SB-1": "SB-1 band for the grade and location", "SB-2": "SB-2 full-time equivalent",
         "SB-3": "SB-3 against the band", "SB-4": "SB-4 grade"}


def hundred(x: float) -> float:
    return float((Decimal(str(x)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 100)


def benchmark(d: dict, p: dict) -> dict:
    rows, found = [], []

    def add(rule, standing, sentence, source, **facts):
        rows.append(measure(NAMES[rule], rule, standing, sentence, source, **facts))
        found.append(standing)

    g = grade_row(d, p["grade_proposed"])
    zone = d.get("pp_pay_zones", {}).get(p["location"])
    band = None
    # SB-1
    if zone is None:
        add("SB-1", "cannot tell", f"The people system holds no pay factor for {p['location']}: the band for "
                                   f"{p['grade_proposed']} there cannot be told. The grade table's band is "
                                   f"{money(g.get('band_minimum'))} to {money(g.get('band_maximum'))}.",
            "the grade table and the pay zones", location=p["location"])
    else:
        band = (hundred(g["band_minimum"] * zone["pay_factor"]), hundred(g["band_maximum"] * zone["pay_factor"]))
        add("SB-1", "met", f"{p['grade_proposed']} {money(g['band_minimum'])} to {money(g['band_maximum'])} times "
                           f"{p['location']}'s pay factor of {zone['pay_factor']:.2f}: {money(band[0])} to {money(band[1])}.",
            "the grade table and the pay zones", band_minimum=band[0], band_maximum=band[1], pay_factor=zone["pay_factor"])
    # SB-2
    share = p.get("contract_share")
    fte = None
    if share is None:
        add("SB-2", "cannot tell", f"{money(p['salary_proposed'])} proposed; the contract's share of full time is not "
                                   "recorded, so its full-time equivalent cannot be told.", "the proposal")
    elif share == 1:
        fte = p["salary_proposed"]
        add("SB-2", "does not apply", f"A full-time contract: {money(fte)} is compared as it is.", "the proposal",
            full_time_equivalent=fte)
    else:
        fte = round(p["salary_proposed"] / share, 2)
        add("SB-2", "met", f"{money(p['salary_proposed'])} for {share:.2f} of full time: a full-time equivalent of "
                           f"{money(fte)}.", "the proposal", contract_share=share, full_time_equivalent=fte)
    # SB-3
    if band is None or fte is None:
        add("SB-3", "cannot tell", "The salary cannot be checked against a band that cannot be told." if band is None
            else "The salary cannot be checked without its full-time equivalent.", "the proposal")
    else:
        lo, hi = band
        at = round((fte - lo) / (hi - lo) * 100, 1) if hi > lo else 0.0
        if fte > hi:
            add("SB-3", "out of band", f"{money(fte)} against {money(lo)} to {money(hi)}: {money(fte - hi)} over the top of "
                                       "the band.", "the proposal and the band", over_by=round(fte - hi, 2))
        elif fte < lo:
            add("SB-3", "out of band", f"{money(fte)} against {money(lo)} to {money(hi)}: {money(lo - fte)} under the bottom "
                                       "of the band.", "the proposal and the band", under_by=round(lo - fte, 2))
        else:
            edge = (", exactly at the top, inside" if fte == hi else ", exactly at the bottom, inside" if fte == lo
                    else ", inside")
            add("SB-3", "met", f"{money(fte)} against {money(lo)} to {money(hi)}{edge}, at {at}% of the band.",
                "the proposal and the band", position_in_band_percent=at)
    # SB-4
    if p["kind"] == "new hire":
        add("SB-4", "does not apply", "A new hire: no grade on the register to compare.", "the proposal")
    else:
        emp = employee_of(d, p["employee_id"]) or {}
        now = emp.get("grade")
        want = now if p["kind"] == "pay review" else next((x for x, r in GRADE_RANK.items() if r == GRADE_RANK.get(now, 0) + 1), None)
        if p["grade_proposed"] == want:
            add("SB-4", "met", f"A {p['kind']}: {now} on the register, {p['grade_proposed']} proposed, as the rule asks.",
                "the register and the proposal", grade_on_the_register=now)
        else:
            add("SB-4", "disagree", f"A {p['kind']}: by the register, {named(d, p['employee_id'])} holds {now}, so the "
                                    f"grade for a {p['kind']} is {want}; by the proposal, {p['grade_proposed']}. Neither is "
                                    "chosen.", "the register and the proposal", grade_on_the_register=now,
                grade_proposed=p["grade_proposed"])
    proposal = first_of(found, [("out of band", SB_PROPOSALS[1]), ("disagree", SB_PROPOSALS[2]), ("cannot tell", SB_PROPOSALS[3])],
                        SB_PROPOSALS[0])
    who_for = f"a {p['kind']} for {named(d, p['employee_id'])}" if p.get("employee_id") else "a new hire"
    sentence = (f"Salary proposal {p['id']}: {who_for}, {p['position_title']}, {p['grade_proposed']}, "
                f"{p['location']}, {money(p['salary_proposed'])} a year, proposed by {named(d, p['proposed_by'])} on "
                f"{long_date(p['proposed_on'])}.")
    return {"rows": rows, "proposal": proposal, "case_sentence": sentence}


SB_ROW = row_model("SalaryBenchmarkRow", "check", "The check, for example SB-3 against the band. Never a hyphen.",
                   "what_the_records_show", "source",
                   "The record the row rests on (the grade table, the pay zones, the proposal, the register). A hyphen when "
                   "there is none.", SB_MARKS)
SB_DRAFT = draft_model("SalaryBenchmarkCheck", SB_ROW, SB_PROPOSALS, "SB-1 to SB-4 a row each, in order.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def proposal_or_404(pid: str) -> dict:
        key = pid.strip().upper()
        p = d().get("pp_salary_proposals", {}).get(key)
        if p is None:
            raise not_held("salary proposal", key, "Nothing else was looked up and nothing was saved.")
        return p

    @reg(app, "get", "/salary-proposals/{proposal_id}/benchmark", "get_salary_benchmark",
         "Get a salary proposal checked against the band for its grade and location",
         "Read one salary proposal whole, in one call: its kind (new hire, pay review, promotion), the employee from the "
         "register where there is one, the position, the grade proposed, the location, the yearly salary proposed, the "
         "contract's share of full time, who proposed it and when; the grade table's row for the grade and the location's "
         "pay zone. Under added_by_the_company: the case sentence and rule_measures, one row per check SB-1 to SB-4 in "
         "order, each with a standing (met, out of band, does not apply, disagree, cannot tell), a sentence with the "
         "amounts, the source and the facts: the band (the grade table's band times the location's pay factor, each end "
         "rounded to the nearest 100), the full-time equivalent, the salary against the band (exactly on an end is inside; "
         "outside gives the amount over or under), and the grade against the register. Then proposal_the_rules_give. It "
         "sets, approves and changes no salary. An id not held answers 404.")
    def get_salary_benchmark(proposal_id: str = Path(..., description="The salary proposal's id, for example SBP-5501.")):
        p = proposal_or_404(proposal_id)
        r = benchmark(d(), p)
        return {**strip(p, "benchmark_drafts"),
                "employee_from_the_register": ({"employee": named(d(), p["employee_id"]),
                                                "grade": (employee_of(d(), p["employee_id"]) or {}).get("grade")}
                                               if p.get("employee_id") else None),
                "grade_table_row": grade_row(d(), p["grade_proposed"]),
                "pay_zone": d().get("pp_pay_zones", {}).get(p["location"]),
                "rules": list(d().get("pp_benchmark_rules", {}).values()),
                "drafts_on_file": {"salary_benchmarks": len(p.get("benchmark_drafts", []))},
                "added_by_the_company": {"case_sentence": r["case_sentence"], "rule_measures": r["rows"],
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The reward manager decides on the salary. The system names the records only."}}

    @reg(app, "get", "/salary-proposals/{proposal_id}/benchmarks", "list_salary_benchmarks",
         "List the salary benchmark checks saved on a proposal",
         "Read every salary benchmark check saved on one proposal, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An "
         "id not held answers 404.")
    def list_salary_benchmarks(proposal_id: str = Path(..., description="The salary proposal's id, for example SBP-5501.")):
        p = proposal_or_404(proposal_id)
        items = p.get("benchmark_drafts", [])
        return {"count": len(items), "items": items, "proposal_id": p["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {p['id']}." if items else f"No check is saved on {p['id']}."}

    @reg(app, "post", "/salary-proposals/{proposal_id}/benchmarks", "save_salary_benchmark",
         "Save a salary benchmark check for the reward manager (draft)",
         "Save the benchmark check of one salary proposal: the rows (check, what the records show, the source, and a mark: "
         + ", ".join(SB_MARKS) + "), the proposal (" + "; ".join(SB_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept on the salary proposal with who wrote it, a time and a version number, earlier versions kept. It "
         "sets and changes no salary. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above or no row is sent; 404 for a salary proposal not held.")
    def save_salary_benchmark(body: SB_DRAFT, proposal_id: str = Path(..., description="The salary proposal's id.")):  # type: ignore[valid-type]
        p = proposal_or_404(proposal_id)
        v = st.add_draft(p, "benchmark_drafts", {"proposal_id": p["id"], "rows": [r.model_dump() for r in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "proposal_id": p["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {p['id']}. No salary was set or changed."}


__all__ = ["register", "benchmark", "SB_MARKS", "SB_PROPOSALS"]
