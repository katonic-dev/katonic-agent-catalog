"""Reserving: development triangles by accident year, checks on them, the chain ladder, and the reserve carried."""

from __future__ import annotations

from ..company import C

from typing import Literal

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg

KEY = "reserving"
TITLE = "Reserving data"
LINE = ("Claim development triangles by accident year for motor and home, checks on the data, the chain ladder worked out "
        "by the system, the reserve carried, and the case reserves of the open claims.")

TRIANGLE = Path(..., description="Triangle id, for example TRI-6601.")
OUT_OF_LINE = 0.25   # a development factor this far from the average of the other years is named


class Selection(ForgivingModel):
    line: Literal["motor", "home"] = Field(..., description="The line the selection is for.")
    method: str = Field(..., min_length=1, description="The method selected, for example chain ladder on incurred, all years.")
    selected_ibnr: float = Field(..., description=f"The reserve for claims not yet reported that is proposed, in {C.currency}.")
    reasons: str = Field(..., min_length=1, description="Why, with the triangle ids, the cells set aside and the figures of get_chain_ladder used.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


def factors(tri: dict, years_used: int | None) -> list:
    rows, out = list(tri["rows"].items()), []
    for j in range(len(tri["ages_in_months"]) - 1):
        have = [(y, c) for y, c in rows if len(c) > j + 1]
        used = have[-years_used:] if years_used else have
        each = [{"accident_year": y, "factor": round(c[j + 1] / c[j], 4)} for y, c in have]
        top, bottom = sum(c[j + 1] for _, c in used), sum(c[j] for _, c in used)
        out.append({"from_months": tri["ages_in_months"][j], "to_months": tri["ages_in_months"][j + 1], "by_year": each,
                    "years_averaged": [y for y, _ in used], "selected": round(top / bottom, 4)})
    return out


def chain_ladder(tri: dict, years_used: int | None) -> dict:
    links = factors(tri, years_used)
    to_ultimate, running = [], 1.0
    for link in reversed(links):
        running *= link["selected"]
        to_ultimate.insert(0, round(running, 4))
    to_ultimate.append(1.0)
    rows = []
    for year, cells in tri["rows"].items():
        k = len(cells) - 1
        ultimate = round(cells[-1] * to_ultimate[k], 2)
        rows.append({"accident_year": year, "age_months": tri["ages_in_months"][k], "latest": cells[-1],
                     "factor_to_ultimate": to_ultimate[k], "ultimate": ultimate, "still_to_come": round(ultimate - cells[-1], 2)})
    return {"development_factors": links, "factors_to_ultimate": to_ultimate, "by_accident_year": rows,
            "latest_total": round(sum(r["latest"] for r in rows), 2), "ultimate_total": round(sum(r["ultimate"] for r in rows), 2),
            "still_to_come_total": round(sum(r["still_to_come"] for r in rows), 2)}


def checks(data: dict, tri: dict) -> list:
    found = []
    for year, cells in tri["rows"].items():
        for k in range(1, len(cells)):
            if cells[k] < cells[k - 1]:
                found.append({"kind": "cumulative_amount_falls", "accident_year": year, "age_months": tri["ages_in_months"][k],
                              "value": cells[k], "compared_with": cells[k - 1],
                              "sentence": f"Accident year {year} falls from {C.n(cells[k - 1], 0)} at {tri['ages_in_months'][k - 1]} months to {C.n(cells[k], 0)} at {tri['ages_in_months'][k]} months. A cumulative amount falls only on a recovery or a data error."})
    other = next(t for t in data["rv_triangles"].values() if t["line"] == tri["line"] and t["measure"] != tri["measure"])
    paid, incurred = (tri, other) if tri["measure"] == "paid" else (other, tri)
    for year, cells in paid["rows"].items():
        for k, value in enumerate(cells):
            if value > incurred["rows"][year][k]:
                found.append({"kind": "paid_above_incurred", "accident_year": year, "age_months": tri["ages_in_months"][k],
                              "value": tri["rows"][year][k], "compared_with": other["rows"][year][k],
                              "sentence": f"Accident year {year} at {tri['ages_in_months'][k]} months: paid {C.n(value, 0)} is above incurred {C.n(incurred['rows'][year][k], 0)} ({paid['triangle_id']} and {incurred['triangle_id']}). Incurred is paid plus case reserves, so it cannot be lower."})
    for link in factors(tri, None):
        for one in link["by_year"]:
            rest = [o["factor"] for o in link["by_year"] if o is not one]
            if len(rest) >= 2 and abs(one["factor"] / (sum(rest) / len(rest)) - 1) > OUT_OF_LINE:
                found.append({"kind": "factor_out_of_line", "accident_year": one["accident_year"], "age_months": link["to_months"],
                              "value": one["factor"], "compared_with": round(sum(rest) / len(rest), 4),
                              "sentence": f"Accident year {one['accident_year']} develops by {one['factor']} from {link['from_months']} to {link['to_months']} months; the other years average {sum(rest) / len(rest):.4f}."})
    return found


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. The reserving data of {C.name} for motor and home: cumulative "
                                  "paid and incurred claims by accident year and age, for the whole book. The system checks the "
                                  "data, works out development factors and the chain ladder, and sets the result beside the "
                                  "reserve carried. It selects nothing: a selection is a draft for the reserving actuary.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today.isoformat()

    def triangle(triangle_id: str) -> dict:
        t = d()["rv_triangles"].get(triangle_id)
        if not t:
            raise not_found("triangle", triangle_id, "Use list_triangles to find ids.")
        return t

    def years_of(average: str) -> int | None:
        return 3 if average == "latest_3" else None

    AVERAGE = Query("all", description="Which accident years the selected factor is averaged over, weighted by amount: all, or latest_3.", pattern="^(all|latest_3)$")

    @reg(app, "get", "/triangles", "list_triangles", "List the development triangles",
         "List the triangles: the id, the line (motor or home), the measure (paid or incurred), the date valued, the accident "
         f"years and the ages in months. Incurred is paid plus case reserves. Amounts are cumulative and in {C.currency}.")
    def list_triangles():
        return listing([{k: v for k, v in t.items() if k != "rows"} | {"accident_years": list(t["rows"])} for t in d()["rv_triangles"].values()])

    @reg(app, "get", "/triangles/{triangle_id}", "get_triangle", "Get one development triangle",
         "Read one triangle: for each accident year, the cumulative amount at each age in months, oldest age first. A later "
         "accident year has fewer ages. Read check_triangle before any figure from it is used.")
    def get_triangle(triangle_id: str = TRIANGLE):
        return triangle(triangle_id)

    @reg(app, "get", "/triangles/{triangle_id}/checks", "check_triangle", "Check the data of a triangle",
         "Check one triangle and list each finding with its kind: cumulative_amount_falls, paid_above_incurred (set beside the "
         "other triangle of the same line) or factor_out_of_line (a development factor more than a quarter away from the average "
         "of the other years). Each finding names the accident year, the age, the value and a sentence. A finding is a question "
         "for the reserving actuary, not a correction: the system changes no cell.")
    def check_triangle(triangle_id: str = TRIANGLE):
        found = checks(d(), triangle(triangle_id))
        return {"triangle_id": triangle_id, "count": len(found), "findings": found, "saved": False}

    @reg(app, "get", "/triangles/{triangle_id}/chain-ladder", "get_chain_ladder", "Work out the chain ladder on a triangle",
         "Work out the chain ladder on one triangle: for each step between ages, the factor of every accident year and the "
         "selected factor, averaged by amount over all years or over the latest three; the factors to ultimate; and for each "
         "accident year the latest amount, the ultimate and the amount still to come, with totals. On a paid triangle the amount "
         "still to come is all unpaid claims; on an incurred triangle it is the claims not yet reported. Use these figures and "
         "work out nothing yourself. It uses the cells as they are, including any that check_triangle names.")
    def get_chain_ladder(triangle_id: str = TRIANGLE, average: str = AVERAGE):
        t = triangle(triangle_id)
        return {"triangle_id": triangle_id, "line": t["line"], "measure": t["measure"], "average": average, **chain_ladder(t, years_of(average)), "saved": False}

    @reg(app, "get", "/position", "get_reserve_position", "Set the reserve carried beside the chain ladder",
         "For each line, read the reserve for claims not yet reported that the insurer carries, and beside it the amount the "
         "chain ladder on the incurred triangle gives, with the difference and whether the carried reserve is lower. The data "
         "findings on the line's triangles are counted, since they move the result. It selects and changes nothing.")
    def get_reserve_position(average: str = AVERAGE):
        position, rows = d()["rv_position"]["RSV-6600"], []
        for line, carried in position["carried_ibnr"].items():
            inc = next(t for t in d()["rv_triangles"].values() if t["line"] == line and t["measure"] == "incurred")
            indicated = chain_ladder(inc, years_of(average))["still_to_come_total"]
            findings = sum(len(checks(d(), t)) for t in d()["rv_triangles"].values() if t["line"] == line)
            rows.append({"line": line, "triangle_id": inc["triangle_id"], "carried_ibnr": carried, "indicated_by_the_chain_ladder": indicated,
                         "carried_less_indicated": round(carried - indicated, 2), "carried_is_lower": carried < indicated,
                         "data_findings_on_the_line": findings})
        return {"position_id": "RSV-6600", "average": average, "items": rows, "as_at": today(), "saved": False}

    @reg(app, "get", "/open-claims", "get_case_reserves_of_open_claims", "Add up the case reserves of the claims system",
         "Add up, by line, the claims the claims system holds as they stand now: how many, the amount paid (a voided or stopped "
         "payment counts as nothing), the case reserves outstanding and the two together. These are the claims on a handler's "
         "desk today, a small part of the book, and they are not the latest cells of the triangles.")
    def get_case_reserves_of_open_claims():
        rows = {}
        for m in d()["claim_money"].values():
            claim = d()["claims"].get(m["claim_id"], {})
            product = d()["policies"].get(claim.get("policy_id"), {}).get("product")
            row = rows.setdefault({"private_motor": "motor", "home": "home"}.get(product, "other"), {"claims": 0, "paid": 0.0, "case_reserves": 0.0})
            row["claims"] += 1
            row["paid"] += sum(p["amount"] for p in m["payments"].values() if p["status"] not in ("voided", "stopped"))
            row["case_reserves"] += sum(m["reserves"].values())
        items = [{"line": line, "claims": r["claims"], "paid": round(r["paid"], 2), "case_reserves": round(r["case_reserves"], 2),
                  "incurred": round(r["paid"] + r["case_reserves"], 2)} for line, r in sorted(rows.items())]
        return {"count": len(items), "items": items, "as_at": today()}

    @reg(app, "get", "/position/selections", "list_reserve_selection_drafts", "List the reserve selections saved",
         "Read every reserve selection saved, each with its version number, who wrote it and when. A selection is somebody's "
         "draft and does not change the reserve carried.")
    def list_reserve_selection_drafts():
        return listing(d()["rv_position"]["RSV-6600"]["selection_drafts"])

    @reg(app, "post", "/position/selections", "save_reserve_selection", "Save a proposed reserve selection (draft)",
         "Save a proposed selection for one line: the method, the reserve proposed and the reasons. This is a draft for the "
         "reserving actuary: stored with who wrote it, a time and a version number, earlier versions kept. It does not change "
         "the reserve carried or any cell of a triangle.")
    def save_reserve_selection(body: Selection):
        with st.lock:
            v = st.add_draft(d()["rv_position"]["RSV-6600"], "selection_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    return app
