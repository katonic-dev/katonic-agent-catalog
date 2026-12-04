"""Operations, part 3: the review of an area's override and inhibit register against the safety system override rules SBR-1
to SBR-5 (Safety System Override Review).

For each override, inhibit or bypass in force the system checks that an area authority with the competence in date
authorised it, that it names a risk assessment and at least one compensating measure, and that its expiry date has not
passed, and whether its system is one the rules cover. It removes no override and authorises nothing.
"""

from __future__ import annotations

from ..common import listing, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_operations_overrides import COVERED_SYSTEMS
from .operations_permits import competence_on, who
from .shared import Check, join, measure, register_check

SILENT = "for the area authority, the override rules are silent"
ACT = "for the area authority, overrides to act on"
ORDER = "for the area authority, every override in order"
MARKS = ("in order", "unauthorised", "no risk assessment", "no measure", "overdue", "rules silent")
ALL = "SBR-1 to SBR-4"


def build(d: dict, r: dict, today: str) -> dict:
    ms = []
    for o in r["overrides"]:
        item = f"{o['id']} {o['tag']}"
        kind = o["kind"]
        if o["system"] not in COVERED_SYSTEMS:
            ms.append(measure(item, "SBR-5", "rules silent", f"The {kind} is on a {o['system']}, which the override rules do not "
                              f"cover (they cover {join(s + 's' for s in COVERED_SYSTEMS)}): whether it is in order cannot be told from the "
                              "rules.", o["id"], system=o["system"]))
            continue
        found = []
        if not o.get("authorised_by"):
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
            ms.append(measure(item, ALL, "in order", f"Applied on {long_time(o['applied_at'])} for {o['reason']}, authorised by "
                              f"{who(d, o['authorised_by'])}, an area authority in date; risk assessment "
                              f"{o['risk_assessment']}; compensating measures: {'; '.join(o['compensating_measures'])}; in date "
                              f"to {long_date(o['expires_on'])}.{on}", f"{o['id']}; {o['risk_assessment']}"))
    headline = (f"{r['id']}: the override and inhibit register of the {r['area']}, {r['installation']}; "
                f"{len(r['overrides'])} overrides and inhibits in force on {long_date(today)}.")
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


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/override-rules", "get_override_rules", "Get the safety system override rules SBR-1 to SBR-5",
         "Read the safety system override rules SBR-1 to SBR-5, each with its id, title and words. It judges no override: "
         "the review read of a register does that.")
    def get_override_rules():
        return listing(list(st.data["op_override_rules"].values()), sentence="The override rules are SBR-1 to SBR-5.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
