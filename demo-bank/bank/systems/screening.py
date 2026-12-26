"""Screening: sanctions and politically-exposed-person screening."""

from __future__ import annotations

import difflib
import re
from typing import Literal

from fastapi import Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import NameOrAgent, PersonName
from ..store import now_iso

KEY = "screening"
TITLE = "Screening"
LINE = "Sanctions and politically-exposed-person screening alerts and the watchlist."


class SearchBody(BaseModel):
    name: str = Field(..., min_length=1, description="Full name to screen.")
    date_of_birth: str = Field("", description="Date of birth YYYY-MM-DD. Leave empty if unknown.")
    country: str = Field("", description="Nationality: the two-letter code, for example XM, or the country's name, for example Meridia. Either matches. Leave empty if unknown.")


class NamesBody(BaseModel):
    names: list[str] = Field(..., min_length=1, max_length=40, description="The names to screen, each a full name as a "
                                                                          "document writes it, for example Idris Fenlow.")


class QuoteRow(BaseModel):
    source_id: str = Field(..., min_length=1, description="The id of the record the words are copied from, for example WL-9005, "
                                                         "CNT-5301, KFN-4004 or SCR-1990.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that record.")


class FieldRow(BaseModel):
    field: str = Field(..., description="Field compared, for example date_of_birth, place_of_birth or address.")
    customer_value: str = Field("", description="Value held for the customer.")
    list_value: str = Field("", description="Value on the list entry.")
    result: Literal["matches", "partly_matches", "differs", "not_on_entry", "noted"] = Field(
        ..., description="Outcome of the comparison. matches: the two values agree. partly_matches: they agree in part, for example "
                         "the same country but not the same town, or a spelling variant. differs: both values are present and they "
                         "do not agree. not_on_entry: the list entry has no value for this field, so nothing can be compared. "
                         "noted: you looked at the field and record an observation, without a verdict. Any other word is refused with 422.")
    finding: str = Field("", description="The finding on this row in words, as the reader wrote it. Leave empty when there is none.")
    mark: str = Field("", description="The row's mark in words as the review shows it, for example partly matches, reading differs "
                                      "or supports the match. Free text. Leave empty to use the result alone.")
    system_reading: str = Field("", description="The screening system's own comparison of this field, in its words, where it "
                                                "has one, for example differs. Leave empty when it has none.")
    quotes: list[QuoteRow] = Field(default_factory=list, description="The words the row rests on, each with the id of the record "
                                                                      "it is copied from.")


class Recommendation(BaseModel):
    recommendation: Literal["clear", "escalate"] = Field(..., description="clear: the alert is a false positive, so a person can close it. "
                                                          "escalate: it cannot be cleared and a person must look at it.")
    reasons: list[str] = Field(..., min_length=1, description="Reasons in plain sentences.")
    field_comparison: list[FieldRow] = Field(default_factory=list, description="Field by field comparison. The result of each row "
                                             "is one of matches, partly_matches, differs, not_on_entry or noted.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class CloseBody(BaseModel):
    disposition: Literal["false_positive", "true_match"] = Field(..., description="The decision.")
    decided_by: PersonName = Field(..., description="Name of the person who decides.")
    note: str = Field(..., min_length=1, description="Reason for the decision.")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z ]", "", s.lower()).strip()


def name_score(a: str, b: str) -> int:
    a, b = _norm(a), _norm(b)
    plain = difflib.SequenceMatcher(None, a, b).ratio()
    ta, tb = " ".join(sorted(a.split())), " ".join(sorted(b.split()))
    return round(100 * max(plain, difflib.SequenceMatcher(None, ta, tb).ratio()))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds screening alerts against the Meridia Consolidated Demonstration List (simulated).")
    st = ctx.store
    d = lambda: st.data
    alert_id = Path(..., description="Screening alert id, for example SCR-2001.")

    def alert_or_404(aid):
        a = d()["screening_alerts"].get(aid)
        if not a:
            raise not_found("screening alert", aid, "Use list_screening_alerts to find ids.")
        return a

    def row(a):
        c = d()["customers"][a["customer_id"]]
        e = d()["watchlist"][a["entry_id"]]
        return {"alert_id": a["alert_id"], "status": a["status"], "created": a["created"], "customer_id": c["customer_id"],
                "customer_name": c["name"], "entry_id": e["entry_id"], "entry_name": e["name"],
                "match_score": a["match_score"]}

    @reg(app, "get", "/alerts", "list_screening_alerts", "List screening alerts",
         "List screening alerts, newest first. Each row has alert_id, status (open or closed), created date, the customer, "
         "the matched list entry and the match score. Filter by status. Open alerts are the ones that need a decision.")
    def list_screening_alerts(status: Literal["open", "closed"] | None = Query(None, description="Only alerts with this status.")):
        rows = [row(a) for a in d()["screening_alerts"].values() if not status or a["status"] == status]
        rows.sort(key=lambda r: (r["created"], r["alert_id"]), reverse=True)
        return listing(rows)

    @reg(app, "get", "/alerts/{alert_id}", "get_screening_alert", "Get one screening alert in full",
         "Read one alert with the customer's fields and the matched list entry's fields side by side (name, date of birth, place of "
         "birth, nationality, identity number, address), the match score, which fields the matcher said matched, a field by field "
         "comparison (each row is match, partial, differs or unknown: unknown means one side has no value, partial means the entry "
         "gives only the country), earlier alerts on the same customer and entry with their outcome, drafted recommendations and "
         "the closing decision if any. When you save a recommendation, name the results matches, partly_matches, differs, not_on_entry or noted.")
    def get_screening_alert(alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        c, e = d()["customers"][a["customer_id"]], d()["watchlist"][a["entry_id"]]

        def cmp(field, cv, lv):
            if cv in (None, "") or lv in (None, ""):
                res = "unknown"
            else:
                res = "match" if str(cv).lower() == str(lv).lower() else "differs"
            return {"field": field, "customer_value": cv, "list_value": lv, "result": res}

        def cmp_place(field, cv, lv):
            """Place of birth and address: partial when the entry gives only the country, which the customer's value ends with."""
            row = cmp(field, cv, lv)
            if row["result"] == "differs" and "," not in str(lv) and str(cv).lower().endswith(", " + str(lv).lower()):
                row["result"] = "partial"
            return row

        comparison = [
            {"field": "name", "customer_value": c["name"], "list_value": e["name"],
             "result": "match" if _norm(c["name"]) == _norm(e["name"]) else "differs",
             "similarity": name_score(c["name"], e["name"]), "list_aliases": e["aliases"]},
            cmp("date_of_birth", c.get("date_of_birth"), e["date_of_birth"]),
            {"field": "year_of_birth", "customer_value": (c.get("date_of_birth") or "")[:4],
             "list_value": str(e["year_of_birth"] or ""),
             "result": "unknown" if not e["year_of_birth"] else
             ("match" if (c.get("date_of_birth") or "")[:4] == str(e["year_of_birth"]) else "differs")},
            cmp("nationality", c.get("nationality"), e["nationality"]),
            cmp("id_number", c.get("id_number"), e["id_number"]),
            cmp_place("place_of_birth", c.get("place_of_birth"), e.get("place_of_birth")),
            cmp_place("address", c.get("address"), e.get("address")),
        ]
        earlier = [{k: x[k] for k in ("alert_id", "status", "created", "match_score", "closure")}
                   for x in d()["screening_alerts"].values()
                   if x["alert_id"] in a["earlier_alert_ids"]]
        return {**row(a), "screening_type": a["screening_type"], "matched_fields": a["matched_fields"],
                "customer_fields": {k: c.get(k) for k in ("name", "date_of_birth", "place_of_birth", "nationality",
                                                           "nationality_name", "id_number", "address", "risk_rating")},
                "list_entry_fields": e, "field_comparison": comparison, "earlier_alerts": earlier,
                "recommendations": a["recommendations"], "closure": a["closure"]}

    @reg(app, "get", "/alerts/{alert_id}/as-raised", "read_screening_alert", "Read a screening alert as it was raised",
         "Read one alert as the screening engine raised it, with no comparison of fields: the alert's id, status, the date it was "
         "raised and its kind of screening, the customer (id and name), the list entry (id and name), the name of the entry that "
         "matched (its name or one of its aliases) and the match score, and the earlier alerts on the same customer or the same "
         "customer and entry, each with its id, entry, date raised and status. A closed alert gives its closing decision: who "
         "closed it, when, as what, and the closing note. Read the customer, the entry and the notes yourself to compare them.")
    def read_screening_alert(alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        c, e = d()["customers"][a["customer_id"]], d()["watchlist"][a["entry_id"]]
        names = [e["name"]] + list(e["aliases"] or [])
        matched = max(names, key=lambda n: (name_score(c["name"], n), n == e["name"]))
        earlier = [{"alert_id": x["alert_id"], "customer_id": x["customer_id"], "entry_id": x["entry_id"],
                    "same_entry": x["entry_id"] == a["entry_id"], "created": x["created"], "status": x["status"]}
                   for x in d()["screening_alerts"].values() if x["alert_id"] in a["earlier_alert_ids"]]
        return {"alert_id": a["alert_id"], "status": a["status"], "created": a["created"], "screening_type": a["screening_type"],
                "customer_id": c["customer_id"], "customer_name": c["name"], "entry_id": e["entry_id"], "entry_name": e["name"],
                "matched_name": matched, "match_score": a["match_score"], "earlier_alerts": earlier, "closure": a["closure"]}

    @reg(app, "get", "/customers/{customer_id}/file-notes", "list_customer_file_notes", "List a customer's file notes",
         "List the know-your-customer file notes the bank keeps on one customer for screening, newest first: identity documents "
         "seen, names and nationalities held before, and notes of earlier reviews. Each row has note_id, date, who wrote it, a "
         "subject and the text as written. read_on is the bank's date today.")
    def list_customer_file_notes(customer_id: str = Path(..., description="Customer id, for example CUS-1005.")):
        if customer_id not in d()["customers"]:
            raise not_found("customer", customer_id, "Customer ids appear in screening alerts.")
        rows = [n for n in d()["customer_file_notes"].values() if n["customer_id"] == customer_id]
        rows.sort(key=lambda n: (n["date"], n["note_id"]), reverse=True)
        return listing(rows, customer_id=customer_id, read_on=ctx.settings.bank_today.isoformat())

    @reg(app, "get", "/watchlist/{entry_id}", "get_watchlist_entry", "Get a watchlist entry",
         "Read one entry of the Meridia Consolidated Demonstration List (simulated): category (sanctions, pep), name, aliases, "
         "date or year of birth, place of birth, address, nationality, identity number, reason listed, related persons and the "
         "listing authority's remarks in its own words. An entry may leave a field empty when the list does not know it.")
    def get_watchlist_entry(entry_id: str = Path(..., description="Watchlist entry id, for example WL-9001.")):
        e = d()["watchlist"].get(entry_id)
        if not e:
            raise not_found("watchlist entry", entry_id, "Entry ids appear in screening alerts and in screen_name results.")
        return e

    @reg(app, "get", "/watchlist", "get_watchlist_entries", "Get several watchlist entries",
         "Read the entries of the list whose ids are given, separated by commas (for example WL-9001,WL-9003), each in full as "
         "get_watchlist_entry gives it, in the order given, an id given twice read once. An empty entry_ids gives an empty list, so "
         "one read serves the hits of a screening that found none. An id the list does not hold is refused with 404.")
    def get_watchlist_entries(entry_ids: str = Query("", description="Watchlist entry ids separated by commas, for example WL-9001,WL-9003. Leave empty for none.")):
        ids = list(dict.fromkeys(i.strip() for i in entry_ids.split(",") if i.strip()))
        for i in ids:
            if i not in d()["watchlist"]:
                raise not_found("watchlist entry", i, "Entry ids appear in screening alerts and in screen_name results.")
        return listing([d()["watchlist"][i] for i in ids], entry_ids=ids)

    @reg(app, "post", "/search", "screen_name", "Screen a name against the watchlist (reads only)",
         "Screen a name, with an optional date of birth and nationality (the two-letter code, for example XB, or the country's name, for "
         "example Brevnia: either matches), against the watchlist. Returns hits with entry_id, "
         "name, score from 0 to 100 and, for each hit, which of date of birth and nationality agree. Only a read: nothing is stored.")
    def screen_name(body: SearchBody):
        hits = []
        for e in d()["watchlist"].values():
            best = max([name_score(body.name, e["name"])] + [name_score(body.name, x) for x in e["aliases"]])
            if best < 60:
                continue
            dob = "unknown" if not body.date_of_birth or not e["date_of_birth"] else (
                "match" if body.date_of_birth == e["date_of_birth"] else "differs")
            given = body.country.strip().casefold()
            nat = "unknown" if not given or not e["nationality"] else (
                "match" if given in (e["nationality"].casefold(), (e.get("nationality_name") or "").casefold()) else "differs")
            hits.append({"entry_id": e["entry_id"], "name": e["name"], "category": e["category"], "score": best,
                         "date_of_birth": dob, "nationality": nat})
        hits.sort(key=lambda h: -h["score"])
        return listing(hits, query=body.model_dump(), list_name="Meridia Consolidated Demonstration List (simulated)")

    @reg(app, "post", "/search-names", "screen_names", "Screen several names against the watchlist (reads only)",
         "Screen each of several names against the watchlist, as screen_name screens one name given without a date of "
         "birth or a nationality. Gives one item for each name, in the order given (a name given twice is screened "
         "once): the name and its hits, best first, each with entry_id, name, category, score from 0 to 100 and the "
         "entry in full as get_watchlist_entry gives it. Only a read: nothing is stored.")
    def screen_names(body: NamesBody):
        names = list(dict.fromkeys(" ".join(n.split()) for n in body.names if n.strip()))
        items = []
        for name in names:
            hits = []
            for e in d()["watchlist"].values():
                best = max([name_score(name, e["name"])] + [name_score(name, x) for x in e["aliases"]])
                if best >= 60:
                    hits.append({"entry_id": e["entry_id"], "name": e["name"], "category": e["category"], "score": best,
                                 "entry": e})
            hits.sort(key=lambda h: (-h["score"], h["entry_id"]))
            items.append({"name": name, "hits": hits})
        return listing(items, names=names, list_name="Meridia Consolidated Demonstration List (simulated)")

    @reg(app, "post", "/alerts/{alert_id}/recommendation", "record_alert_recommendation",
         "Save a recommendation on an alert (draft)",
         "Save your recommendation (clear or escalate) with reasons and a field by field comparison. This is a draft: it is stored "
         "with who wrote it, a timestamp and a version number, earlier versions are kept, and the alert is NOT closed. A person "
         "closes the alert with close_screening_alert. The recommendation is clear or escalate. In field_comparison the result of each "
         "row is one of matches, partly_matches, differs, not_on_entry or noted; any other word is refused with 422.")
    def record_alert_recommendation(body: Recommendation, alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        if a["status"] == "closed":
            raise conflict(f"Alert {alert_id} is already closed. Nothing was changed.")
        v = st.add_draft(a, "recommendations", {"recommendation": body.recommendation, "reasons": body.reasons,
                                                "field_comparison": [r.model_dump() for r in body.field_comparison]},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "alert_status": a["status"], "draft": v}

    @reg(app, "post", "/alerts/{alert_id}/close", "close_screening_alert", "Close an alert with a decision (change)",
         "Close an alert as false_positive or true_match. This is a change and needs the name of the person who decides. "
         "Refused with 409 if the alert is already closed.")
    def close_screening_alert(body: CloseBody, alert_id: str = alert_id):
        a = alert_or_404(alert_id)
        with st.lock:
            if a["status"] == "closed":
                raise conflict(f"Alert {alert_id} is already closed as {a['closure']['disposition']}. Nothing was changed.")
            a["status"] = "closed"
            a["closure"] = {"disposition": body.disposition, "decided_by": body.decided_by, "note": body.note,
                            "closed_at": now_iso()}
            st.save()
        return {"applied": True, "kind": "change", "alert_id": alert_id, "status": "closed", "closure": a["closure"]}

    return app
