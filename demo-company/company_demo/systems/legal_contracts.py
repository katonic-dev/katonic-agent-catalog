"""Legal, part 1 (legal/spec/01-contracts.md): NDA Review, Contract Markup, Signature Packet Check and Obligation Register,
registered on the legal app. Each read works out every rule and gives the rows in the order of the table, then the
proposal the rules give. Each save is a draft. Nothing here accepts a term, agrees a redline, signs, sends or marks an
obligation done."""

from __future__ import annotations

from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, reg
from ..seed_legal_contracts import TEMPLATE_VERSION, template_clauses
from ..seed_registry import employee_of
from .legal_shared import (ENTITY_NAMES, RULES_HOLD_NOTHING, ahead, ahead_words, amt, any_word, c, draft_model,
                           drafts_listing, first_that_applies, join, long_date, long_time, measure, money, money_c,
                           named, not_held, percent, plural, plus, read_answer, refused, save_draft, short_name, upper)

def first_up(t: str) -> str:
    return t[:1].upper() + t[1:]


FB, BEYOND, STD = "fallback", "beyond the fallback", "standard"

# ------------------------------------------------------------------ NDA Review
NDA_REQUIRED = [("definition", "definition of confidential information"), ("obligations", "obligations of the receiving party"),
                ("period", "confidentiality period"), ("return", "return or destruction"), ("law", "governing law")]
NDA_KNOWN = {"definition", "obligations", "period", "return", "law", "non-solicitation", "residuals", "damages"}
NDA_MARKS = ["present", "missing", "standard", "fallback", "beyond the fallback", "nothing found", "control point",
             "disagree", "rules silent"]
NDA_PROPOSALS = ["for commercial counsel, the NDA follows the playbook", "for commercial counsel, fallback positions to decide",
                 "for the general counsel, positions beyond the fallback", "for commercial counsel, required terms missing",
                 "for commercial counsel, a control point first", "for commercial counsel, the records disagree",
                 "for commercial counsel, the playbook does not cover it"]


def law_position(country) -> str:
    return STD if country == "Meridia" else FB if country == "Ostrenia" else BEYOND


def period_position(fig: dict) -> tuple[str, str]:
    if fig.get("no_end"):
        return BEYOND, "no end, beyond the fallback (above 5 years, or no end)"
    y = fig.get("years")
    if y <= 3:
        return STD, f"{y} years" + (", exactly the standard's 3 years, standard" if y == 3 else ", standard")
    if y <= 5:
        return FB, f"{y} years" + (", exactly the fallback's 5 years, fallback" if y == 5 else ", fallback")
    return BEYOND, f"{y} years, beyond the fallback (above 5 years)"


def return_position(days: int) -> tuple[str, str]:
    if days >= 30:
        return STD, f"{days} days" + (", exactly the standard's 30 days, standard" if days == 30 else ", standard")
    if days >= 15:
        return FB, f"{days} days, fallback (15 up to and including 29 days)"
    return BEYOND, f"{days} days, beyond the fallback (under 15 days)"


def open_matters_naming(d: dict, party) -> list[dict]:
    name = str(party or "").split(" (")[0].strip().lower()
    if not name:
        return []
    return [m for m in d.get("lg_matters", {}).values()
            if m.get("state") == "open" and str(m.get("other_side") or "").lower() == name]


def nda_review(d: dict, nda: dict) -> dict:
    book = d.get("lg_playbook", {})
    clauses = nda.get("clauses", [])
    by_topic: dict = {}
    for cl in clauses:
        by_topic.setdefault(cl["topic"], []).append(cl)
    present = [(t, label) for t, label in NDA_REQUIRED if t in by_topic]
    missing = [(t, label) for t, label in NDA_REQUIRED if t not in by_topic]
    rows, points = [], []

    def point(cl, lpb):
        points.append({"clause": cl["number"], "title": cl["title"], "position": lpb,
                       "standard_wording": book.get(lpb, {}).get("standard_wording")})

    rows.append(measure("Required terms present", "NR-2", "present",
                        f"{len(present)} of {len(NDA_REQUIRED)} terms LPB-1 requires: " +
                        join(f"{label} (clause {by_topic[t][0]['number']})" for t, label in present) + ".", "the NDA's clauses",
                        present=[t for t, _ in present], missing=[t for t, _ in missing]))
    for t, label in missing:
        rows.append(measure(f"Missing, {label}", "NR-2", "missing", f"No clause of the NDA gives the {label} LPB-1 requires.",
                            "the NDA's clauses", term=t))
    cover = nda.get("cover_schedule") or {}
    if "period" in by_topic:
        cl = by_topic["period"][0]
        pos, words_ = period_position(cl["figures"])
        if cover.get("period") and cover["period"] != cl["figures"]:
            pos2, words2 = period_position(cover["period"])
            rows.append(measure("Confidentiality period", "NR-3, NR-8", "disagree",
                                f"Disagree (NR-8): by clause {cl['number']}, {words_}; by the cover schedule "
                                f"(\"{cover.get('words')}\"), {words2}. Each stands after its record; neither is chosen.",
                                f"clause {cl['number']} and the cover schedule",
                                ways=[{"record": f"clause {cl['number']}", "position": pos},
                                      {"record": "the cover schedule", "position": pos2}]))
        else:
            rows.append(measure("Confidentiality period", "NR-3", pos, f"Clause {cl['number']}: {words_}.",
                                f"clause {cl['number']}", position=pos))
            if pos != STD:
                point(cl, "LPB-2")
    if "law" in by_topic:
        cl = by_topic["law"][0]
        country = cl["figures"].get("law")
        pos = law_position(country)
        rows.append(measure("Governing law", "NR-4", pos, f"Clause {cl['number']}: the law of {country}, {pos}.",
                            f"clause {cl['number']}", position=pos))
        if pos != STD:
            point(cl, "LPB-3")
    if "non-solicitation" in by_topic:
        cl = by_topic["non-solicitation"][0]
        f = cl["figures"]
        if not f.get("mutual"):
            pos, why = BEYOND, "binding the company only, beyond the fallback"
        elif f.get("months", 0) <= 12:
            pos, why = FB, f"mutual, {f['months']} months" + (", exactly the 12 allowed, fallback" if f["months"] == 12
                                                              else ", fallback")
        else:
            pos, why = BEYOND, f"mutual, {f['months']} months, beyond the fallback (longer than 12 months)"
        rows.append(measure("Non-solicitation", "NR-5", pos, f"Clause {cl['number']}: {why}.", f"clause {cl['number']}",
                            position=pos))
        point(cl, "LPB-4")
    else:
        rows.append(measure("Non-solicitation", "NR-5", STD, "No non-solicitation clause: none, standard.",
                            "the NDA's clauses", position=STD))
    if "return" in by_topic:
        cl = by_topic["return"][0]
        pos, why = return_position(cl["figures"]["days"])
        rows.append(measure("Return or destruction", "NR-6", pos, f"Clause {cl['number']}: {why}.",
                            f"clause {cl['number']}", position=pos))
        if pos != STD:
            point(cl, "LPB-5")
    bad = by_topic.get("residuals", []) + by_topic.get("damages", [])
    if bad:
        bad.sort(key=lambda x: x["number"])
        parts = [f"clause {cl['number']} " + ("a residuals clause" if cl["topic"] == "residuals" else
                                              f"liquidated damages of {money(cl['figures'].get('amount'))}")
                 for cl in bad]
        rows.append(measure("Residuals and damages", "NR-7", BEYOND,
                            f"{first_up('; '.join(parts))}: beyond the fallback, whatever the figure.",
                            join(f"clause {cl['number']}" for cl in bad), clauses=[cl["number"] for cl in bad]))
        for cl in bad:
            point(cl, "LPB-6")
    else:
        rows.append(measure("Residuals and damages", "NR-7", STD, "No residuals clause, liquidated damages or penalty: "
                            "none, standard.", "the NDA's clauses", position=STD))
    outside = [cl for cl in clauses if cl["topic"] not in NDA_KNOWN]
    if not outside:
        rows.append(measure("Clauses outside the playbook", "NR-8", "nothing found",
                            "Every clause of the NDA is on a topic the playbook holds.", "the NDA's clauses"))
    for cl in outside:
        rows.append(measure(f"Outside the playbook, clause {cl['number']}", "NR-8", "rules silent",
                            f"Clause {cl['number']}, \"{cl['text']}\" {cl['title']} is a topic the playbook does not hold; "
                            f"the playbook is silent and {RULES_HOLD_NOTHING} (NR-8).", f"clause {cl['number']}"))
    hits = open_matters_naming(d, nda.get("counterparty"))
    if hits:
        for m in hits:
            rows.append(measure("Open matters check", "NR-9", "control point",
                                f"{nda['counterparty']} is the other side of the open matter {m['id']}, {m['title']}. The "
                                "row names the record and no motive.", m["id"], matter_id=m["id"]))
    else:
        rows.append(measure("Open matters check", "NR-9", "nothing found",
                            f"No open matter of the company names {nda.get('counterparty')}.", "the matters register"))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), NDA_PROPOSALS[6]), (("disagree",), NDA_PROPOSALS[5]),
                                   (("control point",), NDA_PROPOSALS[4]), (("missing",), NDA_PROPOSALS[3]),
                                   ((BEYOND,), NDA_PROPOSALS[2]), ((FB,), NDA_PROPOSALS[1])], NDA_PROPOSALS[0])
    return {"rows": rows, "reply_points": points, "proposal": proposal, "open_matters": [m["id"] for m in hits]}


# ------------------------------------------------------------------ Contract Markup
MKP_MARKS = ["unchanged", "wording changed", "standard", "fallback", "beyond the fallback", "control point", "disagree",
             "rules silent"]
MKP_PROPOSALS = ["for commercial counsel, the changes are within the playbook",
                 "for commercial counsel, fallback positions to decide",
                 "for the general counsel, positions beyond the fallback", "for commercial counsel, a control point first",
                 "for commercial counsel, the records disagree", "for commercial counsel, the playbook does not cover it"]
POSITION_OF = {"payment": "LPB-7", "late delivery": "LPB-8", "warranty": "LPB-9", "liability": "LPB-10",
               "convenience": "LPB-11", "law": "LPB-12"}


def term_position(topic: str, fig: dict, deleted: bool, value_ways: list) -> list[tuple[str, str, str]]:
    """[(record, position, words)] for a clause holding a position; one entry, or one for each yearly value."""
    if deleted:
        what = {"liability": "no cap"}.get(topic, "no figure")
        return [("the markup", BEYOND, f"deleted: {what}, beyond the fallback")]
    if topic == "payment":
        n = fig["days"]
        pos = STD if n <= 30 else FB if n <= 45 else BEYOND
        edge = ", exactly the fallback's 45 days" if n == 45 else ", exactly the standard's 30 days" if n == 30 else ""
        return [("the markup", pos, f"payment within {n} days{edge}, {pos}")]
    if topic == "late delivery":
        if not fig.get("damages"):
            return [("the markup", STD, "no damages for late delivery, standard")]
        cap = fig.get("cap_percent")
        if cap is None:
            return [("the markup", BEYOND, "damages for late delivery with no cap, beyond the fallback")]
        pos = FB if cap <= 5.0 else BEYOND
        return [("the markup", pos, f"damages capped at {cap:.1f}% of the order's value, {pos}" +
                 (" (above 5.0%)" if pos == BEYOND else ""))]
    if topic == "warranty":
        n = fig["months"]
        pos = STD if n <= 12 else FB if n <= 24 else BEYOND
        edge = ", exactly the fallback's 24 months" if n == 24 else ""
        return [("the markup", pos, f"a warranty of {n} months{edge}, {pos}")]
    if topic == "liability":
        out = []
        if fig.get("cap_amount") is None:
            p = fig.get("cap_percent")
            return [("the markup", STD if p <= 100 else FB if p <= 150 else BEYOND, f"a cap of {p:.1f}%")]
        for record, value in value_ways:
            p = percent(c(fig["cap_amount"]), c(value))
            pos = STD if p <= 100.0 else FB if p <= 150.0 else BEYOND
            edge = (", exactly the yearly value" if p == 100.0 else ", exactly the fallback's edge" if p == 150.0 else "")
            out.append((record, pos, f"capped at {money(fig['cap_amount'])}, {p:.1f}% of {money(value)}{edge}, {pos}"))
        return out
    if topic == "convenience":
        if not fig.get("convenience"):
            return [("the markup", STD, "no ending for convenience, standard")]
        n = fig.get("notice_days", 0)
        pos = FB if n >= 90 else BEYOND
        return [("the markup", pos, f"the customer may end on {n} days' notice, {pos}" +
                 (" (less than 90 days)" if pos == BEYOND else ""))]
    if topic == "law":
        country = fig.get("law")
        return [("the markup", law_position(country), f"the law of {country}, {law_position(country)}")]
    return []


def markup_review(d: dict, mk: dict) -> dict:
    agr = d.get("lg_agreements", {}).get(mk["agreement_id"], {})
    book = d.get("lg_playbook", {})
    tmpl = {cl["number"]: cl for cl in template_clauses()}
    mine = {cl["number"]: cl for cl in mk.get("clauses", [])}
    ways = [("the agreement's record", agr.get("yearly_value"))]
    if agr.get("schedule_yearly_value") not in (None, agr.get("yearly_value")):
        ways.append(("the pricing schedule", agr["schedule_yearly_value"]))
    status = {}
    for n in sorted(set(tmpl) | set(mine)):
        if n not in mine:
            status[n] = "deleted"
        elif n not in tmpl:
            status[n] = "added"
        else:
            status[n] = "unchanged" if mine[n]["text"] == tmpl[n]["text"] else "changed"
    unchanged = [n for n, s in status.items() if s == "unchanged"]
    rows = [measure("Unchanged clauses", "MK-2", "unchanged",
                    f"{len(unchanged)} of {len(tmpl)} clauses of the template unchanged: {join(str(n) for n in unchanged)}.",
                    TEMPLATE_VERSION, unchanged=unchanged)]
    points = []
    for n, s in status.items():
        if s == "unchanged":
            continue
        cl = mine.get(n) or tmpl[n]
        title = f"Clause {n} {cl['title']}"
        topic = cl["topic"]
        if s == "added" and topic not in POSITION_OF:
            rows.append(measure(title, "MK-8", "rules silent",
                                f"Added: \"{cl['text']}\" {cl['title']} is a topic the playbook does not hold; the playbook is "
                                f"silent and {RULES_HOLD_NOTHING} (MK-8).", f"clause {n}", status=s))
        elif topic == "wording":
            rows.append(measure(title, "MK-3", "wording changed",
                                f"Changed: \"{cl['text']}\" A wording clause; commercial counsel reads it, no position "
                                "applies.", f"clause {n}", status=s))
        else:
            lpb = POSITION_OF[topic]
            found = term_position(topic, cl.get("figures", {}), s == "deleted", ways)
            if len({p for _, p, _ in found}) > 1:
                rows.append(measure(title, "MK-5, MK-7", "disagree",
                                    "Disagree (MK-7): " + "; ".join(f"by {rec}, {wd}" for rec, _, wd in found) +
                                    ". Each stands after its record; neither is chosen.",
                                    f"clause {n} and " + join(r for r, _ in ways), position=lpb, status=s,
                                    ways=[{"record": r, "position": p} for r, p, _ in found]))
            else:
                pos = found[0][1]
                verb = "Deleted" if s == "deleted" else "Added" if s == "added" else "Changed"
                wd = found[0][2]
                if s == "deleted":
                    wd = wd[len("deleted: "):]
                rows.append(measure(title, "MK-4" if topic != "liability" else "MK-4, MK-5", pos,
                                    f"{verb}: {wd} ({lpb}).", f"clause {n}", position=lpb, status=s, standing_by=pos))
                if pos in (FB, BEYOND):
                    points.append({"clause": n, "title": cl["title"], "position": lpb,
                                   "standard_wording": book.get(lpb, {}).get("standard_wording")})
        if n not in mk.get("listed_changes", []):
            rows.append(measure(f"Unmarked change, clause {n}", "MK-6", "control point",
                                f"Clause {n} is {s} and the counterparty's list of changes ({join(str(x) for x in mk.get('listed_changes', []))}) "
                                "does not name it. The row names the record and no motive.", f"clause {n}", clause=n))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), MKP_PROPOSALS[5]), (("disagree",), MKP_PROPOSALS[4]),
                                   (("control point",), MKP_PROPOSALS[3]), ((BEYOND,), MKP_PROPOSALS[2]),
                                   ((FB,), MKP_PROPOSALS[1])], MKP_PROPOSALS[0])
    return {"rows": rows, "reply_points": points, "proposal": proposal, "clause_status": status}


# ------------------------------------------------------------------ Signature Packet Check
SIG_MARKS = ["same", "differs", "within authority", "no authority", "met", "control point", "disagree", "rules silent"]
SIG_PROPOSALS = ["for commercial counsel, ready for signature",
                 "back to commercial counsel, the final differs from the approved version",
                 "back to the requester, a signatory with authority", "for commercial counsel, a control point first",
                 "for commercial counsel, the records disagree", "for commercial counsel, the rules do not cover it"]


def holder_ids(d: dict, title: str) -> list[str]:
    return [e["id"] for e in d.get("rg_employees", {}).values() if e.get("title") == title]


def authority(d: dict, kind: str, entity: str, usd_value) -> tuple[str, list[str], str]:
    """(rule, holders, words) for a kind, an entity and a yearly value in USD."""
    md = holder_ids(d, f"managing director, {ENTITY_NAMES.get(entity, entity)}")
    if kind == "NDA":
        return "SA-1", holder_ids(d, "general counsel") + holder_ids(d, "senior legal counsel, commercial") + md, \
            "the general counsel, commercial counsel or the managing director of the entity it binds"
    cents = c(usd_value)
    if cents <= c(250000):
        return "SA-2", holder_ids(d, "sales director") + md, "the sales director or the managing director"
    if cents <= c(1000000):
        return "SA-3", md + holder_ids(d, "chief financial officer"), "the managing director or the chief financial officer"
    return "SA-4", holder_ids(d, "chief executive"), "the chief executive"


def role_holders(d: dict, sid: str) -> list[str]:
    """The people of the register who hold a role SA-1 to SA-4 name, for any of the entities."""
    kind, value = {"SA-1": ("NDA", None), "SA-2": ("customer agreement", 250000), "SA-3": ("customer agreement", 1000000),
                   "SA-4": ("customer agreement", 1000001)}[sid]
    return list(dict.fromkeys(h for ent in ENTITY_NAMES for h in authority(d, kind, ent, value)[1]))


def osm_rate(d: dict, today: date) -> dict | None:
    rates = [r for r in d.get("gl_rates", {}).values() if r.get("currency") == "OSM" and r["date"] <= today.isoformat()]
    return max(rates, key=lambda r: r["date"]) if rates else None


def packet_check(d: dict, pk: dict, today: date) -> dict:
    for_id = pk["for_id"]
    is_nda = for_id.startswith("NDA")
    rec = d.get("lg_ndas" if is_nda else "lg_agreements", {}).get(for_id, {})
    entity = rec.get("binds_entity_id") if is_nda else rec.get("entity_id")
    approved = {cl["number"]: cl for cl in pk["approved_version"]["clauses"]}
    final = {cl["number"]: cl for cl in pk.get("final_clauses", [])}
    nums = sorted(set(approved) | set(final))
    differs = [n for n in nums if (approved.get(n) or {}).get("text") != (final.get(n) or {}).get("text")]
    rows = [measure("Final against approved", "SG-2", "same",
                    f"{len(nums) - len(differs)} of {len(nums)} clauses of the final are the same as the version approved by "
                    f"{named(d, pk['approved_version']['approved_by'])} on {long_time(pk['approved_version']['approved_at'])}.",
                    "the approved version and the final", same=len(nums) - len(differs), of=len(nums))]
    for n in differs:
        a, f = approved.get(n) or {}, final.get(n) or {}
        rows.append(measure(f"Differs, clause {n} {(a or f).get('title')}", "SG-2", "differs",
                            f"Approved: \"{a.get('text')}\" Final: \"{f.get('text')}\"", f"clause {n}",
                            approved_figures=a.get("figures"), final_figures=f.get("figures")))
    sig = pk.get("company_signatory_id")
    kind = "NDA" if is_nda else "customer agreement"
    value, cur = (None, "USD") if is_nda else (rec.get("yearly_value"), rec.get("currency"))
    block = pk.get("signature_block_entity_id")
    usd_info = None
    if not is_nda and cur != "USD":
        rate = osm_rate(d, today)
        usd_info = {"currency": cur, "amount": value, "rate_date": rate["date"] if rate else None,
                    "usd_for_one": rate["usd_for_one"] if rate else None,
                    "usd": amt(c(value * rate["usd_for_one"])) if rate else None}
        rows.append(measure("Signatory's authority", "SG-6", "rules silent",
                            f"The yearly value is {cur} {value:,.2f}; SA-1 to SA-4 are in USD, so the table holds no rule "
                            f"and {RULES_HOLD_NOTHING} (SG-6). For information only: {money(usd_info['usd'])} at the "
                            f"company's rate of {long_date(usd_info['rate_date'])} ({usd_info['usd_for_one']} USD for one "
                            f"{cur}).", "the signing authority", usd_value=usd_info))
    else:
        def way(ent):
            rule, holders, who = authority(d, kind, ent, value)
            ok = sig in holders
            return {"entity": ent, "rule": rule, "holders": holders, "standing": "within authority" if ok else "no authority",
                    "words": f"{rule} ({who}" + (f", {money(value)} a year" if value is not None else "") +
                             (f"{', exactly the limit' if value is not None and c(value) in (c(250000), c(1000000)) else ''}"
                              ")") + (": within authority" if ok else f": no authority; {join(named(d, h) for h in holders)} "
                                                                      "may sign")}
        ways = [way(entity)] + ([way(block)] if block and block != entity else [])
        if len({w_["standing"] for w_ in ways}) > 1:
            rows.append(measure("Signatory's authority", "SG-3, SG-4", "disagree",
                                f"Disagree (SG-4): {named(d, sig)}: " + "; ".join(
                                    f"by {('the record' if i == 0 else 'the signature block')}, "
                                    f"{ENTITY_NAMES.get(x['entity'])} ({x['entity']}), {x['words']}"
                                    for i, x in enumerate(ways)) + ". Neither is chosen.", "the signing authority",
                                ways=[{k: x[k] for k in ("entity", "rule", "standing")} for x in ways]))
        else:
            x = ways[0]
            rows.append(measure("Signatory's authority", "SG-3", x["standing"], f"{named(d, sig)}: {x['words']}.",
                                "the signing authority", authority_rule=x["rule"]))
    if block and block != entity:
        rows.append(measure("Entity in the signature block", "SG-4", "disagree",
                            f"Disagree (SG-4): the {'NDA' if is_nda else 'agreement'}'s record names "
                            f"{ENTITY_NAMES.get(entity)} ({entity}); the signature block names {ENTITY_NAMES.get(block)} "
                            f"({block}). Neither is chosen.", "the record and the signature block"))
    else:
        rows.append(measure("Entity in the signature block", "SG-4", "met",
                            f"The signature block names {ENTITY_NAMES.get(entity)} ({entity}), the record's entity.",
                            "the signature block"))
    approver = pk["approved_version"]["approved_by"]
    if sig == approver:
        rows.append(measure("Signatory and approver", "SG-5", "control point",
                            f"{named(d, sig)} approved the version for legal on "
                            f"{long_time(pk['approved_version']['approved_at'])} and is named to sign it. The row names the "
                            "record and no motive.", "the packet", signatory=sig, approver=approver))
    else:
        rows.append(measure("Signatory and approver", "SG-5", "met",
                            f"The signatory {sig} is not the approver {approver}.", "the packet"))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), SIG_PROPOSALS[5]), (("disagree",), SIG_PROPOSALS[4]),
                                   (("control point",), SIG_PROPOSALS[3]), (("differs",), SIG_PROPOSALS[1]),
                                   (("no authority",), SIG_PROPOSALS[2])], SIG_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal, "differs": differs, "usd_for_information": usd_info,
            "for_record": rec, "kind": kind}


# ------------------------------------------------------------------ Obligation Register
OBR_MARKS = ["due soon", "not due", "overdue", "done", "done late", "waiting", "control point", "disagree",
             "rules silent"]
OBR_PROPOSALS = ["for the obligation owners, nothing due", "for the obligation owners, obligations due soon",
                 "for commercial counsel, an obligation overdue", "for commercial counsel, a control point first",
                 "for commercial counsel, the records disagree", "for commercial counsel, the rules do not cover it"]
WINDOW = 30


def due_standing(today: date, due: str) -> tuple[str, int]:
    n = ahead(today, due)
    return ("overdue" if n < 0 else "due soon" if n <= WINDOW else "not due"), n


def recurring_way(today: date, ob: dict, days_after: int) -> dict:
    done = {x["period_end"]: x for x in ob.get("done", [])}
    last = None
    for p in sorted(ob.get("periods", []), key=lambda p: p["end"]):
        due = plus(p["end"], days_after)
        if p["end"] in done:
            on = done[p["end"]]["done_on"]
            late = max(ahead(date.fromisoformat(due), on), 0)
            last = {"period": p["label"], "due": due, "done_on": on, "days_late": late,
                    "standing": "done late" if late > 0 else "done"}
            continue
        st, n = due_standing(today, due)
        return {"days_after": days_after, "next_period": p["label"], "due": due, "days_ahead": n, "standing": st,
                "last_done": last}
    return {"days_after": days_after, "next_period": None, "due": None, "days_ahead": None, "standing": "done",
            "last_done": last}


def obligation_row(d: dict, today: date, ob: dict, contract_words: str) -> tuple[list[dict], dict]:
    """The obligation's row and any control point row, and the facts worked out."""
    kind = ob["kind"]
    head = f"{contract_words}, clause {ob['clause']}; owner {named(d, ob['owner_id'])}"
    facts: dict = {"obligation_id": ob["id"], "kind": kind}
    if kind == "no time":
        row = measure(ob["id"], "OG-8", "rules silent",
                      f"{first_up(ob['what'])}: \"{ob['clause_text']}\" The clause gives no time; {RULES_HOLD_NOTHING} "
                      "(OG-8) and the system gives no date.", head)
        sort_key = None
    elif kind == "after event":
        if not ob.get("event_date"):
            row = measure(ob["id"], "OG-5", "waiting",
                          f"{first_up(ob['what'])} within {ob['days_after_event']} days after {ob['event']}; no "
                          f"{ob['event']} is recorded, so it waits and has no date.", head)
            sort_key = None
        else:
            due = plus(ob["event_date"], ob["days_after_event"])
            st, n = due_standing(today, due)
            row = measure(ob["id"], "OG-2, OG-3", st, f"{first_up(ob['what'])}: due {long_date(due)}, {ahead_words(n)}.",
                          head, due=due, days_ahead=n)
            sort_key = due
    elif kind == "fixed":
        due = ob["due_date"][:10]
        done = (ob.get("done") or [None])[0]
        if done:
            late = max(ahead(date.fromisoformat(due), done["done_on"]), 0)
            st = "done late" if late else "done"
            row = measure(ob["id"], "OG-4", st, f"{first_up(ob['what'])}: due {long_date(due)}; done "
                          f"{long_date(done['done_on'])}" + (f", {plural(late, 'day')} late." if late else "."), head,
                          due=due, done_on=done["done_on"], days_late=late)
        else:
            st, n = due_standing(today, due)
            words_ = (f"due {long_date(due)}, {plural(-n, 'day')} ago, not done" if st == "overdue" else
                      f"due {long_date(due)}, {ahead_words(n)}" + (", the last day of the 30 days" if n == WINDOW else ""))
            row = measure(ob["id"], "OG-2, OG-3", st, f"{first_up(ob['what'])}: {words_}.", head, due=due, days_ahead=n)
        sort_key = due
    else:  # recurring
        ways = [("clause " + ob["clause"], ob["clause_days_after"])]
        if ob.get("record_days_after") not in (None, ob["clause_days_after"]):
            ways.append(("the obligation's record", ob["record_days_after"]))
        worked = [{"record": r, **recurring_way(today, ob, n)} for r, n in ways]
        facts["ways"] = worked

        def words_of(x):
            last = x["last_done"]
            s = (f"within {x['days_after']} days after each period: the next, {x['next_period']}, due "
                 f"{long_date(x['due'])}, {ahead_words(x['days_ahead'])}, {x['standing']}" if x["due"] else
                 f"within {x['days_after']} days after each period: every period done")
            if last:
                s += (f"; {last['period']} was due {long_date(last['due'])} and done {long_date(last['done_on'])}" +
                      (f", {plural(last['days_late'], 'day')} late" if last["days_late"] else ""))
            return s
        if len(worked) > 1:
            row = measure(ob["id"], "OG-7", "disagree",
                          f"{first_up(ob['what'])}. Disagree (OG-7): " +
                          "; ".join(f"by {x['record']}, {words_of(x)}" for x in worked) +
                          ". Each stands after its record; neither is chosen.", head, ways=worked)
        else:
            x = worked[0]
            row = measure(ob["id"], "OG-2, OG-3, OG-4", x["standing"], f"{first_up(ob['what'])}, {words_of(x)}.",
                          head, due=x["due"], days_ahead=x["days_ahead"])
        dues = [x["due"] for x in worked if x["due"]]
        sort_key = min(dues) if dues else None
    rows = [row]
    for x in ob.get("done", []):
        if not x.get("evidence"):
            rows.append(measure(f"Done with no evidence, {ob['id']}", "OG-6", "control point",
                                f"{first_up(ob['what'])}" + (f" for the period ending {long_date(x['period_end'])}"
                                                                if x.get("period_end") else "") +
                                f" is recorded done on {long_date(x['done_on'])} with no evidence. The row names the record "
                                "and no motive.", head, done_on=x["done_on"]))
    facts["sort_date"] = sort_key
    return rows, facts


def obr_proposal(rows) -> str:
    return first_that_applies([r["standing"] for r in rows],
                              [(("rules silent",), OBR_PROPOSALS[5]), (("disagree",), OBR_PROPOSALS[4]),
                               (("control point",), OBR_PROPOSALS[3]), (("overdue",), OBR_PROPOSALS[2]),
                               (("due soon",), OBR_PROPOSALS[1])], OBR_PROPOSALS[0])


def contract_record(d: dict, cid: str) -> tuple[dict | None, str]:
    """(record, words) of a contract the register may list; None when not held."""
    if cid.startswith("AGR-"):
        a = d.get("lg_agreements", {}).get(cid)
        if not a:
            return None, cid
        return a, f"{cid} with {named(d, a['customer_id'])}"
    p = d.get("pc_contracts", {}).get(cid)
    if not p:
        return None, cid
    return p, f"{cid} with {named(d, p.get('vendor_id'))}"


def is_signed(rec: dict, cid: str) -> bool:
    return rec.get("state") == ("signed" if cid.startswith("AGR-") else "active")


# ================================================================== the operations
NdaReview = draft_model("NdaReview", [("term_or_check", "The term or check: Required terms present, Missing, <term>, "
                                       "Confidentiality period, Governing law, Non-solicitation, Return or destruction, "
                                       "Residuals and damages, Clauses outside the playbook or Outside the playbook, clause "
                                       "<n>, Open matters check."),
                                      ("what_the_nda_says", "What the NDA says, with the clause and the figure."),
                                      ("playbook", "The playbook position and rule, for example LPB-2, NR-3.")],
                        NDA_MARKS, NDA_PROPOSALS)
MarkupReview = draft_model("MarkupReview", [("clause", "The clause (Clause 8 Limitation of liability), Unchanged clauses, "
                                             "or Unmarked change, clause <n>."),
                                            ("what_the_markup_does", "What the markup does, with the figure."),
                                            ("playbook", "The playbook position and rule.")], MKP_MARKS, MKP_PROPOSALS)
PacketCheck = draft_model("SignaturePacketCheck", [("check", "The check: Final against approved, Differs, clause <n>, "
                                                    "Signatory's authority, Entity in the signature block, Signatory and "
                                                    "approver."),
                                                   ("what_the_packet_shows", "What the packet shows."),
                                                   ("rule", "The rule, SG- or SA-.")], SIG_MARKS, SIG_PROPOSALS)
RegisterDraft = draft_model("ObligationRegister", [("obligation", "The obligation (OBL-9851), or Done with no evidence, "
                                                    "OBL-<n>."),
                                                   ("contract_clause_and_owner", "The contract, the clause and the owner."),
                                                   ("due_date", "The due date and its days, each way where two.")],
                            OBR_MARKS, OBR_PROPOSALS,
                            head={"contract": (str, Field(
                                "", description="The contract the register is for (AGR-9761, CTR-8603), or today, a "
                                                "hyphen or nothing for the run for the company's date."))})


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    # ---------------------------------------------------------------- the playbook
    @reg(app, "get", "/playbook", "list_playbook_positions", "List the legal playbook",
         "List the legal playbook's positions LPB-1 to LPB-12, each with its topic, what it is for (an NDA, or the "
         "company's customer terms with the clause of the template), the standard, the fallback commercial counsel may "
         "accept, what lies beyond the fallback (the general counsel's), and the standard wording a reply proposes. "
         "Filters, both optional: for (NDA or customer terms) and words (any word in the topic). It reads only.")
    def list_playbook_positions(for_: str | None = Query(None, alias="for", description="NDA or customer terms."),
                                words: str | None = Query(None, description="Words to look for in the topics.")):
        items = [p for p in sorted(d().get("lg_playbook", {}).values(), key=lambda p: int(p["id"].split("-")[1]))
                 if (not for_ or p["for"].lower() == for_.strip().lower()) and any_word(words, p["topic"])]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'position')}." if items else "No position of the playbook matches."}

    # ---------------------------------------------------------------- NDA Review
    def nda_of(ident) -> dict:
        nid = upper(ident)
        n = d().get("lg_ndas", {}).get(nid)
        if n is None:
            raise not_held("NDA", nid, "NDAs start at NDA-9601.")
        return n

    nda_p = Path(..., description="The NDA's id, for example NDA-9601.")

    @reg(app, "get", "/ndas", "list_ndas", "List the NDAs received",
         "List the NDAs the company has received, each with its counterparty, country, purpose, who asked for it, when it "
         "was received and its state (under review or signed). Filters, both optional: words (any word of the "
         "counterparty or purpose) and requested_by (an employee id). It reads only.")
    def list_ndas(words: str | None = Query(None, description="Words to look for."),
                  requested_by: str | None = Query(None, description="An employee id, for example EMP-3300.")):
        items = [{k: n[k] for k in ("id", "counterparty", "country", "purpose", "requested_by", "received_at", "state")}
                 for n in d().get("lg_ndas", {}).values()
                 if any_word(words, n["counterparty"], n["purpose"]) and (not requested_by or n["requested_by"] == upper(requested_by))]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'NDA')}." if items else "No NDA held matches."}

    @reg(app, "get", "/nda-reviews/{nda_id}", "get_nda_review", "Get an NDA with every playbook rule worked out",
         "Read one NDA received, whole, in one call: its counterparty and country, who asked for it and when it was "
         "received, its purpose, whether it is mutual, each clause with its number, title, topic, figures and text, its "
         "cover schedule where one is attached, and the NDA positions of the playbook LPB-1 to LPB-6. Then under "
         "added_by_the_company: rule_measures in the order of the table (the required terms present; each missing term; "
         "the confidentiality period, the governing law, non-solicitation, return or destruction, residuals and damages, "
         "each standard, fallback or beyond the fallback; the clauses outside the playbook; the open matters check), each "
         "with a standing in the words of the marks (present, missing, standard, fallback, beyond the fallback, nothing "
         "found, control point, disagree, rules silent); reply_points, the playbook's standard wording for each term that "
         "is not standard; and proposal_the_rules_give. Exactly 3 years is standard and exactly 5 years fallback; exactly "
         "30 days to return is standard; exactly 12 months of mutual non-solicitation is fallback. A counterparty that is "
         "the other side of an open matter is a control point, naming no motive. An NDA not held answers 404 with the id "
         "written out. It accepts no term, signs nothing and sends nothing.")
    def get_nda_review(nda_id: str = nda_p):
        n = nda_of(nda_id)
        r = nda_review(d(), n)
        return read_answer(n, {"review_drafts": "NDA reviews"},
                           {"received_written_out": long_time(n["received_at"]), "rule_measures": r["rows"],
                            "reply_points": r["reply_points"], "open_matters": r["open_matters"],
                            "proposal_the_rules_give": r["proposal"]},
                           requested_by_name=named(d(), n["requested_by"]),
                           binds=f"{ENTITY_NAMES.get(n['binds_entity_id'])} ({n['binds_entity_id']})",
                           playbook=[d().get("lg_playbook", {})[f"LPB-{i}"] for i in range(1, 7)
                                     if f"LPB-{i}" in d().get("lg_playbook", {})])

    @reg(app, "get", "/nda-reviews/{nda_id}/reviews", "list_nda_reviews", "List the reviews saved on an NDA",
         "Read every NDA review saved on one NDA, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An NDA not held "
         "answers 404.")
    def list_nda_reviews(nda_id: str = nda_p):
        n = nda_of(nda_id)
        return drafts_listing(n.get("review_drafts", []), n["id"], "NDA review")

    @reg(app, "post", "/nda-reviews/{nda_id}/reviews", "save_nda_review", "Save an NDA review for commercial counsel (draft)",
         "Save the review of one NDA: the rows in the order of the table, each with the term or check, what the NDA says, "
         "the playbook position and a mark (present, missing, standard, fallback, beyond the fallback, nothing found, "
         "control point, disagree, rules silent), the proposal, and an optional summary. This is a draft kept on the NDA "
         "with who wrote it, a time and a version number. It accepts no term, signs nothing and sends no reply. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words given or no row is sent; 404 "
         "for an NDA not held; 409 for an NDA already signed.")
    def save_nda_review(body: NdaReview, nda_id: str = nda_p):
        n = nda_of(nda_id)
        if n.get("state") == "signed":
            raise refused(f"{n['id']} is signed. An NDA review covers an NDA under review. Nothing was saved.")
        return save_draft(st, n, "review_drafts", body, "nda_id", n["id"], "NDA review",
                          "No term was accepted and no reply was sent.")

    # ---------------------------------------------------------------- Contract Markup
    def markup_of(ident) -> dict:
        mid = upper(ident)
        m = d().get("lg_markups", {}).get(mid)
        if m is None:
            raise not_held("markup", mid, "Markups start at MKP-9701.")
        return m

    mkp_p = Path(..., description="The markup's id, for example MKP-9701.")

    @reg(app, "get", "/markups", "list_markups", "List the counterparties' markups",
         "List the markups of the company's customer terms received from customers, each with its agreement, customer, "
         "when it was received and the clauses the customer lists as changed. Filters, both optional: agreement_id and "
         "customer_id. It reads only.")
    def list_markups(agreement_id: str | None = Query(None, description="An agreement id, for example AGR-9751."),
                     customer_id: str | None = Query(None, description="A customer id, for example CUS-601.")):
        items = []
        for m in d().get("lg_markups", {}).values():
            a = d().get("lg_agreements", {}).get(m["agreement_id"], {})
            if agreement_id and m["agreement_id"] != upper(agreement_id):
                continue
            if customer_id and a.get("customer_id") != upper(customer_id):
                continue
            items.append({"id": m["id"], "agreement_id": m["agreement_id"], "customer_id": a.get("customer_id"),
                          "received_at": m["received_at"], "listed_changes": m["listed_changes"]})
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'markup')}." if items else "No markup held matches."}

    @reg(app, "get", "/markup-reviews/{markup_id}", "get_markup_review",
         "Get a counterparty's markup with every playbook rule worked out",
         "Read one markup of the company's customer terms, whole, in one call: its agreement with the customer from the "
         "register, the contracting entity, the yearly value by the record and by any pricing schedule, the template "
         "version, who sent it and when, the clauses the customer lists as changed, each clause of the markup beside the "
         "template's, and the positions LPB-7 to LPB-12. Then under added_by_the_company: each clause unchanged, changed, "
         "deleted or added; rule_measures in the order of the table (Unchanged clauses first, then each clause changed, "
         "deleted or added in number order, an unmarked change's control point row after its clause), each with a standing "
         "in the words of the marks (unchanged, wording changed, standard, fallback, beyond the fallback, control point, "
         "disagree, rules silent); reply_points with the playbook's standard wording; and proposal_the_rules_give. A cap "
         "equal to the yearly value is standard; exactly 150.0% is fallback; exactly 45 days and 24 months are fallback; a "
         "deleted cap is no cap. A markup not held answers 404 with the id written out. It agrees nothing and sends "
         "nothing.")
    def get_markup_review(markup_id: str = mkp_p):
        m = markup_of(markup_id)
        r = markup_review(d(), m)
        a = d().get("lg_agreements", {}).get(m["agreement_id"], {})
        return read_answer(m, {"review_drafts": "markup reviews"},
                           {"received_written_out": long_time(m["received_at"]), "clause_status": r["clause_status"],
                            "rule_measures": r["rows"], "reply_points": r["reply_points"],
                            "proposal_the_rules_give": r["proposal"]},
                           agreement=a, customer=named(d(), a.get("customer_id")),
                           template_clauses=template_clauses(),
                           playbook=[d().get("lg_playbook", {}).get(f"LPB-{i}") for i in range(7, 13)])

    @reg(app, "get", "/markup-reviews/{markup_id}/reviews", "list_markup_reviews", "List the reviews saved on a markup",
         "Read every markup review saved on one markup, oldest first, with version, author, time, rows, proposal and "
         "summary. With none saved the list is empty and a sentence says so. A markup not held answers 404.")
    def list_markup_reviews(markup_id: str = mkp_p):
        m = markup_of(markup_id)
        return drafts_listing(m.get("review_drafts", []), m["id"], "markup review")

    @reg(app, "post", "/markup-reviews/{markup_id}/reviews", "save_markup_review",
         "Save a markup review for commercial counsel (draft)",
         "Save the review of one markup: the rows in the order of the table, each with the clause, what the markup does, "
         "the playbook position and a mark (unchanged, wording changed, standard, fallback, beyond the fallback, control "
         "point, disagree, rules silent), the proposal, and an optional summary. A draft kept on the markup with its "
         "author, a time and a version number. It agrees no clause and sends no reply. Refused with 422, and nothing "
         "saved, when a mark or the proposal is not one of the words given; 404 for a markup not held.")
    def save_markup_review(body: MarkupReview, markup_id: str = mkp_p):
        m = markup_of(markup_id)
        return save_draft(st, m, "review_drafts", body, "markup_id", m["id"], "Markup review",
                          "No clause was agreed and no reply was sent.")

    # ---------------------------------------------------------------- Signature Packet Check
    def packet_of(ident, need_approved=True) -> dict:
        sid = upper(ident)
        p = d().get("lg_signature_packets", {}).get(sid)
        if p is None:
            raise not_held("signature packet", sid, "Signature packets start at SIG-9801.")
        if need_approved and not p.get("approved_version"):
            raise refused(f"{sid} has no approved version. A signature packet is checked once commercial counsel has "
                          "approved a version. Nothing was saved.")
        return p

    sig_p = Path(..., description="The packet's id, for example SIG-9801.")

    @reg(app, "get", "/signing-authority", "list_signing_authority", "List the signing authority",
         "List the signing authority SA-1 to SA-5 (who may sign an NDA, and a customer agreement by its yearly value in "
         "USD; a value equal to a limit is within it), SA-1 to SA-4 each with its holders, the people of the register who "
         "hold each role it names; a managing director signs for their own entity only. It reads only.")
    def list_signing_authority():
        items = []
        for sid, rec in sorted(d().get("lg_signing_authority", {}).items(), key=lambda x: int(x[0].split("-")[1])):
            items.append(rec if sid == "SA-5" else {**rec, "holders": [named(d(), h) for h in role_holders(d(), sid)]})
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'rule')}."}

    @reg(app, "get", "/signature-packets", "list_signature_packets", "List the signature packets",
         "List the signature packets, each with the agreement or NDA it is for, who prepared it and when, whether a "
         "version is approved, the company's signatory and its state. Filter, optional: for_id. It reads only.")
    def list_signature_packets(for_id: str | None = Query(None, description="An agreement or NDA id.")):
        items = [{"id": p["id"], "for_id": p["for_id"], "prepared_by": p["prepared_by"], "prepared_at": p["prepared_at"],
                  "approved": bool(p.get("approved_version")), "company_signatory_id": p["company_signatory_id"],
                  "state": p["state"]}
                 for p in d().get("lg_signature_packets", {}).values() if not for_id or p["for_id"] == upper(for_id)]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'packet')}." if items else "No signature packet held matches."}

    @reg(app, "get", "/signature-packet-checks/{packet_id}", "get_signature_packet_check",
         "Get a signature packet with every signing rule worked out",
         "Read one signature packet, whole, in one call: the agreement or NDA it is for (with its customer or "
         "counterparty, entity, yearly value and currency), who prepared it and when, the version commercial counsel "
         "approved with who approved it and when, the final version's clauses, the company's signatory with the role "
         "from the register, the counterparty's signatory, the entity named in the signature block, and SA-1 to SA-5. "
         "Then under added_by_the_company: each clause the same or different; the signatory's authority by the record's "
         "entity and, where the signature block names another, by that entity too (a value equal to a limit is within "
         "it); for a value in OSM, the value in USD at the company's rate of the day for information only; "
         "rule_measures in the order of the table with a standing in the words of the marks (same, differs, within "
         "authority, no authority, met, control point, disagree, rules silent); and proposal_the_rules_give. A packet not "
         "held answers 404; a packet with no approved version 409 (\"SIG-9807 has no approved version. A signature packet "
         "is checked once commercial counsel has approved a version.\"). It signs, releases and sends nothing.")
    def get_signature_packet_check(packet_id: str = sig_p):
        p = packet_of(packet_id)
        r = packet_check(d(), p, today())
        return read_answer(p, {"check_drafts": "signature packet checks"},
                           {"approved_written_out": long_time(p["approved_version"]["approved_at"]),
                            "clauses_that_differ": r["differs"], "usd_for_information": r["usd_for_information"],
                            "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                           kind=r["kind"], for_record=r["for_record"],
                           company_signatory=named(d(), p["company_signatory_id"]),
                           signing_authority=list(d().get("lg_signing_authority", {}).values()))

    @reg(app, "get", "/signature-packet-checks/{packet_id}/reviews", "list_signature_packet_checks",
         "List the checks saved on a signature packet",
         "Read every check saved on one signature packet, oldest first, with version, author, time, rows, proposal and "
         "summary. With none saved the list is empty and a sentence says so. A packet not held answers 404.")
    def list_signature_packet_checks(packet_id: str = sig_p):
        p = packet_of(packet_id, need_approved=False)
        return drafts_listing(p.get("check_drafts", []), p["id"], "signature packet check")

    @reg(app, "post", "/signature-packet-checks/{packet_id}/reviews", "save_signature_packet_check",
         "Save a signature packet check for commercial counsel (draft)",
         "Save the check of one signature packet: the rows in the order of the table, each with the check, what the "
         "packet shows, the rule and a mark (same, differs, within authority, no authority, met, control point, disagree, "
         "rules silent), the proposal and an optional summary. A draft kept on the packet. It releases nothing and signs "
         "nothing. Refused with 422 when a mark or the proposal is not one of the words given; 404 for a packet not held; "
         "409 for a packet with no approved version.")
    def save_signature_packet_check(body: PacketCheck, packet_id: str = sig_p):
        p = packet_of(packet_id)
        return save_draft(st, p, "check_drafts", body, "packet_id", p["id"], "Signature packet check",
                          "Nothing was released, signed or sent.")

    # ---------------------------------------------------------------- Obligation Register
    def register_for(contract: str | None) -> dict:
        t = today()
        word = (contract or "").strip()
        if word.lower() in ("", "today", "-", t.isoformat(), long_date(t.isoformat()).lower()):
            rows, read = [], []
            items = []
            for ob in d().get("lg_obligations", {}).values():
                rec, words_ = contract_record(d(), ob["contract_id"])
                if rec is None or not is_signed(rec, ob["contract_id"]):
                    continue
                rs, facts = obligation_row(d(), t, ob, words_)
                if rs[0]["standing"] in ("overdue", "due soon", "disagree", "rules silent") or len(rs) > 1:
                    items.append((facts["sort_date"] or "9999-12-31", ob["id"], rs))
                    if ob["contract_id"] not in read:
                        read.append(ob["contract_id"])
            for _, _, rs in sorted(items):
                rows += rs
            return {"for": f"today, {long_date(t.isoformat())}", "key": f"OBR-{t.isoformat()}", "contracts_read": read,
                    "rows": rows}
        cid = upper(word)
        if not (cid.startswith("AGR-") or cid.startswith("CTR-")):
            raise HTTPException(422, f"{word} is not a contract id or today. Send AGR-<n>, CTR-<n>, or today.")
        rec, words_ = contract_record(d(), cid)
        if rec is None:
            raise not_held("contract", cid, "The register reads customer agreements AGR- and procurement contracts CTR-.")
        if not is_signed(rec, cid):
            state = rec.get("state")
            words_state = "a draft" if state == "draft" else state
            raise refused(f"{cid} is {words_state}. The obligation register covers signed contracts. Nothing was saved.")
        items = []
        for ob in d().get("lg_obligations", {}).values():
            if ob["contract_id"] != cid:
                continue
            rs, facts = obligation_row(d(), t, ob, words_)
            items.append((facts["sort_date"] or "9999-12-31", ob["id"], rs))
        rows = [r for _, _, rs in sorted(items) for r in rs]
        return {"for": cid, "key": f"OBR-{cid}", "contracts_read": [cid], "rows": rows, "contract": rec}

    @reg(app, "get", "/obligations", "list_obligations", "List the obligations register",
         "List the obligations of the company under its contracts, each with its contract (a customer agreement AGR- or a "
         "procurement contract CTR-), clause, what is to be done, owner and kind (fixed date, recurring, after an event, "
         "or no time given). Filters, all optional: contract_id, owner_id and words (any word of what is to be done). It "
         "reads only and works out no date.")
    def list_obligations(contract_id: str | None = Query(None, description="A contract id."),
                         owner_id: str | None = Query(None, description="An employee id."),
                         words: str | None = Query(None, description="Words to look for.")):
        items = [{k: o.get(k) for k in ("id", "contract_id", "clause", "what", "owner_id", "kind", "clause_text")}
                 for o in d().get("lg_obligations", {}).values()
                 if (not contract_id or o["contract_id"] == upper(contract_id))
                 and (not owner_id or o["owner_id"] == upper(owner_id)) and any_word(words, o["what"], o["clause_text"])]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'obligation')}." if items else "No obligation held matches."}

    @reg(app, "get", "/obligation-register", "get_obligation_register",
         "Get the obligations register of a contract, or for today, with every rule worked out",
         "Read the obligations register in one call, for one signed contract (a customer agreement AGR- once signed, or a "
         "procurement contract CTR- while active) or, with today, a hyphen or nothing, for the run for the company's "
         "date. For each obligation: its contract with the customer or supplier, clause and text, owner, kind, periods "
         "and done records; and under added_by_the_company the due date the system works out, its days ahead or past, a "
         "standing in the words of the marks (due soon, not due, overdue, done, done late, waiting, control point, "
         "disagree, rules silent), the last period done, each way where the obligation's record and the clause give a "
         "different period, and a control point row for a done record with no evidence. Due soon is on or after today and "
         "on or before today plus 30 days: exactly 30 days ahead is due soon. The run for today lists every obligation "
         "overdue or due soon and every row a control point, disagree or rules silent, in the order of the earliest due "
         "date, those with no date last. Renewal, notice and price review dates are the procurement renewal watch's and "
         "are not listed. A contract not held answers 404; a contract not signed 409 (\"CTR-8650 is a draft. The "
         "obligation register covers signed contracts.\"). It marks nothing done and writes to no counterparty.")
    def get_obligation_register(contract: str | None = Query(None, description="AGR-9761, CTR-8603, or today.")):
        r = register_for(contract)
        obs = [o for o in d().get("lg_obligations", {}).values() if o["contract_id"] in r["contracts_read"]]
        saved = d().get("lg_obligation_registers", {}).get(r["key"], {})
        return {"for": r["for"], "register_id": r["key"], "contracts_read": r["contracts_read"],
                "contracts": {cid: contract_record(d(), cid)[1] for cid in r["contracts_read"]},
                "obligations": obs, "drafts_on_file": {"obligation registers": len(saved.get("register_drafts", []))},
                "added_by_the_company": {"rule_measures": r["rows"], "proposal_the_rules_give": obr_proposal(r["rows"]),
                                         "note": "The system names the records only. It marks no obligation done and "
                                                 "writes to no counterparty; the owner acts and commercial counsel decides."}}

    @reg(app, "get", "/obligation-register/reviews", "list_obligation_registers",
         "List the obligation registers saved for a contract or for today",
         "Read every obligation register saved for one contract, or for today, oldest first, with version, author, time, "
         "rows, proposal and summary. With none saved the list is empty and a sentence says so.")
    def list_obligation_registers(contract: str | None = Query(None, description="AGR-9761, CTR-8603, or today.")):
        r = register_for(contract)
        saved = d().get("lg_obligation_registers", {}).get(r["key"], {})
        return drafts_listing(saved.get("register_drafts", []), r["key"], "obligation register")

    @reg(app, "post", "/obligation-register/reviews", "save_obligation_register",
         "Save an obligation register for commercial counsel (draft)",
         "Save the obligation register of one contract, or for today (the field contract: AGR-9761, CTR-8603, today, a "
         "hyphen or nothing): the rows in the order of the table, each with the obligation, the contract, clause and "
         "owner, the due date and a mark (due soon, not due, overdue, done, done late, waiting, control point, disagree, "
         "rules silent), the proposal and an optional summary. A draft kept as OBR-<contract> or OBR-<date>. It marks no "
         "obligation done. Refused with 422 when a mark or the proposal is not one of the words given; 404 or 409 as the "
         "read.")
    def save_obligation_register(body: RegisterDraft):
        r = register_for(body.contract)
        rec = d().setdefault("lg_obligation_registers", {}).setdefault(r["key"], {"id": r["key"], "for": r["for"],
                                                                                   "register_drafts": []})
        return save_draft(st, rec, "register_drafts", body, "register_id", r["key"], "Obligation register",
                          "No obligation was marked done and nothing was sent.")
