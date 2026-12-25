"""Operations, part 3: the review of an area's override and inhibit register against the safety system override rules SBR-1
to SBR-5 (Safety System Override Review).

For each override, inhibit or bypass in force the system checks that an area authority with the competence in date
authorised it, that it names a risk assessment and at least one compensating measure, and that its expiry date has not
passed, and whether its system is one the rules cover. A renewed override is read by its renewal. The review removes no
override and authorises nothing.

One change is made in the name of an area authority: an override is removed or renewed. An override keeps what it was
applied under, and its renewal beside it. A removed override leaves the register's overrides and is kept under its
removed_overrides, so a shift log that names it can still be read.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, listing, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_operations_overrides import COVERED_SYSTEMS
from .decisions import (AREA_AUTHORITY, Day, OptionalText, PersonId, Text, applied, held_or_404, holder_for, once, refusal,
                        signed)
from .shared import Check, competence_on, join, measure, plural, register_check, who

SILENT = "for the area authority, the override rules are silent"
ACT = "for the area authority, overrides to act on"
ORDER = "for the area authority, every override in order"
MARKS = ("in order", "unauthorised", "no risk assessment", "no measure", "overdue", "rules silent")
ALL = "SBR-1 to SBR-4"
NOTHING = "Nothing was removed or renewed."
RENEWAL_DAYS = 7  # AR-7: exactly this many days from the company date is within the rule


def find_override(d: dict, ident: str) -> tuple[dict, dict]:
    """An override, in force or removed, and its register. An id no register holds answers 404."""
    held = {o["id"]: (r, o) for r in d["op_override_registers"].values()
            for o in r["overrides"] + r.get("removed_overrides", [])}
    r, o = held_or_404({"overrides": held}, "overrides", ident, "override", "operations system")
    return r, o


def as_renewed(o: dict) -> dict:
    """An override with the expiry, the risk assessment and the measures it stands under: its renewal's where it has one."""
    renewal = o.get("renewal") or {}
    return {**o, **{k: renewal[k] for k in ("expires_on", "risk_assessment", "compensating_measures") if k in renewal}}


def decision_said(d: dict, o: dict) -> str:
    """The sentences a shift log adds for an override renewed or removed after the shift. Empty when neither was done."""
    said = ""
    if o.get("renewal"):
        x = o["renewal"]
        said += f" It was renewed to {long_date(x['expires_on'])} by {who(d, x['by'])} on {long_date(x['on'])}."
    if o.get("removal"):
        said += f" It was removed by {who(d, o['removal']['by'])} on {long_date(o['removal']['on'])}."
    return said


def build(d: dict, r: dict, today: str) -> dict:
    ms = []
    for held in r["overrides"]:
        o, renewal = as_renewed(held), held.get("renewal")
        item = f"{o['id']} {o['tag']}"
        kind = o["kind"]
        if o["system"] not in COVERED_SYSTEMS:
            ms.append(measure(item, "SBR-5", "rules silent", f"The {kind} is on a {o['system']}, which the override rules do not "
                              f"cover (they cover {join(s + 's' for s in COVERED_SYSTEMS)}): whether it is in order cannot be told from the "
                              "rules.", o["id"], system=o["system"]))
            continue
        found = []
        if renewal:  # a renewal is an authorisation of its own, checked on the day it was made
            standing, said = competence_on(d, renewal["by"], AREA_AUTHORITY, renewal["on"])
            if standing != "met":
                found.append(("SBR-1", "unauthorised", f"The {kind} was renewed on {long_date(renewal['on'])} by "
                                                       f"{who(d, renewal['by'])}. {said}", renewal["by"]))
        elif not o.get("authorised_by"):
            found.append(("SBR-1", "unauthorised", f"No authorisation is recorded for the {kind} applied on "
                                                   f"{long_time(o['applied_at'])}.", o["id"]))
        else:
            standing, said = competence_on(d, o["authorised_by"], "area authority", o["applied_at"])
            if standing != "met":
                found.append(("SBR-1", "unauthorised", f"The {kind} applied on {long_time(o['applied_at'])} was authorised "
                                                       f"by {who(d, o['authorised_by'])}. {said}", o["authorised_by"]))
        if not o.get("risk_assessment"):
            found.append(("SBR-2", "no risk assessment", f"No risk assessment is named for the {kind}, applied on "
                                                         f"{long_time(o['applied_at'])} for {o['reason']}.", o["id"]))
        if not o.get("compensating_measures"):
            found.append(("SBR-3", "no measure", f"No compensating measure is recorded for the {kind}, applied on "
                                                 f"{long_time(o['applied_at'])} for {o['reason']}.", o["id"]))
        if o["expires_on"] < today[:10]:
            late = days_between(o["expires_on"], today)
            found.append(("SBR-4", "overdue", f"The {kind} expired on {long_date(o['expires_on'])}, {late} days before the "
                                              f"check on {long_date(today)}, and is still in the register.", o["id"]))
        for rule, standing, sentence, source in found:
            ms.append(measure(item, rule, standing, sentence, source))
        if not found:
            on = " It expires on the day of the check and is in date on it." if o["expires_on"] == today[:10] else ""
            by = (f"renewed on {long_date(renewal['on'])} by {who(d, renewal['by'])}" if renewal
                  else f"authorised by {who(d, o['authorised_by'])}")
            ms.append(measure(item, ALL, "in order", f"Applied on {long_time(o['applied_at'])} for {o['reason']}, {by}, an area "
                              f"authority in date; risk assessment "
                              f"{o['risk_assessment']}; compensating measures: {'; '.join(o['compensating_measures'])}; in date "
                              f"to {long_date(o['expires_on'])}.{on}", f"{o['id']}; {o['risk_assessment']}"))
    if not ms:
        ms.append(measure("register", ALL, "in order", f"No override, inhibit or bypass is in force on {long_date(today)}.",
                          r["id"]))
    headline = (f"{r['id']}: the override and inhibit register of the {r['area']}, {r['installation']}; "
                f"{plural(len(r['overrides']), 'override or inhibit', 'overrides and inhibits')} in force on {long_date(today)}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="override review", op="override_review", records="op_override_registers", path="/override-registers/{register_id}/review",
    id_param="register_id", id_example="SOR-1201", kind="override register", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (ACT, ("unauthorised", "no risk assessment", "no measure", "overdue"))),
    default=ORDER, unchanged="The register is unchanged: no override was removed, extended or authorised.", build=build,
    case_description=("for each override, inhibit or bypass in force its system and tag, who authorised it and whether their "
                      "area authority competence was in date, its risk assessment, its compensating measures and its expiry "
                      "date against the day of the check"),
    who="the area authority", rules_words="the safety system override rules SBR-1 to SBR-5")


class OverrideDecisionBody(ForgivingModel):
    decision: Literal["removed", "renewed"] = Field(..., description="removed when the system is back in service; renewed when "
                                                                     "the override stands for longer.")
    decided_by: PersonId = Field(..., description="The id of the area authority who decides, for example PER-3002.")
    expires_on: Day | None = Field(None, description="For renewed: the last day the override stands, as YYYY-MM-DD, after the "
                                                     "expiry date it has and no more than 7 days from the company date.")
    risk_assessment: OptionalText = Field(None, description="For renewed: the risk assessment it stands under, for example "
                                                            "TRA-4212.")
    compensating_measures: list[Text] | None = Field(None, description="For renewed: each compensating measure in place while it "
                                                                       "stands. At least one.")
    restored_note: OptionalText = Field(None, description="For removed: how the system was put back in service and proved.")


def register(app, ctx) -> None:
    st = ctx.store

    def today() -> str:
        return st.settings.energy_today.isoformat()

    @reg(app, "get", "/override-rules", "get_override_rules", "Get the safety system override rules SBR-1 to SBR-5",
         "Read the safety system override rules SBR-1 to SBR-5, each with its id, title and words. It judges no override: "
         "the review read of a register does that.")
    def get_override_rules():
        return listing(list(st.data["op_override_rules"].values()), sentence="The override rules are SBR-1 to SBR-5.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

    @reg(app, "post", "/overrides/{override_id}/decision", "decide_override", "Remove or renew an override (change)",
         "Remove or renew one override, inhibit or bypass in the name of an area authority. removed takes it out of its "
         "register's overrides and keeps it under removed_overrides with the note of how the system was restored. renewed "
         "keeps it in the register with a renewal beside it: the new expiry date, the risk assessment and the measures, all "
         "three sent with the call, which the review then reads. A renewed override can still be removed. It is a decision "
         "for a named person. Refused with 409, and nothing removed or renewed, when the override is removed already, or a "
         "renewal is asked for one already renewed (AR-2); when the person is not held or holds no area authority competence "
         "in date on the company date (AR-1); when a removal gives no restored note (AR-7); and a renewal when the override "
         "rules do not cover its system (SBR-5), when it is past its expiry date (SBR-4), when it gives no expiry date (SBR-4), "
         "no risk assessment (SBR-2) or no compensating measure (SBR-3), and when the new expiry date is before the company "
         "date, is not after the expiry date the override has, or is more than 7 days after the company date (AR-7). Exactly 7 "
         "days is within the rule. An id no register holds answers 404. A blank name or measure, a date "
         "the calendar does not have, or a decision that is neither word, answers 422.")
    def decide_override(body: OverrideDecisionBody, override_id: str = Path(..., description="The override's id, for example "
                                                                                             "SOV-1212.")):
        with st.lock:
            d = st.data
            r, o = find_override(d, override_id)
            once(d, o, "removal", NOTHING)
            if body.decision == "renewed":
                once(d, o, "renewal", NOTHING)
            person = holder_for(d, body.decided_by, AREA_AUTHORITY, NOTHING, on=today())
            by = f"{body.decided_by} {person['name']}"
            if body.decision == "removed":
                if not body.restored_note:
                    raise refusal(f"No restored note is given for the removal of {o['id']}: it says how the system was put back "
                                  "in service.", "AR-7", NOTHING)
                o["removal"] = signed("removed", body.decided_by, today(), restored_note=body.restored_note)
                r["overrides"] = [x for x in r["overrides"] if x["id"] != o["id"]]
                r.setdefault("removed_overrides", []).append(o)
                message = f"{o['id']}, the {o['kind']} of {o['tag']}, is removed from {r['id']} by {by}."
            else:
                expires_on = _renewal_day(o, body, today())
                o["renewal"] = signed("renewed", body.decided_by, today(), expires_on=expires_on,
                                      risk_assessment=body.risk_assessment, compensating_measures=body.compensating_measures)
                message = (f"{o['id']}, the {o['kind']} of {o['tag']}, is renewed on {r['id']} by {by}, to "
                           f"{long_date(expires_on)}.")
            st.save()
            return applied("override_id", o["id"], "override", o, message)


def _renewal_day(o: dict, body: OverrideDecisionBody, today: str) -> str:
    """The day a renewal runs to, or its refusal."""
    if o["system"] not in COVERED_SYSTEMS:
        raise refusal(f"{o['id']} is on a {o['system']}, which the override rules do not cover, so it is not renewed under them.",
                      ("SBR-5", "AR-7"), NOTHING)
    if o["expires_on"] < today:
        raise refusal(f"{o['id']} expired on {long_date(o['expires_on'])}, {days_between(o['expires_on'], today)} days before the "
                      f"company date {long_date(today)}: it is removed, not renewed.", ("SBR-4", "AR-7"), NOTHING)
    lacks = [(rule, words) for rule, words, given in (
        ("SBR-4", "no expiry date", body.expires_on), ("SBR-2", "no risk assessment", body.risk_assessment),
        ("SBR-3", "no compensating measure", body.compensating_measures)) if not given]
    if lacks:
        raise refusal(f"The renewal of {o['id']} gives {join(words for _, words in lacks)}.",
                      [rule for rule, _ in lacks] + ["AR-7"], NOTHING)
    days = days_between(today, body.expires_on)
    if days < 0:
        raise refusal(f"A renewal of {o['id']} to {long_date(body.expires_on)} ends before the company date {long_date(today)}.",
                      "AR-7", NOTHING)
    if body.expires_on <= o["expires_on"]:
        raise refusal(f"A renewal of {o['id']} to {long_date(body.expires_on)} does not run past {long_date(o['expires_on'])}, the "
                      "expiry date it has.", "AR-7", NOTHING)
    if days > RENEWAL_DAYS:
        raise refusal(f"A renewal of {o['id']} to {long_date(body.expires_on)} is {days} days from the company date "
                      f"{long_date(today)}, more than {RENEWAL_DAYS} days.", "AR-7", NOTHING)
    return body.expires_on
