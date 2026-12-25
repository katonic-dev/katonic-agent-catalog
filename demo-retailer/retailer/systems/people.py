"""People, version 1.4: draft rosters for next week, the working time and staffing rules, and the checks saved on a roster."""

from __future__ import annotations

import copy
import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..decisions import Text, Whole, applied, does_not_fit, refuse, who_and_when
from ..seed_people import RULES, goes_no_further, measure_breaches, minutes
from ..store import now_iso
from . import Drafter, Filled, as_given

KEY = "people"
TITLE = "People"
LINE = ("Next week's draft rosters of four restaurants and two stores, with colleagues by id and role, the working time "
        "and staffing rules a roster is checked against, and the checks saved on each roster.")

ROSTER_ROW = ("roster_id, site_id, site_name, town, week_start, week_end, status (draft or published), colleagues, shifts and "
              "checks")
RULE = Literal["WT-1", "WT-2", "WT-3", "WT-4", "WT-5", "WT-6", "WT-7", "WT-8", "SR-1", "SR-2", "SR-3"]
DAY = Literal["", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
PER_SHIFT = ("WT-1", "WT-2", "WT-4", "WT-5", "WT-7")
PER_WEEK = ("WT-3", "WT-6", "WT-8")
HALF_HOUR = re.compile(r"([01][0-9]|2[0-3]):(00|30)")  # a time of day on the hour or the half hour


class Breach(BaseModel):
    rule: RULE = Field(..., description="The number of the rule that is broken, as the rules write it: WT-1 to WT-8 for a "
                                        "working time rule, SR-1 to SR-3 for a staffing rule.")
    colleague_id: Text = Field("", description="The id of the colleague the breach is about, for example C-01407. Needed for "
                                              "every working time rule. For a staffing rule it may be left empty, or name "
                                              "the one colleague who is on shift alone.")
    shift_id: Text = Field("", description="The id of the shift the breach is on, for example SH-R014-17. Needed for WT-1, "
                                          "WT-2, WT-4, WT-5 and WT-7. For WT-2 it is the later of the two shifts, the one "
                                          "that starts too soon. Leave empty for a rule about the whole week.")
    day: DAY = Field("", description="The day the breach falls on, in lower case, monday to sunday. Needed for a staffing "
                                     "rule. Leave empty for a rule about the whole week.")
    what_the_roster_shows: Filled = Field(..., min_length=1, description="The figures of the breach in one plain sentence, for "
                                       "example '10 hours 30 minutes of rest between the two shifts'. No proposal and "
                                       "nothing about the colleague.")


class RosterCheck(BaseModel):
    breaches: list[Breach] = Field(default_factory=list, description="One entry for each breach of a rule. An empty list "
                                   "means the roster keeps every rule.")
    summary: Text = Field("", description="A short summary in plain sentences. No change to the roster, no shift given to "
                                         "anyone and nothing about any colleague. Optional.")
    drafted_by: Drafter = Field("agent", description="Who wrote the draft. Free text.")


class PublishBody(BaseModel):
    published_by: Filled = Field(..., min_length=1, description="The name of the manager who publishes the roster.")
    note: Text = Field("", description="An optional note, for example what was changed after the check.")


class ShiftChange(BaseModel):
    start: Text = Field(..., description="When the shift starts, as HH:MM on the hour or the half hour, for example 16:30.")
    end: Text = Field(..., description="When the shift ends, as HH:MM on the hour or the half hour, on the same day.")
    break_minutes: Whole = Field(..., description="The break in minutes. 0 when the shift has none.")
    reason: Filled = Field(..., min_length=1, description="Why the shift is changed, in plain sentences.")
    changed_by: Filled = Field(..., min_length=1, description="The manager who owns the roster and changes the shift. Free text.")
    note: Text = Field("", description="Optional note kept with the change.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds next week's draft rosters of four restaurants and two stores, and the "
                                  "working time and staffing rules a roster is checked against. Colleagues appear by id and "
                                  "role only. Saving a roster check is a draft: it lists breaches, it changes no shift and "
                                  "it gives no shift to anyone. The manager who owns the roster changes the times of a shift "
                                  "and publishes the roster.")
    st = ctx.store
    d = lambda: st.data

    def roster_or_404(i):
        r = d()["draft_rosters"].get(i)
        if not r:
            raise not_found("draft roster", i, "Use list_draft_rosters to find roster ids.")
        return r

    roster_p = Path(..., description="Roster id, for example RS-261130-R014.")

    @reg(app, "get", "/rosters", "list_draft_rosters", "List next week's rosters",
         "List the rosters for next week, sorted by site id. Each row has roster_id, site_id, site_name, town, week_start "
         "and week_end (the Monday and the Sunday of the roster week), status (draft or published), colleagues and shifts "
         "(how many of each) and checks (how many checks are saved). The answer also has retailer_date. Filters are "
         "optional and add up: site_id and status. An unknown site_id is refused with 404. Read one roster with "
         "get_draft_roster.")
    def list_draft_rosters(site_id: str | None = Query(None, description="Only the roster of this site, for example R-014."),
                           status: Literal["draft", "published"] | None = Query(None, description="Only rosters with this status: draft or published.")):
        if site_id and site_id not in d()["sites"]:
            raise not_found("site", site_id, "Use list_sites in the stores system to find site ids.")
        rows = [{"roster_id": r["roster_id"], "site_id": r["site_id"], "site_name": r["site_name"], "town": r["town"],
                 "week_start": r["week_start"], "week_end": r["week_end"], "status": r["status"],
                 "colleagues": len(r["colleagues"]), "shifts": len(r["shifts"]), "checks": len(r["checks"])}
                for r in d()["draft_rosters"].values()
                if (not site_id or r["site_id"] == site_id) and (not status or r["status"] == status)]
        return listing(sorted(rows, key=lambda r: r["site_id"]), retailer_date=st.settings.retailer_today.isoformat())

    @reg(app, "get", "/rosters/{roster_id}", "get_draft_roster", "Get one roster with its colleagues and shifts",
         f"Read one roster: {ROSTER_ROW}, with opens and closes (the site's opening and closing time on every day, as "
         "HH:MM), rules_document, published_by and published_at. Each colleague has colleague_id, role (shift_manager or "
         "team_member), age_band (adult or young_worker), first_aider (true when the colleague holds a current first aid "
         "certificate), contracted_hours, rostered_hours (the hours of all the colleague's shifts in the week, each counted "
         "from start to end) and days_rostered. Each shift has shift_id, colleague_id, role, day (monday to sunday), date, "
         "start and end (HH:MM, on the same day), hours (from start to end) and break_minutes. Shifts are sorted by day, "
         "then by start. The roster does not give the rest between two shifts, who is on shift at a given time or which "
         "rule is broken: those are worked out from the shifts and the rules. No colleague is named. checks holds every "
         "saved check, each a version. shift_changes holds every change made to a shift (shift_id, colleague_id, day, was and "
         "changed_to with start, end and break_minutes, reason, note, changed_by and changed_on), and is empty until there is "
         "one. Find the id with list_draft_rosters and the rules with get_working_time_rules.")
    def get_draft_roster(roster_id: str = roster_p):
        return roster_or_404(roster_id)

    @reg(app, "get", "/rules", "get_working_time_rules", "Get the working time and staffing rules",
         "Read the rules a roster is checked against: document, version, owner, notice, how_hours_and_times_are_counted, "
         "part_a and part_b (what each part of the document is), rules, what_the_rules_do_not_decide and text (the whole "
         "document). Each rule has rule (WT-1 to WT-8 are the working time rules of Meridia as the company states them, "
         "SR-1 to SR-3 are the company's own staffing rules), part (working_time or staffing), title, text, limit, unit and "
         "applies_to (every colleague, young workers, or the site). A figure exactly on a limit keeps the rule.")
    def get_working_time_rules():
        return RULES

    @reg(app, "post", "/rosters/{roster_id}/check", "save_roster_check", "Save the check of a roster (draft)",
         "Save the check of one roster against the rules, as a draft. It changes no shift, gives no shift to anyone and "
         "does not change the roster's status. Each call is kept as a new version with who wrote it and when. Send breaches "
         "(each with rule, colleague_id, shift_id, day and what_the_roster_shows; an empty list when the roster keeps every "
         "rule), an optional summary and drafted_by. rule is WT-1 to WT-8 or SR-1 to SR-3. A working time rule needs the "
         "colleague_id. WT-1, WT-2, WT-4, WT-5 and WT-7 need the shift_id as well, and the shift must be that colleague's. "
         "WT-3, WT-6 and WT-8 are about the whole week: leave shift_id and day empty. A staffing rule needs the day, and "
         "may name the one colleague on shift alone. A colleague or a shift that is not on this roster is refused with 422, "
         "and the message says what to correct. The body has no field for a change to the roster: the manager who owns "
         "the roster changes it. Returns the saved version.")
    def save_roster_check(body: RosterCheck, roster_id: str = roster_p):
        roster = roster_or_404(roster_id)
        people = {c["colleague_id"] for c in roster["colleagues"]}
        shifts = {s["shift_id"]: s for s in roster["shifts"]}
        for n, b in enumerate(body.breaches, start=1):
            where = f"Breach {n} ({b.rule})"
            if b.colleague_id and b.colleague_id not in people:
                raise HTTPException(422, f"{where}: {b.colleague_id} is not a colleague on roster {roster_id}. Nothing was "
                                         "saved. Use the colleague_id as the roster gives it.")
            if b.shift_id and b.shift_id not in shifts:
                raise HTTPException(422, f"{where}: {b.shift_id} is not a shift on roster {roster_id}. Nothing was saved. "
                                         "Use the shift_id as the roster gives it.")
            if b.rule.startswith("WT-") and not b.colleague_id:
                raise HTTPException(422, f"{where}: a working time rule needs the colleague_id. Nothing was saved.")
            if b.rule in PER_SHIFT and not b.shift_id:
                raise HTTPException(422, f"{where}: this rule is about one shift, so it needs the shift_id. Nothing was "
                                         "saved. For WT-2 give the later of the two shifts.")
            if b.rule in PER_WEEK and (b.shift_id or b.day):
                raise HTTPException(422, f"{where}: this rule is about the whole week. Leave shift_id and day empty. "
                                         "Nothing was saved.")
            if b.shift_id and b.colleague_id and shifts[b.shift_id]["colleague_id"] != b.colleague_id:
                raise HTTPException(422, f"{where}: shift {b.shift_id} belongs to {shifts[b.shift_id]['colleague_id']}, not "
                                         f"to {b.colleague_id}. Nothing was saved.")
            if b.rule.startswith("SR-") and not b.day:
                raise HTTPException(422, f"{where}: a staffing rule needs the day, monday to sunday. Nothing was saved.")
            if b.shift_id and b.day and shifts[b.shift_id]["day"] != b.day:
                raise HTTPException(422, f"{where}: shift {b.shift_id} is on {shifts[b.shift_id]['day']}, not on {b.day}. "
                                         "Nothing was saved.")
        payload = {"breaches": [b.model_dump() for b in body.breaches], "summary": body.summary}
        v = st.add_draft(roster, "checks", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "roster_id": roster_id}

    @reg(app, "post", "/rosters/{roster_id}/publish", "publish_roster", "Publish a roster (change)",
         "Publish one roster, so that colleagues see their shifts. This is the manager's decision: it needs published_by, "
         "the manager's name. It is refused with 409 until a check of the roster has been saved with save_roster_check, "
         "when a shift was changed after the latest saved check, and when the roster is already published. Publishing changes the status to published and records who published "
         "it and when. It changes no shift: record_shift_change does that, before the roster is published. Returns the roster's new "
         "status.")
    def publish_roster(body: PublishBody, roster_id: str = roster_p):
        roster = roster_or_404(roster_id)
        with st.lock:
            if roster["status"] == "published":
                raise conflict(f"Roster {roster_id} is already published, by {roster['published_by']}. Nothing was changed.")
            if not roster["checks"]:
                raise conflict(f"Roster {roster_id} has no saved check. Nothing was changed. Use save_roster_check first, "
                               "so that the manager publishes with the breaches in view.")
            if roster["shift_changes"] and roster["shift_changes"][-1]["checks_saved_before"] == len(roster["checks"]):
                last = roster["shift_changes"][-1]
                raise refuse(f"Shift {last['shift_id']} of roster {roster_id} was changed by {last['changed_by']} after the latest "
                             "saved check, so that check is about the roster as it was", "Use save_roster_check first, so that "
                             "the manager publishes with the breaches in view.")
            roster["status"], roster["published_by"], roster["published_at"] = "published", body.published_by, now_iso()
            roster["publish_note"] = body.note
            st.save()
        return {"applied": True, "kind": "change", "roster_id": roster_id, "status": roster["status"],
                "published_by": roster["published_by"], "published_at": roster["published_at"]}

    def as_served(breaches):
        return [{"rule": b["rule"], "colleague_id": b["colleague_id"], "shift_id": b["shift_id"], "day": b["day"],
                 "what_the_roster_shows": b["what"]} for b in breaches]

    @reg(app, "post", "/rosters/{roster_id}/shifts/{shift_id}", "record_shift_change", "Change the times of one shift (change)",
         "Change the start, the end or the break of one shift of a draft roster. This is a change, made by the manager who "
         "owns the roster: the system holds no list of staff, so it keeps the name as it is given. The day and the colleague "
         "stay as they are. Send start, end and break_minutes as they are to be, also those that stay the same, with reason "
         "and changed_by. The whole roster is then measured against rules WT-1 to WT-8 and SR-1 to SR-3 of "
         "get_working_time_rules. The old times are kept under shift_changes, and the hours of the shift and of the "
         "colleague are worked out again. The answer gives the shift, the colleague, breaches_cleared, breaches_left and "
         "what to do next: a check saved before the change is about the roster as it was, so a new one is saved before the "
         "roster is published. Refused with 404 for an unknown roster or shift. Refused with 409: a roster that is "
         "published; times and a break that are the ones the shift has; and a change that makes a breach that was not "
         "there or takes one further past its limit, with the rule and the figure. A longer shift whose break is still too "
         "short is further past WT-4. A figure exactly on a limit keeps the rule. Refused with 422: a start or an end that is "
         "not a time on the hour or the half hour, an end that is not after the start, and a break that is not shorter than the shift.")
    def record_shift_change(body: ShiftChange, roster_id: str = roster_p,
                            shift_id: str = Path(..., description="Shift id, for example SH-R014-39. get_draft_roster gives them.")):
        with st.lock:
            roster = roster_or_404(roster_id)
            shift = next((s for s in roster["shifts"] if s["shift_id"] == shift_id), None)
            if not shift:
                raise not_found(f"shift on roster {roster_id}", shift_id, "Use get_draft_roster to find shift ids.")
            if roster["status"] == "published":
                raise refuse(f"Roster {roster_id} is already published, by {roster['published_by']}, so its shifts stay as they are")
            for field, text in (("start", body.start), ("end", body.end)):
                if not HALF_HOUR.fullmatch(text):
                    raise does_not_fit(f"{field} {as_given(text)} is not a time on the hour or the half hour. Write it as HH:MM, from 00:00 to 23:30")
            length = minutes(body.end) - minutes(body.start)
            if length <= 0:
                raise does_not_fit(f"The end, {body.end}, is not after the start, {body.start}. A shift ends on the day it starts")
            if body.break_minutes >= length:
                raise does_not_fit(f"A break of {body.break_minutes} minutes is not shorter than the shift of {length} minutes")
            was = {k: shift[k] for k in ("start", "end", "break_minutes")}
            to = {"start": body.start, "end": body.end, "break_minutes": body.break_minutes}
            if was == to:
                raise refuse(f"Shift {shift_id} already runs from {body.start} to {body.end} with a break of {body.break_minutes} "
                             "minutes, so nothing would change")
            after = copy.deepcopy({k: roster[k] for k in ("colleagues", "shifts", "opens", "closes")})
            changed = next(s for s in after["shifts"] if s["shift_id"] == shift_id)
            changed.update(to, hours=round(length / 60, 2))
            person = next(c for c in after["colleagues"] if c["colleague_id"] == shift["colleague_id"])
            person["rostered_hours"] = round(sum(s["hours"] for s in after["shifts"] if s["colleague_id"] == person["colleague_id"]), 2)
            before, left = measure_breaches(roster), measure_breaches(after)
            made = [b for b in left if not any(goes_no_further(b, x) for x in before)]
            if made:
                rules = {r["rule"]: r["text"] for r in RULES["rules"]}
                raise refuse(f"With shift {shift_id} from {body.start} to {body.end} and a break of {body.break_minutes} minutes, the "
                             f"roster would break the {RULES['document']}, version {RULES['version']}: " + " ".join(
                                 f"{b['rule']}{' on ' + b['day'] if b['day'] else ''}{' for ' + b['colleague_id'] if b['colleague_id'] else ''}, "
                                 f"{b['what']}. {rules[b['rule']]}" for b in made), "Choose times that keep every rule.")
            after["shifts"].sort(key=lambda s: (s["date"], s["start"], s["colleague_id"]))
            roster["shifts"], roster["colleagues"] = after["shifts"], after["colleagues"]
            entry = {"shift_id": shift_id, "colleague_id": shift["colleague_id"], "day": shift["day"], "was": was, "changed_to": to,
                     **who_and_when(st, "changed", body.changed_by, reason=body.reason, note=body.note),
                     "checks_saved_before": len(roster["checks"])}
            roster["shift_changes"].append(entry)
            st.save()
        cleared = [x for x in before if not any(goes_no_further(b, x) for b in left)]
        return applied("changed", roster_id=roster_id, shift=changed, colleague=person, shift_change=entry,
                       breaches_cleared=as_served(cleared), breaches_left=as_served(left),
                       next_step="Save a new roster check with save_roster_check. A check saved before this change is about the "
                                 "roster as it was, and the roster is not published on it.")

    return app
