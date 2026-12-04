"""HSE, part 5: the follow-up of a methane leak detection survey against the leak repair rules MLR-1 to MLR-4 (Methane
Leak Repair Follow-Up).

For each leak a survey found the system checks the first repair attempt, the repair and the re-survey against their
deadlines from the day the leak was found, as of the day of the review, and names each one late or overdue. A leak with
no emission rate measured is named as one the deadlines do not judge. It reports nothing to any authority.
"""

from __future__ import annotations

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_hse_leaks import FIRST_ATTEMPT_DAYS, REPAIR_DAYS, RESURVEY_DAYS
from .shared import Check, measure, plural, register_check

SILENT = "for the environmental adviser, the leak rules are silent"
ACT = "for the environmental adviser, leaks late or overdue"
CLEAR = "for the environmental adviser, every leak in time"
MARKS = ("in time", "late", "overdue", "rules silent")


def findings(k: dict, cut: str) -> list:
    found = k["found_on"]
    out = []
    if k["first_attempt_on"]:
        n = days_between(found, k["first_attempt_on"])
        if n > FIRST_ATTEMPT_DAYS:
            out.append(("MLR-1", "late", f"First repair attempt on {long_date(k['first_attempt_on'])}, {n} days after it was "
                        f"found on {long_date(found)}, more than {FIRST_ATTEMPT_DAYS}."))
    elif days_between(found, cut) > FIRST_ATTEMPT_DAYS:
        out.append(("MLR-1", "overdue", f"Found on {long_date(found)}, {days_between(found, cut)} days before the review, "
                    f"with no repair attempt: more than {FIRST_ATTEMPT_DAYS} days."))
    if k["repaired_on"]:
        n = days_between(found, k["repaired_on"])
        if n > REPAIR_DAYS:
            out.append(("MLR-2", "late", f"Repaired on {long_date(k['repaired_on'])}, {n} days after it was found, more "
                        f"than {REPAIR_DAYS}."))
        if k["resurveyed_on"]:
            m = days_between(k["repaired_on"], k["resurveyed_on"])
            if m > RESURVEY_DAYS or not k["resurvey_found_no_leak"]:
                tail = "" if k["resurvey_found_no_leak"] else ", and the re-survey found it leaking"
                out.append(("MLR-3", "late", f"Re-surveyed on {long_date(k['resurveyed_on'])}, {m} days after the repair"
                            f"{tail}."))
        elif days_between(k["repaired_on"], cut) > RESURVEY_DAYS:
            out.append(("MLR-3", "overdue", f"Repaired on {long_date(k['repaired_on'])} and not re-surveyed, "
                        f"{days_between(k['repaired_on'], cut)} days before the review: more than {RESURVEY_DAYS}."))
    elif days_between(found, cut) > REPAIR_DAYS:
        out.append(("MLR-2", "overdue", f"Found on {long_date(found)}, {days_between(found, cut)} days before the review, "
                    f"and not repaired: more than {REPAIR_DAYS} days."))
    return out


def in_time(k: dict, cut: str) -> str:
    found = k["found_on"]
    steps = []
    if k["first_attempt_on"]:
        n = days_between(found, k["first_attempt_on"])
        exact = f" (exactly {FIRST_ATTEMPT_DAYS} days is in time)" if n == FIRST_ATTEMPT_DAYS else ""
        steps.append(f"first attempt on {long_date(k['first_attempt_on'])}, {n} days after it was found{exact}")
    else:
        steps.append(f"no repair attempt yet, {days_between(found, cut)} days after it was found, within "
                     f"{FIRST_ATTEMPT_DAYS}")
    if k["repaired_on"]:
        steps.append(f"repaired on {long_date(k['repaired_on'])}")
    if k["resurveyed_on"]:
        steps.append(f"re-surveyed on {long_date(k['resurveyed_on'])} with no leak found")
    return f"Found on {long_date(found)} at {k['rate_g_per_h']} g/h; " + "; ".join(steps) + "."


def build(d: dict, r: dict, today: str) -> dict:
    cut = r["reviewed_on"]
    ms = []
    for k in r["leaks"]:
        item = f"{k['leak']} {k['component']}"
        if k["rate_g_per_h"] is None:
            ms.append(measure(item, "MLR-4", "rules silent", f"Found on {long_date(k['found_on'])} with no emission rate "
                              "measured: the deadlines are not set for it, so whether it is in time cannot be told.",
                              k["leak"]))
            continue
        out = findings(k, cut)
        for rule, standing, sentence in out:
            ms.append(measure(item, rule, standing, f"{sentence} Emission rate {k['rate_g_per_h']} g/h.", k["leak"]))
        if not out:
            ms.append(measure(item, "MLR-1 to MLR-3", "in time", in_time(k, cut), k["leak"]))
    headline = (f"{r['id']}: the leak detection survey of the {r['area']}, {r['installation']}, on "
                f"{long_date(r['surveyed_on'])}; {plural(len(r['leaks']), 'leak')} found, followed up to {long_date(cut)}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="leak follow-up", op="leak_follow_up", records="hs_leak_surveys", path="/leak-surveys/{survey_id}/follow-up",
    id_param="survey_id", id_example="LDS-2301", kind="leak survey", system_words="HSE system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (ACT, ("late", "overdue"))), default=CLEAR,
    unchanged="Nothing was reported to any authority and no repair record was changed.", build=build,
    case_description=("for each leak found the first repair attempt, the repair and the re-survey against their deadlines "
                      "from the day it was found, as of the day of the review"),
    who="the environmental adviser", rules_words="the leak repair rules MLR-1 to MLR-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/leak-rules", "get_leak_rules", "Get the leak repair rules MLR-1 to MLR-4",
         "Read the methane leak repair rules MLR-1 to MLR-4, each with its id, title and words. It judges no leak: the "
         "follow-up read of a survey does that.")
    def get_leak_rules():
        return listing(list(st.data["hs_leak_rules"].values()), sentence="The leak rules are MLR-1 to MLR-4.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
