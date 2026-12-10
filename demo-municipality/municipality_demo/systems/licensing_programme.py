"""Licensing, the food inspection programme of a month: the raw reads a reader of the papers needs, and the figures the
system works out from what the reader found. Registered on the licensing app by licensing_due.register.

The raw reads: a month of the inspection plan as its due list as recorded (each premises listed with its risk category,
the last food inspection and the due date, and no standing); the papers of one premises received since its last food
inspection, as a list and as text; the papers of every premises listed in a month, as text; and the inspection programme
policy as text. None of them says which paper is a ground of the policy, whether a paper is about these premises or in
what order the visits should come.

Given the grounds a reader says the papers show (each with its paper), one operation works out the figures: the days to
each due date and the premises overdue on the day of the check, the place the policy's table gives for those grounds and
categories, the order and the ties it leaves, the count of inspections due in each week against the capacity the
environmental health manager recorded, whether the registry shows a change of operator a reader names, and every ground
named for a paper the premises does not hold. Dates, counts and table look-ups only: it reads no paper, weighs nothing
and saves nothing. Nothing here sets a category, moves a due date or books a visit.
"""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, premises_of
from .licensing_shared import join, same_date_months_before

PREMISES_P = Path(..., description="The premises id, for example PRM-1135.")
MONTH_P = Path(..., description="The month of the inspection plan, as a year and month, for example 2026-12.")


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def months_after(iso: str, months: int) -> str:
    return same_date_months_before(iso, -months)


def last_inspection(data: dict, premises_id: str) -> tuple:
    """The last food inspection of a premises: its date and where it comes from (the report, or the risk category that
    records it where no report is held). (None, None) when neither is held."""
    reports = reports_at(data, premises_id, "food")
    if reports:
        return reports[0]["inspected_on"], reports[0]["id"]
    rating = next((r for r in data.get("lc_food_ratings", {}).values() if r["premises_id"] == premises_id), None)
    if rating and rating.get("last_inspected_on"):
        return rating["last_inspected_on"], rating["id"]
    return None, None


def papers_since(data: dict, premises_id: str) -> list[dict]:
    """The papers of a premises dated on or after its last food inspection, in date order, then by id: the papers the
    programme holds and the papers of the premises' file an inspector reads before a visit."""
    since, _ = last_inspection(data, premises_id)
    held = list(data.get("lc_programme_papers", {}).values()) + list(data.get("lc_premises_papers", {}).values())
    out = [p for p in held if p["premises_id"] == premises_id and (since is None or p["dated"] >= since)]
    return sorted(out, key=lambda p: (p["dated"], p["id"]))


def paper_listed(p: dict, number: int) -> dict:
    return {"id": p["id"], "number": number, "kind": p["kind"], "dated": p["dated"],
            "dated_written_out": long_date(p["dated"]), "author": p["author"]}


def paper_text(p: dict, number: int) -> dict:
    return {**paper_listed(p, number), "text": p["text"]}


def listed_premises(data: dict, m: dict, today: str) -> list[dict]:
    """The food premises a month of the plan lists, as recorded: those whose next inspection falls due in the month, and
    in the authority's month also those overdue at the authority's date and those with a food inspection but no risk
    category. The same premises the due list of the month gives, in order of due date, those with none last."""
    freq = {x["category"]: x for x in data.get("lc_intervention_frequencies", {}).values()}
    out, rated = [], set()
    for r in sorted(data.get("lc_food_ratings", {}).values(), key=lambda x: x["id"]):
        pid = r["premises_id"]
        rated.add(pid)
        f = freq[r["category"]]
        last_on, last_from = last_inspection(data, pid)
        due = months_after(last_on, f["months"])
        if due < today and not m["authority_month"]:
            continue
        if due >= today and not m["first_day"] <= due <= m["last_day"]:
            continue
        out.append({"rating": r, "premises_id": pid, "business_id": r["business_id"], "category": r["category"],
                    "frequency": f, "last_on": last_on, "last_from": last_from, "due_on": due})
    if m["authority_month"]:
        for pid in sorted({x.get("premises_id") for x in data.get("lc_inspection_reports", {}).values()
                           if x.get("kind") == "food"} - rated - {None}):
            latest = reports_at(data, pid, "food")[0]
            out.append({"rating": None, "premises_id": pid, "business_id": latest.get("business_id"), "category": None,
                        "frequency": None, "last_on": latest["inspected_on"], "last_from": latest["id"], "due_on": None})
    return sorted(out, key=lambda x: (x["due_on"] is None, x["due_on"] or "", x["premises_id"]))


def entry_as_recorded(data: dict, x: dict) -> dict:
    prem = premises_of(data, x["premises_id"]) or {}
    named = business_of(data, x["business_id"]) or {}
    f = x["frequency"] or {}
    return {"premises_id": x["premises_id"], "address": prem.get("address"), "district": prem.get("district"),
            "rating_id": (x["rating"] or {}).get("id"), "category": x["category"], "frequency_id": f.get("id"),
            "months_between_inspections": f.get("months"), "business_id": x["business_id"],
            "business_named": named.get("trading_name"), "business_status": named.get("status"),
            "businesses_the_registry_holds_there": [{"id": b["id"], "trading_name": b["trading_name"]}
                                                    for b in business_of_premises(data, x["premises_id"])],
            "last_inspection_on": x["last_on"], "last_inspection_written_out": long_date(x["last_on"]),
            "last_inspection_from": x["last_from"], "due_on": x["due_on"],
            "due_written_out": long_date(x["due_on"]) if x["due_on"] else None,
            "papers_since_the_last_inspection": len(papers_since(data, x["premises_id"]))}


def weeks_of(m: dict) -> list[tuple]:
    """The weeks of a month: days 1 to 7, 8 to 14, 15 to 21, 22 to 28, and 29 to the last day where there are any."""
    first, last = date.fromisoformat(m["first_day"]), date.fromisoformat(m["last_day"])
    out, start = [], 1
    while start <= last.day:
        end = min(start + 6 if start < 29 else last.day, last.day)
        out.append((first.replace(day=start).isoformat(), first.replace(day=end).isoformat()))
        start = end + 1
    return out


class GroundNamed(ForgivingModel):
    ground: str = Field(..., description="The ground of the programme policy, for example IPG-1.")
    paper_id: str = Field(..., description="The paper that shows it, by id, for example IPP-6301 or PBP-6152.")


class PremisesGrounds(ForgivingModel):
    premises_id: str = Field(..., description="A premises listed in the month, for example PRM-1135.")
    grounds: list[GroundNamed] = Field(default_factory=list, description=(
        "Each ground a reader says the papers of the premises show, with its paper. Empty when the papers show none."))


class ProgrammeQuestion(ForgivingModel):
    premises: list[PremisesGrounds] = Field(default_factory=list, description=(
        "Each premises listed in the month with the grounds a reader found for it. A premises left out is taken as "
        "showing no ground."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def month_or_404(month: str) -> dict:
        m = d().get("lc_due_months", {}).get(month.strip())
        if m is None:
            raise not_found("month of the inspection plan", month, "The licensing system holds no month of the inspection "
                                                                   "plan with that id. Nothing else was looked up and "
                                                                   "nothing was saved.")
        return m

    def premises_or_404(premises_id: str) -> str:
        pid = premises_id.strip().upper()
        if premises_of(d(), pid) is None:
            raise not_found("premises", premises_id, "The licensing system holds no premises with that id. Nothing else "
                                                     "was looked up.")
        return pid

    def due_list(m: dict) -> dict:
        entries = [entry_as_recorded(d(), x) for x in listed_premises(d(), m, today())]
        papers = sum(e["papers_since_the_last_inspection"] for e in entries)
        name = date.fromisoformat(m["first_day"]).strftime("%B %Y")
        return {"id": m["id"], "first_day": m["first_day"], "last_day": m["last_day"],
                "authority_month": m["authority_month"], "day_of_the_check": today(),
                "day_of_the_check_written_out": long_date(today()), "premises": entries,
                "sentence": (f"{name}: {len(entries)} premises listed, {papers} paper{'' if papers == 1 else 's'} received "
                             "since their last food inspections." if entries else f"{name}: no premises listed.")}

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/inspection-programme/{month}", "get_programme_due_list",
         "Get the food premises listed in a month of the inspection plan, as recorded",
         "Read one month of the food inspection plan as a year and month (YYYY-MM): the authority's month or one of the "
         "three after it. Its first and last day, whether it is the authority's month and the day of the check. Then "
         "each food premises the month lists, in order of due date: the premises and its address, the risk category "
         "and its id, the intervention frequency, the business the category names with its status, the businesses the "
         "registry holds at the premises, the last food inspection with where it comes from (the report, or the "
         "category where no report is held), the due date as the plan gives it (none where no category is set) and the "
         "count of papers received since the last food inspection. The authority's month also lists the premises "
         "overdue at the authority's date and the premises with a food inspection but no risk category. Nothing is "
         "marked or ordered here. A month the system does not plan answers 404 with the month written out. It reads "
         "only.")
    def get_programme_due_list(month: str = MONTH_P):
        return due_list(month_or_404(month))

    @reg(app, "get", "/programme-premises/{premises_id}/papers", "list_papers_since_inspection",
         "List the papers received about a premises since its last food inspection",
         "List the papers of one premises dated on or after its last food inspection, in date order, each with its id, "
         "number, kind (complaint, letter, team note, inspection report, reply, file note), date and author, and no "
         "text: complaints in residents' own words, the business's own letters, notes from other teams and the report "
         "of the last inspection. Read a paper's text to know what it says. Nothing is marked here. An id the system "
         "does not hold answers 404 with the id written out. It reads only.")
    def list_papers_since_inspection(premises_id: str = PREMISES_P):
        pid = premises_or_404(premises_id)
        papers = papers_since(d(), pid)
        since, source = last_inspection(d(), pid)
        return listing([paper_listed(p, n) for n, p in enumerate(papers, start=1)], premises_id=pid,
                       last_inspection_on=since, last_inspection_from=source,
                       sentence=(f"{len(papers)} paper{'' if len(papers) == 1 else 's'} on file for {pid} since its last "
                                 f"food inspection, {long_date(since)}." if since else
                                 f"No food inspection of {pid} is held: every paper is listed."))

    @reg(app, "get", "/programme-premises/{premises_id}/paper-texts", "read_papers_since_inspection",
         "Read the texts of the papers received about a premises since its last food inspection",
         "Read the text of each paper of one premises dated on or after its last food inspection, from the first number "
         "to the last, in date order, each with its id, number, kind, date, author and text in the words of whoever "
         "wrote it. With no numbers given, every paper. A quote is taken from the text. Nothing is marked here, and "
         "nothing says whether a paper is about the premises it is filed on. An id the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def read_papers_since_inspection(premises_id: str = PREMISES_P,
                                     first: int | None = Query(None, ge=1, description="The number of the first paper to "
                                                                                       "read, from 1."),
                                     last: int | None = Query(None, ge=1, description="The number of the last paper to "
                                                                                      "read.")):
        pid = premises_or_404(premises_id)
        papers = papers_since(d(), pid)
        low, high = first or 1, last or len(papers)
        out = [paper_text(p, n) for n, p in enumerate(papers, start=1) if low <= n <= high]
        return {"premises_id": pid, "paper_count": len(papers), "papers": out,
                "sentence": (f"{pid}: papers {low} to {min(high, len(papers))} of {len(papers)}, {len(out)} read."
                             if out else f"{pid}: no paper in that run.")}

    @reg(app, "get", "/inspection-programme/{month}/paper-texts", "read_programme_papers",
         "Read the texts of the papers of every premises listed in a month of the inspection plan",
         "Read one month of the food inspection plan as its due list as recorded, with, for each premises listed, the "
         "text of every paper dated on or after its last food inspection, each with its id, number, kind, date, author "
         "and text. Nothing is marked or ordered here. A month the system does not plan answers 404 with the month "
         "written out. It reads only.")
    def read_programme_papers(month: str = MONTH_P):
        m = month_or_404(month)
        out = due_list(m)
        for e in out["premises"]:
            e["papers"] = [paper_text(p, n) for n, p in enumerate(papers_since(d(), e["premises_id"]), start=1)]
        out["paper_count"] = sum(len(e["papers"]) for e in out["premises"])
        return out

    @reg(app, "get", "/inspection-programme-policy", "get_inspection_programme_policy",
         "Get the food inspection programme policy as text",
         "Read the policy that sets the order of a month's food inspections, in its own words: what it is for; each "
         "ground that moves a visit earlier (IPG-1 to IPG-5) with its words and the place the table gives it; what does "
         "not move a visit; and the table of places, with how a tie and a premises with no risk category are treated. "
         "It says that the due date and the risk category are never changed by the planner. It reads only.")
    def get_inspection_programme_policy():
        return {**d()["lc_programme_policy"], "sentence": "The food inspection programme policy, IPG-1 to IPG-5, and the "
                                                          "table of places."}

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/inspection-programme/{month}/figures", "work_out_programme_figures",
         "Work out the dates, places and weekly counts of a month's inspection programme (reads only)",
         "Given, for each premises listed in one month, the grounds of the programme policy a reader says its papers show "
         "(each with its paper), work out the figures. For each premises: the due date and the days from the day of the "
         "check to it, whether it is overdue on the day of the check, the place the policy's table gives for its grounds "
         "and its category (none where no risk category is set), and the business the category names against the ones "
         "the registry holds there. Then the order the table gives, the ties it leaves (the same place and category), "
         "the premises with no place, and for each week of the month the count of inspections due against the "
         "inspectors' recorded capacity. Where IPG-2, a change of operator, is named: whether the registry shows a "
         "change since the last inspection. Last, every ground named for a paper the premises does not hold, and every "
         "id given that the system does not hold or that the month does not list. It reads no paper, weighs nothing and "
         "saves nothing. A month the system does not plan answers 404 with the month written out.")
    def work_out_programme_figures(body: ProgrammeQuestion, month: str = MONTH_P):
        data, now = d(), today()
        m = month_or_404(month)
        policy = {g["id"]: g for g in data["lc_programme_policy"]["grounds"]}
        every_paper = {**data.get("lc_premises_papers", {}), **data.get("lc_programme_papers", {})}
        listed = {x["premises_id"]: x for x in listed_premises(data, m, now)}
        given = {}
        not_held, not_its_own = [], []
        for pg in body.premises:
            pid = _plain(pg.premises_id).upper()
            if pid not in listed:
                not_held.append(pid)
                continue
            given.setdefault(pid, [])
            own = {p["id"] for p in papers_since(data, pid)}
            for g in pg.grounds:
                gid, paper = _plain(g.ground).upper(), _plain(g.paper_id).upper()
                row = {"ground": gid, "paper_id": paper, "place": (policy.get(gid) or {}).get("place"),
                       "held": gid in policy and paper in own}
                if gid not in policy:
                    not_held.append(gid)
                if paper not in every_paper:
                    not_held.append(paper)
                elif paper not in own:
                    not_its_own.append({"premises_id": pid, "ground": gid, "paper_id": paper,
                                        "sentence": f"{gid} is named for {pid} on {paper}, which is not a paper {pid} "
                                                    "holds since its last food inspection."})
                given[pid].append(row)

        out_premises = []
        for pid, x in listed.items():
            prem = premises_of(data, pid) or {}
            named = business_of(data, x["business_id"]) or {}
            held = business_of_premises(data, pid)
            grounds = given.get(pid, [])
            places = [g["place"] for g in grounds if g["held"]]
            due = x["due_on"]
            overdue = bool(due) and due < now
            if x["category"] is None:
                place, said = None, (f"No place: no risk category is set at {pid}, so no due date can be worked out. The "
                                     "environmental health manager sets a category first.")
            elif places:
                place = min(places)
                named_here = join(sorted({g["ground"] for g in grounds if g["held"] and g["place"] == place}))
                said = f"Place {place} of the table: a ground under {named_here}."
            else:
                place = 4 if overdue else 5
                said = (f"Place 4 of the table: no ground, and overdue on the day of the check." if overdue
                        else "Place 5 of the table: no ground.")
            if due:
                gap = days_between(now, due)
                due_said = (f"Due on {long_date(due)}: overdue by {-gap} day{'' if gap == -1 else 's'} on the day of the "
                            f"check, {long_date(now)}." if gap < 0 else
                            f"Due on {long_date(due)}, the day of the check." if gap == 0 else
                            f"Due on {long_date(due)}, {gap} day{'' if gap == 1 else 's'} after the day of the check, "
                            f"{long_date(now)}.")
            else:
                gap, due_said = None, f"No due date: no risk category is set at {pid}."
            agree = x["business_id"] in [b["id"] for b in held]
            if agree:
                business_said = (f"The registry holds {named.get('id')} {named.get('trading_name')} at {pid}, the "
                                 f"business the {'risk category' if x['rating'] else 'last report'} names.")
            else:
                there = join([f"{b['id']} {b['trading_name']}" for b in held]) if held else "no business"
                business_said = (f"The risk category {x['rating']['id'] if x['rating'] else ''} names {x['business_id']} "
                                 f"{named.get('trading_name')}, {named.get('status')}, at {pid}; the registry holds "
                                 f"{there} there. The two records disagree; neither is chosen.")
            change = None
            named_on = [g["paper_id"] for g in grounds if g["ground"] == "IPG-2" and g["held"]]
            if named_on:
                since = x["last_on"]
                newer = [b for b in held if (b.get("registered_on") or "") > since]
                shows = bool(newer) or not agree
                change = {"named_on": named_on, "registry_shows_a_change": shows,
                          "sentence": (f"IPG-2 is named on {join(named_on)}. The registry holds "
                                       + join([f"{b['id']} {b['trading_name']}, registered on "
                                               f"{long_date(b['registered_on'])}," for b in held]) + f" at {pid}: "
                                       + ("it shows a change since the last food inspection, "
                                          f"{long_date(since)}." if shows else
                                          f"it shows no change of operator since the last food inspection, "
                                          f"{long_date(since)}."))}
            out_premises.append({
                "premises_id": pid, "address": prem.get("address"),
                "label": f"{pid} {prem.get('address')}, {named.get('id')} {named.get('trading_name')}",
                "rating_id": (x["rating"] or {}).get("id"), "category": x["category"], "due_on": due,
                "due_written_out": long_date(due) if due else None, "days_to_due": gap,
                "overdue_on_the_day_of_the_check": overdue, "due_sentence": due_said, "grounds": grounds,
                "place": place, "place_sentence": said,
                "business": {"named": x["business_id"], "held": [b["id"] for b in held], "agree": agree,
                             "sentence": business_said},
                "change_of_operator": change})

        placed = sorted([p for p in out_premises if p["place"] is not None],
                        key=lambda p: (p["place"], p["category"], p["due_on"], p["premises_id"]))
        order, ties = [], []
        groups = {}
        for p in placed:
            groups.setdefault((p["place"], p["category"]), []).append(p)
        for (place, category), members in groups.items():
            tie = None
            if len(members) > 1:
                tie = len(ties) + 1
                ids = [q["premises_id"] for q in members]
                ties.append({"tie": tie, "premises_ids": ids, "place": place, "category": category,
                             "sentence": (f"{join(ids)} share place {place} and category {category}: the table does not "
                                          "order them. The environmental health manager sets their order.")})
            for q in members:
                order.append({"position": len(order) + 1, "premises_id": q["premises_id"], "place": place,
                              "category": category, "due_on": q["due_on"], "tie": tie,
                              "sentence": (f"{len(order) + 1}. {q['label']}: place {place}, category {category}, "
                                           + q["due_sentence"][0].lower() + q["due_sentence"][1:]
                                           + (f" In tie {tie}." if tie else ""))})
        unplaced = [{"premises_id": p["premises_id"], "sentence": p["place_sentence"]} for p in out_premises
                    if p["place"] is None]

        cap = data.get("lc_inspection_capacity", {}).get(m["id"]) or {}
        per_week = cap.get("per_week") or []
        weeks = []
        for n, (first, last) in enumerate(weeks_of(m), start=1):
            capacity = per_week[n - 1] if n - 1 < len(per_week) else 0
            due_here = []
            for p in out_premises:
                if not p["due_on"]:
                    continue
                counted_on = p["due_on"] if p["due_on"] >= m["first_day"] else (
                    now if m["first_day"] <= now <= m["last_day"] else m["first_day"])
                if first <= counted_on <= last:
                    due_here.append(p["premises_id"])
            over = max(0, len(due_here) - capacity)
            weeks.append({"week": n, "first": first, "last": last, "capacity": capacity, "count": len(due_here),
                          "premises_ids": due_here, "over_by": over,
                          "sentence": (f"Week {n}, {long_date(first)} to {long_date(last)}: "
                                       f"{len(due_here)} inspection{'' if len(due_here) == 1 else 's'} due"
                                       + (f" ({join(due_here)})" if due_here else "")
                                       + f" against a recorded capacity of {capacity} food visit"
                                       + ("" if capacity == 1 else "s")
                                       + (f": over by {over}." if over else "."))})

        not_held = list(dict.fromkeys(not_held))
        name = date.fromisoformat(m["first_day"]).strftime("%B %Y")
        due_in = sum(1 for p in out_premises if p["due_on"] and m["first_day"] <= p["due_on"] <= m["last_day"])
        late = sum(1 for p in out_premises if p["overdue_on_the_day_of_the_check"])
        bare = sum(1 for p in out_premises if p["category"] is None)
        return {
            "month": m["id"], "month_written_out": name, "first_day": m["first_day"], "last_day": m["last_day"],
            "day_of_the_check": now, "day_written_out": long_date(now), "capacity_id": cap.get("id"),
            "month_sentence": (f"{name}, {long_date(m['first_day'])} to {long_date(m['last_day'])}: "
                               f"{len(out_premises)} premises listed, {due_in} due in the month, {late} overdue on the day "
                               f"of the check, {bare} with no risk category. The day of the check is {long_date(now)}."),
            "premises": out_premises, "order": order, "ties": ties, "unplaced": unplaced, "weeks": weeks,
            "grounds_for_papers_not_held": not_its_own, "ids_not_held": not_held,
            "sentence": (f"{m['id']}: {len(order)} in the order, {len(ties)} tie{'' if len(ties) == 1 else 's'}, "
                         f"{len(unplaced)} with no place, {sum(1 for w in weeks if w['over_by'])} week"
                         f"{'' if sum(1 for w in weeks if w['over_by']) == 1 else 's'} over capacity."
                         + (f" Not held: {join(not_held)}." if not_held else "")
                         + (f" Named for a paper the premises does not hold: "
                            f"{join([x['paper_id'] for x in not_its_own])}." if not_its_own else "")),
        }
