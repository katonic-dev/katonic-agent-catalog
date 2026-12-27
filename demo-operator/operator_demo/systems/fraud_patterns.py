"""Fraud, part: the fraud patterns and the flagged accounts.

The part measures the seven written patterns on an account, lists the accounts the night's screening put up, keeps the
drafts of the referral list, and records the fraud desk's decision on an account. It measures, compares and counts.
It reads no note, says of no pattern what it means, and says of no person that they did anything.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..list_day import DAY_DESCRIPTION, day_asked, day_fields
from ..seed_common import clock, d_ago, days_between, long_date, long_time, minutes_between, usd
from ..seed_customer import account_whole, is_vulnerable
from ..seed_fraud_patterns import (FP1_KM, FP1_MINUTES, FP2_LINES, FP3_LINES, FP4_CALLS, FP5_CALLS, FP6_TIMES, FP7_DAYS,
                                   FP7_MINUTES, LIST_ID, PERIOD_DAYS, PREFIX, distance_km)
from ..store import now_iso

PATTERN_IDS = ("FP-1", "FP-2", "FP-3", "FP-4", "FP-5", "FP-6", "FP-7")
CANNOT = "cannot be told"

PROPOSED = Literal["refer", "no referral", "needs a person"]
MARK = Literal["met", "explained on the record", "patterns silent", "disagree", "worth a look", "not met", "recorded as vulnerable"]
VULNERABLE = "recorded as vulnerable"
DECISION = Literal["investigate", "keep under watch", "no further action"]

_FP_TOKEN = re.compile(r"\bFP[\s\-_]*(\d+)\b", re.IGNORECASE)


def _and(items: list[str]) -> str:
    items = [str(i) for i in items]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _n(count: int, one: str, many: str | None = None) -> str:
    """3 lines, 1 line, 0 lines."""
    return f"{count} {one if count == 1 else (many or one + 's')}"


def _was(count: int) -> str:
    return "was" if count == 1 else "were"


def _patterns_named(text: str) -> list[str]:
    """Every pattern id a text names, written as FP-n."""
    return [f"FP-{int(n)}" for n in _FP_TOKEN.findall(text or "")]


class FraudReferralRow(ForgivingModel):
    pattern_or_point: str = Field(..., min_length=1, description="The pattern the row is for, with its id and title as the system "
                                  "gave them, for example FP-1 One line in two places. For a point that a note or a record "
                                  "raises and no pattern covers, a few plain words, for example: SIM reported lost, calls go on. "
                                  "For an account on which nothing is met: no pattern met.")
    pattern_id: str = Field("", description="The id of the pattern the row is for, FP-1 to FP-7. Leave empty for a point no pattern "
                            "covers and for the row of an account on which nothing is met.")
    measured_against_the_threshold: str = Field("-", description="The system's measured value and the threshold in full, with the "
                                                "amounts, the distance and the minutes as the system gave them, for example: 64 km "
                                                "and 12 minutes against 50 km or more and 20 minutes or fewer. A hyphen when the "
                                                "row is a point with no measure.")
    what_the_record_shows: str = Field(..., min_length=1, description="What the records show, in one line: the registrations, the "
                                       "lines, the amounts, or the note with its author's role and its date, each with the id of "
                                       "the record that gives it. It states what was measured and seen. It says of no person "
                                       "that they did anything. Where little was found, say so in plain words.")
    mark: MARK = Field(..., description="met: the system gives the pattern as met. explained on the record: the pattern is met and "
                       "a note or a record of the account gives a reason for the measure. patterns silent: a note or a record "
                       "raises a point that none of the seven patterns covers. disagree: two records say different things. worth "
                       "a look: another point for the fraud desk. not met: the row of an account on which no pattern is met. "
                       "recorded as vulnerable: the row that gives the customer record's marker, for an account whose "
                       "customer the record says is recorded as vulnerable, and for no other account.")


class FraudReferralEntry(ForgivingModel):
    account_id: str = Field(..., min_length=1, description="The account the entry is for, as the list gave it, for example ACC-1190.")
    proposed: PROPOSED = Field(..., description="The proposed step for this account. refer: a pattern is met and nothing on the "
                               "record bears on it. no referral: nothing is met and no point is raised. needs a person: a note or "
                               "a record bears on the measure, two records disagree, the patterns are silent on what was seen, or a pattern is "
                               "met on an account whose customer is recorded as vulnerable. "
                               "It is a proposal to the fraud desk and decides nothing.")
    rows: list[FraudReferralRow] = Field(default_factory=list, description="The rows of this account: one for each pattern that is "
                                         "met, one for each point a note or a record raises, and one row marked not met for an "
                                         "account on which nothing is met. An entry that proposes refer holds at least one row.")


class FraudReferral(ForgivingModel):
    entries: list[FraudReferralEntry] = Field(..., min_length=1, description="The whole night's list in one call: one entry for each "
                                              "account on the list. When one account was asked for alone, the one entry for it, "
                                              "with account_id set.")
    account_id: str = Field("", description="Leave empty for the night's referral list. When one account of the list was asked "
                            "for alone, its id, for example ACC-1104: the one entry is then kept apart from the night's referral "
                            "list, with versions of its own for that account.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class FraudDecision(ForgivingModel):
    decision: DECISION = Field(..., description="The fraud desk's decision on the account. investigate: the desk takes the account "
                               "up. keep under watch: the desk looks again at the next screening. no further action: the desk "
                               "closes the point.")
    decided_by: Name = Field(..., min_length=1, description="The name of the member of the fraud desk who decided. Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")
    ask_to_suspend_lines: list[str] = Field(default_factory=list, description="The ids of lines of this account the fraud desk asks "
                                            "to have suspended. Leave empty when none. The record asks. It suspends no line.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    def rs(name: str) -> dict:
        return d().get(f"{PREFIX}{name}", {})

    acc_p = Path(..., description="The account's id, for example ACC-1190.")

    # ------------------------------------------------------------ the period and the list
    def period() -> dict:
        first, last = d_ago(today(), PERIOD_DAYS - 1), today().isoformat()
        return {"first_day": first, "last_day": last, "days": PERIOD_DAYS, "first_day_written_out": long_date(first),
                "last_day_written_out": long_date(last),
                "sentence": f"The period is the {PERIOD_DAYS} days up to and including the operator date: {long_date(first)} to "
                            f"{long_date(last)}."}

    def in_period(iso: str) -> bool:
        p = period()
        return p["first_day"] <= iso[:10] <= p["last_day"]

    def span() -> str:
        return "the period"

    def night_list() -> dict:
        return rs("flagged").get(LIST_ID, {"id": LIST_ID, "screened_on": today().isoformat(), "account_ids": []})

    def list_words() -> str:
        return f"the list of the night's screening of {long_date(night_list()['screened_on'])}"

    def drafts() -> list:
        return rs("referrals").get("drafts", [])

    def account_drafts(account_id: str) -> list:
        return rs("account_referrals").get(account_id, {}).get("drafts", [])

    def decision_on(account_id: str) -> dict | None:
        return next((x for x in rs("decisions").values() if x["account_id"] == account_id), None)

    # ------------------------------------------------------------ the measures
    def result(pid: str, value, words: str, met, sentence: str, records: dict) -> dict:
        p = rs("patterns").get(pid, {})
        return {"pattern_id": pid, "title": p.get("title", ""), "measured_value": value, "measured": words,
                "threshold": p.get("threshold_in_words", ""), "met": met,
                "standing": CANNOT if met is None else ("met" if met else "not met"),
                "records_behind": records, "sentence": sentence}

    def registration_view(r: dict) -> dict:
        site = d().get("inv_sites", {}).get(r["site_id"], {})
        return {**r, "site_name": site.get("name", CANNOT), "town": site.get("region", CANNOT)}

    def at_site(r: dict) -> str:
        v = registration_view(r)
        return f"{v['site_name']} ({r['site_id']}, {v['town']})"

    def fp1(lines: list[dict]) -> dict:
        ids = [ln["id"] for ln in lines]
        regs = sorted((r for r in rs("registrations").values() if r["line_id"] in ids and in_period(r["time"])),
                      key=lambda r: (r["time"], r["id"]))
        best = None
        for i, a in enumerate(regs):
            for b in regs[i + 1:]:
                if a["line_id"] != b["line_id"]:
                    continue
                km, basis = distance_km(d(), a["site_id"], b["site_id"])
                if km is None or km < FP1_KM:
                    continue
                minutes = abs(minutes_between(a["time"], b["time"]))
                if best is None or minutes < best["minutes"]:
                    best = {"line_id": a["line_id"], "first": a, "second": b, "km": km, "km_is": basis, "minutes": minutes}
        shown = [registration_view(r) for r in regs]
        who = _and(ids) if ids else "the account"
        if best is None:
            if not regs:
                sentence = f"No registration of {who} on the network is held in {span()}: no pair."
            else:
                sentence = f"No two registrations of one line in {span()} are at sites {FP1_KM} km or more apart: no pair."
            return result("FP-1", None, "no pair", False, sentence, {"registrations_in_the_period": shown, "pair": None})
        met = best["minutes"] <= FP1_MINUTES
        sentence = (f"{best['line_id']} registered at {at_site(best['first'])} on {long_time(best['first']['time'])} and at "
                    f"{at_site(best['second'])} on {long_time(best['second']['time'])}: {best['km']} km apart, with "
                    f"{_n(best['minutes'], 'minute')} between the two registrations. ")
        if met:
            sentence += (f"{best['km']} km is {FP1_KM} km or more and {_n(best['minutes'], 'minute')} is {FP1_MINUTES} minutes or "
                         "fewer, so the pattern is met.")
        else:
            sentence += (f"The pattern asks for {FP1_MINUTES} minutes or fewer between the two, and {_n(best['minutes'], 'minute')} "
                         f"is more than {FP1_MINUTES}, so the pattern is not met.")
        pair = {"line_id": best["line_id"], "first_registration": best["first"]["id"], "second_registration": best["second"]["id"],
                "km": best["km"], "km_is": best["km_is"], "minutes_between": best["minutes"]}
        return result("FP-1", {"km": best["km"], "minutes": best["minutes"]},
                      f"{best['km']} km and {_n(best['minutes'], 'minute')}", met, sentence,
                      {"registrations_in_the_period": shown, "pair": pair})

    def opening_view(o: dict) -> dict:
        return {"id": o["id"], "line_id": o["line_id"], "opened_on": o["opened_on"]}

    def counted_by(lines: list[dict], field: str, pid: str, limit: int, what: str) -> dict:
        """FP-2 and FP-3: the lines opened in the period on one identity document number, or at one service address."""
        ids = [ln["id"] for ln in lines]
        own = [o for o in rs("openings").values() if o["line_id"] in ids]
        values = []
        for o in own:
            if o.get(field) and o[field] not in values:
                values.append(o[field])
        without = [o for o in own if not o.get(field)]
        best = None
        for value in values:
            every = sorted((o for o in rs("openings").values() if o.get(field) == value), key=lambda o: (o["opened_on"], o["id"]))
            inside = [o for o in every if in_period(o["opened_on"])]
            if best is None or len(inside) > len(best["inside"]):
                best = {"value": value, "inside": inside, "outside": [o for o in every if not in_period(o["opened_on"])]}
        if best is None:
            sentence = (f"No line-opening record of the account gives {what}, so no line is counted: 0 lines.")
            return result(pid, 0, "0 lines", False, sentence, {field: None, "lines_counted": [], "lines_outside_the_period": [],
                                                                "line_opening_records_that_give_none": [opening_view(o) for o in without]})
        n = len(best["inside"])
        names = _and([o["line_id"] for o in best["inside"]])
        opened = "on the identity document number" if pid == "FP-2" else "at the service address"
        sentence = f"{_n(n, 'line')} {_was(n)} opened {opened} {best['value']} in {span()}"
        sentence += f": {names}." if n else "."
        for o in best["outside"]:
            before = "before" if o["opened_on"] < period()["first_day"] else "after"
            sentence += f" {o['line_id']} was opened on {long_date(o['opened_on'])}, {before} the period, and is not counted."
        if pid == "FP-3" and without:
            lost = [o["line_id"] for o in without]
            sentence += (f" The line-opening {'record' if len(lost) == 1 else 'records'} of {_and(lost)} "
                         f"{'gives' if len(lost) == 1 else 'give'} no service address, and {'is' if len(lost) == 1 else 'are'} counted at none.")
        if n == limit:
            sentence += f" {limit} is the threshold, and exactly {limit} meets the pattern."
        elif n > limit:
            sentence += f" {n} is {limit} or more, so the pattern is met."
        elif n:
            sentence += f" {n} is below the threshold of {limit}, so the pattern is not met."
        return result(pid, n, _n(n, "line"), n >= limit, sentence,
                      {field: best["value"], "lines_counted": [opening_view(o) for o in best["inside"]],
                       "lines_outside_the_period": [opening_view(o) for o in best["outside"]],
                       "line_opening_records_that_give_none": [opening_view(o) for o in without]})

    def fp4(acc: dict, lines: list[dict]) -> dict:
        ids = [ln["id"] for ln in lines]
        hours = sorted((h for h in rs("short_calls").values() if h["line_id"] in ids and in_period(h["hour_start"])),
                       key=lambda h: (-h["calls_of_6_seconds_or_shorter"], h["id"]))
        block = acc.get("number_block")

        def view(h: dict) -> dict:
            if not block:
                compared = "the account record holds no block of numbers"
            elif (h["range_first"], h["range_last"]) == (block["first"], block["last"]):
                compared = "the same as the account's own block of numbers"
            else:
                compared = "not the account's own block of numbers"
            return {**h, "range_compared_with_the_account": compared}

        if not hours:
            sentence = f"No hour in {span()} holds calls of 6 seconds or shorter from a line of the account: 0 calls."
            return result("FP-4", 0, "0 calls", False, sentence, {"highest_hour": None})
        top = hours[0]
        n = top["calls_of_6_seconds_or_shorter"]
        sentence = (f"{_n(n, 'call')} of 6 seconds or shorter went out from {top['line_id']} between {clock(top['hour_start'])} and "
                    f"{clock(top['hour_end'])} on {long_date(top['hour_start'])} to numbers in the range {top['range_first']} to "
                    f"{top['range_last']}. ")
        if n == FP4_CALLS:
            sentence += f"{FP4_CALLS} is the threshold, and exactly {FP4_CALLS} meets the pattern."
        elif n > FP4_CALLS:
            sentence += f"{n} is {FP4_CALLS} or more, so the pattern is met."
        else:
            sentence += f"{n} is below the threshold of {FP4_CALLS}, so the pattern is not met."
        if block and (top["range_first"], top["range_last"]) == (block["first"], block["last"]):
            sentence += (f" The range is the same as the account's own block of numbers, which the account record of {acc['id']} "
                         f"gives as {block['first']} to {block['last']} for {block['purpose']}.")
        return result("FP-4", n, _n(n, "call"), n >= FP4_CALLS, sentence,
                      {"highest_hour": view(top)})

    def fp5(lines: list[dict]) -> dict:
        by_id = {ln["id"]: ln for ln in lines}

        def not_made(p: dict) -> int:
            return p["calls_presenting_the_number"] - p["of_which_the_line_made_at_those_times"]

        days = sorted((p for p in rs("presented_calls").values() if p["line_id"] in by_id and in_period(p["day"])),
                      key=lambda p: (-not_made(p), p["id"]))

        def view(p: dict) -> dict:
            return {**p, "calls_the_line_did_not_make": not_made(p)}

        if not days:
            sentence = f"No call arrived in {span()} from another operator presenting a number of the account: 0 calls."
            return result("FP-5", 0, "0 calls", False, sentence, {"highest_day": None})
        top = days[0]
        n, made = not_made(top), top["of_which_the_line_made_at_those_times"]
        sentence = (f"{_n(top['calls_presenting_the_number'], 'call')} arrived from another operator ({top['arrived_from']}) on "
                    f"{long_date(top['day'])} presenting {by_id[top['line_id']]['number']}, the number of {top['line_id']}. ")
        if made == 0:
            sentence += "The line's own records show no outgoing call at those times. "
        else:
            sentence += (f"The line's own records show an outgoing call at the time of {made} of them, which leaves "
                         f"{_n(n, 'call')} the line's records do not show. ")
        if n == FP5_CALLS:
            sentence += f"{FP5_CALLS} is the threshold, and exactly {FP5_CALLS} meets the pattern."
        elif n > FP5_CALLS:
            sentence += f"{n} is {FP5_CALLS} or more, so the pattern is met."
        else:
            sentence += f"{n} is below the threshold of {FP5_CALLS}, so the pattern is not met."
        return result("FP-5", n, _n(n, "call"), n >= FP5_CALLS, sentence,
                      {"highest_day": view(top)})

    def fp6(acc: dict) -> dict:
        own = [c for c in rs("charges").values() if c["account_id"] == acc["id"]]

        def view(c: dict) -> dict:
            return {k: c[k] for k in ("id", "period_first_day", "period_last_day", "usage_charges")}

        def days_of(c: dict) -> str:
            return f"{long_date(c['period_first_day'])} to {long_date(c['period_last_day'])}"

        now = next((c for c in own if c["kind"] != "bill"), None)
        bills = sorted((c for c in own if c["kind"] == "bill"), key=lambda c: c["period_last_day"], reverse=True)[:3]
        records = {"current_bill_period_so_far": view(now) if now else None, "last_three_bills": [view(b) for b in bills],
                   "average_of_the_last_three_bills": None}
        so_far = (f"The usage charges of the current bill period so far ({days_of(now)}) are "
                  f"{usd(now['usage_charges'])}. ") if now else "The fraud system holds no usage charges of the current bill period. "
        if len(bills) < 3 or now is None:
            if not bills:
                why = f"{acc['id']} has no earlier bill"
            else:
                why = f"{acc['id']} has {_n(len(bills), 'earlier bill')}, fewer than three"
            if now is None:
                why = f"{acc['id']} has no usage charges of the current bill period on record"
            sentence = (f"{so_far}{why}, so the average of the last three bills cannot be told and neither can the pattern. It is "
                        "not counted as zero.")
            words = f"{CANNOT}: no earlier bills" if not bills and now is not None else CANNOT
            return result("FP-6", None, words, None, sentence, records)
        cents_now = int(round(now["usage_charges"] * 100))
        cents_bills = sum(int(round(b["usage_charges"] * 100)) for b in bills)
        average = float((Decimal(cents_bills) / Decimal(300)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        records["average_of_the_last_three_bills"] = average
        if cents_bills == 0:
            sentence = (f"{so_far}The last three bills hold no usage charges, so a number of times cannot be told and neither can "
                        "the pattern.")
            return result("FP-6", None, CANNOT, None, sentence, records)
        times = (Decimal(cents_now * 3) / Decimal(cents_bills)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        met = cents_now * 3 >= FP6_TIMES * cents_bills
        just_under = not met and times >= FP6_TIMES  # a figure a little below the threshold that rounds up to it
        shown = f"just under {times}" if just_under else f"{times}"
        sentence = (f"{so_far}The average usage charges of the last three bills are {usd(average)} "
                    f"({_and([usd(b['usage_charges']) for b in bills])}). That is {shown} times. ")
        if met:
            sentence += f"{times} is {FP6_TIMES}.0 or more, so the pattern is met."
        elif just_under:
            sentence += f"It does not reach {FP6_TIMES}.0, so the pattern is not met."
        else:
            sentence += f"{times} is below the threshold of {FP6_TIMES}.0, so the pattern is not met."
        return result("FP-6", float(times), f"{shown} times ({usd(now['usage_charges'])} against {usd(average)})", met, sentence, records)

    def fp7(acc: dict, lines: list[dict]) -> dict:
        by_id = {ln["id"]: ln for ln in lines}
        days = [h for h in rs("high_cost").values() if h["line_id"] in by_id and in_period(h["day"])]

        def age(h: dict) -> int:
            return days_between(by_id[h["line_id"]]["opened"], h["day"])

        def view(h: dict) -> dict:
            return {**h, "line_opened_on": by_id[h["line_id"]]["opened"], "days_from_the_opening_to_the_day": age(h)}

        counted = sorted((h for h in days if 0 <= age(h) <= FP7_DAYS), key=lambda h: (-h["minutes"], h["id"]))
        older = [h for h in days if not 0 <= age(h) <= FP7_DAYS]
        new_lines = [ln["id"] for ln in lines if 0 <= days_between(ln["opened"], today().isoformat()) <= FP7_DAYS]
        records = {"lines_opened_30_days_or_fewer_before_the_operator_date": new_lines,
                   "highest_day": view(counted[0]) if counted else None}
        if not counted:
            if older:
                sentence = (f"{_and(sorted({h['line_id'] for h in older}))} made calls to high-cost destination ranges in {span()}, "
                            f"on a line opened more than {FP7_DAYS} days before the day of the calls. The pattern counts no minute "
                            "of them: 0 minutes.")
            elif new_lines:
                sentence = (f"No call to a high-cost destination range is held in {span()} for {_and(new_lines)}, opened "
                            f"{FP7_DAYS} days or fewer before the operator date: 0 minutes.")
            else:
                sentence = f"No call to a high-cost destination range is held in {span()} for a line of the account: 0 minutes."
            return result("FP-7", 0, "0 minutes", False, sentence, records)
        top = counted[0]
        n = top["minutes"]
        sentence = (f"{top['line_id']} made {_n(n, 'minute')} of calls to high-cost destination ranges on {long_date(top['day'])}. "
                    f"The line was opened on {long_date(by_id[top['line_id']]['opened'])}, {_n(age(top), 'day')} before that day, "
                    f"which is {FP7_DAYS} days or fewer. ")
        if n == FP7_MINUTES:
            sentence += f"{FP7_MINUTES} is the threshold, and exactly {FP7_MINUTES} minutes meets the pattern."
        elif n > FP7_MINUTES:
            sentence += f"{n} is {FP7_MINUTES} or more, so the pattern is met."
        else:
            sentence += f"{n} is below the threshold of {FP7_MINUTES}, so the pattern is not met."
        return result("FP-7", n, _n(n, "minute"), n >= FP7_MINUTES, sentence, records)

    def measure(whole: dict, short: bool = False) -> dict:
        lines = whole["lines"]
        patterns = [fp1(lines),
                    counted_by(lines, "identity_document_number", "FP-2", FP2_LINES, "an identity document number"),
                    counted_by(lines, "service_address", "FP-3", FP3_LINES, "a service address"),
                    fp4(whole, lines), fp5(lines), fp6(whole), fp7(whole, lines)]
        met = [p["pattern_id"] for p in patterns if p["met"]]
        untold = [p["pattern_id"] for p in patterns if p["met"] is None]
        if met:
            sentence = (f"{_n(len(met), 'pattern')} of the {len(patterns)} {'is' if len(met) == 1 else 'are'} met on "
                        f"{whole['id']}: {_and(met)}.")
        else:
            sentence = f"No pattern is met on {whole['id']}."
        if untold:
            sentence += f" {_and(untold)} cannot be told."
        if short:
            keep = ("pattern_id", "measured", "threshold", "standing", "sentence")

            def behind(p: dict) -> dict:
                if not p["met"]:
                    return {}
                records = p["records_behind"]
                if p["pattern_id"] == "FP-1":  # the pair, and the two registrations of it
                    ids = (records["pair"]["first_registration"], records["pair"]["second_registration"])
                    records = {"pair": records["pair"],
                               "registrations": [r for r in records["registrations_in_the_period"] if r["id"] in ids]}
                return {"records_behind": records}

            patterns = [{**{k: p[k] for k in keep}, **behind(p)} for p in patterns]
            out = {"patterns": patterns, "patterns_met": met, "sentence": sentence}
            if untold:
                out["patterns_that_cannot_be_told"] = untold
            return out
        return {"measured_on": today().isoformat(), "patterns": patterns, "patterns_met": met,
                "patterns_that_cannot_be_told": untold, "sentence": sentence}

    # ------------------------------------------------------------ what else the system counts and compares
    def calls_by_day(lines: list[dict], short: bool = False) -> list[dict]:
        out = []
        for ln in lines:
            rec = next((u for u in rs("usage").values() if u["line_id"] == ln["id"]), None)
            if rec is None:
                out.append({"line_id": ln["id"], "outgoing_calls_in_the_period": CANNOT,
                            "sentence": f"The fraud system holds no count of the calls of {ln['id']} in {span()}: it cannot be told."})
                continue
            days = [day for day in rec["days"] if in_period(day["day"])]
            total = sum(day["outgoing_calls"] for day in days)
            out.append({"line_id": ln["id"], **({} if short else {"record_id": rec["id"], "days": days,
                                                                  "outgoing_calls_in_the_period": total}),
                        "sentence": f"{ln['id']} made {_n(total, 'outgoing call')} in {span()}: "
                                    + ", ".join(f"{day['outgoing_calls']} on {long_date(day['day'])}" for day in days) + "."})
        return out

    def addresses(whole: dict, short: bool = False) -> dict:
        ids = [ln["id"] for ln in whole["lines"]]
        own = sorted((o for o in rs("openings").values() if o["line_id"] in ids), key=lambda o: o["id"])
        groups: list[dict] = []
        for o in own:
            if not o.get("service_address"):
                continue
            group = next((g for g in groups if g["address"] == o["service_address"]), None)
            if group is None:
                group = {"address": o["service_address"], "given_by": [], "lines": []}
                groups.append(group)
            group["given_by"].append(o["id"])
            group["lines"].append(o["line_id"])
        without = [o["id"] for o in own if not o.get("service_address")]
        held = whole["service_address"]
        account_part = {"address": held, "given_by": whole["id"]}
        if not groups:
            same = None
            sentence = (f"The account {whole['id']} gives the service address {held}. No line-opening record of the account gives a "
                        "service address, so there is nothing to compare.")
        else:
            same = all(g["address"].strip() == held.strip() for g in groups)
            if same:
                one = len(groups[0]['given_by']) == 1
                sentence = (f"The line-opening {'record' if one else 'records'} "
                            f"{_and(groups[0]['given_by'])} {'gives' if one else 'give'} the service address the account {whole['id']} holds.")
            else:
                sentence = f"The account {whole['id']} gives the service address {held}."
                for g in groups:
                    if g["address"].strip() != held.strip():
                        many = len(g["given_by"]) > 1
                        sentence += (f" The line-opening {'records' if many else 'record'} {_and(g['given_by'])} "
                                     f"({'lines' if many else 'line'} {_and(g['lines'])}) {'give' if many else 'gives'} {g['address']}.")
                sentence += " The two are not the same, character for character."
        if without and groups:
            sentence += (f" The line-opening {'record' if len(without) == 1 else 'records'} {_and(without)} "
                         f"{'gives' if len(without) == 1 else 'give'} no service address.")
        if short:
            return {"same": same, "sentence": sentence}
        return {"account_service_address": account_part, "line_opening_addresses": groups,
                "line_opening_records_with_no_service_address": without, "same": same, "sentence": sentence}

    # ------------------------------------------------------------ one account, whole
    def account_read(account_id: str, short: bool = False) -> dict:
        """One account in the fields the fraud desk's work uses. The short form is the one the night's list gives."""
        aid = account_id.strip().upper()
        whole = account_whole(d(), aid) if "cu_accounts" in d() else None
        if whole is None:
            raise not_found("account", aid, "The customer system holds no account with that id. Nothing was measured and "
                            "nothing was saved.")
        nl = night_list()
        account = {k: whole[k] for k in ("id", "kind", "opened", "service_address")}
        if whole.get("number_block"):
            account["number_block"] = whole["number_block"]
        out = {
            "account_id": aid,
            "account": account,
            "customer": {**{k: whole["customer"][k] for k in ("id", "name", "kind")},
                         "vulnerable": ({k: whole["customer"]["vulnerable"][k] for k in ("recorded_as_vulnerable", "sentence")}
                                        if short else whole["customer"]["vulnerable"])},
            "lines": [{k: ln[k] for k in ("id", "number", "kind", "opened", "status")} for ln in whole["lines"]],
            "notes_on_the_account": whole["notes"],
            "measurement_worked_out": measure(whole, short),
            "also_worked_out": {"outgoing_calls_by_day": calls_by_day(whole["lines"], short), "addresses_compared": addresses(whole, short)},
            "decision_of_the_fraud_desk": decision_on(aid),
        }
        if not short:
            out["on_the_nights_list"] = aid in nl["account_ids"]
            out["period"] = period()
            out["drafts_on_file"] = {"fraud_referral_lists": len(drafts())}
        return out

    ACCOUNT_FIELDS = (
        "For the account it gives, in the fields this work uses: the account (its id, whether consumer or business, the date "
        "it was opened, the service address, and the block of numbers a business has for its own use where there is one); the "
        "customer (id, name, person or business, and the customer's marker: whether the customer record says the customer "
        "is recorded as vulnerable, with a sentence that gives the day it was recorded and the role that recorded it, and no "
        "reason); each line (id, number, kind, the date it was opened, its status); the notes on "
        "the account, each with its author's role, its date and its text; and the measurement. The measurement holds the seven "
        "patterns in order, FP-1 to FP-7, each with the measured value in words (measured), the threshold in words (threshold), the standing (met, not "
        "met, or cannot be told) and a sentence that gives the figures, names the records by id and says which way the limit "
        "falls. Beside the measurement the system gives two things it counted and compared: the outgoing calls of each line on "
        "each day of the period, as a sentence, and the service address the account holds set beside the address "
        "the line-opening records give, with whether the two are the same character for character and, in the sentence, the id "
        "of each record. "
        "It also gives the fraud desk's decision on the account when one is recorded. A saved draft is not part of this read. "
        "This is a short form. It leaves out the customer's date of birth and identity document, the account's billing address, "
        "contact number, authorised people and changes, and each line's plan and SIM: the customer system holds the whole "
        "account, customer and lines. ")

    SHORT = ("On the list, the records behind a value (the registrations, the line-opening records, the hour, the day, the "
             "bills, each by id with its few facts) are given only for a pattern that is met: for a pattern that is not met the "
             "sentence carries the figures. The customer's marker is given as whether and its sentence. The read of one account by "
             "its id gives the records behind every pattern, and the marker with its day and role as fields. ")

    LIMITS = ("A value exactly on a threshold meets its pattern: exactly 50 km, exactly 20 minutes, exactly 4 lines, exactly 5 "
              "lines, exactly 200 calls, exactly 10 calls, exactly 5.0 times and exactly 60 minutes all meet. A count in the period "
              "takes the 7 days up to and including the operator date. FP-6 cannot be told, and is never given as zero, when the "
              "account has fewer than three earlier bills. ")

    NOT_DONE = ("The system measures, compares and counts. It does not read a note, it does not say what a pattern or a note "
                "means, and it says of no person that they did anything. It reads only: it saves nothing and changes nothing.")

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/patterns", "get_fraud_patterns", "Get the written fraud patterns",
         "Read the seven written fraud patterns of the operator, FP-1 to FP-7, in order. Each comes with its id, its title, the "
         "test as one sentence with its figure, the threshold in words, a sentence on which way a value exactly on the limit "
         "falls (it always meets the pattern), and what the system measures for it. The answer also gives the period the counts "
         "are taken in, with its first and its last day. The patterns are the whole list: where a pattern does not speak of "
         "something, the operator has no written pattern for it. The operation does not measure an account and does not say "
         "what a pattern means. It reads only.")
    def get_fraud_patterns():
        items = [rs("patterns")[pid] for pid in PATTERN_IDS if pid in rs("patterns")]
        return listing(items, period=period(),
                       sentence=f"The operator has {_n(len(items), 'written fraud pattern')}: {_and([p['id'] for p in items])}. "
                                "A value exactly on a threshold meets its pattern.")

    @reg(app, "get", "/flagged-accounts", "list_flagged_accounts", "List the accounts the night's screening put up",
         "Read the whole list of accounts the night's screening put up for the fraud desk, in one call, each account whole and "
         "already measured, so that nothing has to be measured again. The answer gives the id of the list, the date of the "
         "screening, the period, the count, and one item for each account. " + ACCOUNT_FIELDS + SHORT + LIMITS +
         "An account is on the list because the screening put it up, which is not the same as a pattern being met: an account "
         "on the list may meet none. "
         "With day, the night of the screening: the system holds the list of one night, screened on the operator date; for "
         "another night the list is empty and the sentence says that the system holds no list for it. With account_id, the "
         "read holds that one account as the list gives it, or, for an account the screening did not put up, no item and a "
         "sentence that says it is not on the list (it is not measured here). An account the operator does not hold answers 404 "
         "with the id written out. " + NOT_DONE)
    def list_flagged_accounts(
            day: str = Query("", description="The night of the screening. " + DAY_DESCRIPTION),
            account_id: str = Query("", description="One account's id, for example ACC-1104, to read that account alone as the "
                                                    "list gives it. Leave empty for the whole list.")):
        nl = night_list()
        asked_day = day_asked(day, today())
        aid = " ".join(account_id.split()).upper()
        extra = {"asked_for": aid} if aid else {}
        if aid and ("cu_accounts" not in d() or account_whole(d(), aid) is None):
            raise HTTPException(404, f"The fraud system holds no account with the id {aid}. Nothing else was read and nothing was saved.")
        fields = day_fields(asked_day, today())
        fields["list_held_for_the_day"] = asked_day == nl["screened_on"]
        on_file = {"fraud_referral_lists": len(drafts())}
        if aid:
            on_file["referrals_of_the_account"] = len(account_drafts(aid))
        head = {"list_id": nl["id"], "screened_on": nl["screened_on"], "screened_on_written_out": long_date(nl["screened_on"]),
                "period": period(), "drafts_on_file": on_file, **fields, **extra}
        if not fields["list_held_for_the_day"]:
            return listing([], accounts_with_a_pattern_met=[], **head,
                           sentence=f"The fraud system holds {list_words()} and no list for {long_date(asked_day)}.")
        ids = [x for x in nl["account_ids"] if x in d().get("cu_accounts", {}) and (not aid or x == aid)]
        items = [account_read(x, short=True) for x in ids]
        met = [i["account_id"] for i in items if i["measurement_worked_out"]["patterns_met"]]
        if aid and not items:
            sentence = f"{aid} is not on {list_words()}."
        elif aid:
            sentence = f"{aid} is on {list_words()}. " + (
                f"A pattern is met on it: {_and(items[0]['measurement_worked_out']['patterns_met'])}." if met
                else "No pattern is met on it.")
        elif not items:
            sentence = f"No account is on {list_words()}."
        else:
            sentence = f"{_n(len(items), 'account')} {'is' if len(items) == 1 else 'are'} on {list_words()}. "
            sentence += (f"A pattern is met on {len(met)} of them: {_and(met)}." if met else "No pattern is met on any of them.")
        return listing(items, accounts_with_a_pattern_met=met, **head, sentence=sentence)

    @reg(app, "get", "/accounts/{account_id}/patterns", "run_fraud_patterns", "Measure the seven fraud patterns on one account",
         "Measure all seven fraud patterns on one account that is asked for by its id, and read the account whole, in one call. "
         "It works for any account the operator holds, on the night's list or not, and says which. " + ACCOUNT_FIELDS +
         "This read is fuller than the list: for every pattern it adds the title, the measured value as a figure, whether it is "
         "met (true, false, or empty when it cannot be told) and the records behind the value by id with their few facts, and "
         "it adds the outgoing calls day by day with their total as a figure, the two addresses as records, whether the account is on the night's list, "
         "the period with its first and last day, and the count of saved referral lists. " + LIMITS +
         "An id the operator does not hold answers 404 with the id written out, and nothing is measured. " + NOT_DONE)
    def run_fraud_patterns(account_id: str = acc_p):
        return account_read(account_id)

    # ------------------------------------------------------------ the plain reads: the list as recorded, and the measures alone
    def documents_of(account_id: str) -> list:
        return sorted((x for x in rs("documents").values() if x["account_id"] == account_id), key=lambda x: (x["received_on"], x["id"]))

    def as_recorded(account_id: str) -> dict:
        """One account of the list as the records hold it: no measure, no marker, no decision and no sentence."""
        whole = account_whole(d(), account_id)
        account = {k: whole[k] for k in ("id", "kind", "opened", "service_address")}
        if whole.get("number_block"):
            account["number_block"] = whole["number_block"]
        return {"account_id": account_id, "account": account,
                "customer": {k: whole["customer"][k] for k in ("id", "name", "kind")},
                "lines": [{k: ln[k] for k in ("id", "number", "kind", "opened", "status")} for ln in whole["lines"]],
                "notes": [{"note_id": f"{account_id} note {n}", **note} for n, note in enumerate(whole["notes"], start=1)],
                "documents": [{"document_id": x["id"], **{k: x[k] for k in ("kind", "from", "received_on", "received_through", "text")}}
                              for x in documents_of(account_id)]}

    @reg(app, "get", "/flagged-accounts/as-recorded", "list_flagged_accounts_as_recorded",
         "List the accounts the night's screening put up, as recorded",
         "Read the accounts the night's screening put up as the records hold them, in the list's order, with nothing measured "
         "and nothing worked out. For each account: the account (its id, whether consumer or business, the date it was "
         "opened, the service address, and the block of numbers a business has for its own use where there is one); the "
         "customer's id, name and kind; each line with its id, number, kind, the date it was opened and its status; the notes "
         "on the account, each with an id of the account and its place (for example ACC-1104 note 1), its author's role, its "
         "date and its text; and the letters and statements on file for the account, each with its own id, its kind, who it "
         "is from, the day it was received, how it came in and its whole text. It gives no pattern, no measure, no count, no "
         "comparison, no customer's marker and no decision: the measures are read with the measures of one account. With day, "
         "the night of the screening, and with account_id, one account of the list, as the list of the night's screening "
         "takes them: for another night the list is empty and the sentence says the system holds no list for it; for an "
         "account the screening did not put up, no item and a sentence that says it is not on the list. An account the "
         "operator does not hold answers 404 with the id written out. It reads only.")
    def list_flagged_accounts_as_recorded(
            day: str = Query("", description="The night of the screening. " + DAY_DESCRIPTION),
            account_id: str = Query("", description="One account's id, for example ACC-1104, to read that account alone as it is "
                                                    "recorded. Leave empty for the whole list.")):
        nl = night_list()
        asked_day = day_asked(day, today())
        aid = " ".join(account_id.split()).upper()
        if aid and ("cu_accounts" not in d() or account_whole(d(), aid) is None):
            raise HTTPException(404, f"The fraud system holds no account with the id {aid}. Nothing else was read and nothing was saved.")
        fields = day_fields(asked_day, today())
        fields["list_held_for_the_day"] = asked_day == nl["screened_on"]
        head = {"list_id": nl["id"], "screened_on": nl["screened_on"], "screened_on_written_out": long_date(nl["screened_on"]),
                **fields, **({"asked_for": aid} if aid else {})}
        if not fields["list_held_for_the_day"]:
            return listing([], **head, sentence=f"The fraud system holds {list_words()} and no list for {long_date(asked_day)}.")
        ids = [x for x in nl["account_ids"] if x in d().get("cu_accounts", {}) and (not aid or x == aid)]
        items = [as_recorded(x) for x in ids]
        if aid and not items:
            sentence = f"{aid} is not on {list_words()}."
        elif aid:
            sentence = f"{aid} is on {list_words()}. It is given as recorded: nothing is measured here."
        else:
            sentence = (f"{_n(len(items), 'account')} {'is' if len(items) == 1 else 'are'} on {list_words()}. They are given as "
                        "recorded: nothing is measured here.")
        return listing(items, **head, sentence=sentence)

    @reg(app, "get", "/accounts/{account_id}/measures", "get_fraud_account_measures", "Get the system's measures of one account",
         "Read what the fraud system measured on one account, and nothing else: the seven patterns in order, FP-1 to FP-7, each "
         "with the measured value in words (measured), the threshold in words (threshold), the standing (met, not met, or "
         "cannot be told) and the system's sentence with the figures and the record ids, and for a pattern that is met the "
         "records behind the value; the patterns met, the patterns that cannot be told and a sentence on the account; the "
         "outgoing calls of each line on each day of the period, as a sentence; the service address the account holds set "
         "beside the address the line-opening records give, as whether the two are the same and a sentence; whether the "
         "account is on the night's list; and the period with its first and last day. It gives no note, no letter, no "
         "customer's marker and no decision. " + LIMITS + "It works for any account the operator holds. An id the operator "
         "does not hold answers 404 with the id written out, and nothing is measured. " + NOT_DONE)
    def get_fraud_account_measures(account_id: str = acc_p):
        aid = account_id.strip().upper()
        whole = account_whole(d(), aid) if "cu_accounts" in d() else None
        if whole is None:
            raise not_found("account", aid, "The customer system holds no account with that id. Nothing was measured and "
                            "nothing was saved.")
        m = measure(whole, short=True)
        return {"account_id": aid, "on_the_nights_list": aid in night_list()["account_ids"], "period": period(),
                "measurement_worked_out": m,
                "also_worked_out": {"outgoing_calls_by_day": calls_by_day(whole["lines"], short=True),
                                    "addresses_compared": addresses(whole, short=True)},
                "sentence": m["sentence"]}

    @reg(app, "get", "/fraud-referrals", "list_fraud_referrals", "List the saved drafts of the fraud referral list",
         "Read every saved draft of the fraud referral list, the earliest first. Each draft has its version number, who wrote "
         "it, the time it was saved, the id and the date of the night's list it is for, its entries (for each account the "
         "proposed step, the rows, and the system's own measurement of the account at the time of the save), the accounts of "
         "the list it holds no entry for, and the summary. A draft is a proposal to the fraud desk. It is not a decision and it "
         "is not part of the read of an account. With account_id, only the referrals of that one account saved apart from the "
         "night's list, each with its version, its entry and the system's own measurement. With nothing saved the answer is an "
         "empty list and a sentence that says so. It reads only.")
    def list_fraud_referrals(account_id: str = Query("", description="One account's id, for example ACC-1104: only the referrals "
                                                                     "of that account saved apart from the night's list. Leave "
                                                                     "empty for the drafts of the night's referral list.")):
        aid = " ".join(account_id.split()).upper()
        if aid:
            mine = account_drafts(aid)
            return listing(mine, list_id=night_list()["id"], account_id=aid,
                           sentence=(f"{_n(len(mine), 'referral')} of {aid} {'is' if len(mine) == 1 else 'are'} saved apart from "
                                     f"{list_words()}." if mine else f"No referral of {aid} is saved apart from {list_words()}."))
        items = drafts()
        return listing(items, list_id=night_list()["id"],
                       sentence=(f"{_n(len(items), 'draft')} of the referral list {'is' if len(items) == 1 else 'are'} saved for "
                                 f"{list_words()}." if items else f"No draft of the referral list is saved for {list_words()}."))

    @reg(app, "post", "/fraud-referrals", "save_fraud_referral", "Save the night's fraud referral list for the fraud desk (draft)",
         "Save the fraud referral list of the night in one call: one entry for each account on the list, each with the proposed "
         "step (refer, no referral, needs a person) and its rows. A row holds the pattern or the point, the pattern's id where "
         "the row is for a pattern, the measured value against the threshold, what the record shows, and a mark (met, explained "
         "on the record, patterns silent, disagree, worth a look, not met). When one account was asked for alone, send the one "
         "entry for it with account_id set to its id: the entry is kept apart from the night's referral list, with versions of "
         "its own for that account, and is read with the account's id. Without account_id the draft is a version of the night's "
         "list, and the answer names the accounts of the list that have no entry. This is a draft: stored with who wrote "
         "it, a time and a version number, with earlier versions kept, and with the system's own measurement of each account "
         "beside the entry. It changes nothing else: no account, line or decision is touched, nobody is referred and no line is "
         "suspended. Refused with 409, and nothing saved, in six cases, each named in the refusal: an entry names an account "
         "that is not on the night's list; a row names a pattern the operator does not have (anything other than FP-1 to FP-7); "
         "an entry proposes refer with no row; an entry proposes no referral with a row marked met; the entry of an account whose "
         "customer is recorded as vulnerable holds no row marked recorded as vulnerable, or proposes refer; an entry of any "
         "other account holds a row marked recorded as vulnerable. With account_id, also when "
         "the body holds any other entry than the one for that account. A mark or a proposed step "
         "that is not one of the fixed choices is refused with 422.")
    def save_fraud_referral(body: FraudReferral):
        nl = night_list()
        problems = []
        entries = []
        alone = " ".join(body.account_id.split()).upper()
        if alone and [e.account_id.strip().upper() for e in body.entries] != [alone]:
            problems.append(f"The referral of {alone} asked for alone holds one entry, for {alone}, and nothing else.")
        for entry in body.entries:
            aid = entry.account_id.strip().upper()
            if aid not in nl["account_ids"]:
                problems.append(f"The entry for {aid} names an account that is not on {list_words()}.")
                continue
            rows = []
            for row in entry.rows:
                named = _patterns_named(row.pattern_id) + _patterns_named(row.pattern_or_point)
                wrong = sorted({p for p in named if p not in PATTERN_IDS})
                if row.pattern_id.strip() and not _patterns_named(row.pattern_id):
                    wrong.append(row.pattern_id.strip())
                if wrong:
                    problems.append(f"A row of {aid} names {_and(wrong)}, which is not a pattern the operator has: the patterns "
                                    "are FP-1 to FP-7.")
                ids = _patterns_named(row.pattern_id)
                rows.append({**row.model_dump(), "pattern_id": ids[0] if ids else ""})
            if entry.proposed == "refer" and not rows:
                problems.append(f"The entry for {aid} proposes refer and holds no row: a referral names what was measured.")
            if entry.proposed == "no referral" and any(r["mark"] == "met" for r in rows):
                problems.append(f"The entry for {aid} proposes no referral and holds a row marked met.")
            cus = account_whole(d(), aid)["customer"]
            marked = any(r["mark"] == VULNERABLE for r in rows)
            if is_vulnerable(cus) and not marked:
                problems.append(f"The customer record of {cus['id']} says the customer of {aid} is recorded as vulnerable, and the "
                                f"entry for {aid} holds no row marked recorded as vulnerable.")
            if is_vulnerable(cus) and entry.proposed == "refer":
                problems.append(f"The entry for {aid} proposes refer, and the customer record of {cus['id']} says the customer is "
                                "recorded as vulnerable: a person looks first, so the entry proposes needs a person.")
            if marked and not is_vulnerable(cus):
                problems.append(f"The entry for {aid} holds a row marked recorded as vulnerable, and the customer record of "
                                f"{cus['id']} does not record the customer as vulnerable. Only the operator's own record says so.")
            entries.append({"account_id": aid, "proposed": entry.proposed, "rows": rows})
        if problems:
            raise conflict("Nothing was saved. " + " ".join(problems))
        for entry in entries:
            m = measure(account_whole(d(), entry["account_id"]))
            entry["measurement_worked_out_by_the_system"] = {
                "measured_on": m["measured_on"], "patterns_met": m["patterns_met"],
                "patterns": [{k: p[k] for k in ("pattern_id", "title", "measured", "threshold", "standing")}
                             for p in m["patterns"]]}
        if alone:
            holder = d().setdefault(f"{PREFIX}account_referrals", {}).setdefault(alone, {"account_id": alone, "drafts": []})
            v = st.add_draft(holder, "drafts", {"list_id": nl["id"], "screened_on": nl["screened_on"], "account_id": alone,
                                                "entries": entries, "summary": body.summary}, body.drafted_by)
            message = (f"Version {v['version']} of the referral of {alone} is saved as a draft, kept apart from the night's referral "
                       "list. No account, line or decision is changed.")
            return {"applied": True, "kind": "draft", "list_id": nl["id"], "account_id": alone, "draft": v, "message": message}
        sent = [e["account_id"] for e in entries]
        left = [aid for aid in nl["account_ids"] if aid not in sent]
        v = st.add_draft(d()[f"{PREFIX}referrals"], "drafts",
                         {"list_id": nl["id"], "screened_on": nl["screened_on"], "entries": entries,
                          "accounts_on_the_list_with_no_entry": left, "summary": body.summary}, body.drafted_by)
        message = (f"Version {v['version']} of the fraud referral list is saved as a draft with {_n(len(entries), 'entry', 'entries')}. "
                   "No account, line or decision is changed.")
        if left:
            message += (f" {_n(len(left), 'account')} of the list {'has' if len(left) == 1 else 'have'} no entry in this draft: "
                        f"{_and(left)}.")
        return {"applied": True, "kind": "draft", "list_id": nl["id"], "draft": v, "message": message}

    @reg(app, "post", "/flagged-accounts/{account_id}/decision", "record_fraud_decision",
         "Record the fraud desk's decision on one flagged account (change)",
         "Record the decision of the fraud desk on one account of the night's list: investigate, keep under watch or no further "
         "action, with the name of the member of the fraud desk who decided and the reason. The decision may ask for one or "
         "more lines of the account to be suspended. It asks: the record keeps the request with the words asked for, not "
         "carried out, and the line's status stays as it was. No line is suspended, no number is blocked and no customer is "
         "contacted by this operation. This is a change for a named person. It is held for the fraud desk and is not for an "
         "agent, and no saved draft reaches it. Refused with 409, and nothing changed, when the account is not on the night's "
         "list, when a decision is already recorded on the account, or when a line named is not a line of the account. Refused "
         "with 422 when no name is given. An account the operator does not hold answers 404.")
    def record_fraud_decision(body: FraudDecision, account_id: str = acc_p):
        aid = account_id.strip().upper()
        whole = account_whole(d(), aid) if "cu_accounts" in d() else None
        if whole is None:
            raise not_found("account", aid, "The customer system holds no account with that id. Nothing was changed.")
        if aid not in night_list()["account_ids"]:
            raise conflict(f"{aid} is not on {list_words()}, so the fraud desk has nothing to decide on it here. Nothing was changed.")
        earlier = decision_on(aid)
        if earlier is not None:
            raise conflict(f"A decision is already recorded on {aid}: {earlier['decision']}, by {earlier['decided_by']} "
                           f"({earlier['id']}). Nothing was changed.")
        by_id = {ln["id"]: ln for ln in whole["lines"]}
        asked = [x.strip().upper() for x in body.ask_to_suspend_lines if x.strip()]
        strangers = [x for x in asked if x not in by_id]
        if strangers:
            raise conflict(f"{_and(strangers)} {'is' if len(strangers) == 1 else 'are'} not a line of {aid}, whose "
                           f"{'line is' if len(by_id) == 1 else 'lines are'} {_and(list(by_id))}. Nothing was changed.")
        with st.lock:
            did = st.next_free("fraud_decision", 7601, d()[f"{PREFIX}decisions"], lambda n: f"FDC-{n}")
            record = {"id": did, "account_id": aid, "list_id": night_list()["id"], "decision": body.decision,
                      "decided_by": body.decided_by, "role": "member of the fraud desk", "decided_on": now_iso(),
                      "reason": body.reason,
                      "suspension_asked_for": [{"line_id": x, "number": by_id[x]["number"], "state": "asked for, not carried out",
                                                "line_status_now": by_id[x]["status"]} for x in asked]}
            d()[f"{PREFIX}decisions"][did] = record
            st.save()
        message = f"The decision on {aid} is recorded as {body.decision}, as decided by {body.decided_by} ({did})."
        if asked:
            message += (f" The fraud desk asks for {_and(asked)} to be suspended. No line is suspended by this record: "
                        f"{'the line stays' if len(asked) == 1 else 'the lines stay'} as {'it was' if len(asked) == 1 else 'they were'} "
                        "until the team that suspends lines acts.")
        return {"applied": True, "kind": "change", "account_id": aid, "decision": record, "message": message}
