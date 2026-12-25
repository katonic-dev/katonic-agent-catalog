"""Network, part 3: the monthly water balance of the district metered areas and the loss rules LL-1 to LL-4, added to
the network app.

For a month the system measures each district: the inflow its district meter recorded, the volume billed, the unbilled
use the utility authorised, the allowance for meter under-registration (2% of the volume billed), the unexplained loss
and its share of the inflow, and the one loss rule that applies. Nothing here raises a leak job or changes a bill.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, reg
from ..seed_common import MONTHS
from ..seed_network_water_balance import ALLOWANCE_PERCENT, GAP_LIMIT_DAYS, LOSS_LIMIT_PERCENT

DRAFT_SETS = ("loss_review_drafts",)
MARK = Literal["within allowance", "unexplained loss", "meter to check", "cannot be told"]
PROPOSAL = Literal["for the network loss manager, no district to follow up", "for the network loss manager, districts to follow up",
                   "for the network loss manager, a record to settle first"]
STANDINGS = ("within allowance", "unexplained loss", "meter to check", "cannot be told")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _v(n: int) -> str:
    return f"{n:,} m3"


def period_of(text: str) -> str:
    """2026-10, Oct 2026 or October 2026 -> 2026-10. Anything else is given back as it came."""
    t = " ".join(text.strip().split())
    if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", t):
        return t
    m = re.fullmatch(r"([A-Za-z]+) (20\d\d)", t)
    if m:
        word = m.group(1).lower()
        for n, full in enumerate(FULL_MONTHS, start=1):
            if word in (full, full[:3]):
                return f"{m.group(2)}-{n:02d}"
    return t


class LossRow(ForgivingModel):
    district_id: str = Field(..., min_length=1, description="The district metered area's id, for example DMA-2199.")
    what_the_records_show: str = Field(..., min_length=1, description="What the balance shows for the district, in one line, with the system's figures.")
    rule: str = Field(..., min_length=1, description="The id of the loss rule that applies, LL-1 to LL-4.")
    source: str = Field("-", description="The balance's id and the district meter's id.")
    mark: MARK = Field(..., description="within allowance, unexplained loss, meter to check or cannot be told.")


class LossReview(ForgivingModel):
    rows: list[LossRow] = Field(..., min_length=1, description="One row for each district of the balance, in the order of the balance.")
    proposal: PROPOSAL = Field(..., description=(
        "for the network loss manager, no district to follow up: every district within allowance. for the network loss "
        "manager, districts to follow up: a district with unexplained loss or a meter to check. for the network loss manager, "
        "a record to settle first: a district whose inflow cannot be told. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the network loss manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    period_p = Path(..., description="The month of the balance, as 2026-10 or Oct 2026.")

    def balance_or_404(period: str) -> dict:
        key = period_of(period)
        b = d().get("nw_water_balances", {}).get(key)
        if b is None:
            m = re.fullmatch(r"(20\d\d)-(\d\d)", key)
            shown = f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}" if m and 1 <= int(m.group(2)) <= 12 else period
            raise HTTPException(404, f"No water balance for {shown}. The network system holds no water balance for that month. "
                                     "Nothing else was looked up and nothing was saved.")
        return b

    def received(b: dict) -> dict:
        return {**{k: v for k, v in b.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"loss_reviews": len(b.get("loss_review_drafts", []))}}

    def rule(rid: str) -> dict:
        return d().get("nw_loss_rules", {}).get(rid, {"id": rid, "title": rid})

    def measure(b: dict, x: dict) -> dict:
        did, label = x["district_id"], b["period_written_out"]
        days = x["days_in_month"]
        allowance = (x["billed_m3"] * ALLOWANCE_PERCENT + 50) // 100
        district = f"{did}, {x['name']}, in {x['zone_id']}, {x['zone_name']}, {x['properties']} properties, fed through the district meter {x['district_meter_id']}."
        used = (f"Billed {_v(x['billed_m3'])}; unbilled use authorised {_v(x['unbilled_authorised_m3'])} ({x['unbilled_was']}); "
                f"allowance for meter under-registration {_v(allowance)} ({ALLOWANCE_PERCENT}% of the volume billed).")
        loss = pct = None
        if x["inflow_m3"] is None:
            rid = "LL-4"
            inflow = (f"In {label} the district meter {x['district_meter_id']} recorded on {x['days_recorded']} of {days} days: "
                      f"{x['gap_reason']}. Data is missing on {x['days_missing']} days, more than {GAP_LIMIT_DAYS}, so the inflow "
                      "cannot be told.")
            loss_s = f"The unexplained loss of {did} in {label} cannot be told."
        else:
            est = (f", with {x['days_estimated']} days estimated by the system because {x['gap_reason']}" if x["days_estimated"] else
                   f", on all {days} days")
            inflow = f"In {label} the district meter {x['district_meter_id']} recorded {_v(x['inflow_m3'])} into {did}{est}."
            loss = x["inflow_m3"] - x["billed_m3"] - x["unbilled_authorised_m3"] - allowance
            if loss < 0:
                rid = "LL-3"
                loss_s = (f"Billed use, unbilled use and the allowance come to {_v(-loss)} more than the inflow, so the district "
                          "meter or the billing of the district is to be checked.")
            else:
                pct = f"{loss * 100 / x['inflow_m3']:.1f}%"
                rid = "LL-1" if loss * 100 <= LOSS_LIMIT_PERCENT * x["inflow_m3"] else "LL-2"
                loss_s = f"Unexplained loss {_v(loss)}, {pct} of the inflow."
        r = rule(rid)
        why = {"LL-1": f"{pct} is {LOSS_LIMIT_PERCENT}.0% of the inflow or less, so LL-1 applies.",
               "LL-2": f"{pct} is more than {LOSS_LIMIT_PERCENT}.0% of the inflow, so LL-2 applies.",
               "LL-3": "The use is more than the inflow, so LL-3 applies and no loss is worked out.",
               "LL-4": f"Data is missing on more than {GAP_LIMIT_DAYS} days, so LL-4 applies."}[rid]
        return {"district_id": did, "district_sentence": district, "inflow_sentence": inflow, "use_sentence": used,
                "allowance_m3": allowance, "unexplained_loss_m3": loss, "loss_share_of_inflow": pct, "loss_sentence": loss_s,
                "rule": rid, "rule_title": r.get("title"), "standing": r.get("gives"), "rule_sentence": f"{rid}, {r.get('title')}: {why}",
                "source": f"{b['id']}; {x['district_meter_id']}"}

    def whole(b: dict) -> dict:
        items = [measure(b, x) for x in b["districts"]]
        by: dict = {}
        for m in items:
            by.setdefault(m["standing"], []).append(m["district_id"])
        follow = by.get("unexplained loss", []) + by.get("meter to check", [])
        unknown = by.get("cannot be told", [])
        return {**received(b), "added_by_the_utility": {
            "district_measures": items,
            "standing_by_district": {m["district_id"]: m["standing"] for m in items},
            "standings_sentence": f"Of the {len(items)} districts in {b['period_written_out']}: " + " ".join(
                f"{s[0].upper() + s[1:]}: {_join(by.get(s, []))}." for s in STANDINGS),
            "districts_to_follow_up": follow,
            "follow_up_sentence": (f"Districts to follow up for {b['period_written_out']}: {_join(follow)}." if follow else
                                   f"No district of {b['period_written_out']} has unexplained loss or a meter to check."),
            "districts_not_told": unknown,
            "records_to_settle_sentence": (f"The inflow of {_join(unknown)} cannot be told for {b['period_written_out']}." if unknown else
                                           f"Every district of {b['period_written_out']} has its inflow."),
        }}

    @reg(app, "get", "/water-balances", "list_water_balances", "List the monthly water balances",
         "List the monthly water balances of the district metered areas, as closed: the balance's id, the month as 2026-10 "
         "and written out, the status, and for each district the district meter, the days recorded, estimated and missing, the "
         "inflow, the volume billed and the unbilled use authorised, in m3. The list holds nothing worked out and no saved "
         "loss review: drafts_on_file only counts them.")
    def list_water_balances():
        items = [received(b) for b in d().get("nw_water_balances", {}).values()]
        return listing(items, sentence=f"Water balances listed: {len(items)}.")

    @reg(app, "get", "/water-balances/{period}", "get_water_balance", "Get one month's water balance with each district measured",
         "Read the water balance of one month, whole, in one call. The month is given as 2026-10, Oct 2026 or October 2026. "
         "First the balance as closed: its id, the month, the status, and for each district metered area its name, its water "
         "supply zone, its district meter, the properties in it, the days of the month the meter recorded, the days the system "
         "estimated (up to 3) and the days missing with the reason, the inflow in m3 (empty when more than 3 days are "
         "missing), the volume billed and the unbilled use authorised with what it was. Then, under added_by_the_utility, "
         "district_measures, one for each district in the order of the balance, each with a sentence on the district, on its "
         "inflow, on its use, on its loss and on the rule; the allowance for meter under-registration (2% of the volume "
         "billed, rounded to the whole m3); the unexplained loss (inflow less billed, unbilled and the allowance) and its share "
         "of the inflow to one decimal; the one loss rule that applies (LL-1 to LL-4) with its title and its standing (within "
         "allowance, unexplained loss, meter to check, cannot be told); and its source. LL-1: a loss of 15.0% of the inflow or "
         "less, exactly 15.0% included. LL-2: more than 15.0%. LL-3: billed and unbilled use with the allowance more than the "
         "inflow. LL-4: data missing on more than 3 days. Then the standing of each district, a sentence that lists the "
         "districts by standing, a sentence on the districts to follow up and a sentence on the districts whose inflow cannot "
         "be told. The read raises no leak job and changes no bill. Saved loss reviews are not part of this read: "
         "drafts_on_file only counts them. A month the system does not hold answers 404 with the month written out.")
    def get_water_balance(period: str = period_p):
        return whole(balance_or_404(period))

    @reg(app, "get", "/water-balances/{period}/loss-reviews", "list_loss_reviews", "List the loss reviews saved on a month's water balance",
         "Read every loss review saved on one month's water balance, oldest first, each with its version number, who wrote it "
         "and when, its rows (district, what the records show, rule, source, mark), its proposal and its summary. A saved "
         "review is a proposal for the network loss manager, not a leak job. With none saved the list is empty and a sentence "
         "says so. A month the system does not hold answers 404.")
    def list_loss_reviews(period: str = period_p):
        b = balance_or_404(period)
        items = b.get("loss_review_drafts", [])
        return listing(items, period=b["period"], sentence=(f"{len(items)} saved loss review{'' if len(items) == 1 else 's'} for "
                                                            f"{b['period_written_out']}." if items else
                                                            f"No loss review is saved for {b['period_written_out']}."))

    @reg(app, "post", "/water-balances/{period}/loss-reviews", "save_loss_review",
         "Save a loss review of a month's water balance for the network loss manager (draft)",
         "Save the loss review of one month: one row for each district of the balance, each with what the records show, the "
         "rule, the source and a mark (within allowance, unexplained loss, meter to check, cannot be told), then the proposal "
         "(for the network loss manager, no district to follow up; districts to follow up; a record to settle first) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. It raises no leak job, changes no bill and leaves the balance as it was. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above, a rule is not LL-1 to LL-4, "
         "or the rows are not one for each district of the balance. "
         "A month the system does not hold answers 404 and nothing is saved.")
    def save_loss_review(body: LossReview, period: str = period_p):
        b = balance_or_404(period)
        rows = [r.model_dump() for r in body.rows]
        held = [x["district_id"] for x in b["districts"]]
        for r in rows:
            r["district_id"], r["rule"] = r["district_id"].strip().upper(), r["rule"].strip().upper()
        sent = [r["district_id"] for r in rows]
        if sorted(sent) != sorted(held):
            raise HTTPException(422, f"The loss review must have one row for each district of {b['period_written_out']} ({_join(held)}), "
                                     f"each once. It has rows for {_join(sent)}. Nothing was saved.")
        bad = list(dict.fromkeys(r["rule"] for r in rows if r["rule"] not in d().get("nw_loss_rules", {})))
        if bad:
            raise HTTPException(422, f"The loss review names {_join(bad)}, which is not a loss rule. Use LL-1 to LL-4. Nothing was saved.")
        v = st.add_draft(b, "loss_review_drafts", {"period": b["period"], "rows": rows, "proposal": body.proposal,
                                                   "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "period": b["period"], "draft": v,
                "message": f"Loss review version {v['version']} is saved for {b['period_written_out']} as a draft. No leak job was raised."}
