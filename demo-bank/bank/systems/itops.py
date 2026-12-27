"""IT operations: incidents, monitoring metrics, dashboards, recent changes and runbooks. It reads and drafts. It never changes a service."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import FiniteNumber, NameOrAgent
from ..seed_itops import DEPENDS_ON, MEASURE_NOTES, NOW_TIME, UNITS

KEY = "itops"
TITLE = "IT operations"
LINE = "Incidents, monitoring metrics, dashboards, recent changes and runbooks. It never runs a runbook step or changes a service."

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")
IDS = re.compile(r"\b(?:INC|ITC|ALT|DASH)-\d{4}\b")
QUOTED = re.compile(r"\"([^\"]+)\"|“([^”]+)”")
MINUTES = re.compile(r"(?<![\d.,:])(\d[\d,]*)(?:\s*|-)min(?:ute)?s?\b", re.I)
NUM = r"(\d[\d,]*(?:\.\d+)?)"
UNIT_FIGURES = re.compile(r"(?<![\w.,:])" + NUM + r"(?:\s*(?:to|and)\s+" + NUM + r")?\s*"
                          r"(?:ms\b|milliseconds?\b|percentage points?\b|percent\b|%|per minute\b|a minute\b)", re.I)
DURATIONS = ("detect", "acknowledge", "mitigate", "resolve", "customer_impact")


def plain(text) -> str:
    """Words as the checks compare them: curly quotes made straight, white space made single, end marks stripped."""
    t = str(text).replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(t.split()).strip(" .,;:!?\"'")


def is_stamp(text: str) -> bool:
    """Whether a text is a time written YYYY-MM-DDTHH:MM that a calendar and a clock hold."""
    try:
        return bool(STAMP.match(text) and datetime.fromisoformat(text))
    except ValueError:
        return False


def minutes_between(a: str, b: str) -> int:
    return int((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() // 60)


def spoken(stamp: str) -> str:
    """A time as day, short month and year with the clock time, for example 15 Nov 2026, 14:02."""
    t = datetime.fromisoformat(stamp)
    return f"{t.day} {MONTHS[t.month - 1]} {t.year}, {t:%H:%M}"


def length_words(m: int) -> str:
    if abs(m) < 60:
        return f"{m} minute{'' if abs(m) == 1 else 's'}"
    h, rest = divmod(abs(m), 60)
    return f"{m} minutes ({h} hour{'' if h == 1 else 's'} {rest} minute{'' if rest == 1 else 's'})"


def first_upper(s: str) -> str:
    return s[:1].upper() + s[1:]


def figure(v) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


def gaps_of(pts: list[dict], sel: list[dict]) -> list[dict]:
    """Each stretch with no sample, where two samples in the selection are more than 1.5 steps apart."""
    gaps = []
    if len(pts) > 2:
        tt = [datetime.fromisoformat(p["time"]) for p in pts]
        diffs = sorted((b - a).total_seconds() / 60 for a, b in zip(tt, tt[1:]))
        step = diffs[len(diffs) // 2]
        for a, b, p, q in zip(tt, tt[1:], pts, pts[1:]):
            minutes = (b - a).total_seconds() / 60
            if minutes > 1.5 * step and p in sel and q in sel:
                gaps.append({"last_sample_before": p["time"], "next_sample_after": q["time"], "minutes_without_data": int(minutes)})
    return gaps


def entries_of(inc: dict) -> list[dict]:
    """The timeline and the chat of an incident as one list of (time, who, text), in time order."""
    rows = [{"time": t["time"], "who": t["who"], "text": t["entry"], "kind": "timeline"} for t in inc["timeline"]]
    rows += [{"time": c["time"], "who": c["who"], "text": c["text"], "kind": "chat"} for c in inc.get("chat", [])]
    return sorted(rows, key=lambda r: r["time"])


def review_times(inc: dict, started_at: str = "", mitigated_at: str = "", impact_ended_at: str = "") -> tuple[dict, list[str]]:
    """The moments the durations of a closed incident run between, and a sentence for each time given that the timeline does not hold."""
    rows, faults = entries_of(inc), []

    def moment(value: str, what: str):
        v = value.strip()
        if not v:
            return ""
        hits = sorted({r["time"] for r in rows if r["time"] == v or (len(v) == 5 and r["time"][11:] == v)})
        if len(hits) == 1:
            return hits[0]
        faults.append(f"{v}, given as the {what}, is on the timeline of {inc['incident_id']} on two days: give the date too" if hits else
                      f"{inc['incident_id']} has no timeline or chat entry at {v}, given as the {what}")
        return None

    started = moment(started_at, "start") or rows[0]["time"]
    ack = next((r["time"] for r in rows if r["kind"] == "timeline" and r["time"] >= inc["opened_at"] and r["text"].startswith("Acknowledged")), "")
    return {"started": started, "detected": inc["opened_at"], "acknowledged": ack, "mitigated": moment(mitigated_at, "mitigation") or "",
            "impact_ended": moment(impact_ended_at, "end of customer impact") or inc["resolved_at"], "resolved": inc["resolved_at"]}, faults


def review_durations(times: dict) -> dict:
    pairs = {"detect": ("started", "detected"), "acknowledge": ("detected", "acknowledged"), "mitigate": ("started", "mitigated"),
             "resolve": ("started", "resolved"), "customer_impact": ("started", "impact_ended")}
    return {k: {"from": times[a], "to": times[b], "minutes": minutes_between(times[a], times[b])}
            for k, (a, b) in pairs.items() if times[a] and times[b]}


class SourceQuote(BaseModel):
    record: str = Field(..., min_length=1, description="Where the words are: the incident id (with time, one entry of its timeline or chat; "
                                                       "without, its title, report, alert text or resolution note), a change id, an alert id, "
                                                       "or a service name for its runbook.")
    time: str = Field("", description="For an entry of the timeline or the chat: its time as YYYY-MM-DDTHH:MM. Leave empty otherwise.")
    step: int = Field(0, description="For a step of a runbook: its number. Leave 0 otherwise.")
    words: str = Field(..., min_length=1, description="The words, copied letter for letter from that record.")


class Reading(BaseModel):
    service: str = Field(..., min_length=1, description="The service, for example payment-service.")
    measure: str = Field(..., min_length=1, description="The measure as the system names it, for example latency_p95_ms.")
    time: str = Field(..., min_length=1, description="The time of the sample, YYYY-MM-DDTHH:MM.")
    value: FiniteNumber = Field(..., description="The value of the sample, as the system gives it.")


class Length(BaseModel):
    from_time: str = Field(..., min_length=1, description="The first time, YYYY-MM-DDTHH:MM.")
    to_time: str = Field(..., min_length=1, description="The second time, YYYY-MM-DDTHH:MM.")
    minutes: int = Field(..., description="The minutes from the first time to the second, as the system worked them out.")


class Rise(BaseModel):
    service: str = Field(..., min_length=1, description="The service, for example payment-service.")
    measure: str = Field(..., min_length=1, description="The measure as the system names it.")
    from_time: str = Field(..., min_length=1, description="The time of the earlier sample, YYYY-MM-DDTHH:MM.")
    to_time: str = Field(..., min_length=1, description="The time of the later sample, YYYY-MM-DDTHH:MM.")
    difference: FiniteNumber = Field(..., description="The later value less the earlier one, as the system worked it out.")


class Duration(BaseModel):
    what: str = Field(..., description="Which duration: detect, acknowledge, mitigate, resolve or customer_impact.")
    minutes: int = Field(..., description="Its minutes, as the system worked them out.")


class Assessment(BaseModel):
    what_is_happening: str = Field(..., min_length=1, description="What is happening now, in plain sentences, with the times that matter.")
    likely_cause: str = Field(..., min_length=1, description="The most likely cause. Say if it is not yet known.")
    evidence_for: list[str] = Field(default_factory=list, description="Each fact that supports the likely cause, with the record or measure it came from.")
    evidence_against: list[str] = Field(default_factory=list, description="Each fact that weighs against it, or the checks that could still prove it wrong.")
    next_checks: list[str] = Field(default_factory=list, description="What to check next, in order. These are checks to read, not steps to run.")
    customer_impact: str = Field("", description="What customers experience and how many are affected, if the data shows it.")
    confidence: str = Field("medium", description="How sure you are: low, medium or high.")
    quotes: list[SourceQuote] = Field(default_factory=list, description="Optional. Each passage the assessment quotes, with the record it is from.")
    readings: list[Reading] = Field(default_factory=list, description="Optional. Each sample whose value or time the assessment gives.")
    lengths: list[Length] = Field(default_factory=list, description="Optional. Each length of time the assessment gives, as work_out_incident_figures gave it.")
    rises: list[Rise] = Field(default_factory=list, description="Optional. Each rise or fall of a measure the assessment gives, as work_out_incident_figures gave it.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class TimelineEntry(BaseModel):
    time: str = Field(..., min_length=1, description="When it happened, as YYYY-MM-DDTHH:MM.")
    event: str = Field(..., min_length=1, description="What happened, in one plain sentence.")


class ReviewAction(BaseModel):
    action: str = Field(..., min_length=1, description="The action that would stop this happening again, in one plain sentence.")
    owner: str = Field("", description="Leave empty. A person assigns the owner.")
    due: str = Field("", description="Leave empty. A person sets the date.")


class PostIncidentReview(BaseModel):
    timeline: list[TimelineEntry] = Field(..., min_length=1, description="The timeline from first cause to close, in time order.")
    root_cause: str = Field(..., min_length=1, description="The root cause, in plain sentences. Say what was first assumed and why that was wrong, if it was.")
    what_went_well: list[str] = Field(default_factory=list, description="What went well.")
    what_did_not: list[str] = Field(default_factory=list, description="What did not go well.")
    actions: list[ReviewAction] = Field(default_factory=list, description="Actions to stop it happening again. Owners stay empty.")
    quotes: list[SourceQuote] = Field(default_factory=list, description="Optional. Each passage the review quotes, with the record and time it is from.")
    started_at: str = Field("", description="Optional. The timeline or chat time the durations start from, YYYY-MM-DDTHH:MM. Empty: the first entry of the timeline.")
    mitigated_at: str = Field("", description="Optional. The timeline or chat time the impact was mitigated, YYYY-MM-DDTHH:MM.")
    impact_ended_at: str = Field("", description="Optional. The timeline or chat time customer impact ended, YYYY-MM-DDTHH:MM. Empty: the time it was resolved.")
    durations: list[Duration] = Field(default_factory=list, description="Optional. Each duration the review gives, as work_out_review_durations gave it.")
    lengths: list[Length] = Field(default_factory=list, description="Optional. Any other length of time the review gives, as work_out_review_durations gave it.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds IT incidents, monitoring metrics, dashboards, change records and runbooks. It only reads and keeps drafts. "
                                  "There is no operation that runs a runbook step or changes a system.")
    st = ctx.store
    d = lambda: st.data
    inc_p = Path(..., description="Incident id, for example INC-7001.")

    def now() -> datetime:
        return datetime.fromisoformat(f"{ctx.settings.bank_today.isoformat()}T{NOW_TIME}")

    def inc_or_404(i):
        x = d()["itops_incidents"].get(i)
        if not x:
            raise not_found("incident", i, "Use list_incidents to find ids.")
        return x

    @reg(app, "get", "/incidents", "list_incidents", "List incidents",
         "List incidents: incident_id, title, status (open or closed), severity, when it opened, the alert that raised it and the services affected. "
         "Filter by status. Start here to see what needs attention, then read one with get_incident.")
    def list_incidents(status: str = Query("", description="Only incidents with this status: open or closed. Leave empty for all.")):
        keys = ("incident_id", "title", "status", "severity", "opened_at", "alert_id", "services_affected")
        rows = [{k: i[k] for k in keys} for i in d()["itops_incidents"].values() if not status or i["status"] == status]
        rows.sort(key=lambda r: (r["opened_at"], r["incident_id"]), reverse=True)
        return listing(rows)

    @reg(app, "get", "/incidents/{incident_id}", "get_incident", "Get one incident in full",
         "Read one incident: what was reported and when, the alert that raised it, the services affected, the timeline so far (who did what and when), "
         "the linked change records in full, the resolution note if it is closed, the incident chat where one was kept (time, who and text), "
         "and any saved assessments and post-incident reviews. It does not hold metrics: read them with get_service_metrics.")
    def get_incident(incident_id: str = inc_p):
        i = inc_or_404(incident_id)
        changes = [d()["itops_changes"][c] for c in i["linked_change_ids"]]
        return {**{k: v for k, v in i.items() if k != "linked_change_ids"}, "linked_changes": changes,
                "service_clock": f"{ctx.settings.bank_today.isoformat()}T{NOW_TIME}"}

    @reg(app, "get", "/metrics", "get_service_metrics", "Get metrics of a service",
         "Read the monitoring metrics of one service: for each measure (error rate, 95th percentile latency, volume and others) the unit, what it means, "
         "the time series (time and value), a summary (first, minimum, maximum, latest) and any gap where samples are missing. Filter by date or time "
         "with date_from and date_to, written as YYYY-MM-DD or YYYY-MM-DDTHH:MM. Some measures come from the monitoring collector and some from the "
         "service's own log: the description of each measure says which.")
    def get_service_metrics(service: str = Query(..., description="The service name, for example payment-service."),
                            date_from: str = Query("", description="First time to include, YYYY-MM-DD or YYYY-MM-DDTHH:MM. Leave empty for no limit."),
                            date_to: str = Query("", description="Last time to include, YYYY-MM-DD or YYYY-MM-DDTHH:MM. Leave empty for no limit.")):
        all_series = d()["itops_metrics"].get(service)
        if not all_series:
            raise not_found("service", service, "Services with metrics: " + ", ".join(sorted(d()["itops_metrics"])) + ".")
        start, end = bound(date_from, False), bound(date_to, True)
        out = {}
        for measure, pts in all_series.items():
            sel = [p for p in pts if (not start or p["time"] >= start) and (not end or p["time"] <= end)]
            vals = [p["value"] for p in sel]
            gaps = gaps_of(pts, sel)
            out[measure] = {"unit": UNITS.get(measure, ""), "meaning": MEASURE_NOTES.get(measure, ""),
                            "points": sel, "gaps": gaps,
                            "summary": ({"first": vals[0], "minimum": min(vals), "maximum": max(vals), "latest": vals[-1]} if vals else {})}
        return {"service": service, "date_from": date_from, "date_to": date_to, "measures": out}

    @reg(app, "get", "/dashboards/{dashboard_id}", "get_dashboard_snapshot", "Get a dashboard snapshot",
         "Read a snapshot of a monitoring dashboard as it stands now: each panel with its latest value, the time of that sample, the thresholds and a status "
         "(ok, warning, critical, no data). The certificate dashboard lists every certificate with its expiry time and whether it has expired. "
         "Dashboards: DASH-1001 payments health, DASH-1002 card authorisation health, DASH-1003 certificate expiry, DASH-1004 statement service.")
    def get_dashboard_snapshot(dashboard_id: str = Path(..., description="Dashboard id, for example DASH-1001.")):
        dash = d()["itops_dashboards"].get(dashboard_id)
        if not dash:
            raise not_found("dashboard", dashboard_id, "Dashboards: " + ", ".join(sorted(d()["itops_dashboards"])) + ".")
        as_of = now()
        panels = []
        for p in dash["panels"]:
            if p["kind"] == "certificates":
                rows = []
                for c in d()["itops_certificates"]:
                    left = datetime.fromisoformat(c["expires_at"]) - as_of
                    state = "expired" if left.total_seconds() <= 0 else ("expires within 30 days" if left.days < 30 else "valid")
                    rows.append({**c, "status": state, "days_left": left.days if left.total_seconds() > 0 else 0})
                panels.append({"title": p["title"], "kind": "certificates", "rows": rows})
                continue
            pts = [q for q in d()["itops_metrics"].get(p["service"], {}).get(p["measure"], []) if datetime.fromisoformat(q["time"]) <= as_of]
            if not pts:
                panels.append({"title": p["title"], "service": p["service"], "measure": p["measure"], "status": "no data"})
                continue
            last = pts[-1]
            status = "ok"
            if p["crit"] and last["value"] >= p["crit"]:
                status = "critical"
            elif p["warn"] and last["value"] >= p["warn"]:
                status = "warning"
            panels.append({"title": p["title"], "service": p["service"], "measure": p["measure"], "unit": UNITS.get(p["measure"], ""),
                           "latest_value": last["value"], "latest_sample_time": last["time"], "warning_at": p["warn"], "critical_at": p["crit"],
                           "status": status})
        return {"dashboard_id": dashboard_id, "title": dash["title"], "as_of": as_of.isoformat(timespec="minutes"), "panels": panels}

    @reg(app, "get", "/changes", "list_recent_changes", "List recent changes",
         "List change records implemented in the last N hours before now: change_id, service, title, type, when it was implemented, who did it, who "
         "approved it, the plan time if it differed, the description and any note. Filter by service. An empty list means no change was made in that "
         "window, which is itself evidence. Use a larger number of hours to look back further.")
    def list_recent_changes(service: str = Query("", description="Only changes to this service, for example payment-service. Leave empty for all."),
                            hours: int = Query(24, ge=1, le=720, description="How many hours back from now to look. 24 is one day, 168 is one week.")):
        cutoff = now() - timedelta(hours=hours)
        rows = [c for c in d()["itops_changes"].values()
                if (not service or c["service"] == service) and cutoff <= datetime.fromisoformat(c["implemented_at"]) <= now()]
        rows.sort(key=lambda c: (c["implemented_at"], c["change_id"]), reverse=True)
        return {"count": len(rows), "from": cutoff.isoformat(timespec="minutes"), "to": now().isoformat(timespec="minutes"), "service": service, "items": rows}

    @reg(app, "get", "/runbooks/{service}", "get_runbook", "Get the runbook of a service",
         "Read the runbook of a service: the numbered steps an on-call engineer follows, and who may run each step. Some steps need the approval of the "
         "incident manager or the change manager. This system cannot run any step: it only tells you what the runbook says.")
    def get_runbook(service: str = Path(..., description="The service name, for example payment-service.")):
        r = d()["itops_runbooks"].get(service)
        if not r:
            raise not_found("runbook", service, "Runbooks exist for: " + ", ".join(sorted(d()["itops_runbooks"])) + ".")
        return r

    # ------------------------------------------------------------ searches and sums that only read

    def bound(value: str, end: bool) -> str:
        v = value.strip()
        if not v:
            return ""
        for stamp in (v, v + ("T23:59" if end else "T00:00")):
            if is_stamp(stamp):
                return stamp
        raise HTTPException(422, f"{v} is not a date or a time the system can read. Write YYYY-MM-DD or YYYY-MM-DDTHH:MM. Nothing was read.")

    def stamp_or_422(value: str, what: str) -> str:
        v = value.strip()
        if not is_stamp(v):
            raise HTTPException(422, f"Give the {what} as YYYY-MM-DDTHH:MM, for example 2026-11-24T08:20, so that a time after midnight keeps its "
                                     f"own date. Nothing was worked out.")
        return v

    def sample(service: str, measure: str, time: str):
        pts = d()["itops_metrics"].get(service, {}).get(measure)
        if pts is None:
            return None, f"{service} has no measure {measure} in the system"
        hit = next((p for p in pts if p["time"] == time), None)
        if hit is None:
            return None, f"{service} has no sample of {measure} at {time}"
        return hit["value"], ""

    def relation(service: str, affected: list[str]) -> str:
        if service in affected:
            return "a service affected by the incident"
        users = [s for s in affected if service in DEPENDS_ON.get(s, [])]
        if users:
            return f"a service that {', '.join(users)} depends on"
        return "neither a service affected by the incident nor one they depend on"

    @reg(app, "get", "/changes/search", "list_matching_changes", "Search change records",
         "Search the change records by service, by the services a service depends on, by a time window and by words. Give a service and "
         "include_dependencies true to search that service and every service it calls; the answer names them under services_searched and "
         "depends_on. Give the window as date_from and date_to (YYYY-MM-DD or YYYY-MM-DDTHH:MM), or as hours back from date_to; date_to is the "
         "service clock when left empty, and an empty from means no earlier limit. Each change comes back whole (change_id, service, title, type, "
         "when it was implemented, the plan time, who did it, who approved it, the description and any note) with why it matched. The answer "
         "gives the window the system used. An empty list means no change matched, which is itself evidence. It reads only.")
    def list_matching_changes(service: str = Query("", description="Only changes to this service, for example payee-check. Leave empty for all services."),
                              include_dependencies: bool = Query(False, description="True to search the service named and every service it depends on."),
                              date_from: str = Query("", description="Start of the window, YYYY-MM-DD or YYYY-MM-DDTHH:MM. Leave empty for no earlier limit."),
                              date_to: str = Query("", description="End of the window, YYYY-MM-DD or YYYY-MM-DDTHH:MM. Leave empty for the service clock."),
                              hours: int = Query(0, ge=0, le=720, description="Hours back from the end of the window, used when date_from is empty. 0 for none."),
                              text: str = Query("", description="Only changes whose title, description or note hold these words. Leave empty for any.")):
        svc = service.strip()
        if include_dependencies and not svc:
            raise HTTPException(422, "Name a service to search it with the services it depends on.")
        clock = now().isoformat(timespec="minutes")
        end = bound(date_to, True) or clock
        start = bound(date_from, False)
        if hours and not start:
            first = datetime.fromisoformat(end) - datetime.min
            start = (datetime.min + max(first - timedelta(hours=hours), timedelta(0))).isoformat(timespec="minutes")
        searched = ([svc] + (DEPENDS_ON.get(svc, []) if include_dependencies else [])) if svc else []
        words = " ".join(text.split()).lower()
        rows = []
        for c in d()["itops_changes"].values():
            t = c["implemented_at"]
            if t > clock or t > end or (start and t < start) or (searched and c["service"] not in searched):
                continue
            if words and words not in " ".join((c["title"], c["description"], c["note"])).lower():
                continue
            why = (f"a change to {svc}" if c["service"] == svc else f"a change to {c['service']}, which {svc} depends on") if svc else "a change in the window"
            rows.append({**c, "matched_because": why})
        rows.sort(key=lambda c: (c["implemented_at"], c["change_id"]), reverse=True)
        return {"count": len(rows), "service": svc, "include_dependencies": include_dependencies, "services_searched": searched,
                "depends_on": {svc: DEPENDS_ON.get(svc, [])} if svc else {}, "from": start, "to": end, "text": text.strip(), "items": rows}

    @reg(app, "get", "/incidents/{incident_id}/figures", "work_out_incident_figures", "Work out the figures of an incident",
         "Work out the figures an assessment of an incident rests on. For each change named (the incident's linked changes when none is named): "
         "when it was done, the minutes from it to the time the incident opened, and whether its service is a service affected, one a service "
         "affected depends on, or neither. With from_time and to_time: the minutes between them, across midnight too. With a service and a measure "
         "as well: the two samples at those times, the difference (later less earlier) and the change in percent. Times are YYYY-MM-DDTHH:MM. "
         "Each figure is also given as a sentence. It reads only and changes nothing.")
    def work_out_incident_figures(incident_id: str = inc_p,
                                  change_ids: str = Query("", description="Change ids separated by commas, for example ITC-8101,ITC-8102. Leave empty for the linked changes."),
                                  from_time: str = Query("", description="The earlier time, YYYY-MM-DDTHH:MM. Give it with to_time."),
                                  to_time: str = Query("", description="The later time, YYYY-MM-DDTHH:MM. Give it with from_time."),
                                  service: str = Query("", description="A service, to compare its samples at the two times. Give it with measure."),
                                  measure: str = Query("", description="The measure as the system names it, for example latency_p95_ms. Give it with service.")):
        i = inc_or_404(incident_id)
        opened, sentences = i["opened_at"], []
        asked = [x.strip().upper() for x in change_ids.split(",") if x.strip()] or list(i["linked_change_ids"])
        changes = []
        for cid in asked:
            c = d()["itops_changes"].get(cid)
            if not c:
                raise not_found("change record", cid, "Search change records with list_matching_changes.")
            m = minutes_between(c["implemented_at"], opened)
            rel = relation(c["service"], i["services_affected"])
            changes.append({"change_id": cid, "service": c["service"], "implemented_at": c["implemented_at"], "minutes_before_the_incident_opened": m,
                            "service_is": rel})
            side = f"{length_words(m)} before" if m >= 0 else f"{length_words(-m)} after"
            sentences.append(f"{cid} ({c['service']}) was done on {spoken(c['implemented_at'])}, {side} {incident_id} opened on {spoken(opened)}. "
                             f"{c['service']} is {rel}.")
        out = {"incident_id": incident_id, "opened_at": opened, "alert_id": i["alert_id"], "services_affected": i["services_affected"], "changes": changes}
        if from_time.strip() or to_time.strip() or service.strip() or measure.strip():
            a, b = stamp_or_422(from_time, "from_time"), stamp_or_422(to_time, "to_time")
            m = minutes_between(a, b)
            out["length"] = {"from_time": a, "to_time": b, "minutes": m}
            sentences.append(f"From {spoken(a)} to {spoken(b)} is {length_words(m)}.")
            if service.strip() or measure.strip():
                if not (service.strip() and measure.strip()):
                    raise HTTPException(422, "Give both a service and a measure to compare samples. Nothing was worked out.")
                va, why_a = sample(service.strip(), measure.strip(), a)
                vb, why_b = sample(service.strip(), measure.strip(), b)
                if why_a or why_b:
                    raise HTTPException(422, first_upper("; ".join(w for w in (why_a, why_b) if w)) + ". Read the sample times with get_service_metrics. "
                                                                                                    "Nothing was worked out.")
                diff = round(vb - va, 2)
                pct = round(diff / va * 100, 1) if va else None
                unit = UNITS.get(measure.strip(), "")
                out["rise"] = {"service": service.strip(), "measure": measure.strip(), "from_time": a, "to_time": b, "from_value": va, "to_value": vb,
                               "difference": diff, "percent_change": pct, "unit": unit}
                by = "percentage points" if unit == "percent" else unit
                sentences.append(f"{service.strip()} {measure.strip()} went from {figure(va)} {unit} at {spoken(a)} to {figure(vb)} {unit} at {spoken(b)}: "
                                 f"a {'rise' if diff >= 0 else 'fall'} of {figure(abs(diff))} {by}"
                                 + (f", {figure(abs(pct))} percent {'more' if diff >= 0 else 'less'} than at the earlier sample." if pct is not None else "."))
        out["sentences"] = sentences
        return out

    @reg(app, "get", "/incidents/{incident_id}/durations", "work_out_review_durations", "Work out the durations of a closed incident",
         "Work out the durations a post-incident review gives, in minutes and across midnight: time to detect (from the start to the alert that "
         "opened the incident), time to acknowledge (from the alert to the first timeline entry that acknowledges it), time to mitigate (from the "
         "start to the mitigation), time to resolve (from the start to the time it was resolved) and customer impact (from the start to the end of "
         "the impact). The start is the first timeline entry unless started_at names another; mitigated_at and impact_ended_at name entries too. "
         "Each time given must be the time of an entry of the incident's timeline or chat, as YYYY-MM-DDTHH:MM (or HH:MM where only one day has "
         "it). With from_time and to_time, also the minutes between those two times. Each duration is also given as a sentence. It reads only. "
         "Refused with 409 if the incident is not closed.")
    def work_out_review_durations(incident_id: str = inc_p,
                                  started_at: str = Query("", description="The time of the entry the incident started at. Leave empty for the first timeline entry."),
                                  mitigated_at: str = Query("", description="The time of the entry at which the impact was mitigated. Leave empty if none."),
                                  impact_ended_at: str = Query("", description="The time of the entry at which customer impact ended. Leave empty for the time it was resolved."),
                                  from_time: str = Query("", description="Optional. A first time, YYYY-MM-DDTHH:MM, for one more length. Give it with to_time."),
                                  to_time: str = Query("", description="Optional. A second time, YYYY-MM-DDTHH:MM, for one more length. Give it with from_time.")):
        i = inc_or_404(incident_id)
        if i["status"] != "closed":
            raise conflict(f"Incident {incident_id} is still {i['status']}. Durations are worked out for a closed incident. Nothing was worked out.")
        times, faults = review_times(i, started_at, mitigated_at, impact_ended_at)
        if faults:
            raise HTTPException(422, first_upper("; ".join(faults)) + ". Nothing was worked out.")
        durs = review_durations(times)
        labels = {"detect": "Time to detect", "acknowledge": "Time to acknowledge", "mitigate": "Time to mitigate", "resolve": "Time to resolve",
                  "customer_impact": "Customer impact"}
        sentences = [f"{labels[k]}: from {spoken(v['from'])} to {spoken(v['to'])}, {length_words(v['minutes'])}." for k, v in durs.items()]
        if not times["mitigated"]:
            sentences.append("No mitigation time was given, so the time to mitigate is not worked out.")
        out = {"incident_id": incident_id, "times": times, "durations": durs}
        if from_time.strip() or to_time.strip():
            a, b = stamp_or_422(from_time, "from_time"), stamp_or_422(to_time, "to_time")
            m = minutes_between(a, b)
            out["length"] = {"from_time": a, "to_time": b, "minutes": m}
            sentences.append(f"From {spoken(a)} to {spoken(b)} is {length_words(m)}.")
        out["sentences"] = sentences
        return out

    # ------------------------------------------------------------ the checks of a draft that carries its evidence

    def record_parts() -> list[str]:
        """Every text a quote may come from, each record on its own, with white space made single and case folded."""
        dd = d()
        parts = []
        for x in dd["itops_incidents"].values():
            parts += [x["title"], x["reported"], x["alert_text"], x.get("resolution_note", "")] + [r["text"] for r in entries_of(x)]
        for c in dd["itops_changes"].values():
            parts += [c["title"], c["description"], c["note"]]
        for rb in dd["itops_runbooks"].values():
            parts += [rb["note"]] + [s["action"] for s in rb["steps"]] + [s["who_may_run_it"] for s in rb["steps"]]
        parts += list(MEASURE_NOTES.values())
        return [" ".join(p.split()).casefold() for p in parts if p]

    def quote_source(i: dict, q: SourceQuote):
        rec, t, dd = q.record.strip(), q.time.strip(), d()
        if rec == i["incident_id"]:
            if t:
                hits = [r["text"] for r in entries_of(i) if r["time"] == t]
                return hits, "" if hits else f"{rec} has no timeline or chat entry at {t}"
            return [i["title"], i["reported"], i["alert_text"], i.get("resolution_note", "")], ""
        if rec == i["alert_id"]:
            return [i["alert_text"]], ""
        if rec in dd["itops_changes"]:
            c = dd["itops_changes"][rec]
            return [c["title"], c["description"], c["note"]], ""
        if rec in dd["itops_runbooks"]:
            rb = dd["itops_runbooks"][rec]
            if q.step:
                s = next((x for x in rb["steps"] if x["step"] == q.step), None)
                return ([s["action"], s["who_may_run_it"]], "") if s else ([], f"the runbook of {rec} has no step {q.step}")
            return [rb["note"]] + [x["action"] for x in rb["steps"]], ""
        if rec in dd["itops_incidents"]:
            return [], f"{rec} is another incident: quote the records of {i['incident_id']}"
        return [], f"{rec} is not a record the IT operations system holds"

    def common_faults(i: dict, free: list[str], quotes: list[SourceQuote], lengths: list[Length]) -> tuple[list[str], set, set]:
        """The faults of the ids, the quotes, the quoted passages and the lengths. Returns the faults, the minutes found right and the
        texts of the records the draft rests on, for the figures in its own words."""
        dd, faults, ok_minutes = d(), [], set()
        held = set(dd["itops_incidents"]) | set(dd["itops_changes"]) | set(dd["itops_dashboards"]) | {x["alert_id"] for x in dd["itops_incidents"].values()}
        named = sorted(set(IDS.findall(" ".join(free + [q.record for q in quotes]))))
        faults += [f"{x} is not an id the IT operations system holds" for x in named if x not in held]
        for q in quotes:
            texts, why = quote_source(i, q)
            where = q.record.strip() + (f" at {q.time.strip()}" if q.time.strip() else "") + (f" step {q.step}" if q.step else "")
            if why:
                faults.append(why)
            elif not plain(q.words) or plain(q.words).casefold() not in " | ".join(" ".join(t.split()) for t in texts).casefold():
                faults.append(f"the words \"{plain(q.words)}\" are not in {where}")
        parts = record_parts()
        for t in free:
            for m in QUOTED.finditer(t):
                p = plain(m.group(1) or m.group(2))
                if len(p.split()) >= 2 and not any(p.casefold() in part for part in parts):
                    faults.append(f"the words \"{p}\" are not in any record of the IT operations system")
        for n in lengths:
            a, b = n.from_time.strip(), n.to_time.strip()
            if not (is_stamp(a) and is_stamp(b)):
                faults.append(f"the length from {a} to {b} needs both times as YYYY-MM-DDTHH:MM")
                continue
            m = minutes_between(a, b)
            if m != n.minutes:
                faults.append(f"from {a} to {b} is {m} minutes, not {n.minutes}")
            else:
                ok_minutes.add(m)
        cited = set(i["linked_change_ids"]) | {x for x in named if x in dd["itops_changes"]} | {q.record.strip() for q in quotes}
        texts = [i["title"], i["reported"], i["alert_text"], i.get("resolution_note", "")] + [r["text"] for r in entries_of(i)]
        texts += [" ".join((c["title"], c["description"], c["note"])) for cid, c in dd["itops_changes"].items() if cid in cited]
        texts += [" ".join(s["action"] for s in dd["itops_runbooks"][s_]["steps"]) for s_ in i["services_affected"] if s_ in dd["itops_runbooks"]]
        texts += [q.words for q in quotes]
        return faults, ok_minutes, texts

    def minute_faults(free: list[str], ok: set) -> list[str]:
        found = sorted({int(x.replace(",", "")) for t in free for x in MINUTES.findall(QUOTED.sub(" ", t))})
        return [f"{n} minutes is neither a length the system worked out nor a figure of the records: take it from the system's sums and give it "
                f"with its two times" for n in found if n not in ok]

    def numbers(texts) -> set:
        return {round(float(x.replace(",", "")), 4) for t in texts for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}

    def assessment_faults(i: dict, body: Assessment) -> list[str]:
        free = [body.what_is_happening, body.likely_cause, *body.evidence_for, *body.evidence_against, *body.next_checks, body.customer_impact]
        faults, ok_minutes, texts = common_faults(i, free, body.quotes, body.lengths)
        ok_values = set()
        for r in body.readings:
            v, why = sample(r.service.strip(), r.measure.strip(), r.time.strip())
            if why:
                faults.append(why)
            elif abs(v - r.value) > 1e-9:
                faults.append(f"{r.service} {r.measure} at {r.time} is {figure(v)} in the records, not {figure(r.value)}")
            else:
                ok_values.add(round(float(v), 4))
        for r in body.rises:
            va, why_a = sample(r.service.strip(), r.measure.strip(), r.from_time.strip())
            vb, why_b = sample(r.service.strip(), r.measure.strip(), r.to_time.strip())
            if why_a or why_b:
                faults += [w for w in (why_a, why_b) if w]
                continue
            diff = round(vb - va, 2)
            if abs(diff - r.difference) > 0.005:
                faults.append(f"{r.service} {r.measure} went from {figure(va)} at {r.from_time} to {figure(vb)} at {r.to_time}, a difference of "
                              f"{figure(diff)}, not {figure(r.difference)}")
            else:
                ok_values |= {round(abs(diff), 4), round(float(va), 4), round(float(vb), 4)} | ({round(abs(diff / va * 100), 1)} if va else set())
        gaps = {g["minutes_without_data"] for s in i["services_affected"] for pts in d()["itops_metrics"].get(s, {}).values() for g in gaps_of(pts, pts)}
        faults += minute_faults(free, ok_minutes | gaps | {int(n) for n in numbers(MINUTES.findall(" ".join(texts)))})
        thresholds = {round(float(x), 4) for dash in d()["itops_dashboards"].values() for p in dash["panels"] for x in (p.get("warn"), p.get("crit")) if x}
        ok_values |= numbers(texts) | thresholds
        for t in free:
            for m in UNIT_FIGURES.finditer(QUOTED.sub(" ", t)):
                for g in m.groups():
                    if g and round(float(g.replace(",", "")), 4) not in ok_values:
                        faults.append(f"{g} in \"{plain(m.group(0))}\" is not a sample given under readings, a difference the system worked out "
                                      f"or a figure of the records")
        return faults

    def review_faults(i: dict, body: PostIncidentReview) -> list[str]:
        free = [body.root_cause, *body.what_went_well, *body.what_did_not, *[e.event for e in body.timeline], *[a.action for a in body.actions]]
        faults, ok_minutes, texts = common_faults(i, free, body.quotes, body.lengths)
        dd = d()
        held_times = {r["time"] for r in entries_of(i)} | {i["opened_at"], i["resolved_at"], i["closed_at"]}
        cited = set(i["linked_change_ids"]) | set(IDS.findall(" ".join(free)))
        held_times |= {c[k] for cid, c in dd["itops_changes"].items() if cid in cited for k in ("implemented_at", "scheduled_for")}
        held_times |= {p["time"] for s in i["services_affected"] for pts in dd["itops_metrics"].get(s, {}).values() for p in pts}
        given = [e.time.strip() for e in body.timeline]
        for t in given:
            if not is_stamp(t):
                faults.append(f"the timeline line at {t} needs its time as YYYY-MM-DDTHH:MM")
            elif t not in held_times:
                faults.append(f"the timeline line at {t} gives a time that no record of {i['incident_id']} holds")
        if given != sorted(given):
            faults.append("the timeline is not in time order")
        times, time_faults = review_times(i, body.started_at, body.mitigated_at, body.impact_ended_at)
        faults += time_faults
        durs = review_durations(times)
        labels = {"detect": "time to detect", "acknowledge": "time to acknowledge", "mitigate": "time to mitigate", "resolve": "time to resolve",
                  "customer_impact": "customer impact"}
        for x in body.durations:
            k = x.what.strip()
            if k not in DURATIONS:
                faults.append(f"{k} is not a duration the system works out: detect, acknowledge, mitigate, resolve or customer_impact")
            elif k not in durs:
                faults.append(f"the {labels[k]} needs the time the impact was mitigated")
            elif durs[k]["minutes"] != x.minutes:
                faults.append(f"the {labels[k]} is {durs[k]['minutes']} minutes by the records ({spoken(durs[k]['from'])} to {spoken(durs[k]['to'])}), "
                              f"not {x.minutes}")
        faults += minute_faults(free, ok_minutes | {v["minutes"] for v in durs.values()} | {int(n) for n in numbers(MINUTES.findall(" ".join(texts)))})
        return faults

    def refuse(what: str, faults: list[str]):
        seen = list(dict.fromkeys(faults))
        raise HTTPException(422, f"The {what} was not saved: " + "; ".join(seen) + ". Correct these and save again. Nothing was saved.")

    @reg(app, "post", "/incidents/{incident_id}/assessment", "save_incident_assessment", "Save an incident assessment (draft)",
         "Save your assessment of an open incident: what is happening, the likely cause with the evidence for and against, what to check next and the "
         "customer impact. This is a draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. It changes no service. "
         "The assessment may carry its evidence: the quotes with their records, the samples it gives (readings), and the lengths of time and the "
         "rises it gives, as work_out_incident_figures worked them out. When it does, the system checks it before saving: every id it names must "
         "be held, every quote must be letter for letter in its record and every passage in quotation marks in some record, every reading must be "
         "a sample of that time and value, every length and rise must be what the samples and times give, and every number of minutes and every "
         "figure in milliseconds, percent or a minute in its own words must be one of those or a figure of the records. A fault refuses the save "
         "with 422 and one sentence that names each fault, and nothing is saved. Refused with 409 if the incident is closed.")
    def save_incident_assessment(body: Assessment, incident_id: str = inc_p):
        i = inc_or_404(incident_id)
        if i["status"] == "closed":
            raise conflict(f"Incident {incident_id} is closed. Write a post-incident review with save_post_incident_review instead. Nothing was changed.")
        checked = bool(body.quotes or body.readings or body.lengths or body.rises)
        if checked:
            faults = assessment_faults(i, body)
            if faults:
                refuse("assessment", faults)
        extra = ("quotes", "readings", "lengths", "rises")
        record = {k: val for k, val in body.model_dump().items() if k != "drafted_by" and (checked or k not in extra)}
        v = st.add_draft(i, "assessments", record, body.drafted_by)
        return {"applied": True, "kind": "draft", "incident_status": i["status"], "checked": checked, "draft": v}

    @reg(app, "post", "/incidents/{incident_id}/review", "save_post_incident_review", "Save a post-incident review (draft)",
         "Save your post-incident review of a closed incident: the timeline, the root cause, what went well, what did not, and the actions with the owner "
         "left empty for a person to assign. This is a draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. "
         "The review may carry its evidence: the quotes with their records and times, the start, mitigation and end-of-impact times it used, and the "
         "durations and lengths as work_out_review_durations worked them out. When it does, the system checks it before saving: every timeline line "
         "must be at a time a record of the incident holds and in time order, every id it names must be held, every quote must be letter for letter in "
         "its record and every passage in quotation marks in some record, every duration and length must be what the times give, and every number of "
         "minutes in its own words must be one of those or a figure of the records. A fault refuses the save with 422 and one sentence that names each "
         "fault, and nothing is saved. Refused with 409 if the incident is not closed yet, and with 422 if an action names an owner.")
    def save_post_incident_review(body: PostIncidentReview, incident_id: str = inc_p):
        i = inc_or_404(incident_id)
        if i["status"] != "closed":
            raise conflict(f"Incident {incident_id} is still {i['status']}. A review is written after it is closed. Use save_incident_assessment now. Nothing was changed.")
        if any(a.owner.strip() or a.due.strip() for a in body.actions):
            raise HTTPException(422, "Leave owner and due empty on every action. A person assigns them.")
        extra = ("quotes", "started_at", "mitigated_at", "impact_ended_at", "durations", "lengths")
        checked = bool(body.quotes or body.durations or body.lengths or body.started_at.strip() or body.mitigated_at.strip() or body.impact_ended_at.strip())
        if checked:
            faults = review_faults(i, body)
            if faults:
                refuse("review", faults)
        record = {k: val for k, val in body.model_dump().items() if k != "drafted_by" and (checked or k not in extra)}
        v = st.add_draft(i, "reviews", record, body.drafted_by)
        return {"applied": True, "kind": "draft", "incident_status": i["status"], "checked": checked, "draft": v}

    return app
