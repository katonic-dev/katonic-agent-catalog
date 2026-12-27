"""Hydrocarbons, part 8: the validation of a well test against the well test validation rules WTV-1 to WTV-5 (Well Test
Validation).

For a well test the system checks its duration, its stable period and its separator readings, and sets its oil rate
against the well's latest accepted test taken before it. A test by a method other than the test separator is named as
one the rules do not cover. The check accepts and rejects no test: it names each daily report and candidate screen that
would read otherwise if the test were accepted. decide_well_test records the production engineer's decision.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, reg
from ..seed_common import long_date
from ..seed_hydrocarbons_production import CHANGE_PERCENT, MIN_DURATION_HOURS, MIN_STABLE_HOURS, PRODUCING_WELLS
from . import hydrocarbons_interventions, hydrocarbons_variance
from .decisions import (OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows,
                        saved_draft, signed, still_true)
from .shared import Check, join, measure, num, plural, proposal_of, register_check

SILENT = "for the production engineer, the test rules are silent"
NOT_VALID = "for the production engineer, not valid for allocation"
QUERY = "for the production engineer, a change to query before use"
VALID = "for the production engineer, valid for allocation"
MARKS = ("met", "not met", "missing", "to query", "no earlier test", "rules silent")
READINGS = (("oil_bbl_per_day", "oil rate"), ("water_cut_percent", "water cut"), ("gas_mscf_per_day", "gas rate"))
NOTHING = "Nothing was accepted or rejected."


def effect_of_accepting(d: dict, r: dict, today: str) -> list[str]:
    """Each row of a daily production report or a candidate screen whose standing changes when the test is accepted, in words."""
    after = {**d, "hc_well_tests": {**d["hc_well_tests"], r["id"]: {**r, "decision": "accepted"}}}
    out = []
    for check in (hydrocarbons_variance.CHECK, hydrocarbons_interventions.CHECK):
        for record in d[check.records].values():
            rows = zip(check.build(d, record, today)["rule_measures"], check.build(after, record, today)["rule_measures"])
            for was, then in rows:
                if was["standing"] != then["standing"]:
                    out.append(f"{record['id']}, {was['item']}: from {was['standing']} to {then['standing']}")
    return out


def effect_words(rows: list[str], verb: str) -> str:
    return (f"Accepting it {verb} {'this row' if len(rows) == 1 else 'these rows'} of other reads: {'; '.join(rows)}." if rows else
            f"Accepting it {verb} no standing in a daily production report or a candidate screen.")


def build(d: dict, r: dict, today: str) -> dict:
    well = PRODUCING_WELLS.get(r["well"], r["well"])
    if r["method"] != "test separator":
        ms = [measure("method", "WTV-5", "rules silent", f"The test was taken by {r['method']}, and the rules cover tests through "
                      "the test separator only: whether it is valid for allocation cannot be told from them.", r["id"],
                      method=r["method"])]
    else:
        ms = []
        h = r["duration_hours"]
        exact = f" Exactly {MIN_DURATION_HOURS} hours meets the rule." if h == MIN_DURATION_HOURS else ""
        ms.append(measure("duration", "WTV-1", "met" if h >= MIN_DURATION_HOURS else "not met",
                          f"The test ran for {plural(h, 'hour')}, against at least {MIN_DURATION_HOURS}.{exact}", r["id"],
                          hours=h))
        s = r["stable_hours"]
        ms.append(measure("stable period", "WTV-2", "met" if s >= MIN_STABLE_HOURS else "not met",
                          f"The test ended with {plural(s, 'hour')} of stable flow, against at least {MIN_STABLE_HOURS}.",
                          r["id"], hours=s))
        sep = r["separator"]
        gone = [w for k, w in READINGS if sep.get(k) is None]
        if gone:
            ms.append(measure("separator readings", "WTV-3", "missing", f"The {join(gone)} {'is' if len(gone) == 1 else 'are'} "
                              "not recorded at the test separator.", r["id"], missing=gone))
        else:
            ms.append(measure("separator readings", "WTV-3", "met", f"Oil {num(sep['oil_bbl_per_day'])} bbl a day, water cut "
                              f"{sep['water_cut_percent']}%, gas {num(sep['gas_mscf_per_day'])} mscf a day.", r["id"]))
        earlier = sorted((t for t in d["hc_well_tests"].values() if t["well"] == r["well"] and t["decision"] == "accepted"
                          and t["tested_on"] < r["tested_on"]), key=lambda t: t["tested_on"])
        oil = sep["oil_bbl_per_day"]
        if not earlier:
            ms.append(measure("earlier tests", "WTV-4", "no earlier test", f"Well {well} has no accepted test before this one, "
                              "so the rate has nothing to be compared with.", r["id"]))
        else:
            e = earlier[-1]
            was = e["separator"]["oil_bbl_per_day"]
            change = (Decimal((oil - was) * 100) / Decimal(was)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            said = (f"Oil {num(oil)} bbl a day against {num(was)} in {e['id']} of {long_date(e['tested_on'])}, the latest "
                    f"accepted test before it: a change of {change}%")
            if abs(change) > CHANGE_PERCENT:
                ms.append(measure("earlier tests", "WTV-4", "to query", f"{said}, more than {CHANGE_PERCENT}%.", e["id"],
                                  change_percent=float(change)))
            else:
                ms.append(measure("earlier tests", "WTV-4", "met", f"{said}, within {CHANGE_PERCENT}%.", e["id"],
                                  change_percent=float(change)))
    headline = (f"{r['id']}: the well test of well {well} ({r['well']}) taken on {long_date(r['tested_on'])} "
                f"{'through the' if r['method'] == 'test separator' else 'by'} {r['method']}; the production engineer's decision on it is {r['decision']}.")
    built = {"headline": headline, "rule_measures": ms}
    if r["decision"] == "pending" and proposal_of(ms, CHECK.proposals, CHECK.default) in (VALID, QUERY):
        built["if_accepted"] = effect_words(effect_of_accepting(d, r, today), "would change")
    return built


CHECK = Check(
    name="test validation", op="test_validation", records="hc_well_tests", path="/well-tests/{test_id}/validation",
    id_param="test_id", id_example="WTR-1203", kind="well test", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (NOT_VALID, ("not met", "missing")), (QUERY, ("to query",))),
    default=VALID, unchanged="No test was accepted or rejected.", build=build,
    case_description=("the test's duration, its stable period and its separator readings against the rules, and its oil rate "
                      "against the well's latest accepted test taken before it; for a pending test the rules let be accepted, "
                      "if_accepted names each row of a daily production report or a candidate screen that would change"),
    who="the production engineer", rules_words="the well test validation rules WTV-1 to WTV-5")


class WellTestDecision(ForgivingModel):
    decision: Literal["accept", "reject"] = Field(..., description="accept or reject.")
    decided_by: PersonId = Field(..., description="The id of the production engineer who decides, for example PER-3105.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved test validation the decision rests on.")
    query_answer: OptionalText = Field(None, description="What explains a change of rate of more than 25%. Needed to accept a test "
                                                         "whose rate is to query.")
    reason: OptionalText = Field(None, description="Why the test is rejected. Needed to reject.")


def register(app, ctx) -> None:
    st = ctx.store
    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

    @reg(app, "post", "/well-tests/{test_id}/decision", "decide_well_test", "Accept or reject a well test for allocation (change)",
         "Record the production engineer's decision on one pending well test. An accepted test gives the well's expected rate in "
         "the daily production reports of its day and the 90 days after it (DPV-1) and confirms the rate in the candidate screens "
         "(WIR-3); the message names each row that changed standing. A rejected test gives no rate. A closed allocation is not "
         "changed. The rules are WTV-1 to WTV-5, AR-1 to AR-3 and AR-11. Refused with 409, and nothing changed, when the test is "
         "already accepted or rejected; the person is not held or does not hold the authority of the production engineer; no test "
         "validation is saved with that version; the saved validation proposes something else than the rules give when read again; "
         "a rejection gives no reason; or, to accept, any row is not met, missing or rules silent, or a change of rate to query has "
         "no query_answer. An id the system does not hold answers 404. A blank name, a version that is not a whole number from 1, "
         "or another word than accept or reject answers 422.")
    def decide_well_test(body: WellTestDecision, test_id: str = Path(..., description="The well test's id, for example WTR-1206.")):
        d, today = st.data, st.settings.energy_today.isoformat()
        with st.lock:
            r = held_or_404(d, "hc_well_tests", test_id, "well test", "hydrocarbons system")
            once(d, r, "decided", NOTHING)
            if r["decision"] != "pending":
                raise refusal(f"{r['id']} is already {r['decision']}.", "AR-2", NOTHING)
            holder_for(d, body.decided_by, "production engineer", NOTHING)
            if body.decision == "reject" and not body.reason:
                raise refusal(f"A rejection says why, and no reason is given for {r['id']}.", "AR-11", NOTHING)
            draft = saved_draft(r, CHECK, body.draft_version, NOTHING)
            measures = still_true(d, CHECK, r, draft, today, NOTHING)
            said = {"query_answer": body.query_answer, "reason": body.reason}
            more = {"draft_version": draft["version"], **{k: v for k, v in said.items() if v}}
            if body.decision == "accept":
                asked = [m for m in measures if m["standing"] == "to query"]
                if asked and not body.query_answer:
                    raise refusal(f"{asked[0]['sentence']} The change is to be queried, and no query_answer is given.",
                                  (asked[0]["rule"], "AR-11"), NOTHING)
                answered = ("to query",) if body.query_answer else ()
                refuse_open_rows(r["id"], measures, ("met", "no earlier test", *answered), NOTHING, also="AR-11")
                effect = " " + effect_words(effect_of_accepting(d, r, today), "changed")
            else:
                effect = " It gives no expected rate and confirms no candidate."
            r["decision"] = {"accept": "accepted", "reject": "rejected"}[body.decision]
            r["decided"] = signed(r["decision"], body.decided_by, today, **more)
            st.save()
            return applied("test_id", r["id"], "well_test", r, f"{r['id']} is {r['decision']}.{effect}")
