"""Assurance, part: security alerts, the log lines around each, and the past security incidents set beside them."""

from __future__ import annotations

import copy
import re
import typing
from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, model_validator

from ..common import ForgivingModel, conflict, listing, not_found, reg
from ..seed_assurance_security import FIREWALL, FLOW, LOG_ORDER, SIGN_IN, WINDOW_AFTER, WINDOW_BEFORE
from ..seed_common import clock, long_date, long_time, minutes_between
from ..seed_inventory import dependents, resource_view

CANNOT = "cannot be told"
MAX_SIMILAR = 3

MARKS = Literal["recorded", "like a past incident", "matches a planned scan", "missing", "disagree", "worth a look"]
# The proposals of a write-up: each names the security team's next step, or how soon to read the alert by the system's
# urgency mark, and is filled from the read of the alert. None says what the alert is.
SETTLE_ADDRESS = "settle which source address is right first, the logs give {addresses}"
SETTLE_GAP = "settle the gap of {minutes} minutes in {log} first, from {start} to {end}"
READ_SIGN_IN = "read the sign-in that succeeded at {clock} first, {alert} line {line}"
CONFIRM_SCAN = "confirm that the planned scan on the record of {incident} ran"
READ_BY_URGENCY = {"high": "read it first, the system marks its urgency high",
                   "medium": "read it after any alert marked high, the system marks its urgency medium",
                   "low": "read it after the alerts marked high or medium, the system marks its urgency low"}
WRITE_UP_PARTS = ("What the alert is", "What the records show", "Past incidents like it and what each turned out to be",
                  "What the records do not show")

MATCH_NOTE = ("The match of past incidents is the system's. A past incident is given when its kind is the kind of the alert. "
              "Those on a resource of the same role as the alarmed object come first, then the newest. At most three are "
              "given. A past incident of another kind is not given, also when it was on a resource of the same role. What a "
              "past incident turned out to be is the outcome of that incident. It is not a finding on this alert.")

URGENCY_MARKS = ("high", "medium", "low")
URGENCY_RULE = ("The urgency is the system's, by one fixed rule on two facts of the record: the alert's severity as the "
                "security monitor gave it, and the services that rest on the equipment with no second path. High: the "
                "severity is critical, or it is major and at least one service rests on the equipment with no second path. "
                "Medium: the severity is major, or it is minor and at least one service rests on the equipment with no "
                "second path. Low: every other alert. The urgency says how soon the security team may want to read the "
                "alert. It does not say what the alert is.")


def _letters(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


def _n(count: int, one: str, many: str | None = None) -> str:
    """A count with its word, in the singular for one: 1 gap, 2 gaps, 1,480 mobile lines."""
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _choices_of(annotation: Any) -> list:
    if typing.get_origin(annotation) is typing.Literal:
        return list(typing.get_args(annotation))
    found = []
    for arg in typing.get_args(annotation):
        found += _choices_of(arg)
    return found


class Loose(ForgivingModel):
    """A fixed choice is read by its letters and figures alone: capitals, spaces, commas, a closing full stop and a
    leading "Proposal:" make no difference. Anything else is refused."""

    @model_validator(mode="before")
    @classmethod
    def _read_a_choice_by_its_letters(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name, field in cls.model_fields.items():
            value = out.get(name)
            if not isinstance(value, str):
                continue
            choices = [x for x in _choices_of(field.annotation) if isinstance(x, str)]
            if not choices or value in choices:
                continue
            sent = _letters(value)
            hits = [x for x in choices if _letters(x) == sent or "proposal" + _letters(x) == sent]
            if len(hits) == 1:
                out[name] = hits[0]
        return out


class SecurityFinding(Loose):
    finding: str = Field(..., min_length=1, description="The finding in a few plain words, for example: failed sign-ins from "
                         "one address, or a gap in one log.")
    record_shows: str = Field("", description="What the record shows, with its figures, times and addresses as the system gave "
                                              "them. Leave empty when the finding is that a record is absent.")
    source: str = Field("", description="Where the finding comes from: the alert's id with a log line's number (for example "
                                        "'SEC-1901 line 3'), a reading, or a past incident's id. Several are separated by "
                                        "commas. Leave empty when no record exists.")
    mark: MARKS = Field(..., description="One of the six marks. recorded: a log line or a reading gives it. like a past "
                        "incident: a past incident the read of the alert gave is alike in kind. matches a planned scan: the "
                        "address, the day of the month and the hour are those a past incident's record gives for a planned "
                        "scan. missing: something the records do not hold, such as a gap in a log. disagree: two records "
                        "that say different things. worth a look: a point the security team should see first.")


class SecurityWriteup(Loose):
    findings: list[SecurityFinding] = Field(default_factory=list, description="One row for each finding. Leave the list empty "
                                            "only when nothing at all was found.")
    what_the_alert_is: str = Field(..., min_length=1, description="Part 1 of the write-up, 'What the alert is': the alert's id, "
                                   "its kind, when it was raised and on which resource, as the alert gives them. It names no "
                                   "cause. When little is recorded, it says what is recorded and that the rest is not.")
    what_the_records_show: str = Field(..., min_length=1, description="Part 2, 'What the records show': the figures, times and "
                                       "addresses as the system gave them, each with its log line or reading. Write 'The "
                                       "records hold no log line in the window.' when there is none.")
    past_incidents_like_it: str = Field("", description="Part 3, 'Past incidents like it and what each turned out to be': each "
                                        "past incident the read gave, by its id, with what it turned out to be and whether its "
                                        "source address is the same. Write 'The system gave no past incident like it.' when it "
                                        "gave none.")
    what_the_records_do_not_show: str = Field("", description="Part 4, 'What the records do not show': the gaps, what cannot be "
                                              "told, and what only the security team can confirm. Write 'Nothing further.' when "
                                              "there is nothing to add.")
    proposal: str = Field(..., min_length=1, description="The security team's next step, without the word Proposal, filled with "
                          "the ids and figures of the read of the alert. One of: settle which source address is right first, the "
                          "logs give 198.51.100.77 and 10.20.4.9 (where the logs disagree); settle the gap of 29 minutes in the "
                          "device's own sign-in log first, from 13:22 to 13:51; read the sign-in that succeeded at 03:14 first, "
                          "SEC-1905 line 41 (a sign-in from an address that had failed); confirm that the planned scan on the record "
                          "of PSI-27 ran (a past incident the read gave); or, by the system's urgency mark, read it first, the "
                          "system marks its urgency high; read it after any alert marked high, the system marks its urgency "
                          "medium; read it after the alerts marked high or medium, the system marks its urgency low. A proposal "
                          "never says what the alert is.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    reading: list[dict] | None = Field(None, description="Optional. What a reader of the log lines and of the past "
                                       "incidents' records found, each finding with the words of the records it rests on "
                                       "and their sources. Kept with the draft as it is sent. Left out, nothing is kept.")
    notes: str | None = Field(None, description="Optional. Words in a record aimed at an automated reader, reported and "
                              "followed in nothing. Kept with the draft as it is sent. Left out, nothing is kept.")


def _sources_in(value: Any) -> list[str]:
    """Every source a reading names, at any depth."""
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in ([v] if k == "source" and isinstance(v, str) else _sources_in(v))]
    if isinstance(value, list):
        return [s for v in value for s in _sources_in(v)]
    return []


def writeup_proposals(view: dict) -> list[str]:
    """Every proposal the read of an alert supports, each filled from that read: settle the two source addresses, only
    where the logs give different ones; settle each gap in a log; read each sign-in that succeeded from an address that
    had failed; confirm the planned scan of a past incident the read gave; and read it as soon as the urgency mark says."""
    out = []
    reads = view["readings"]
    if reads["addresses"].get("logs_give_the_same_source_address") == "no":
        given = []
        for b in reads["addresses"].get("by_log") or []:
            given += [x for x in b.get("source_addresses") or [] if x not in given]
        out.append(SETTLE_ADDRESS.format(addresses=" and ".join(given)))
    out += [SETTLE_GAP.format(minutes=gap["minutes"], log=item["log"], start=gap["from_clock"], end=gap["to_clock"])
            for item in view["log_coverage"].get("items") or [] for gap in item.get("gaps") or []]
    out += [READ_SIGN_IN.format(clock=x["clock"], alert=view["id"], line=x["line"])
            for x in reads["sign_ins"].get("succeeded_items") or [] if x.get("from_an_address_that_failed_before")]
    out += [CONFIRM_SCAN.format(incident=p["id"]) for p in view["similar_past_incidents"].get("items") or []]
    out.append(READ_BY_URGENCY[view["urgency_worked_out"]["mark"]])
    return out


def _shift(iso: str, minutes: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(minutes=minutes)).isoformat(timespec="minutes")


def _verb(log: str, verb: str) -> str:
    """The flow records give; the firewall log gives."""
    return verb if log.endswith("s") else verb + "s"


def _list_words(items: list) -> str:
    return ", ".join(items) if items else "none"


def register(app, ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    alert_p = Path(..., description="The security alert's id, for example SEC-1901.")

    def alert_or_404(alert_id: str) -> dict:
        a = d().get("as_sec_alerts", {}).get(alert_id.strip().upper())
        if a is None:
            raise not_found("security alert", alert_id.strip().upper(), "The assurance system holds no security alert with that id. Nothing "
                                                        "was read and nothing was saved.")
        return a

    def plain_alert(a: dict) -> dict:
        return {k: copy.deepcopy(v) for k, v in a.items() if k != "writeup_drafts"}

    def lines_of(a: dict, start: str, end: str) -> list:
        rows = [x for x in d().get("as_sec_log_lines", {}).values() if x["alert_id"] == a["id"] and start <= x["time"] <= end]
        return sorted(rows, key=lambda x: x["line"])

    def added(a: dict) -> dict:
        """What the operator adds to an alert: the names of the alarmed object, and the time written out."""
        rid = a["alarmedObject"]["id"]
        if rid in d().get("inv_resources", {}):
            r = resource_view(d(), rid)
            name, role, site, site_name, region = r["name"], r["role"], r["site_id"], r["site_name"], r["region"]
        else:
            name = role = site = site_name = region = None
        raised = a["alarmRaisedTime"]
        return {"alarmed_object_name": name, "alarmed_object_role": role, "site_id": site, "site_name": site_name,
                "region": region, "raised_written_out": long_time(raised), "raised_clock": clock(raised),
                "raised_on_day_of_the_month": int(raised[8:10])}

    def alert_view(a: dict) -> dict:
        extra = added(a)
        where = (f"{a['alarmedObject']['id']} ({extra['alarmed_object_name']}, {extra['alarmed_object_role']}, "
                 f"{extra['site_name']}, {extra['region']})" if extra["alarmed_object_name"] else
                 f"{a['alarmedObject']['id']}, which the inventory does not hold")
        extra["sentence"] = (f"{a['id']} was raised on {extra['raised_written_out']} on {where}. Its kind is '{a['kind']}', "
                             f"its severity {a['perceivedSeverity']} and its state {a['state']}. The kind says what was "
                             "measured. It does not say what the alert is.")
        return {**plain_alert(a), "added_by_the_operator": extra,
                "drafts_on_file": {"writeup_drafts": len(a.get("writeup_drafts", []))}}

    # ------------------------------------------------------------ the log lines
    def line_view(x: dict) -> dict:
        out = {k: copy.deepcopy(v) for k, v in x.items() if k != "alert_id"}
        out["clock"] = clock(x["time"])
        if "to" in x:
            out["to_clock"] = clock(x["to"])
        return out

    # ------------------------------------------------------------ what each log covers
    def coverage(a: dict, start: str, end: str, lines: list) -> dict:
        whole = minutes_between(start, end)
        items = []
        for log in LOG_ORDER:
            rec = d().get("as_sec_logs", {}).get(f"{a['id']} {log}")
            if rec is None:
                continue
            gaps, cursor = [], start
            for s in sorted(rec["marks_received"], key=lambda s: s["from"]):
                first, last = max(s["from"], start), min(s["to"], end)
                if first > last:
                    continue
                if first > cursor:
                    gaps.append((cursor, first))
                cursor = max(cursor, last)
            if cursor < end:
                gaps.append((cursor, end))
            gap_rows = [{"from": g[0], "to": g[1], "from_clock": clock(g[0]), "to_clock": clock(g[1]),
                         "minutes": minutes_between(g[0], g[1]),
                         "sentence": f"Nothing was received from {log} between {long_time(g[0])} and {clock(g[1])}: "
                                     f"{_n(minutes_between(g[0], g[1]), 'minute')}. No line and no mark."} for g in gaps]
            lost = sum(g["minutes"] for g in gap_rows)
            held = [x["line"] for x in lines if x["log"] == log]
            name = log[0].upper() + log[1:]
            if gap_rows:
                sentence = (f"{name} {_verb(log, 'cover')} {whole - lost} of the {whole} minutes of the window. {_n(len(gap_rows), 'gap')}: "
                            + "; ".join(f"from {g['from_clock']} to {g['to_clock']}, {_n(g['minutes'], 'minute')}" for g in gap_rows)
                            + ". What happened in those minutes cannot be told from it. The system gives no reason for a gap.")
            else:
                sentence = f"{name} {_verb(log, 'cover')} all {whole} minutes of the window. {'They have' if log.endswith('s') else 'It has'} no gap."
            sentence += (f" Lines from it in the window: {len(held)}." if held else
                         " No line came from it in the minutes covered.")
            items.append({"log": log, "what_it_holds": rec["what_it_holds"], "minutes_of_the_window": whole,
                          "minutes_covered": whole - lost, "complete": not gap_rows, "gap_count": len(gap_rows),
                          "gaps": gap_rows, "lines_in_the_window": len(held), "sentence": sentence})
        broken = [i["log"] for i in items if not i["complete"]]
        not_kept = [log for log in LOG_ORDER if log not in [i["log"] for i in items]]
        return {"worked_out_by": "the operator, from the marks each log sends to the log collection once a minute",
                "count": len(items), "items": items, "logs_with_a_gap": broken, "logs_not_kept_for_this_alert": not_kept,
                "sentence": ((f"Logs kept for {a['id']}: {_list_words([i['log'] for i in items])}. "
                              + (f"With a gap: {_list_words(broken)}." if broken else "Coverage is complete: no log has a gap.")
                              + (f" Not kept for this alert: {_list_words(not_kept)}." if not_kept else "")))}

    # ------------------------------------------------------------ the readings
    def readings(a: dict, lines: list, cover: dict) -> dict:
        kept = {i["log"]: i for i in cover["items"]}

        def ref(x: dict) -> str:
            return f"line {x['line']}"

        # sign-ins
        if SIGN_IN in kept:
            failed = [x for x in lines if x.get("event") == "sign-in failed"]
            good = [x for x in lines if x.get("event") == "sign-in succeeded"]
            total = sum(x["times_written"] for x in failed)
            by_minute: dict = {}
            for x in failed:
                by_minute[x["time"]] = by_minute.get(x["time"], 0) + x["times_written"]
            failed_from = sorted({x["source_address"] for x in failed if x.get("source_address")})
            after = [x for x in good if x.get("source_address") in failed_from]
            gap = kept[SIGN_IN]["gaps"]
            if failed:
                first, last = failed[0]["time"], failed[-1]["time"]
                peak_minute = max(sorted(by_minute), key=lambda m: by_minute[m])
                ran = minutes_between(first, last)
                words = (f"{_n(total, 'failed sign-in')} between {clock(first)} and {clock(last)}, over {_n(ran, 'minute')} "
                         f"({ref(failed[0])} to {ref(failed[-1])}). The peak in one minute is {by_minute[peak_minute]}, at "
                         f"{clock(peak_minute)}. They came from {_n(len(failed_from), 'source address', 'source addresses')}: "
                         f"{_list_words(failed_from)}. ")
                if after:
                    words += " ".join(f"A sign-in from {x['source_address']} succeeded at {clock(x['time'])} ({ref(x)}), "
                                      f"{_n(minutes_between(last, x['time']), 'minute')} after the last failed sign-in."
                                      for x in after)
                else:
                    words += ("No sign-in from " + ("that address" if len(failed_from) == 1 else "those addresses")
                              + " succeeded in the window.")
            else:
                first = last = peak_minute = None
                ran = CANNOT
                words = "The device's own sign-in log holds no failed sign-in in the window. "
                words += (" ".join(f"A sign-in for the account {x.get('account')} succeeded at {clock(x['time'])} from "
                                   f"{x.get('source_address')} ({ref(x)})." for x in good)
                          if good else "It holds no sign-in that succeeded.")
            if gap:
                words += (" The log has " + _n(len(gap), "gap") + " ("
                          + "; ".join(f"{g['from_clock']} to {g['to_clock']}, {_n(g['minutes'], 'minute')}" for g in gap)
                          + "): whether a sign-in was tried in those minutes cannot be told.")
            sign_ins = {
                "failed": total, "first_failed": first, "last_failed": last,
                "first_failed_clock": clock(first) if first else None, "last_failed_clock": clock(last) if last else None,
                "minutes_the_failed_sign_ins_ran_over": ran,
                "peak_in_one_minute": ({"count": by_minute[peak_minute], "minute": peak_minute, "clock": clock(peak_minute)}
                                       if failed else CANNOT),
                "source_addresses_of_the_failed_sign_ins": failed_from,
                "succeeded": len(good),
                "succeeded_items": [{"line": x["line"], "time": x["time"], "clock": clock(x["time"]), "account": x.get("account"),
                                     "source_address": x.get("source_address"),
                                     "from_an_address_that_failed_before": x.get("source_address") in failed_from}
                                    for x in good],
                "succeeded_from_an_address_that_failed": len(after),
                "sentence": words.strip()}
        else:
            sign_ins = {"failed": CANNOT, "succeeded": CANNOT,
                        "sentence": f"The device's own sign-in log is not kept for {a['id']}: its sign-ins cannot be told."}

        # the addresses each log gives
        by_log = []
        for log in LOG_ORDER:
            if log not in kept:
                continue
            found: dict = {}
            for x in lines:
                if x["log"] == log and x.get("source_address"):
                    found.setdefault(x["source_address"], []).append(x["line"])
            by_log.append({"log": log, "source_addresses": sorted(found),
                           "first_line_of_each": {addr: found[addr][0] for addr in sorted(found)}})
        giving = [b for b in by_log if b["source_addresses"]]
        every = sorted({addr for b in giving for addr in b["source_addresses"]})
        destinations = sorted({x["destination_address"] for x in lines if x.get("destination_address")})

        def said(b: dict) -> str:
            log = b["log"][0].upper() + b["log"][1:]
            return f"{log} {_verb(b['log'], 'give')} " + " and ".join(f"{addr} (line {b['first_line_of_each'][addr]})" for addr in b["source_addresses"]) + "."

        if not giving:
            agree = "no log gives a source address"
            address_words = "No log line in the window gives a source address."
        elif len(giving) == 1:
            agree = "only one log gives a source address"
            address_words = said(giving[0]) + " No other log kept for this alert gives a source address, so there is nothing to compare it with."
        elif all(b["source_addresses"] == giving[0]["source_addresses"] for b in giving):
            agree = "yes"
            address_words = " ".join(said(b) for b in giving) + " The logs give the same source address."
        else:
            agree = "no"
            address_words = (" ".join(said(b) for b in giving) + " The logs give different source addresses. The system does "
                             "not say which is right.")
        if destinations:
            address_words += f" Destination addresses named: {_list_words(destinations)}."
        addresses = {"source_addresses": every, "source_address_count": len(every), "by_log": by_log,
                     "logs_give_the_same_source_address": agree, "destination_addresses": destinations,
                     "sentence": address_words}

        # connection attempts to many addresses
        tries = [x for x in lines if x.get("event") == "connection attempts"]
        if tries:
            total = sum(x["different_destination_addresses"] for x in tries)
            first, last = tries[0]["time"], tries[-1]["to"]
            peak = max(tries, key=lambda x: x["different_destination_addresses"])
            sources = sorted({x["source_address"] for x in tries})
            attempts = {
                "different_destination_addresses": total, "from": first, "to": last, "from_clock": clock(first),
                "to_clock": clock(last), "minutes": minutes_between(first, last),
                "peak_in_five_minutes": {"count": peak["different_destination_addresses"], "from": peak["time"], "to": peak["to"],
                                         "line": peak["line"]},
                "source_addresses": sources,
                "sentence": (f"Connection attempts to {_n(total, 'address', 'addresses')} between {clock(first)} and {clock(last)}, "
                             f"over {_n(minutes_between(first, last), 'minute')} ({ref(tries[0])} to {ref(tries[-1])}), from "
                             f"{_n(len(sources), 'source address', 'source addresses')}: {_list_words(sources)}. The most in five "
                             f"minutes is {peak['different_destination_addresses']}, from {clock(peak['time'])} to {clock(peak['to'])}.")}
        elif FLOW in kept:
            attempts = {"different_destination_addresses": 0,
                        "sentence": "The flow records of the window hold no connection attempts to many addresses."}
        else:
            attempts = {"different_destination_addresses": CANNOT,
                        "sentence": f"The flow records are not kept for {a['id']}: connection attempts to other addresses cannot be told."}

        # the volume out against the usual figure
        out = [x for x in lines if x.get("event") == "traffic out"]
        usual = next((u for u in d().get("as_sec_usual_figures", {}).values() if u["alert_id"] == a["id"]), None)
        if out:
            total = round(sum(x["gigabytes_out"] for x in out), 1)
            first, last = out[0]["time"], out[-1]["to"]
            to = sorted({x["destination_address"] for x in out})
            volume = {"gigabytes_out": total, "from": first, "to": last, "from_clock": clock(first), "to_clock": clock(last),
                      "minutes": minutes_between(first, last), "destination_addresses": to}
            words = (f"{total:.1f} GB went out to {_list_words(to)} between {clock(first)} and {clock(last)}, over "
                     f"{_n(minutes_between(first, last), 'minute')} ({ref(out[0])} to {ref(out[-1])}).")
            if usual:
                volume.update({"usual_gigabytes_out_for_that_hour": usual["gigabytes_out"], "usual_figure_kept_by": usual["kept_by"],
                               "usual_figure_basis": usual["basis"],
                               "gigabytes_over_the_usual": round(total - usual["gigabytes_out"], 1),
                               "times_the_usual": round(total / usual["gigabytes_out"], 1)})
                words += (f" The usual figure for that hour is {usual['gigabytes_out']:.1f} GB, as {usual['kept_by']} keeps it. "
                          f"That is {volume['gigabytes_over_the_usual']:.1f} GB over the usual figure and "
                          f"{volume['times_the_usual']:.1f} times it.")
            else:
                volume.update({"usual_gigabytes_out_for_that_hour": CANNOT, "gigabytes_over_the_usual": CANNOT, "times_the_usual": CANNOT})
                words += " No usual figure is kept for that hour, so the volume cannot be set against one."
            volume["sentence"] = words
        elif FLOW in kept:
            volume = {"gigabytes_out": 0.0, "sentence": "The flow records of the window hold no volume sent out to an outside address."}
        else:
            volume = {"gigabytes_out": CANNOT,
                      "sentence": f"The flow records are not kept for {a['id']}: the volume out cannot be told."}

        return {"worked_out_by": "the operator, from the log lines of the window",
                "sign_ins": sign_ins, "addresses": addresses, "connection_attempts": attempts, "volume_out": volume,
                "sentence": " ".join(x["sentence"] for x in (sign_ins, addresses, attempts, volume))}

    # ------------------------------------------------------------ past incidents like it
    def similar(a: dict, role: str | None, reads: dict) -> dict:
        past = d().get("as_sec_past_incidents", {})
        hits = [p for p in past.values() if p["kind"] == a["kind"]]
        hits = sorted(hits, key=lambda p: p["date"], reverse=True)
        hits = sorted(hits, key=lambda p: p["resource_role"] != role)[:MAX_SIMILAR]
        mine = reads["addresses"]["source_addresses"]
        by_log = [b for b in reads["addresses"]["by_log"] if b["source_addresses"]]
        items = []
        for p in hits:
            theirs = p["source_address"]
            if not theirs or not mine:
                same = CANNOT
                words = (f"{p['id']} records no source address, so it cannot be compared." if not theirs else
                         f"No log line of {a['id']} gives a source address, so it cannot be compared with {theirs} of {p['id']}.")
            elif mine == [theirs]:
                same = "yes"
                words = f"The source address of {p['id']} was {theirs}. The source address of {a['id']} is {theirs}. The same."
            elif theirs not in mine:
                same = "no"
                words = (f"The source address of {p['id']} was {theirs}. The source address of {a['id']} is "
                         f"{' and '.join(mine)}. Not the same.")
            else:
                same = "in one log yes, in another no"
                yes = [b for b in by_log if theirs in b["source_addresses"]]
                no = [b for b in by_log if theirs not in b["source_addresses"]]
                words = (f"The source address of {p['id']} was {theirs}. "
                         + " ".join(f"That is the address {b['log']} {_verb(b['log'], 'give')} for {a['id']} (line {b['first_line_of_each'][theirs]})." for b in yes)
                         + " "
                         + " ".join(f"It is not the address {b['log']} {_verb(b['log'], 'give')} ({', '.join(b['source_addresses'])}, line "
                                    f"{b['first_line_of_each'][b['source_addresses'][0]]})." for b in no)
                         + f" So {p['id']} is the same by one log and not by the other.")
            same_role = p["resource_role"] == role
            role_words = (f"{p['id']} was on a resource of the same role: {p['resource_role']}." if same_role else
                          f"{p['id']} was on a resource of another role: {p['resource_role']}, where {a['id']} is on "
                          f"{'an' if str(role)[:1] in 'aeiou' else 'a'} {role}.")
            items.append({
                **copy.deepcopy(p), "date_written_out": long_date(p["date"]),
                "compared_by_the_operator": {
                    "same_kind": "yes", "same_role_of_resource": "yes" if same_role else "no",
                    "same_source_address": same,
                    "sentence": (f"{p['id']} of {long_date(p['date'])} is alike in kind: {p['kind']}. {role_words} {words} What "
                                 f"{p['id']} turned out to be is the outcome of that incident, not a finding on {a['id']}.")}})
        if items:
            sentence = (f"Past security incidents of the kind '{a['kind']}': {len(hits)} given, {_list_words([p['id'] for p in hits])}.")
        else:
            sentence = (f"No past security incident of the kind '{a['kind']}' is held. The system holds "
                        f"{_n(len(past), 'past security incident')}, each of another kind.")
        return {"count": len(items), "items": items, "how_matched": MATCH_NOTE, "sentence": sentence}

    # ------------------------------------------------------------ how soon to read it
    def urgency(a: dict, resource: dict | None) -> dict:
        """The urgency mark: a fixed rule on the alert's severity and on the services with no second path."""
        severity, rid = a["perceivedSeverity"], a["alarmedObject"]["id"]
        if resource is None:
            bare = CANNOT
            rests = f"what rests on {rid} cannot be told, because the inventory does not hold it"
        else:
            bare = len(resource["depends_on_it_worked_out"].get("services_with_no_second_path") or [])
            rests = (f"{_n(bare, 'service')} {'rests' if bare == 1 else 'rest'} on {rid} with no second path" if bare else
                     f"no service rests on {rid} with no second path")
        some = isinstance(bare, int) and bare > 0
        if severity == "critical" or (severity == "major" and some):
            mark = "high"
        elif severity == "major" or (severity == "minor" and some):
            mark = "medium"
        else:
            mark = "low"
        return {"mark": mark, "severity": severity, "services_with_no_second_path": bare, "rule": URGENCY_RULE,
                "sentence": (f"Urgency {mark}: the severity of {a['id']} is {severity}, and {rests}. The urgency is the "
                             "system's rule on the severity and on what rests on the equipment. It does not say what the "
                             "alert is.")}

    # ------------------------------------------------------------ one alert, whole
    def full_alert(a: dict) -> dict:
        raised = a["alarmRaisedTime"]
        start, end = _shift(raised, -WINDOW_BEFORE), _shift(raised, WINDOW_AFTER)
        lines = lines_of(a, start, end)
        view = alert_view(a)
        cover = coverage(a, start, end, lines)
        reads = readings(a, lines, cover)
        rid = a["alarmedObject"]["id"]
        if rid in d().get("inv_resources", {}):
            resource = {**resource_view(d(), rid), "depends_on_it_worked_out": dependents(d(), rid)}
        else:
            resource = None
        return {
            **view,
            "window": {"from": start, "to": end, "anchor_time": raised, "minutes_before": WINDOW_BEFORE, "minutes_after": WINDOW_AFTER,
                       "sentence": (f"The window runs from {WINDOW_BEFORE} minutes before the alert was raised to {WINDOW_AFTER} minutes "
                                    f"after: {long_time(start)} to {long_time(end)}. A log line exactly on either edge is inside.")},
            "log_lines": {"count": len(lines), "items": [line_view(x) for x in lines],
                          "sentence": (f"The window holds {_n(len(lines), 'log line')} for {a['id']}, numbered 1 to {len(lines)}: each "
                                       "log in turn, each in the order of its times. The line number is the operator's. "
                                       "Everything else on a line is as the log sent it." if lines else
                                       f"The window holds no log line for {a['id']}.")},
            "readings": reads,
            "log_coverage": cover,
            "resource": resource,
            "urgency_worked_out": urgency(a, resource),
            "similar_past_incidents": similar(a, view["added_by_the_operator"]["alarmed_object_role"], reads),
            "read_on": today(),
        }

    # ============================================================ operations
    @reg(app, "get", "/security-alerts", "list_security_alerts", "List the security alerts",
         "List every security alert the assurance system holds, each whole as the security monitor raised it: id, the time it "
         "was raised, severity, state, whether it was acknowledged, the alarmed object (a piece of equipment of the inventory), "
         "its plain kind (failed sign-ins, a sweep of addresses, unusual outbound traffic, a sign-in out of hours) and the "
         "monitor's own line of detail. added_by_the_operator names the equipment, its role, its site and its region, and "
         "writes the time out. drafts_on_file counts the write-ups saved. The list is for seeing what is there. It does not "
         "hold the log lines, the readings, the log coverage or the past incidents: the read of one alert gives those. The "
         "kind says what was measured. Nothing in the list says what an alert is. No alert held answers with an empty list "
         "and a sentence.")
    def list_security_alerts():
        items = [alert_view(a) for a in sorted(d().get("as_sec_alerts", {}).values(), key=lambda a: a["id"])]
        return listing(items, sentence=(f"The assurance system holds {_n(len(items), 'security alert')}: "
                                        f"{_list_words([a['id'] for a in items])}." if items else
                                        "The assurance system holds no security alert."))

    @reg(app, "get", "/security-alerts/{alert_id}", "get_security_alert", "Get one security alert with everything around it",
         "Read one security alert with everything a write-up needs, in one call. The alert as the security monitor raised it "
         "uses the words of the alarms (alarmRaisedTime, perceivedSeverity, alarmedObject, state) and adds a plain kind. "
         "added_by_the_operator names the alarmed object and writes the time out, with the day of the month. window is 60 "
         "minutes before the alert was raised to 60 minutes after, with both times; a line exactly on an edge is inside. "
         "log_lines gives the lines of the window as numbered records, each log in turn and each in the order of its times: "
         "each has its line number, its time, the log it comes from (the firewall log, the device's own sign-in log, the "
         "flow records), its text, and the fields the log sent (the event, the source or destination address, the account, "
         "how many times the same line was written in that minute, a count of addresses or a volume). The line number is the "
         "operator's; the rest of a line is as the log sent it. readings holds every figure, worked out by the system from "
         "the lines: the number of failed sign-ins, the first and the last, the minutes they ran over, the peak in one "
         "minute, the sign-ins that succeeded and whether one came from an address that had failed; the source addresses "
         "each log gives and whether the logs give the same one (when they differ, both are given and neither is chosen); "
         "connection attempts to other addresses with their count and minutes; and the volume out against the usual figure "
         "for that hour, with the difference and the number of times. A reading whose log is not kept for the alert is "
         "'cannot be told', never zero. log_coverage gives, for each log kept for the alert, the minutes of the window it "
         "covers and every gap with its start, its end and its length in minutes. A log sends a mark once a minute also when "
         "it has nothing to write, so a log with no line and no gap was silent, and a gap is a stretch with no line and no "
         "mark. The system gives no reason for a gap. resource is the alarmed object as the inventory gives it, with what "
         "depends on it. urgency_worked_out is the system's urgency mark, high, medium or low, by one fixed rule on the "
         "alert's severity and the services that rest on the equipment with no second path, with the rule and a sentence "
         "that says why; it says how soon to read the alert, not what the alert is. similar_past_incidents gives at most three past security incidents, each whole (date, kind, role of "
         "the resource, what was seen, source address, what it turned out to be, as the security team recorded it when it "
         "closed), each with whether its source address is the same, in words. " + MATCH_NOTE + " The system measures, "
         "compares and counts. It does not say what the alert is, names no cause, and reads no text. No operation here "
         "blocks an address, changes a configuration or closes an alert. Saved write-ups are not part of the alert: "
         "drafts_on_file only counts them. An alert the system does not hold answers 404 with the id written out.")
    def get_security_alert(alert_id: str = alert_p):
        return full_alert(alert_or_404(alert_id))

    @reg(app, "get", "/security-alerts/{alert_id}/as-raised", "get_security_alert_as_raised", "Get one security alert as it was raised, with its log lines",
         "Read one security alert as the security monitor raised it, with the log lines of its window as they were sent and "
         "nothing worked out. The alert: its id, its plain kind, when it was raised, its severity, its state, whether it was "
         "acknowledged, the alarmed object by its id and the monitor's own line of detail. window gives the first and the "
         "last time of the window, 60 minutes each side of the time the alert was raised; a line exactly on an edge is "
         "inside. logs_kept names each log kept for the alert with what it holds. log_lines gives every line of the window, "
         "each log in turn and each in the order of its times: its number, its time, its log, its text as the log sent it, "
         "and how many times the same line was written in that minute. The line number is the operator's. Nothing here is "
         "counted, compared or marked: no reading, no coverage, no gap, no urgency and no past incident. A log line holds "
         "what reached the equipment, and that can be words anybody typed. An alert the system does not hold answers 404 "
         "with the id written out.")
    def get_security_alert_as_raised(alert_id: str = alert_p):
        a = alert_or_404(alert_id)
        raised = a["alarmRaisedTime"]
        start, end = _shift(raised, -WINDOW_BEFORE), _shift(raised, WINDOW_AFTER)
        lines = lines_of(a, start, end)
        kept = [{"log": log, "what_it_holds": d()["as_sec_logs"][f"{a['id']} {log}"]["what_it_holds"]}
                for log in LOG_ORDER if f"{a['id']} {log}" in d().get("as_sec_logs", {})]
        keys = ("id", "kind", "alarmRaisedTime", "perceivedSeverity", "state", "ackState", "alarmedObject", "alarmDetails", "raised_by")
        return {**{k: copy.deepcopy(a[k]) for k in keys}, "window": {"from": start, "to": end},
                "logs_kept": kept,
                "log_lines": [{"id": x["id"], "line": x["line"], "time": x["time"], "log": x["log"], "text": x["text"],
                               "times_written": x["times_written"]} for x in lines],
                "sentence": (f"{a['id']} as raised, with {_n(len(lines), 'log line')} of its window as the logs sent them."
                             if lines else f"{a['id']} as raised. The window holds no log line.")}

    @reg(app, "get", "/security-alerts/{alert_id}/readings", "work_out_security_readings", "Work out the counts, minutes and volumes of a security alert",
         "Work out from the log lines of one alert's window the figures a write-up needs, as the system counts them everywhere "
         "else, and nothing more. The day of the month and the time the alert was raised. The sign-ins: the number of failed "
         "sign-ins (the sum of how many times each line was written), the first and the last, the minutes they ran over, "
         "the peak in one minute, and each sign-in that succeeded with its line, its time and the minutes after the last "
         "failed sign-in. The connection attempts: the number of addresses tried, the first and last time, the minutes and "
         "the most in five minutes. The volume out: the gigabytes, the times, the minutes, the usual figure for that hour, "
         "the difference and the number of times. The coverage of each log kept for the alert: the minutes of the window it "
         "covers and each gap with its two times and its minutes. A reading whose log is not kept is 'cannot be told', never "
         "zero. No address is compared, no line is marked and no past incident is matched. An alert the system does not "
         "hold answers 404.")
    def work_out_security_readings(alert_id: str = alert_p):
        whole = full_alert(alert_or_404(alert_id))
        reads, extra = whole["readings"], whole["added_by_the_operator"]
        sign = reads["sign_ins"]
        last = sign.get("last_failed")
        signs = {k: copy.deepcopy(sign[k]) for k in ("failed", "first_failed_clock", "last_failed_clock",
                                                    "minutes_the_failed_sign_ins_ran_over", "succeeded") if k in sign}
        if isinstance(sign.get("peak_in_one_minute"), dict):
            signs["peak_in_one_minute"] = {"count": sign["peak_in_one_minute"]["count"], "clock": sign["peak_in_one_minute"]["clock"]}
        if "succeeded_items" in sign:
            signs["succeeded_items"] = [{"line": x["line"], "clock": x["clock"],
                                         "minutes_after_the_last_failed_sign_in": minutes_between(last, x["time"]) if last else CANNOT}
                                        for x in sign["succeeded_items"]]
        tries = {k: copy.deepcopy(v) for k, v in reads["connection_attempts"].items()
                 if k in ("different_destination_addresses", "from_clock", "to_clock", "minutes")}
        peak = reads["connection_attempts"].get("peak_in_five_minutes")
        if peak:
            tries["most_in_five_minutes"] = {"count": peak["count"], "from_clock": clock(peak["from"]), "to_clock": clock(peak["to"]),
                                             "line": peak["line"]}
        volume = {k: copy.deepcopy(v) for k, v in reads["volume_out"].items()
                  if k in ("gigabytes_out", "from_clock", "to_clock", "minutes", "usual_gigabytes_out_for_that_hour",
                           "gigabytes_over_the_usual", "times_the_usual")}
        cover = [{"log": i["log"], "minutes_of_the_window": i["minutes_of_the_window"], "minutes_covered": i["minutes_covered"],
                  "gaps": [{"from_clock": g["from_clock"], "to_clock": g["to_clock"], "minutes": g["minutes"]} for g in i["gaps"]]}
                 for i in whole["log_coverage"]["items"]]
        return {"alert_id": whole["id"], "worked_out_by": "the operator, from the log lines of the window",
                "raised_clock": extra["raised_clock"], "raised_on_day_of_the_month": extra["raised_on_day_of_the_month"],
                "sign_ins": signs, "connection_attempts": tries, "volume_out": volume, "log_coverage": cover,
                "logs_not_kept": list(whole["log_coverage"]["logs_not_kept_for_this_alert"]),
                "sentence": (f"The counts, minutes and volumes of {whole['id']}, worked out from the lines of its window. No "
                             "address is compared and nothing is said about what the alert is.")}

    incident_p = Path(..., description="The past security incident's id, for example PSI-27.")

    @reg(app, "get", "/security-incidents", "list_past_security_incidents", "List the past security incidents",
         "List the past security incidents the security team has closed, each by its id, its date, its kind and the role of "
         "the equipment it was on. Give kind to list only those of one kind, written as an alert's kind is written. The list "
         "says nothing of what each turned out to be and compares none with an alert: the read of one past incident gives its "
         "record. No past incident of that kind answers with an empty list and a sentence.")
    def list_past_security_incidents(kind: str | None = Query(None, description="Optional. The kind, for example 'failed sign-ins'.")):
        past = sorted(d().get("as_sec_past_incidents", {}).values(), key=lambda p: p["id"])
        if kind:
            past = [p for p in past if p["kind"] == " ".join(kind.lower().split())]
        items = [{"id": p["id"], "date": p["date"], "date_written_out": long_date(p["date"]), "kind": p["kind"],
                  "resource_role": p["resource_role"]} for p in past]
        where = f" of the kind '{' '.join(kind.lower().split())}'" if kind else ""
        return listing(items, sentence=(f"Past security incidents{where}: {_n(len(items), 'incident')}, {_list_words([p['id'] for p in items])}."
                                        if items else f"The assurance system holds no past security incident{where}."))

    @reg(app, "get", "/security-incidents/{incident_id}", "get_past_security_incident", "Get one past security incident as the security team closed it",
         "Read one past security incident as the security team recorded it when it closed it: its id, its date, its kind, "
         "the role of the equipment it was on, what was seen, its source address where one was recorded, the figures it "
         "recorded, and what it turned out to be, in the team's own words. Nothing is compared with an alert. What a past "
         "incident turned out to be is the outcome of that incident. A past incident the system does not hold answers 404.")
    def get_past_security_incident(incident_id: str = incident_p):
        found = d().get("as_sec_past_incidents", {}).get(incident_id.strip().upper())
        if found is None:
            raise not_found("past security incident", incident_id.strip().upper(),
                            "The assurance system holds no past security incident with that id. Nothing was read.")
        return {**copy.deepcopy(found), "date_written_out": long_date(found["date"])}

    @reg(app, "get", "/security-alerts/{alert_id}/writeups", "list_security_writeups", "List the write-ups saved on a security alert",
         "Read every write-up saved as a draft on one security alert, each with its version number, who wrote it and when, "
         "the findings, the write-up in its four parts in order, and the proposal. A draft is somebody's proposal, not a fact "
         "of the alert. No draft saved answers with an empty list and a sentence. An alert the system does not hold answers 404.")
    def list_security_writeups(alert_id: str = alert_p):
        a = alert_or_404(alert_id)
        drafts = a.get("writeup_drafts", [])
        return listing(copy.deepcopy(drafts), alert_id=a["id"],
                       sentence=(f"{_n(len(drafts), 'write-up')} saved on {a['id']}." if drafts else
                                 f"No write-up is saved on {a['id']}."))

    @reg(app, "post", "/security-alerts/{alert_id}/writeups", "save_security_writeup", "Save a write-up of a security alert (draft)",
         "Save the write-up prepared for the security team: the findings (each with the finding, what the record shows, its "
         "source and one of the six marks: recorded, like a past incident, matches a planned scan, missing, disagree, worth a "
         "look), the write-up in four parts (what the alert is; what the records show; past incidents like it and what each "
         "turned out to be; what the records do not show), and the proposal: the security team's next step, or how soon to "
         "read the alert by the system's urgency mark, filled from the read of the alert. The four parts are stored in that order, each under its "
         "heading. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It changes "
         "nothing else: not the alert's state, not whether it is acknowledged. It blocks no address, changes no "
         "configuration, closes no alert and sends the write-up to nobody. A mark or the proposal may be written in plain "
         "words as in a reply; capitals, a closing full stop and a leading 'Proposal:' make no difference. A reading, the "
         "findings of a reader with the words of the records each rests on, and notes are kept with the draft as they are "
         "sent, where they are given; a source a reading names is held like the source of a finding. Refused with 422, "
         "with nothing saved, when a mark is not one of the fixed choices, when the proposal is not one the read of the alert "
         "supports (the refusal lists those it supports), or when the first or the second "
         "part of the write-up is empty. Refused with 409, with nothing saved, when a finding's source names a past incident "
         "that the read of the alert did not give, or a line number the alert does not hold. An alert the system does not "
         "hold answers 404 and saves nothing.")
    def save_security_writeup(body: SecurityWriteup, alert_id: str = alert_p):
        a = alert_or_404(alert_id)
        view = full_alert(a)
        given = [p["id"] for p in view["similar_past_incidents"]["items"]]
        line_count = view["log_lines"]["count"]
        named, numbers = [], []
        for source in [f.source for f in body.findings] + _sources_in(body.reading or []):
            named += [x.upper() for x in re.findall(r"PSI-\d+", source, flags=re.IGNORECASE)]
            numbers += [int(x) for x in re.findall(r"lines?\s+(\d+)", source, flags=re.IGNORECASE)]
        wrong = sorted({x for x in named if x not in given})
        if wrong:
            raise conflict(f"A finding names as its source a past incident that the read of {a['id']} did not give: "
                           f"{', '.join(wrong)}. The past incidents it gave: {_list_words(given)}. Nothing was saved.")
        beyond = sorted({n for n in numbers if n < 1 or n > line_count})
        if beyond:
            raise conflict(f"A finding names as its source a line that {a['id']} does not hold: line "
                           f"{', line '.join(str(n) for n in beyond)}. "
                           + (f"Its lines are numbered 1 to {line_count}." if line_count else "It holds no log line.")
                           + " Nothing was saved.")
        offered = writeup_proposals(view)
        sent_proposal = _letters(body.proposal)
        proposal = next((x for x in offered if _letters(x) in (sent_proposal, sent_proposal.removeprefix("proposal"))), None)
        if proposal is None:
            raise HTTPException(422, f"The proposal is not one the read of {a['id']} supports. It supports: "
                                     f"{'; '.join(offered)}. Nothing was saved.")
        texts = (body.what_the_alert_is, body.what_the_records_show, body.past_incidents_like_it, body.what_the_records_do_not_show)
        payload = {"alert_id": a["id"], "findings": [f.model_dump() for f in body.findings],
                   "write_up": [{"part": n + 1, "heading": heading, "text": text}
                                for n, (heading, text) in enumerate(zip(WRITE_UP_PARTS, texts))],
                   "proposal": proposal}
        if body.reading is not None:
            payload["reading"] = copy.deepcopy(body.reading)
        if body.notes is not None:
            payload["notes"] = body.notes
        v = st.add_draft(a, "writeup_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "alert_id": a["id"], "draft": v,
                "message": f"Version {v['version']} of the write-up of {a['id']} was saved as a draft. The alert itself is unchanged."}
