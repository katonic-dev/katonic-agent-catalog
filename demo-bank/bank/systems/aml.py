"""AML: transaction monitoring alerts and cases."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import DraftVersion, FiniteNumber, NameOrAgent, PersonName, shows_a_name
from ..seed_base import COUNTRIES
from ..seed_scen1 import ALERT_PRIORITY_RULE, alert_priority
from ..store import now_iso
from .authority import draft_named, require, signed

KEY = "aml"
CLOSING_RULE = "MTB-AUTH-07"
TITLE = "Transaction monitoring"
LINE = "Transaction monitoring alerts, rules, counterparties and cases. It cannot file a report."


class OpenCase(BaseModel):
    customer_id: str = Field(..., description="Customer the case is about, for example CUS-1020.")
    alert_ids: list[str] = Field(..., min_length=1, description="Monitoring alert ids that belong in the case.")
    summary: str = Field(..., min_length=1, description="Why the case is opened, in plain sentences.")
    priority: Literal["low", "medium", "high"] = Field("medium", description="Case priority.")
    opened_by: NameOrAgent = Field("agent", description="Who opened the case. Free text.")


class EvidenceItem(BaseModel):
    type: Literal["transaction", "alert", "rule", "contact", "counterparty", "other"] = Field(..., description="Kind of evidence.")
    id: str = Field(..., description="Id of the evidence item, for example TXN-S3001-01.")
    note: str = Field("", description="Why it matters.")


class Narrative(BaseModel):
    narrative: str = Field(..., min_length=1, description="The case narrative, in plain sentences.")
    evidence: list[EvidenceItem] = Field(..., min_length=1, description="The evidence the narrative relies on.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


MEASURES = ("amount", "count", "count_credits", "count_debits", "total", "total_credits", "total_debits", "kept", "kept_share",
            "forwarded_share", "senders", "payees", "smallest_credit", "largest_credit", "smallest_debit", "largest_debit", "share")
COUNTS = {"count", "count_credits", "count_debits", "senders", "payees"}


class Quote(BaseModel):
    source: str = Field(..., min_length=1, description="The id of the record the words come from: a transaction (TXN-, its note), a contact "
                                                       "(CNT-, its subject or summary), a counterparty (CPY-, its name or notes), the rule "
                                                       "(MTB-AML-RULE-, its text), an alert (TMA-, its summary) or an article (ART-).")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that record.")


class Figure(BaseModel):
    measure: Literal[MEASURES] = Field(..., description="Which figure, as work_out_alert_sums names it: amount (one transaction), count, "
                                                        "count_credits, count_debits, total (one direction), total_credits, total_debits, "
                                                        "kept, kept_share, forwarded_share, senders, payees, smallest_credit, "
                                                        "largest_credit, smallest_debit, largest_debit, or share (of a counterparty or a "
                                                        "country in its direction's total).")
    value: FiniteNumber = Field(..., description="The figure as the draft gives it. Shares in percent, for example 97.02.")
    transaction_ids: list[str] = Field(default_factory=list, description="The transactions summed. Empty: the alert's own transactions, "
                                                                         "or the account's transactions between date_from and date_to.")
    date_from: str = Field("", description="With date_to and no transaction ids: the account's transactions from this date, YYYY-MM-DD.")
    date_to: str = Field("", description="With date_from and no transaction ids: the account's transactions up to this date, YYYY-MM-DD.")
    direction: Literal["", "credit", "debit"] = Field("", description="Only credits or only debits. Empty for both.")
    counterparty_id: str = Field("", description="For share: the counterparty (CPY-) whose share is given.")
    country: str = Field("", description="For share: the country code (for example QP) whose share is given.")


class Finding(BaseModel):
    finding: str = Field(..., min_length=1, description="One fact found, in a plain sentence, for example 'Seven cash deposits between USD 9,100 and USD 9,800 in 10 days.'")
    evidence_ids: list[str] = Field(..., min_length=1, description="Ids of the records that show it: transaction ids (TXN-...), alert ids (TMA-...), "
                                    "rule ids (MTB-AML-RULE-...), contact ids (CNT-...) or counterparty ids (CPY-...). Each id must exist.")
    quotes: list[Quote] = Field(default_factory=list, description="Optional. The words of a record the finding rests on, each with its "
                                                                  "source. Each must be in that record letter for letter.")
    figures: list[Figure] = Field(default_factory=list, description="Optional. Every total, share and count the finding or the narrative "
                                                                    "gives, as work_out_alert_sums works it out. The save works each out "
                                                                    "again and refuses one that differs.")


class Investigation(BaseModel):
    findings: list[Finding] = Field(..., min_length=1, description="What was found, each finding with the ids that prove it.")
    narrative: str = Field(..., min_length=1, description="The narrative for the case, in plain sentences. If a person opens a case from this alert, "
                           "the latest saved narrative becomes the first narrative version of the case.")
    recommendation: Literal["open_case", "no_case"] = Field(..., description="open_case: the activity looks suspicious and a person should "
                                                           "open a case. no_case: the alert has an innocent explanation. A person decides.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class Closing(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved investigation the closing rests on, as get_monitoring_alert "
                                                         "gives it in investigation_drafts. It must recommend no_case.")
    decided_by: PersonName = Field(..., description="The person who closes the alert, by the name or the staff_id of list_bank_staff.")
    note: str = Field(..., min_length=1, description="The innocent explanation, in a sentence. It stays in the customer's alert history.")


def _words(text: str) -> str:
    return " ".join(str(text or "").split())


def _money(x: float) -> str:
    return f"{x:,.2f}"


NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
MONEY_IN_TEXT = re.compile(r"\b(?:USD|EUR)\s?(\d[\d,]*(?:\.\d+)?)")
SHARE_IN_TEXT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?(?:percent|per cent|%)")


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in NUMBER.findall(str(text or "")) if n.replace(",", "").replace(".", "").isdigit()]


def _n(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _ids(text: str) -> list[str]:
    out = []
    for part in (text or "").replace(" ", ",").split(","):
        part = part.strip().upper()
        if part and part not in out:
            out.append(part)
    return out


def sums_of(rows: list[dict]) -> dict:
    """Counts, totals and shares of a set of transactions, each with its working."""
    credits = [r for r in rows if r["direction"] == "credit"]
    debits = [r for r in rows if r["direction"] == "debit"]
    tc, td = round(sum(r["amount"] for r in credits), 2), round(sum(r["amount"] for r in debits), 2)
    out = {"count": len(rows), "count_credits": len(credits), "count_debits": len(debits), "total_credits": tc, "total_debits": td,
           "total": round(tc + td, 2) if not (credits and debits) else None,
           "kept": round(tc - td, 2) if tc else None, "kept_share": round(100 * (tc - td) / tc, 2) if tc else None,
           "forwarded_share": round(100 * td / tc, 2) if tc else None,
           "senders": len({r["counterparty"] for r in credits}), "payees": len({r["counterparty"] for r in debits}),
           "smallest_credit": min((r["amount"] for r in credits), default=None),
           "largest_credit": max((r["amount"] for r in credits), default=None),
           "smallest_debit": min((r["amount"] for r in debits), default=None),
           "largest_debit": max((r["amount"] for r in debits), default=None)}
    groups: dict = {}
    for r in rows:
        k = (r["direction"], r.get("counterparty_id") or "", r["counterparty"], r.get("counterparty_country") or "")
        g = groups.setdefault(k, {"direction": k[0], "counterparty_id": k[1], "counterparty": k[2], "country": k[3], "count": 0, "total": 0.0})
        g["count"] += 1
        g["total"] = round(g["total"] + r["amount"], 2)
    by_cp = sorted(groups.values(), key=lambda g: (g["direction"], -g["total"], g["counterparty"]))
    countries: dict = {}
    for g in by_cp:
        c = countries.setdefault((g["direction"], g["country"]), {"direction": g["direction"], "country": g["country"],
                                                                   "country_name": COUNTRIES.get(g["country"], ""), "count": 0, "total": 0.0})
        c["count"] += g["count"]
        c["total"] = round(c["total"] + g["total"], 2)
    months: dict = {}
    for r in rows:
        m = months.setdefault((r["date"][:7], r["direction"]), {"month": r["date"][:7], "direction": r["direction"], "count": 0, "total": 0.0})
        m["count"] += 1
        m["total"] = round(m["total"] + r["amount"], 2)
    for g in list(by_cp) + list(countries.values()):
        whole = tc if g["direction"] == "credit" else td
        g["share"] = round(100 * g["total"] / whole, 2) if whole else None
    out["by_counterparty"] = by_cp
    out["by_country"] = sorted(countries.values(), key=lambda c: (c["direction"], -c["total"]))
    out["by_month"] = sorted(months.values(), key=lambda m: (m["month"], m["direction"]))
    sentences = []
    if credits:
        sentences.append(f"{_n(len(credits), 'credit')} from {_n(out['senders'], 'sender')} total {_money(tc)}: "
                         + " + ".join(_money(r["amount"]) for r in credits) + ".")
    if debits:
        sentences.append(f"{_n(len(debits), 'debit')} to {_n(out['payees'], 'payee')} total {_money(td)}: "
                         + " + ".join(_money(r["amount"]) for r in debits) + ".")
    if credits and debits:
        sentences.append(f"{_money(tc)} came in and {_money(td)} went out, so {_money(tc - td)} stayed: {out['kept_share']:.2f} percent of "
                         f"what came in stayed and {out['forwarded_share']:.2f} percent went out.")
    for g in by_cp:
        if g["share"] is not None:
            sentences.append(f"{g['counterparty']} ({g['country'] or 'no country'}), {g['direction']}s: {g['count']} for {_money(g['total'])}, "
                             f"{g['share']:.2f} percent of all {g['direction']}s here.")
    out["sentences"] = sentences
    return out


def _evidence_type(ident: str) -> str:
    for prefix, kind in (("TXN-", "transaction"), ("TMA-", "alert"), ("MTB-AML-RULE-", "rule"), ("CNT-", "contact"),
                         ("CPY-", "counterparty")):
        if ident.startswith(prefix):
            return kind
    return "other"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds monitoring alerts and cases. It has no operation that files a report: a person does that.")
    st = ctx.store
    d = lambda: st.data
    alert_id = Path(..., description="Monitoring alert id, for example TMA-3001.")

    def known_id(ident: str) -> bool:
        data = d()
        return any(ident in data[coll] for coll in ("transactions", "monitoring_alerts", "aml_rules", "contacts", "counterparties"))

    def alert_or_404(aid):
        a = d()["monitoring_alerts"].get(aid)
        if not a:
            raise not_found("monitoring alert", aid, "Use list_monitoring_alerts to find ids.")
        return a

    def priority(a):
        # an alert carries its priority; one stored before the rule existed gets it from its score
        return a.get("priority") or alert_priority(a["risk_score"])

    def row(a):
        return {**{k: a[k] for k in ("alert_id", "status", "customer_id", "account_id", "rule_id", "period_start",
                                     "period_end", "summary", "risk_score")}, "priority": priority(a), "case_id": a["case_id"]}

    @reg(app, "get", "/alerts", "list_monitoring_alerts", "List monitoring alerts",
         "List transaction monitoring alerts: alert_id, status (open, case_opened, closed), customer, account, rule fired, period, "
         "a one-line summary, a risk score and the priority (high, medium or low) the bank's alert priority rule gives that score.")
    def list_monitoring_alerts(status: Literal["open", "case_opened", "closed"] | None = Query(None, description="Only alerts with this status.")):
        return listing([row(a) for a in d()["monitoring_alerts"].values() if not status or a["status"] == status])

    @reg(app, "get", "/alerts/{alert_id}", "get_monitoring_alert", "Get one monitoring alert in full",
         "Read one alert: the rule that fired (with its text), the period, the customer and account, the risk score, the priority "
         "(high, medium or low) with priority_rule, the bank's written rule that gives the priority from the score and says what each "
         "priority means for handling, the full records of the transactions involved and investigation_drafts, the investigations saved so far with save_alert_investigation (every "
         "version, the latest last). Check the transactions and the customer's contacts before deciding.")
    def get_monitoring_alert(alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        txs = [d()["transactions"][t] for t in a["transaction_ids"] if t in d()["transactions"]]
        return {**a, "priority": priority(a), "priority_rule": ALERT_PRIORITY_RULE,
                "investigation_drafts": a.get("investigation_drafts", []), "rule": d()["aml_rules"][a["rule_id"]],
                "customer_name": d()["customers"][a["customer_id"]]["name"], "transactions": txs}

    @reg(app, "post", "/alerts/{alert_id}/investigation", "save_alert_investigation", "Save an alert investigation (draft)",
         "Save your work on a monitoring alert before a person opens a case: the findings, each with the ids of the records that "
         "show it, the narrative, and a recommendation (open_case or no_case). This is a draft: stored with who wrote it, a timestamp "
         "and a version number, earlier versions kept. The alert stays as it is and no case is opened. When a person opens a case "
         "from this alert with open_case, the latest saved narrative becomes the first narrative version of the case. A finding can "
         "carry quotes (words of a record with its id) and figures (each total, share and count as work_out_alert_sums gives it). "
         "When any finding carries them, the save checks the whole draft before it stores anything: every quote must be in its "
         "record letter for letter, every figure must be what the system works out for the same transactions, and every amount "
         "after USD and every percent in the narrative and the findings must be an amount of the customer's transactions, a "
         "number of a record quoted, the rule or the alert, or a figure of the draft. Refused with 409 if the alert is not open, "
         "and with 422 if an evidence id does not exist or a check fails, with a sentence for each fault.")
    def save_alert_investigation(body: Investigation, alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        if a["status"] != "open":
            raise conflict(f"Alert {alert_id} is {a['status']}, not open. Nothing was changed.")
        for f in body.findings:
            for ident in f.evidence_ids:
                if not known_id(ident):
                    raise HTTPException(422, f"Evidence id {ident} does not exist. Use ids shown on the alert, such as a transaction "
                                             "id, a rule id, a contact id or a counterparty id. Nothing was changed.")
        checked = any(f.quotes or f.figures for f in body.findings)
        stored = []
        if checked:
            faults, stored, counted = check_investigation(a, body)
            if faults:
                raise HTTPException(422, f"The investigation on {alert_id} was not saved. " + " ".join(faults) +
                                    " Correct what is named and save again. Nothing was changed.")
        else:
            stored = [{"finding": f.finding, "evidence_ids": f.evidence_ids} for f in body.findings]
        v = st.add_draft(a, "investigation_drafts", {"findings": stored, "narrative": body.narrative,
                                                     "recommendation": body.recommendation}, body.drafted_by)
        out = {"applied": True, "kind": "draft", "alert_status": a["status"], "draft": v}
        if checked:
            out["checked"] = counted
        return out

    @reg(app, "post", "/alerts/{alert_id}/close", "close_monitoring_alert", "Close a monitoring alert without a case (change)",
         "Close an open alert that has an innocent explanation, resting on one saved investigation that recommends no_case. This is a change "
         "and needs the name of the person who closes it: under MTB-AUTH-07 a monitoring analyst or the Head of Financial Crime for a low or "
         "medium priority, the Head of Financial Crime only for a high one, and not the person who wrote the investigation (MTB-AUTH-10). The "
         "priority is the one the bank's alert priority rule gives the risk score. The alert moves to status closed with a closure that "
         "list_customer_alert_history shows. No case is opened and no report is filed. Refused with 404 for an unknown alert, and with 422 "
         "when the note is blank. Refused with 409, and nothing changes, when the alert is not open, when it has no investigation with that "
         "version, when that version or a later one recommends open_case (use open_case), and when the person is not on the register, does "
         "not hold the authority or wrote the investigation.")
    def close_monitoring_alert(body: Closing, alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        if not shows_a_name(body.note):
            raise HTTPException(422, "The note holds no visible character. Nothing was changed.")
        with st.lock:
            if a["status"] != "open" or a["case_id"]:
                raise conflict(f"Alert {alert_id} is {a['status']}, not open. Nothing was changed.")
            draft = draft_named(a, "investigation_drafts", body.draft_version, f"investigation of alert {alert_id}")
            against = next((v for v in reversed(a["investigation_drafts"])
                            if v["version"] >= draft["version"] and v["recommendation"] == "open_case"), None)
            if against:
                raise conflict(f"Version {against['version']} of the investigation of {alert_id} recommends open_case, so the alert is not closed "
                               "without a case. Use open_case. Nothing was changed.")
            person = require(d(), body.decided_by, CLOSING_RULE, drafted_by=draft["drafted_by"], case=priority(a))
            sign = signed(st, person, "decided", CLOSING_RULE)
            a["closure"] = {"disposition": "no_further_action", "note": body.note, "closed_at": sign["decided_on"],
                            "draft_version": draft["version"], **sign}
            a["status"] = "closed"
            st.save()
            return {"applied": True, "kind": "change", "alert": {**row(a), "closure": a["closure"]}, "filed": "nothing"}

    def account_rows(a):
        return sorted((t for t in d()["transactions"].values() if t["account_id"] == a["account_id"]),
                      key=lambda t: (t["date"], t["transaction_id"]))

    def select(a, ids, date_from, date_to, direction):
        """The transactions a sum is taken over, and the faults of the selection."""
        faults = []
        if ids:
            own = {t["transaction_id"]: t for t in account_rows(a)}
            rows = [own[i] for i in ids if i in own]
            faults += [f"{i} is not a transaction of account {a['account_id']}." for i in ids if i not in own]
        elif date_from or date_to:
            days = []
            for label, text in (("date_from", date_from), ("date_to", date_to)):
                try:
                    days.append(date.fromisoformat(text).isoformat())
                except ValueError:
                    faults.append(f"{label} {text!r} is not a date in the form YYYY-MM-DD.")
            if not faults and days[0] > days[1]:
                faults.append(f"date_from {days[0]} is after date_to {days[1]}.")
            rows = [t for t in account_rows(a) if days[0] <= t["date"] <= days[1]] if not faults else []
        else:
            txs = d()["transactions"]
            rows = [txs[t] for t in a["transaction_ids"] if t in txs]
        if direction:
            rows = [t for t in rows if t["direction"] == direction]
        return rows, faults

    @reg(app, "get", "/alerts/{alert_id}/sums", "work_out_alert_sums", "Work out the sums of an alert's transactions",
         "Work out the counts, totals and shares of an alert's transactions, or of other transactions of the alert's account: "
         "count, count_credits, count_debits, total_credits, total_debits, total (for one direction), kept (credits less debits), "
         "kept_share and forwarded_share (percent of the credits that stayed and that went out), senders and payees (how many "
         "different counterparties), the smallest and largest credit and debit, and each counterparty's and each country's count, "
         "total and share of its direction, and each month's count and total. Each figure also as a plain sentence with its "
         "working. Give transaction_ids to sum named transactions of the account, for example one round of a pattern; or "
         "date_from and date_to to sum the account's transactions in a period, for example the months before the alert; or "
         "neither for the alert's own transactions. A period that ends before it starts is refused with 422. Sums only: it decides nothing, saves nothing and changes nothing.")
    def work_out_alert_sums(alert_id: str = alert_id,
                            transaction_ids: str = Query("", description="Transactions of the alert's account to sum, separated by "
                                                                         "commas, for example TXN-S3002-1A,TXN-S3002-1B. At most 100."),
                            date_from: str = Query("", description="With date_to: sum the account's transactions from this date, YYYY-MM-DD."),
                            date_to: str = Query("", description="With date_from: sum the account's transactions up to this date, YYYY-MM-DD."),
                            direction: Literal["", "credit", "debit"] = Query("", description="Only credits or only debits. Empty for both.")):
        a = alert_or_404(alert_id)
        ids = _ids(transaction_ids)
        if len(ids) > 100:
            raise HTTPException(422, "Name at most 100 transactions. Nothing was worked out.")
        if bool(date_from) != bool(date_to):
            raise HTTPException(422, "Give both date_from and date_to, or neither. Nothing was worked out.")
        rows, faults = select(a, ids, date_from, date_to, direction)
        if faults:
            raise HTTPException(422, " ".join(faults) + " Nothing was worked out.")
        scope = ("the transactions named" if ids else f"the account's transactions from {date_from} to {date_to}" if date_from
                 else "the alert's own transactions")
        return {"alert_id": alert_id, "account_id": a["account_id"], "currency": d()["accounts"][a["account_id"]]["currency"],
                "scope": scope, "direction": direction or "both", "transaction_ids": [t["transaction_id"] for t in rows],
                **sums_of(rows)}

    def texts_of(a):
        """The records whose words a draft may quote, by id."""
        data = d()
        own_accounts = {x["account_id"] for x in data["accounts"].values() if x["customer_id"] == a["customer_id"]}
        out = {t["transaction_id"]: t["narrative"] for t in data["transactions"].values() if t["account_id"] in own_accounts}
        out.update({c["contact_id"]: c["subject"] + "\n" + c["summary"] for c in data["contacts"].values()
                    if c["customer_id"] == a["customer_id"]})
        out.update({c["counterparty_id"]: c["name"] + "\n" + c["notes"] for c in data["counterparties"].values()})
        out[a["rule_id"]] = data["aml_rules"][a["rule_id"]]["name"] + "\n" + data["aml_rules"][a["rule_id"]]["text"]
        out.update({x["alert_id"]: x["summary"] for x in data["monitoring_alerts"].values() if x["customer_id"] == a["customer_id"]})
        out.update({x["article_id"]: x["title"] + "\n" + x["body"] for x in data.get("news_articles", {}).values()})
        return out, own_accounts

    def check_investigation(a, body: Investigation):
        """Hold every quote, figure and amount of a draft to the records. Returns the faults, the findings to store and the counts."""
        faults, stored = [], []
        texts, own_accounts = texts_of(a)
        allowed = [t["amount"] for t in d()["transactions"].values() if t["account_id"] in own_accounts]
        allowed += _numbers(d()["aml_rules"][a["rule_id"]]["text"]) + _numbers(a["summary"])
        allowed += [x for c in d()["contacts"].values() if c["customer_id"] == a["customer_id"] for x in _numbers(c["summary"])]
        n_quotes = n_figures = 0
        for k, f in enumerate(body.findings, start=1):
            quotes = []
            for q in f.quotes:
                n_quotes += 1
                src = q.source.strip().upper()
                words = _words(q.words).strip(" .,;:\"'")
                if src not in texts:
                    faults.append(f"Finding {k} quotes {q.source}, which is not a record of this alert's customer, rule or counterparties.")
                elif not words or words not in _words(texts[src]):
                    faults.append(f"Finding {k}: the words {q.words!r} are not in {src} letter for letter. Read {src} again and copy its words.")
                else:
                    allowed.extend(_numbers(texts[src]))
                quotes.append({"source": src, "words": q.words})
            figures = []
            for j, g in enumerate(f.figures, start=1):
                n_figures += 1
                ids = [i.strip().upper() for i in g.transaction_ids if i.strip()]
                if bool(g.date_from) != bool(g.date_to):
                    faults.append(f"Finding {k}, figure {j}: give both date_from and date_to, or neither.")
                    continue
                rows, sel_faults = select(a, ids, g.date_from, g.date_to, g.direction)
                if sel_faults:
                    faults += [f"Finding {k}, figure {j}: {x}" for x in sel_faults]
                    continue
                system = figure_value(g, rows)
                if isinstance(system, str):
                    faults.append(f"Finding {k}, figure {j}: {system}")
                    continue
                tolerance = 0 if g.measure in COUNTS else 0.005
                if system is None or abs(g.value - system) > tolerance + 1e-9:
                    shown = "nothing" if system is None else (str(int(system)) if g.measure in COUNTS else f"{system:,.2f}")
                    over = "those transactions" if ids or g.date_from else "the alert's transactions"
                    faults.append(f"Finding {k}, figure {j} gives {g.measure} {g.value:,.2f}; the system works out {shown} for {over}.")
                    continue
                allowed.append(system)
                figures.append({**g.model_dump(), "system_value": system})
            stored.append({"finding": f.finding, "evidence_ids": f.evidence_ids, "quotes": quotes, "figures": figures})
        n_text = 0
        for label, text in [("The narrative", body.narrative)] + [(f"Finding {k}", f.finding) for k, f in enumerate(body.findings, start=1)]:
            for m in MONEY_IN_TEXT.finditer(text):
                n_text += 1
                x = float(m.group(1).replace(",", ""))
                if not any(abs(x - v) <= 0.005 for v in allowed):
                    faults.append(f"{label} gives {m.group(0)}, which is no amount of the customer's transactions, of the records quoted or "
                                  "of a figure of this draft. Take it from the sums of the system.")
            for m in SHARE_IN_TEXT.finditer(text):
                n_text += 1
                raw = m.group(1).replace(",", "")
                x = float(raw)
                tol = 0.5 * 10 ** -(len(raw.split(".")[1]) if "." in raw else 0) + 1e-9
                if not any(abs(x - v) <= tol for v in allowed):
                    faults.append(f"{label} gives {m.group(0)}, which is no share the system worked out for this draft and is in no record "
                                  "quoted. Take it from the sums of the system.")
        return faults, stored, {"quotes": n_quotes, "figures": n_figures, "figures_in_text": n_text}

    def figure_value(g: Figure, rows: list[dict]):
        s = sums_of(rows)
        if g.measure == "amount":
            return rows[0]["amount"] if len(rows) == 1 else "amount is the amount of one transaction: name exactly one."
        if g.measure == "total":
            return s["total"] if s["total"] is not None else "total is for one direction: give the direction."
        if g.measure != "share":
            return s[g.measure]
        if not (g.counterparty_id or g.country):
            return "share needs the counterparty_id or the country whose share it is."
        part = [r for r in rows if (not g.counterparty_id or r.get("counterparty_id") == g.counterparty_id.strip().upper())
                and (not g.country or r.get("counterparty_country") == g.country.strip().upper())]
        dirs = {r["direction"] for r in part}
        if len(dirs) != 1:
            return "share needs transactions of one direction: give the direction."
        (direction,) = dirs
        whole = sum(r["amount"] for r in rows if r["direction"] == direction)
        return round(100 * sum(r["amount"] for r in part) / whole, 2) if whole else None

    @reg(app, "get", "/rules/{rule_id}", "get_monitoring_rule", "Get a monitoring rule",
         "Read the text of one monitoring rule (id like MTB-AML-RULE-001), its name, policy code and thresholds, so you can cite it.")
    def get_monitoring_rule(rule_id: str = Path(..., description="Rule id, for example MTB-AML-RULE-001.")):
        r = d()["aml_rules"].get(rule_id)
        if not r:
            raise not_found("monitoring rule", rule_id, "Rule ids appear in monitoring alerts.")
        return r

    @reg(app, "get", "/customers/{customer_id}/alerts", "list_customer_alert_history", "List a customer's alert and case history",
         "List all monitoring alerts, open and closed, and all cases of one customer, with how earlier alerts were closed.")
    def list_customer_alert_history(customer_id: str = Path(..., description="Customer id, for example CUS-1020.")):
        if customer_id not in d()["customers"]:
            raise not_found("customer", customer_id, "Customer ids look like CUS-1001.")
        alerts = [row(a) | {"closure": a["closure"]} for a in d()["monitoring_alerts"].values() if a["customer_id"] == customer_id]
        cases = [c for c in d()["cases"].values() if c["customer_id"] == customer_id]
        return {"customer_id": customer_id, "alerts": alerts, "cases": cases}

    @reg(app, "get", "/counterparties/{counterparty_id}", "get_counterparty", "Get a counterparty",
         "Read one counterparty seen in transactions: name, country, bank, risk rating, first seen date, notes and whether it "
         "is in a higher-risk jurisdiction.")
    def get_counterparty(counterparty_id: str = Path(..., description="Counterparty id, for example CPY-4005.")):
        c = d()["counterparties"].get(counterparty_id)
        if not c:
            raise not_found("counterparty", counterparty_id, "Counterparty ids appear on transactions.")
        return c

    @reg(app, "get", "/cases/{case_id}", "get_case", "Get a case",
         "Read one case: customer, alerts, status, priority, summary and all narrative drafts with versions.")
    def get_case(case_id: str = Path(..., description="Case id, for example CASE-4001.")):
        c = d()["cases"].get(case_id)
        if not c:
            raise not_found("case", case_id, "Case ids look like CASE-4001.")
        return c

    @reg(app, "post", "/cases", "open_case", "Open a case (change)",
         "Open a case for a customer from one or more open alerts. The alerts move to status case_opened. Refused with 409 if an "
         "alert already belongs to a case, and with 422 if an alert is given twice. If an investigation was saved on one of the alerts (save_alert_investigation), the latest "
         "one becomes the first narrative version of the case. Returns the new case id.")
    def open_case(body: OpenCase):
        if body.customer_id not in d()["customers"]:
            raise not_found("customer", body.customer_id, "Customer ids look like CUS-1001.")
        with st.lock:
            alerts = []
            for aid in body.alert_ids:
                if body.alert_ids.count(aid) > 1:
                    raise HTTPException(422, f"Alert {aid} is given twice. Name each alert once. Nothing was changed.")
                a = alert_or_404(aid)
                if a["customer_id"] != body.customer_id:
                    raise conflict(f"Alert {aid} belongs to {a['customer_id']}, not {body.customer_id}. Nothing was changed.")
                if a["case_id"] or a["status"] != "open":
                    raise conflict(f"Alert {aid} is not open or already has a case. Nothing was changed.")
                alerts.append(a)
            cid = f"CASE-{st.next_number('case', 4101)}"
            rec = {"case_id": cid, "customer_id": body.customer_id, "alert_ids": body.alert_ids, "status": "open",
                   "priority": body.priority, "summary": body.summary, "opened": ctx.settings.bank_today.isoformat(),
                   "opened_by": body.opened_by, "opened_at": now_iso(), "narratives": []}
            # the latest saved investigation (over all the alerts of the case) gives the first narrative version
            drafts = [(v["drafted_at"], i, a["alert_id"], v) for i, a in enumerate(alerts)
                      for v in a.get("investigation_drafts", [])]
            if drafts:
                _, _, source_alert, v = max(drafts, key=lambda x: (x[0], x[1], x[3]["version"]))
                evidence = [{"type": _evidence_type(ident), "id": ident, "note": f["finding"]}
                            for f in v["findings"] for ident in f["evidence_ids"]]
                rec["narratives"].append({"version": 1, "drafted_by": v["drafted_by"], "drafted_at": v["drafted_at"],
                                          "narrative": v["narrative"], "evidence": evidence,
                                          "from_investigation": {"alert_id": source_alert, "draft_version": v["version"],
                                                                 "recommendation": v["recommendation"]}})
            for a in alerts:
                a["case_id"], a["status"] = cid, "case_opened"
            d()["cases"][cid] = rec
            st.save()
        return {"applied": True, "kind": "change", "case": rec}

    @reg(app, "post", "/cases/{case_id}/narrative", "save_case_narrative", "Save a case narrative (draft)",
         "Save a narrative for a case together with the list of evidence it relies on. This is a draft: stored with who wrote it, "
         "a timestamp and a version number, earlier versions kept. Nothing is filed with anyone. Refused with 409 if the case is not open.")
    def save_case_narrative(body: Narrative, case_id: str = Path(..., description="Case id, for example CASE-4101.")):
        c = d()["cases"].get(case_id)
        if not c:
            raise not_found("case", case_id, "Use open_case first.")
        if c["status"] != "open":
            raise conflict(f"Case {case_id} is {c['status']}, not open. Nothing was changed.")
        v = st.add_draft(c, "narratives", {"narrative": body.narrative, "evidence": [e.model_dump() for e in body.evidence]},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    return app
