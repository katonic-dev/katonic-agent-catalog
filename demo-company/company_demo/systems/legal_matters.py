"""Legal, part 2 (legal/spec/02-matters.md): Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review
and Matter Budget Report, registered on the legal app, with the pack's one change, record_invoice_approval, for the
matter's responsible lawyer after the approval step. Nothing here gives a view on a dispute, decides privilege, releases a
document, changes a budget or pays."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import is_working_day
from ..seed_legal_matters import PERSONAL_DOMAINS
from ..store import now_iso
from .legal_shared import (first_up, RULES_HOLD_NOTHING, ahead, ahead_words, amt, any_word, c, draft_model, drafts_listing,
                           first_that_applies, join, long_date, long_time, measure, money_c, named, not_held, percent,
                           plural, read_answer, refused, save_draft, short_name, upper)
from .procurement_shared import cents_of

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]

# ------------------------------------------------------------------ Dispute File Summary
DFS_MARKS = ["listed", "on track", "due soon", "missed", "done", "other side", "awaiting reply", "nothing found",
             "control point", "disagree", "rules silent"]
DFS_PROPOSALS = ["for disputes counsel, the file is in order", "for disputes counsel, deadlines due soon",
                 "for disputes counsel, a deadline missed", "for disputes counsel, open points to answer",
                 "for disputes counsel, a control point first", "for disputes counsel, the records disagree",
                 "for disputes counsel, the rules do not cover it"]
SOON = 14


def dispute_summary(d: dict, m: dict, today: date) -> dict:
    docs = {x["id"]: x for x in m.get("file", [])}
    rows = []
    claim_doc = next((x["id"] for x in m.get("file", []) if x["kind"] in ("claim form", "statement of claim")), "the file")
    rows.append(measure("Claim", "DF-1", "listed", f"{m.get('claim')} Forum: {m.get('forum')}.", claim_doc,
                        amount=m.get("amount_claimed")))
    issues = m.get("issues", [])
    rows.append(measure("Issues", "DF-1", "listed", f"{plural(len(issues), 'issue')} the pleadings name: "
                        f"{'; '.join(issues)}.", "the pleadings", count=len(issues)))
    dirs = [(x, doc) for doc in m.get("file", []) for x in doc.get("directions", [])]
    dirs.sort(key=lambda p: (p[0]["due"] or "9999-12-31", p[0]["id"]))
    for x, doc in dirs:
        item = f"Deadline, {x['what']}"
        src = f"{doc['id']}, {doc['title'].lower()} of {long_date(doc['date'])}"
        if not x["due"]:
            rows.append(measure(item, "DF-8", "rules silent",
                                f"{first_up(x['what'])} \"{x['words']}\": the direction gives no date; "
                                f"{RULES_HOLD_NOTHING} (DF-8).", src, direction_id=x["id"]))
            continue
        n = ahead(today, x["due"])
        if x["party"] != "company":
            rows.append(measure(item, "DF-3", "other side", f"For the other side, by {long_date(x['due'])}, "
                                f"{ahead_words(n)}; listed for information.", src, due=x["due"], days=n))
            continue
        comp = docs.get(x.get("complied_by") or "")
        if comp and comp["date"] <= x["due"]:
            rows.append(measure(item, "DF-2", "done", f"Due {long_date(x['due'])}; done by {comp['id']} on "
                                f"{long_date(comp['date'])}.", src, due=x["due"], done_by=comp["id"]))
        elif n < 0:
            rows.append(measure(item, "DF-2", "missed", f"Due {long_date(x['due'])}, {plural(-n, 'day')} past, and no "
                                "document of the file records compliance.", src, due=x["due"], days=n))
        else:
            st = "due soon" if n <= SOON else "on track"
            edge = ", exactly 14 days" if n == SOON else ""
            rows.append(measure(item, "DF-2", st, f"Due {long_date(x['due'])}, {ahead_words(n)}{edge}.", src,
                                due=x["due"], days=n))
    hearings: dict = {}
    for doc in m.get("file", []):
        for h in doc.get("hearings", []):
            hearings.setdefault(h["event"], []).append((h["date"], doc))
    upcoming = {ev: hs for ev, hs in hearings.items() if any(dt >= today.isoformat() for dt, _ in hs)}
    split = {ev: hs for ev, hs in upcoming.items() if len({dt for dt, _ in hs}) > 1}
    if split:
        for ev, hs in split.items():
            rows.append(measure("Next hearing", "DF-4, DF-6", "disagree",
                                f"Disagree (DF-6), the {ev}: " + "; ".join(
                                    f"by {doc['id']} ({doc['title'].lower()} of {long_date(doc['date'])}), "
                                    f"{long_date(dt)}, {ahead_words(ahead(today, dt))}" for dt, doc in hs) +
                                ". Each stands after its record; neither is chosen.", join(doc["id"] for _, doc in hs),
                                ways=[{"record": doc["id"], "date": dt, "days": ahead(today, dt)} for dt, doc in hs]))
    elif upcoming:
        dt, doc, ev = min((dt, doc, ev) for ev, hs in upcoming.items() for dt, doc in hs if dt >= today.isoformat())
        n = ahead(today, dt)
        rows.append(measure("Next hearing", "DF-4", "listed", f"The {ev} on {long_date(dt)}, {ahead_words(n)}.",
                            doc["id"], date=dt, days=n))
    else:
        rows.append(measure("Next hearing", "DF-4", "nothing found", "No hearing on or after today is listed in the file.",
                            "the file"))
    opens = [x for x in m.get("file", []) if x.get("from_other_side") and x.get("asks_reply") and not x.get("replied_by")]
    for x in opens:
        n = -ahead(today, x["date"])
        rows.append(measure(f"Open point, {x['id']}", "DF-5", "awaiting reply",
                            f"{x['title']} of {long_date(x['date'])} from the other side; no reply in the file, "
                            f"{plural(n, 'day')} since it was received.", x["id"], days=n))
    if not opens:
        rows.append(measure("Open points", "DF-5", "nothing found", "No letter of the other side waits for a reply.",
                            "the file"))
    sent = [(e, docs.get(e["document_id"])) for e in m.get("correspondence_log", []) if e.get("outside")]
    sent = [(e, x) for e, x in sent if x and x.get("privileged")]
    for e, x in sent:
        rows.append(measure(f"Privileged document sent outside, {x['id']}", "DF-7", "control point",
                            f"{x['title']} by {named(d, x['author'])}, marked privileged, is logged as sent to "
                            f"{e['sent_to']} on {long_date(e['sent_on'])}. The row names the record and no motive.",
                            x["id"], sent_on=e["sent_on"]))
    if not sent:
        rows.append(measure("Privileged documents sent outside", "DF-7", "nothing found",
                            "The correspondence log shows no document marked privileged sent outside.",
                            "the correspondence log"))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), DFS_PROPOSALS[6]), (("disagree",), DFS_PROPOSALS[5]),
                                   (("control point",), DFS_PROPOSALS[4]), (("missed",), DFS_PROPOSALS[2]),
                                   (("due soon",), DFS_PROPOSALS[1]), (("awaiting reply",), DFS_PROPOSALS[3])],
                                  DFS_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal}


# ------------------------------------------------------------------ Privilege Review Check
PRV_MARKS = ["flagged", "shared outside", "not flagged", "control point", "disagree", "rules silent"]
PRV_PROPOSALS = ["for disputes counsel, no document flagged", "for disputes counsel, documents to review for privilege",
                 "for disputes counsel, a control point first", "for disputes counsel, the records disagree",
                 "for disputes counsel, the rules do not cover it"]


def lawyer_list(d: dict) -> dict:
    people = sorted(e["id"] for e in d.get("rg_employees", {}).values()
                    if e.get("department_id") == "DEP-25" and "counsel" in e.get("title", ""))
    firms = sorted({e["firm_id"] for e in d.get("lg_engagements", {}).values()})
    domains = sorted({(d.get("rg_vendors", {}).get(f) or {}).get("email_domain") for f in firms} - {None})
    return {"in_house_lawyers": people, "firms": firms, "firm_domains": domains}


def address_kind(addr: str, lawyers: dict, matter: dict) -> str:
    if addr.startswith("EMP-"):
        return "lawyer" if addr in lawyers["in_house_lawyers"] else "company"
    dom = addr.split("@")[-1]
    if dom in lawyers["firm_domains"]:
        return "lawyer"
    if dom in PERSONAL_DOMAINS:
        return "personal"
    return "other side" if dom == matter.get("other_side_domain") else "third party"


def flags_of(author: str, recipients: list, mark: bool, lawyers: dict, matter: dict) -> dict:
    kinds = {r: address_kind(r, lawyers, matter) for r in recipients}
    reasons = []
    if address_kind(author, lawyers, matter) == "lawyer":
        reasons.append("a lawyer is the author")
    if any(k == "lawyer" for k in kinds.values()):
        reasons.append("a lawyer is a recipient")
    if mark:
        reasons.append("marked privileged" + ("" if reasons else ", no lawyer"))
    outside = [r.split("@")[-1] for r, k in kinds.items() if k in ("other side", "third party")]
    personal = [r for r, k in kinds.items() if k == "personal"]
    standing = ("rules silent" if personal else "shared outside" if reasons and outside else
                "flagged" if reasons else "not flagged")
    return {"reasons": reasons, "outside_domains": outside, "personal": personal, "standing": standing}


def privilege_check(d: dict, batch: dict) -> dict:
    matter = d.get("lg_matters", {}).get(batch["matter_id"], {})
    lawyers = lawyer_list(d)
    rows, worked = [], []
    for doc in batch.get("documents", []):
        who = f"{doc['author']} to {join(doc['recipients']) if doc['recipients'] else 'no recipient'}, {long_date(doc['date'])}"
        item = f"{doc['id']}, {doc['title']}"
        ways = [("the record", doc["author"])]
        if doc.get("header_author") and doc["header_author"] != doc["author"]:
            ways.append(("the header", doc["header_author"]))
        res = [(rec, a, flags_of(a, doc["recipients"], doc["marked_privileged"], lawyers, matter)) for rec, a in ways]
        worked.append({"document_id": doc["id"], "ways": [{"record": rec, "author": a, **f} for rec, a, f in res]})

        def reason_words(f):
            s = join(f["reasons"]) if f["reasons"] else "no lawyer and no mark"
            if f["outside_domains"]:
                s += ("; shared outside with " if f["reasons"] else "; sent to ") + join(f["outside_domains"])
            return s
        if len(res) > 1:
            rows.append(measure(item, "PV-6", "disagree", "Disagree (PV-6): " + "; ".join(
                f"by {rec} the author is {a}: {reason_words(f)}, {f['standing']}" for rec, a, f in res) +
                ". Neither is chosen.", who))
        else:
            f = res[0][2]
            if f["standing"] == "rules silent":
                rows.append(measure(item, "PV-7", "rules silent",
                                    f"A recipient at a personal address ({join(f['personal'])}); {RULES_HOLD_NOTHING} (PV-7).",
                                    who))
            else:
                rule = {"flagged": "PV-2", "shared outside": "PV-2, PV-4", "not flagged": "PV-3"}[f["standing"]]
                rows.append(measure(item, rule, f["standing"], reason_words(f).capitalize() + ".", who,
                                    reasons=f["reasons"], outside=f["outside_domains"]))
        if doc.get("produced") and any(f["reasons"] for _, _, f in res):
            rows.append(measure(f"Produced before, {doc['id']}", "PV-5", "control point",
                                f"{doc['id']} is flagged and was produced to the other side on "
                                f"{long_date(doc['produced']['on'])} in {doc['produced']['production']}. The row names the "
                                "record and no motive.", who, produced_on=doc["produced"]["on"]))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), PRV_PROPOSALS[4]), (("disagree",), PRV_PROPOSALS[3]),
                                   (("control point",), PRV_PROPOSALS[2]), (("flagged", "shared outside"), PRV_PROPOSALS[1])],
                                  PRV_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal, "documents_worked_out": worked, "lawyer_list": lawyers}


# ------------------------------------------------------------------ Outside Counsel Invoice Review
OCI_MARKS = ["within", "over the rate", "over the daily limit", "not chargeable", "needs approval", "over the cap",
             "as invoiced", "reduced", "nothing found", "control point", "disagree", "rules silent"]
OCI_PROPOSALS = ["for the responsible lawyer, approve as invoiced", "for the responsible lawyer, approve with reductions",
                 "for the responsible lawyer, above the agreed cap", "for the responsible lawyer, a control point first",
                 "for the responsible lawyer, the records disagree", "for the responsible lawyer, the rules do not cover it"]
APPROVING = OCI_PROPOSALS[:2]
DAY_LIMIT = 8.0
EXPENSE_LIMIT = 500.00


def fees_c(inv: dict) -> int:
    return sum(cents_of(e["hours"], e["rate"]) for e in inv.get("entries", []))


def total_c(inv: dict) -> int:
    return fees_c(inv) + sum(c(x["amount"]) for x in inv.get("expenses", [])) + sum(c(x["amount"]) for x in inv.get("charges", []))


def earlier_invoices(d: dict, inv: dict) -> list[dict]:
    """The engagement's invoices before this one: by date, and by id where two hold the same date."""
    return [x for x in d.get("lg_counsel_invoices", {}).values()
            if x["engagement_id"] == inv["engagement_id"] and (x["date"], x["id"]) < (inv["date"], inv["id"])]


def invoice_review(d: dict, inv: dict) -> dict:
    eng = d.get("lg_engagements", {}).get(inv["engagement_id"], {})
    rates = eng.get("rates", {})
    rows, reductions = [], []
    over = [(e, cents_of(e["hours"], e["rate"] - rates.get(e["grade"], e["rate"])))
            for e in inv["entries"] if e["rate"] > rates.get(e["grade"], e["rate"])]
    if over:
        red = sum(x for _, x in over)
        reductions.append(("BG-1", red))
        rows.append(measure("Rates", "BG-1", "over the rate", first_up("; ".join(
            f"{e['grade']} {e['hours']:.1f} h on {long_date(e['date'])} at {money_c(c(e['rate']))}, "
            f"{money_c(c(e['rate'] - rates[e['grade']]))} above the agreed {money_c(c(rates[e['grade']]))}: "
            f"{money_c(x)} over" for e, x in over)) + ".", "the engagement's rates", overcharge=amt(red)))
    else:
        rows.append(measure("Rates", "BG-1", "within", "Every entry is billed at the engagement's rate for its grade.",
                            "the engagement's rates", overcharge=0.0))
    by_day: dict = {}
    for e in inv["entries"]:
        by_day.setdefault((e["timekeeper"], e["date"]), []).append(e)
    long_days = []
    most = max((sum(x["hours"] for x in es), k) for k, es in by_day.items()) if by_day else (0, None)
    for (tk, day), es in sorted(by_day.items(), key=lambda x: x[0][1]):
        h = round(sum(x["hours"] for x in es), 1)
        if h > DAY_LIMIT:
            extra = round(h - DAY_LIMIT, 1)
            red = cents_of(extra, rates.get(es[0]["grade"], es[0]["rate"]))
            long_days.append((tk, es[0]["grade"], day, h, extra, red))
    if long_days:
        red = sum(x[5] for x in long_days)
        reductions.append(("BG-2", red))
        rows.append(measure("Daily hours", "BG-2", "over the daily limit", first_up("; ".join(
            f"{g} {h:.1f} h on {long_date(day)}, {ex:.1f} h over the 8.0 allowed: {money_c(r)}"
            for _, g, day, h, ex, r in long_days)) + ".", "the time entries", reduction=amt(red)))
    else:
        h, key = most
        edge = ", exactly the limit" if round(h, 1) == DAY_LIMIT else ""
        rows.append(measure("Daily hours", "BG-2", "within",
                            f"The most one timekeeper bills in a day is {h:.1f} h ({key[1] and long_date(key[1])}){edge}; "
                            "within 8.0.", "the time entries"))
    nc = [e for e in inv["entries"] if e.get("kind", "work") != "work"]
    if nc:
        red = sum(cents_of(e["hours"], e["rate"]) for e in nc)
        reductions.append(("BG-3", red))
        rows.append(measure("Not chargeable", "BG-3", "not chargeable", first_up("; ".join(
            f"{e['kind']}: {e['task']}, {e['grade']} {e['hours']:.1f} h, {money_c(cents_of(e['hours'], e['rate']))}"
            for e in nc)) + ".", "the time entries", reduction=amt(red)))
    else:
        rows.append(measure("Not chargeable", "BG-3", "nothing found", "No training, file opening or billing work is "
                            "charged.", "the time entries"))
    exps = inv.get("expenses", [])
    unapproved = [x for x in exps if c(x["amount"]) > c(EXPENSE_LIMIT) and not x.get("prior_approval")]
    if unapproved:
        red = sum(c(x["amount"]) for x in unapproved)
        reductions.append(("BG-4", red))
        rows.append(measure("Expenses", "BG-4", "needs approval", first_up("; ".join(
            f"{x['kind']} {money_c(c(x['amount']))} with no prior approval" for x in unapproved)) + ".", "the expenses",
            reduction=amt(red)))
    elif exps:
        rows.append(measure("Expenses", "BG-4", "within", first_up("; ".join(
            f"{x['kind']} {money_c(c(x['amount']))}" + (", exactly USD 500.00, no approval needed"
                                                         if c(x["amount"]) == c(EXPENSE_LIMIT) else "") for x in exps)) + ".",
            "the expenses"))
    else:
        rows.append(measure("Expenses", "BG-4", "nothing found", "No expense is charged.", "the expenses"))
    earlier = earlier_invoices(d, inv)
    before = sum(fees_c(x) for x in earlier)
    to_date = before + fees_c(inv)
    cap = c(eng.get("fees_estimate"))
    pct = percent(to_date, cap)
    cap_facts = {"before": amt(before), "this_invoice": amt(fees_c(inv)), "to_date": amt(to_date), "cap": amt(cap),
                 "percent": pct}
    if to_date > cap:
        rows.append(measure("Fees against the cap", "BG-5", "over the cap",
                            f"Fees to date {money_c(to_date)} ({money_c(before)} before and {money_c(fees_c(inv))} on this "
                            f"invoice) of the estimate {money_c(cap)}, {pct:.1f}%, {money_c(to_date - cap)} above.",
                            eng.get("id", "the engagement"), above=amt(to_date - cap), **cap_facts))
    else:
        rows.append(measure("Fees against the cap", "BG-5", "within",
                            f"Fees to date {money_c(to_date)} of the estimate {money_c(cap)}, {pct:.1f}%" +
                            (", the success fee left out" if inv.get("charges") else "") + ".",
                            eng.get("id", "the engagement"), **cap_facts))
    stated, summed = c(inv["stated_total"]), total_c(inv)
    if stated != summed:
        rows.append(measure("Invoice total", "BG-6", "disagree",
                            f"Disagree (BG-6): the invoice states {money_c(stated)}; its entries, expenses and charges come "
                            f"to {money_c(summed)}; {money_c(abs(stated - summed))} apart. Neither is chosen.",
                            "the invoice", stated=amt(stated), summed=amt(summed)))
    else:
        rows.append(measure("Invoice total", "BG-6", "within", f"The stated total {money_c(stated)} is the sum of the "
                            "entries, expenses and charges.", "the invoice", stated=amt(stated)))
    keys = {}
    for x in earlier:
        for e in x["entries"]:
            keys[(e["grade"], e["date"], e["hours"], e["task"])] = x["id"]
    dups = [(e, keys[(e["grade"], e["date"], e["hours"], e["task"])]) for e in inv["entries"]
            if (e["grade"], e["date"], e["hours"], e["task"]) in keys]
    for e, other in dups:
        rows.append(measure(f"Possible duplicate, {long_date(e['date'])}", "BG-7", "control point",
                            f"{first_up(e['grade'])} {e['hours']:.1f} h on {long_date(e['date'])}, {e['task']}, is also "
                            f"billed on {other}. The row names the record and no motive.", other, other_invoice=other))
    if not dups:
        rows.append(measure("Possible duplicates", "BG-7", "nothing found", "No entry is billed on an earlier invoice of "
                            "the engagement.", "the earlier invoices"))
    for x in inv.get("charges", []):
        rows.append(measure(f"Outside the guidelines, {x['kind']}", "BG-8", "rules silent",
                            f"{first_up(x['words'])}, {money_c(c(x['amount']))}: a charge the engagement and the "
                            f"guidelines do not hold; {RULES_HOLD_NOTHING} (BG-8).", "the invoice", amount=x["amount"]))
    if not inv.get("charges"):
        rows.append(measure("Outside the guidelines", "BG-8", "nothing found", "No charge outside the entries and "
                            "expenses.", "the invoice"))
    red = sum(x for _, x in reductions)
    amounts = [("the stated total", stated - red)] + ([("the entries", summed - red)] if stated != summed else [])
    if len(amounts) > 1:
        rows.append(measure("Amount the rules give", "BG-9", "disagree", "Disagree (BG-6): " + "; ".join(
            f"by {r}, {money_c(a)}" for r, a in amounts) + (f", less {money_c(red)} reduced" if red else "") + ".",
            "the invoice", ways=[{"record": r, "amount": amt(a)} for r, a in amounts]))
    else:
        rows.append(measure("Amount the rules give", "BG-9", "reduced" if red else "as invoiced",
                            f"{money_c(amounts[0][1])}" + (f", the stated {money_c(stated)} less {money_c(red)} reduced "
                                                           f"({join(r for r, _ in reductions)})" if red else ", as invoiced")
                            + ".", "the invoice", amount=amt(amounts[0][1]), reductions=amt(red)))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), OCI_PROPOSALS[5]), (("disagree",), OCI_PROPOSALS[4]),
                                   (("control point",), OCI_PROPOSALS[3]), (("over the cap",), OCI_PROPOSALS[2]),
                                   (("over the rate", "over the daily limit", "not chargeable", "needs approval"),
                                    OCI_PROPOSALS[1])], OCI_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal, "reductions": amt(red),
            "amount_the_rules_give": amt(amounts[0][1]) if len(amounts) == 1 else None,
            "amounts_each_way": [{"record": r, "amount": amt(a)} for r, a in amounts], "fees_against_the_cap": cap_facts}


# ------------------------------------------------------------------ Matter Budget Report
MBR_MARKS = ["within", "near", "over", "control point", "disagree", "rules silent"]
MBR_PROPOSALS = ["for the responsible lawyer, within budget", "for the responsible lawyer, near the budget",
                 "for the responsible lawyer, over budget", "for the responsible lawyer, a control point first",
                 "for the responsible lawyer, the records disagree", "for the responsible lawyer, the rules do not cover it"]


def band(spend: int, budget: int) -> tuple[str, float | None]:
    p = percent(spend, budget)
    if p is None:
        return "over" if spend else "within", p
    if spend * 100 < budget * 80:
        return "within", p
    return ("near" if spend <= budget else "over"), p


def month_of(text, today: date) -> tuple[int, int]:
    t = str(text or "").strip()
    if t.lower() in ("", "today", "-"):
        y, m = today.year, today.month - 1
        return (y - 1, 12) if m == 0 else (y, m)
    y, m = "", 0
    if len(t) == 7 and t[4] == "-":
        y, m = t[:4], int(t[5:]) if t[5:].isascii() and t[5:].isdigit() else 0
    parts = t.replace(",", " ").split()
    if len(parts) == 2:
        for i, name in enumerate(MONTHS):
            if parts[0].lower() in (name.lower(), name[:3].lower()):
                y, m = parts[1], i + 1
    if len(y) == 4 and y.isascii() and y.isdigit() and 2000 <= int(y) <= 2100 and 1 <= m <= 12:
        return int(y), m
    raise HTTPException(422, f"{t} is not a month. Send October 2026, 2026-10, or today for the month before the "
                             "company's date. Nothing was saved.")


def month_bounds(y: int, m: int) -> tuple[str, str]:
    first = date(y, m, 1)
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return first.isoformat(), (nxt - timedelta(days=1)).isoformat()


def budget_report(d: dict, mat: dict, y: int, mo: int) -> dict:
    first, last = month_bounds(y, mo)
    invs = sorted([x for x in d.get("lg_counsel_invoices", {}).values()
                   if x["matter_id"] == mat["id"] and x["date"] <= last], key=lambda x: (x["date"], x["id"]))
    spend: dict = {}
    month_spend = 0
    for x in invs:
        for e in x["entries"]:
            spend[e["phase"]] = spend.get(e["phase"], 0) + cents_of(e["hours"], e["rate"])
        for e in x.get("expenses", []) + x.get("charges", []):
            spend[e["phase"]] = spend.get(e["phase"], 0) + c(e["amount"])
        if x["date"] >= first:
            month_spend += total_c(x)
    rows = []
    phases = [b["phase"] for b in mat["budget"]]
    for b in mat["budget"]:
        s, bud = spend.get(b["phase"], 0), c(b["amount"])
        st, p = band(s, bud)
        edge = ", exactly the budget" if s == bud else ", exactly 80.0%" if s * 100 == bud * 80 else ""
        rows.append(measure(first_up(b["phase"]), "MB-2, MB-3", st,
                            f"Budget {money_c(bud)}; spend {money_c(s)}; {p:.1f}%{edge}, {st}.", f"{p:.1f}%",
                            budget=amt(bud), spend=amt(s), percent=p))
    for ph in [ph for ph in spend if ph not in phases]:
        rows.append(measure(first_up(ph), "MB-7", "rules silent",
                            f"Spend {money_c(spend[ph])} in a phase the budget does not hold; {RULES_HOLD_NOTHING} (MB-7); "
                            "it is counted in the total.", "-", spend=amt(spend[ph])))
    engaged = {e["id"]: e for e in d.get("lg_engagements", {}).values() if e["matter_id"] == mat["id"]}
    for x in invs:
        if x.get("engagement_id") not in engaged:
            rows.append(measure(f"Firm not engaged, {x['id']}", "MB-6", "control point",
                                f"{x['id']} from {named(d, x['firm_id'])}, {money_c(total_c(x))} dated "
                                f"{long_date(x['date'])}, on {mat['id']} with no engagement on it; its spend is counted. The "
                                "row names the record and no motive.", "-", invoice_id=x["id"], amount=amt(total_c(x))))
    total = sum(spend.values())
    record_total = sum(c(b["amount"]) for b in mat["budget"])
    ways = [("the budget record", record_total)]
    for e in engaged.values():
        if c(e["fees_estimate"]) != record_total:
            ways.append((f"{e['id']}'s fees estimate", c(e["fees_estimate"])))
    worked = [(r, b_, *band(total, b_)) for r, b_ in ways]
    month_words = f"the month's spend {money_c(month_spend)}"
    if len({w_[2] for w_ in worked}) > 1 or len(worked) > 1:
        rows.append(measure("Matter total", "MB-4, MB-5", "disagree", f"Disagree (MB-5): spend {money_c(total)}; " +
                            "; ".join(f"by {r}, of {money_c(b_)}, {p:.1f}%, {st}" for r, b_, st, p in worked) +
                            f". Neither is chosen; {month_words}.", "; ".join(f"{p:.1f}%" for *_, p in worked),
                            ways=[{"record": r, "budget": amt(b_), "percent": p, "standing": st} for r, b_, st, p in worked],
                            spend=amt(total), month_spend=amt(month_spend)))
    else:
        r, b_, st, p = worked[0]
        rows.append(measure("Matter total", "MB-4", st, f"Spend {money_c(total)} of {money_c(b_)}, {p:.1f}%, {st}; "
                            f"{month_words}.", f"{p:.1f}%", spend=amt(total), budget=amt(b_), percent=p,
                            month_spend=amt(month_spend)))
    proposal = first_that_applies([x["standing"] for x in rows],
                                  [(("rules silent",), MBR_PROPOSALS[5]), (("disagree",), MBR_PROPOSALS[4]),
                                   (("control point",), MBR_PROPOSALS[3]), (("over",), MBR_PROPOSALS[2]),
                                   (("near",), MBR_PROPOSALS[1])], MBR_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal, "invoices_read": [x["id"] for x in invs], "spend_by_phase":
            {k: amt(v) for k, v in spend.items()}, "total": amt(total), "month_spend": amt(month_spend)}


# ================================================================== the operations
DisputeSummary = draft_model("DisputeFileSummary", [
    ("item", "The item: Claim, Issues, Deadline, <what>, Next hearing, Open point, <document> or Open points, Privileged "
             "document sent outside, <document> or Privileged documents sent outside."),
    ("what_the_file_shows", "What the file shows, with the dates and days the system gave."),
    ("document", "The document of the file the row rests on.")], DFS_MARKS, DFS_PROPOSALS)
PrivilegeCheck = draft_model("PrivilegeReviewCheck", [
    ("document", "The document (PRV-4502-01, The claim and our position), or Produced before, <document>."),
    ("author_recipients_and_date", "The author, the recipients and the date."),
    ("reasons", "The reasons it is flagged, or that it is not.")], PRV_MARKS, PRV_PROPOSALS)
InvoiceReview = draft_model("CounselInvoiceReview", [
    ("check", "The check: Rates, Daily hours, Not chargeable, Expenses, Fees against the cap, Invoice total, Possible "
              "duplicate(s), Outside the guidelines, Amount the rules give."),
    ("what_the_invoice_shows", "What the invoice shows, with the figures the system gave."),
    ("rule", "The rule, BG-1 to BG-9.")], OCI_MARKS, OCI_PROPOSALS)
BudgetReport = draft_model("MatterBudgetReport", [
    ("phase_or_check", "The phase, Firm not engaged, <invoice>, or Matter total."),
    ("budget_and_spend", "The budget and the spend, each way where two."),
    ("share", "The share in percent.")], MBR_MARKS, MBR_PROPOSALS,
    head={"month": (str, Field("", description="The month, for example October 2026; empty is the month before the "
                                                "company's date."))})


class InvoiceApproval(ForgivingModel):
    approved_by: str = Field(..., min_length=1, description="The employee id of the matter's responsible lawyer who "
                                                           "approved at the approval step, for example EMP-3442.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    def matter_of(ident) -> dict:
        mid = upper(ident)
        m = d().get("lg_matters", {}).get(mid)
        if m is None:
            raise not_held("matter", mid, "Matters are MAT-4401 to MAT-4498.")
        return m

    def dispute_of(ident) -> dict:
        m = matter_of(ident)
        if m.get("kind") != "dispute":
            raise refused(f"{m['id']} is an {m['kind']} matter. A dispute file summary covers a dispute. Nothing was saved."
                          if m["kind"][0] in "aeiou" else
                          f"{m['id']} is a {m['kind']} matter. A dispute file summary covers a dispute. Nothing was saved.")
        if m.get("state") != "open":
            raise refused(f"{m['id']} is closed. A dispute file summary covers an open dispute. Nothing was saved.")
        return m

    mat_p = Path(..., description="The matter's id, for example MAT-4401.")

    @reg(app, "get", "/matters", "list_matters", "List the matters",
         "List the legal matters, each with its kind (dispute, advisory or transaction), title, entity, the other side, "
         "the responsible lawyer, the firm engaged, its state and whether it holds a budget. Filters, all optional: kind, "
         "state, responsible_lawyer_id and words (any word of the title or the other side). It reads only.")
    def list_matters(kind: str | None = Query(None, description="dispute, advisory or transaction."),
                     state: str | None = Query(None, description="open or closed."),
                     responsible_lawyer_id: str | None = Query(None, description="An employee id."),
                     words: str | None = Query(None, description="Words to look for.")):
        items = [{"id": m["id"], "kind": m["kind"], "title": m["title"], "entity_id": m.get("entity_id"),
                  "other_side": m.get("other_side"), "responsible_lawyer_id": m["responsible_lawyer_id"],
                  "firm_id": m.get("firm_id"), "state": m["state"], "has_budget": bool(m.get("budget"))}
                 for m in d().get("lg_matters", {}).values()
                 if (not kind or m["kind"] == kind.strip().lower()) and (not state or m["state"] == state.strip().lower())
                 and (not responsible_lawyer_id or m["responsible_lawyer_id"] == upper(responsible_lawyer_id))
                 and any_word(words, m["title"], m.get("other_side"))]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'matter')}." if items else "No matter held matches."}

    @reg(app, "get", "/dispute-file-summaries/{matter_id}", "get_dispute_file_summary",
         "Get a dispute's file with every rule worked out",
         "Read one open dispute matter, whole, in one call: its title, the company's side, the other side, the amount "
         "claimed, the forum, the responsible lawyer, the firm, the issues and its file (each document with its kind, "
         "title, date, author, privileged mark, the directions of each order with their dates and compliance, the "
         "hearings and letters) and the correspondence log. Then under added_by_the_company: rule_measures in the order of "
         "the table (Claim; Issues; each deadline in date order, those with no date last; Next hearing; each open point; "
         "each privileged document sent outside), each with a standing in the words of the marks (listed, on track, due "
         "soon, missed, done, other side, awaiting reply, nothing found, control point, disagree, rules silent), and "
         "proposal_the_rules_give. A deadline 14 days ahead or less is due soon: exactly 14 is due soon. Where two "
         "documents give two dates for a hearing both stand. A matter not held answers 404; a matter that is not a "
         "dispute 409 (\"MAT-4411 is an advisory matter. A dispute file summary covers a dispute.\"). It gives no view on "
         "the merits and files nothing.")
    def get_dispute_file_summary(matter_id: str = mat_p):
        m = dispute_of(matter_id)
        r = dispute_summary(d(), m, today())
        return read_answer(m, {"summary_drafts": "dispute file summaries", "budget_drafts": "budget reports"},
                           {"rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                           responsible_lawyer=named(d(), m["responsible_lawyer_id"]), firm=named(d(), m.get("firm_id")),
                           entity=named(d(), m.get("entity_id")))

    @reg(app, "get", "/dispute-file-summaries/{matter_id}/reviews", "list_dispute_file_summaries",
         "List the summaries saved on a dispute",
         "Read every dispute file summary saved on one matter, oldest first, with version, author, time, rows, proposal "
         "and summary. With none saved the list is empty and a sentence says so. A matter not held answers 404.")
    def list_dispute_file_summaries(matter_id: str = mat_p):
        m = matter_of(matter_id)
        return drafts_listing(m.get("summary_drafts", []), m["id"], "dispute file summary")

    @reg(app, "post", "/dispute-file-summaries/{matter_id}/reviews", "save_dispute_file_summary",
         "Save a dispute file summary for disputes counsel (draft)",
         "Save the summary of one dispute's file: the rows in the order of the table, each with the item, what the file "
         "shows, the document and a mark (listed, on track, due soon, missed, done, other side, awaiting reply, nothing "
         "found, control point, disagree, rules silent), the proposal and an optional summary. A draft kept on the matter. "
         "It files nothing and writes to no one. Refused with 422 when a mark or the proposal is not one of the words "
         "given; 404 for a matter not held; 409 for a matter that is not an open dispute.")
    def save_dispute_file_summary(body: DisputeSummary, matter_id: str = mat_p):
        m = dispute_of(matter_id)
        return save_draft(st, m, "summary_drafts", body, "matter_id", m["id"], "Dispute file summary",
                          "Nothing was filed or sent.")

    # ---------------------------------------------------------------- Privilege Review Check
    def batch_of(ident, complete=True) -> dict:
        bid = upper(ident)
        b = d().get("lg_review_batches", {}).get(bid)
        if b is None:
            raise not_held("review batch", bid, "Review batches start at PRV-4501.")
        if complete and b.get("state") != "complete":
            raise refused(f"{bid} is still being collected. A review batch is checked once its collection is complete. "
                          "Nothing was saved.")
        return b

    prv_p = Path(..., description="The batch's id, for example PRV-4501.")

    @reg(app, "get", "/review-batches", "list_review_batches", "List the review batches",
         "List the batches of documents collected for review, each with its matter, who collected it and when, its state "
         "(complete or being collected) and the number of documents. Filter, optional: matter_id. It reads only and gives "
         "no document's contents.")
    def list_review_batches(matter_id: str | None = Query(None, description="A matter id.")):
        items = [{"id": b["id"], "matter_id": b["matter_id"], "collected_by": b["collected_by"],
                  "collected_at": b["collected_at"], "state": b["state"], "documents": len(b["documents"])}
                 for b in d().get("lg_review_batches", {}).values() if not matter_id or b["matter_id"] == upper(matter_id)]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'batch', 'batches')}." if items else "No review batch matches."}

    @reg(app, "get", "/privilege-review-checks/{batch_id}", "get_privilege_review_check",
         "Get a review batch with every privilege rule worked out",
         "Read one complete review batch, whole, in one call: its matter, who collected it and when, and each document "
         "with its date, kind, title, author, the author its header gives where it differs, recipients, privileged mark "
         "and any earlier production; the lawyer list (the in-house lawyers, and the email domains of the firms engaged on "
         "the company's matters). Then under added_by_the_company: each document's reasons for a lawyer's review by each "
         "record, rule_measures in the order of the batch with a standing in the words of the marks (flagged, shared "
         "outside, not flagged, control point, disagree, rules silent), a control point row after a flagged document "
         "already produced, and proposal_the_rules_give. It names authors, recipients, dates, titles and reasons only, "
         "never a document's contents. A batch not held answers 404; a batch still being collected 409. It decides no "
         "privilege and releases nothing.")
    def get_privilege_review_check(batch_id: str = prv_p):
        b = batch_of(batch_id)
        r = privilege_check(d(), b)
        return read_answer(b, {"check_drafts": "privilege review checks"},
                           {"documents_worked_out": r["documents_worked_out"], "rule_measures": r["rows"],
                            "proposal_the_rules_give": r["proposal"]},
                           lawyer_list=r["lawyer_list"], matter_title=d().get("lg_matters", {}).get(b["matter_id"], {}).get("title"))

    @reg(app, "get", "/privilege-review-checks/{batch_id}/reviews", "list_privilege_review_checks",
         "List the privilege checks saved on a batch",
         "Read every privilege review check saved on one batch, oldest first, with version, author, time, rows, proposal "
         "and summary. With none saved the list is empty and a sentence says so. A batch not held answers 404.")
    def list_privilege_review_checks(batch_id: str = prv_p):
        b = batch_of(batch_id, complete=False)
        return drafts_listing(b.get("check_drafts", []), b["id"], "privilege review check")

    @reg(app, "post", "/privilege-review-checks/{batch_id}/reviews", "save_privilege_review_check",
         "Save a privilege review check for disputes counsel (draft)",
         "Save the privilege check of one batch: one row per document in the batch's order, each with the document, the "
         "author, recipients and date, the reasons and a mark (flagged, shared outside, not flagged, control point, "
         "disagree, rules silent), the proposal and an optional summary. A draft kept on the batch. It decides no "
         "privilege and releases no document. Refused with 422 when a mark or the proposal is not one of the words given; "
         "404 for a batch not held; 409 for a batch still being collected.")
    def save_privilege_review_check(body: PrivilegeCheck, batch_id: str = prv_p):
        b = batch_of(batch_id)
        return save_draft(st, b, "check_drafts", body, "batch_id", b["id"], "Privilege review check",
                          "No privilege was decided and no document was released.")

    # ---------------------------------------------------------------- Outside Counsel Invoice Review
    def invoice_of(ident, open_only=True) -> dict:
        oid = upper(ident)
        x = d().get("lg_counsel_invoices", {}).get(oid)
        if x is None:
            raise not_held("law firm invoice", oid, "Invoices start at OCI-4601.")
        if open_only and x.get("state") == "approved for payment":
            a = x.get("approval") or {}
            raise refused(f"{oid} was approved for payment on {long_date(a.get('approved_at', ''))} by "
                          f"{a.get('approved_by')}. A review covers an invoice not yet approved. Nothing was saved.")
        if open_only and not x.get("engagement_id"):
            raise refused(f"{oid} names no engagement on {x['matter_id']}. An invoice is reviewed against its engagement; "
                          "the legal operations manager settles it first. Nothing was saved.")
        return x

    oci_p = Path(..., description="The invoice's id, for example OCI-4601.")

    @reg(app, "get", "/engagements", "list_engagements", "List the outside counsel engagements",
         "List the engagements of law firms, each with the firm, the matter, the start date, the fees estimate (the cap "
         "of BG-5) and the rates by grade. Filters, both optional: firm_id and matter_id. It reads only.")
    def list_engagements(firm_id: str | None = Query(None, description="A firm's vendor id, for example VEN-590."),
                         matter_id: str | None = Query(None, description="A matter id.")):
        items = [e for e in d().get("lg_engagements", {}).values()
                 if (not firm_id or e["firm_id"] == upper(firm_id)) and (not matter_id or e["matter_id"] == upper(matter_id))]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'engagement')}." if items else "No engagement matches."}

    @reg(app, "get", "/counsel-invoices", "list_counsel_invoices", "List the law firm invoices",
         "List the law firms' invoices, each with the firm, the matter, the engagement, the firm's number, the date, the "
         "stated total and the state (received, or approved for payment with who approved it, when and the amount). "
         "Filters, all optional: firm_id, matter_id and state. It reads only.")
    def list_counsel_invoices(firm_id: str | None = Query(None, description="A firm's vendor id."),
                              matter_id: str | None = Query(None, description="A matter id."),
                              state: str | None = Query(None, description="received, or approved for payment.")):
        items = [{k: x.get(k) for k in ("id", "firm_id", "matter_id", "engagement_id", "invoice_number", "date",
                                        "stated_total", "state", "approval")}
                 for x in d().get("lg_counsel_invoices", {}).values()
                 if (not firm_id or x["firm_id"] == upper(firm_id)) and (not matter_id or x["matter_id"] == upper(matter_id))
                 and (not state or x["state"] == state.strip().lower())]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'invoice')}." if items else "No invoice held matches."}

    @reg(app, "get", "/counsel-invoice-reviews/{invoice_id}", "get_counsel_invoice_review",
         "Get a law firm invoice with every billing guideline worked out",
         "Read one law firm invoice not yet approved, whole, in one call: the firm, the matter with its responsible lawyer, "
         "the engagement with its rates by grade and fees estimate, each time entry (timekeeper, grade, date, hours, rate "
         "billed, task, kind and phase), each expense and other charge, the stated total, and the earlier invoices of the "
         "engagement. Then under added_by_the_company: rule_measures in the order of the table (Rates; Daily hours; Not "
         "chargeable; Expenses; Fees against the cap; Invoice total; Possible duplicates; Outside the guidelines; Amount "
         "the rules give), each with a standing in the words of the marks (within, over the rate, over the daily limit, "
         "not chargeable, needs approval, over the cap, as invoiced, reduced, nothing found, control point, disagree, rules "
         "silent); the reductions and the amount the rules give, each way where the stated total and the entries differ; "
         "and proposal_the_rules_give. Exactly 8.0 hours a day and an expense of exactly USD 500.00 are within. An invoice "
         "not held answers 404; one already approved, or on no engagement, 409. It approves and pays nothing.")
    def get_counsel_invoice_review(invoice_id: str = oci_p):
        x = invoice_of(invoice_id)
        r = invoice_review(d(), x)
        mat = d().get("lg_matters", {}).get(x["matter_id"], {})
        return read_answer(x, {"review_drafts": "invoice reviews"},
                           {"reductions": r["reductions"], "amount_the_rules_give": r["amount_the_rules_give"],
                            "amounts_each_way": r["amounts_each_way"], "fees_against_the_cap": r["fees_against_the_cap"],
                            "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                           firm=named(d(), x["firm_id"]), matter_title=mat.get("title"),
                           responsible_lawyer_id=mat.get("responsible_lawyer_id"),
                           responsible_lawyer=named(d(), mat.get("responsible_lawyer_id")),
                           engagement=d().get("lg_engagements", {}).get(x["engagement_id"]),
                           earlier_invoices=[y["id"] for y in earlier_invoices(d(), x)])

    @reg(app, "get", "/counsel-invoice-reviews/{invoice_id}/reviews", "list_counsel_invoice_reviews",
         "List the reviews saved on a law firm invoice",
         "Read every review saved on one invoice, oldest first, with version, author, time, rows, proposal and summary. "
         "With none saved the list is empty and a sentence says so. An invoice not held answers 404.")
    def list_counsel_invoice_reviews(invoice_id: str = oci_p):
        x = invoice_of(invoice_id, open_only=False)
        return drafts_listing(x.get("review_drafts", []), x["id"], "invoice review")

    @reg(app, "post", "/counsel-invoice-reviews/{invoice_id}/reviews", "save_counsel_invoice_review",
         "Save an invoice review for the responsible lawyer (draft)",
         "Save the review of one law firm invoice: the rows in the order of the table, each with the check, what the "
         "invoice shows, the rule and a mark (within, over the rate, over the daily limit, not chargeable, needs approval, "
         "over the cap, as invoiced, reduced, nothing found, control point, disagree, rules silent), the proposal and an "
         "optional summary. A draft kept on the invoice. It approves and pays nothing. Refused with 422 when a mark or the "
         "proposal is not one of the words given; 404 for an invoice not held; 409 for one already approved.")
    def save_counsel_invoice_review(body: InvoiceReview, invoice_id: str = oci_p):
        x = invoice_of(invoice_id)
        return save_draft(st, x, "review_drafts", body, "invoice_id", x["id"], "Invoice review",
                          "Nothing was approved or paid.")

    @reg(app, "post", "/counsel-invoice-reviews/{invoice_id}/approval", "record_invoice_approval",
         "Record a law firm invoice as approved for payment, for the responsible lawyer (change)",
         "Record, for the matter's responsible lawyer named in approved_by, that the invoice is approved for payment, for "
         "the amount the rules give, after the lawyer approved at the approval step of the invoice review's workflow. "
         "Finance pays it; nothing here pays. Refused with 409, and nothing recorded, when the invoice is already "
         "approved; when no review is saved on it; when the latest review's proposal is not to approve (as invoiced, or "
         "with reductions); when approved_by is not the matter's responsible lawyer; or when the proposal the rules give "
         "is not to approve, whatever the review says (over the cap, a control point, records that disagree, a charge the "
         "rules hold nothing on). 404 for an invoice not held.")
    def record_invoice_approval(body: InvoiceApproval, invoice_id: str = oci_p):
        x = invoice_of(invoice_id, open_only=False)
        if x.get("state") == "approved for payment":
            a = x["approval"]
            raise refused(f"{x['id']} was approved for payment on {long_date(a['approved_at'])} by {a['approved_by']}. "
                          "Nothing was recorded.")
        drafts = x.get("review_drafts", [])
        if not drafts:
            raise refused(f"No review is saved on {x['id']}. Nothing was recorded.")
        latest = drafts[-1]["proposal"]
        if latest not in APPROVING:
            words_ = latest.split(", ", 1)[-1]
            raise refused(f"The latest review of {x['id']} proposes {words_}. Only an invoice the review proposes to "
                          "approve is recorded. Nothing was recorded.")
        mat = d().get("lg_matters", {}).get(x["matter_id"], {})
        who = upper(body.approved_by)
        if who != mat.get("responsible_lawyer_id"):
            raise refused(f"{who} is not the responsible lawyer of {x['matter_id']} ({mat.get('responsible_lawyer_id')}). "
                          "Nothing was recorded.")
        r = invoice_review(d(), x)
        if r["amount_the_rules_give"] is None:
            raise refused(f"The stated total of {x['id']} and its entries disagree. Nothing was recorded.")
        if r["proposal"] not in APPROVING:
            raise refused(f"The proposal the rules give for {x['id']} is \"{r['proposal'].split(', ', 1)[-1]}\". Only an "
                          "invoice the rules propose to approve is recorded. Nothing was recorded.")
        with st.lock:
            x["state"] = "approved for payment"
            x["approval"] = {"approved_by": who, "approved_at": today().isoformat(), "recorded_at": now_iso(),
                             "amount": r["amount_the_rules_give"]}
            st.save()
        return {"applied": True, "kind": "change", "invoice_id": x["id"], "approval": x["approval"],
                "message": f"{x['id']} is recorded as approved for payment of {money_c(c(r['amount_the_rules_give']))} by "
                           f"{named(d(), who)}. Finance pays it; nothing was paid here."}

    # ---------------------------------------------------------------- Matter Budget Report
    def budget_case(matter_id, month) -> tuple[dict, int, int]:
        m = matter_of(matter_id)
        y, mo = month_of(month, today())
        t = today()
        if (y, mo) >= (t.year, t.month):
            ny, nm = (y + 1, 1) if mo == 12 else (y, mo + 1)
            # the fourth working day of the next month, its first day counted when it is a working day
            n, day = 0, date(ny, nm, 1)
            while True:
                if is_working_day(day):
                    n += 1
                    if n == 4:
                        break
                day += timedelta(days=1)
            raise refused(f"The budget report for {MONTHS[mo - 1]} {y} is prepared once the month has ended; the run is on "
                          f"{long_date(day.isoformat())}. Nothing was saved.")
        if not m.get("budget"):
            raise refused(f"{m['id']} holds no budget. A budget report covers a matter with a budget. Nothing was saved.")
        if m.get("state") != "open":
            raise refused(f"{m['id']} is closed. A budget report covers an open matter. Nothing was saved.")
        return m, y, mo

    @reg(app, "get", "/matter-budget-reports/{matter_id}", "get_matter_budget_report",
         "Get a matter's budget against its spend for a month, with every rule worked out",
         "Read one open matter's budget for a month that has ended, in one call (month: October 2026 or 2026-10; empty, "
         "today or a hyphen is the month before the company's date): the matter with its budget by phase and its "
         "engagement with the fees estimate, and the id of each law firm invoice on the matter dated on or before the "
         "month's last day (invoices_read). Then under added_by_the_company: the spend by phase, the total, the month's spend, "
         "rule_measures (each phase in the budget's order, any phase outside the budget, any firm not engaged, Matter "
         "total last) with a standing in the words of the marks (within, near, over, control point, disagree, rules "
         "silent), and proposal_the_rules_give. Below 80.0% is within; from 80.0% up to and including 100.0% is near "
         "(exactly 100.0% is near, not over); above 100.0% is over. A matter not held answers 404; a month not ended 409 "
         "(\"The budget report for November 2026 is prepared once the month has ended; the run is on 4 Dec 2026.\"); a "
         "matter with no budget 409; a month that cannot be read 422. It changes no budget and pays nothing.")
    def get_matter_budget_report(matter_id: str = mat_p,
                                 month: str | None = Query(None, description="October 2026, 2026-10, or today.")):
        m, y, mo = budget_case(matter_id, month)
        r = budget_report(d(), m, y, mo)
        key = f"MBR-{m['id']}-{y}-{mo:02d}"
        saved = d().get("lg_budget_reports", {}).get(key, {})
        return {"matter_id": m["id"], "title": m["title"], "month": f"{MONTHS[mo - 1]} {y}", "report_id": key,
                "budget": m["budget"], "engagements": [e for e in d().get("lg_engagements", {}).values()
                                                       if e["matter_id"] == m["id"]],
                "responsible_lawyer": named(d(), m["responsible_lawyer_id"]), "invoices_read": r["invoices_read"],
                "drafts_on_file": {"budget reports": len(saved.get("report_drafts", []))},
                "added_by_the_company": {"spend_by_phase": r["spend_by_phase"], "total": r["total"],
                                         "month_spend": r["month_spend"], "rule_measures": r["rows"],
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The system names the records only. It changes no budget and pays nothing."}}

    @reg(app, "get", "/matter-budget-reports/{matter_id}/reviews", "list_matter_budget_reports",
         "List the budget reports saved for a matter and month",
         "Read every budget report saved for one matter and month, oldest first, with version, author, time, rows, "
         "proposal and summary. With none saved the list is empty and a sentence says so. 404, 409 or 422 as the read.")
    def list_matter_budget_reports(matter_id: str = mat_p,
                                   month: str | None = Query(None, description="October 2026, 2026-10, or today.")):
        m, y, mo = budget_case(matter_id, month)
        key = f"MBR-{m['id']}-{y}-{mo:02d}"
        return drafts_listing(d().get("lg_budget_reports", {}).get(key, {}).get("report_drafts", []), key, "budget report")

    @reg(app, "post", "/matter-budget-reports/{matter_id}/reviews", "save_matter_budget_report",
         "Save a matter budget report for the responsible lawyer (draft)",
         "Save the budget report of one matter for a month (the field month; empty is the month before the company's "
         "date): the rows (each phase, any phase outside the budget, any firm not engaged, Matter total), each with the "
         "phase or check, the budget and spend, the share and a mark (within, near, over, control point, disagree, rules "
         "silent), the proposal and an optional summary. A draft kept as MBR-<matter>-<month>. It changes no budget. "
         "Refused with 422 when a mark or the proposal is not one of the words given or the month cannot be read; 404 or "
         "409 as the read.")
    def save_matter_budget_report(body: BudgetReport, matter_id: str = mat_p):
        m, y, mo = budget_case(matter_id, body.month)
        key = f"MBR-{m['id']}-{y}-{mo:02d}"
        rec = d().setdefault("lg_budget_reports", {}).setdefault(key, {"id": key, "matter_id": m["id"],
                                                                       "month": f"{y}-{mo:02d}", "report_drafts": []})
        return save_draft(st, rec, "report_drafts", body, "report_id", key, "Budget report", "No budget was changed.")
