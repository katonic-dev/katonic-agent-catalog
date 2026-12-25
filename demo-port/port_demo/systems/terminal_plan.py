"""Terminal, part 2: the berth and yard plans (Berth and Yard Plan Review) with the plan rules PL-1 to PL-5, registered on the
terminal app.

For a day's plan the system works out each berth's overlaps in hours with their times, the cranes assigned in every period of
the 48 hours with each period above the terminal's 10 and each exactly on it, each yard block's occupancy in percent to one
decimal and whether it is at or above 85.0%, the reefer plugs needed against the plugs in service by each record where two
differ, and the distance between dangerous goods containers of classes the table names for each other. The review is saved
as a draft. Nothing here changes a berth, moves a container or assigns a crane.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_registry import QUAY_CRANES, location_of, named
from ..seed_terminal_dg import CLASS_TABLE, distance_between
from ..seed_terminal_plan import THRESHOLD
from .terminal_shared import (DraftModel, at_text, clean_proposal, hours, join, measure, plural, received_only,
                              standings_sentence, window_text)

DRAFTS = {"review_drafts": "berth_and_yard_plan_reviews"}
MARK = Literal["clear", "conflict", "at or above threshold", "short", "safety point", "disagree", "rules silent"]
NOTHING, YARD = "for the terminal planning manager, nothing to act on", "for the terminal planning manager, yard findings to act on"
CONFLICT = "for the terminal planning manager, a berth or crane conflict"
DG_FIRST = "for the terminal planning manager, a dangerous goods point first"
SETTLE = "for the terminal planning manager, a record to settle first"
PROPOSAL = Literal["for the terminal planning manager, nothing to act on",
                   "for the terminal planning manager, yard findings to act on",
                   "for the terminal planning manager, a berth or crane conflict",
                   "for the terminal planning manager, a dangerous goods point first",
                   "for the terminal planning manager, a record to settle first"]


class PlanRow(DraftModel):
    item: str = Field(..., min_length=1, description=(
        "The item: a berth (BER-31), the crane split, a yard block (BLK-A1), the reefer plugs, or a dangerous goods block "
        "(BLK-D2). Never a hyphen."))
    what_the_plan_shows: str = Field(..., min_length=1, description=(
        "What the plan shows, in one line, with the figures as the system gave them. A berth with no call: no call in the 48 "
        "hours."))
    rule: str = Field("-", description="The plan rule, PL-1 to PL-5. A hyphen when there is none, as for a quiet berth.")
    mark: MARK = Field(..., description="One of: clear, conflict, at or above threshold, short, safety point, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class PlanReview(DraftModel):
    rows: list[PlanRow] = Field(..., min_length=1, description=(
        "One row for each berth, one for the crane split, one for each block PL-3 names, one for the reefer plugs, and one for "
        "each dangerous goods pair the system gives a row."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the terminal planning manager, a record to settle first (a row is disagree or rules "
        "silent); for the terminal planning manager, a dangerous goods point first (a PL-5 distance short); for the terminal "
        "planning manager, a berth or crane conflict (a PL-1 overlap or a PL-2 excess); for the terminal planning manager, "
        "yard findings to act on (a PL-3 or PL-4 finding); for the terminal planning manager, nothing to act on. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the terminal planning manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def percent(part: int, whole: int) -> float:
    return round(part * 100 / whole + 1e-9, 1)


def register(app, ctx: Ctx) -> None:
    from .terminal import parse_day  # the same reading of a date as the calls use

    st = ctx.store

    def d() -> dict:
        return st.data

    plan_p = Path(..., description="The plan's date, for example 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30. The word today, "
                                   "or a date left as -, reads the operator's date.")

    def plan_or_404(plan_date: str) -> dict:
        raw = str(plan_date or "").strip()
        day = st.settings.port_today.isoformat() if raw.lower() in ("", "today", ".", "-") else parse_day(raw)
        pid = f"PLAN-{day}" if day else plan_date.strip().upper()
        p = d().get("tm_plans", {}).get(pid)
        if p is None:
            raise not_found("berth and yard plan", pid, "The terminal holds no berth and yard plan for that date. Nothing else "
                                                        "was looked up and nothing was saved.")
        return p

    # ------------------------------------------------------------ the measures
    def berth_rows(p: dict) -> tuple[list[dict], list[dict]]:
        rows, berths = [], []
        for b in sorted((x for x in d().get("rg_locations", {}).values() if x.get("kind") == "berth"), key=lambda x: x["id"]):
            calls = sorted((c for c in p["calls"] if c["berth_id"] == b["id"]), key=lambda c: c["start"])
            overlaps, touching = [], []
            for i, a in enumerate(calls):
                for c in calls[i + 1:]:
                    start, end = max(a["start"], c["start"]), min(a["end"], c["end"])
                    if end > start:
                        overlaps.append({"calls": [a["call_id"], c["call_id"]], "hours": hours(start, end), "from": start,
                                         "to": end, "window_written_out": window_text(start, end)})
                    elif a["end"] == c["start"]:
                        touching.append((a, c))
            listed = "; ".join(f"{c['call_id']} ({named(d(), c['vessel_id'])}, {plural(c['cranes'], 'crane')}) "
                               f"{window_text(c['start'], c['end'])}" for c in calls)
            if not calls:
                rows.append(measure("-", "clear", f"{b['id']} {b['name']}: no call in the 48 hours.", p["id"], item=b["id"],
                                    second_cell="no call in the 48 hours"))
            elif overlaps:
                text = " ".join(f"{plural(o['hours'], 'hour')} of overlap between {o['calls'][0]} and {o['calls'][1]}, "
                                f"{o['window_written_out']}." for o in overlaps)
                rows.append(measure("PL-1", "conflict", f"{listed}. {text}", p["id"], item=b["id"], overlaps=overlaps))
            else:
                notes = " ".join(f"{c['call_id']} starts at {c['start'][11:16]} on {long_date(c['start'])}, the hour "
                                 f"{a['call_id']} ends: no overlap." for a, c in touching)
                rows.append(measure("PL-1", "clear", f"{listed}. No overlap." + (f" {notes}" if notes else ""), p["id"],
                                    item=b["id"], overlaps=[]))
            berths.append({"berth_id": b["id"], "name": b["name"], "calls": calls, "overlaps": overlaps})
        return rows, berths

    def crane_periods(p: dict) -> list[dict]:
        lo, hi = p["covers_from"], p["covers_to"]
        cuts = sorted({lo, hi} | {t for c in p["calls"] for t in (c["start"], c["end"]) if lo < t < hi})
        periods = []
        for a, b in zip(cuts, cuts[1:]):
            n = sum(c["cranes"] for c in p["calls"] if c["start"] <= a and c["end"] >= b)
            if periods and periods[-1]["cranes"] == n:
                periods[-1]["to"] = b
            else:
                periods.append({"from": a, "to": b, "cranes": n})
        for x in periods:
            x["window_written_out"] = window_text(x["from"], x["to"])
            x["hours"] = hours(x["from"], x["to"])
        return periods

    def plan_case(p: dict) -> dict:
        rows, berths = berth_rows(p)
        # PL-2
        periods = crane_periods(p)
        over = [x for x in periods if x["cranes"] > QUAY_CRANES]
        exact = [x for x in periods if x["cranes"] == QUAY_CRANES]
        peak = max((x["cranes"] for x in periods), default=0)
        exact_text = (f" {QUAY_CRANES} assigned, exactly on the limit, which meets the rule: " +
                      "; ".join(x["window_written_out"] for x in exact) + ".") if exact else ""
        if over:
            text = "; ".join(f"{x['cranes']} cranes assigned {x['window_written_out']}, {x['cranes'] - QUAY_CRANES} over the "
                             f"terminal's {QUAY_CRANES}" for x in over) + "." + exact_text
            rows.append(measure("PL-2", "conflict", text, p["id"], item="crane split", peak=peak, over=over, exactly_on_the_limit=exact))
        else:
            text = f"The cranes assigned peak at {peak}, within the terminal's {QUAY_CRANES}." + exact_text
            rows.append(measure("PL-2", "clear", text, p["id"], item="crane split", peak=peak, over=[], exactly_on_the_limit=exact))
        # PL-3
        blocks = []
        for x in p["blocks"]:
            loc = location_of(d(), x["block_id"]) or {}
            cap = loc.get("capacity_teu") or 0
            pc = percent(x["teu_held"], cap) if cap else None
            blocks.append({"block_id": x["block_id"], "use": loc.get("use"), "capacity_teu": cap, "teu_held": x["teu_held"],
                           "occupancy_percent": pc, "at_or_above_threshold": pc is not None and pc >= THRESHOLD})
        named_blocks = [b for b in blocks if b["at_or_above_threshold"]]
        for b in named_blocks:
            exactly = " Exactly on the threshold: named." if b["occupancy_percent"] == THRESHOLD else ""
            rows.append(measure("PL-3", "at or above threshold", f"{b['block_id']} ({b['use']}): {b['teu_held']} TEU of "
                                                                 f"{b['capacity_teu']}, {b['occupancy_percent']:.1f}%.{exactly}",
                                p["id"], item=b["block_id"], occupancy_percent=b["occupancy_percent"]))
        highest_other = max((b for b in blocks if not b["at_or_above_threshold"]), key=lambda b: b["occupancy_percent"] or 0,
                            default=None)
        blocks_sentence = (f"{len(named_blocks)} of {len(blocks)} blocks at or above {THRESHOLD:.1f}%" +
                           (f": {join(b['block_id'] for b in named_blocks)}." if named_blocks else ".") +
                           (f" The highest block under the threshold is {highest_other['block_id']} at "
                            f"{highest_other['occupancy_percent']:.1f}%." if highest_other else ""))
        # PL-4
        reefer_blocks = [x for x in d().get("rg_locations", {}).values() if x.get("kind") == "yard block" and x.get("reefer_plugs")]
        plugs = sum(x["reefer_plugs"] for x in reefer_blocks)
        due = p["reefers"]["due"]
        needed = p["reefers"]["on_plug"] + sum(x["count"] for x in due)
        eng = [e for e in d().get("tm_engineering_records", {}).values()
               if e["at"][:10] == p["plan_date"] and any(e["block_id"] == b["id"] for b in reefer_blocks)]
        by_record = [{"record": f"the plan {p['id']}", "plugs_in_service": plugs}]
        if eng:
            by_record.append({"record": " and ".join(f"the engineering record {e['id']} of {at_text(e['at'])}" for e in eng),
                              "plugs_in_service": plugs - sum(e["plugs_out_of_service"] for e in eng)})
        for r in by_record:
            r["spare"] = r["plugs_in_service"] - needed
            r["standing"] = "clear" if needed <= r["plugs_in_service"] else "short"
            r["sentence"] = (f"By {r['record']}, {r['plugs_in_service']} plugs, " +
                             (f"{r['spare']} spare." if r["spare"] > 0 else "exactly enough, which meets the rule." if r["spare"] == 0
                              else f"short by {-r['spare']}."))
        due_text = ", ".join(f"{x['call_id']} {x['count']}" for x in due)
        head = f"{needed} needed: {p['reefers']['on_plug']} reefers on plug and {sum(x['count'] for x in due)} due ({due_text})."
        standings = {r["standing"] for r in by_record}
        if len(standings) > 1:
            rows.append(measure("PL-4", "disagree", head + " " + " ".join(r["sentence"] for r in by_record) + " The records give "
                                "different plugs in service and the rule falls a different way on each; both stand.",
                                join(r["record"] for r in by_record), item="reefer plugs", needed=needed, by_record=by_record))
        else:
            rows.append(measure("PL-4", by_record[0]["standing"], head + " " + " ".join(r["sentence"] for r in by_record),
                                join(r["record"] for r in by_record), item="reefer plugs", needed=needed, by_record=by_record))
        # PL-5
        dg_blocks = sorted({x["block_id"] for x in p["dangerous_goods_in_yard"]} |
                           {b["id"] for b in d().get("rg_locations", {}).values() if b.get("use") == "dangerous goods"})
        pairs, unknown = [], []
        for blk in dg_blocks:
            inside = [x for x in p["dangerous_goods_in_yard"] if x["block_id"] == blk]
            for i, a in enumerate(inside):
                if a["class"] not in CLASS_TABLE:
                    unknown.append(a)
                for c in inside[i + 1:]:
                    limit = CLASS_TABLE.get(a["class"], {}).get("apart_from", {}).get(c["class"])
                    if limit is None:
                        continue
                    dist = distance_between(a["position_m"], c["position_m"])
                    pairs.append({"block_id": blk, "containers": [a["container"], c["container"]], "classes": [a["class"], c["class"]],
                                  "distance_m": dist, "table_distance_m": float(limit),
                                  "standing": "met" if dist >= limit else "short",
                                  "short_by_m": round(limit - dist, 1) if dist < limit else 0.0,
                                  "takes_a_row": dist <= limit})
        for x in pairs:
            if not x["takes_a_row"]:
                continue
            a, c = x["containers"]
            ka, kc = x["classes"]
            if x["standing"] == "met":
                rows.append(measure("PL-5", "clear", f"{a} ({ka}) and {c} ({kc}), {x['distance_m']:.1f} m apart: exactly the "
                                                     f"table's {x['table_distance_m']:.0f} m, which meets the rule. A safety row "
                                                     "of its own.", p["id"], item=x["block_id"], pair=x))
            else:
                rows.append(measure("PL-5", "safety point", f"{a} ({ka}) and {c} ({kc}), {x['distance_m']:.1f} m apart: short of "
                                                            f"the table's {x['table_distance_m']:.0f} m by {x['short_by_m']:.1f} m.",
                                    p["id"], item=x["block_id"], pair=x))
        for u in unknown:
            rows.append(measure("PL-5", "rules silent", f"{u['container']}, declared class {u['class']} under {u['declaration_id']}, "
                                                        f"in {u['block_id']} slot {u['slot']}: the class table holds no class "
                                                        f"{u['class']}, so the rules hold no distance for it.", p["id"],
                                item=u["block_id"], container=u["container"]))
        others = [x for x in pairs if not x["takes_a_row"]]
        pairs_sentence = (f"{plural(len(pairs), 'pair')} of classes the table names for each other measured in the dangerous "
                          f"goods blocks; {plural(len(others), 'pair')} more than the table's distance apart, taking no row of "
                          "its own.")
        marks = [r["standing"] for r in rows]
        if "disagree" in marks or "rules silent" in marks:
            proposal = SETTLE
        elif any(r["standing"] == "safety point" for r in rows):
            proposal = DG_FIRST
        elif "conflict" in marks:
            proposal = CONFLICT
        elif "at or above threshold" in marks or "short" in marks:
            proposal = YARD
        else:
            proposal = NOTHING
        return {"rows": rows, "berths": berths, "periods": periods, "over": over, "exact": exact, "peak": peak,
                "blocks": blocks, "blocks_sentence": blocks_sentence, "needed": needed, "by_record": by_record, "eng": eng,
                "pairs": pairs, "pairs_sentence": pairs_sentence, "unknown": unknown, "proposal": proposal}

    def whole(p: dict) -> dict:
        m = plan_case(p)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**received_only(p, DRAFTS), "added_by_the_operator": {
            "plan_read_sentence": f"The plan read is {p['id']}, the plan of {long_date(p['plan_date'])}.",
            "plan_date_written_out": long_date(p["plan_date"]),
            "covers_written_out": window_text(p["covers_from"], p["covers_to"]),
            "built_at_written_out": at_text(p["built_at"]),
            "quay_cranes_in_all": QUAY_CRANES,
            "berths": m["berths"],
            "crane_periods": m["periods"], "crane_peak": m["peak"], "crane_periods_above_the_limit": m["over"],
            "crane_periods_exactly_on_the_limit": m["exact"],
            "blocks": m["blocks"], "blocks_sentence": m["blocks_sentence"],
            "reefer_plugs_needed": m["needed"], "reefer_plugs_by_record": m["by_record"],
            "engineering_records": m["eng"],
            "dangerous_goods_pairs": m["pairs"], "dangerous_goods_pairs_sentence": m["pairs_sentence"],
            "classes_the_table_does_not_hold": m["unknown"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every item of this plan.",
            "proposal_the_rules_give": m["proposal"],
            "note": "The system changes no berth, moves no container and assigns no crane. The terminal planning manager decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/plan-rules", "get_plan_rules", "Get the plan rules and the yard",
         "Read the plan rules PL-1 to PL-5, each with its id and text, with the threshold of PL-3 (85.0%), the terminal's 10 "
         "quay cranes, the berths and the yard blocks from the register (capacity in TEU and reefer plugs). A call that starts "
         "at the hour another ends does not overlap; exactly 10 cranes meets PL-2; a block at exactly 85.0% is named; plugs "
         "needed equal to the plugs in service meet PL-4; exactly the table's distance meets PL-5. It reads only.")
    def get_plan_rules():
        return listing(list(d().get("tm_plan_rules", {}).values()), threshold_percent=THRESHOLD, quay_cranes_in_all=QUAY_CRANES,
                       yard_blocks=[x for x in d().get("rg_locations", {}).values() if x.get("kind") == "yard block"])

    @reg(app, "get", "/plans", "list_berth_and_yard_plans", "List the berth and yard plans held",
         "List the berth and yard plans the terminal holds, newest first: id (PLAN-<date>), plan_date, built_at (05:30 on its "
         "date), covers_from (06:00 that day) and covers_to (06:00 two days later), and the count of calls. A date with no plan "
         "is not held. Saved reviews are not listed: drafts_on_file counts them. It reads only.")
    def list_berth_and_yard_plans():
        items = [{"id": p["id"], "plan_date": p["plan_date"], "built_at": p["built_at"], "covers_from": p["covers_from"],
                  "covers_to": p["covers_to"], "calls": len(p["calls"]),
                  "drafts_on_file": {"berth_and_yard_plan_reviews": len(p.get("review_drafts", []))}}
                 for p in sorted(d().get("tm_plans", {}).values(), key=lambda p: p["plan_date"], reverse=True)]
        return listing(items, sentence=f"{plural(len(items), 'plan')} held." if items else "The terminal holds no plan.")

    @reg(app, "get", "/plans/{plan_date}", "get_berth_and_yard_plan", "Get one day's berth and yard plan with every plan rule measured",
         "Read one day's plan whole, in one call, by its date (2026-11-30, 30 Nov 2026 or PLAN-2026-11-30; the word today, or a "
         "date left as -, reads the operator's date). The plan is the "
         "snapshot built at 05:30 on its date, covering 06:00 that day to 06:00 two days later: each call with its berth, window "
         "and the cranes assigned; the TEU held in each yard block; the reefers on plug and those due with the call that brings "
         "them; the dangerous goods containers in the yard with class, declaration and slot. Under added_by_the_operator: "
         "plan_read_sentence, which names the plan read and its date; each "
         "berth with its calls and overlaps (hours and times; a call that starts at the hour another ends does not overlap); "
         "crane_periods, every period of the 48 hours with the cranes assigned, with those above the 10 and those exactly on "
         "it (exactly 10 meets PL-2); each block's occupancy in percent to one decimal and whether it is at or above 85.0% "
         "(exactly 85.0% is), with a sentence; the reefer plugs needed and the plugs in service by the plan and by each "
         "engineering record of the date, each with the spare or the shortfall; dangerous_goods_pairs, every pair in a "
         "dangerous goods block of classes the table names for each other, with the distance, the table's distance, met or "
         "short (exactly the distance meets PL-5) and whether it takes a row of its own (short, or exactly on the distance; a "
         "pair further apart takes none); the containers of a class the table does not hold; rule_measures, one per row of the "
         "review with an item, a standing in the words of the marks (clear, conflict, at or above threshold, short, safety "
         "point, disagree, rules silent), a sentence and a source; proposal_the_rules_give. A quiet berth's row says no call in "
         "the 48 hours. It changes nothing. A date with no plan answers 404 with the plan id written out.")
    def get_berth_and_yard_plan(plan_date: str = plan_p):
        return whole(plan_or_404(plan_date))

    @reg(app, "get", "/plans/{plan_date}/reviews", "list_berth_and_yard_plan_reviews", "List the reviews saved on a plan",
         "Read every review saved on one day's plan, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. With none saved the list is empty and a sentence says so. A date with no plan "
         "answers 404 with the plan id written out.")
    def list_berth_and_yard_plan_reviews(plan_date: str = plan_p):
        p = plan_or_404(plan_date)
        items = p.get("review_drafts", [])
        return listing(items, plan_id=p["id"], sentence=(f"{plural(len(items), 'review')} saved on {p['id']}." if items else
                                                         f"No review is saved on {p['id']}."))

    @reg(app, "post", "/plans/{plan_date}/reviews", "save_berth_and_yard_plan_review",
         "Save a berth and yard plan review for the terminal planning manager (draft)",
         "Save the review of one day's plan: one row for each berth (a quiet berth too), the crane split, each block PL-3 names, "
         "the reefer plugs and each dangerous goods pair the system gives a row, each with the item, what the plan shows, the "
         "rule and a mark (clear, conflict, at or above threshold, short, safety point, disagree, rules silent), then the "
         "proposal (for the terminal planning manager, nothing to act on; yard findings to act on; a berth or crane conflict; a "
         "dangerous goods point first; a record to settle first) and an optional summary. This is a draft: stored with who "
         "wrote it, a time and a version number, with earlier versions kept. It changes no berth, moves no container and assigns "
         "no crane. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, an item is "
         "empty, or no row is sent. A date with no plan answers 404 and nothing is saved.")
    def save_berth_and_yard_plan_review(body: PlanReview, plan_date: str = plan_p):
        p = plan_or_404(plan_date)
        v = st.add_draft(p, "review_drafts", {"plan_id": p["id"], "rows": [x.model_dump() for x in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "plan_id": p["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {p['id']}. No berth, container or crane was changed."}
