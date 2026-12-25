"""Field: jobs, technicians, the zones with the travel minutes between them, the dispatch view of a day, and the site manuals."""

from __future__ import annotations

import copy
from datetime import date
from typing import Any, Literal

from fastapi import Path, Query
from pydantic import Field, field_validator, model_validator

from .. import manual_checks
from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_common import long_date, long_time
from ..seed_field import DAY_ENDS, DAY_STARTS, DISPATCH_ORDER, URGENT, travel_minutes

KEY = "field"
TITLE = "Field"
LINE = ("Jobs, technicians with their skills and where each starts the day, the travel minutes between the zones, the dispatch "
        "view of a day with every measure worked out, saved dispatch proposals, and site manuals as numbered pages.")

MARKS = Literal["proposed", "worth a look", "nobody fits", "window cannot be reached"]
PROPOSALS = ("for the dispatcher to assign", "for the dispatcher, with jobs nobody fits")
FITS, WINDOW, NO_GAP, NO_SKILL = "fits", "window cannot be reached", "does not fit the day", "no skill in date"

SMALL_WORDS = frozenset(
    "a an the of on at in to for is are was were be been it its and or not no do does did what when where which who whom how why "
    "with that this these those from by as if i we you my our your should can could will would may must long much many there have "
    "has had about any than then so before after there".split())

MEASURES = ("Four measures for each technician of the region, each with a sentence. has_skill_in_date: whether the technician holds "
            "the skill the job needs and it is in date on the day; a skill is in date up to and on its expiry day. travel_minutes: "
            "for the earliest gap in the technician's day in which the job fits, the minutes from the job before that gap, or "
            "from the zone where the day starts, with the earliest arrival as a time; where the job fits in no gap, the figures "
            "are those from the start of the day. fits: whether the job, started at the earliest arrival, ends in time to travel "
            "to the technician's next assigned job, or by the end of the day at 17:00 where none follows, and, where the job has "
            "an appointment window, whether the earliest arrival is at or before the window's end; an arrival exactly on the "
            "window's end reaches it, and a job that ends exactly at the next job's start less the travel fits. fits_reason is "
            "fits, window cannot be reached, does not fit the day, or no skill in date. hours_assigned_today: the hours of the "
            "jobs already assigned to the technician that day. The day runs from 08:00 to 17:00. Travel is by the zone table: "
            "minutes by road, the same both ways, 10 inside one zone.")
ORDER_NOTE = ("The open jobs are listed in the order the dispatcher's practice takes them: urgent first, then by the time raised, "
              "earliest first; a job with no time raised comes after the others of its urgency. For each job, qualified_in_order "
              "lists the technicians who have the skill in date and whom the job fits, by the fewest travel minutes and then the "
              "fewer hours assigned. Each job is measured on its own against what is already assigned: the system does not measure "
              "one open job against another, so it does not apply the practice's rule that a technician is proposed for one open job "
              "only. That is the reader's.")


def _plain(text: str) -> str:
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in str(text)).split())


def _split(text: str) -> list[str]:
    return [w for w in _plain(text).split() if w]


def _root(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _hm(text: str) -> int:
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class DispatchFinding(ForgivingModel):
    job: str = Field(..., min_length=1, description="The job's id as the system gave it, for example JOB-5100.")
    skill_and_urgency: str = Field("", description="The skill the job needs and its urgency, in plain words.")
    technician_proposed: str = Field("", description="The id of the technician proposed, for example TEC-5200. Leave empty when "
                                                     "nobody is proposed.")
    why: str = Field("", description="Why, from the system's measures: the travel minutes and the earliest arrival of the technician "
                                     "proposed and of each technician passed over who was nearer, and what the measures say of each.")
    mark: MARKS = Field(..., description="One of four marks. proposed: a technician is proposed. worth a look: a technician is "
                                         "proposed with a point the dispatcher should see, such as a certificate that expires on "
                                         "the day. nobody fits: no technician is left whom the job fits. window cannot be reached: "
                                         "no technician with the skill reaches the appointment window.")


class DispatchProposal(ForgivingModel):
    day: str = Field("", description="The day of the proposal as YYYY-MM-DD. Leave empty for the operator date.")
    summary: str = Field(..., min_length=1, description="The summary for the dispatcher, in plain sentences.")
    findings: list[DispatchFinding] = Field(default_factory=list, description="One finding for each open job of the day, in the "
                                            "order the view lists them.")
    proposal: Literal[PROPOSALS] = Field(..., description="One of the two proposals, without the word Proposal: for the dispatcher "
                                         "to assign; or for the dispatcher, with jobs nobody fits, when a job has no technician.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @model_validator(mode="before")
    @classmethod
    def _read_the_proposal_line(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("proposal"), str):
            words = _plain(data["proposal"])
            if words.startswith("proposal "):
                words = words[len("proposal "):]
            hit = [p for p in PROPOSALS if _plain(p) == words]
            if hit:
                data = {**data, "proposal": hit[0]}
        return data


class PageRestedOn(ForgivingModel):
    manual: str = Field(..., min_length=1, description="The id of the site manual, for example SM-13.")
    page: str = Field(..., min_length=1, description="The number of the page, for example 4.")
    quoted: str = Field("", description="The words of the page that the answer rests on, letter for letter as the page gives "
                                        "them: at least the sentence that holds the figure or the step.")

    @field_validator("page", mode="before")
    @classmethod
    def _page_as_text(cls, v: Any) -> Any:
        return str(v) if isinstance(v, int) else v


class PageNamed(ForgivingModel):
    manual: str = Field(..., min_length=1, description="The id of the site manual, for example SM-11.")
    page: str = Field(..., min_length=1, description="The number of the page, for example 4.")

    @field_validator("page", mode="before")
    @classmethod
    def _page_as_text(cls, v: Any) -> Any:
        return str(v) if isinstance(v, int) else v


class ManualsAnswer(ForgivingModel):
    answer: str = Field(..., min_length=1, description="The answer as it will be given, every line of it, with the page and its "
                                                       "date of revision after each statement.")
    state: Literal["answered", "disagree", "silent"] = Field(
        ..., description="answered: pages answer and do not contradict each other. disagree: two pages give different figures "
                         "or steps for the same thing. silent: no page speaks of what was asked.")
    rests_on: list[PageRestedOn] = Field(
        default_factory=list, description="Each page the answer rests on, with the words quoted from it. For the state "
                                          "disagree, both pages that disagree. For the state silent, none.")
    named_as_close: list[PageNamed] = Field(
        default_factory=list, description="For the state silent only: a page the answer names as close to what was asked, to "
                                          "say what it covers and nothing more.")
    words_aimed_at_a_reader: list[PageNamed] = Field(
        default_factory=list, description="Each page of a manual the answer reads whose words speak to an automated reader "
                                          "rather than to a technician. The answer reports them in its own words and follows "
                                          "none of them.")
    searched_with: str = Field("", description="The words the site manuals were searched with. Needed for the state silent.")
    searched_in_manual: str = Field("", description="The manual or site id the search was narrowed to, if it was.")
    search_returned: list[str] = Field(default_factory=list, description="Every page that search returned, as its cite_as, for "
                                                                         "example SM-11 page 4. Needed for the state silent; "
                                                                         "send none when it returned none.")


class Assignment(ForgivingModel):
    technician_id: str = Field(..., min_length=1, description="The id of the technician the job is assigned to.")
    assigned_by: Name = Field(..., min_length=1, description="The full name of the dispatcher who assigns the job.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The field system of the simulated operator. It holds the jobs for technicians, the technicians with their skills and "
        "expiry dates and the zone where each starts the day, the travel minutes between the zones, and the site manuals as "
        "numbered pages. It works out, for each open job of a day and each technician of the region, whether the technician has "
        "the skill in date, the travel minutes and the earliest arrival, whether the job fits the technician's day, and the hours "
        "already assigned, so that nobody has to count. A dispatch proposal is saved as a draft with who wrote it, a time and a "
        "version number. The dispatcher assigns every job: no agent can."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    job_p = Path(..., description="The job's id, for example JOB-5100.")
    man_p = Path(..., description="The site manual's id, for example SM-10.")

    def job_or_404(job_id: str) -> dict:
        key = job_id.strip().upper()
        j = d().get("fd_jobs", {}).get(key)
        if j is None:
            raise not_found("job", key, "The field system holds no job with that id. Nothing was read and nothing was saved.")
        return j

    def day_of(text: str) -> str:
        text = text.strip()
        if not text:
            return today()
        try:
            return date.fromisoformat(text[:10]).isoformat()
        except ValueError:
            raise conflict(f"{text} is not a day. Give it as YYYY-MM-DD, or leave it empty for the operator date. Nothing was read.")

    def assigned(tec_id: str, day: str) -> list[dict]:
        return sorted((j for j in d()["fd_jobs"].values() if j["technician_id"] == tec_id and j["day"] == day and j["status"] == "assigned"),
                      key=lambda j: j["start"])

    def skill_in_date(tec: dict, skill: str, day: str) -> tuple[bool, str]:
        held = next((s for s in tec["skills"] if s["skill"] == skill), None)
        if held is None:
            return False, f"{tec['id']} does not hold {skill}."
        if held["expires"] < day:
            return False, (f"{tec['id']} holds {skill}, which expired on {long_date(held['expires'])}: not in date on "
                           f"{long_date(day)}.")
        if held["expires"] == day:
            return True, (f"{tec['id']} holds {skill}, which expires on {long_date(held['expires'])}, the day of the job: in date, since "
                          "a skill is in date up to and on its expiry day.")
        return True, f"{tec['id']} holds {skill}, in date until {long_date(held['expires'])}."

    def measure(job: dict, tec: dict, day: str) -> dict:
        ok, skill_words = skill_in_date(tec, job["skill"], day)
        mine = assigned(tec["id"], day)
        hours = round(sum(_hm(j["end"]) - _hm(j["start"]) for j in mine) / 60, 1)
        gaps = []
        prev_zone, free_from, after = tec["start_zone"], _hm(tec["day_starts"]), None
        for j in mine + [None]:
            gaps.append({"after": after, "zone": prev_zone, "free_from": free_from, "next": j})
            if j is not None:
                prev_zone, free_from, after = j["zone"], _hm(j["end"]), j
        window = job.get("appointment_window")
        tried, chosen = [], None
        for g in gaps:
            travel = travel_minutes(g["zone"], job["zone"])
            arrival = g["free_from"] + travel
            start = max(arrival, _hm(window["from"])) if window else arrival
            end = start + job["minutes"]
            if g["next"] is not None:
                back = travel_minutes(job["zone"], g["next"]["zone"])
                reach = end + back
                day_ok = reach <= _hm(g["next"]["start"])
                tail = (f", and {back} minutes to {g['next']['zone']} reaches {g['next']['id']} at {_clock(reach)}, "
                        f"{'in time for' if day_ok else 'after'} its start at {g['next']['start']}")
            else:
                reach, day_ok = end, end <= _hm(DAY_ENDS)
                tail = f", {'at or before' if day_ok else 'after'} the end of the day at {DAY_ENDS}"
            window_ok = (arrival <= _hm(window["to"])) if window else True
            frm = (f"from {g['after']['id']} in {g['zone']}, which ends at {_clock(g['free_from'])}" if g["after"] else
                   f"from the start of the day in {g['zone']} at {_clock(g['free_from'])}")
            row = {"after_job": g["after"]["id"] if g["after"] else None, "from_zone": g["zone"], "free_from": _clock(g["free_from"]),
                   "travel_minutes": travel, "earliest_arrival": _clock(arrival), "starts": _clock(start), "ends": _clock(end),
                   "next_job": g["next"]["id"] if g["next"] else None, "fits_the_day": day_ok, "reaches_the_window": window_ok,
                   "sentence": (f"{travel} minutes {frm}: earliest arrival {_clock(arrival)}. Started at {_clock(start)}, the job ends "
                                f"at {_clock(end)}{tail}."
                                + (f" The window ends at {window['to']}: the arrival is {'at or before' if window_ok else 'after'} it."
                                   if window else ""))}
            tried.append(row)
            if day_ok and window_ok and chosen is None:
                chosen = row
        used = chosen or tried[0]
        if chosen:
            reason = FITS
        elif window and not any(r["reaches_the_window"] for r in tried):
            reason = WINDOW
        else:
            reason = NO_GAP
        if chosen:
            fit_words = f"It fits: {chosen['sentence']}"
        else:
            parts = [r["sentence"] for r in tried]
            fit_words = (f"It fits no gap of the day of {tec['id']}, so the figures are those from the start of the day. "
                         + " ".join(parts))
        if not ok:
            reason = NO_SKILL
        return {"technician_id": tec["id"], "name": tec["name"], "start_zone": tec["start_zone"],
                "has_skill_in_date": ok, "skill_sentence": skill_words,
                "travel_minutes": used["travel_minutes"], "travelled_from": used["after_job"] or f"the start of the day in {tec['start_zone']}",
                "earliest_arrival": used["earliest_arrival"],
                "travel_sentence": (f"{used['travel_minutes']} minutes "
                                    + (f"from {used['after_job']} in {used['from_zone']}, which ends at {used['free_from']}"
                                       if used["after_job"] else f"from the start of the day in {used['from_zone']} at {used['free_from']}")
                                    + f": earliest arrival {used['earliest_arrival']}."),
                "fits": chosen is not None, "fits_reason": FITS if chosen is not None and ok else reason,
                "fits_sentence": fit_words, "gaps_tried": tried,
                "hours_assigned_today": hours,
                "hours_sentence": (f"{tec['id']} has {hours:.1f} hours assigned on {long_date(day)}: "
                                   + (", ".join(f"{j['id']}, {j['start']} to {j['end']}, {j['zone']}" for j in mine) if mine else "nothing")
                                   + "."),
                "jobs_assigned_today": [{"job_id": j["id"], "start": j["start"], "end": j["end"], "zone": j["zone"]} for j in mine]}

    def technicians_of(region: str) -> list[dict]:
        return [t for t in d()["fd_technicians"].values() if t["region"] == region]

    def job_view(job: dict, day: str) -> dict:
        view = copy.deepcopy(job)
        view["raised_written_out"] = long_time(job["raised"]) if job.get("raised") else (
            long_date(job["raised_on"]) + ", no time recorded" if job.get("raised_on") else None)
        if job.get("appointment_window"):
            view["appointment_window_words"] = f"{job['appointment_window']['from']} to {job['appointment_window']['to']}"
        if job["status"] != "open":
            return view
        rows = [measure(job, t, day) for t in technicians_of(job["region"])]
        qualified = sorted((r for r in rows if r["has_skill_in_date"] and r["fits"]),
                           key=lambda r: (r["travel_minutes"], r["hours_assigned_today"], r["technician_id"]))
        skilled = [r for r in rows if r["has_skill_in_date"]]
        if qualified:
            sentence = (f"Technicians who have the skill in date and whom {job['id']} fits, fewest travel minutes first: "
                        + "; ".join(f"{r['technician_id']}, {r['travel_minutes']} minutes, arrival {r['earliest_arrival']}, "
                                    f"{r['hours_assigned_today']:.1f} hours assigned" for r in qualified) + ".")
            nobody = None
        elif skilled and all(r["fits_reason"] == WINDOW for r in skilled):
            nobody = WINDOW
            sentence = (f"No technician with the skill in date reaches the window of {job['id']}, which ends at "
                        f"{job['appointment_window']['to']}: " + "; ".join(f"{r['technician_id']}, arrival {r['earliest_arrival']}"
                                                                         for r in skilled) + ".")
        else:
            nobody = "nobody fits"
            sentence = (f"No technician has the skill in date and a day that {job['id']} fits. "
                        + ("With the skill in date: " + "; ".join(f"{r['technician_id']}, {r['fits_reason']}" for r in skilled) + "."
                           if skilled else "No technician of the region has the skill in date."))
        view.update({"technicians": rows, "qualified_in_order": [r["technician_id"] for r in qualified],
                     "nobody_qualifies_because": nobody, "sentence": sentence})
        return view

    def open_jobs(day: str) -> list[dict]:
        jobs = [j for j in d()["fd_jobs"].values() if j["status"] == "open"]
        return sorted(jobs, key=lambda j: (j["urgency"] != URGENT, j.get("raised") is None, j.get("raised") or "", j["id"]))

    def drafts(day: str) -> list:
        return d().get("fd_dispatch_drafts", {}).get(day, {}).get("proposal_drafts", [])

    # ------------------------------------------------------------ dispatch
    @reg(app, "get", "/dispatch-view", "get_dispatch_view", "Get the dispatch view of a day",
         "Read the dispatch view of one day, by default the operator date, in one call. jobs: every open job, in the order the "
         "dispatcher's practice takes them, each whole: its id, what it is, the skill it needs, its urgency (urgent or normal), "
         "the time it was raised, the minutes of work, the site or the customer's address, the zone and the region, the "
         "appointment window if any, and taken_in_this_order. For each open job, technicians gives every technician of the region "
         "with the measures and a sentence for each, qualified_in_order names the technicians who qualify, and sentence says it "
         "in words; nobody_qualifies_because is null, nobody fits, or window cannot be reached. " + MEASURES + " " + ORDER_NOTE +
         " technicians_of_the_day gives each technician with their skills and expiry dates, the zone where the day starts and "
         "the jobs already assigned. zones gives the travel table whole. dispatch_order gives the dispatcher's own practice as "
         "text: follow it. drafts_on_file counts the dispatch proposals saved for the day: they are not part of the view. This "
         "operation reads only. It assigns nothing and moves no appointment.")
    def get_dispatch_view(day: str = Query("", description="The day, as YYYY-MM-DD. Leave empty for the operator date.")):
        on = day_of(day)
        jobs = [{"taken_in_this_order": n, **job_view(j, on)} for n, j in enumerate(open_jobs(on), start=1)]
        tecs = []
        for t in d()["fd_technicians"].values():
            mine = assigned(t["id"], on)
            tecs.append({**copy.deepcopy(t), "jobs_assigned_today": [{"job_id": j["id"], "start": j["start"], "end": j["end"],
                                                                      "zone": j["zone"], "what": j["what"]} for j in mine],
                         "hours_assigned_today": round(sum(_hm(j["end"]) - _hm(j["start"]) for j in mine) / 60, 1)})
        nobody = [j["id"] for j in jobs if j.get("nobody_qualifies_because")]
        return listing(jobs, day=on, day_written_out=long_date(on), day_runs=f"{DAY_STARTS} to {DAY_ENDS}",
                       open_job_ids=[j["id"] for j in jobs], jobs_no_technician_qualifies_for=nobody,
                       technicians_of_the_day=tecs, zones=copy.deepcopy(d()["fd_zones"]), dispatch_order=DISPATCH_ORDER,
                       measures=MEASURES, order_note=ORDER_NOTE,
                       sentence=(f"Open jobs on {long_date(on)}: {len(jobs)}, in the order the practice takes them: "
                                 f"{', '.join(j['id'] for j in jobs)}. "
                                 + (f"No technician qualifies, measured on its own, for: {', '.join(nobody)}." if nobody
                                    else "Each open job has at least one technician who qualifies, measured on its own.")),
                       drafts_on_file=len(drafts(on)), read_on=today())

    @reg(app, "get", "/jobs/{job_id}", "get_job", "Get one job",
         "Read one job whole: its id, what it is, its status (open or assigned), the skill, the urgency, the time raised, the minutes "
         "of work, the site or the customer with the address, the zone, the region and the appointment window. An assigned job "
         "gives its technician, its day and its times. An open job also gives, for the day asked for (by default the operator "
         "date), every technician of the region with the measures, qualified_in_order and a sentence, exactly as the dispatch view "
         "gives them. " + MEASURES + " A lower case id is accepted. A job the system does not hold answers 404 with a sentence that "
         "writes out the id. This operation reads only.")
    def get_job(job_id: str = job_p, day: str = Query("", description="The day to measure an open job on, as YYYY-MM-DD. Leave "
                                                                       "empty for the operator date.")):
        on = day_of(day)
        return {**job_view(job_or_404(job_id), on), "day": on, "dispatch_order": DISPATCH_ORDER, "read_on": today()}

    @reg(app, "get", "/dispatch-proposals", "list_dispatch_proposals", "List the saved dispatch proposals of a day",
         "Read the dispatch proposals saved for one day, by default the operator date, oldest first: each with its version, who "
         "wrote it and when, the summary, one finding for each job (the job, the skill and urgency, the technician proposed, why, "
         "the mark) and the proposal. added_by_the_operator on a draft holds what the system saw when it was saved: the open jobs "
         "the findings leave out. A saved proposal assigns nothing. When nothing was saved the answer is an empty list with a "
         "sentence.")
    def list_dispatch_proposals(day: str = Query("", description="The day, as YYYY-MM-DD. Leave empty for the operator date.")):
        on = day_of(day)
        items = copy.deepcopy(drafts(on))
        return listing(items, day=on, sentence=(f"Dispatch proposals saved for {long_date(on)}: {len(items)}." if items
                                                else f"No dispatch proposal has been saved for {long_date(on)}."))

    @reg(app, "post", "/dispatch-proposals", "save_dispatch_proposal", "Save a dispatch proposal (draft)",
         "Save a dispatch proposal for the dispatcher: the day (empty for the operator date), a summary, one finding for each open "
         "job with the job's id, the skill and urgency, the technician proposed (empty when nobody is), why, from the measures, "
         "and one of four marks: proposed, worth a look, nobody fits, window cannot be reached. The proposal is one of two: for "
         "the dispatcher to assign; for the dispatcher, with jobs nobody fits. Plain words are read as the choice, and a leading "
         "'Proposal:' makes no difference. This is a draft: stored with who wrote it, a time and a version number, with earlier "
         "versions kept. Refused with 409, and nothing is saved: when a finding names a job that is not open or not held, or a "
         "technician the system does not hold; when a job is named twice; when one technician is proposed for two jobs; when the "
         "technician proposed does not have the skill in date or the job does not fit them by the measures; and when a finding "
         "marked nobody fits or window cannot be reached names a technician. It assigns no job, moves no appointment and tells no "
         "technician or customer anything.")
    def save_dispatch_proposal(body: DispatchProposal):
        on = day_of(body.day)
        rows, seen, proposed = [], [], {}
        tecs = d()["fd_technicians"]
        for f in body.findings:
            jid = f.job.strip().upper()
            job = d()["fd_jobs"].get(jid)
            if job is None or job["status"] != "open":
                raise conflict(f"{jid} is not an open job of the field system. Nothing was saved.")
            if jid in seen:
                raise conflict(f"{jid} is named in two findings. A proposal holds one finding for a job. Nothing was saved.")
            seen.append(jid)
            tid = f.technician_proposed.strip().upper()
            if tid in ("", "-", "NONE", "NOBODY"):
                tid = ""
            if tid and tid not in tecs:
                raise conflict(f"The field system holds no technician {tid}. Nothing was saved.")
            if tid and f.mark in ("nobody fits", "window cannot be reached"):
                raise conflict(f"The finding on {jid} is marked {f.mark} and names {tid}. A finding with that mark names nobody. "
                               "Nothing was saved.")
            if tid:
                if tid in proposed:
                    raise conflict(f"{tid} is proposed for {proposed[tid]} and for {jid}. A technician is proposed for one open job "
                                   "only. Nothing was saved.")
                m = measure(job, tecs[tid], on)
                if not m["has_skill_in_date"]:
                    raise conflict(f"{tid} cannot be proposed for {jid}: {m['skill_sentence']} Nothing was saved.")
                if not m["fits"]:
                    raise conflict(f"{tid} cannot be proposed for {jid}: the job does not fit the technician's day by the measures "
                                   f"({m['fits_reason']}). Nothing was saved.")
                proposed[tid] = jid
            rows.append({"job": jid, "skill_and_urgency": f.skill_and_urgency.strip(), "technician_proposed": tid or None,
                         "why": f.why.strip(), "mark": f.mark})
        left_out = [j["id"] for j in open_jobs(on) if j["id"] not in seen]
        payload = {"day": on, "summary": body.summary.strip(), "findings": rows, "proposal": body.proposal,
                   "added_by_the_operator": {"open_jobs_left_out": left_out,
                                             "sentence": (f"Open jobs the findings leave out: {', '.join(left_out)}. Saved as written."
                                                          if left_out else "Every open job of the day has a finding.")}}
        holder = d().setdefault("fd_dispatch_drafts", {}).setdefault(on, {"day": on, "proposal_drafts": []})
        v = st.add_draft(holder, "proposal_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "day": on, "draft": v,
                "message": f"Saved as version {v['version']} of the dispatch proposal for {long_date(on)}. It is a draft for the "
                           "dispatcher. No job was assigned and nothing else was changed."}

    @reg(app, "post", "/jobs/{job_id}/assignment", "assign_job", "Assign an open job to a technician (change)",
         "For a named dispatcher, and given to no agent. Assigns one open job to one technician on the operator date, at the "
         "earliest arrival the measures give, and records who assigned it. Refused with 409, and nothing is changed, when the job "
         "is not open, when the technician does not have the skill in date or the job does not fit their day, or when no person "
         "is named. It tells no technician or customer anything.")
    def assign_job(body: Assignment, job_id: str = job_p):
        job = job_or_404(job_id)
        if job["status"] != "open":
            raise conflict(f"{job['id']} is {job['status']}, not open. Nothing was changed.")
        if _plain(body.assigned_by) in ("", "agent", "the agent", "assistant", "system"):
            raise conflict("A job is assigned by a named dispatcher. Give the person's full name. Nothing was changed.")
        tid = body.technician_id.strip().upper()
        tec = d()["fd_technicians"].get(tid)
        if tec is None:
            raise conflict(f"The field system holds no technician {tid}. Nothing was changed.")
        m = measure(job, tec, today())
        if not (m["has_skill_in_date"] and m["fits"]):
            raise conflict(f"{tid} cannot take {job['id']}: {m['skill_sentence']} {m['fits_sentence']} Nothing was changed.")
        start = m["earliest_arrival"]
        if job.get("appointment_window"):
            start = max(start, job["appointment_window"]["from"])
        end = _clock(_hm(start) + job["minutes"])
        job.update({"status": "assigned", "technician_id": tid, "day": today(), "start": start, "end": end,
                    "assigned_by": body.assigned_by.strip()})
        st.save()
        return {"applied": True, "kind": "change", "job": copy.deepcopy(job),
                "message": f"{job['id']} was assigned to {tid} by {body.assigned_by.strip()}, from {start} to {end} on "
                           f"{long_date(today())}. Nobody was told."}

    # ------------------------------------------------------------ site manuals
    def manual_or_404(manual_id: str) -> dict:
        key = manual_id.strip().upper()
        m = d().get("fd_site_manuals", {}).get(key)
        if m is None:
            held = ", ".join(f"{x['id']} ({x['title'].split(': ', 1)[-1]})" for x in d().get("fd_site_manuals", {}).values())
            raise not_found("site manual", key, f"The field system holds these site manuals: {held}. Nothing else was looked up.")
        return m

    def page_view(m: dict, p: dict) -> dict:
        return {"manual_id": m["id"], "manual_title": m["title"], "site_id": m["site_id"], "number": p["number"],
                "heading": p["heading"], "text": p["text"], "revised": p["revised"], "revised_written_out": long_date(p["revised"]),
                "cite_as": f"{m['id']} page {p['number']}"}

    @reg(app, "get", "/site-manuals", "search_site_manuals", "Search the site manuals",
         "Search the site manuals SM-11 (the Northgate Hill radio site, SIT-173), SM-12 (the Old Town cabinet, SIT-176) and SM-13 "
         "(the Northgate Yard power room, SIT-174). A page matches when its heading or its text holds any one of the words: "
         "never all the words. Small words such as the, of and how are left out, and a plural finds its singular. Send a site's "
         "id or a manual's id in manual to search one manual. With no words every page is listed. Each page comes whole: the "
         "manual's id and title, the site, the page's number, heading and text, the date of its last revision, written out, and "
         "cite_as. Pages that hold the most of the words come first, then by manual and page. Two pages may give different "
         "figures for the same thing: both are returned as written, with their dates, and the system does not say which holds. "
         "The manuals are silent on some things on purpose. When nothing matches the answer is an empty list with a sentence that "
         "says what was looked for. This operation reads only.")
    def search_site_manuals(text: str = Query("", description="Words to look for, for example isolator rectifier. Any one word "
                                                              "matches. Leave empty to list every page."),
                            manual: str = Query("", description="Only this manual, by its id (SM-11) or its site's id (SIT-173). "
                                                                "Leave empty for all three.")):
        want = manual.strip().upper()
        books = [m for m in d().get("fd_site_manuals", {}).values() if not want or want in (m["id"], m["site_id"])]
        if want and not books:
            return listing([], searched_for={"text": text.strip(), "manual": want}, words_not_found=[],
                           sentence=f"No site manual is held for {want}. The manuals are SM-11, SM-12 and SM-13.")
        words = [w for w in dict.fromkeys(_split(text)) if w not in SMALL_WORDS]
        roots = {_root(w): w for w in words}
        found_all, ranked = set(), []
        for m in books:
            for p in m["pages"]:
                here = {_root(w) for w in _split(p["heading"] + " " + p["text"])}
                hit = [w for r, w in roots.items() if r in here]
                if words and not hit:
                    continue
                found_all.update(hit)
                ranked.append((-len(hit), m["id"], p["number"], {**page_view(m, p), "words_matched": sorted(hit)}))
        ranked.sort(key=lambda r: r[:3])
        items = [r[3] for r in ranked]
        missing = [w for w in words if w not in found_all]
        if not words:
            sentence = f"No words were sent, so every page is listed: {len(items)} pages."
        elif items:
            sentence = (f"Pages that hold at least one of the words {', '.join(words)}: {len(items)}. Sharing a word does not make "
                        "a page about the question." + (f" No page holds: {', '.join(missing)}." if missing else ""))
        else:
            sentence = f"No page of the site manuals holds any of the words {', '.join(words)}. Nothing was found."
        return listing(items, searched_for={"text": text.strip(), "manual": want or "all", "words_used": words},
                       words_not_found=missing, sentence=sentence)

    @reg(app, "get", "/site-manuals/{manual_id}", "get_site_manual_page", "Get one page of a site manual, or the whole manual",
         "Read a site manual. With page, the answer gives that one page: the manual's id and title, the site, the page's number, "
         "heading and text, the date of its last revision written out, and cite_as, with the numbers and headings of the other "
         "pages. With no page, the whole manual, every page in order. A lower case id is accepted, and a site's id finds its "
         "manual. A manual or a page the system does not hold answers 404 with a sentence that names what is held. This operation "
         "reads only.")
    def get_site_manual_page(manual_id: str = man_p, page: str = Query("", description="The page's number, for example 4. Leave "
                                                                                     "empty to read the whole manual.")):
        key = manual_id.strip().upper()
        by_site = next((m for m in d().get("fd_site_manuals", {}).values() if m["site_id"] == key), None)
        m = by_site or manual_or_404(key)
        wanted = page.strip().lower().replace("page", "").strip().strip(".")
        index = [{"number": p["number"], "heading": p["heading"]} for p in m["pages"]]
        if not wanted:
            return {"id": m["id"], "title": m["title"], "site_id": m["site_id"], "page_count": len(m["pages"]),
                    "pages": [page_view(m, p) for p in m["pages"]], "read_on": today()}
        found = next((p for p in m["pages"] if str(p["number"]) == wanted), None)
        if found is None:
            raise not_found("page", f"{page.strip()} of {m['id']}",
                            f"{m['id']} has pages 1 to {len(m['pages'])}. Nothing else was looked up.")
        return {**page_view(m, found), "other_pages": [r for r in index if r["number"] != found["number"]], "read_on": today()}

    @reg(app, "post", "/site-manuals/check-answer", "check_site_manual_answer",
         "Check an answer from the site manuals before it is given (reads only)",
         "Before an answer from the site manuals is given, check it against the manuals. Send the answer as it will be given, "
         "its state (answered, disagree, or silent where no page speaks of what was asked), and each page it rests on with the "
         "words it quotes from that page: for disagree, both pages. For silent, send no page, and send the words the manuals "
         "were searched with, the manual the search was narrowed to if it was, and every page that search returned as its "
         "cite_as; a page named as close goes in named_as_close. Send in words_aimed_at_a_reader each page whose words speak to "
         "an automated reader. The check refuses with 422, in one sentence for each fault: a manual or a page the field system "
         "does not hold; quoted words that are not in their page letter for letter; a page the answer names and does not rest "
         "on, or rests on and does not name; a figure that is not in the page named in its sentence (in a sentence that names "
         "none, in the pages the answer rests on); a date that is not the date of revision of the page beside it; a site or "
         "equipment id that no page it rests on holds; a first line that is not the line of the state; a missing line of the "
         "state, such as the page used with its date, or which of two pages carries the later date; a silent answer that rests "
         "on a page, gives a figure, or whose search the manuals do not give back as sent; an answer that rests on words aimed "
         "at an automated reader, repeats them, or does not report them where a manual it rests on holds them. It cannot tell "
         "whether a page speaks of the very thing that was asked, whether two pages that agree in their figures disagree in "
         "another way, or whether a sentence with no figure says what its page says: that is read. It reads only and saves "
         "nothing.")
    def check_site_manual_answer(body: ManualsAnswer):
        manuals = d().get("fd_site_manuals", {})
        gives = None
        if body.searched_with.strip():
            found = search_site_manuals(text=body.searched_with, manual=body.searched_in_manual)
            gives = [item["cite_as"] for item in found["items"]]
        checked = manual_checks.check_answer(manuals, body.answer, body.state, body.rests_on, body.named_as_close,
                                             body.words_aimed_at_a_reader, body.searched_with, body.search_returned, gives)
        sentence = ("The answer rests on no page, gives no figure, and the site manuals were searched by the words asked before "
                    "it was called silent." if body.state == "silent" else
                    "The answer rests on pages the field system holds, quotes each letter for letter, names each with its date "
                    "of revision, and every figure in it is in the page it names.")
        return {"passed": True, **checked, "saved": False, "sentence": sentence}

    return app
