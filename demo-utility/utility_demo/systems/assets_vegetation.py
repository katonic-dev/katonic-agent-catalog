"""Assets, part 3: vegetation patrols and the vegetation rules VG-1 to VG-6, added to the assets app.

For a patrol the system measures each span: its clearance against the bands of the rules, the tree faults on it in the 24
months to the utility date (a fault before them is listed and not counted), the one rule that applies with its standing,
and the span's rank in the cutting order. Nothing here raises a work order, books a crew or changes a span.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date

DRAFT_SETS = ("cutting_list_drafts",)
MARK = Literal["priority 1", "priority 2", "priority 3", "no cut needed", "cannot be told"]
PROPOSAL = Literal["for the vegetation manager, the cutting list is ready", "for the vegetation manager, a span to measure first"]
STANDINGS = ("priority 1", "priority 2", "priority 3", "no cut needed", "cannot be told")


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


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _m(value) -> str:
    return f"{value:.1f} m"


def months_back(today: date, months: int) -> date:
    """The same day a number of months before, or the last day of that month when it is shorter."""
    y, m = divmod(today.year * 12 + today.month - 1 - months, 12)
    for day in (today.day, 30, 29, 28):
        try:
            return date(y, m + 1, day)
        except ValueError:
            continue
    raise ValueError(today)


class CuttingRow(ForgivingModel):
    rank: str = Field(..., min_length=1, description="The span's place in the cutting order, 1, 2, 3, or a hyphen for a span not ranked.")
    span_id: str = Field(..., min_length=1, description="The span's id, for example SPN-1999.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the patrol and the fault records show for the span, in one line, with the figures as the system gave them."))
    rule: str = Field(..., min_length=1, description="The id of the vegetation rule that applies, VG-1 to VG-6.")
    source: str = Field("-", description="The patrol's id, then each tree fault named. A hyphen when there is none.")
    mark: MARK = Field(..., description="The standing of the span: priority 1, priority 2, priority 3, no cut needed or cannot be told.")


class CuttingList(ForgivingModel):
    rows: list[CuttingRow] = Field(..., min_length=1, description="One row for each span of the patrol, in the cutting order, then the spans not ranked.")
    proposal: PROPOSAL = Field(..., description=(
        "for the vegetation manager, the cutting list is ready: every span has a clearance measured. for the vegetation "
        "manager, a span to measure first: a span has no clearance measured. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the vegetation manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    patrol_p = Path(..., description="The vegetation patrol's id, for example VGP-2199.")

    def patrol_or_404(patrol_id: str) -> dict:
        p = d().get("am_vegetation_patrols", {}).get(patrol_id.strip().upper())
        if p is None:
            raise not_found("vegetation patrol", patrol_id, "The assets system holds no vegetation patrol with that id. "
                                                           "Nothing else was looked up and nothing was saved.")
        return p

    def received(p: dict) -> dict:
        return {**{k: v for k, v in p.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"cutting_lists": len(p.get("cutting_list_drafts", []))}}

    def rule(rid: str) -> dict:
        return d().get("am_vegetation_rules", {}).get(rid, {"id": rid, "title": rid})

    def measure(s: dict, since: date) -> dict:
        sid, c = s["span_id"], s.get("clearance_m")
        faults = sorted((f for f in d().get("am_vegetation_faults", {}).values() if f["span_id"] == sid), key=lambda f: f["on"], reverse=True)
        counted = [f for f in faults if date.fromisoformat(f["on"]) >= since]
        earlier = [f for f in faults if f not in counted]
        if faults:
            fs = ((f"{len(counted)} tree fault{'' if len(counted) == 1 else 's'}" if counted else "No tree fault") +
                  f" on {sid} from {long_date(since.isoformat())} to the utility date" +(": " + "; ".join(f"{f['id']} on {long_date(f['on'])}, {f['what_was_recorded']}" for f in counted)
                                     if counted else "") + "."
                  + (" Not counted, before the 24 months: " + "; ".join(f"{f['id']} on {long_date(f['on'])}" for f in earlier) + "."
                     if earlier else ""))
        else:
            fs = f"No tree fault is recorded on {sid}."
        if c is None:
            rid, cs = "VG-6", f"No clearance was measured on {sid}: {s.get('not_measured_reason') or 'the patrol gives no reason'}."
        else:
            cs = f"The clearance measured on {sid} is {_m(c)}."
            if c <= 0.5:
                rid = "VG-1"
            elif c < 1.5:
                rid = "VG-2" if counted else "VG-3"
            elif c < 3.0:
                rid = "VG-4"
            else:
                rid = "VG-5"
        r = rule(rid)
        standing = r.get("gives")
        why = {"VG-1": f"{_m(c) if c is not None else ''} is 0.5 m or less, so VG-1 applies whatever the fault history.",
               "VG-2": f"{_m(c) if c is not None else ''} is under 1.5 m and {len(counted)} tree fault{'' if len(counted) == 1 else 's'} "
                       "fall in the 24 months, so VG-2 applies.",
               "VG-3": f"{_m(c) if c is not None else ''} is under 1.5 m and no tree fault falls in the 24 months, so VG-3 applies"
                       + (" and the earlier fault does not lift it." if earlier else "."),
               "VG-4": f"{_m(c) if c is not None else ''} is 1.5 m or more and under 3.0 m, so VG-4 applies"
                       + (" and a tree fault does not lift a span of this band." if counted else "."),
               "VG-5": f"{_m(c) if c is not None else ''} is 3.0 m or more, so VG-5 applies and no cut is needed.",
               "VG-6": "With no clearance measured its band cannot be told, so VG-6 applies and the span is measured before it is ranked."}[rid]
        return {"span_id": sid, "span": s, "span_sentence": (f"{sid}, {s['place']}, {s['voltage_kv']} kV, {s['species']}, "
                                                              f"{s['customers_behind']} customers behind it."),
                "clearance_m": c, "clearance_sentence": cs,
                "faults": {"faults_in_24_months": len(counted), "counted": [f["id"] for f in counted],
                           "not_counted": [f["id"] for f in earlier], "sentence": fs},
                "rule": rid, "rule_title": r.get("title"), "standing": standing,
                "rule_sentence": f"{rid}, {r.get('title')}: {why}", "rank": None}

    def whole(p: dict) -> dict:
        today = st.settings.utility_today
        since = months_back(today, 24)
        items = [measure(s, since) for s in p["spans"]]
        band = {"priority 1": 1, "priority 2": 2, "priority 3": 3}
        ranked = sorted([m for m in items if m["standing"] in band],
                        key=lambda m: (band[m["standing"]], -m["faults"]["faults_in_24_months"], m["clearance_m"],
                                       -m["span"]["customers_behind"], m["span_id"]))
        for n, m in enumerate(ranked, start=1):
            m["rank"] = n
        order = ranked + [m for m in items if m["standing"] == "no cut needed"] + [m for m in items if m["standing"] == "cannot be told"]
        by: dict = {}
        for m in items:
            by.setdefault(m["standing"], []).append(m["span_id"])
        unmeasured = [m["span_id"] for m in items if m["standing"] == "cannot be told"]
        return {**received(p), "added_by_the_utility": {
            "patrolled_written_out": long_date(p["patrolled_on"]),
            "faults_counted_from": long_date(since.isoformat()),
            "span_measures": order,
            "standing_by_span": {m["span_id"]: m["standing"] for m in items},
            "standings_sentence": ". ".join(f"{s[0].upper() + s[1:]}: {_join(by.get(s, []))}" for s in STANDINGS) + ".",
            "cutting_order_sentence": ("The cutting order: " + "; ".join(f"{m['rank']} {m['span_id']}" for m in ranked) + "."
                                       if ranked else "No span of the patrol needs a cut."),
            "spans_not_measured": unmeasured,
            "records_to_settle_sentence": (f"{_join(unmeasured)} {'has' if len(unmeasured) == 1 else 'have'} no clearance measured, "
                                           "so the band cannot be told." if unmeasured else
                                           f"Every span of {p['id']} has a clearance measured."),
        }}

    @reg(app, "get", "/vegetation-patrols", "list_vegetation_patrols", "List the vegetation patrols",
         "List the vegetation patrols of the overhead lines, as the patroller closed them: id, the feeder and its name, the "
         "region, the status, who patrolled and when, and each span with its place, its clearance in metres, the species and "
         "the customers behind it. One filter, optional: a feeder's id. The list holds nothing worked out and no saved cutting "
         "list: drafts_on_file only counts them.")
    def list_vegetation_patrols(feeder_id: str | None = Query(None, description="Only the patrols of this feeder, for example FDR-199.")):
        want = (feeder_id or "").strip().upper()
        items = [received(p) for p in d().get("am_vegetation_patrols", {}).values() if not want or p["feeder_id"] == want]
        return listing(items, sentence=(f"Vegetation patrols listed: {len(items)}." if items else
                                        "The assets system holds no vegetation patrol that matches."))

    @reg(app, "get", "/vegetation-patrols/{patrol_id}", "get_vegetation_patrol",
         "Get one vegetation patrol with each span measured and ranked",
         "Read one vegetation patrol, whole, in one call. First the patrol as closed: the feeder, the region, the status, who "
         "patrolled and when, and each span with its place, its voltage, the clearance measured between the nearest "
         "vegetation and the conductor in metres (empty where none was measured, with the reason), the species and the "
         "customers behind it. Then, under added_by_the_utility, what the system worked out: the date patrolled written out; "
         "the first day of the 24 months the tree faults are counted over; and span_measures, one for each span in the "
         "cutting order (the ranked spans first, then the spans with no cut needed, then the spans not measured), each with "
         "a sentence on the span, a sentence on its clearance, its tree faults (those in the 24 months counted, an earlier "
         "one listed and not counted) with a sentence, the one vegetation rule that applies (VG-1 to VG-6) with its title, "
         "a standing (priority 1, priority 2, priority 3, no cut needed, cannot be told), a sentence on the rule, and its "
         "rank. The bands: 0.5 m or less, VG-1; under 1.5 m with a tree fault in the 24 months, VG-2; under 1.5 m with none, "
         "VG-3; 1.5 m to under 3.0 m, VG-4 (a tree fault does not lift it); 3.0 m or more, VG-5; no clearance measured, VG-6. "
         "The rank orders the spans to cut by band, then by tree faults in the 24 months (more first), then by clearance "
         "(less first), then by customers behind (more first). Then the standing of each span, a sentence that lists the "
         "spans by standing, a sentence that gives the cutting order and a sentence on the spans not measured. The read "
         "raises no work order and changes no span. Saved cutting lists are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out.")
    def get_vegetation_patrol(patrol_id: str = patrol_p):
        return whole(patrol_or_404(patrol_id))

    @reg(app, "get", "/vegetation-patrols/{patrol_id}/cutting-lists", "list_cutting_lists",
         "List the cutting lists saved on a vegetation patrol",
         "Read every cutting list saved on one vegetation patrol, oldest first, each with its version number, who wrote it and "
         "when, its rows (rank, span, what the records show, rule, source, mark), its proposal and its summary. A saved "
         "cutting list is a proposal for the vegetation manager, not a work order. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_cutting_lists(patrol_id: str = patrol_p):
        p = patrol_or_404(patrol_id)
        items = p.get("cutting_list_drafts", [])
        return listing(items, patrol_id=p["id"], sentence=(f"{len(items)} saved cutting list{'' if len(items) == 1 else 's'} on {p['id']}."
                                                           if items else f"No cutting list is saved on {p['id']}."))

    @reg(app, "post", "/vegetation-patrols/{patrol_id}/cutting-lists", "save_cutting_list",
         "Save a cutting list of a vegetation patrol for the vegetation manager (draft)",
         "Save the cutting list of one vegetation patrol: one row for each span of the patrol, each with its rank, what the "
         "records show, the rule, the source and a mark (priority 1, priority 2, priority 3, no cut needed, cannot be told), "
         "then the proposal (for the vegetation manager, the cutting list is ready; for the vegetation manager, a span to "
         "measure first) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
         "with earlier versions kept. It changes nothing else: no work order is raised, no crew is booked and the patrol is "
         "as it was. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, a rule "
         "is not VG-1 to VG-6, a row "
         "names a span the patrol does not hold or names one twice, or a span of the patrol has no row. An id the system "
         "does not hold answers 404 and nothing is saved.")
    def save_cutting_list(body: CuttingList, patrol_id: str = patrol_p):
        from fastapi import HTTPException
        p = patrol_or_404(patrol_id)
        rows = [r.model_dump() for r in body.rows]
        held = [s["span_id"] for s in p["spans"]]
        for r in rows:
            r["span_id"], r["rule"] = r["span_id"].strip().upper(), r["rule"].strip().upper()
        sent = [r["span_id"] for r in rows]
        if sorted(sent) != sorted(held):
            raise HTTPException(422, f"The cutting list must have one row for each span of {p['id']} ({_join(held)}), each once. "
                                     f"It has rows for {_join(sent)}. Nothing was saved.")
        bad = list(dict.fromkeys(r["rule"] for r in rows if r["rule"] not in d().get("am_vegetation_rules", {})))
        if bad:
            raise HTTPException(422, f"The cutting list names {_join(bad)}, which is not a vegetation rule. Use VG-1 to VG-6. Nothing was saved.")
        v = st.add_draft(p, "cutting_list_drafts", {"patrol_id": p["id"], "rows": rows, "proposal": body.proposal,
                                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "patrol_id": p["id"], "draft": v,
                "message": f"Cutting list version {v['version']} is saved on {p['id']} as a draft. No work order was raised."}
