"""Licensing, part 4: licences and the renewal rules RN-1 to RN-7, added to the licensing app.

For a month the system lists every licence that expires in it and every licence already expired and not renewed whose lapse
no officer has recorded. For each it works out the last day to renew, the last day of the grace period (10 working days, the
holidays of Meridia passed over), whether the licence has lapsed and since when, the days each debt is past its due date,
whether an inspection is needed before expiry, whether the holder and the registry's owner match, and the action the rules
give, the first that applies. Nothing here renews a licence or records a lapse.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import add_working_days, long_date
from ..seed_licensing_inspections import finding_of, reports_at
from ..seed_licensing_renewals import ACTIONS, GRACE_WORKING_DAYS, LATE_FEE_USD
from ..seed_registry import business_of, money_owed_by, name_of, owed_measure
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal, holidays_between, join, same_date_months_before

ACTION = Literal["the licence has lapsed, for the licensing officer", "records disagree", "ask for the money owed",
                 "ask for the outstanding conditions", "book an inspection", "send a late reminder, in the grace period",
                 "send a renewal reminder", "renewal in hand"]
PROPOSAL = Literal["for the licensing officer, every licence has an action", "for the licensing officer, a record to settle first"]
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
               "december")
FOOD = "food business licence"


def read_month(text: str) -> tuple[int, int] | None:
    """2026-12, December 2026, Dec 2026 or 12/2026 as (year, month); None when it is not a month."""
    t = (text or "").strip().lower().replace(",", " ")
    try:
        if len(t) >= 7 and t[4] == "-":
            y, m = int(t[:4]), int(t[5:7])
            return (y, m) if 1 <= m <= 12 else None
        if "/" in t:
            m, y = t.split("/", 1)
            return (int(y), int(m)) if 1 <= int(m) <= 12 else None
        parts = t.split()
        if len(parts) == 2 and parts[1].isdigit():
            month = next((i + 1 for i, name in enumerate(FULL_MONTHS) if name.startswith(parts[0][:3]) and len(parts[0]) >= 3), None)
            return (int(parts[1]), month) if month else None
    except ValueError:
        return None
    return None


class RenewalRow(ForgivingModel):
    licence: NeededText = Field(..., description="The licence's id, for example LIC-5203.")
    holder_and_kind: str = Field("-", description="The holder named on the licence, the business and the licence kind.")
    expires: str = Field("-", description="The expiry date as the system wrote it, for example 9 Dec 2026.")
    last_day_of_grace: str = Field("-", description="The last day of the grace period as the system wrote it.")
    what_the_records_show: str = Field("-", description=(
        "What the records show in one line: renewal received or not, conditions, money owed, inspection, holder and owner. "
        "Where two records disagree, each after the record that gives it."))
    proposed_action: ACTION = Field(..., description=(
        "Exactly one of the actions, the first that applies: the licence has lapsed, for the licensing officer; records "
        "disagree; ask for the money owed; ask for the outstanding conditions; book an inspection; send a late reminder, in "
        "the grace period; send a renewal reminder; renewal in hand."))


class RenewalList(ForgivingModel):
    month: str | None = Field(None, description="The month of the list, for example December 2026 or 2026-12. Send this or "
                                                "a licence id.")
    licence_id: str | None = Field(None, description="One licence's id, for example LIC-5203, when the draft is one "
                                                     "licence's row. Send this or a month.")
    rows: list[RenewalRow] = Field(..., min_length=1, description="One row for each licence, in the order of the list.")
    proposal: PROPOSAL = Field(..., description=(
        "for the licensing officer, a record to settle first when any row is records disagree; for the licensing officer, "
        "every licence has an action otherwise. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the licensing officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)

    @model_validator(mode="after")
    def _month_or_licence(self):
        if not (self.month or "").strip() and not (self.licence_id or "").strip():
            raise ValueError("send a month or a licence id. Nothing was saved.")
        if (self.month or "").strip() and (self.licence_id or "").strip():
            raise ValueError("send a month or a licence id, not both. Nothing was saved.")
        return self


def register(app, ctx: Ctx) -> None:
    from . import licensing_renewal_files
    licensing_renewal_files.register(app, ctx)  # the renewal files, their raw reads, the figures and the draft notices
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    lic_p = Path(..., description="The licence's id, for example LIC-5203.")

    def licence_or_404(licence_id: str) -> dict:
        x = d().get("lc_licences", {}).get(licence_id.strip().upper())
        if x is None:
            raise not_found("licence", licence_id, "The licensing system holds no licence with that id. Nothing else was "
                                                   "looked up and nothing was saved.")
        return x

    def month_or_422(month: str) -> tuple[int, int]:
        ym = read_month(month)
        if ym is None:
            raise HTTPException(422, f"{month} is not a month the system can read. Send it as December 2026 or 2026-12. "
                                     "Nothing was read and nothing was saved.")
        return ym

    def received_licence(x: dict) -> dict:
        return {**{k: v for k, v in x.items() if k != "renewal_drafts"},
                "drafts_on_file": {"renewal_rows": len(x.get("renewal_drafts", []))}}

    def row(x: dict) -> dict:
        bus = business_of(d(), x.get("business_id")) or {}
        owner = bus.get("owner_resident_id")
        exp = x["expires_on"]
        grace = add_working_days(exp, GRACE_WORKING_DAYS)
        renewed = x.get("renewal_received")
        lapsed = (not renewed) and grace < today()
        lapsed_from = (date.fromisoformat(grace) + timedelta(days=1)).isoformat() if lapsed else None
        in_grace = (not renewed) and exp < today() <= grace
        late = bool(renewed and x.get("renewal_received_on") and x["renewal_received_on"] > exp)
        owed = [owed_measure(o, today()) for o in money_owed_by(d(), x.get("business_id"), owner)]
        past_due = [o for o in owed if o["standing"] == "unpaid past due"]
        conditions = []
        for c in x.get("conditions", []):
            since = None
            if c.get("record_id"):
                f, rep = finding_of(d(), c["record_id"])
                since = rep["inspected_on"] if rep else None
            conditions.append({**c, "outstanding_since": since if c.get("standing") == "outstanding" else None,
                               "outstanding_since_written_out": long_date(since) if since and c.get("standing") == "outstanding" else None})
        outstanding = [c for c in conditions if c.get("standing") == "outstanding"]
        food_reports = reports_at(d(), x.get("premises_id"), "food")
        last_food = food_reports[0] if food_reports else None
        window = same_date_months_before(exp, 12)
        needs_inspection = None
        if x.get("kind") == FOOD:
            inside = [r for r in food_reports if window <= r["inspected_on"] <= exp]
            needs_inspection = not inside
        holder = x.get("holder_resident_id")
        match = holder == owner

        checks = [("RN-3", lapsed), ("RN-7", not match), ("RN-5", bool(past_due)), ("RN-4", bool(outstanding)),
                  ("RN-6", bool(needs_inspection)), ("RN-2", in_grace), ("no renewal received", not renewed),
                  ("renewal received, nothing outstanding", True)]
        rule_of = {r: a for a, r in ACTIONS}
        action_rule = next(r for r, hit in checks if hit)
        action = rule_of[action_rule]

        facts = []
        facts.append(f"Renewal received on {long_date(x['renewal_received_on'])}" + (f", after the expiry date: a late fee of "
                     f"USD {LATE_FEE_USD} applies" if late else "") + "." if renewed else "No renewal received.")
        if x.get("lapse_recorded_on"):
            facts.append(f"Lapse recorded on {long_date(x['lapse_recorded_on'])}.")
        skipped = holidays_between(exp, grace)
        not_counted = f" ({join(skipped)}, not counted)" if skipped else ""
        if lapsed:
            facts.append(f"The grace period of {GRACE_WORKING_DAYS} working days{not_counted} ended on {long_date(grace)}; the "
                         f"licence has lapsed from {long_date(lapsed_from)}.")
        elif in_grace:
            facts.append(f"In the grace period of {GRACE_WORKING_DAYS} working days{not_counted}, which ends on {long_date(grace)}"
                         + (", the day of the check: not lapsed." if grace == today() else "."))
        if not match:
            facts.append(f"The licence names the holder {holder} {name_of(d(), holder)}; the registry names the owner {owner} "
                         f"{name_of(d(), owner)} of {x['business_id']}.")
        for o in past_due:
            facts.append(o["sentence"])
        for c in conditions:
            if c.get("standing") == "outstanding":
                cond = c["condition"].rstrip(".")
                facts.append(f"Condition outstanding: {cond[0].lower() + cond[1:]}, since {c.get('record')}"
                             + (f" on {long_date(c['outstanding_since'])}" if c.get("outstanding_since") else ""))
            else:
                cond = c["condition"].rstrip(".")
                facts.append(f"Condition met: {cond[0].lower() + cond[1:]} ({c.get('record', '').rstrip('.')}).")
        if x.get("kind") == FOOD:
            if last_food:
                facts.append(f"Last food inspection {last_food['id']} on {long_date(last_food['inspected_on'])}; the 12 months "
                             f"before the expiry date start on {long_date(window)}, so an inspection "
                             f"{'is needed before expiry' if needs_inspection else 'is held inside them'}.")
            else:
                facts.append("No food inspection of the premises is held, so an inspection is needed before expiry.")
            if x.get("inspection_booked_on"):
                facts.append(f"Inspection booked for {long_date(x['inspection_booked_on'])}.")
        facts = [f if f.endswith(".") else f + "." for f in facts]
        return {**received_licence(x), "added_by_the_authority": {
            "business_name": bus.get("trading_name"), "holder_name": name_of(d(), holder),
            "registry_owner": {"id": owner, "name": name_of(d(), owner)} if owner else None,
            "holder_and_owner_match": match,
            "expires_written_out": long_date(exp),
            "last_day_to_renew": exp, "last_day_to_renew_written_out": long_date(exp),
            "grace_period_last_day": grace, "grace_period_last_day_written_out": long_date(grace),
            "in_the_grace_period": in_grace,
            "lapsed": lapsed, "lapsed_from": lapsed_from, "lapsed_from_written_out": long_date(lapsed_from) if lapsed_from else None,
            "late_fee_usd": LATE_FEE_USD if late or in_grace else 0,
            "conditions_measured": conditions,
            "money_owed": owed,
            "last_food_inspection": ({"id": last_food["id"], "inspected_on": last_food["inspected_on"],
                                      "inspected_written_out": long_date(last_food["inspected_on"]),
                                      "outcome": last_food["outcome"]} if last_food else None),
            "inspection_window_starts": window if x.get("kind") == FOOD else None,
            "inspection_needed_before_expiry": needs_inspection,
            "action_worked_out": action, "action_rule": action_rule,
            "what_the_records_show": " ".join(facts),
        }}

    def month_rows(year: int, month: int) -> tuple[list[dict], str, str]:
        first = date(year, month, 1).isoformat()
        last = date(year, month, calendar.monthrange(year, month)[1]).isoformat()
        out = []
        for x in d().get("lc_licences", {}).values():
            if x.get("status") != "issued":
                continue
            expiring = first <= x["expires_on"] <= last
            expired = x["expires_on"] < today() and not x.get("renewal_received") and not x.get("lapse_recorded_on")
            if expiring or expired:
                out.append(row(x))
        out.sort(key=lambda r: r["id"])
        return out, first, last

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/renewal-rules", "get_renewal_rules", "Get the renewal rules RN-1 to RN-7 and the actions",
         "Read the renewal rules RN-1 to RN-7, each with its id and its words, the grace period of 10 working days with the "
         "late fee of USD 50, and the actions in order, the first that applies: the licence has lapsed, for the licensing "
         "officer (RN-3); records disagree (RN-7); ask for the money owed (RN-5); ask for the outstanding conditions (RN-4); "
         "book an inspection (RN-6); send a late reminder, in the grace period (RN-2); send a renewal reminder (no renewal "
         "received); renewal in hand. A licence whose grace period ends on the day of the check has not lapsed. It judges no "
         "licence: the renewal reads do that.")
    def get_renewal_rules():
        items = list(d().get("lc_renewal_rules", {}).values())
        return listing(items, grace_period_working_days=GRACE_WORKING_DAYS, late_fee_usd=LATE_FEE_USD,
                       actions=[{"action": a, "rule": r} for a, r in ACTIONS],
                       sentence="The renewal rules are RN-1 to RN-7; the actions are tried in order, the first that applies.")

    @reg(app, "get", "/licences/{licence_id}", "get_licence", "Get one licence as issued",
         "Read one licence as issued: id, business, the holder named on the licence, the kind, the premises, the dates issued "
         "and of expiry, the status (issued or revoked) with the date and reason of a revocation, each condition with its "
         "standing (met or outstanding) and the record that says so, whether a renewal was received and when, whether an "
         "officer recorded a lapse and whether an inspection is booked. Nothing is worked out here: the renewal read of the "
         "licence does that. An id the system does not hold answers 404 with the id written out.")
    def get_licence(licence_id: str = lic_p):
        return received_licence(licence_or_404(licence_id))

    @reg(app, "get", "/licence-renewals", "list_licences_for_renewal", "List the licences due for renewal in a month",
         "Read the whole renewal list of one month in one call: every issued licence whose expiry date is from the first to "
         "the last day of the month, and every issued licence already expired on the authority date with no renewal received "
         "and no lapse recorded by an officer, whatever the month. A revoked licence is on no list. For each licence: the "
         "licence as issued, and under added_by_the_authority the business, the holder named on the licence and the "
         "registry's owner and whether they match, the expiry date (the last day to renew), the last day of the grace period "
         "(10 working days after the expiry date, the holidays of Meridia passed over), whether the licence is in the grace "
         "period, whether it has lapsed and from which day (a licence whose grace period ends on the day of the check has "
         "not lapsed), the late fee, each condition with its standing and since when, the money owed by the business or its "
         "owner with the days past its due date, the last food inspection and whether an inspection is needed before expiry "
         "(a food licence needs one on or after the same date 12 months before its expiry date), the action worked out (the "
         "first that applies) with its rule, and what the records show as sentences. Takes the month as December 2026 or "
         "2026-12; with no month it reads the month of the authority date, the day of the check, which is how the run on "
         "the first working day of each month asks for its own month. The listing names the month it read. Anything else "
         "answers 422. A month with no licence answers 200 with an empty list and a sentence. It renews nothing and records "
         "no lapse. Saved lists are not part of this read: drafts_on_file only counts them.")
    def list_licences_for_renewal(month: str | None = Query(None, description=(
            "The month, for example December 2026 or 2026-12. Leave empty for the month of the authority date."))):
        if (month or "").strip():
            year, mon = month_or_422(month)
        else:
            year, mon = st.settings.municipality_today.year, st.settings.municipality_today.month
        rows, first, last = month_rows(year, mon)
        key = f"{year:04d}-{mon:02d}"
        settle = [r["id"] for r in rows if r["added_by_the_authority"]["action_worked_out"] == "records disagree"]
        title = f"{FULL_MONTHS[mon - 1].capitalize()} {year}"
        return listing(rows, month=title, first_day=first, last_day=last, day_of_the_check=long_date(today()),
                       records_to_settle_first=settle,
                       drafts_on_file={"renewal_lists": len(d().get("lc_renewal_lists", {}).get(key, []))},
                       sentence=(f"{len(rows)} licence{'' if len(rows) == 1 else 's'} for {title}: those expiring from "
                                 f"{long_date(first)} to {long_date(last)}, and those expired and not renewed on "
                                 f"{long_date(today())} with no lapse recorded." if rows else
                                 f"No licence expires in {title}, and none is expired and not renewed."))

    @reg(app, "get", "/licence-renewals/{licence_id}", "get_licence_renewal", "Get the renewal of one licence",
         "Read the renewal of one licence, the same row the month's list gives: the licence as issued, and under "
         "added_by_the_authority the holder and the registry's owner and whether they match, the last day to renew, the last "
         "day of the grace period (10 working days, the holidays of Meridia passed over), whether it has lapsed and from "
         "which day, each condition, the money owed with the days past due, the last food inspection and whether an "
         "inspection is needed before expiry, the action worked out with its rule, and what the records show. It reads any "
         "licence, also one on no list. An id the system does not hold answers 404 with the id written out.")
    def get_licence_renewal(licence_id: str = lic_p):
        return row(licence_or_404(licence_id))

    @reg(app, "get", "/renewal-lists", "list_renewal_lists", "List the renewal lists saved for a month or a licence",
         "Read every renewal list saved for one month, or every row saved for one licence, oldest first, each with its version "
         "number, who wrote it and when, its rows (licence, holder and kind, expires, last day of grace, what the records "
         "show, proposed action), its proposal and its summary. Send a month (December 2026 or 2026-12) or a licence id. A "
         "saved list is a proposal for the licensing officer: nothing is renewed and no lapse recorded. With none saved the "
         "list is empty and a sentence says so.")
    def list_renewal_lists(month: str | None = Query(None, description="The month, for example December 2026 or 2026-12."),
                           licence_id: str | None = Query(None, description="One licence's id, for example LIC-5203.")):
        if licence_id:
            x = licence_or_404(licence_id)
            items = x.get("renewal_drafts", [])
            what = x["id"]
        elif month:
            year, mon = month_or_422(month)
            items = d().get("lc_renewal_lists", {}).get(f"{year:04d}-{mon:02d}", [])
            what = f"{FULL_MONTHS[mon - 1].capitalize()} {year}"
        else:
            return listing([], sentence="Send a month or a licence id to list the saved renewal lists.")
        return listing(items, sentence=(f"{len(items)} saved renewal list{'' if len(items) == 1 else 's'} for {what}." if items
                                        else f"No renewal list is saved for {what}."))

    @reg(app, "post", "/renewal-lists", "save_renewal_list", "Save the renewal list of a month or one licence's row (draft)",
         "Save a renewal list for the licensing officer: the month (December 2026 or 2026-12) for the whole list, or a licence "
         "id for one licence's row; one row for each licence with the holder and kind, the expiry date, the last day of "
         "grace, what the records show and the proposed action (exactly one of: the licence has lapsed, for the licensing "
         "officer; records disagree; ask for the money owed; ask for the outstanding conditions; book an inspection; send a "
         "late reminder, in the grace period; send a renewal reminder; renewal in hand); then the proposal (for the licensing "
         "officer, every licence has an action; for the licensing officer, a record to settle first) and an optional summary. "
         "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes "
         "nothing else: no licence is renewed, no lapse is recorded, no reminder is sent and no inspection booked. Refused "
         "with 422, and nothing saved, when an action or the proposal is not one of the words above, no row is sent, a "
         "row's licence is not one the system holds, or not exactly one of a month and a licence id is sent. A licence id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_renewal_list(body: RenewalList):
        x = licence_or_404(body.licence_id) if (body.licence_id or "").strip() else None
        not_held = [r.licence for r in body.rows if r.licence.strip().upper() not in d().get("lc_licences", {})]
        if not_held:
            raise HTTPException(422, "The renewal list was not saved: " + "; ".join(
                f"{i} is not a licence the system holds" for i in dict.fromkeys(not_held)) + ". Nothing was saved.")
        payload = {"rows": [r.model_dump() for r in body.rows], "proposal": body.proposal, "summary": body.summary}
        if x is not None:
            v = st.add_draft(x, "renewal_drafts", {"licence_id": x["id"], **payload}, body.drafted_by)
            return {"applied": True, "kind": "draft", "licence_id": x["id"], "draft": v,
                    "message": f"Renewal row version {v['version']} is saved for {x['id']} as a draft. The licence itself is unchanged."}
        year, mon = month_or_422(body.month or "")
        key = f"{year:04d}-{mon:02d}"
        holder = {"versions": d().setdefault("lc_renewal_lists", {}).setdefault(key, [])}
        v = st.add_draft(holder, "versions", {"month": f"{FULL_MONTHS[mon - 1].capitalize()} {year}", **payload}, body.drafted_by)
        return {"applied": True, "kind": "draft", "month": key, "draft": v,
                "message": (f"Renewal list version {v['version']} is saved for {FULL_MONTHS[mon - 1].capitalize()} {year} as a "
                            "draft. No licence was changed.")}

