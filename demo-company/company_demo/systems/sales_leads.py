"""Sales, part 1: the leads and accounts desk (sales/spec/01-leads-and-accounts.md).

Four agents read here: Inbound Lead Check (QL-1 to QL-9), Lead Routing (RT-1 to RT-9), Duplicate Record Check (DU-1 to
DU-9) and Partner Deal Registration Check (PD-1 to PD-9). For each case one read works out every rule; each check is saved as
a draft on its record. Nothing here contacts a lead, assigns an owner, merges an account or approves a registration.
"""

from __future__ import annotations

import re

from fastapi import HTTPException, Query

from ..common import Ctx, reg
from ..seed_registry import employee_of, named
from ..seed_sales_leads import (COMPETITORS, COUNTRIES_SERVED, FREE_MAIL, INDUSTRIES_SERVED, KEY_OWNERS, KEY_SIZE,
                                MIN_SIZE, MOST_OPEN_LEADS, NORTH, POINTS, READY_SCORE, REGISTRATION_DAYS, SOUTH, TIERS,
                                TIMING_DAYS, TRADE_OWNERS)
from .sales_shared import (amt, any_word, c, case_operations, days_between, flat, found, join, long_date, long_time,
                           looked_for, measure, money, money_c, one, plural, proposal_of, upper)

NAMES = "The row names the records only and no motive."

# ------------------------------------------------------------------ words of the area file
QL_MARKS = ("met", "not met", "found", "nothing found", "sales-ready", "nurture", "control point", "disagree", "rules silent")
QL_READY = "for the sales development lead, ready for an account executive"
QL_NURTURE = "for the sales development lead, to nurture"
QL_BACK = "back to marketing, a requirement not met"
QL_CONTROL = "for the sales development lead, a control point first"
QL_DISAGREE = "for the sales development lead, the records disagree"
QL_SILENT = "for the sales development lead, the rules do not cover it"
QL_PROPOSALS = (QL_READY, QL_NURTURE, QL_BACK, QL_CONTROL, QL_DISAGREE, QL_SILENT)

RT_MARKS = ("met", "found", "nothing found", "no room", "proposed", "control point", "disagree", "rules silent")
RT_ROUTE = "for the sales operations manager, route to the owner proposed"
RT_NO_ROOM = "for the sales operations manager, no owner has room"
RT_CONTROL = "for the sales operations manager, a control point first"
RT_DISAGREE = "for the sales operations manager, the records disagree"
RT_SILENT = "for the sales operations manager, the rules do not cover it"
RT_PROPOSALS = (RT_ROUTE, RT_NO_ROOM, RT_CONTROL, RT_DISAGREE, RT_SILENT)

DU_MARKS = ("duplicate", "possible duplicate", "nothing found", "met", "does not apply", "control point", "disagree",
            "rules silent")
DU_MERGE = "for the sales operations manager, merge as proposed"
DU_NONE = "for the sales operations manager, no duplicate found"
DU_POSSIBLE = "for the sales operations manager, possible duplicates to look at"
DU_CONTROL = "for the sales operations manager, a control point first"
DU_DISAGREE = "for the sales operations manager, the records disagree"
DU_SILENT = "for the sales operations manager, the rules do not cover it"
DU_PROPOSALS = (DU_MERGE, DU_NONE, DU_POSSIBLE, DU_CONTROL, DU_DISAGREE, DU_SILENT)

PD_MARKS = ("met", "not met", "nothing found", "control point", "disagree", "rules silent")
PD_READY = "for the partner manager, ready to approve"
PD_BACK = "back to the partner, a requirement not met"
PD_CONTROL = "for the partner manager, a control point first"
PD_DISAGREE = "for the partner manager, the records disagree"
PD_SILENT = "for the partner manager, the rules do not cover it"
PD_PROPOSALS = (PD_READY, PD_BACK, PD_CONTROL, PD_DISAGREE, PD_SILENT)


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def by_way(results: dict, word_yes: str, word_no: str) -> str:
    """One mark for a row worked out by one or two records: the mark itself, or disagree when the records differ."""
    marks = {word_yes if ok else word_no for ok in results.values()}
    return marks.pop() if len(marks) == 1 else "disagree"


# ================================================================== agent 1: inbound lead check
def open_records_with_domain(d: dict, domain: str, not_id: str) -> list[dict]:
    out = [{"id": a["id"], "kind": "account", "owner_id": a.get("owner_id")} for a in d.get("sl_accounts", {}).values()
           if a.get("web_domain") == domain and a.get("state") != "merged"]
    out += [{"id": x["id"], "kind": "lead", "owner_id": x.get("owner_id")} for x in d.get("sl_leads", {}).values()
            if x["id"] != not_id and x.get("web_domain") == domain and x.get("state") in ("with owner", "sales-ready")]
    return sorted(out, key=lambda x: x["id"])


def lead_check(d: dict, ld: dict, today: str) -> dict:
    rows = []
    ext = ld.get("register_extract") or {}
    sizes = {"the form": ld["employees"]}
    if ext.get("employees") is not None and ext["employees"] != ld["employees"]:
        sizes[ext["id"]] = ext["employees"]
    if ld.get("kind") == "end customer":
        rows.append(measure("Kind of enquiry", "QL-1", "met", f"{ld['company']} asks to buy for its own use.", "the lead"))
    else:
        rows.append(measure("Kind of enquiry", "QL-1", "rules silent",
                            f"{ld['company']} gives a {ld['kind']}: \"{ld['enquiry']}\" The rules cover a company that "
                            "would buy for its own use and hold nothing on this.", "the lead"))
    country_ok = ld["country"] in COUNTRIES_SERVED
    rows.append(measure("Country", "QL-2", "met" if country_ok else "not met",
                        f"{ld['country']} is {'a country served' if country_ok else 'not a country served'}.", "the lead"))
    size_ok = {k: v >= MIN_SIZE for k, v in sizes.items()}
    text = "; ".join(("" if len(sizes) == 1 else f"by {k} ") + f"{v} employees, {'met' if size_ok[k] else 'not met'}" +
                     (f", exactly {MIN_SIZE}, which is met" if v == MIN_SIZE else "") for k, v in sizes.items())
    rows.append(measure("Company size", "QL-3", by_way(size_ok, "met", "not met"),
                        text[0].upper() + text[1:] + (f". Neither is chosen." if len(sizes) > 1 else "."), "the lead",
                        employees_by_record=sizes))
    ind_ok = ld["industry"] in INDUSTRIES_SERVED
    rows.append(measure("Industry", "QL-4", "met" if ind_ok else "not met",
                        f"{ld['industry'][0].upper() + ld['industry'][1:]} is {'on' if ind_ok else 'not on'} the served list.",
                        "the lead"))
    cons = ld.get("consent")
    rows.append(measure("Consent", "QL-5", "met" if cons else "not met",
                        f"Consent to be contacted given on {long_date(cons['on'])}, on {cons['where']}." if cons else
                        f"No consent to be contacted is recorded on the {ld['channel']} {ld['source_reference']}; the lead "
                        "is not contacted.", "the lead"))
    mail_domain = ld["contact"]["email"].split("@")[-1]
    mail_ok = mail_domain == ld["web_domain"] and mail_domain not in FREE_MAIL
    rows.append(measure("Email domain", "QL-6", "met" if mail_ok else "not met",
                        f"The contact {ld['contact']['name']} writes from {mail_domain}, "
                        + ("the company's web domain." if mail_ok else f"not the company's web domain {ld['web_domain']}."),
                        "the lead"))
    if ld["web_domain"] in COMPETITORS:
        rows.append(measure("Competitor list", "QL-7", "control point",
                            f"The web domain {ld['web_domain']} is on the competitor list; the lead is not contacted until "
                            f"the sales development lead has looked at it. {NAMES}", "the competitor list"))
    else:
        rows.append(measure("Competitor list", "QL-7", "nothing found",
                            f"The web domain {ld['web_domain']} is not on the competitor list.", "the competitor list"))
    held = open_records_with_domain(d, ld["web_domain"], ld["id"])
    if held:
        rows.append(measure("Existing records", "QL-8", "found",
                            "Held with the same web domain: " + "; ".join(
                                f"{x['kind']} {x['id']}, owner {named(d, x['owner_id'])}" if x.get("owner_id") else
                                f"{x['kind']} {x['id']}, no owner" for x in held) + "; the lead goes to the owner.",
                            "the accounts and leads", records=held))
    else:
        rows.append(measure("Existing records", "QL-8", "nothing found",
                            f"No account or open lead is held with the web domain {ld['web_domain']}.", "the accounts and leads"))
    arrived = ld["received_at"][:10]
    timing_ok = bool(ld.get("timing_date")) and 0 <= days_between(arrived, ld["timing_date"]) <= TIMING_DAYS
    scores = {}
    for k in sizes:
        pts = POINTS * sum([country_ok, size_ok[k], ind_ok, bool(ld.get("budget_stated")), timing_ok])
        scores[k] = pts
    parts = ["country" if country_ok else None, "size" if all(size_ok.values()) else None, "industry" if ind_ok else None,
             "budget" if ld.get("budget_stated") else None, "timing" if timing_ok else None]
    timing_text = (f"timing {long_date(ld['timing_date'])}, {days_between(arrived, ld['timing_date'])} days after the lead "
                   "arrived" if ld.get("timing_date") else "no timing date")
    bands = {k: ("sales-ready" if v >= READY_SCORE else "nurture") for k, v in scores.items()}
    if len(scores) > 1:
        sent = "; ".join(f"by {k} {v} points, {bands[k]}" for k, v in scores.items()) + f". {timing_text[0].upper() + timing_text[1:]}. Neither is chosen."
        mark = "disagree" if len(set(bands.values())) > 1 else list(bands.values())[0]
    else:
        v = list(scores.values())[0]
        sent = (f"{v} points ({', '.join(p for p in parts if p) or 'none'}); {timing_text}; "
                + (f"exactly {READY_SCORE}, which is sales-ready" if v == READY_SCORE else
                   ("sales-ready" if v >= READY_SCORE else "below 80, to nurture")) + ".")
        mark = bands[list(bands)[0]]
    rows.append(measure("Score", "QL-9", mark, sent, "the lead", points_by_record=scores, band_by_record=bands))
    proposal = proposal_of(rows, [(("rules silent",), QL_SILENT), (("disagree",), QL_DISAGREE),
                                  (("control point",), QL_CONTROL), (("not met",), QL_BACK), (("nurture",), QL_NURTURE)],
                           QL_READY)
    return {"rows": rows, "proposal": proposal, "points_by_record": scores, "received_written_out": long_time(ld["received_at"])}


# ================================================================== agent 2: lead routing
def region_of(country: str, town: str) -> str:
    if country != "Meridia":
        return "outside Meridia"
    return "north" if town in NORTH else ("south" if town in SOUTH else "not in the territory table")


def open_leads(d: dict, owner: str) -> int:
    return sum(1 for x in d.get("sl_leads", {}).values() if x.get("owner_id") == owner and x.get("state") == "with owner")


def route_one(d: dict, segment: str, region: str, account_owner):
    if account_owner:
        names = [account_owner]
    elif segment == "key accounts":
        names = list(KEY_OWNERS)
    else:
        names = list(TRADE_OWNERS.get(region, []))
    held = [{"owner_id": o, "open_leads": open_leads(d, o), "room": open_leads(d, o) < MOST_OPEN_LEADS,
             "start_date": (employee_of(d, o) or {}).get("start_date", "")} for o in names]
    with_room = sorted([h for h in held if h["room"]], key=lambda h: (h["open_leads"], h["start_date"]))
    return held, (with_room[0]["owner_id"] if with_room else None)


def routing(d: dict, ld: dict, today: str) -> dict:
    rows = []
    if ld.get("kind") == "services only":
        rows.append(measure("Kind of lead", "RT-9", "rules silent",
                            f"{ld['company']} asks for services only: \"{ld['enquiry']}\" The routing table covers leads for "
                            "goods and holds nothing on this.", "the lead"))
    else:
        rows.append(measure("Kind of lead", "RT-9", "met", f"{ld['company']} asks for goods.", "the lead"))
    seg = "key accounts" if ld["employees"] >= KEY_SIZE else "trade"
    rows.append(measure("Segment", "RT-1", "met",
                        f"{ld['employees']} employees: {seg}" + (f", exactly {KEY_SIZE}, which is key accounts" if
                                                                 ld["employees"] == KEY_SIZE else "") + ".", "the lead"))
    ext = ld.get("register_extract") or {}
    towns = {"the form": ld["town"]}
    if ext.get("town") and ext["town"] != ld["town"]:
        towns[ext["id"]] = ext["town"]
    regions = {k: region_of(ld["country"], t) for k, t in towns.items()}
    if seg == "key accounts":
        rows.append(measure("Territory", "RT-2", "met", "Key accounts are routed by segment alone, whatever the town "
                            f"({ld['town']}).", "the lead"))
    else:
        rmark = "met" if len(set(regions.values())) == 1 else "disagree"
        rows.append(measure("Territory", "RT-2", rmark,
                            cap("; ".join((f"by {k} " if len(towns) > 1 else "") + f"{towns[k]}, {regions[k]}" for k in towns))
                            + (". Neither is chosen." if rmark == "disagree" else "."), "the lead", region_by_record=regions))
    accs = [a for a in d.get("sl_accounts", {}).values() if a.get("web_domain") == ld["web_domain"] and a.get("state") != "merged"]
    acc_owner = accs[0].get("owner_id") if accs and accs[0].get("owner_id") else None
    if accs:
        rows.append(measure("Existing account", "RT-3", "found",
                            f"{accs[0]['id']} {accs[0]['name']} is held with the web domain, owner "
                            f"{named(d, acc_owner) if acc_owner else 'none'}; the owner takes the lead.", "the accounts"))
    else:
        rows.append(measure("Existing account", "RT-3", "nothing found",
                            f"No account is held with the web domain {ld['web_domain']}.", "the accounts"))
    ways = {}
    for k, region in (regions.items() if seg == "trade" else [("the form", "any")]):
        ways[k] = route_one(d, seg, region, acc_owner)
    held_text = []
    for k, (held, _) in ways.items():
        pre = f"by {k}: " if len(ways) > 1 else ""
        held_text.append(pre + "; ".join(
            f"{named(d, h['owner_id'])} holds {h['open_leads']} open leads, "
            + ("room, the lead makes " + str(h['open_leads'] + 1) + (", exactly the limit of 25, which is within"
                                                                     if h['open_leads'] + 1 == MOST_OPEN_LEADS else "")
               if h["room"] else "no room") for h in held))
    any_room = {k: p is not None for k, (_, p) in ways.items()}
    rows.append(measure("Capacity", "RT-4", by_way(any_room, "met", "no room"),
                        cap("; ".join(held_text)) + ".", "the leads held", owners_by_record={k: h for k, (h, _) in ways.items()}))
    proposed = {k: p for k, (_, p) in ways.items()}
    if len(set(proposed.values())) > 1:
        rows.append(measure("Owner proposed", "RT-5, RT-7", "disagree",
                            cap("; ".join(f"by {k} {named(d, p) if p else 'no owner has room'}" for k, p in proposed.items()))
                            + ". Neither is chosen.", "the routing rules", proposed_by_record=proposed))
    else:
        p = list(proposed.values())[0]
        if p is None:
            rows.append(measure("Owner proposed", "RT-5", "nothing found", "No owner the rules name has room.",
                                "the routing rules"))
        elif p == ld.get("qualified_by"):
            rows.append(measure("Owner proposed", "RT-5, RT-6", "control point",
                                f"{named(d, p)} holds the fewest open leads and is proposed; {named(d, p)} qualified the lead "
                                f"on {long_time(ld['qualified_at'])}. {NAMES}", "the lead and the routing rules", proposed=p))
        else:
            rows.append(measure("Owner proposed", "RT-5", "proposed",
                                f"{named(d, p)}, the owner with room holding the fewest open leads.", "the routing rules",
                                proposed=p))
    proposal = proposal_of(rows, [(("rules silent",), RT_SILENT), (("disagree",), RT_DISAGREE),
                                  (("control point",), RT_CONTROL), (("no room",), RT_NO_ROOM)], RT_ROUTE)
    return {"rows": rows, "proposal": proposal, "segment": seg}


# ================================================================== agent 3: duplicate record check
PLAIN_WORDS = {"limited", "ltd", "plc", "group", "the"}


def plain_name(name: str) -> str:
    return " ".join(w for w in re.sub(r"[^a-z0-9 ]", " ", str(name).lower()).split() if w not in PLAIN_WORDS)


def counts_of(d: dict, aid: str) -> dict:
    return {"contacts": sum(1 for x in d.get("sl_contacts", {}).values() if x.get("account_id") == aid),
            "opportunities": sum(1 for x in d.get("sl_opportunities", {}).values() if x.get("account_id") == aid),
            "activities": sum(1 for x in d.get("sl_activities", {}).values() if x.get("account_id") == aid)}


def open_opps(d: dict, aid: str) -> list[dict]:
    return [o for o in d.get("sl_opportunities", {}).values() if o.get("account_id") == aid and o.get("state") == "open"]


def candidates(d: dict, acc: dict) -> list[dict]:
    out = []
    for o in sorted(d.get("sl_accounts", {}).values(), key=lambda x: x["id"]):
        if o["id"] == acc["id"] or o.get("state") == "merged":
            continue
        keys = []
        if o.get("web_domain") and o["web_domain"] == acc.get("web_domain"):
            keys.append("web domain")
        if o.get("registration_number") and o["registration_number"] == acc.get("registration_number"):
            keys.append("registration number")
        if plain_name(o["name"]) == plain_name(acc["name"]):
            keys.append("name")
        if keys:
            mine, theirs = open_opps(d, acc["id"]), open_opps(d, o["id"])
            two = bool(mine and theirs and {x["owner_id"] for x in mine} != {x["owner_id"] for x in theirs})
            out.append({"id": o["id"], "name": o["name"], "keys": keys, "record": o, "two_owners": two,
                        "open_opportunities": {acc["id"]: [x["id"] for x in mine], o["id"]: [x["id"] for x in theirs]}})
    return out


def duplicate_check(d: dict, acc: dict, today: str) -> dict:
    rows, dups = [], []
    cands = candidates(d, acc)
    for cd in cands:
        o = cd["record"]
        label = f"Candidate {o['id']}"
        what = (f"{o['id']} {o['name']} shares the {join(cd['keys'])}; web domain {o.get('web_domain')}, registration "
                f"number {o.get('registration_number') or 'none held'}, created {long_date(o['created_on'])}")
        group = o["id"] == acc.get("parent_id") or o.get("parent_id") == acc["id"]
        regs_differ = (o.get("web_domain") == acc.get("web_domain") and o.get("registration_number")
                       and acc.get("registration_number") and o["registration_number"] != acc["registration_number"])
        if group:
            rows.append(measure(label, "DU-9", "rules silent",
                                f"{what}. It is recorded as the {'parent' if o['id'] == acc.get('parent_id') else 'subsidiary'} "
                                f"of {acc['id']}; the rules hold nothing on group companies.", "the accounts"))
        elif regs_differ:
            rows.append(measure(label, "DU-7", "disagree",
                                f"{what}. The same web domain, and the registration numbers differ: {acc['id']} gives "
                                f"{acc['registration_number']}, {o['id']} gives {o['registration_number']}. Neither is chosen.",
                                "the accounts"))
        elif "web domain" in cd["keys"] or "registration number" in cd["keys"]:
            rows.append(measure(label, "DU-2", "duplicate", what + ".", "the accounts"))
            dups.append(o)
        else:
            rows.append(measure(label, "DU-3", "possible duplicate", what + "; the name only.", "the accounts"))
        if cd["two_owners"]:
            opp = cd["open_opportunities"]
            rows.append(measure(f"Two owners, {o['id']}", "DU-6", "control point",
                                "; ".join(f"{', '.join(v)} open on {k}, owner "
                                          f"{named(d, d['sl_opportunities'][v[0]]['owner_id'])}" for k, v in opp.items())
                                + f". {NAMES}", "the opportunities"))
    if not cands:
        rows.append(measure("Candidates", "DU-1", "nothing found",
                            f"No other account shares the web domain {acc.get('web_domain')}, the registration number "
                            f"{acc.get('registration_number') or 'none held'} or the name {acc['name']}.", "the accounts"))
    if dups:
        group = [acc] + dups
        older = sorted(group, key=lambda x: (x["created_on"], x["id"]))[0]
        others = [x for x in group if x["id"] != older["id"]]
        rows.append(measure("Survivor", "DU-4", "met",
                            f"{older['id']}, created {long_date(older['created_on'])}, the older record, survives; "
                            + "; ".join(f"{x['id']} created {long_date(x['created_on'])}" for x in others) + ".", "the accounts",
                            survivor=older["id"]))
        moved = {x["id"]: counts_of(d, x["id"]) for x in others}
        rows.append(measure("Records to move", "DU-5", "met",
                            cap("; ".join(f"from {k}: {plural(v['contacts'], 'contact')}, {plural(v['opportunities'], 'opportunity', 'opportunities')} "
                                      f"and {plural(v['activities'], 'activity', 'activities')}" for k, v in moved.items()))
                             + f", to {older['id']}.", "the contacts, opportunities and activities", moved=moved))
    else:
        rows.append(measure("Survivor", "DU-4", "does not apply", "No candidate is a duplicate, so no record survives a merge.",
                            "the accounts"))
        rows.append(measure("Records to move", "DU-5", "does not apply", "No merge is proposed, so nothing moves.",
                            "the accounts"))
    proposal = proposal_of(rows, [(("rules silent",), DU_SILENT), (("disagree",), DU_DISAGREE),
                                  (("control point",), DU_CONTROL), (("duplicate",), DU_MERGE),
                                  (("possible duplicate",), DU_POSSIBLE)], DU_NONE)
    return {"rows": rows, "proposal": proposal,
            "candidates": [{k: v for k, v in cd.items() if k != "record"} for cd in cands]}


# ================================================================== agent 4: partner deal registration check
def in_force(reg_: dict, on: str) -> bool:
    if reg_.get("state") != "approved" or not reg_.get("approved_on"):
        return False
    return 0 <= days_between(reg_["approved_on"], on) <= REGISTRATION_DAYS


def registration_check(d: dict, rg: dict, today: str) -> dict:
    from datetime import date, timedelta
    rows = []
    on = rg["submitted_at"][:10]
    p = d.get("sl_partners", {}).get(rg["partner_id"]) or {}
    agr = p.get("agreement") or {}
    ok = bool(agr) and agr["from"] <= on <= agr["to"]
    rows.append(measure("Partner agreement", "PD-1", "met" if ok else "not met",
                        f"{p.get('name')} ({rg['partner_id']}), {p.get('tier')}: agreement from {long_date(agr['from'])} to "
                        f"{long_date(agr['to'])}, {'in force' if ok else 'not in force'} on {long_date(on)}, the date "
                        "submitted.", "the partner"))
    limit = TIERS.get(p.get("tier"))
    values = rg["value_by_record"]
    shown = values if len(set(values.values())) > 1 else {"the registration": list(values.values())[0]}
    within = {k: c(v) <= c(limit) for k, v in shown.items()}
    text = "; ".join((f"by the {k} " if len(shown) > 1 else "") + f"{money(v)}, " + ("within" + (", exactly the limit" if c(v) == c(limit) else "")
                                               if within[k] else f"{money_c(c(v) - c(limit))} over")
                     for k, v in shown.items())
    rows.append(measure("Tier limit", "PD-2, PD-7" if len(shown) > 1 else "PD-2", by_way(within, "met", "not met"),
                        f"The {p.get('tier')} limit is {money(limit)}: " + text + (". Neither is chosen." if len(shown) > 1 else "."),
                        "the registration and the partner portal", value_by_record=values))
    acc = d.get("sl_accounts", {}).get(rg["account_id"]) or {}
    cust = acc.get("customer_id")
    rows.append(measure("Existing customer", "PD-3", "not met" if cust else "met",
                        f"{acc.get('name')} ({rg['account_id']}) is the customer {named(d, cust)} in the register; it stays "
                        "with direct sales." if cust else f"{acc.get('name')} ({rg['account_id']}) is not a customer in the register.",
                        "the account and the register"))
    opps = [o for o in open_opps(d, rg["account_id"])]
    others = [x for x in d.get("sl_deal_registrations", {}).values()
              if x["id"] != rg["id"] and x.get("account_id") == rg["account_id"] and x.get("partner_id") != rg["partner_id"]
              and in_force(x, on)]
    if opps or others:
        parts = [f"{o['id']} is open, owner {named(d, o['owner_id'])}" for o in opps]
        parts += [f"{x['id']} by {x['partner_id']} was approved on {long_date(x['approved_on'])} and is in force to "
                  f"{long_date((date.fromisoformat(x['approved_on']) + timedelta(days=REGISTRATION_DAYS)).isoformat())}"
                  for x in others]
        rows.append(measure("Account in play", "PD-4, PD-8", "not met", "; ".join(parts) + ".", "the opportunities and registrations"))
    else:
        rows.append(measure("Account in play", "PD-4", "met",
                            f"No open opportunity and no other partner's registration in force on {rg['account_id']}.",
                            "the opportunities and registrations"))
    prods = d.get("sl_products", {})
    names = [f"{(prods.get(x) or {}).get('item', x)} ({x})" for x in rg["products"]]
    services = [x for x in rg["products"] if (prods.get(x) or {}).get("kind") == "service"]
    if services:
        rows.append(measure("Products", "PD-9", "rules silent",
                            f"{join(names)}; {join(services)} is a service, which the partner price list does not hold; the "
                            "rules hold nothing on it.", "the products"))
    else:
        rows.append(measure("Products", "PD-5", "met", f"{join(names)}: each on the partner price list.", "the products"))
    if rg.get("entered_by") == "EMP-3355":
        rows.append(measure("Entered by", "PD-6", "control point",
                            f"The registration was entered on {long_time(rg['submitted_at'])} by {named(d, 'EMP-3355')}, the "
                            f"partner manager who decides it. {NAMES}", "the registration"))
    else:
        rows.append(measure("Entered by", "PD-6", "met", f"Entered by {rg['entered_by']} on {long_time(rg['submitted_at'])}.",
                            "the registration"))
    proposal = proposal_of(rows, [(("rules silent",), PD_SILENT), (("disagree",), PD_DISAGREE),
                                  (("control point",), PD_CONTROL), (("not met",), PD_BACK)], PD_READY)
    return {"rows": rows, "proposal": proposal}


# ------------------------------------------------------------------ registration
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d():
        return st.data

    def find_lead(data, ident, today):
        return one(data, "sl_leads", "lead", ident)

    def find_route(data, ident, today):
        ld = one(data, "sl_leads", "lead", ident)
        if ld.get("state") != "sales-ready":
            raise HTTPException(409, f"{ld['id']} is not marked sales-ready; it is {ld.get('state')}. Only a sales-ready "
                                     "lead is routed. Nothing was routed or saved.")
        return ld

    case_operations(
        app, ctx, base="/leads", param="lead_id", example="LD-1401", what="lead", find=find_lead, check=lead_check,
        drafts=("check_drafts", "inbound_lead_checks"), name="InboundLeadCheck", name_field="check",
        name_help="The check the row is about: Kind of enquiry, Country, Company size, Industry, Consent, Email domain, "
                  "Competitor list, Existing records, Score.", marks=QL_MARKS, proposals=QL_PROPOSALS,
        ops=("get_inbound_lead_check", "list_inbound_lead_checks", "save_inbound_lead_check"),
        read_help="Read one lead whole, in one call: the lead as received (company, web domain, country, town, employees, "
                  "industry, the enquiry's words, the contact, the consent with its date and where it was given, the "
                  "budget and timing as stated, the channel and its reference, any company register extract attached). "
                  "Then under added_by_the_company rule_measures, one row each for the kind of enquiry (QL-1), the country "
                  "(QL-2), the company size (QL-3, exactly 20 is met), the industry (QL-4), the consent (QL-5), the email "
                  "domain (QL-6), the competitor list (QL-7, a control point), the existing records (QL-8) and the score "
                  "(QL-9: 20 points each for country, size, industry, a budget stated and a timing date within 180 days; 80 "
                  "or more, exactly 80 included, is sales-ready), each with a standing in the words of the marks (met, not "
                  "met, found, nothing found, sales-ready, nurture, control point, disagree, rules silent) and a sentence; "
                  "the score each way where the form and an extract differ; then proposal_the_rules_give.",
        save_help="Save the check of one inbound lead for the sales development lead: one row for each measure the read "
                  "gives, then the proposal.",
        decider="The sales development lead decides on the lead.")

    case_operations(
        app, ctx, base="/leads", param="lead_id", example="LD-1411", what="lead to route", find=find_route, check=routing,
        drafts=("routing_drafts", "lead_routings"), name="LeadRouting", name_field="check",
        name_help="The check the row is about: Kind of lead, Segment, Territory, Existing account, Capacity, Owner proposed.",
        marks=RT_MARKS, proposals=RT_PROPOSALS,
        ops=("get_lead_routing", "list_lead_routings", "save_lead_routing"), read_path="routing", drafts_path="routings",
        read_help="Read one sales-ready lead whole for its routing, in one call: the lead, who qualified it and when, and "
                  "under added_by_the_company rule_measures, one row each for the kind of lead (RT-9), the segment (RT-1, "
                  "500 employees or more, exactly 500 included, is key accounts), the territory (RT-2, each way where two "
                  "records give the town), an existing account (RT-3), the capacity of each owner the rules name with the "
                  "open leads each holds (RT-4, at most 25; an owner holding 24 has room) and the owner proposed (RT-5, the "
                  "fewest open leads, a tie to the earlier start date; RT-6 a control point when the owner qualified the "
                  "lead); then proposal_the_rules_give. A lead not marked sales-ready is refused with 409 and a sentence.",
        save_help="Save the routing of one lead for the sales operations manager: one row for each measure the read gives, "
                  "then the proposal. It assigns no owner.",
        decider="The sales operations manager decides who owns the lead.")
    case_operations(
        app, ctx, base="/accounts", param="account_id", example="ACC-1201", what="account",
        find=lambda data, ident, today: one(data, "sl_accounts", "account", ident), check=duplicate_check,
        drafts=("duplicate_drafts", "duplicate_checks"), name="DuplicateCheck", name_field="record_or_check",
        name_help="The record or check the row is about: Candidate ACC-0000 for each candidate (with a row Two owners, "
                  "ACC-0000 after it where the read gives one), or Candidates where none is found; then Survivor and "
                  "Records to move.", marks=DU_MARKS, proposals=DU_PROPOSALS,
        ops=("get_duplicate_check", "list_duplicate_checks", "save_duplicate_check"),
        read_help="Read one account whole for duplicates, in one call: the account with its web domain, registration "
                  "number, created date, owner and parent; under added_by_the_company each candidate (the same web domain, "
                  "registration number or name written plainly, DU-1) and rule_measures: one row per candidate "
                  "(duplicate DU-2, possible duplicate DU-3, disagree DU-7, rules silent DU-9), a control point row where "
                  "both hold open opportunities with different owners (DU-6), the survivor (DU-4, the older record) and "
                  "the records to move (DU-5, counted); then proposal_the_rules_give.",
        save_help="Save the duplicate check of one account for the sales operations manager: one row for each measure the "
                  "read gives, then the proposal. It merges nothing.",
        decider="The sales operations manager decides on a merge.")

    case_operations(
        app, ctx, base="/deal-registrations", param="registration_id", example="DR-2201", what="deal registration",
        find=lambda data, ident, today: one(data, "sl_deal_registrations", "deal registration", ident),
        check=registration_check, drafts=("check_drafts", "deal_registration_checks"), name="DealRegistrationCheck",
        name_field="check", name_help="The check the row is about: Partner agreement, Tier limit, Existing customer, Account "
                                      "in play, Products, Entered by.", marks=PD_MARKS, proposals=PD_PROPOSALS,
        ops=("get_deal_registration_check", "list_deal_registration_checks", "save_deal_registration_check"),
        read_help="Read one partner deal registration whole, in one call: the registration with its partner, account, "
                  "products, the value by each record that gives it, who entered it and when; under added_by_the_company "
                  "rule_measures, one row each for the partner agreement (PD-1), the tier limit (PD-2, silver up to and "
                  "including USD 50,000.00, gold up to and including USD 250,000.00; each way where the form and the portal "
                  "differ, PD-7), the existing customer (PD-3), the account in play (PD-4, an open opportunity or another "
                  "partner's registration in force, 90 days from approval, PD-8), the products (PD-5; a service, rules "
                  "silent, PD-9) and who entered it (PD-6, a control point when the partner manager did); then "
                  "proposal_the_rules_give.",
        save_help="Save the check of one deal registration for the partner manager: one row for each measure the read "
                  "gives, then the proposal. It approves nothing.",
        decider="The partner manager decides on the registration.")

    @reg(app, "get", "/leads", "list_leads", "List or find leads",
         "List the leads (LD-) as held, each with its company, web domain, country, town, employees, industry, channel, "
         "state (new, sales-ready, with owner), who qualified it and its owner. Filters, all optional: a state, an owner, and "
         "words (a lead matches when any word is in its company, domain or enquiry). A search that finds nothing answers "
         "200 with an empty list and a sentence. Saved checks are not listed. It reads only.")
    def list_leads(state: str | None = Query(None, description="new, sales-ready or with owner."),
                   owner_id: str | None = Query(None, description="Only this owner's leads, for example EMP-3351."),
                   words: str | None = Query(None, description="Words to look for; a lead matches when any word is found.")):
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_leads", {}).values()
                 if (not state or flat(x.get("state")) == flat(state)) and (not owner_id or x.get("owner_id") == upper(owner_id))
                 and any_word(words, x["company"], x["web_domain"], x["enquiry"])]
        return found(items, looked_for(words, state=state, owner=owner_id), "lead")

    @reg(app, "get", "/accounts", "list_sales_accounts", "List or find the accounts of the sales system",
         "List the accounts (ACC-) as held, each with its name, web domain, registration number, town, country, owner, "
         "created date, the customer in the register it is, if any, and its parent. Filters, all optional: an owner and "
         "words (any word in the name or the domain). It reads only.")
    def list_sales_accounts(owner_id: str | None = Query(None, description="Only this owner's accounts."),
                      words: str | None = Query(None, description="Words to look for; any word matches.")):
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_accounts", {}).values()
                 if (not owner_id or x.get("owner_id") == upper(owner_id)) and any_word(words, x["name"], x.get("web_domain"))]
        return found(items, looked_for(words, owner=owner_id), "account")

    @reg(app, "get", "/deal-registrations", "list_deal_registrations", "List or find partner deal registrations",
         "List the deal registrations (DR-) as held, each with its partner, account, products, value by record, who "
         "entered it, when, and its state (submitted, approved). Filters, all optional: a partner and a state. It reads only.")
    def list_deal_registrations(partner_id: str | None = Query(None, description="Only this partner's, for example PRT-2101."),
                                state: str | None = Query(None, description="submitted or approved.")):
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_deal_registrations", {}).values()
                 if (not partner_id or x["partner_id"] == upper(partner_id)) and (not state or flat(x["state"]) == flat(state))]
        return found(items, looked_for(partner=partner_id, state=state), "deal registration")
