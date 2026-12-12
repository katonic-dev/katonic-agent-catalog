"""Customer, part: the signs of a subscriber leaving. The leaving measures CH-1 to CH-6, the lines on which one or more is
met, the measures of one line, and the retention lists saved as drafts."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..list_day import DAY_DESCRIPTION, day_asked, day_fields
from ..seed_common import days_between, long_date, usd
from ..seed_customer import contacts_of, is_vulnerable, vulnerable_marker
from ..seed_customer_leaving import (COMPLAINTS_DAYS, COMPLAINTS_LEAST, CONTACTS_DAYS, DROPPED_CALLS_LEAST, ENQUIRIES_LEAST,
                                     ENQUIRY_DAYS, FIBRE, MEASURE_IDS, PORTING_ENQUIRY, QUALITY_DAYS, SEGMENTS, SLOW_DAYS_LEAST,
                                     TERM_ENDS_WITHIN_DAYS, USAGE_DROP_PERCENT, month_before, month_key, month_label)

NO_OFFER = "-"
VULNERABLE = "recorded as vulnerable"
MARK = Literal["offer proposed", "no contact", "no offer fits", "not a sign", "disagree", "recorded as vulnerable"]
PROPOSAL = Literal["settle the records that disagree before any contact", "decide on the offers proposed, line by line",
                   "decide what to do for the lines no approved offer fits",
                   "decide with the operator's procedure for vulnerable customers whether any contact is made",
                   "nothing to offer: each line is barred from marketing contact or its measure is not read as a sign"]
MET, NOT_MET, NOT_APPLY, NOT_TOLD = "met", "not met", "does not apply", "cannot be told"
KIND_WORDS = {"mobile postpaid": "a postpaid mobile line", "mobile prepaid": "a prepaid mobile line", FIBRE: "a home fibre line"}
NOT_DONE = ("The system measures. It does not read a note, a contact or a status history against a measure, it does not say "
            "that a subscriber will leave, it does not say which approved offer fits and it chooses no offer.")


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 day, 2 days, 1,200 days."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _flat(text: str) -> str:
    return " ".join(str(text).strip().lower().replace("_", " ").replace("-", " ").split())


def _speed(mbps: float) -> str:
    return f"{mbps:,.1f}".removesuffix(".0")


def _segment(value: Any) -> str:
    """consumer and business as written, and the plain words an agent may use for them. Anything else comes back flat."""
    text = _flat(value or "consumer")
    for word in ("segment", "the", "customers", "customer", "subscribers", "list"):
        text = " ".join(w for w in text.split() if w != word)
    return {"consumers": "consumer", "residential": "consumer", "businesses": "business", "": "consumer"}.get(text, text)


def _offer_ids(value: Any) -> list[str]:
    """Every offer id a text names, as the catalogue writes it: ofr-1, OFR 1 and OFR1 are all OFR-1."""
    return [f"OFR-{int(n)}" for n in re.findall(r"ofr[\s_-]*(\d+)", str(value or "").lower())]


def _one_offer(value: Any) -> str:
    """The offer of an entry: a hyphen for none, the catalogue's id where the text names one, otherwise the text as sent."""
    text = " ".join(str(value or "").split())
    if _flat(text) in ("", "none", "no offer", "nothing", "no", "null", "not applicable"):
        return NO_OFFER
    ids = _offer_ids(text)
    return ids[0] if ids else text


class RetentionEntry(ForgivingModel):
    line_id: str = Field(..., min_length=1, description="The line's id as the system gave it, for example LIN-1290.")
    reasons: str = Field(..., min_length=1, description="The reason the line is on the list, in one line: each measure that is "
                         "met with the system's value and threshold in full, and any record that bears on it, each after the id "
                         "of the record that gives it. Where a measure is met for a cause that is not a sign of leaving, say "
                         "so here with the dates and the note.")
    offer: str | None = Field(NO_OFFER, description="The id of the one approved offer proposed, as the catalogue gives it, for "
                              "example OFR-2. A hyphen, or left out, when no offer is proposed. Only an offer of the approved "
                              "list, and only one.")
    offers_also_fitting: list[str] | str | None = Field(None, description="The ids of other approved offers whose conditions "
                                                        "are also met, where there are any. Left out or empty when there is none.")
    mark: MARK = Field(..., description="offer proposed when one approved offer's conditions are met and it is proposed. no "
                       "contact when the customer may not be contacted for marketing: no offer goes with it. no offer fits when "
                       "no approved offer's conditions are met. not a sign when the measure is met for a cause that is not a "
                       "sign of leaving. disagree when two records say different things on a point an offer turns on: no offer "
                       "goes with it until a person settles it. recorded as vulnerable when the customer record says the "
                       "customer is recorded as vulnerable, and only then: no offer goes with it, and the retention team "
                       "decides with the operator's procedure for vulnerable customers whether any contact is made.")

    @field_validator("offers_also_fitting", mode="before")
    @classmethod
    def _as_ids(cls, value):
        if value is None:
            return []
        parts = value if isinstance(value, list) else [value]
        out: list[str] = []
        for part in parts:
            text = " ".join(str(part or "").split())
            if _flat(text) in ("", "none", "nothing", "no"):
                continue
            out += _offer_ids(text) or [text]
        return out


class RetentionList(ForgivingModel):
    segment: str = Field("consumer", description="The segment the list is for: consumer or business. consumer when left out.")
    entries: list[RetentionEntry] = Field(..., min_length=1, description="One entry for each line of the system's list, or one "
                                          "entry alone where a single subscriber was asked for. A list with no line has nothing "
                                          "to save.")
    proposal: PROPOSAL = Field(..., description="The next step for the retention team, the first of these that holds. settle the "
                               "records that disagree before any contact: an entry is marked disagree. decide on the offers "
                               "proposed, line by line: an entry is marked offer proposed. decide what to do for the lines no "
                               "approved offer fits: an entry is marked no offer fits. decide with the operator's procedure for "
                               "vulnerable customers whether any contact is made: an entry is marked recorded as vulnerable. "
                               "nothing to offer: each line is barred from "
                               "marketing contact or its measure is not read as a sign: every other list. Send the words without "
                               "the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the list. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    line_id: str = Field("", description="Left empty for the segment's retention list. The id of one line, for example LIN-1325, "
                         "when that one line was asked for by its id: the body then holds the one entry of that line alone, and "
                         "the entry is kept apart from the segment's retention list.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        if not isinstance(value, str):
            return value
        text = value.strip()
        if text.lower().startswith("proposal:"):
            text = text[len("proposal:"):].strip()
        text = text.rstrip(".").strip()
        return next((c for c in PROPOSAL.__args__ if _flat(c) == _flat(text)), text)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    def iso() -> str:
        return today().isoformat()

    def since(days: int) -> str:
        return (today() - timedelta(days=days)).isoformat()

    def inside(day: str, days: int) -> bool:
        """A day is in the last so many days when it is the operator date or up to that many days before it."""
        return 0 <= days_between(day, iso()) <= days

    def record_of(set_name: str, line_id: str) -> dict | None:
        return next((r for r in d().get(set_name, {}).values() if r.get("line_id") == line_id), None)

    def measured_lines() -> list[dict]:
        """The lines the system measures: those it holds a usage record or a service-quality record for."""
        ids = {r.get("line_id") for name in ("cu_lv_usage", "cu_lv_quality") for r in d().get(name, {}).values()}
        return [ln for lid, ln in sorted(d()["cu_lines"].items()) if lid in ids]

    def out(mid: str, result: str, value, sentence: str, limit: str = "") -> dict:
        m = d()["cu_lv_measures"][mid]
        tail = {MET: f"{mid} is met.", NOT_MET: f"{mid} is not met.", NOT_APPLY: f"{mid} does not apply.",
                NOT_TOLD: f"{mid} cannot be told and is not counted as met."}[result]
        asks = f" The measure asks for {m['threshold']}." if result == MET else ""
        return {"id": mid, "name": m["name"], "value": value, "threshold": m["threshold"], "met": result == MET,
                "sentence": f"{sentence}{asks}{limit} {tail}"}

    # ------------------------------------------------------------ the six measures, each with the records behind it
    def usage_down(ln: dict) -> tuple[dict, list]:
        rec = record_of("cu_lv_usage", ln["id"])
        held = {m["month"]: m for m in (rec or {}).get("months", [])}
        keys = [month_key(*month_before(today(), back)) for back in range(6, 0, -1)]
        behind = [held[k] for k in keys if k in held]
        if len(behind) < 6:
            return out("CH-1", NOT_TOLD, NOT_TOLD, f"The system holds no data usage for {ln['id']} for every one of the six months "
                       f"{month_label(keys[0])} to {month_label(keys[-1])}."), behind
        before, last = (round(sum(m["data_gb"] for m in part) * 10) for part in (behind[:3], behind[3:]))
        spans = f"{month_label(keys[0])} to {month_label(keys[2])}", f"{month_label(keys[3])} to {month_label(keys[5])}"
        averages = f"{before / 30:,.1f} GB a month ({spans[0]}) to {last / 30:,.1f} GB a month ({spans[1]})"
        if before <= 0:
            return out("CH-1", NOT_TOLD, NOT_TOLD, f"No data was used on {ln['id']} in {spans[0]}, so a fall cannot be worked out."), behind
        if last >= before:
            rise = (last - before) * 1000 // before / 10
            how = "was unchanged" if last == before else f"rose by {rise:.1f} percent"
            return out("CH-1", NOT_MET, -rise if rise else 0.0, f"Average data usage went from {averages}: it {how} and did not fall."), behind
        percent = (before - last) * 1000 // before / 10
        met = (before - last) * 100 >= USAGE_DROP_PERCENT * before
        on_limit = " Exactly 40.0 percent meets it." if (before - last) * 100 == USAGE_DROP_PERCENT * before else ""
        return out("CH-1", MET if met else NOT_MET, percent,
                   f"Average data usage fell from {averages}, down by {percent:.1f} percent.", on_limit), behind

    def complaints(ln: dict, customer_id: str) -> tuple[dict, list]:
        if "cr_complaints" not in d():
            return out("CH-2", NOT_TOLD, NOT_TOLD, "The complaints of the care system could not be read."), []
        found = []
        for c in d().get("cr_complaints", {}).values():
            mine = c.get("line_id") == ln["id"] or (not c.get("line_id") and c.get("customer_id") == customer_id)
            if mine and c.get("received") and inside(c["received"], COMPLAINTS_DAYS):
                found.append({"id": c.get("id"), "received": c["received"]})
        found.sort(key=lambda c: (c["received"], str(c["id"])))
        named = (": " + " and ".join(f"{c['id']} ({long_date(c['received'])})" for c in found)) if found else ""
        count = (_n(len(found), "complaint was", "complaints were") if found else "No complaint was")
        return out("CH-2", MET if len(found) >= COMPLAINTS_LEAST else NOT_MET, len(found),
                   f"{count} received on {ln['id']} in the {COMPLAINTS_DAYS} days to {long_date(iso())}{named}."), found

    def contract_ending(ln: dict) -> dict:
        ends = ln.get("minimum_term_ends")
        if not ends:
            return out("CH-3", NOT_APPLY, NOT_APPLY, f"No minimum term runs on {ln['id']}.")
        left = days_between(iso(), ends)
        if left < 0:
            return out("CH-3", NOT_MET, left, f"The minimum term of {ln['id']} ended on {long_date(ends)}, before {long_date(iso())}.")
        on_limit = " Exactly 60 days is within." if left == TERM_ENDS_WITHIN_DAYS else ""
        return out("CH-3", MET if left <= TERM_ENDS_WITHIN_DAYS else NOT_MET, left,
                   f"The minimum term of {ln['id']} ends on {long_date(ends)}, {_n(left, 'day')} after {long_date(iso())}.", on_limit)

    def dropped_calls(ln: dict) -> tuple[dict, list]:
        rec = record_of("cu_lv_quality", ln["id"])
        if rec is None or rec.get("dropped_calls") is None:
            what = KIND_WORDS.get(ln["kind"], "a line")
            return out("CH-4", NOT_TOLD, NOT_TOLD, f"The service-quality records hold no call records for {ln['id']}, {what}."), []
        days = [c for c in rec["dropped_calls"] if inside(c["date"], QUALITY_DAYS)]
        total = sum(c["count"] for c in days)
        count = _n(total, "dropped call is", "dropped calls are") if total else "No dropped call is"
        return out("CH-4", MET if total >= DROPPED_CALLS_LEAST else NOT_MET, total,
                   f"{count} recorded on {ln['id']} in the {QUALITY_DAYS} days to {long_date(iso())}."), days

    def slow_service(ln: dict) -> tuple[dict, list]:
        if ln["kind"] != FIBRE:
            return out("CH-5", NOT_APPLY, NOT_APPLY, f"The measure is for home fibre only. {ln['id']} is "
                       f"{KIND_WORDS.get(ln['kind'], 'not a home fibre line')}."), []
        speed = (record_of("cu_lv_quality", ln["id"]) or {}).get("speed")
        if not speed or not speed.get("plan_speed_mbps"):
            return out("CH-5", NOT_TOLD, NOT_TOLD, f"The service-quality records hold no measured speed for {ln['id']}."), []
        half = speed["plan_speed_mbps"] / 2
        read = [r for r in speed.get("readings", []) if inside(r["date"], QUALITY_DAYS)]
        slow = [r for r in read if r["measured_mbps"] < half]
        return out("CH-5", MET if len(slow) >= SLOW_DAYS_LEAST else NOT_MET, len(slow),
                   f"{_n(len(slow), 'day has', 'days have') if slow else 'No day has'} a measured speed below {_speed(half)} "
                   f"megabits a second, half the plan's {_speed(speed['plan_speed_mbps'])}, among the {_n(len(read), 'day')} "
                   f"measured in the {QUALITY_DAYS} days to {long_date(iso())}."), slow

    def porting(ln: dict) -> tuple[dict, list]:
        found = sorted((e for e in d().get("cu_lv_enquiries", {}).values()
                        if e.get("line_id") == ln["id"] and e.get("kind") == PORTING_ENQUIRY and inside(e["date"], ENQUIRY_DAYS)),
                       key=lambda e: (e["date"], e["id"]))
        named = (": " + " and ".join(f"on {long_date(e['date'])}, contact {e['contact_id']}" for e in found)) if found else ""
        count = (_n(len(found), "porting enquiry", "porting enquiries") if found else "No porting enquiry")
        verb = "is" if len(found) <= 1 else "are"
        return out("CH-6", MET if len(found) >= ENQUIRIES_LEAST else NOT_MET, len(found),
                   f"{count} {verb} recorded on {ln['id']} in the {ENQUIRY_DAYS} days to {long_date(iso())}{named}."), found

    def whole(ln: dict, with_records: bool = False) -> dict:
        """One measured line as the list gives it: the line, the customer, the account, the contacts of the last 90 days, and
        under added_by_the_operator the six measures and the facts an offer's conditions turn on."""
        acc = d()["cu_accounts"][ln["account_id"]]
        cus = d()["cu_customers"][acc["customer_id"]]
        m1, usage = usage_down(ln)
        m2, comps = complaints(ln, cus["id"])
        m4, drops = dropped_calls(ln)
        m5, slow = slow_service(ln)
        m6, asked = porting(ln)
        measures = [m1, m2, contract_ending(ln), m4, m5, m6]
        met = [m["id"] for m in measures if m["met"]]
        unpaid = float(acc.get("unpaid_balance") or 0.0)
        allowed = bool(cus.get("marketing_contact"))
        balance = f"an unpaid balance of {usd(unpaid)}" if unpaid > 0 else f"no unpaid balance ({usd(0)})"
        facts = {
            "line_kind": ln["kind"], "plan_id": ln.get("plan_id"), "plan_name": ln.get("plan_name"),
            "unpaid_balance": round(unpaid, 2), "account_has_an_unpaid_balance": unpaid > 0,
            "tenure_months": acc.get("tenure_months"), "marketing_contact": "allowed" if allowed else "not allowed",
            "sentence": (f"{ln['id']} is {KIND_WORDS.get(ln['kind'], 'a line')} on {ln.get('plan_id')} {ln.get('plan_name')}. The "
                         f"account {acc['id']} has {balance} and a tenure of {_n(acc.get('tenure_months') or 0, 'month')}. The "
                         f"customer record of {cus['id']} says marketing contact is {'allowed' if allowed else 'not allowed'}. "
                         + ("Measures met: " + ", ".join(met) + "." if met else "No measure is met."))}
        added: dict = {"measures": measures, "measures_met": met, "on_the_list": bool(met), "facts_an_offer_turns_on": facts}
        if with_records:
            added["records_behind_the_measures"] = {
                "data_usage_by_month": usage, "complaints_counted": comps, "days_with_dropped_calls_counted": drops,
                "days_below_half_the_plan_speed": slow, "porting_enquiries_counted": asked}
        return {
            "line": {k: ln.get(k) for k in ("id", "number", "kind", "plan_id", "plan_name", "status", "status_history",
                                            "minimum_term_ends")},
            "customer": {"id": cus["id"], "name": cus["name"], "marketing_contact": allowed, "vulnerable": vulnerable_marker(cus)},
            "account": {"id": acc["id"], "unpaid_balance": round(unpaid, 2), "tenure_months": acc.get("tenure_months"),
                        "notes": acc.get("notes", [])},
            "contacts_of_the_last_90_days": [{k: c.get(k) for k in ("id", "date", "channel", "author_role", "about", "note")}
                                             for c in contacts_of(d(), acc["id"], since(CONTACTS_DAYS))],
            "added_by_the_operator": added}

    def segment_of(ln: dict) -> str:
        return "business" if d()["cu_accounts"][ln["account_id"]].get("kind") == "business" else "consumer"

    def on_the_list(segment: str) -> tuple[list, int]:
        lines = [ln for ln in measured_lines() if segment_of(ln) == segment]
        items = [item for item in (whole(ln) for ln in lines) if item["added_by_the_operator"]["on_the_list"]]
        return items, len(lines)

    def on_file(segment: str) -> dict:
        return {"retention_lists": len(d().get("cu_lv_retention_lists", {}).get(segment, {}).get("list_drafts", []))}

    def on_file_line(line_id: str) -> dict:
        return {"retention_entries_of_the_line": len(d().get("cu_lv_retention_rows", {}).get(line_id, {}).get("drafts", []))}

    lin_p = Path(..., description="The line's id, for example LIN-1290.")

    # ------------------------------------------------------------ reads
    @reg(app, "get", "/leaving-measures", "get_leaving_measures", "Get the leaving measures",
         "Read the six leaving measures CH-1 to CH-6, in order. Each comes with its id, its name, the test in a sentence, the "
         "threshold, the period it is counted over, which way a value exactly on the limit falls, where it is measured from and "
         "which lines it applies to. CH-1 compares the three whole calendar months before the month of the operator date with "
         "the three before those, and exactly 40.0 percent meets it. CH-2 counts complaints received in the 90 days up to the "
         "operator date. CH-3 counts the days from the operator date to the end of the minimum term, and exactly 60 days is "
         "within. CH-4 and CH-5 are counted over the 30 days up to the operator date, and a speed of exactly half the plan's is "
         "not below half. CH-6 counts recorded porting enquiries in the 30 days. A day exactly that many days before the "
         "operator date is inside each period. The measures are the operator's own. A measure that is met is a sign, not a "
         "forecast: the system gives no likelihood that a subscriber leaves. It reads only.")
    def get_leaving_measures():
        items = [d()["cu_lv_measures"][mid] for mid in MEASURE_IDS]
        return listing(items, operator_date=iso(), what_the_system_does_not_do=NOT_DONE,
                       sentence=f"The leaving measures: {len(items)}, CH-1 to CH-6. Each is worked out by the system for {long_date(iso())}.")

    @reg(app, "get", "/leaving-signs", "list_subscribers_with_leaving_signs", "List the subscribers with signs of leaving",
         "Read every line of one segment on which one leaving measure or more is met on the operator date, in the order of "
         "the lines' ids. The segment is consumer or business, by the kind of the account. Each item is one case in one call. "
         "line: the id, the number, the kind (mobile postpaid, mobile prepaid or home fibre), the plan's id and name, the "
         "status, the status history (each status with the day it began, the day it ended and the reason) and the day the "
         "minimum term ends. customer: the id, the name, whether marketing contact is allowed, and vulnerable: whether the "
         "customer record says the customer is recorded as vulnerable, the date it was recorded and the role of the person who "
         "recorded it, with a sentence (the marker is the operator's own record and carries no reason). account: the id, the unpaid "
         "balance in USD, the tenure in months as the system counts it, and the notes, each with its author's role and date. "
         "contacts_of_the_last_90_days: each contact with its id, date, channel, the author's role, a few words on the "
         "matter and the note as text. Under added_by_the_operator, what the system worked out: measures, all six, each with "
         "its value (a figure, or the words does not apply or cannot be told), its threshold, met as true or false and "
         "a sentence with the figures and the ids of the records counted; measures_met; and facts_an_offer_turns_on, the "
         "facts the conditions of an approved offer are read against (the kind of line, the plan, the unpaid balance and "
         "whether there is one, the tenure in months, whether marketing contact is allowed) with a sentence that also names the "
         "measures met. "
         "A value exactly on a limit falls as the leaving measures say: exactly 40.0 percent meets CH-1 and exactly 60 days is "
         "within CH-3. A note, a contact's note and a status history are text and dates as staff recorded them: the system does "
         "not read them against a measure, so a measure may be met for a cause that is not a sign of leaving, and a note may "
         "disagree with a field. The system does not say which approved offer fits and chooses none: the approved offers and "
         "their conditions are the catalogue's. To keep the answer short the line, the customer, the account and each contact "
         "are given in the fields named here: each is whole in the read of the line, of the customer, of the account and of "
         "the account's contact history. A retention list saved as a draft is not part of this read: drafts_on_file only "
         "counts those saved for the segment. A segment with no such line answers with an empty list and a sentence that says so. "
         "With day, the day of the list: the system works out the list for the operator date only, so for another day the list "
         "is empty and the sentence says it holds no list for that day; list_held_for_the_day says which. With line_id, one line "
         "asked for by its id: the answer has the same shape and holds that one line where a measure is met on it, with the "
         "line's own segment as the segment (the segment sent is not used), and asked_for names it; a line the system holds and "
         "does not measure, or on which no measure is met, gives an empty list and a sentence that says so. A line the system "
         "does not hold answers 404 with the id written out. It reads only.")
    def list_subscribers_with_leaving_signs(
            segment: str = Query("consumer", description="The segment: consumer or business. consumer when left out. Not used when "
                                                         "line_id is sent."),
            day: str = Query("", description=DAY_DESCRIPTION),
            line_id: str = Query("", description="One line's id, for example LIN-1325, to read that one line as the list gives it. "
                                                 "Leave empty for the whole segment.")):
        asked_day = day_asked(day, today())
        on_day = day_fields(asked_day, today())
        asked = " ".join(str(line_id or "").split()).upper()
        if asked:
            ln = d()["cu_lines"].get(asked)
            if ln is None:
                raise HTTPException(404, f"The customer system holds no line with the id {asked}. Nothing else was read and nothing "
                                         "was saved.")
            seg = segment_of(ln)
            extra = {"asked_for": asked, "drafts_on_file": on_file_line(asked)}
            if not on_day["list_held_for_the_day"]:
                return listing([], segment=seg, operator_date=iso(), lines_measured=0, **on_day, **extra,
                               sentence=(f"The customer system works out the {seg} list for the operator date, {long_date(iso())}, "
                                         f"and holds no list for {long_date(asked_day)}."),
                               what_the_system_does_not_do=NOT_DONE)
            if ln not in measured_lines():
                return listing([], segment=seg, operator_date=iso(), lines_measured=0, **on_day, **extra,
                               sentence=(f"The customer system holds {asked}, and it keeps no usage record and no service-quality "
                                         f"record for it, so its leaving measures are not worked out. It is not on the {seg} list."),
                               what_the_system_does_not_do=NOT_DONE)
            item = whole(ln)
            met = item["added_by_the_operator"]["measures_met"]
            if met:
                sentence = (f"{_n(len(met), 'leaving measure is', 'leaving measures are')} met on {asked} for {long_date(iso())}: "
                            f"{', '.join(met)}. It is on the {seg} list.")
            else:
                sentence = f"No leaving measure is met on {asked} for {long_date(iso())}. It is not on the {seg} list."
            return listing([item] if met else [], segment=seg, operator_date=iso(), lines_measured=1, **on_day, **extra,
                           sentence=sentence, what_the_system_does_not_do=NOT_DONE)
        seg = _segment(segment)
        if seg not in SEGMENTS:
            return listing([], segment=" ".join(str(segment).split()), operator_date=iso(), lines_measured=0, **on_day,
                           sentence=(f"The customer system keeps two segments, consumer and business. It holds no segment "
                                     f"named {' '.join(str(segment).split())}, so no line is listed."),
                           what_the_system_does_not_do=NOT_DONE)
        if not on_day["list_held_for_the_day"]:
            return listing([], segment=seg, operator_date=iso(), lines_measured=0, **on_day,
                           sentence=(f"The customer system works out the {seg} list for the operator date, {long_date(iso())}, "
                                     f"and holds no list for {long_date(asked_day)}."),
                           drafts_on_file=on_file(seg), what_the_system_does_not_do=NOT_DONE)
        items, measured = on_the_list(seg)
        if items:
            sentence = (f"The {seg} list for {long_date(iso())} holds {_n(len(items), 'line')} on which one leaving measure or "
                        f"more is met, of {_n(measured, f'{seg} line')} measured.")
        elif measured:
            sentence = (f"The {seg} list for {long_date(iso())} holds no line: no leaving measure is met on any of the "
                        f"{_n(measured, f'{seg} line')} measured.")
        else:
            sentence = (f"The {seg} list for {long_date(iso())} holds no line. The system holds usage and service-quality "
                        f"records for no line of a {seg} account, so none was measured.")
        return listing(items, segment=seg, operator_date=iso(), lines_measured=measured, **on_day, sentence=sentence,
                       drafts_on_file=on_file(seg), what_the_system_does_not_do=NOT_DONE)

    @reg(app, "get", "/lines/{line_id}/leaving-measures", "get_subscriber_leaving_measures", "Get the leaving measures of one line",
         "Read one line as the list of subscribers with signs of leaving gives it, in one call: the line with its plan, status, "
         "status history and the day its minimum term ends; the customer with whether marketing contact is allowed and whether "
         "the customer is recorded as vulnerable, with a sentence; the account "
         "with its unpaid balance, its tenure in months and its notes; the contacts of the last 90 days; and under "
         "added_by_the_operator all six measures, each with its value, threshold, met as true or false and a "
         "sentence, then measures_met, on_the_list (true when one measure or more is met), segment and "
         "facts_an_offer_turns_on. One thing more than the list gives: records_behind_the_measures, the records the system "
         "counted (the data usage of the six months, the complaints by id and day received, the days with dropped calls, the "
         "days below half the plan's speed, the porting enquiries with the id of the contact). A value exactly on a limit falls "
         "as the leaving measures say. The system measures: it does not read a note or a status history against a measure, does "
         "not say which approved offer fits and chooses none. A line the system does not hold answers 404 with the id written "
         "out. So does a line it holds and keeps no usage or service-quality record for: its leaving measures are not worked "
         "out. A saved retention list is not part of this read: drafts_on_file only counts those saved for the line's "
         "segment. It reads only.")
    def get_subscriber_leaving_measures(line_id: str = lin_p):
        lid = line_id.strip().upper()
        ln = d()["cu_lines"].get(lid)
        if ln is None:
            raise not_found("line", line_id, "The customer system holds no line with that id. No leaving measure was worked "
                            "out and nothing was saved.")
        if ln not in measured_lines():
            raise not_found("leaving measures for the line", lid, "The customer system holds the line, and it keeps no usage "
                            "record and no service-quality record for it, so its leaving measures are not worked out. Nothing "
                            "was saved.")
        item = whole(ln, with_records=True)
        added = item["added_by_the_operator"]
        added["segment"] = segment_of(ln)
        met = added["measures_met"]
        item["sentence"] = (f"{_n(len(met), 'leaving measure is', 'leaving measures are')} met on {lid} for {long_date(iso())}: "
                            f"{', '.join(met)}. It is on the {added['segment']} list." if met else
                            f"No leaving measure is met on {lid} for {long_date(iso())}. It is not on the {added['segment']} list.")
        item["drafts_on_file"] = on_file(added["segment"])
        item["what_the_system_does_not_do"] = NOT_DONE
        return item

    # ------------------------------------------------------------ plain reads, for a reader that chooses what to read
    def line_or_404(line_id: str) -> dict:
        lid = line_id.strip().upper()
        ln = d()["cu_lines"].get(lid)
        if ln is None:
            raise not_found("line", line_id, "The customer system holds no line with that id. Nothing else was looked up.")
        return ln

    @reg(app, "get", "/lines/{line_id}/notes/as-recorded", "get_line_notes_as_recorded",
         "Get the notes of one line as they were recorded",
         "Read what staff recorded on one line and its account, and nothing more: the line (its id, number, kind, plan's id "
         "and name, status, status history with each status's first day, last day and reason as recorded, and the day its "
         "minimum term ends), the account's id, the account's notes, oldest first, each with its record name (the account's "
         "id, the word note and its place, for example ACC-1316 note 1), its author's role, its date and its text, and the "
         "contacts of the account in the 90 days up to the operator date, the same contacts the list of subscribers gives, "
         "oldest first, each with its id, date, channel, the author's role, a few words on the matter and the note as text. "
         "Nothing is measured, joined or judged: no measure, no customer, no marker of the customer, no unpaid balance, no "
         "offer and no sentence. A note is text, and the system does not read it. A line the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def get_line_notes_as_recorded(line_id: str = lin_p):
        ln = line_or_404(line_id)
        acc = d()["cu_accounts"][ln["account_id"]]
        notes = [{"record": f"{acc['id']} note {i}", "author_role": n.get("author_role"), "date": n.get("date"), "text": n.get("text")}
                 for i, n in enumerate(acc.get("notes") or [], start=1)]
        return {"line": {k: ln.get(k) for k in ("id", "number", "kind", "plan_id", "plan_name", "status", "status_history",
                                                "minimum_term_ends")},
                "account_id": acc["id"], "notes": notes,
                "contacts_of_the_last_90_days": [{k: c.get(k) for k in ("id", "date", "channel", "author_role", "about", "note")}
                                                 for c in contacts_of(d(), acc["id"], since(CONTACTS_DAYS))]}

    @reg(app, "get", "/lines/{line_id}/leaving-measures/as-measured", "get_line_leaving_measures_as_measured",
         "Get the leaving measures of one line as the system measured them",
         "Read the six leaving measures of one line as the system worked them out, and nothing more: the line's id, measures "
         "(all six, CH-1 to CH-6, each with its id, its name, its value, its threshold, met as true or false and the system's "
         "sentence with the figures and the ids of the records counted), measures_met, and records_behind_the_measures (the "
         "data usage of the six months, the complaints by id and day received, the days with dropped calls, the days below "
         "half the plan's speed, the porting enquiries with the id of the contact). No customer, no account, no note, no "
         "marker of the customer, no fact an offer turns on and no segment: the notes of the line are read apart. A value "
         "exactly on a limit falls as the leaving measures say. The system measures: it does not read a note or a status "
         "history against a measure. A line the system does not hold answers 404 with the id written out. So does a line it "
         "holds and keeps no usage or service-quality record for: its leaving measures are not worked out. It reads only.")
    def get_line_leaving_measures_as_measured(line_id: str = lin_p):
        ln = line_or_404(line_id)
        if ln not in measured_lines():
            raise not_found("leaving measures for the line", ln["id"], "The customer system holds the line, and it keeps no usage "
                            "record and no service-quality record for it, so its leaving measures are not worked out.")
        added = whole(ln, with_records=True)["added_by_the_operator"]
        return {"line_id": ln["id"], "operator_date": iso(), "measures": added["measures"], "measures_met": added["measures_met"],
                "records_behind_the_measures": added["records_behind_the_measures"]}

    # ------------------------------------------------------------ the retention lists
    @reg(app, "post", "/retention-lists", "save_retention_list", "Save a retention list for the retention team (draft)",
         "Save a retention list as a draft for the retention team. The body holds the segment (consumer or business) and one "
         "entry for each line: the line's id, the reasons in one line, the one approved offer proposed by its id or a hyphen for "
         "none, the ids of other approved offers that also fit where there are any, and a mark (offer proposed, no contact, no "
         "offer fits, not a sign, disagree, recorded as vulnerable). Then the proposal, the next step for the retention team as one of the fixed lines, and an optional "
         "summary. This is a draft: stored for the segment with who wrote it, a time and a version number, with earlier "
         "versions kept. It changes nothing else: no customer is contacted, no offer is sent or applied, and no line, account "
         "or customer record changes. The retention team decides who is contacted and with what, with its own tools. Refused "
         "with 409, and nothing saved, in four cases: an entry names an offer the catalogue does not hold; an entry proposes an "
         "offer for a customer whose marketing contact is not allowed; an entry for a customer recorded as vulnerable is not "
         "marked recorded as vulnerable or proposes an offer; an entry marked recorded as vulnerable is for a customer the "
         "customer record does not record as vulnerable. The refusal names the lines, the customers and the offers. A line the "
         "system does not hold answers 404 with the id written out, and nothing is saved. The system checks those points and "
         "nothing else: it does not check a reason, any other mark or whether an offer's conditions are met. The answer says how many "
         "lines of the system's list for the segment have an entry and names those that have none. With line_id, the entry of "
         "one line asked for by its id: the body holds exactly one entry, for that line, and the draft is kept apart from the "
         "segment's retention list, with versions of its own for that line; the answer then counts nothing against the "
         "segment's list. Refused with 409, and nothing saved, when a body with line_id holds another entry.")
    def save_retention_list(body: RetentionList):
        seg = _segment(body.segment)
        if seg not in SEGMENTS:
            raise conflict(f"The customer system keeps two segments, consumer and business. It holds no segment named "
                           f"{' '.join(body.segment.split())}. Nothing was saved.")
        entries = []
        for e in body.entries:
            lid = e.line_id.strip().upper()
            ln = d()["cu_lines"].get(lid)
            if ln is None:
                raise not_found("line", e.line_id, "The customer system holds no line with that id. Nothing was saved.")
            cus = d()["cu_customers"][d()["cu_accounts"][ln["account_id"]]["customer_id"]]
            entries.append({"line_id": lid, "customer_id": cus["id"], "reasons": e.reasons, "offer": _one_offer(e.offer),
                            "offers_also_fitting": list(e.offers_also_fitting or []), "mark": e.mark})
        held = d().get("ca_offers", {})
        unknown = [f"{o} (on {e['line_id']})" for e in entries
                   for o in ([e["offer"]] if e["offer"] != NO_OFFER else []) + e["offers_also_fitting"] if o not in held]
        if unknown:
            known = (f"It holds {', '.join(sorted(held))}." if held else "It holds no approved offer at present.")
            raise conflict(f"The catalogue does not hold {_n(len(unknown), 'offer')} named in the list: {'; '.join(unknown)}. "
                           f"{known} Only an approved offer may be proposed. Nothing was saved.")
        barred = [f"{e['line_id']} (customer {e['customer_id']}, offer {e['offer']})" for e in entries
                  if e["offer"] != NO_OFFER and not d()["cu_customers"][e["customer_id"]].get("marketing_contact")]
        if barred:
            raise conflict("Marketing contact is not allowed for the customer of " + _n(len(barred), "entry", "entries")
                           + " that proposes an offer: " + "; ".join(barred) + ". A customer who may not be contacted for "
                           "marketing is listed with no offer. Nothing was saved.")
        left_off = [f"{e['line_id']} (customer {e['customer_id']}, marked {e['mark']}, offer {e['offer']})" for e in entries
                    if is_vulnerable(d()["cu_customers"][e["customer_id"]]) and (e["mark"] != VULNERABLE or e["offer"] != NO_OFFER)]
        if left_off:
            raise conflict("The customer record says the customer of " + _n(len(left_off), "entry", "entries") + " is recorded "
                           "as vulnerable, and the entry is not marked recorded as vulnerable with no offer: " + "; ".join(left_off)
                           + ". A line of a customer recorded as vulnerable is marked recorded as vulnerable, with no offer. "
                           "Nothing was saved.")
        put_on = [f"{e['line_id']} (customer {e['customer_id']})" for e in entries
                  if e["mark"] == VULNERABLE and not is_vulnerable(d()["cu_customers"][e["customer_id"]])]
        if put_on:
            raise conflict("The customer record does not record the customer as vulnerable for " + _n(len(put_on), "entry", "entries")
                           + " marked recorded as vulnerable: " + "; ".join(put_on) + ". Only the operator's own record "
                           "says a customer is recorded as vulnerable. Nothing was saved.")
        one = " ".join(str(body.line_id or "").split()).upper()
        if one:
            if [e["line_id"] for e in entries] != [one]:
                raise conflict(f"A save for one line holds one entry, for {one} alone. This body holds "
                               f"{_n(len(entries), 'entry', 'entries')}, for {', '.join(e['line_id'] for e in entries)}. "
                               "Nothing was saved.")
            own = segment_of(d()["cu_lines"][one])
            holder = d().setdefault("cu_lv_retention_rows", {}).setdefault(one, {"line_id": one, "drafts": []})
            v = st.add_draft(holder, "drafts", {"line_id": one, "segment": own, "entries": entries, "proposal": body.proposal,
                                                "summary": body.summary}, body.drafted_by)
            return {"applied": True, "kind": "draft", "line_id": one, "segment": own, "draft": v,
                    "lines_of_the_list_with_no_entry": [], "entries_for_lines_not_on_the_list": [],
                    "sentence": f"The entry of {one} is kept apart from the {own} segment's retention list.",
                    "message": (f"The retention entry of {one}, version {v['version']}, is saved as a draft, kept apart from the "
                                f"{own} segment's retention list. No customer was contacted, no offer was sent and no record was "
                                "changed.")}
        listed = [item["line"]["id"] for item in on_the_list(seg)[0]]
        named = {e["line_id"] for e in entries}
        without = [lid for lid in listed if lid not in named]
        outside = sorted(named - set(listed))
        holder = d()["cu_lv_retention_lists"][seg]
        v = st.add_draft(holder, "list_drafts", {"segment": seg, "entries": entries, "proposal": body.proposal,
                                                 "summary": body.summary}, body.drafted_by)
        cover = (f"The system's {seg} list holds {_n(len(listed), 'line')}, and {len(listed) - len(without):,} of them "
                 f"{'has' if len(listed) - len(without) == 1 else 'have'} an entry in this draft.")
        if outside:
            cover += f" Not on the system's {seg} list: {', '.join(outside)}."
        return {"applied": True, "kind": "draft", "segment": seg, "draft": v,
                "lines_of_the_list_with_no_entry": without, "entries_for_lines_not_on_the_list": outside, "sentence": cover,
                "message": (f"Retention list version {v['version']} for the {seg} segment is saved as a draft, with "
                            f"{_n(len(entries), 'entry', 'entries')}. No customer was contacted, no offer was sent and no "
                            "record was changed.")}

    @reg(app, "get", "/retention-lists", "list_retention_lists", "List the saved retention lists",
         "Read the retention lists saved as drafts, oldest first within each segment, each with its segment, its version "
         "number, who wrote it and when, its entries (the line, the customer, the reasons, the offer proposed or a hyphen, the "
         "other offers named as also fitting, the mark), the proposal and the summary. One filter, optional: the segment, "
         "consumer or business. A saved list is somebody's draft for the retention team. It is not a fact of a line, an account "
         "or a customer, it is not part of their reads, and it does not say that anybody was contacted. With nothing saved the "
         "list is empty and a sentence says so. With line_id: only the entries saved for that one line alone, kept apart from "
         "the segment's lists, oldest first, and no list of a segment. A line the system does not hold answers 404. It reads only.")
    def list_retention_lists(
            segment: str | None = Query(None, description="Only the lists of this segment: consumer or business. Leave empty for both."),
            line_id: str | None = Query(None, description="The id of one line, for example LIN-1325: only the entries saved for that "
                                                          "line alone. Leave empty for the segments' retention lists.")):
        if (line_id or "").strip():
            lid = line_id.strip().upper()
            if lid not in d()["cu_lines"]:
                raise not_found("line", line_id, "The customer system holds no line with that id.")
            kept = list(d().get("cu_lv_retention_rows", {}).get(lid, {}).get("drafts", []))
            return listing(kept, line_id=lid,
                           sentence=(f"Saved retention entries of {lid}: {len(kept)}." if kept else
                                     f"No retention entry is saved for {lid}.") + " Only the entries saved for that line alone "
                                     "were asked for.")
        seg = _segment(segment) if (segment or "").strip() else None
        if seg is not None and seg not in SEGMENTS:
            return listing([], segment=" ".join(str(segment).split()),
                           sentence=(f"The customer system keeps two segments, consumer and business. It holds no segment named "
                                     f"{' '.join(str(segment).split())}, so no retention list is listed."))
        items = [v for name in SEGMENTS if seg in (None, name) for v in d()["cu_lv_retention_lists"][name].get("list_drafts", [])]
        where = f" for the {seg} segment" if seg else ""
        return listing(items, segment=seg or "consumer and business",
                       sentence=(f"Saved retention lists{where}: {len(items)}." if items else f"No retention list is saved{where}."))
