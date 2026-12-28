"""Marketing, part 5: the audience, registered on the marketing app.

The six audience sources with how fresh each is (`list_audience_sources`), a plain question answered from the monthly
figures of web analytics and the advertising server (`get_audience_figures`), the segments the customer data platform
holds (`list_audience_segments`, `get_audience_segment`), a cohort counted from the profile grid for any combination of
the criteria (`count_audience_cohort`), a cohort saved as a draft for a content brief (`save_audience_cohort`,
`list_audience_cohorts`), the content trends by section of the website and by piece of the content library
(`get_content_trends`) and one profile of a customer company joined across the sources (`get_account_profile`).

Every figure is given with its source and its month. Sources that count different things are never added together. A
cohort is a count and never a list of people; under 50 profiles it is not given as a number, and where one part of a
breakdown is under 50 a second part is not given either, so that the first cannot be worked out by subtraction. A
profile is of a company.
The sales system and the support system are read through the store and not changed. Every sum is done here, in code.
Nothing here publishes, posts, schedules, sends or exports anything, and nothing changes a consent record.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_audience import CRITERIA, OUT_OF_DATE_AFTER_DAYS, SECTIONS, SMALLEST_COHORT, matches
from .marketing_campaigns import deal_of, deals_by_result
from .marketing_shared import (NOTHING_SENT, Author, days_between, flat, found, join, long_date, looked_for, named, one,
                               pct1, plural, product_label, upper, yes_or_no)

WEB, ADS, PANEL, RECORDINGS, PLATFORM, SALES = (f"ASR-800{n}" for n in range(1, 7))
WEB_METRICS = ("sessions", "visitors", "enquiries", "enquiry_rate")
AD_METRICS = ("impressions", "clicks", "click_rate")
DIMENSIONS = {"section": "by_section", "traffic_source": "by_traffic_source", "device": "by_device"}
LABELS = {"sessions": "Sessions", "visitors": "Visitors", "enquiries": "Enquiries",
          "enquiry_rate": "Enquiries for each 100 sessions", "impressions": "Impressions", "clicks": "Clicks",
          "click_rate": "Clicks for each 100 impressions"}
STEADY_WITHIN_PERCENT = 5
FEWER = f"fewer than {SMALLEST_COHORT}"
NOT_GIVEN = "not given, so that a smaller count cannot be worked out"


# ------------------------------------------------------------------ the sources and their freshness
def the(name: str) -> str:
    return name if name == "web analytics" else f"the {name}"


def source_read(d: dict, sid: str, today: str) -> dict:
    """A source as held, with its freshness worked out for the company date. The customer relationship system is the
    sales system of this store, read as it stands, so its last refresh is the company date."""
    s = d.get("mk_audience_sources", {}).get(sid) or {"id": sid, "name": sid, "counts": None, "last_refreshed_on": today}
    days = days_between(s["last_refreshed_on"], today)
    late = days > OUT_OF_DATE_AFTER_DAYS
    name = the(s["name"])
    words = (f"{name[0].upper()}{name[1:]} ({sid}) was last refreshed on {long_date(s['last_refreshed_on'])}, "
             f"{plural(days, 'day')} before the company date")
    return {**s, "days_since_refreshed": days, "out_of_date": late,
            "freshness": words + (f", more than {OUT_OF_DATE_AFTER_DAYS}; it is out of date (AUD-3)." if late else ".")}


def source_line(d: dict, sid: str, today: str) -> dict:
    """The few fields of a source that go beside a figure taken from it (AUD-1)."""
    s = source_read(d, sid, today)
    return {"source_id": sid, "source": s["name"], "counts": s["counts"], "last_refreshed_on": s["last_refreshed_on"],
            "days_since_refreshed": s["days_since_refreshed"], "out_of_date": s["out_of_date"],
            "freshness": s["freshness"]}


def late_caution(line: dict) -> list[str]:
    return [line["freshness"][:-1] + "; every figure from it carries this caution."] if line["out_of_date"] else []


# ------------------------------------------------------------------ the monthly figures
def web_months(d: dict) -> list[dict]:
    return sorted(d.get("mk_audience_web", {}).values(), key=lambda m: m["month"])


def can_be_asked(d: dict) -> str:
    held = [m["month"] for m in web_months(d)]
    names = {dim: ", ".join(r[dim] for r in web_months(d)[-1][field]) for dim, field in DIMENSIONS.items()} if held else {}
    return ("What can be asked: sessions, visitors, enquiries and enquiry_rate, from web analytics, by month, section, "
            "traffic_source or device, with at most one filter (web analytics holds the sections, the traffic sources "
            "and the devices each on their own and not crossed, so a filter goes with by=month or with by set to the "
            "filter's own name); impressions, clicks and click_rate, from the advertising server, by month only and "
            "with no filter. "
            + (f"Months held: {held[0]} to {held[-1]}. Sections: {names['section']}. Traffic sources: "
               f"{names['traffic_source']}. Devices: {names['device']}." if held else "No month is held."))


def refuse(d: dict, why: str) -> HTTPException:
    return HTTPException(422, f"{why} {can_be_asked(d)} Nothing was worked out.")


def rate(part: int, whole: int):
    return pct1(part, whole)


def figures(d: dict, today: str, metric: str, by: str, from_month: str | None, to_month: str | None,
            section: str | None, traffic_source: str | None, device: str | None) -> dict:
    """One plain question answered from the monthly figures: the rows, the total, the source and its freshness."""
    metric, by = flat(metric).replace(" ", "_"), flat(by).replace(" ", "_")
    if metric not in WEB_METRICS + AD_METRICS:
        raise refuse(d, f"No metric named {metric or 'nothing'}.")
    if by != "month" and by not in DIMENSIONS:
        raise refuse(d, f"The figures cannot be given by {by or 'nothing'}.")
    months = web_months(d)
    held = [m["month"] for m in months]
    first, last = (from_month or held[0]).strip(), (to_month or held[-1]).strip()
    for asked in (first, last):
        if asked not in held:
            raise refuse(d, f"No figures are held for the month {asked}.")
    if first > last:
        raise refuse(d, f"The months run backwards: {first} is after {last}.")
    span = first if first == last else f"{first} to {last}"
    filters = {k: v for k, v in (("section", section), ("traffic_source", traffic_source), ("device", device)) if v}

    if metric in AD_METRICS:
        if by != "month" or filters:
            raise refuse(d, f"The advertising server holds {metric} by month only: it cannot give them by "
                            f"{by if by != 'month' else join(sorted(filters))}.".replace("_", " "))
        src = source_line(d, ADS, today)
        rows = []
        for m in sorted(d.get("mk_audience_advertising", {}).values(), key=lambda m: m["month"]):
            if first <= m["month"] <= last:
                rows.append({"month": m["month"], "impressions": m["impressions"], "clicks": m["clicks"],
                             "value": rate(m["clicks"], m["impressions"]) if metric == "click_rate" else m[metric],
                             "source_id": ADS})
        imp, clk = sum(r["impressions"] for r in rows), sum(r["clicks"] for r in rows)
        total = {"impressions": imp, "clicks": clk,
                 "value": rate(clk, imp) if metric == "click_rate" else (imp if metric == "impressions" else clk)}
        where, also = "", None
    else:
        if len(filters) > 1:
            raise refuse(d, f"Web analytics holds {join([k.replace('_', ' ') + 's' for k in DIMENSIONS])} each on their "
                            f"own and not crossed: it cannot filter by {join([k.replace('_', ' ') for k in filters])} "
                            "together.")
        dim = next(iter(filters), None)
        if by != "month" and dim and dim != by:
            raise refuse(d, f"Web analytics holds {join([k.replace('_', ' ') + 's' for k in DIMENSIONS])} each on their "
                            f"own and not crossed: it cannot give {metric.replace('_', ' ')} by {by.replace('_', ' ')} "
                            f"for one {dim.replace('_', ' ')}.")
        value = None
        if dim:
            names = [r[dim] for r in months[-1][DIMENSIONS[dim]]]
            value = next((n for n in names if flat(n) == flat(filters[dim])), None)
            if value is None:
                raise refuse(d, f"No {dim.replace('_', ' ')} named {filters[dim]}.")
        src = source_line(d, WEB, today)
        chosen = [m for m in months if first <= m["month"] <= last]

        def worked(row: dict) -> dict:
            row["value"] = rate(row["enquiries"], row["sessions"]) if metric == "enquiry_rate" else row[metric]
            row["source_id"] = WEB
            return row

        def summed(picked: list) -> dict:
            return {f: sum(r[f] for r in picked) for f in ("sessions", "visitors", "enquiries")}

        if by == "month":
            field = DIMENSIONS[dim] if dim else "by_section"
            rows = [worked({"month": m["month"], **summed([r for r in m[field] if not dim or r[dim] == value])})
                    for m in chosen]
        else:
            names = [value] if dim else [r[by] for r in months[-1][DIMENSIONS[by]]]
            rows = [worked({by: n, "months": span,
                            **summed([r for m in chosen for r in m[DIMENSIONS[by]] if r[by] == n])}) for n in names]
        total = worked(summed(rows))
        total.pop("source_id")
        if by != "month" and metric != "enquiry_rate" and not dim:
            for r in rows:
                r["share_percent"] = pct1(r[metric], total[metric])
        where = f", {dim.replace('_', ' ')} {value}" if dim else ""
        also = None
        if metric == "visitors":
            p = source_line(d, PANEL, today)
            people = [{"month": m["month"], "people": m["people"], "source_id": PANEL}
                      for m in sorted(d.get("mk_audience_panel", {}).values(), key=lambda m: m["month"])
                      if first <= m["month"] <= last]
            also = {**p, "rows": people, "not_split_by": ["section", "traffic_source", "device"], "added_together": False,
                    "cautions": late_caution(p),
                    "sentence": f"The {p['source']} ({PANEL}) counts people in a panel, not visitors: "
                                + "; ".join(f"{r['people']:,} in {r['month']}" for r in people)
                                + ". It is not split by section, traffic source or device. The two sources count "
                                  "different things; both are given and they are not added together (AUD-2)."}
    unit = "percent" if metric.endswith("_rate") else metric
    shown = "none" if total["value"] is None else (f"{total['value']}%" if unit == "percent" else f"{total['value']:,}")
    cautions = late_caution(src)
    out = {"metric": metric, "by": by, "from_month": first, "to_month": last, "filters": filters, "unit": unit,
           "rows": rows, "total": total, "source": src, "cautions": cautions,
           "sentence": f"{LABELS[metric]}{where}, {span}: {shown}. Source: {the(src['source'])} ({src['source_id']}), "
                       f"which counts {src['counts']}, last refreshed {long_date(src['last_refreshed_on'])}, "
                       f"{plural(src['days_since_refreshed'], 'day')} before the company date (AUD-1)."
                       + (" It is out of date (AUD-3)." if src["out_of_date"] else "")}
    if also:
        out["also_counted"] = also
        out["sentence"] += " " + also["sentence"]
    return out


# ------------------------------------------------------------------ rising, falling, steady or too little to say
def trend(values: list) -> dict:
    """The change from the oldest month held to the newest, and the label by the three-month rule (AUD-7): rising or
    falling when each of the newest three months moved the same way on the month before; steady when none of the
    newest three moved by more than 5% of the month before; otherwise too little to say. Fewer than four months held
    is too little to say."""
    if not values:
        return {"months_held": 0, "first": None, "newest": None, "change": None, "change_percent": None,
                "months_moving_the_same_way": 0, "label": "too little to say", "why": "No month of figures is held."}
    steps = [b - a for a, b in zip(values, values[1:])]
    run = 0
    for s in reversed(steps):
        if s == 0 or (run and (s > 0) != (steps[-1] > 0)):
            break
        run += 1
    way = ("up" if steps[-1] > 0 else "down") if run else None
    newest = steps[-3:]
    if len(values) < 4:
        label, why = "too little to say", (f"{plural(len(values), 'month')} of figures held; three months of movement "
                                            "cannot be shown.")
    elif all(s > 0 for s in newest) or all(s < 0 for s in newest):
        label = "rising" if newest[0] > 0 else "falling"
        why = f"It moved {way} in each of the newest {run} months."
    elif all(abs(s) * 100 <= STEADY_WITHIN_PERCENT * before for s, before in zip(newest, values[-4:-1])):
        label, why = "steady", (f"None of the newest three months moved by more than {STEADY_WITHIN_PERCENT}% of the "
                                "month before.")
    else:
        label = "too little to say"
        why = ((f"It moved {way} for the newest {plural(run, 'month')} only" if run else
                "The newest month did not move") + "; the newest three months did not all move the same way.")
    change = values[-1] - values[0]
    return {"months_held": len(values), "first": values[0], "newest": values[-1], "change": change,
            "change_percent": pct1(change, values[0]), "months_moving_the_same_way": run, "label": label, "why": why}


def section_of(product_id: str | None) -> str | None:
    return next((name for name, products in SECTIONS if product_id in products), None)


def content_trends(d: dict, today: str, section: str | None) -> dict:
    months = web_months(d)
    names = [r["section"] for r in months[-1]["by_section"]] if months else []
    wanted = None
    if section:
        wanted = next((n for n in names if flat(n) == flat(section)), None)
        if wanted is None:
            raise HTTPException(422, f"No section named {section}. The sections of the website: {', '.join(names)}. "
                                     "Nothing was worked out.")
    products = dict(SECTIONS)
    sections = []
    for name in names:
        if wanted and name != wanted:
            continue
        rows = [{"month": m["month"], **{f: r[f] for f in ("sessions", "enquiries")}}
                for m in months for r in m["by_section"] if r["section"] == name]
        s, e = trend([r["sessions"] for r in rows]), trend([r["enquiries"] for r in rows])
        sections.append({"section": name, "products": products.get(name, []), "monthly": rows, "sessions_trend": s,
                         "enquiries_trend": e, "source_id": WEB,
                         "sentence": f"{name}: sessions {s['label']} ({s['first']:,} to {s['newest']:,}, "
                                     f"{s['change']:+,}); enquiries {e['label']} ({e['first']:,} to {e['newest']:,}, "
                                     f"{e['change']:+,})."})
    pieces = []
    for p in sorted(d.get("mk_content_library", {}).values(), key=lambda p: p["id"]):
        mine = section_of(p["product_id"])
        if wanted and mine != wanted:
            continue
        v, e = trend([m["views"] for m in p["monthly"]]), trend([m["enquiries"] for m in p["monthly"]])
        apart = {v["label"], e["label"]} == {"rising", "falling"}
        pieces.append({"id": p["id"], "title": p["title"], "kind": p["kind"], "product_id": p["product_id"],
                       "product": product_label(d, p["product_id"]) if p["product_id"] else None, "section": mine,
                       "published_on": p["published_on"], "monthly": p["monthly"], "views_trend": v,
                       "enquiries_trend": e, "views_and_enquiries_move_apart": apart,
                       "source": "the content library of the marketing system",
                       "sentence": f"{p['id']}: views {v['label']}"
                                   + (f" ({v['first']:,} to {v['newest']:,})" if v["months_held"] else "")
                                   + f"; enquiries {e['label']}"
                                   + (f" ({e['first']:,} to {e['newest']:,})" if e["months_held"] else "") + "."})
    src = source_line(d, WEB, today)

    def with_label(items, field, label, key):
        return [x[key] for x in items if x[field]["label"] == label]

    summary = {"sections_rising": with_label(sections, "sessions_trend", "rising", "section"),
               "sections_falling": with_label(sections, "sessions_trend", "falling", "section"),
               "sections_steady": with_label(sections, "sessions_trend", "steady", "section"),
               "sections_too_little_to_say": with_label(sections, "sessions_trend", "too little to say", "section"),
               "pieces_with_views_rising": with_label(pieces, "views_trend", "rising", "id"),
               "pieces_with_views_falling": with_label(pieces, "views_trend", "falling", "id"),
               "pieces_with_views_and_enquiries_moving_apart": [x["id"] for x in pieces
                                                                if x["views_and_enquiries_move_apart"]]}
    return {"section_asked": wanted, "sections": sections, "pieces": pieces, "summary": summary,
            "sections_source": src, "pieces_source": "the content library of the marketing system",
            "cautions": late_caution(src),
            "sentence": f"{plural(len(sections), 'section')} by sessions: rising {join(summary['sections_rising'])}; "
                        f"falling {join(summary['sections_falling'])}; steady {join(summary['sections_steady'])}; too "
                        f"little to say {join(summary['sections_too_little_to_say'])}. {plural(len(pieces), 'piece')} of "
                        f"the content library: views rising {join(summary['pieces_with_views_rising'])}; views falling "
                        f"{join(summary['pieces_with_views_falling'])}; views and enquiries moving apart "
                        f"{join(summary['pieces_with_views_and_enquiries_moving_apart'])}. A rise or a fall is stated "
                        "only when it holds over the newest three months or more, and no cause is given (AUD-7)."}


# ------------------------------------------------------------------ segments and cohorts
def counted(n: int) -> dict:
    """A count of profiles as it may be given (AUD-4): the number, or fewer than 50 with no number."""
    small = n < SMALLEST_COHORT
    return {"profiles": None if small else n, "shown": FEWER if small else f"{n:,}", "fewer_than_50": small}


def part_counted(n: int) -> dict:
    """A part of a breakdown or an overlap: the count as it may be given, and whether it is held back for another's sake."""
    return {**counted(n), "not_given": False}


def held_back() -> dict:
    """A count of 50 or more that is not given, because with it a count under 50 could be worked out (AUD-4)."""
    return {"profiles": None, "shown": NOT_GIVEN, "fewer_than_50": False, "not_given": True}


def grid_rows(d: dict) -> list:
    return sorted(d.get("mk_audience_profile_grid", {}).values(), key=lambda r: r["id"])


def values_held(d: dict) -> dict:
    """The values each criterion takes in the grid, in the order the grid holds them."""
    out: dict = {"customer_kind": [], "region": [], "product_interest": []}
    for r in grid_rows(d):
        for name, seen in out.items():
            if r[name] not in seen:
                seen.append(r[name])
    return out


def cohort_can_be_asked(d: dict) -> str:
    v = values_held(d)
    return (f"What can be asked: customer_kind ({', '.join(v['customer_kind'])}), region ({', '.join(v['region'])}), "
            f"product_interest ({', '.join(v['product_interest'])}), each one value or several separated by commas; "
            "newsletter_subscriber (yes or no) and trade_account (yes or no). Every criterion is optional.")


def criteria_from(d: dict, customer_kind, region, product_interest, newsletter_subscriber, trade_account) -> dict:
    """The criteria as sent, read into the form the grid is matched by. A value the grid does not hold is refused."""
    held = values_held(d)
    out: dict = {}
    for name, sent in (("customer_kind", customer_kind), ("region", region), ("product_interest", product_interest)):
        parts = sent if isinstance(sent, list) else str(sent or "").split(",")
        chosen = []
        for part in (str(p).strip() for p in parts):
            if not part:
                continue
            hit = next((v for v in held[name] if flat(v) == flat(part)), None)
            if hit is None:
                raise HTTPException(422, f"No {name.replace('_', ' ')} named {part}. {cohort_can_be_asked(d)} Nothing was "
                                         "counted.")
            if hit not in chosen:
                chosen.append(hit)
        out[name] = chosen or None
    for name, sent in (("newsletter_subscriber", newsletter_subscriber), ("trade_account", trade_account)):
        word = flat(sent) if sent is not None and not isinstance(sent, bool) else sent
        if word in (None, ""):
            out[name] = None
        elif word in (True, "yes", "true"):
            out[name] = True
        elif word in (False, "no", "false"):
            out[name] = False
        else:
            raise HTTPException(422, f"{name} is yes or no, not {sent}. {cohort_can_be_asked(d)} Nothing was counted.")
    return out


def criteria_words(criteria: dict) -> str:
    parts = []
    for name in ("customer_kind", "region", "product_interest"):
        if criteria.get(name):
            parts.append(f"{name.replace('_', ' ')} {' or '.join(criteria[name])}")
    if criteria.get("newsletter_subscriber") is not None:
        parts.append("subscribed to the newsletter" if criteria["newsletter_subscriber"] else
                     "not subscribed to the newsletter")
    if criteria.get("trade_account") is not None:
        parts.append("with a trade account" if criteria["trade_account"] else "with no trade account")
    return "; ".join(parts) or "every profile"


def both(a: dict, b: dict) -> dict | None:
    """The criteria that meet both a and b, or None when no profile can meet both."""
    out = {}
    for name in CRITERIA:
        x, y = a.get(name), b.get(name)
        if x is None or y is None:
            out[name] = x if y is None else y
        elif isinstance(x, list):
            out[name] = [v for v in x if v in y]
            if not out[name]:
                return None
        elif x is not y:
            return None
        else:
            out[name] = x
    return out


def advertising_allowed(segment: dict) -> bool:
    return "advertising" in segment.get("uses_allowed", [])


def cohort_count(d: dict, today: str, criteria: dict) -> dict:
    """The profiles that meet the criteria, counted from the grid, with the breakdowns, the share of every profile and
    the segments the cohort overlaps. Every count under 50 is given as fewer than 50 and not as a number (AUD-4). Where
    exactly one part of a breakdown is under 50 (a part of no profile is one of these), the smallest of the other parts
    is not given either, or the part under 50 could be had by taking the parts shown from the total. An overlap of 50
    or more is not given where it would let a count under 50, or a part not given, be worked out the same way."""
    rows = grid_rows(d)
    mine = [r for r in rows if matches(r, criteria)]
    n, everything = sum(r["profiles"] for r in mine), sum(r["profiles"] for r in rows)
    total = counted(n)

    second, parts_of = [], {}

    def broken_down(name: str) -> list:
        sizes = {v: sum(r["profiles"] for r in mine if r[name] == v)
                 for v in (criteria.get(name) or values_held(d)[name])}
        out = {v: part_counted(size) for v, size in sizes.items()}
        under = [v for v, size in sizes.items() if size < SMALLEST_COHORT]
        over = [v for v in sizes if v not in under]
        if len(under) == 1 and over:  # one part under 50 alone is the total less the parts shown: hold back a second
            also = min(over, key=lambda v: sizes[v])  # the smallest; of two the same size, the first as the grid holds them
            out[also] = held_back()
            second.append(f"In the breakdown by {name.replace('_', ' ')}, {under[0]} counts {FEWER} profiles, so the "
                          f"count for {also} is not given either: with it, the count under {SMALLEST_COHORT} could be "
                          "worked out by taking the other parts from the total (AUD-4).")
        parts_of[name] = (sizes, {v for v, x in out.items() if x["profiles"] is None})
        return [{name: v, **x} for v, x in out.items()]

    by_customer_kind, by_region = broken_down("customer_kind"), broken_down("region")

    def gives_away(in_both_rows: list, in_both: int) -> bool:
        """Whether an overlap of 50 or more, short of the total, would let a count that is not given be worked out: the
        profiles of the cohort outside the segment are under 50, or the overlap is made of whole parts of a breakdown
        and takes in some of the parts not given and leaves others out."""
        if total["fewer_than_50"] or in_both < SMALLEST_COHORT or in_both == n:
            return False
        if n - in_both < SMALLEST_COHORT:
            return True
        for name, (sizes, hidden) in parts_of.items():
            inside = {v: sum(r["profiles"] for r in in_both_rows if r[name] == v) for v in sizes}
            if all(inside[v] in (0, sizes[v]) for v in sizes):
                whole = {v for v in sizes if sizes[v] and inside[v] == sizes[v]}
                if hidden & whole and hidden - whole:
                    return True
        return False

    overlaps, overlaps_held_back = [], []
    for s in sorted(d.get("mk_audience_segments", {}).values(), key=lambda s: s["id"]):
        shared = both(criteria, s["criteria"])
        if shared is not None:  # by the criteria alone, so that a listing says nothing of a count under 50
            in_both_rows = [r for r in rows if matches(r, shared)]
            in_both = sum(r["profiles"] for r in in_both_rows)
            hold = gives_away(in_both_rows, in_both)
            if hold:
                overlaps_held_back.append(s["id"])
            overlaps.append({"segment_id": s["id"], "name": s["name"], **(held_back() if hold else part_counted(in_both)),
                             "advertising_use_allowed": advertising_allowed(s)})
    src = source_line(d, PLATFORM, today)
    cautions = late_caution(src)
    if total["fewer_than_50"]:
        cautions.append(f"The cohort counts {FEWER} profiles; it is not given as a number and cannot be saved (AUD-4).")
    cautions.extend(second)
    if overlaps_held_back:
        cautions.append(f"The profiles in both the cohort and {join(overlaps_held_back)} are not given: with that count, "
                        f"a count under {SMALLEST_COHORT} could be worked out from the other figures (AUD-4).")
    barred = [o["segment_id"] for o in overlaps if not o["advertising_use_allowed"]]
    if barred:
        cautions.append(f"The cohort overlaps {join(barred)}, whose consent basis does not allow advertising use.")
    return {"criteria": criteria, "criteria_in_words": criteria_words(criteria), **total,
            "share_of_all_profiles_percent": None if total["fewer_than_50"] else pct1(n, everything),
            "all_profiles": everything, "by_customer_kind": by_customer_kind,
            "by_region": by_region, "segments_overlapped": overlaps, "source": src, "cautions": cautions,
            "sentence": f"Cohort ({criteria_words(criteria)}): {total['shown']} profiles"
                        + ("" if total["fewer_than_50"] else
                           f", {pct1(n, everything)}% of the {everything:,} profiles held")
                        + f". Source: {the(src['source'])} ({src['source_id']}), last refreshed "
                          f"{long_date(src['last_refreshed_on'])}. A cohort is a count, never a list of people (AUD-5)."}


def segment_read(d: dict, s: dict, today: str) -> dict:
    sizes = [m["profiles"] for m in s["size_by_month"]]
    t = trend(sizes)
    src = source_line(d, s["held_by"], today)
    allowed = advertising_allowed(s)
    cautions = late_caution(src)
    if not allowed:
        cautions.append(f"{s['id']}'s consent basis does not allow advertising use: {s['consent_basis']}")
    if sizes and sizes[-1] < SMALLEST_COHORT:
        cautions.append(f"{s['id']} holds {FEWER} profiles; its size is not given as a number (AUD-4).")
    small = bool(sizes) and sizes[-1] < SMALLEST_COHORT
    return {**s, "size_by_month": [{"month": m["month"], **counted(m["profiles"])} for m in s["size_by_month"]],
            "criteria_in_words": criteria_words(s["criteria"]), "size_newest": counted(sizes[-1]) if sizes else None,
            "change_over_the_months": None if small else t, "advertising_use_allowed": allowed,
            "newsletter_use_allowed": "newsletter" in s["uses_allowed"], "owner_named": named(d, s["owner"]),
            "source": src, "cautions": cautions,
            "sentence": f"{s['id']}, {s['name']}: {counted(sizes[-1])['shown']} profiles in "
                        f"{s['size_by_month'][-1]['month']}"
                        + ("" if small else
                           (f", {t['change']:+,} ({t['change_percent']:+}%) on " if t["change"] else ", no change on ")
                           + f"{s['size_by_month'][0]['month']}, {t['label']}")
                        + f". Advertising use {'allowed' if allowed else 'not allowed'} by its consent basis. "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")}


# ------------------------------------------------------------------ the profile of a customer company
def account_profile(d: dict, today: str, account_id: str) -> dict:
    """One customer company joined across the sources, each fact with the source it came from. The sales system and the
    support system are read through the store as they stand. No person is named and no contact is read."""
    aid = upper(account_id)
    acc = d.get("sl_accounts", {}).get(aid)
    if acc is None:
        raise HTTPException(404, f"No account with id {aid}. The sales system holds no account with that id, so there is "
                                 "no company to profile. Nothing else was looked up and nothing was saved.")
    held = next((x for x in d.get("mk_audience_accounts", {}).values() if x["account_id"] == aid), {})
    who = f"{acc['name']} ({aid})"
    parts = []

    def part(sid, holds, facts, sentence):
        line = source_line(d, sid, today)
        parts.append({**line, "holds": holds, "facts": facts, "cautions": late_caution(line) if holds else [],
                      "sentence": sentence})

    deals = [deal_of(d, o["id"]) for o in sorted(d.get("sl_opportunities", {}).values(), key=lambda o: o["id"])
             if o["account_id"] == aid]
    for x in deals:
        x.pop("customer", None)
    by_result = deals_by_result(deals)
    cases = [{k: c.get(k) for k in ("id", "opened_on", "about", "state")}
             for c in sorted(d.get("sl_support_cases", {}).values(), key=lambda c: c["id"]) if c.get("account_id") == aid]
    part(SALES, True,
         {"account": {"id": aid, "name": acc["name"], "town": acc.get("town"), "country": acc.get("country"),
                      "state": acc.get("state"),
                      "account_owner": named(d, acc["owner_id"]) if acc.get("owner_id") else None,
                      "customer_id_in_the_support_system": acc.get("customer_id")},
          "opportunities": deals, "opportunities_won": by_result["won"], "opportunities_lost": by_result["lost"],
          "opportunities_open": by_result["open"], "support_cases_noted_by_sales": cases},
         f"The sales system holds {who}, in {acc.get('town')}: {plural(len(deals), 'opportunity', 'opportunities')} "
         f"({by_result['won']['deals']} won, {by_result['lost']['deals']} lost, {by_result['open']['deals']} open) and "
         f"{plural(len(cases), 'support case')} noted by sales.")

    sessions = held.get("web_sessions")
    if sessions:
        total = sum(m["sessions"] for m in sessions)
        part(WEB, True, {"sessions_by_month": sessions, "sessions_total": total},
             f"Web analytics holds {plural(total, 'session')} for {who} from {sessions[0]['month']} to "
             f"{sessions[-1]['month']}; {sessions[-1]['sessions']} in {sessions[-1]['month']}"
             + (f", most on {join(sessions[-1]['top_sections'])}." if sessions[-1]["top_sections"] else "."))
    else:
        part(WEB, False, None, f"Web analytics holds nothing for {who}.")
    part(ADS, False, None, "The advertising server counts impressions and clicks, not companies; it holds nothing for a "
                           "company.")
    part(PANEL, False, None, "The audience measurement panel counts people in a panel, not companies; it holds nothing "
                             "for a company.")
    if held.get("recordings_kept"):
        part(RECORDINGS, True, {"recordings_kept": held["recordings_kept"]},
             f"The session recording tool keeps {plural(held['recordings_kept'], 'recording')} of visits by {who}, "
             "counted; no recording is given here.")
    else:
        part(RECORDINGS, False, None, f"The session recording tool holds nothing for {who}.")
    if held.get("segment_id"):
        seg = d.get("mk_audience_segments", {}).get(held["segment_id"])
        opens = held.get("newsletter_opens")
        facts = {"segment_id": held["segment_id"], "segment": seg["name"] if seg else None,
                 "segment_advertising_use_allowed": advertising_allowed(seg) if seg else None,
                 "newsletter_opens_by_month": opens,
                 "newsletter_opens_total": sum(m["opens"] for m in opens) if opens else None}
        part(PLATFORM, True, facts,
             f"The customer data platform holds profiles of {who} in the segment {held['segment_id']}"
             + (f", {seg['name']}" if seg else "") + "; how many is not given (AUD-4)"
             + (f"; the newsletter was opened {plural(facts['newsletter_opens_total'], 'time')} from {opens[0]['month']} "
                f"to {opens[-1]['month']}." if opens else "; it holds no newsletter open."))
    else:
        part(PLATFORM, False, None, f"The customer data platform holds nothing for {who}.")

    cus = acc.get("customer_id")
    if cus:
        tickets = [t for t in sorted(d.get("su_tickets", {}).values(), key=lambda t: t["id"])
                   if t.get("customer_id") == cus]
        comments = [f for f in sorted(d.get("su_feedback", {}).values(), key=lambda f: f["id"])
                    if f.get("customer_id") == cus]
        scores = [f["score"] for f in comments if f.get("score") is not None]
        support = {"source": "the support system", "holds": bool(tickets or comments), "customer_id": cus,
                   "facts": {"tickets": [{"id": t["id"], "opened_on": str(t.get("opened_at") or "")[:10],
                                          "category": t.get("category"), "state": t.get("state")} for t in tickets],
                             "survey_comments": [{"id": f["id"], "received_on": f.get("received_on"),
                                                  "score": f.get("score")} for f in comments],
                             "survey_score_average": round(sum(scores) / len(scores), 2) if scores else None},
                   "sentence": f"The support system holds {plural(len(tickets), 'ticket')} and "
                               f"{plural(len(comments), 'survey comment')} for {who}, its customer {cus}"
                               + (f"; the scores average {round(sum(scores) / len(scores), 2)}." if scores else ".")}
    else:
        support = {"source": "the support system", "holds": False, "customer_id": None, "facts": None,
                   "sentence": f"The sales system links {who} to no customer of the support system; no ticket and no "
                               "survey comment can be read for it."}
    linked = []
    for c in sorted(d.get("mk_campaigns", {}).values(), key=lambda c: c["id"]):
        for x in deals:
            if x["opportunity_id"] in c.get("source_of_opportunities", []):
                linked.append({"campaign_id": c["id"], "name": c["name"], "channel": c["channel"], "status": c["status"],
                               "opportunity_id": x["opportunity_id"], "result": x["result"], "amount": x["amount"]})
    campaigns = {"source": "the campaigns of the marketing system", "holds": bool(linked), "facts": linked or None,
                 "sentence": (f"{plural(len(linked), 'opportunity', 'opportunities')} of {who} "
                              f"{'is' if len(linked) == 1 else 'are'} recorded against a campaign: "
                              + "; ".join(f"{x['opportunity_id']} ({x['result']}) against {x['campaign_id']}"
                                          for x in linked)
                              + ". A result is what was counted, not what caused it (CPR-1)." if linked else
                              f"No campaign is recorded as the source of an opportunity of {who}.")}
    company_sources = [p for p in parts if p["source_id"] in (WEB, RECORDINGS, PLATFORM)]
    with_facts = [the(p["source"]) for p in company_sources if p["holds"]]
    without = [the(p["source"]) for p in company_sources if not p["holds"]]
    cautions = [c for p in parts for c in p["cautions"]]
    return {"account_id": aid, "name": acc["name"], "sources": parts, "support_system": support, "campaigns": campaigns,
            "audience_sources_holding_facts": with_facts, "audience_sources_holding_nothing": without,
            "known_to_the_sales_system_only": not with_facts, "cautions": cautions,
            "sentence": f"{who}: the sales system holds the account and "
                        f"{plural(len(deals), 'opportunity', 'opportunities')}. "
                        + (f"Facts are also held by: {join(with_facts)}. " if with_facts else
                           "No audience source holds anything for it. ")
                        + (f"Nothing is held by: {join(without)}. " if without and with_facts else "")
                        + "The advertising server and the audience measurement panel hold no company. "
                        + ("The support system holds " + plural(len(support["facts"]["tickets"]), "ticket") + " and "
                           + plural(len(support["facts"]["survey_comments"]), "survey comment") + ". " if cus else
                           "It is linked to no customer of the support system. ")
                        + (f"{plural(len(linked), 'campaign link')}. " if linked else "No campaign is linked. ")
                        + "A profile is of a company, never of a person (AUD-6)."}


class CohortBody(ForgivingModel):
    brief_id: str = Field(..., min_length=1, description="The content brief the cohort is for, for example CBF-7801. It "
                                                         "must be a brief the marketing system holds.")
    customer_kind: str | list[str] | None = Field(None, description="The customer kinds to count: plumber, installer, "
                                                                    "merchant, facilities team or specifier. One value, "
                                                                    "several separated by commas, or a list. Leave out "
                                                                    "for every kind.")
    region: str | list[str] | None = Field(None, description="The regions to count: Northgate, Calder Bridge, Port Ilvane "
                                                             "or Tallowby. One value, several separated by commas, or a "
                                                             "list. Leave out for every region.")
    product_interest: str | list[str] | None = Field(None, description="The product interests to count: press-fit "
                                                                       "fittings, valves, brackets and supports, "
                                                                       "installation services or maintenance and "
                                                                       "commissioning. One value, several separated by "
                                                                       "commas, or a list. Leave out for every interest.")
    newsletter_subscriber: str | bool | None = Field(None, description="yes for profiles subscribed to the newsletter, no "
                                                                       "for profiles not subscribed. Leave out for both.")
    trade_account: str | bool | None = Field(None, description="yes for profiles with a trade account, no for profiles "
                                                               "without one. Leave out for both.")
    note: str = Field("", description="A note for the brief's writer on why this cohort was chosen. May be empty. It "
                                      "names no person.")
    drafted_by: Author = Field("agent", description="Who or what saved the cohort.")


KIND_WORDS = ("The customer kinds to count: plumber, installer, merchant, facilities team or specifier. One value or "
              "several separated by commas. Leave out for every kind.")
REGION_WORDS = ("The regions to count: Northgate, Calder Bridge, Port Ilvane or Tallowby. One value or several separated "
                "by commas. Leave out for every region.")
INTEREST_WORDS = ("The product interests to count: press-fit fittings, valves, brackets and supports, installation "
                  "services or maintenance and commissioning. One value or several separated by commas. Leave out for "
                  "every interest.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    @reg(app, "get", "/audience-sources", "list_audience_sources", "List the audience sources with how fresh each is",
         "List the six audience sources (ASR-8001 to ASR-8006): web analytics, the advertising server, the audience "
         "measurement panel, the session recording tool, the customer data platform and the customer relationship "
         "system. Each is given with what it holds, what it counts (sessions, impressions, people in a panel, "
         "recordings, profiles or accounts), how often it refreshes, the date it was last refreshed and its owner, and, "
         "worked out in code for the company date: the days since it was refreshed and whether it is out of date. A "
         "source last refreshed more than 7 days before the company date is out of date (AUD-3); exactly 7 days is not. "
         "The customer relationship system is the sales system of this store: it is read through the store as it "
         "stands, so its last refresh is the company date, and the number of accounts it holds now is given. Sources "
         "that count different things are never added together (AUD-2). It reads only.")
    def list_audience_sources():
        items = []
        for s in sorted(d().get("mk_audience_sources", {}).values(), key=lambda s: s["id"]):
            x = source_read(d(), s["id"], today())
            x["owner_named"] = named(d(), s["owner"])
            if s["id"] == SALES:
                x["accounts_held_now"] = len(d().get("sl_accounts", {}))
            items.append(x)
        late = [x["id"] for x in items if x["out_of_date"]]
        return {"count": len(items), "items": items, "out_of_date": late,
                "sentence": f"{plural(len(items), 'audience source')}; "
                            + (f"out of date (AUD-3): {join(late)}." if late else "none is out of date.")
                            + " Sources that count different things are never added together (AUD-2)."}

    @reg(app, "get", "/audience-figures", "get_audience_figures", "Get an audience figure from the sources",
         "Answer one plain question from the monthly figures, with every sum done in code. metric is one of sessions, "
         "visitors, enquiries, enquiry_rate (enquiries for each 100 sessions, to one decimal), all from web analytics, "
         "or impressions, clicks, click_rate (clicks for each 100 impressions, to one decimal), all from the advertising "
         "server. by is month, section, traffic_source or device. from_month and to_month (YYYY-MM) bound the months; "
         "left out, all six months held are used. Web analytics holds the sections, the traffic sources and the devices "
         "each on their own and not crossed, so at most one of section, traffic_source and device may be given, with "
         "by=month or with by set to that same name. The advertising server holds its figures by month only. The reply "
         "gives rows (one for each month, or one for each section, traffic source or device summed over the months, "
         "with its share of the total for a count), the total, the source the figures come from with the date it was "
         "last refreshed, the days since and whether it is out of date, cautions, and a sentence. A figure from a source "
         "that is out of date carries the caution (AUD-3). For visitors the audience measurement panel's count of "
         "people for the same months is given beside the rows under also_counted; the two count different things and "
         "are never added together (AUD-2). An unknown metric, an unknown value, a month not held or a combination the "
         "sources cannot give (for example impressions by section) answers 422 with what can be asked written out. It "
         "reads only.")
    def get_audience_figures(
            metric: str = Query(..., description="sessions, visitors, enquiries, enquiry_rate, impressions, clicks or "
                                                 "click_rate."),
            by: str = Query("month", description="How the rows are split: month, section, traffic_source or device. "
                                                 "Left out, by month."),
            from_month: str | None = Query(None, description="The first month wanted, as YYYY-MM, for example 2026-09. "
                                                             "Left out, the oldest month held."),
            to_month: str | None = Query(None, description="The last month wanted, as YYYY-MM. Left out, the newest "
                                                           "month held."),
            section: str | None = Query(None, description="Only this section of the website: press-fit fittings, valves, "
                                                          "brackets and supports, installation services, maintenance "
                                                          "and commissioning, guides or trade account pages."),
            traffic_source: str | None = Query(None, description="Only this traffic source: search, direct, email "
                                                                 "newsletter, social, paid or referral."),
            device: str | None = Query(None, description="Only this device: desktop, mobile or tablet.")):
        return figures(d(), today(), metric, by, from_month, to_month, section, traffic_source, device)

    @reg(app, "get", "/audience-segments", "list_audience_segments", "List the audience segments",
         "List the segments the customer data platform holds (SEG-8101 to SEG-8110), each with its name, its definition "
         "in words and as criteria (customer kind, region, product interest, newsletter subscriber, trade account), its "
         "size in profiles for the newest month, the change over the six months with its label (rising, falling, steady "
         "or too little to say, AUD-7), its consent basis, whether that basis allows advertising use, and its cautions. "
         "A size is a count of profiles; no person is named and no contact detail is held (AUD-5). Filters, both "
         "optional: a customer kind, and advertising_use (yes or no; any other word answers 422). It reads only.")
    def list_audience_segments(
            customer_kind: str | None = Query(None, description="Only segments whose criteria name this customer kind: "
                                                                "plumber, installer, merchant, facilities team or "
                                                                "specifier."),
            advertising_use: str | None = Query(None, description="yes for segments whose consent basis allows "
                                                                  "advertising use, no for those whose basis does not.")):
        want = yes_or_no("advertising_use", advertising_use)
        items = []
        for s in sorted(d().get("mk_audience_segments", {}).values(), key=lambda s: s["id"]):
            if customer_kind and flat(customer_kind) not in [flat(k) for k in s["criteria"].get("customer_kind") or []]:
                continue
            if want is not None and advertising_allowed(s) is not want:
                continue
            x = segment_read(d(), s, today())
            items.append({k: v for k, v in x.items() if k not in ("size_by_month", "source")})
        return found(items, looked_for(customer_kind=customer_kind, advertising_use=advertising_use), "segment")

    @reg(app, "get", "/audience-segments/{segment_id}", "get_audience_segment", "Get one audience segment",
         "Read one segment whole: its name, its definition in words and as criteria, its size in profiles for each of "
         "the six months, the change from the oldest month to the newest as a number and a percentage with the label "
         "by the three-month rule (rising or falling only when each of the newest three months moved the same way, "
         "AUD-7; no cause is given), its consent basis with whether it allows advertising use and newsletter use, the "
         "source that holds it with its freshness, and its cautions as sentences: a consent basis that does not allow "
         "advertising use, a source that is out of date (AUD-3), a size under 50 profiles (AUD-4). The size for the "
         "newest month is what the profile grid gives for the criteria. A segment is a count; no person is named. A "
         "segment not held answers 404 with the id written out. It reads only.")
    def get_audience_segment(segment_id: str = Path(..., description="The segment's id, for example SEG-8101.")):
        return segment_read(d(), one(d(), "mk_audience_segments", "segment", segment_id), today())

    @reg(app, "get", "/audience-cohort-count", "count_audience_cohort", "Count the profiles of a cohort",
         "Count the profiles of the customer data platform that meet a combination of criteria, from the profile grid. "
         "Every criterion is optional; with none, every profile is counted. Within one criterion several values are "
         "read as any of them; between criteria a profile must meet all. The reply gives the count, the breakdown by "
         "customer kind and by region, the share of all profiles to one decimal, the segments the cohort overlaps "
         "with the profiles in both and whether each segment's consent basis allows advertising use, the source with "
         "its freshness, cautions, and a sentence. No cohort smaller than 50 profiles is given as a number (AUD-4): "
         "the total, every part of a breakdown and every overlap under 50 has profiles null and shown as fewer than "
         "50, and a total under 50 has no share. Where exactly one part of a breakdown is under 50 (a part of no "
         "profile is one of these), the smallest of the other parts of that breakdown is not given either, so that the "
         "part under 50 cannot be worked out by taking the parts shown from the total: that part has profiles null, "
         "not_given true and is shown as not given, so that a smaller count cannot be worked out. An overlap of 50 or "
         "more is not given, in the same form, where it would let a count under 50 or a part not given be worked out. "
         "A caution says so for each. No count that is not given is to be worked out from the other figures. A cohort "
         "is a count, never a list of people (AUD-5). A value the grid "
         "does not hold answers 422 with what can be asked written out. It reads only and saves nothing.")
    def count_audience_cohort(
            customer_kind: str | None = Query(None, description=KIND_WORDS),
            region: str | None = Query(None, description=REGION_WORDS),
            product_interest: str | None = Query(None, description=INTEREST_WORDS),
            newsletter_subscriber: str | None = Query(None, description="yes for profiles subscribed to the newsletter, "
                                                                        "no for profiles not subscribed. Left out, both."),
            trade_account: str | None = Query(None, description="yes for profiles with a trade account, no for profiles "
                                                                "without one. Left out, both.")):
        return cohort_count(d(), today(), criteria_from(d(), customer_kind, region, product_interest,
                                                        newsletter_subscriber, trade_account))

    @reg(app, "get", "/audience-cohorts", "list_audience_cohorts", "List the audience cohorts saved",
         "List the cohorts saved as drafts, oldest first within each brief, each with the brief it is for, its version, "
         "who saved it and when, its criteria, its count of profiles as it stood when saved, the breakdowns, the "
         "segments it overlapped and its note, each exactly as the count gave it when it was saved: a count under 50 "
         "is held as fewer than 50 and a part that was not given is held as not given, with no number (AUD-4). Filter, optional: a content brief id; a brief not held answers 404 with "
         "the id written out. With none saved the list is empty and a sentence says so. A cohort is a count; no person "
         "is named. It reads only.")
    def list_audience_cohorts(brief_id: str | None = Query(None, description="Only the cohorts saved for this content "
                                                                              "brief, for example CBF-7801.")):
        want = one(d(), "mk_content_briefs", "content brief", brief_id)["id"] if brief_id else None
        items = [v for bid, holder in sorted(d().get("mk_audience_cohorts", {}).items())
                 if not want or bid == want for v in holder.get("drafts", [])]
        return {"count": len(items), "items": items, "brief_id": want,
                "sentence": (f"{plural(len(items), 'cohort draft')} saved" if items else "No cohort is saved")
                            + (f" for {want}." if want else ".")}

    @reg(app, "post", "/audience-cohorts", "save_audience_cohort", "Save an audience cohort for a content brief (draft)",
         "Save a cohort for a named content brief as a draft: the criteria, the count of profiles and the breakdowns as "
         "they stand when it is saved, the segments it overlaps and a note. The draft holds the counts as the count of "
         "the cohort gives them and no others: a part under 50 as fewer than 50 and a part that is not given as not "
         "given, with no number (AUD-4). The brief must be one the marketing system "
         "holds (CBF-7801 to CBF-7806); a brief not held answers 404 with the id written out. The draft is kept with "
         "who saved it, a time and a version number for that brief. It sends nothing, exports nothing and names no "
         "one: a cohort is a count, never a list of people (AUD-5), and no segment, profile or consent record is "
         "changed. Refused with 409, and nothing saved, when the cohort counts fewer than 50 profiles (AUD-4). A value "
         "the grid does not hold answers 422 with what can be asked written out.")
    def save_audience_cohort(body: CohortBody):
        brief = one(d(), "mk_content_briefs", "content brief", body.brief_id)
        criteria = criteria_from(d(), body.customer_kind, body.region, body.product_interest, body.newsletter_subscriber,
                                 body.trade_account)
        read = cohort_count(d(), today(), criteria)
        if read["fewer_than_50"]:
            raise HTTPException(409, f"The cohort ({read['criteria_in_words']}) counts {FEWER} profiles; it is not given "
                                     "as a number and is not saved (AUD-4). Nothing was saved.")
        holder = d().setdefault("mk_audience_cohorts", {}).setdefault(brief["id"], {"id": brief["id"]})
        keep = ("criteria", "criteria_in_words", "profiles", "shown", "share_of_all_profiles_percent", "all_profiles",
                "by_customer_kind", "by_region", "segments_overlapped", "cautions")
        v = st.add_draft(holder, "drafts", {"brief_id": brief["id"], **{k: read[k] for k in keep}, "note": body.note,
                                            "source_id": PLATFORM}, body.drafted_by)
        return {"applied": True, "kind": "draft", "id": brief["id"], "draft": v, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the cohort for {brief['id']} is saved as a draft: "
                           f"{read['shown']} profiles ({read['criteria_in_words']}). It is a count; nothing is exported "
                           f"and no one is named. {NOTHING_SENT}"}

    @reg(app, "get", "/content-trends", "get_content_trends", "Get the content trends by section and by piece",
         "For each section of the website (from web analytics) and for each piece of the content library (from the "
         "marketing system's own content library), give the monthly figures of the six months held, the change from "
         "the oldest month held to the newest as a number and a percentage, and a label worked out in code by the "
         "three-month rule (AUD-7): rising or falling when each of the newest three months moved the same way on the "
         "month before; steady when none of the newest three moved by more than 5% of the month before; otherwise too "
         "little to say. Fewer than four months of figures is too little to say. A section has a label for its sessions "
         "and one for its enquiries; a piece has a label for its views and one for its enquiries, and is marked where "
         "the two move apart (one rising, the other falling). A piece belongs to the section that shows its product; a "
         "piece with no product belongs to none. No cause is given for any rise or fall. Filter, optional: a section, "
         "which limits the sections to that one and the pieces to those of its products; a section not held answers "
         "422 with the sections written out. It reads only.")
    def get_content_trends(section: str | None = Query(None, description="Only this section of the website and the pieces "
                                                                          "on its products: press-fit fittings, valves, "
                                                                          "brackets and supports, installation services, "
                                                                          "maintenance and commissioning, guides or "
                                                                          "trade account pages.")):
        return content_trends(d(), today(), section)

    @reg(app, "get", "/account-profiles/{account_id}", "get_account_profile", "Get the profile of a customer company",
         "Read one customer company joined across the sources, each fact with the source it came from. Under sources, "
         "one entry for each of the six audience sources with whether it holds anything for the company, the facts, "
         "the source's freshness and a sentence: the customer relationship system (the sales system, read through the "
         "store as it stands: the account, its opportunities each won, lost or open with amounts, and the support "
         "cases sales noted), web analytics (sessions by month and the sections most read), the session recording tool "
         "(recordings kept, counted), the customer data platform (the segment the company's profiles fall in and "
         "newsletter opens by month as counts; how many profiles is not given, AUD-4), and the advertising server and "
         "the audience measurement panel, which hold no company. Under support_system, read through the store where "
         "the sales system links the account to a customer of the support system: its tickets with category and state "
         "and its survey comments with scores, without their text. Under campaigns: the campaigns recorded as the "
         "source of the company's opportunities. Where a source holds nothing for the company it says so. An account "
         "the audience sources hold nothing for still answers with the sales system's facts and says the other sources "
         "hold nothing. A profile is of a company, never of a person (AUD-6): no contact, no name of a person at the "
         "company and no email is read. An account the sales system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_account_profile(account_id: str = Path(..., description="The account's id in the sales system, for example "
                                                                    "ACC-1253.")):
        return account_profile(d(), today(), account_id)


__all__ = ["register", "source_read", "figures", "trend", "content_trends", "cohort_count", "segment_read",
           "account_profile", "criteria_from"]
