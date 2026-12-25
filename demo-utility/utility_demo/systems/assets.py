"""Assets and work: the asset register (poles; transformers, switchgear, mains and governors are read from the network
model), the crews with their skills, the materials with the stock at each depot, and the work orders."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import is_working_day, long_date, long_time
from . import assets_condition
from . import assets_vegetation
from . import assets_permits
from . import assets_capital
from . import decisions
from .decisions import NOTE, ChangeRequest, draft_version

KEY = "assets"
TITLE = "Assets and work"
LINE = ("The asset register of poles, the crews with their skills, the materials with the stock at each depot, and the work "
        "orders, with the asset, the crew, the materials and the switching plan each needs worked out.")

DRAFT_SETS = ("summary_drafts",)
DAYS_AHEAD = 365  # the last day a work order can be scheduled for, counted from the utility date
SUMMARY_MARK = Literal["ready", "not met", "not stated", "worth a look", "disagree"]
SUMMARY_PROPOSAL = Literal["for the planner, ready to schedule", "for the planner, a point to settle first", "back to the requester"]


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class SummaryRow(ForgivingModel):
    number: int | None = Field(None, description="The row's number in the table, from 1. May be left empty.")
    finding: str = Field(..., min_length=1, description="What the row is about, in a few words, for example: crew skills, "
                                                        "materials, switching plan, the asset, earlier work orders.")
    what_the_record_shows: str = Field(..., min_length=1, description=(
        "What the work order or the system's measure shows, in one line, with the figures as the system gave them. Where nothing "
        "was found, say so in plain words, for example: the work order names no switching plan."))
    source: str = Field("-", description="The id of the record the fact comes from: the work order, the crew, the material, the "
                                         "asset, the switching plan or the outage. A hyphen when there is no source to name.")
    mark: SUMMARY_MARK = Field(..., description=(
        "ready when the point is in place. not met when it is not, for example a skill the crew lacks or a material short. not "
        "stated when the work order does not give what is needed. worth a look when a record deserves the planner's reading, for "
        "example earlier work on the same asset. disagree when the work order and another record say different things."))


class WorkOrderSummary(ForgivingModel):
    rows: list[SummaryRow] = Field(..., min_length=1, description="One row for each finding, in the order of the table.")
    proposal: SUMMARY_PROPOSAL = Field(..., description=(
        "for the planner, ready to schedule: every row is ready. for the planner, a point to settle first: a row is not met, not "
        "stated or worth a look. back to the requester: the work order names something the records do not hold, so it cannot be "
        "planned as written. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the planner. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, SUMMARY_PROPOSAL.__args__)


class WorkOrderSchedule(ChangeRequest):
    crew_id: str = Field(..., description="The crew that does the work, for example CRW-29: the crew the work order names, or another. "
                                          "Its materials come from its own depot.")
    planned_on: str = Field(..., description="The day of the work, YYYY-MM-DD: a working day, from the utility date to 365 days after it.")
    scheduled_by: str = decisions.staff_field("the work planner who schedules the work", "assets")
    draft_version: int | None = draft_version("summary of the work order")
    note: str | None = NOTE


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The assets and work system of the simulated utility. It holds the poles of the asset register with their condition, the "
        "crews with their depot and skills, the materials with the stock at each of the three depots, and the work orders. "
        "Transformers, switchgear, water mains and gas governors are not copied here: they are read from the network model, and "
        "a meter from the meter system. For a work order it works out, so that nobody has to count: the asset and where it is "
        "held, the earlier work orders on the same asset, the skills the work needs that the crew lacks, each material's "
        "shortfall at the crew's depot, whether the work needs the network made dead and names no switching plan, and the "
        "outage the work came from. A summary is saved as a draft. A work order is scheduled with a crew, and a contractor's "
        "permit is issued or refused, as changes in the name of a member of staff. Nothing here moves stock between depots or "
        "changes the network model."))
    st = ctx.store

    def d() -> dict:
        return st.data

    wo_p = Path(..., description="The work order's id, for example WO-9001.")
    crew_p = Path(..., description="The crew's id, for example CRW-21.")
    asset_p = Path(..., description="The asset's id: a pole (PL-3307), a network device (TX-641, FUS-1312), a water main "
                                    "(WM-804), a gas governor (GOV-902) or a meter (MTR-5116).")

    def wo_or_404(wid: str) -> dict:
        w = d().get("am_work_orders", {}).get(wid.strip().upper())
        if w is None:
            raise not_found("work order", wid, "The assets system holds no work order with that id. Nothing else was looked up "
                                               "and nothing was saved.")
        return w

    def received(w: dict) -> dict:
        return {**{k: v for k, v in w.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"work_order_summaries": len(w.get("summary_drafts", []))}}

    # ------------------------------------------------------------ where an asset is held
    def find_asset(ident: str) -> dict | None:
        ident = ident.strip().upper()
        pole = d().get("am_assets", {}).get(ident)
        if pole:
            return {"id": ident, "kind": pole["kind"], "held_in": "the asset register", "record": pole}
        dev = d().get("nw_devices", {}).get(ident)
        if dev:
            return {"id": ident, "kind": dev["kind"], "held_in": "the network model", "record": dev}
        main = d().get("nw_water_mains", {}).get(ident)
        if main:
            return {"id": ident, "kind": "water main", "held_in": "the network model", "record": main}
        gov = d().get("nw_gas_governors", {}).get(ident)
        if gov:
            return {"id": ident, "kind": "gas governor", "held_in": "the network model", "record": gov}
        meter = d().get("md_meters", {}).get(ident)
        if meter:
            return {"id": ident, "kind": "meter", "held_in": "the meter system", "record": meter}
        return None

    def work_orders_on(ident: str, before: str | None = None, but: str | None = None) -> list[dict]:
        out = []
        for w in d().get("am_work_orders", {}).values():
            if w["asset_id"] != ident or w["id"] == but:
                continue
            if before and w["raised_at"] >= before:
                continue
            out.append({"id": w["id"], "work": w["work"], "status": w["status"], "raised_on": long_date(w["raised_at"]),
                        "completed_on": long_date(w["completed_at"]) if w.get("completed_at") else None,
                        "crew_id": w["crew_id"], "crew_note": w.get("crew_note", "")})
        return sorted(out, key=lambda x: x["id"])

    # ------------------------------------------------------------ the read of a work order
    def asset_part(w):
        found = find_asset(w["asset_id"])
        if found:
            return found | {"held": True, "standing": "ready",
                            "sentence": f"{w['asset_id']} is a {found['kind']} held in {found['held_in']}."}
        return {"id": w["asset_id"], "held": False, "held_in": None, "kind": None, "record": None, "standing": "disagree",
                "sentence": f"The asset register holds no asset with id {w['asset_id']}, and neither does the network model or "
                            f"the meter system. {w['id']} names an asset the register does not hold, so the work order and "
                            "the register disagree."}

    def crew_part(w):
        crew = d().get("am_crews", {}).get(w["crew_id"])
        if crew is None:
            return {"crew": None, "skills_needed": w["skills_needed"], "skills_the_crew_lacks": None, "standing": "not stated",
                    "sentence": f"The asset register holds no crew with id {w['crew_id']}, so the crew's skills cannot be told."}
        if not w["skills_needed"]:
            return {"crew": crew, "skills_needed": [], "skills_the_crew_lacks": [], "standing": "not stated",
                    "sentence": f"{w['id']} names no skill the work needs, so the skills of {crew['id']} cannot be compared."}
        lacks = [s for s in w["skills_needed"] if s not in crew["skills"]]
        if lacks:
            return {"crew": crew, "skills_needed": w["skills_needed"], "skills_the_crew_lacks": lacks, "standing": "not met",
                    "sentence": f"The work needs {_join(w['skills_needed'])}. {crew['id']} {crew['name']} holds "
                                f"{_join(crew['skills'])} and lacks {_join(lacks)}."}
        return {"crew": crew, "skills_needed": w["skills_needed"], "skills_the_crew_lacks": [], "standing": "ready",
                "sentence": f"The work needs {_join(w['skills_needed'])}, and {crew['id']} {crew['name']} holds "
                            f"{'it' if len(w['skills_needed']) == 1 else 'them all'}."}

    def reserved(material_id: str, depot: str, but: str | None = None) -> int:
        """How much of a material scheduled work orders hold at a depot, added up from the work orders. `but` leaves one out."""
        return sum(m["quantity"] for x in d().get("am_work_orders", {}).values()
                   if x.get("schedule") and x["id"] != but and x["depot"] == depot
                   for m in x["schedule"]["materials_reserved"] if m["material_id"] == material_id)

    def materials_part(w):
        mats = d().get("am_materials", {})
        rows = []
        for need in w["materials_needed"]:
            m = mats.get(need["material_id"])
            if m is None:
                rows.append({"material_id": need["material_id"], "name": None, "needed": need["quantity"],
                             "in_stock_at_the_depot": None, "shortfall": None, "stock_by_depot": None, "standing": "not stated",
                             "sentence": f"The assets system holds no material with id {need['material_id']}; its stock "
                                         "cannot be told."})
                continue
            stock = m["stock_by_depot"].get(w["depot"], 0)
            taken = reserved(m["id"], w["depot"], but=w["id"])
            short = max(0, need["quantity"] - (stock - taken))
            held = f", {taken} of it reserved for other work orders" if taken else ""
            rows.append({"material_id": m["id"], "name": m["name"], "unit": m["unit"], "needed": need["quantity"],
                         "in_stock_at_the_depot": stock, "depot": w["depot"], "shortfall": short,
                         **({"reserved_for_other_work_orders": taken} if taken else {}),
                         "stock_by_depot": m["stock_by_depot"], "standing": "not met" if short else "ready",
                         "sentence": (f"{m['id']} {m['name']}: {need['quantity']} needed, {stock} in stock at the {w['depot']} "
                                      f"depot{held}, short by {short}." if short else
                                      f"{m['id']} {m['name']}: {need['quantity']} needed, {stock} in stock at the {w['depot']} "
                                      f"depot{held}, none short.")})
        if not rows:
            standing, sentence = "ready", f"{w['id']} needs no material."
        else:
            short = [r for r in rows if r["standing"] != "ready"]
            standing = "ready" if not short else ("not met" if any(r["standing"] == "not met" for r in short) else "not stated")
            sentence = " ".join(r["sentence"] for r in rows)
        return {"materials": rows, "standing": standing, "sentence": sentence,
                "materials_short": [r["material_id"] for r in rows if r["standing"] == "not met"]}

    def plan_part(w):
        pid = w.get("switching_plan_id")
        plan = d().get("ou_sw_plans", {}).get(pid or "", {})
        view = ({"id": plan.get("id"), "status": plan.get("status"), "work": plan.get("work"), "devices": plan.get("devices", []),
                 "window_start": plan.get("window_start"), "window_end": plan.get("window_end"),
                 "outage_id": plan.get("outage_id")} if plan else None)
        if pid and not plan:
            return {"needs_isolation": w["needs_isolation"], "switching_plan": None, "standing": "not stated",
                    "sentence": f"{w['id']} names the switching plan {pid}, and the outage system holds no plan with that id."}
        if pid:
            window = f"{long_time(plan['window_start'])} to {long_time(plan['window_end'])}" if plan.get("window_start") else "a window not held"
            return {"needs_isolation": w["needs_isolation"], "switching_plan": view, "standing": "ready",
                    "sentence": f"{w['id']} names the switching plan {pid}, status {plan.get('status')}, for {window}."}
        if w["needs_isolation"]:
            return {"needs_isolation": True, "switching_plan": None, "standing": "not stated",
                    "sentence": f"The work of {w['id']} needs the network made dead, and the work order names no switching plan."}
        return {"needs_isolation": False, "switching_plan": None, "standing": "ready",
                "sentence": f"The work of {w['id']} does not need the network made dead, so no switching plan is needed."}

    def outage_part(w):
        oid = w.get("outage_id")
        if not oid:
            return {"outage": None, "sentence": f"{w['id']} was not raised from an outage."}
        o = d().get("ou_outages", {}).get(oid, {})
        if not o:
            return {"outage": None, "sentence": f"{w['id']} was raised from {oid}, and the outage system holds no outage with that id."}
        keep = ("id", "kind", "service", "status", "start", "end", "device_id", "area_id", "switching_plan_id", "customers_affected")
        view = {k: o.get(k) for k in keep}
        when = long_time(o["start"]) if o.get("start") else "a time not held"
        kind = " ".join(x for x in (o.get("kind"), o.get("service")) if x)
        article = "an" if kind[:1] in "aeiou" else "a"
        return {"outage": view, "sentence": f"{w['id']} was raised from {oid}, {article} {kind} outage that started {when} "
                                            f"and is {o.get('status') or 'of a status not held'}."}

    def meters_part(w):
        if not (w.get("meter_removed") or w.get("meter_fitted")):
            return None
        meters = d().get("md_meters", {})
        out = {"usage_point_id": w.get("usage_point_id"), "meter_removed": w.get("meter_removed"),
               "meter_fitted": w.get("meter_fitted")}
        parts = [f"{w['id']} records meter {w.get('meter_removed')} removed and meter {w.get('meter_fitted')} fitted at "
                 f"{w.get('usage_point_id')}."]
        if not meters:
            out["meter_system_holds"] = None
            parts.append("What the meter system holds cannot be told: it holds no meter records.")
        else:
            held = {}
            for mid in (w.get("meter_removed"), w.get("meter_fitted")):
                m = meters.get(mid or "")
                held[mid] = {"held": bool(m), "usage_point_id": m.get("usage_point_id") if m else None}
                parts.append(f"The meter system holds {mid} on {m.get('usage_point_id')}." if m else
                             f"The meter system holds no meter {mid}.")
            out["meter_system_holds"] = held
        out["sentence"] = " ".join(parts)
        return out

    def main_points(asset, crew, mats, plan) -> list[dict]:
        """The points a work order must have ready to be scheduled: what the read gives, and what the schedule turns on."""
        return [{"finding": name, "standing": part["standing"], "sentence": part["sentence"]}
                for name, part in (("the asset", asset), ("crew skills", crew), ("materials", mats), ("switching plan", plan))]

    def whole(w: dict) -> dict:
        asset = asset_part(w)
        crew = crew_part(w)
        mats = materials_part(w)
        plan = plan_part(w)
        earlier = work_orders_on(w["asset_id"], before=w["raised_at"], but=w["id"])
        points = main_points(asset, crew, mats, plan)
        if earlier:
            points.append({"finding": "earlier work orders", "standing": "worth a look",
                           "sentence": f"Earlier work orders on {w['asset_id']}: " + "; ".join(
                               f"{e['id']}, {e['work']}, {e['status']}" + (f" on {e['completed_on']}" if e["completed_on"] else "")
                               for e in earlier) + "."})
        settle = [p["finding"] for p in points if p["standing"] != "ready"]
        meters = meters_part(w)
        return {**received(w),
                "added_by_the_utility": {
                    "raised_written_out": long_time(w["raised_at"]),
                    "completed_written_out": long_time(w["completed_at"]) if w.get("completed_at") else None,
                    "asset": asset,
                    "earlier_work_orders_on_the_asset": earlier,
                    "earlier_work_orders_sentence": (f"{len(earlier)} earlier work order(s) on {w['asset_id']}." if earlier else
                                                     f"No earlier work order on {w['asset_id']} is held."),
                    "crew": crew,
                    "materials": mats,
                    "switching_plan": plan,
                    "outage": outage_part(w),
                    **({"meter_exchange": meters} if meters else {}),
                    "points_worked_out": points,
                    "points_sentence": (f"Points that are not ready: {_join(settle)}." if settle
                                        else "Every point the system checks is ready."),
                }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/work-orders", "list_work_orders", "List work orders",
         "List the work orders the assets system holds, as they were raised: id, status (awaiting planning, scheduled or completed), the "
         "work, the asset by id, the crew by id and its depot, the skills the work needs, the materials needed with quantities, "
         "whether the work needs the network made dead, the outage it came from, the switching plan it names, priority, when "
         "and by whom it was raised, when it was completed and the crew's note. Three filters, all optional: a status, an asset "
         "id and words. The words match any word, never all of them, over the id, the work and the asset id; with no words "
         "everything is listed. A list that finds nothing answers 200 with an empty list and a sentence. The list holds nothing "
         "worked out and no saved summary: drafts_on_file only counts the summaries.")
    def list_work_orders(
            status: str | None = Query(None, description="Only work orders with this status: awaiting planning, scheduled or completed."),
            asset_id: str | None = Query(None, description="Only work orders on this asset, for example PL-3307."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = set(_words(q or ""))
        want = _flat(status or "")
        aid = (asset_id or "").strip().upper()
        items = []
        for w in d().get("am_work_orders", {}).values():
            if want and _flat(w["status"]) != want:
                continue
            if aid and w["asset_id"] != aid:
                continue
            if words and not words & set(_words(" ".join([w["id"], w["work"], w["asset_id"]]))):
                continue
            items.append(received(w))
        looked = "; ".join(x for x in (f"status {status}" if status else "", f"asset {aid}" if aid else "",
                                       f"any of the words {', '.join(sorted(words))}" if words else "") if x) or "every work order"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The assets system holds no work order that matches."))

    @reg(app, "get", "/work-orders/{work_order_id}", "get_work_order", "Get one work order with its asset, crew, materials and plan",
         "Read one work order, whole, in one call. First the work order as it was raised: id, status, the work, asset_id, crew_id, "
         "depot (the crew's depot, where its materials come from), skills_needed, materials_needed (material and quantity), "
         "needs_isolation (whether the work needs the network made dead under a switching plan), outage_id, switching_plan_id, "
         "priority, when and by whom it was raised, when it was completed and the crew's note; a meter exchange also gives the "
         "usage point, the meter removed and the meter fitted. "
         "Then, under added_by_the_utility, what the system worked out: the times written out; the asset, read from the asset "
         "register (a pole), the network model (a transformer, switchgear, a water main, a gas governor) or the meter system (a "
         "meter), or, when none of them holds the id, the system's sentence that the register holds no such asset and that the "
         "work order and the register disagree; the earlier work orders on the same asset, raised before this one, with their "
         "status and the crew's note; the crew with its skills and the list of skills the work needs that the crew lacks; each "
         "material with the number needed, the stock at the crew's depot, the shortfall (needed less stock, never below 0; "
         "stock exactly equal to the need leaves none short; what other scheduled work orders have reserved there is not counted as "
         "stock, and is given) and the stock at every depot; the switching plan named with its "
         "status and window, or the sentence that the work needs the network made dead and names no plan; the outage the work "
         "came from as the outage system holds it; for a meter exchange, what the meter system holds for each meter; and "
         "points_worked_out, one entry each for the asset, crew skills, materials, the switching plan and, when there are any, "
         "earlier work orders, each with a standing in the words of the summary's marks (ready, not met, not stated, worth a "
         "look, disagree) and a sentence. A scheduled work order also holds schedule: the day, the crew, the materials reserved, who "
         "scheduled it, the role and the date. The read schedules nothing, assigns no crew and moves no stock. Saved summaries are not "
         "part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_work_order(work_order_id: str = wo_p):
        return whole(wo_or_404(work_order_id))

    @reg(app, "get", "/work-orders/{work_order_id}/summaries", "list_work_order_summaries",
         "List the summaries saved on a work order",
         "Read every summary saved on one work order, oldest first, each with its version number, who wrote it and when, its "
         "rows (number, finding, what the record shows, source, mark), its proposal and its summary text. A saved summary is a "
         "proposal for the planner, not a fact of the work order. With no summary saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_work_order_summaries(work_order_id: str = wo_p):
        w = wo_or_404(work_order_id)
        items = w.get("summary_drafts", [])
        return listing(items, work_order_id=w["id"], sentence=(f"{len(items)} saved summary(s) on {w['id']}." if items
                                                               else f"No summary is saved on {w['id']}."))

    @reg(app, "post", "/work-orders/{work_order_id}/summaries", "save_work_order_summary",
         "Save a summary of a work order for the planner (draft)",
         "Save the summary of one work order for the planner: one row for each finding, each with what the record shows, the "
         "source and a mark (ready, not met, not stated, worth a look, disagree), then the proposal (for the planner, ready to "
         "schedule; for the planner, a point to settle first; back to the requester) and an optional summary text. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: the "
         "status of the work order stays as it was, no crew is assigned, nothing is scheduled and no stock is moved. Refused with "
         "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the system "
         "does not hold answers 404 and nothing is saved.")
    def save_work_order_summary(body: WorkOrderSummary, work_order_id: str = wo_p):
        w = wo_or_404(work_order_id)
        rows = [r.model_dump() for r in body.rows]
        for i, r in enumerate(rows, start=1):
            r["number"] = r["number"] or i
        v = st.add_draft(w, "summary_drafts", {"work_order_id": w["id"], "rows": rows, "proposal": body.proposal,
                                               "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "work_order_id": w["id"], "draft": v,
                "message": f"Summary version {v['version']} is saved on {w['id']} as a draft. The work order itself is unchanged."}

    @reg(app, "get", "/crews", "list_crews", "List the crews",
         "List every crew: id, name, depot, the number of people and the skills it holds, as plain words (overhead lines, high "
         "voltage switching, cable jointing, transformer fitting, water mains, gas governors). It reads only.")
    def list_crews():
        items = list(d().get("am_crews", {}).values())
        return listing(items, sentence=f"Crews listed: {len(items)}.")

    @reg(app, "get", "/crews/{crew_id}", "get_crew", "Get one crew with its work orders",
         "Read one crew: id, name, depot, the number of people and its skills. Under added_by_the_utility: the work orders "
         "awaiting planning that name the crew, those it completed and, when there are any, those scheduled with it and the day of "
         "each, each by id with the work and the asset. It assigns "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_crew(crew_id: str = crew_p):
        crew = d().get("am_crews", {}).get(crew_id.strip().upper())
        if crew is None:
            raise not_found("crew", crew_id, "The asset register holds no crew with that id. Nothing else was looked up.")
        wos = [w for w in d().get("am_work_orders", {}).values() if w["crew_id"] == crew["id"]]
        brief = lambda w: {"id": w["id"], "work": w["work"], "asset_id": w["asset_id"]}  # noqa: E731
        waiting = [brief(w) for w in wos if w["status"] == "awaiting planning"]
        planned = sorted(({**brief(w), "planned_on": w["schedule"]["planned_on"]} for w in wos if w["status"] == "scheduled"),
                         key=lambda x: (x["planned_on"], x["id"]))
        done = [brief(w) for w in wos if w["status"] == "completed"]
        return {**crew, "added_by_the_utility": {
            "work_orders_awaiting_planning": waiting, "work_orders_completed": done,
            **({"work_orders_scheduled": planned} if planned else {}),
            "sentence": f"{crew['id']} {crew['name']} is named on {len(waiting)} work order(s) awaiting planning and "
                        f"{len(done)} completed." + (" Scheduled: " + "; ".join(
                            f"{w['id']} on {long_date(w['planned_on'])}" for w in planned) + "." if planned else "")}}

    @reg(app, "get", "/assets/{asset_id}", "get_asset", "Get one asset and the work orders on it",
         "Read one asset by id: where it is held (the asset register for a pole; the network model for a transformer, "
         "switchgear, a water main or a gas governor; the meter system for a meter), its kind and its record. A pole gives its "
         "feeder, the device it stands below, its place, material, height in metres, year installed, condition and the date of "
         "its last inspection. Under added_by_the_utility: every work order on the asset, by id, with its work, status, the date "
         "raised, the date completed and the crew's note, and a sentence. An id held nowhere answers 404 with the sentence that "
         "the asset register holds no asset with that id. It reads only.")
    def get_asset(asset_id: str = asset_p):
        found = find_asset(asset_id)
        if found is None:
            raise not_found("asset", asset_id, "The asset register holds no asset with that id, and neither does the network "
                                               "model or the meter system. Nothing else was looked up.")
        wos = work_orders_on(found["id"])
        return {**found, "added_by_the_utility": {
            "work_orders_on_it": wos,
            "sentence": f"{found['id']} is a {found['kind']} held in {found['held_in']}, with {len(wos)} work order(s) on it."}}

    @reg(app, "get", "/materials", "list_materials", "List the materials and the stock at each depot",
         "List the materials: id, name, unit, the stock at each of the three depots (Port Ilvane, Marlow Reach, Tallowby) and "
         "the stock in all, the system's sum. Two filters, both optional: words, which match any word of the id or the name and "
         "list everything when empty, and a depot, which adds the stock at that depot alone. A stock of 0 is a stock of 0, held. "
         "Where scheduled work orders have reserved a material, reserved_by_depot gives how much of the stock they hold at each "
         "depot. A material with a delivery on record gives its deliveries. "
         "A list that finds nothing answers 200 with an empty list and a sentence; so does a depot the system does not hold, and the "
         "sentence names the three depots. It reads only and moves no stock.")
    def list_materials(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            depot: str | None = Query(None, description="A depot: Port Ilvane, Marlow Reach or Tallowby.")):
        words = set(_words(q or ""))
        place = next((x for x in ("Port Ilvane", "Marlow Reach", "Tallowby") if _flat(x) == _flat(depot or "")), None)
        if depot and depot.strip() and place is None:
            return listing([], sentence=f"Looked for: the depot {depot.strip()}. The assets system holds no depot of that name. The "
                                        "depots are Port Ilvane, Marlow Reach and Tallowby.")
        items = []
        for m in d().get("am_materials", {}).values():
            if words and not words & set(_words(f"{m['id']} {m['name']}")):
                continue
            row = {**m, "stock_in_all_worked_out": sum(m["stock_by_depot"].values())}
            held = {dep: n for dep in m["stock_by_depot"] if (n := reserved(m["id"], dep))}
            if held:
                row["reserved_by_depot"] = held
            if place:
                row["stock_at_the_depot_asked"] = m["stock_by_depot"][place]
            items.append(row)
        looked = "; ".join(x for x in (f"any of the words {', '.join(sorted(words))}" if words else "",
                                       f"the depot {place}" if place else "") if x) or "every material"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The assets system holds no material that matches."))

    # ------------------------------------------------------------ the change
    @reg(app, "post", "/work-orders/{work_order_id}/schedule", "schedule_work_order", "Schedule a work order with a crew (change)",
         "Schedule one work order with a crew for a day, in the name of a named work planner (AU-8). This is a change, made by a "
         "person and never by an agent. The work order's status becomes scheduled, it names the crew and the crew's depot, and it "
         "keeps the schedule: the day, the crew, the materials reserved at that depot, who scheduled it, the role, the utility "
         "date and the version of the saved summary it rests on where one is given. Materials reserved stay in the depot's stock "
         "and count as taken for every other work order. The system works out the asset, crew skills, materials and switching plan "
         "points for the crew given, as the read of the work order does, and each must be ready; earlier work orders on the asset, "
         "marked worth a look, do not stand in the way. A switching plan the work order names must also be approved, and the day "
         "must fall in the plan's window. Refused, and nothing changed. With 404: the system does not hold the work order, the "
         "crew or the staff id. With 422: the crew id, the day or the staff id is missing or blank; the day is not a date of the "
         "calendar as YYYY-MM-DD; or a field is unknown or of the wrong form. With 409: the member of staff is not a work planner; "
         "the work order is completed, or already scheduled (AU-10); no saved summary has the version given; the day is before "
         "the utility date, more than 365 days after it, or not a working day; a point is not ready; the switching plan is not "
         "approved, or its window does not cover the day; or the crew has another work order that day.")
    def schedule_work_order(body: WorkOrderSchedule, work_order_id: str = wo_p):
        with st.lock:
            ident = work_order_id.strip().upper()
            w = d().get("am_work_orders", {}).get(ident)
            if w is None:
                raise decisions.refused(404, f"No work order with id {ident}. The assets system holds no work order with that id.")
            crew_id = decisions.needed(body.crew_id, "A work order is scheduled with a crew, and no crew id is given.").upper()
            day = decisions.read_day(body.planned_on, "The day of the work")
            who = decisions.holder(st, body.scheduled_by, ("work planner",))
            if w["status"] == "completed":
                raise decisions.refused(409, f"{w['id']} is completed, on {long_date(w['completed_at'])}. Completed work is not scheduled.")
            decisions.decided_once(w, "schedule")
            summary = decisions.saved_draft(w, "summary_drafts", body.draft_version, "summary")
            crew = d().get("am_crews", {}).get(crew_id)
            if crew is None:
                raise decisions.refused(404, f"No crew with id {crew_id}. The asset register holds no crew with that id.")
            today, on = ctx.settings.utility_today, date.fromisoformat(day)
            if on < today:
                raise decisions.refused(409, f"{long_date(day)} is before the utility date, {long_date(today.isoformat())}. Work is "
                                             "scheduled from the utility date on.")
            if (on - today).days > DAYS_AHEAD:
                raise decisions.refused(409, f"{long_date(day)} is more than {DAYS_AHEAD} days after the utility date, "
                                             f"{long_date(today.isoformat())}. Work is scheduled up to {DAYS_AHEAD} days ahead.")
            if not is_working_day(on):
                raise decisions.refused(409, f"{long_date(day)} is not a working day: it is a rest day or a public holiday of Meridia.")
            asked = {**w, "crew_id": crew["id"], "depot": crew["depot"]}
            points = main_points(asset_part(asked), crew_part(asked), materials_part(asked), plan_part(asked))
            against = [f"{p['finding'][0].upper() + p['finding'][1:]}, {p['standing']}: {p['sentence']}"
                       for p in points if p["standing"] != "ready"]
            plan = d().get("ou_sw_plans", {}).get(w.get("switching_plan_id") or "")
            if plan and plan["status"] != "approved":
                against.append(f"The switching plan {plan['id']} is not approved: its status is {plan['status']}.")
            elif plan and not plan["window_start"][:10] <= day <= plan["window_end"][:10]:
                against.append(f"The switching plan {plan['id']} is for {long_time(plan['window_start'])} to "
                               f"{long_time(plan['window_end'])}, and {long_date(day)} is outside that window.")
            if against:
                raise decisions.refused(409, f"{w['id']} cannot be scheduled with {crew['id']}. {' '.join(against)} "
                                             "A work order is scheduled when its points are ready (AU-8).")
            busy = next((x for x in d()["am_work_orders"].values() if x.get("schedule") and x["crew_id"] == crew["id"]
                         and x["schedule"]["planned_on"] == day), None)
            if busy:
                raise decisions.refused(409, f"{crew['id']} {crew['name']} has {busy['id']} on {long_date(day)}. A crew has one work "
                                             "order a day (AU-8).")
            schedule = {"decision": "scheduled", **who, "planned_on": day, "crew_id": crew["id"], "depot": crew["depot"],
                        "materials_reserved": [dict(m) for m in w["materials_needed"]]}
            for name, value in (("crew_named_when_raised", w["crew_id"] if w["crew_id"] != crew["id"] else None),
                                ("note", decisions.written(body.note)), ("summary_version", summary and summary["version"])):
                if value:
                    schedule[name] = value
            w["schedule"], w["status"], w["crew_id"], w["depot"] = schedule, "scheduled", crew["id"], crew["depot"]
            st.save()
            took = _join([f"{m['quantity']} of {m['material_id']}" for m in schedule["materials_reserved"]])
            return {"applied": True, "kind": "change", "work_order_id": w["id"], "status": w["status"], "schedule": schedule,
                    "message": f"{w['id']} is scheduled with {crew['id']} {crew['name']} for {long_date(day)}, by {who['name']}, "
                               f"{who['role']}, on {long_date(who['on'])}. " + (
                                   f"Reserved at the {crew['depot']} depot: {took}." if schedule["materials_reserved"] else
                                   "It needs no material.")}

    decisions.rules_read(app, ctx, KEY)
    assets_condition.register(app, ctx)
    assets_vegetation.register(app, ctx)
    assets_permits.register(app, ctx)
    assets_capital.register(app, ctx)
    return app
