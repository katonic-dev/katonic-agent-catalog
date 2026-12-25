"""Operations, part 2: the review of a permit to work against the control of work rules CW-1 to CW-6 (Permit to Work Review).

For a permit the system works out whether each isolation point is applied and verified, which gas test counts and whether
it was in time and within the limits, whether each person holds the competence the permit needs on the day it starts,
which other requested or live permits are on the same equipment in an overlapping window, whether a task risk assessment
is attached, and how long the permit runs. The review authorises nothing and declares nothing safe.

Three changes are made in the name of an area authority: a permit is authorised, an isolation point is verified, and a
permit is closed or withdrawn. An authorisation reads the review again and rests on a saved draft of it.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from fastapi import HTTPException, Path
from pydantic import BeforeValidator, Field

from ..common import ForgivingModel, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_operations import INSTALLATION
from .decisions import (AREA_AUTHORITY, OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal,
                        refuse_open_rows, saved_draft, signed, still_true)
from .shared import Check, competence_on, join, measure, plural, register_check, who

SILENT = "for the area authority, the rules are silent"
CONFLICT = "for the area authority, conflicting work to resolve"
MISSING = "for the area authority, items missing before review"
READY = "for the area authority, ready for review"
MARKS = ("met", "missing", "expired", "not met", "conflict", "does not apply", "rules silent")
GAS_TYPES = ("hot work", "confined space entry")
KNOWN_TYPES = GAS_TYPES + ("cold work",)
NOT_AUTHORISED = "Nothing was authorised."
NOT_VERIFIED = "Nothing was verified."
NOT_CLOSED = "Nothing was closed or withdrawn."
LIMITS = "flammable gas below 10% LEL, oxygen from 19.5% to 23.5%, hydrogen sulphide below 5 ppm"


def lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def overlaps(a: dict, b: dict) -> bool:
    return a["start_at"] < b["end_at"] and b["start_at"] < a["end_at"]


def build(d: dict, r: dict, today: str) -> dict:
    pid, ms = r["id"], []
    # CW-1 isolations
    points = r.get("isolations") or []
    if not points:
        ms.append(measure("Isolations", "CW-1", "does not apply", "The permit lists no isolation point.", pid))
    else:
        open_ = [p for p in points if not (p.get("applied") and p.get("verified_by"))]
        listed = "; ".join(f"{p['point']} {p['description']} ({p['certificate']}): " + (
            f"applied and verified by {who(d, p['verified_by'])} on {long_time(p['verified_at'])}" if p.get("verified_by")
            else "applied, not verified") for p in points)
        if open_:
            ms.append(measure("Isolations", "CW-1", "missing", f"{plural(len(points), 'isolation point')} listed; "
                              f"{join(p['point'] for p in open_)} not verified on {join(sorted({p['certificate'] for p in open_}))}. "
                              f"{listed}.", join(sorted({p['certificate'] for p in points})), points=points))
        else:
            ms.append(measure("Isolations", "CW-1", "met", f"{plural(len(points), 'isolation point')} listed, each applied and "
                              f"verified. {listed}.", join(sorted({p['certificate'] for p in points})), points=points))
    # CW-2 gas test
    ptype = r["permit_type"]
    if ptype not in KNOWN_TYPES:
        ms.append(measure("Gas test", "CW-2", "rules silent", f"The control of work rules set no gas test for a {ptype} permit: "
                          "whether a gas test is needed cannot be told from the rules.", pid))
    elif ptype not in GAS_TYPES:
        ms.append(measure("Gas test", "CW-2", "does not apply", f"A {ptype} permit needs no gas test.", pid))
    else:
        before = [t for t in r.get("gas_tests") or [] if t["taken_at"] <= r["start_at"]]
        if not before:
            ms.append(measure("Gas test", "CW-2", "missing", f"A {ptype} permit needs a gas test and none is recorded before "
                              f"the start at {long_time(r['start_at'])}.", pid))
        else:
            t = max(before, key=lambda x: x["taken_at"])
            gap = minutes_between(t["taken_at"], r["start_at"])
            reading = (f"flammable gas {t['lel_percent']}% LEL, oxygen {t['oxygen_percent']}%, hydrogen sulphide "
                       f"{t['h2s_ppm']} ppm")
            took = f"Gas test by {who(d, t['by'])} on {long_time(t['taken_at'])}, {gap // 60} h {gap % 60:02d} before the start"
            out = []
            if t["lel_percent"] >= 10:
                out.append(f"flammable gas {t['lel_percent']}% LEL is not below 10%")
            if not 19.5 <= t["oxygen_percent"] <= 23.5:
                out.append(f"oxygen {t['oxygen_percent']}% is outside 19.5% to 23.5%")
            if t["h2s_ppm"] >= 5:
                out.append(f"hydrogen sulphide {t['h2s_ppm']} ppm is not below 5 ppm")
            if gap > 120:
                ms.append(measure("Gas test", "CW-2", "expired", f"{took}: more than 2 hours before the start, so it does not "
                                  f"count. Readings {reading}.", "gas test", **t))
            elif out:
                ms.append(measure("Gas test", "CW-2", "not met", f"{took}. Readings {reading}: {join(out)}. The limits are "
                                  f"{LIMITS}.", "gas test", **t))
            else:
                exact = " A test exactly 2 hours before the start is in time." if gap == 120 else ""
                ms.append(measure("Gas test", "CW-2", "met", f"{took}, within 2 hours.{exact} Readings {reading}, each within "
                                  "the limits.", "gas test", **t))
    # CW-3 competence
    standing, sentence = competence_on(d, r["performing_authority"], "performing authority", r["start_at"])
    ms.append(measure("Competence of the performing authority", "CW-3", standing, sentence, r["performing_authority"]))
    if ptype in GAS_TYPES:
        if r.get("gas_tester"):
            standing, sentence = competence_on(d, r["gas_tester"], "gas tester", r["start_at"])
        else:
            standing, sentence = "missing", "The permit names no gas tester."
        ms.append(measure("Competence of the gas tester", "CW-3", standing, sentence, r.get("gas_tester") or pid))
    # CW-4 conflicting work
    others = [p for p in d["op_permits"].values() if p["id"] != pid and p["asset_id"] == r["asset_id"]
              and p["status"] in ("requested", "live") and overlaps(p, r)]
    if others:
        ms.append(measure("Conflicting work", "CW-4", "conflict", "; ".join(
            f"{p['id']}, {p['permit_type']} ({p['status']}), {lower(p['description'])}, from {long_time(p['start_at'])} to "
            f"{long_time(p['end_at'])}" for p in others) + f", is on {r['asset_id']} in a window that overlaps this permit's. "
            "Both stand; neither is chosen.", join(p["id"] for p in others), permits=[p["id"] for p in others]))
    else:
        ms.append(measure("Conflicting work", "CW-4", "met", f"No other requested or live permit is on {r['asset_id']} in an "
                          "overlapping window.", r["asset_id"]))
    # CW-5 task risk assessment
    if r.get("task_risk_assessment"):
        ms.append(measure("Task risk assessment", "CW-5", "met", f"Task risk assessment {r['task_risk_assessment']} is "
                          "attached.", r["task_risk_assessment"]))
    else:
        ms.append(measure("Task risk assessment", "CW-5", "missing", "No task risk assessment is attached.", pid))
    # CW-6 validity
    hours = minutes_between(r["start_at"], r["end_at"]) / 60
    span = f"From {long_time(r['start_at'])} to {long_time(r['end_at'])}: {hours:g} hours"
    if hours <= 12:
        exact = "; exactly 12 hours is within the rule" if hours == 12 else ""
        ms.append(measure("Validity", "CW-6", "met", f"{span}, no more than 12 hours{exact}.", pid, hours=hours))
    else:
        ms.append(measure("Validity", "CW-6", "not met", f"{span}, more than the 12 hours of one shift.", pid, hours=hours))
    headline = (f"{pid}: {ptype}, {lower(r['description'])}, on {r['asset_id']} ({r['area']}), {INSTALLATION}, from "
                f"{long_time(r['start_at'])} to {long_time(r['end_at'])}; performing authority "
                f"{who(d, r['performing_authority'])}; status {r['status']}.")
    return {"headline": headline, "rule_measures": ms, "performing_authority": who(d, r["performing_authority"]),
            "gas_tester": who(d, r.get("gas_tester")) if r.get("gas_tester") else None}


CHECK = Check(
    name="permit review", op="permit_review", records="op_permits", path="/permits/{permit_id}/review",
    id_param="permit_id", id_example="PTW-4101", kind="permit to work", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (CONFLICT, ("conflict",)), (MISSING, ("missing", "expired", "not met"))),
    default=READY, unchanged="The permit is unchanged: nothing was authorised, issued or suspended.", build=build,
    case_description=("the performing authority and the gas tester by name; for each isolation point whether it is applied and "
                      "verified; the gas test that counts with its time before the start and its readings against the limits; "
                      "each competence on the start day; the other requested or live permits on the same equipment in an "
                      "overlapping window; the task risk assessment; and the hours the permit runs"),
    who="the area authority", rules_words="the control of work rules CW-1 to CW-6")


def closure_said(d: dict, p: dict) -> str:
    """The sentence a shift log adds for a permit closed or withdrawn after the shift. Empty when it is still open."""
    c = p.get("closure")
    if not c:
        return ""
    how = f"closed as completed, handed back by {who(d, c['handed_back_by'])}," if c["decision"] == "completed" else "withdrawn"
    return f" It was {how} by {who(d, c['by'])} on {long_date(c['on'])}."


def _clock(value):
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", text):
        raise ValueError("a time is written HH:MM, from 00:00 to 23:59, with no date and no zone. Nothing was done")
    return text


class AuthorisationBody(ForgivingModel):
    authorised_by: PersonId = Field(..., description="The id of the area authority who authorises the permit, for example "
                                                     "PER-3002.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved permit review the decision rests on.")
    grounds: OptionalText = Field(None, description="Why the permit is authorised where the rules are silent. Needed only then.")


class VerificationBody(ForgivingModel):
    verified_by: PersonId = Field(..., description="The id of the area authority who verified the point, for example PER-3002.")
    time: Annotated[str, BeforeValidator(_clock)] = Field(..., description="The time of the verification on the company date, "
                                                                           "as HH:MM, for example 14:30.")


class ClosureBody(ForgivingModel):
    outcome: Literal["completed", "withdrawn"] = Field(..., description="completed when the work is handed back; withdrawn when "
                                                                        "the permit has not started.")
    closed_by: PersonId = Field(..., description="The id of the area authority who closes the permit, for example PER-3002.")
    handed_back_by: OptionalText = Field(None, description="For completed: the id of the performing authority who hands the "
                                                           "permit back, for example PER-3001.")
    reason: OptionalText = Field(None, description="For withdrawn: why the permit is withdrawn.")


def register(app, ctx) -> None:
    st = ctx.store

    def today() -> str:
        return st.settings.energy_today.isoformat()

    def permit_or_404(ident: str) -> dict:
        return held_or_404(st.data, "op_permits", ident, "permit to work", "operations system")

    permit_p = Path(..., description="The permit's id, for example PTW-4101.")

    @reg(app, "get", "/permits/{permit_id}", "get_permit", "Get one permit to work as held",
         "Read one permit to work as held: id, permit type, installation, asset, area, description, performing authority, gas "
         "tester, start and end, each isolation point with its certificate and who verified it and when, each gas test with "
         "its readings, the task risk assessment and the status (requested, live, closed or withdrawn), with its authorisation "
         "and its closure where one is recorded. Nothing is worked out here: the review read does that. An id the system does not hold answers 404 with the id written out.")
    def get_permit(permit_id: str = permit_p):
        r = permit_or_404(permit_id)
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

    @reg(app, "post", "/permits/{permit_id}/authorisation", "authorise_permit", "Authorise a requested permit to work (change)",
         "Authorise one requested permit to work in the name of an area authority. The permit becomes live and keeps who "
         "authorised it, the company date, the version of the review and any grounds. It is a decision for a named person. The "
         "review is read again when the call is made. Refused with 409, and nothing authorised, when the permit is not "
         "requested: it is live, closed or withdrawn (AR-2); when the person is not held or holds no area authority "
         "competence in date on the day the permit starts (AR-1); when no permit review with that version is saved, or its "
         "proposal is not the one the rules give when read again (AR-3); when the person is the permit's performing authority, "
         "or the rules are silent and no grounds are given (AR-4); and when any row of the review is missing, expired, not met "
         "or in conflict (CW-1 to CW-6): the refusal gives each such row. An id the system does not hold answers 404. A blank "
         "name or a field that is missing or not of its kind answers 422.")
    def authorise_permit(body: AuthorisationBody, permit_id: str = permit_p):
        with st.lock:
            d = st.data
            p = permit_or_404(permit_id)
            if p["status"] == "live":
                once(d, p, "authorisation", NOT_AUTHORISED)
            if p["status"] != "requested":
                raise refusal(f"{p['id']} is {p['status']}: only a requested permit is authorised.", "AR-2", NOT_AUTHORISED)
            person = holder_for(d, body.authorised_by, AREA_AUTHORITY, NOT_AUTHORISED, on=p["start_at"])
            draft = saved_draft(p, CHECK, body.draft_version, NOT_AUTHORISED)
            rows = still_true(d, CHECK, p, draft, today(), NOT_AUTHORISED)
            silent = [m for m in rows if m["standing"] == "rules silent"]
            if body.authorised_by == p["performing_authority"]:
                rows = rows + [measure("Authorising person", "AR-4", "not met", f"{who(d, body.authorised_by)} is the permit's "
                                       "performing authority, who does not authorise it.", p["id"])]
            if silent and not body.grounds:
                rows = rows + [measure("Grounds", "AR-4", "missing", f"The rules are silent on the {lower(silent[0]['item'])} "
                                       f"({silent[0]['rule']}) and the area authority gives no grounds.", p["id"])]
            refuse_open_rows(p["id"], rows, ("met", "does not apply", "rules silent"), NOT_AUTHORISED)
            p["authorisation"] = signed("authorised", body.authorised_by, today(), draft_version=draft["version"],
                                        grounds=body.grounds)
            p["status"] = "live"
            st.save()
            return applied("permit_id", p["id"], "permit", p, f"{p['id']} is authorised by {body.authorised_by} "
                           f"{person['name']} on version {draft['version']} of the permit review, and is live from "
                           f"{long_time(p['start_at'])} to {long_time(p['end_at'])}.")

    @reg(app, "post", "/permits/{permit_id}/isolations/{point}/verification", "verify_isolation",
         "Record that an isolation point is verified (change)",
         "Record that one isolation point of a requested permit was verified, by an area authority, at a time on the company "
         "date. A permit review saved before it may then propose something the rules no longer give, so the review is saved "
         "again before the permit is authorised. It is a decision for a named person. Refused with 409, and nothing verified, "
         "when the permit is not requested (CW-1); when the point is already verified (AR-2); when the person is the permit's "
         "performing authority (AR-5); and when the person is not held or holds no area authority competence in date on the "
         "company date (AR-1). A permit the system does not hold, or a point the permit does not list, answers 404. A blank "
         "name, or a time not written HH:MM, answers 422.")
    def verify_isolation(body: VerificationBody, permit_id: str = permit_p,
                         point: str = Path(..., description="The isolation point as the permit lists it, for example IP-3.")):
        with st.lock:
            d = st.data
            p = permit_or_404(permit_id)
            key = point.strip().upper()
            held = next((x for x in p["isolations"] if x["point"] == key), None)
            if held is None:
                lists = (f"It lists {join(x['point'] for x in p['isolations'])}." if p["isolations"]
                         else "It lists no isolation point.")
                raise HTTPException(404, f"{p['id']} lists no isolation point {key}. {lists} Nothing else was looked up and "
                                         "nothing was saved.")
            if p["status"] != "requested":
                raise refusal(f"{p['id']} is {p['status']}: an isolation point is verified while the permit is requested, "
                              "before it is authorised.", "CW-1", NOT_VERIFIED)
            if held["verified_by"]:
                raise refusal(f"{key} on {p['id']} is already verified by {who(d, held['verified_by'])} on "
                              f"{long_time(held['verified_at'])}.", "AR-2", NOT_VERIFIED)
            if body.verified_by == p["performing_authority"]:
                raise refusal(f"{who(d, body.verified_by)} is the performing authority of {p['id']}, who does not verify its "
                              "isolations.", "AR-5", NOT_VERIFIED)
            person = holder_for(d, body.verified_by, AREA_AUTHORITY, NOT_VERIFIED, on=today())
            held["verified_by"] = body.verified_by
            held["verified_at"] = f"{today()}T{body.time}"
            st.save()
            open_ = [x["point"] for x in p["isolations"] if not x["verified_by"]]
            return applied("permit_id", p["id"], "permit", p, f"{key} on {p['id']} ({held['certificate']}) is verified by "
                           f"{body.verified_by} {person['name']} on {long_time(held['verified_at'])}. "
                           + (f"Not verified: {join(open_)}." if open_ else "Every isolation point of the permit is verified."))

    @reg(app, "post", "/permits/{permit_id}/closure", "close_permit", "Close or withdraw a permit to work (change)",
         "Close one permit to work in the name of an area authority. completed: the work is over and the performing authority "
         "hands the permit back; its status becomes closed. withdrawn: the permit is taken back before it starts, with a "
         "reason; its status becomes withdrawn. Either way it is no conflicting work for another permit after it. It is a "
         "decision for a named person. Refused with 409, and nothing closed or withdrawn, when the permit is closed or "
         "withdrawn already (AR-2); when the person is not held or holds no area authority competence in date on the company "
         "date (AR-1); and by AR-6 when completed is asked for a permit that is not live or whose start day is after the "
         "company date, when nobody or someone other than its performing authority hands it back, when withdrawn is asked for "
         "a live permit whose start day has come, or when a withdrawal gives no reason. An id the system does not hold "
         "answers 404. A blank name of the person who closes it, or an outcome that is neither word, answers 422.")
    def close_permit(body: ClosureBody, permit_id: str = permit_p):
        with st.lock:
            d = st.data
            p = permit_or_404(permit_id)
            once(d, p, "closure", NOT_CLOSED)
            person = holder_for(d, body.closed_by, AREA_AUTHORITY, NOT_CLOSED, on=today())
            started = p["start_at"][:10] <= today()
            starts = f"{p['id']} starts on {long_time(p['start_at'])}"
            if body.outcome == "completed":
                if p["status"] != "live":
                    raise refusal(f"{p['id']} is {p['status']}: only a live permit is closed as completed.", "AR-6", NOT_CLOSED)
                if not started:
                    raise refusal(f"{starts}, after the company date {long_date(today())}: a permit that has not started is "
                                  "withdrawn, not completed.", "AR-6", NOT_CLOSED)
                back = (body.handed_back_by or "").upper()
                if back != p["performing_authority"]:
                    said = f"{who(d, back)} hands it back" if back else "nobody hands it back"
                    raise refusal(f"The performing authority of {p['id']} is {who(d, p['performing_authority'])}, and {said}.",
                                  "AR-6", NOT_CLOSED)
                more, status = {"handed_back_by": back}, "closed"
                message = (f"{p['id']} is closed as completed by {body.closed_by} {person['name']}, handed back by "
                           f"{who(d, back)}.")
            else:
                if p["status"] == "live" and started:
                    raise refusal(f"{starts}, and the company date is {long_date(today())}: a live permit whose start day has "
                                  "come is closed as completed, not withdrawn.", "AR-6", NOT_CLOSED)
                if not body.reason:
                    raise refusal(f"No reason is given for the withdrawal of {p['id']}.", "AR-6", NOT_CLOSED)
                more, status = {"reason": body.reason}, "withdrawn"
                message = f"{p['id']} is withdrawn by {body.closed_by} {person['name']}: {body.reason.rstrip('.')}."
            p["closure"] = signed(body.outcome, body.closed_by, today(), **more)
            p["status"] = status
            st.save()
            return applied("permit_id", p["id"], "permit", p, message)
