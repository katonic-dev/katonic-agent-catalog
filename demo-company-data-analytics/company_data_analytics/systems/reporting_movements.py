"""Reporting and metrics, the movements part: the breakdown rules DT-KM-1 to DT-KM-4, the monthly series and the movement
requests. One read gives the whole breakdown of a movement: the total change between two months, the share of it each
region and each channel contributed, and the members that moved against the total. It states contribution, not cause,
and changes nothing.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, month_name, usd
from ..seed_register import named
from ..seed_reporting_movements import FLAT, HALF
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("rose", "fell", "flat", "concentrated", "spread", "offsets", "no offsets", "not worked out")
PROPOSALS = ("for the analyst, the change is flat: say so, and break down no share of it",
             "for the analyst, write the explanation, naming the members that moved against the total",
             "for the analyst, write the explanation, starting from the member that carries most of the change",
             "for the analyst, write the explanation from the contributions set out")
DRAFTS = {"breakdown_drafts": "movement_breakdowns"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("rp_movement_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("movement request", ident.strip().upper(),
                            "The reporting and metrics system holds no movement request with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def cells(metric_id: str, month: str) -> list:
        return [s for s in d().get("rp_series", {}).values() if s["metric_id"] == metric_id and s["month"] == month]

    def whole(r: dict) -> dict:
        m = d()["rp_metrics"][r["metric_id"]]
        money = m["unit"] == "USD"

        def fig(v: float) -> str:
            return usd(v) if money else f"{round(v):,} {m['unit']}"

        def signed(v: float) -> str:
            return ("+" if v > 0 else "-" if v < 0 else "") + fig(abs(v))

        first, second = cells(m["id"], r["first_month"]), cells(m["id"], r["second_month"])
        a, b = sum(c["value"] for c in first), sum(c["value"] for c in second)
        change = round(b - a, 2)
        pct = change / a if a else 0.0
        one, two = month_name(r["first_month"]), month_name(r["second_month"])
        rows = []
        head = f"{m['id']} {m['name']} went from {fig(a)} in {one} to {fig(b)} in {two}: {signed(change)}, {pct * 100:+.2f}%"
        flat = abs(round(pct, 6)) < FLAT
        if flat:
            rows.append(measure("DT-KM-1", "Change", "flat", f"{head}, less than 0.5% either way, so flat.", m["id"]))
        else:
            exact = ", exactly 0.5%, which is a movement" if abs(round(pct, 6)) == FLAT else ""
            rows.append(measure("DT-KM-1", "Change", "rose" if change > 0 else "fell", f"{head}{exact}.", m["id"]))

        def by(key: str) -> list:
            out: dict = {}
            for c in first:
                out[c[key]] = out.get(c[key], 0.0) - c["value"]
            for c in second:
                out[c[key]] = out.get(c[key], 0.0) + c["value"]
            return sorted(((k, round(v, 2)) for k, v in out.items()), key=lambda kv: -(kv[1] / change if change else 0))

        offsets = []
        for rule, title, key, plural_word in (("DT-KM-2", "By region", "region", "regions"),
                                              ("DT-KM-3", "By channel", "channel", "channels")):
            if flat:
                rows.append(measure(rule, title, "not worked out",
                                    f"The total change is flat, so no share of it by {key} is worked out.", m["id"]))
                continue
            parts = by(key)
            offsets += [(k, v) for k, v in parts if v * change < 0]
            listed = "; ".join(f"{k} {signed(v)}, {v / change * 100:.1f}% of the change" if v else f"{k} no change"
                               for k, v in parts)
            top, share = parts[0][0], parts[0][1] / change
            if share >= HALF:
                rows.append(measure(rule, title, "concentrated",
                                    f"By {key}, largest share first: {listed}. {top[0].upper()}{top[1:]} carries half of the "
                                    "change or more.", m["id"], top=top))
            else:
                rows.append(measure(rule, title, "spread",
                                    f"By {key}, largest share first: {listed}. No {key} carries half of the change.",
                                    m["id"]))
        if flat:
            rows.append(measure("DT-KM-4", "Offsets", "not worked out",
                                "The total change is flat, so no member moved against it.", m["id"]))
        elif offsets:
            rows.append(measure("DT-KM-4", "Offsets", "offsets",
                                f"{join(f'{k} ({signed(v)})' for k, v in offsets)} moved against the total change.",
                                m["id"], members=[k for k, _ in offsets]))
        else:
            rows.append(measure("DT-KM-4", "Offsets", "no offsets", "No region or channel moved against the total change.",
                                m["id"]))
        facts = [("metric", f"{m['id']} {m['name']}, in {m['unit']}"), ("months", f"{one} against {two}"),
                 ("asked by", named(d(), r["asked_by"])), ("asked", long_time(r["asked_at"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system states contribution, not cause: the analyst writes the explanation.")}

    @reg(app, "get", "/movement-requests/rules", "get_movement_rules", "Get the rules of a KPI movement breakdown",
         "Read the rules of a KPI movement breakdown, DT-KM-1 to DT-KM-4, each with its id, title and words: change, by "
         "region, by channel and offsets. It judges no movement.")
    def get_movement_rules():
        return listing(list(d().get("rp_movement_rules", {}).values()),
                       sentence="The rules of a KPI movement breakdown are DT-KM-1 to DT-KM-4.")

    rid_p = Path(..., description="The movement request's id, for example DTKM-201.")

    @reg(app, "get", "/movement-requests/{movement_request_id}/review", "get_movement_review",
         "Get one movement request with its breakdown worked out",
         "Read one movement request whole, in one call, with its breakdown worked out. First the request as asked: who "
         "asked, the metric, the first and the second month, when, and its status. Then, under added_by_the_company: "
         "the day of the review; the facts the reply opens with (metric, months, asked by, asked, status); and "
         "measures, one for each rule DT-KM-1 to DT-KM-4 in order, each with a standing in the words of the marks (rose, "
         "fell, flat, concentrated, spread, offsets, no offsets, not worked out), a sentence and a source. A change of "
         "exactly 0.5% is a movement. The read states contribution, not cause, and changes nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_movement_review(movement_request_id: str = rid_p):
        return whole(request_or_404(movement_request_id))

    draft_operations(app, st, path="/movement-requests/{movement_request_id}/breakdowns",
                     id_name="movement_request_id", id_example="DTKM-201",
                     record_or_404=request_or_404, review_of=whole,
                     field="breakdown_drafts", label="movement_breakdowns", what="KPI movement breakdown",
                     list_op="list_movement_breakdowns", save_op="save_movement_breakdown", for_whom="analyst",
                     marks=MARKS, proposals=PROPOSALS, item_words="a rule of the breakdown",
                     model_name="MovementBreakdown",
                     unchanged="The request is unchanged and not answered; no explanation is written and nothing is "
                               "sent.")
