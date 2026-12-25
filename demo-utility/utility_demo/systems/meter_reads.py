"""Meter data, part 2: the reads, and the exceptions the validation run held back, grouped in batches.

One change is made in the name of a member of staff: the outcome of an exception, which turns on the same measure the read
of the batch gives. `register(app, ctx)` adds these operations to the meter system's app."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from . import decisions

DRAFTS = "review_drafts"
ACTION = Literal["accept the read", "estimate", "send a reader", "meter check", "records disagree"]
REVIEW_PROPOSAL = Literal["for the meter data team, every exception has an action",
                          "for the meter data team, a record to settle first"]
ACCEPTED, ESTIMATED = "accepted after review", "estimated after review"
NO_USE_READS = 3  # AU-9: a third read in a row with no use is not accepted
# The outcomes, in the words of the proposed actions of a review: what the exception's decision then says.
OUTCOMES = {"accept the read": "read accepted", "estimate": "read estimated", "send a reader": "meter reader sent",
            "meter check": "meter check ordered"}
HIGH_TIMES = 3.0  # the high-read rule: more than 3 times the daily average


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").replace("-", " ").split())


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


def _plural(n, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


def _unit(unit: str, n=2) -> str:
    return unit if unit == "kWh" or n == 1 else unit + "s"


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class ReviewRow(ForgivingModel):
    exception_id: str = Field(..., min_length=1, description="The exception the row is about, for example RX-6101. It must be one "
                                                             "of the batch's exceptions.")
    meter_id: str = Field("-", description="The meter as the read names it, for example MTR-5101. A hyphen when none is named.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the figures as the system gave them. Where nothing was found, say so in plain "
        "words, for example: no work order on the meter."))
    source: str = Field("-", description="The ids the facts come from: the read, the meter, the work order, the account. A hyphen "
                                         "when there is none.")
    proposed_action: ACTION = Field(..., description=(
        "accept the read: the records explain the read. estimate: no read can be used and one must be estimated. send a reader: "
        "the read needs to be seen on site. meter check: the meter itself may not be recording. records disagree: two records "
        "say different things and a person must settle which stands."))


class ReadExceptionReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each exception of the batch, in the order of the table.")
    proposal: REVIEW_PROPOSAL = Field(..., description=(
        "for the meter data team, every exception has an action: no row is records disagree. for the meter data team, a record "
        "to settle first: a row is records disagree. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the meter data team. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, REVIEW_PROPOSAL.__args__)


class ReadExceptionOutcome(decisions.ChangeRequest):
    outcome: Literal["accept the read", "estimate", "send a reader", "meter check"] = Field(..., description=(
        "accept the read: the read stands. estimate: the read has no value and the system works one out from the last actual read "
        "and the daily average. send a reader: a meter reader visits, and the read stays held back. meter check: the meter is "
        "checked, and the read stays held back."))
    reason: str = Field(..., description="Why this is the outcome, in one or two sentences. Required.")
    settled_by: str = decisions.staff_field("the meter data analyst who settles the exception", "meter")
    draft_version: int | None = Field(None, ge=1, description=(
        "The version of the saved review of the exception's batch this rests on, as the save returned it. Leave empty when it "
        "rests on none."))
    note: str | None = Field(None, description="A short note kept with the outcome. May be left out.")


def register(app: FastAPI, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    batch_p = Path(..., description="The batch's id, for example RXB-611.")

    def batch_or_404(bid: str) -> dict:
        b = d().get("md_exception_batches", {}).get(bid.strip().upper())
        if b is None:
            raise not_found("read exception batch", bid, "The meter system holds no read exception batch with that id. Nothing "
                                                         "else was looked up and nothing was saved.")
        return b

    def received(b: dict) -> dict:
        return {**{k: v for k, v in b.items() if k != DRAFTS},
                "drafts_on_file": {"read_exception_reviews": len(b.get(DRAFTS, []))}}

    def value_text(r: dict) -> str:
        """A read with no value is written as such: it is never a read of zero."""
        return "no value" if r["value"] is None else f"{r['value']:,} {_unit(r['unit'], r['value'])}"

    def described(r: dict) -> dict:
        verb = "recorded" if r["value"] is None else "read"
        return {**r, "sentence": f"{r['id']}: {r['meter_id']} on {r['usage_point_id']} {verb} {value_text(r)} on "
                                 f"{long_date(r['read_on'])}, {r['kind']}, {r['source']}, {r['status']}."}

    def reads_of(meter: str | None = None, up: str | None = None) -> list[dict]:
        return sorted((r for r in d().get("md_reads", {}).values()
                       if (meter is None or r["meter_id"] == meter) and (up is None or r["usage_point_id"] == up)),
                      key=lambda r: (r["read_on"], r["id"]))

    # ------------------------------------------------------------ the measures of one read
    def daily_average(meter: str, before: str) -> dict | None:
        start = (date.fromisoformat(before) - timedelta(days=365)).isoformat()
        actual = [r for r in reads_of(meter) if r["kind"] == "actual" and start <= r["read_on"] < before
                  and r["status"] != "held back by validation"]
        if len(actual) < 2 or days_between(actual[0]["read_on"], actual[-1]["read_on"]) <= 0:
            return None
        days = days_between(actual[0]["read_on"], actual[-1]["read_on"])
        use = actual[-1]["value"] - actual[0]["value"]
        return {"from_read_id": actual[0]["id"], "to_read_id": actual[-1]["id"], "from": actual[0]["read_on"],
                "to": actual[-1]["read_on"], "days": days, "use": use, "per_day": round(use / days, 2)}

    def step(r: dict, before: dict | None, avg: dict | None) -> dict | None:
        if before is None or before["meter_id"] != r["meter_id"] or r["value"] is None or before["value"] is None:
            return None
        days = days_between(before["read_on"], r["read_on"])
        use = r["value"] - before["value"]
        per_day = round(use / days, 2) if days else None
        times = round(per_day / avg["per_day"], 1) if avg and avg["per_day"] and per_day is not None else None
        return {"from_read_id": before["id"], "from_kind": before["kind"], "days": days, "use": use, "per_day": per_day,
                "times_the_daily_average": times}

    def measure(x: dict) -> dict:
        now = d().get("md_reads", {}).get(x["read_id"], {})
        r = {**now, **now.get("as_recorded", {})}  # an exception is measured on the read as it was held back
        if not r:
            return {"read": None, "what_the_records_show": [f"The meter system holds no read {x['read_id']}: cannot be told."],
                    "records_disagree": False}
        up, meter, unit = r["usage_point_id"], r["meter_id"], r["unit"]
        u = lambda n: _unit(unit, n)  # noqa: E731
        earlier = [e for e in reads_of(up=up) if e["read_on"] < r["read_on"] and e["status"] != "held back by validation"]
        same_meter = [e for e in earlier if e["meter_id"] == meter]
        avg = daily_average(meter, r["read_on"])
        since_before = step(r, same_meter[-1] if same_meter else None, avg)
        last_actual = next((e for e in reversed(same_meter) if e["kind"] == "actual"), None)
        since_actual = step(r, last_actual, avg) if last_actual else None
        estimated_since = [e for e in same_meter if last_actual and e["read_on"] > last_actual["read_on"] and e["kind"] == "estimated"]
        rows_before = []
        for i, e in enumerate(reversed(earlier[-4:])):
            prev = [p for p in earlier if p["read_on"] < e["read_on"] and p["meter_id"] == e["meter_id"]]
            s = step(e, prev[-1] if prev else None, avg)
            rows_before.append({"id": e["id"], "meter_id": e["meter_id"], "read_on": e["read_on"], "read_on_written": long_date(e["read_on"]),
                                "value": e["value"], "kind": e["kind"], "source": e["source"],
                                "use_since_the_read_before": s["use"] if s else None, "days": s["days"] if s else None,
                                "per_day": s["per_day"] if s else None})
        run = 0
        chain = same_meter + [r]
        for a, b in zip(reversed(chain[:-1]), reversed(chain)):
            if a["value"] is not None and b["value"] is not None and b["value"] - a["value"] == 0:
                run += 1
            else:
                break
        meters = d().get("md_meters", {})
        meter_held = meter in meters
        installed = sorted(m["id"] for m in meters.values() if m.get("usage_point_id") == up)
        wos = []
        for w in d().get("am_work_orders", {}).values():
            names = {w.get("asset_id"), w.get("meter_removed"), w.get("meter_fitted")}
            if w.get("usage_point_id") == up or meter in names or set(installed) & names:
                wos.append({"id": w.get("id"), "work": w.get("work"), "status": w.get("status"),
                            "completed_on": w.get("completed_at", "")[:10] if w.get("completed_at") else None,
                            "usage_point_id": w.get("usage_point_id"), "meter_removed": w.get("meter_removed"),
                            "meter_fitted": w.get("meter_fitted")})
        wos.sort(key=lambda w: w["id"] or "")
        accounts = sorted(({"id": a.get("id"), "customer_id": a.get("customer_id"), "status": a.get("status"),
                            "moved_in_on": a.get("moved_in_on"), "moved_out_on": a.get("moved_out_on")}
                           for a in d().get("cu_accounts", {}).values() if up in a.get("usage_point_ids", [])),
                          key=lambda a: a["moved_in_on"] or "")

        said = []
        flags = {"reads_before_explain_it": None, "lower_than_the_last_actual_read_by": None, "reads_in_a_row_with_no_use": run,
                 "meter_held_in_the_meter_system": meter_held, "meters_the_meter_system_holds_on_the_usage_point": installed,
                 "no_read_can_be_used": False}
        head = (f"{x['id']}: {meter} on {up} {'recorded' if r['value'] is None else 'read'} {value_text(r)} on "
                f"{long_date(r['read_on'])}" + ("" if r["value"] is None else f", {r['kind']}") + f", from {r['source']}. Held back "
                f"under the rule: {x['rule']}.")
        said.append(head)
        if r["value"] is None:
            later = [e for e in reads_of(meter) if e["read_on"] > r["read_on"] and e["value"] is not None
                     and e["status"] != "held back by validation"]
            flags["no_read_can_be_used"] = not later
            said.append(f"The note on the read: {r['note']}")
            if later:
                said.append(f"A later read can stand in its place: {later[0]['id']}, {value_text(later[0])} on "
                            f"{long_date(later[0]['read_on'])}.")
            else:
                said.append(f"The meter system holds no later read of {meter} that could stand in its place: no read for "
                            f"{long_date(r['read_on'])} can be used.")
            if last_actual:
                said.append(f"The last actual read is {value_text(last_actual)} on {long_date(last_actual['read_on'])} "
                            f"({last_actual['id']}).")
            said.append(avg_text_of(meter, avg, u))
        avg_text = (f"The daily average of {meter} is {avg['per_day']} {u(2)} a day, between its actual reads of "
                    f"{long_date(avg['from'])} and {long_date(avg['to'])}." if avg else
                    f"The daily average of {meter} cannot be told: the meter system holds fewer than two actual reads of it in "
                    "the 12 months before the read.")
        if x["rule"] == "high read" and since_before:
            said.append(f"Since the read before ({since_before['from_kind']}): {since_before['use']:,} {u(since_before['use'])} in "
                        f"{since_before['days']} days, {since_before['per_day']} {u(2)} a day, {since_before['times_the_daily_average']} "
                        f"times the daily average.")
            said.append(avg_text)
            if estimated_since and since_actual:
                span = days_between(last_actual["read_on"], estimated_since[-1]["read_on"])
                per = round((estimated_since[-1]["value"] - last_actual["value"]) / span, 2) if span else None
                said.append(f"The {_plural(len(estimated_since), 'read', 'reads')} before it since the last actual read of "
                            f"{long_date(last_actual['read_on'])} ({last_actual['id']}) {'was' if len(estimated_since) == 1 else 'were'} "
                            f"estimated, at {per} {u(2)} a day.")
                explains = since_actual["times_the_daily_average"] is not None and since_actual["times_the_daily_average"] <= HIGH_TIMES
                flags["reads_before_explain_it"] = explains
                said.append(f"Measured from that actual read: {since_actual['use']:,} {u(since_actual['use'])} in {since_actual['days']} "
                            f"days, {since_actual['per_day']} {u(2)} a day, {since_actual['times_the_daily_average']} times the daily average. "
                            + ("Measured that way the read is not above the 3 times of the rule: the estimated reads before it "
                               "explain the high read." if explains else
                               "Measured that way the read is still above the 3 times of the rule."))
            else:
                flags["reads_before_explain_it"] = False
                said.append("The reads before it are actual, so they do not explain the high read.")
        if last_actual and r["value"] is not None and r["value"] < last_actual["value"]:
            diff = last_actual["value"] - r["value"]
            flags["lower_than_the_last_actual_read_by"] = diff
            said.append(f"The read is {diff:,} {u(diff)} lower than the last actual read, {last_actual['value']:,} on "
                        f"{long_date(last_actual['read_on'])} ({last_actual['id']}). A meter's reads do not go down.")
        if run >= 1 and x["rule"] == "no use on three reads in a row":
            first = chain[-run - 1]
            said.append(f"No use on {_plural(run, 'read', 'reads')} in a row: the read is {r['value']:,}, as it has been since "
                        f"{long_date(first['read_on'])} ({first['id']}), {days_between(first['read_on'], r['read_on'])} days.")
        for a in accounts:
            if a["moved_in_on"] and run and a["moved_in_on"] >= chain[-run - 1]["read_on"]:
                said.append(f"{a['id']} records a move-in on {long_date(a['moved_in_on'])}: "
                            f"{days_between(a['moved_in_on'], r['read_on'])} days to this read, with no use recorded since.")
            elif a["moved_in_on"] and 0 <= days_between(a["moved_in_on"], r["read_on"]) <= 365:
                said.append(f"{a['id']} records a move-in on {long_date(a['moved_in_on'])}.")
            if a["moved_out_on"]:
                said.append(f"{a['id']} records a move-out on {long_date(a['moved_out_on'])}." +
                            ("" if any(o["status"] == "open" for o in accounts) else f" No account is open on {up} since."))
        if not accounts and d().get("cu_accounts"):
            said.append(f"The customer system holds no account on {up}.")
        disagree = False
        if not meter_held:
            disagree = True
            said.append(f"The read names {meter}. The meter system holds no meter {meter}; on {up} it holds "
                        f"{_join(installed)}.")
            for w in wos:
                if w["meter_fitted"] == meter or w["meter_removed"] in installed:
                    said.append(f"{w['id']} records meter {w['meter_removed']} removed and meter {w['meter_fitted']} fitted at "
                                f"{w['usage_point_id']}, completed on {long_date(w['completed_on'])}.")
            said.append(f"The read names {meter}, the meter system holds {_join(installed)} on {up}"
                        + (f", and {_join(w['id'] for w in wos)} records the exchange" if wos else "")
                        + ": the records disagree, and each stands after its id.")
        elif wos:
            said.append("Work orders on the meter or the usage point: " + "; ".join(f"{w['id']}, {w['work']}, {w['status']}"
                                                                                     for w in wos) + ".")
        else:
            said.append(f"No work order names {meter} or {up}.")
        if "as_recorded" in now:
            said.append(f"The read was estimated after review: {value_text(now)}. {now['note']}")
        return {"read": described(now), "meter": meters.get(meter), "usage_point": d().get("nw_usage_points", {}).get(up, {}),
                "reads_before": rows_before, "daily_average": avg, "use_since_the_read_before": since_before,
                "last_actual_read_before": ({"id": last_actual["id"], "read_on": last_actual["read_on"], "value": last_actual["value"]}
                                            if last_actual else None),
                "use_since_the_last_actual_read": since_actual,
                "estimated_reads_since_the_last_actual_read": [e["id"] for e in estimated_since],
                "work_orders": wos, "accounts_on_the_usage_point": accounts, **flags, "records_disagree": disagree,
                "what_the_records_show": said}

    def avg_text_of(meter: str, avg: dict | None, u) -> str:
        return (f"The daily average of {meter} is {avg['per_day']} {u(2)} a day, between its actual reads of "
                f"{long_date(avg['from'])} and {long_date(avg['to'])}." if avg else
                f"The daily average of {meter} cannot be told: the meter system holds fewer than two actual reads of it in "
                "the 12 months before the read.")

    def whole(b: dict) -> dict:
        xs = [d().get("md_exceptions", {}).get(i) for i in b["exception_ids"]]
        items = []
        for x in xs:
            if x is None:
                continue
            items.append({**x, "added_by_the_utility": measure(x)})
        disagree = [x["id"] for x in items if x["added_by_the_utility"]["records_disagree"]]
        return {**received(b), "exceptions": items, "added_by_the_utility": {
            "created_written_out": long_time(b["created_at"]), "reads_of_written_out": long_date(b["reads_of"]),
            "exception_count": len(items),
            "by_rule": {rule: sum(1 for x in items if x["rule"] == rule) for rule in b.get("validation_rules", {})},
            "exceptions_where_records_disagree": disagree,
            "sentence": (f"{b['id']}, {b['status']}: {_plural(len(items), 'exception', 'exceptions')} from the reads of {long_date(b['reads_of'])}. "
                         + (f"Records disagree on {_join(disagree)}." if disagree else "No exception has records that disagree."))}}

    # ------------------------------------------------------------ what an outcome must meet
    def why_not_accepted(found: dict) -> str:
        """Why the read of an exception is not accepted, in the sentences the read of the batch gives. Empty when it may be."""
        said, r = found["what_the_records_show"], found["read"]
        au9 = f"{decisions.rule(st, 'AU-9')['text']} (AU-9)"
        if found["records_disagree"]:
            return f"{said[-1]} A read is not accepted while the records disagree on its meter."
        if r["value"] is None:
            return f"{said[0]} There is no value to accept."
        if found["lower_than_the_last_actual_read_by"]:
            return f"{next(s for s in said if 'lower than the last actual read, ' in s)} {au9}"
        if found["reads_in_a_row_with_no_use"] >= NO_USE_READS:
            since = next((s for s in said if s.startswith("No use on ")), f"No use on {found['reads_in_a_row_with_no_use']} reads in a row.")
            return f"{since} {au9}"
        return ""

    def estimate_of(x: dict, found: dict) -> tuple[int, str]:
        """The estimate for a read with no value and the sentence that says how it is made, or a refusal."""
        r, last, avg = found["read"], found["last_actual_read_before"], found["daily_average"]
        if r["value"] is not None:
            raise decisions.refused(409, f"{x['id']} cannot be settled with an estimate. {r['sentence']} A read is estimated only when "
                                         "it has no value.")
        if not found["no_read_can_be_used"]:
            later = next(s for s in found["what_the_records_show"] if s.startswith("A later read can stand in its place"))
            raise decisions.refused(409, f"{x['id']} cannot be settled with an estimate. {later}")
        if last is None or avg is None:
            raise decisions.refused(409, f"{x['id']} cannot be settled with an estimate. An estimate is made from the last actual read "
                                         f"and the daily average, and the meter system cannot give both for {r['meter_id']}.")
        days = days_between(last["read_on"], r["read_on"])
        value = last["value"] + int(avg["per_day"] * days + 0.5)
        return value, (f"Estimated as the last actual read, {last['value']:,} on {long_date(last['read_on'])} ({last['id']}), and "
                       f"{days} days at the daily average of {avg['per_day']} {_unit(r['unit'])} a day.")

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/reads", "list_meter_reads", "List meter reads",
         "List the reads the meter system holds, by meter and then oldest first. Each read gives its id, the meter as the read "
         "names it, the usage point, the service, the date read, the value with its unit (kWh, or cubic metres for water and "
         "gas), its kind (actual, estimated, or no value: a read day on which no value was to be had, its value empty and never zero), its source (the head-end system, a meter reader, estimated by the billing "
         "system, or worked out by the meter system), its status (validated; held back by validation; accepted after review; "
         "estimated after review), a note and a sentence. A read estimated after review also holds as_recorded, the read as it was "
         "held back. Four filters, "
         "all optional: a meter id, a usage point id, a kind and a status. With no filter every read is listed. A list that "
         "finds nothing answers 200 with an empty list and a sentence; no read is not a read of zero. A bill of the customer "
         "system is made from two of these reads; the meter system does not read the bills. It reads only.")
    def list_meter_reads(
            meter_id: str | None = Query(None, description="Only reads that name this meter, for example MTR-5103."),
            usage_point_id: str | None = Query(None, description="Only reads at this usage point, for example UP-4116."),
            kind: str | None = Query(None, description="Only reads of this kind: actual, estimated or no value."),
            status: str | None = Query(None, description="Only reads with this status: validated, held back by validation, "
                                                         "accepted after review or estimated after review.")):
        mid, up, k, s = (meter_id or "").strip().upper(), (usage_point_id or "").strip().upper(), _flat(kind or ""), _flat(status or "")
        items = [described(r) for r in sorted(d().get("md_reads", {}).values(), key=lambda r: (r["meter_id"], r["read_on"]))
                 if (not mid or r["meter_id"] == mid) and (not up or r["usage_point_id"] == up)
                 and (not k or r["kind"] == k) and (not s or _flat(r["status"]) == s)]
        looked = "; ".join(x for x in (f"meter {mid}" if mid else "", f"usage point {up}" if up else "", f"kind {k}" if k else "",
                                       f"status {s}" if s else "") if x) or "every read"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The meter system holds no read that matches."))

    @reg(app, "get", "/read-exception-batches", "list_read_exception_batches", "List the read exception batches",
         "List the batches of read exceptions the validation run raised: id, when the run made it, the date of the reads it "
         "checked, the number of reads checked, its status (awaiting review or settled) and the ids of its exceptions. It holds "
         "no measure and no saved review: drafts_on_file only counts the reviews. It reads only.")
    def list_read_exception_batches():
        items = [received(b) for b in sorted(d().get("md_exception_batches", {}).values(), key=lambda b: b["id"])]
        return listing(items, sentence=f"Read exception batches listed: {len(items)}.")

    @reg(app, "get", "/read-exception-batches/{batch_id}", "get_read_exception_batch",
         "Get one batch of read exceptions with each exception worked out",
         "Read one batch of read exceptions, whole, in one call. First the batch as the validation run raised it: id, when it "
         "was made, the date of the reads checked, the number of reads checked, status, the validation rules in its words "
         "(high read: more than 3 times the daily average, exactly 3 times is not high; lower than the last actual read; no use "
         "on three reads in a row; meter not on the usage point; no value read). Then exceptions, each as raised: id, the read, the meter as "
         "the read names it, the usage point, the rule it failed, its status (held back or settled) and, once settled, the outcome "
         "a person recorded. The measures are those of the read as it was held back, and an outcome does not change them. "
         "Under each exception's added_by_the_utility, what the system worked out: the read; the meter as the meter system "
         "holds it (empty when it holds none); the usage point from the network model; reads_before, the four reads before it "
         "at the usage point, newest first, each with its kind, its use since the read before and its days; the daily average "
         "(use per day between the first and last actual reads of the 12 months before the read); the use since the read "
         "before and the times the daily average; the last actual read before it and the use since it, with the times the "
         "daily average; the estimated reads since that actual read; reads_before_explain_it (true when the reads before it "
         "since the last actual read were estimated and, measured from that actual read, the use per day is 3 times the daily "
         "average or less; empty when the rule is not a high read); lower_than_the_last_actual_read_by; "
         "reads_in_a_row_with_no_use; no_read_can_be_used (true when the read holds no value, which is never a read of zero, and the "
         "meter system holds no later read of the meter that could stand in its place); whether the meter system holds the meter named, and which meters it holds on the usage "
         "point; the work orders of the assets system that name the meter or the usage point; the accounts of the customer "
         "system on the usage point with their move-in and move-out dates; records_disagree (true when the read names a meter "
         "the meter system does not hold on the usage point); and what_the_records_show, the sentences that say all this. The "
         "batch's own added_by_the_utility gives the count by rule and the exceptions where records disagree. The read accepts, "
         "estimates or edits no read and sends no one. Saved reviews are not part of this read: drafts_on_file only counts "
         "them. An id the system does not hold answers 404 with the id written out.")
    def get_read_exception_batch(batch_id: str = batch_p):
        return whole(batch_or_404(batch_id))

    @reg(app, "get", "/read-exception-batches/{batch_id}/reviews", "list_read_exception_reviews",
         "List the reviews saved on a read exception batch",
         "Read every review saved on one batch, oldest first, each with its version number, who wrote it and when, its rows "
         "(exception, meter, what the records show, source, proposed action), its proposal and its summary. A saved review is "
         "a proposal for the meter data team, not a fact of the batch. With no review saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_read_exception_reviews(batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        items = b.get(DRAFTS, [])
        return listing(items, batch_id=b["id"], sentence=(f"{_plural(len(items), 'saved review', 'saved reviews')} on {b['id']}." if items
                                                          else f"No review is saved on {b['id']}."))

    @reg(app, "post", "/read-exception-batches/{batch_id}/reviews", "save_read_exception_review",
         "Save a review of a read exception batch for the meter data team (draft)",
         "Save the review of one batch: one row for each exception, each with the meter, what the records show, the source and "
         "a proposed action (accept the read, estimate, send a reader, meter check, records disagree), then the proposal (for "
         "the meter data team, every exception has an action; for the meter data team, a record to settle first) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. "
         "It changes nothing else: no read is accepted, estimated or edited, the status of the batch and of each exception stays "
         "as it was, and no one is sent. Refused with 422, and nothing saved, when a proposed action or the proposal is not one "
         "of the words above, no row is sent, a row names an exception that is not in the batch, or a row names a meter "
         "that the system does not hold and no read of the batch names (a hyphen stands for none). An id the system does not hold answers 404 and nothing is saved.")
    def save_read_exception_review(body: ReadExceptionReview, batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        rows = [r.model_dump() for r in body.rows]
        for r in rows:
            r["exception_id"], r["meter_id"] = r["exception_id"].strip().upper(), r["meter_id"].strip().upper() or "-"
        stray = [r["exception_id"] for r in rows if r["exception_id"] not in b["exception_ids"]]
        if stray:
            raise HTTPException(422, f"The request is not valid. {_join(stray)} {'is' if len(stray) == 1 else 'are'} not in "
                                     f"{b['id']}, whose exceptions are {_join(b['exception_ids'])}. Nothing was saved.")
        known = {"-", *d()["md_meters"], *(d()["md_exceptions"][x]["meter_id"] for x in b["exception_ids"])}
        unknown = list(dict.fromkeys(r["meter_id"] for r in rows if r["meter_id"] not in known))
        if unknown:
            raise HTTPException(422, f"The meter system holds no meter {_join(unknown)}, and no read of {b['id']} names it. A row names the "
                                     "meter as the read names it, or a hyphen. Nothing was saved.")
        v = st.add_draft(b, DRAFTS, {"batch_id": b["id"], "rows": rows, "proposal": body.proposal, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "batch_id": b["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {b['id']} as a draft. No read and no exception was changed."}

    @reg(app, "post", "/read-exceptions/{exception_id}/outcome", "settle_read_exception",
         "Settle a read exception (change)",
         "Record the outcome a meter data analyst gives one read exception (AU-9). This is a change, made by a person and never by an "
         "agent. accept the read: the read's status becomes accepted after review. estimate: the system works out a value, the last "
         "actual read and the days since at the daily average, and the read holds it as an estimated read with the status estimated "
         "after review; what was recorded is kept beside it. send a reader and meter check: the outcome says what was ordered, and "
         "the read stays held back by validation. The exception becomes settled and keeps the outcome with the reason, who settled "
         "it, the role, the utility date and the version of the saved review it rests on where one is given. When every exception of "
         "the batch is settled, the batch becomes settled. It raises no work order, changes no meter and no bill. A high read may be "
         "accepted whether or not the reads before it explain it: the reason says why. Refused, and nothing changed. With 404: the "
         "system does not hold the exception, or does not hold the staff id. With 422: the outcome is missing or is not one of the "
         "four; the reason or the staff id is missing or blank; or a field is unknown or of the wrong form. With 409: the member of "
         "staff is not a meter data analyst; the exception is already settled (AU-10); no saved review of the batch has the version "
         "given; the read is accepted while the records disagree on its meter, while it has no value, while it is lower than the last "
         "actual read, or while it is the third read in a row, or a later one, with no use (AU-9); or an estimate is asked for a "
         "read that has a value, or that a later read can stand in for, or for a meter with no last actual read or no daily average.")
    def settle_read_exception(body: ReadExceptionOutcome, exception_id: str = Path(..., description=(
            "The exception's id, for example RX-6199."))):
        with st.lock:
            xid = exception_id.strip().upper()
            x = d().get("md_exceptions", {}).get(xid)
            if x is None:
                raise decisions.refused(404, f"No read exception with id {xid}. The meter system holds no read exception with that id.")
            reason = decisions.needed(body.reason, f"{x['id']} is settled with a reason, and no reason is given.")
            who = decisions.holder(st, body.settled_by, ("meter data analyst",))
            if x["status"] == "settled":
                raise decisions.refused(409, f"{x['id']} is already settled, by {x['outcome']['decided_by']} on "
                                             f"{long_date(x['outcome']['decided_on'])}. A decision is made once (AU-10).")
            b = d()["md_exception_batches"][x["batch_id"]]
            review = decisions.saved_draft(b, DRAFTS, body.draft_version, "review")
            found, r = measure(x), d()["md_reads"][x["read_id"]]
            ordered = ""
            if body.outcome == "accept the read":
                against = why_not_accepted(found)
                if against:
                    raise decisions.refused(409, f"The read of {x['id']} cannot be accepted. {against}")
                r["status"] = ACCEPTED
                done = f"The read of {value_text(r)} was accepted."
            elif body.outcome == "estimate":
                value, how = estimate_of(x, found)
                r["as_recorded"] = {k: r[k] for k in ("value", "kind", "source", "status", "note")}
                r.update(value=value, kind="estimated", source="worked out by the meter system", status=ESTIMATED, note=how)
                done = f"The read was estimated at {value_text(r)}."
            else:
                ordered = f"a {'visit by a meter reader' if body.outcome == 'send a reader' else 'check of the meter'} at {x['usage_point_id']}"
                done = f"{ordered[0].upper() + ordered[1:]} was ordered, and the read stays held back."
            outcome = {"decided_on": who["on"], "decided_by": who["name"], "text": f"{done} {reason}", "decision": OUTCOMES[body.outcome],
                       "staff_id": who["staff_id"], "role": who["role"], "reason": reason}
            for name, value in (("ordered", ordered), ("note", decisions.written(body.note)),
                                ("review_version", review and review["version"])):
                if value:
                    outcome[name] = value
            x["status"], x["outcome"] = "settled", outcome
            left = [i for i in b["exception_ids"] if d()["md_exceptions"][i]["status"] != "settled"]
            if not left:
                b["status"] = "settled"
            st.save()
            return {"applied": True, "kind": "change", "exception_id": x["id"], "exception": x, "read": described(r),
                    "batch_id": b["id"], "batch_status": b["status"],
                    "message": f"{x['id']} is settled by {who['name']}, {who['role']}, on {long_date(who['on'])}. {done} "
                               + (f"{b['id']} still waits for {_join(left)}." if left else f"Every exception of {b['id']} is settled.")
                               + " No work order was raised and no bill was changed."}
