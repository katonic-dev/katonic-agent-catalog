"""Integrity, part 6: the review of an inline inspection run's anomalies against the anomaly response rules PIA-1 to PIA-4
(Pipeline Inspection Anomaly Review).

For a run the system sorts each anomaly into immediate response, scheduled response or monitoring by its size, and gives
the date each response is due from the day the report was received. A feature the rules do not cover is named. It sets
no operating pressure and orders no repair.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import listing, reg
from ..seed_common import long_date
from ..seed_integrity_pipelines import (DENT_PERCENT, FEATURES, IMMEDIATE_DAYS, IMMEDIATE_PERCENT, SCHEDULED_DAYS,
                                        SCHEDULED_PERCENT)
from .shared import Check, measure, register_check

SILENT = "for the pipeline integrity engineer, the anomaly rules are silent"
IMMEDIATE = "for the pipeline integrity engineer, anomalies needing immediate response"
SCHEDULE = "for the pipeline integrity engineer, anomalies to schedule"
MONITOR = "for the pipeline integrity engineer, anomalies to monitor only"
MARKS = ("immediate", "scheduled", "monitor", "rules silent")


def plus(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def build(d: dict, r: dict, today: str) -> dict:
    got = r["report_received_on"]
    ms = []
    for a in r["anomalies"]:
        item = f"{a['id']} at km {a['km']:.2f}"
        if a["feature"] not in FEATURES:
            ms.append(measure(item, "PIA-4", "rules silent", f"A {a['feature']} at km {a['km']:.2f}: the rules cover "
                              "metal loss and dents only, so its response cannot be told from them.", a["id"],
                              feature=a["feature"]))
            continue
        if a["feature"] == "metal loss":
            size = a["depth_percent_wall"]
            said = f"Metal loss of {size}% of the {r['wall_mm']} mm wall"
            if size >= IMMEDIATE_PERCENT:
                exact = f" Exactly {IMMEDIATE_PERCENT}% is immediate." if size == IMMEDIATE_PERCENT else ""
                standing, rule, words = "immediate", "PIA-1", f"{said}, {IMMEDIATE_PERCENT}% or more.{exact}"
            elif size >= SCHEDULED_PERCENT:
                exact = f" Exactly {SCHEDULED_PERCENT}% is scheduled." if size == SCHEDULED_PERCENT else ""
                standing, rule, words = "scheduled", "PIA-2", (f"{said}, {SCHEDULED_PERCENT}% or more and under "
                                                               f"{IMMEDIATE_PERCENT}%.{exact}")
            else:
                standing, rule, words = "monitor", "PIA-3", f"{said}, under {SCHEDULED_PERCENT}%."
        else:
            size = a["size_percent"]
            said = f"A dent of {size}% of the {r['diameter_mm']} mm diameter"
            if a["with_metal_loss"]:
                standing, rule, words = "immediate", "PIA-1", f"{said}, with metal loss."
            elif size >= DENT_PERCENT:
                exact = f" Exactly {DENT_PERCENT}% is scheduled." if size == DENT_PERCENT else ""
                standing, rule, words = "scheduled", "PIA-2", f"{said}, {DENT_PERCENT}% or more, with no metal loss.{exact}"
            else:
                standing, rule, words = "monitor", "PIA-3", f"{said}, under {DENT_PERCENT}%, with no metal loss."
        if standing == "immediate":
            words += f" Response due by {long_date(plus(got, IMMEDIATE_DAYS))}, {IMMEDIATE_DAYS} days after the report."
            due = plus(got, IMMEDIATE_DAYS)
        elif standing == "scheduled":
            words += f" Response due by {long_date(plus(got, SCHEDULED_DAYS))}, {SCHEDULED_DAYS} days after the report."
            due = plus(got, SCHEDULED_DAYS)
        else:
            words += " Monitored at the next run."
            due = None
        ms.append(measure(item, rule, standing, words, a["id"], due_on=due))
    headline = (f"{r['id']}: the inline inspection of the {r['pipeline']} ({r['length_km']} km, {r['diameter_mm']} mm, wall "
                f"{r['wall_mm']} mm, maximum allowable operating pressure {r['maop_bar']} bar), run on "
                f"{long_date(r['run_on'])}, report received on {long_date(got)}; {len(r['anomalies'])} anomalies.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="anomaly review", op="anomaly_review", records="in_ili_runs", path="/inspection-runs/{run_id}/anomalies",
    id_param="run_id", id_example="ILR-2001", kind="inspection run", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (IMMEDIATE, ("immediate",)), (SCHEDULE, ("scheduled",))), default=MONITOR,
    unchanged="No operating pressure was set and no repair was ordered.", build=build,
    case_description=("for each anomaly its feature, position and size against the pipeline's wall and diameter, the response "
                      "it needs, and the date that response is due from the day the report was received"),
    who="the pipeline integrity engineer", rules_words="the anomaly response rules PIA-1 to PIA-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/anomaly-rules", "get_anomaly_rules", "Get the anomaly response rules PIA-1 to PIA-4",
         "Read the anomaly response rules PIA-1 to PIA-4 for inline inspection anomalies, each with its id, title and words. "
         "It judges no anomaly: the anomalies read of an inspection run does that.")
    def get_anomaly_rules():
        return listing(list(st.data["in_anomaly_rules"].values()), sentence="The anomaly rules are PIA-1 to PIA-4.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
