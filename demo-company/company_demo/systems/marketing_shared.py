"""Small pieces the parts of the marketing system share.

The search answer with the marketing system's own sentence, the look-up of one record, the standing of a claim of the
register on a day, the figures a text states, and the text check every part uses: the claims of the register a text
states with their standing, the figures no usable claim holds, the words the brand guide bars, a product that is not
promoted, and the length against the channel's limit. Every sum and match is done here, in code.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from fastapi import HTTPException
from pydantic import AfterValidator

from ..common import not_found
from ..seed_marketing_channels import MERGE_FIELD_ALLOWED
from ..seed_registry import named
from .procurement_shared import any_word, days_between, flat, join, long_date, plural, upper, words

NOTHING_SENT = ("Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget or a consent "
                "record. A named person decides.")


def found(items: list, what: str, kind: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The marketing system holds no {kind} that matches.")}


def looked_for(query=None, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if query and words(query):
        parts.append(f"any of the words {', '.join(sorted(set(words(query))))}")
    return "; ".join(parts) or "everything"


def one(d: dict, set_name: str, kind: str, ident) -> dict:
    rid = upper(ident)
    rec = d.get(set_name, {}).get(rid)
    if rec is None:
        raise not_found(kind, rid, f"The marketing system holds no {kind} with that id. Nothing else was looked up and "
                                   "nothing was saved.")
    return rec


def drafts_left_out(record: dict, field: str, label: str) -> dict:
    """A record as held, its saved drafts given only as a count."""
    return {**{k: v for k, v in record.items() if k != field}, "drafts_on_file": {label: len(record.get(field, []))}}


def pct1(part, whole):
    """A percentage to one decimal, rounded half up, worked out in exact decimals. None when the whole is nought."""
    if not whole:
        return None
    return float((Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def product_name(d: dict, pid: str | None) -> str | None:
    if not pid:
        return None
    return (d.get("sl_products", {}).get(pid) or {}).get("item")


def product_label(d: dict, pid: str | None) -> str:
    name = product_name(d, pid)
    return f"{name} ({pid})" if name else (pid or "no product")


def rule_text(d: dict, rid: str) -> str:
    return (d.get("mk_rules", {}).get(rid) or {}).get("text", "")


# ------------------------------------------------------------------ texts sent in a body
BLANK_LETTERS = "\u115f\u1160\u2800\u3164\uffa0"  # letters and signs of Unicode that are drawn as an empty space


def shows_something(text: str) -> bool:
    """Whether a text holds one letter, figure or sign a reader sees: a space, a tab, a character of no width or a
    letter drawn as an empty space shows nothing."""
    return any(unicodedata.category(c)[0] not in "ZCM" and c not in BLANK_LETTERS for c in text or "")


def _needed(text: str) -> str:
    if not shows_something(text):
        raise ValueError("the text is blank; it shows no letter, figure or sign. Nothing was saved.")
    return text


NeededText = Annotated[str, AfterValidator(_needed)]
Author = Annotated[str, AfterValidator(lambda text: text if shows_something(text) else "agent")]


def yes_or_no(name: str, sent: str | None) -> bool | None:
    """A yes or no filter as sent: None when it is left out, refused when it is neither."""
    word = flat(sent)
    if not word:
        return None
    if word in ("yes", "true", "1"):
        return True
    if word in ("no", "false", "0"):
        return False
    raise HTTPException(422, f"{name} is yes or no, not {sent}. Nothing was read.")


def other_merge_fields(text: str) -> list[str]:
    """Every merge field of a text, whatever stands between the braces, other than the one that is allowed."""
    fields = dict.fromkeys(f.strip() for f in re.findall(r"\{([^{}]+)\}", text or ""))
    return [f for f in fields if f.lower().replace(" ", "_") != MERGE_FIELD_ALLOWED]


# ------------------------------------------------------------------ figures
UNIT_WORDS = {"%": "%", "per cent": "%", "bar": "bar", "kg": "kg", "year": "years", "years": "years", "month": "months",
              "months": "months", "week": "weeks", "weeks": "weeks", "day": "days", "days": "days", "hour": "hours",
              "hours": "hours", "minute": "minutes", "minutes": "minutes", "second": "seconds", "seconds": "seconds",
              "cycle": "cycles", "cycles": "cycles"}
FIGURE = re.compile(r"(?<![\w.-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*(%|per cent|bar|kg|years?|months?|weeks?|days?|"
                    r"hours?|minutes?|seconds?|cycles?)(?![A-Za-z])", re.IGNORECASE)
MONEY = re.compile(r"\bUSD\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?")


MOST_DIGITS = 15  # a longer whole number is not held exactly


def number_of(whole: str, part: str | None) -> float:
    digits = len(whole.replace(",", ""))
    if digits > MOST_DIGITS:
        raise HTTPException(422, f"The text states a figure of {digits} digits; a figure of more than {MOST_DIGITS} digits "
                                 "before the decimal point is not read. Nothing was checked and nothing was saved.")
    return float(whole.replace(",", "") + (f".{part}" if part else ""))


def figure_words(value: float, unit: str) -> str:
    shown = f"{value:,.0f}" if float(value).is_integer() else f"{value:,}"
    return f"{shown}%" if unit == "%" else (f"USD {value:,.2f}" if unit == "USD" else f"{shown} {unit}")


def figures_in(text: str) -> list[dict]:
    """Every figure the text states: a number with a unit the brand guide reads as a figure (BRW-6), or an amount in USD.
    A number in an id (PRD-1701) or a size (22 mm) is not a figure."""
    out, seen = [], set()
    for m in FIGURE.finditer(text or ""):
        value, unit = number_of(m.group(1), m.group(2)), UNIT_WORDS[m.group(3).lower()]
        if (value, unit) not in seen:
            seen.add((value, unit))
            out.append({"as_written": m.group(0).strip(), "value": value, "unit": unit})
    for m in MONEY.finditer(text or ""):
        value = number_of(m.group(1), m.group(2))
        if (value, "USD") not in seen:
            seen.add((value, "USD"))
            out.append({"as_written": m.group(0).strip(), "value": value, "unit": "USD"})
    return out


def same_figure(a: dict | None, b: dict | None) -> bool:
    return bool(a and b) and float(a["value"]) == float(b["value"]) and a["unit"] == b["unit"]


# ------------------------------------------------------------------ claims
def reference_of(d: dict, rid: str | None) -> dict | None:
    """A customer reference as the sales system holds it, read through the store, without its contact's name."""
    if not rid:
        return None
    ref = d.get("sl_references", {}).get(rid)
    if ref is None:
        return {"id": rid, "held": False, "sentence": f"{rid} is not held by the sales system."}
    acc = d.get("sl_accounts", {}).get(ref["account_id"]) or {}
    return {"id": rid, "held": True, "held_by": "the sales system", "account_id": ref["account_id"],
            "customer": acc.get("name"), "consent_kinds": list(ref["consent"].get("kinds", [])),
            "consent_ends_on": ref["consent"].get("ends_on")}


def source_of(d: dict, claim: dict) -> dict:
    """The record a claim names as its source, as the marketing system's sources hold it (a test report, a standard, a
    procedure or the case note of a customer reference). A case note names the sales system's customer reference, which
    is read through the store and given without its contact."""
    sid = claim.get("source_id")
    src = d.get("mk_sources", {}).get(sid or "")
    if src is None:
        return {"id": sid, "held": False, "sentence": f"{sid or 'No source'} is not held."}
    out = {"held": True, **src}
    if src.get("reference_id"):
        out["customer_reference"] = reference_of(d, src["reference_id"])
    return out


def figure_against_source(d: dict, claim: dict) -> dict:
    fig = claim.get("figure")
    if not fig:
        return {"standing": "no figure", "sentence": "The claim states no figure."}
    src = source_of(d, claim)
    held = [f for f in src.get("figures", []) if f.get("key") == fig.get("key")] if src.get("held") else []
    if not held:
        return {"standing": "not in the source", "sentence": f"The claim states {figure_words(fig['value'], fig['unit'])}; "
                f"{src.get('id') or 'its source'} records no figure for it."}
    if same_figure(fig, held[0]):
        return {"standing": "agrees", "sentence": f"The claim states {figure_words(fig['value'], fig['unit'])}, as "
                f"{src['id']} records."}
    return {"standing": "differs", "sentence": f"The claim states {figure_words(fig['value'], fig['unit'])}; {src['id']} "
            f"records {figure_words(held[0]['value'], held[0]['unit'])}."}


def claim_standing(d: dict, claim: dict, today: str) -> dict:
    """The claim's standing on the company date, worked out from the record: withdrawn, waiting for approval, expired
    (the day after its expiry date), needs legal sign-off (a claim naming a competitor with none recorded) or approved.
    A claim is usable today when it is approved and its figure does not differ from its source's."""
    status = claim["status"]
    reasons = []
    if status == "withdrawn":
        standing = "withdrawn"
        why = claim.get("withdrawn_because")
        reasons.append(f"Withdrawn on {long_date(claim['withdrawn_on'])}" + (f": {why}." if why else "."))
    elif status == "waiting for approval":
        standing = "waiting for approval"
        reasons.append(f"Waiting for approval since {long_date(claim['submitted_on'])}; no approver is recorded.")
    elif claim.get("expires_on") and claim["expires_on"] < today:
        standing = "expired"
        reasons.append(f"Expired on {long_date(claim['expires_on'])}, {plural(days_between(claim['expires_on'], today), 'day')} "
                       "before the company date.")
    elif claim.get("names_competitor") and not claim.get("legal_sign_off"):
        standing = "needs legal sign-off"
        reasons.append(f"It names {claim['names_competitor']}, a competitor; no legal sign-off is recorded (BRW-7).")
    else:
        standing = "approved"
    fig = figure_against_source(d, claim)
    if fig["standing"] == "differs":
        reasons.append("Its figure differs from its source: " + fig["sentence"][0].lower() + fig["sentence"][1:])
    usable = standing == "approved" and fig["standing"] != "differs"
    return {"standing": standing, "usable_today": usable, "figure_against_source": fig["standing"],
            "reasons": reasons or ["Approved and in date."]}


def why_not(st: dict) -> str:
    """The standing of a claim not usable today, in a few words: its standing, or that its figure differs from its source."""
    return "its figure differs from its source" if st["standing"] == "approved" else st["standing"]


def claim_line(d: dict, cid: str, today: str) -> dict:
    claim = d.get("mk_claims", {}).get(cid)
    if claim is None:
        return {"claim_id": cid, "held": False, "standing": "not held", "usable_today": False,
                "reasons": [f"{cid} is not in the claims register."]}
    st = claim_standing(d, claim, today)
    return {"claim_id": cid, "held": True, "text": claim["text"], **st}


# ------------------------------------------------------------------ the text check
def normal(text: str) -> str:
    text = (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split())


def channel_of(d: dict, channel: str) -> dict:
    want = flat(channel)
    for ch in d.get("mk_channels", {}).values():
        if flat(ch["name"]) == want or ch["id"] == upper(channel):
            return ch
    names = ", ".join(c["name"] for c in sorted(d.get("mk_channels", {}).values(), key=lambda c: c["id"]))
    raise HTTPException(422, f"No channel named {channel}. Use one of: {names}. Nothing was checked.")


def length_of(text: str, channel: dict) -> dict:
    n_words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", text or ""))
    n_chars = len(text or "")
    unit = channel["limit_unit"]
    n = n_words if unit == "words" else n_chars
    limit = channel["limit"]
    within = n <= limit
    sentence = (f"{plural(n, unit[:-1])} against the {channel['name']} limit of {limit:,} {unit}: "
                + ("within" + (", exactly the limit" if n == limit else "") if within else f"{n - limit:,} over") + ".")
    return {"channel": channel["name"], "words": n_words, "characters": n_chars, "measured_in": unit, "length": n,
            "limit": limit, "within": within, "over_by": max(0, n - limit), "sentence": sentence}


def text_check(d: dict, text: str, channel_name: str, product_id: str | None, today: str) -> dict:
    channel = channel_of(d, channel_name)
    pid = upper(product_id) if product_id else None
    if pid and pid not in d.get("sl_products", {}):
        raise HTTPException(404, f"No product with id {pid}. The sales system's price book holds PRD-1701 to PRD-1709. "
                                 "Nothing was checked.")
    low = normal(text)
    claims = sorted(d.get("mk_claims", {}).values(), key=lambda c: c["id"])
    stated = []
    for c in claims:
        hit = next((p for p in c.get("phrases", []) if normal(p) in low), None)
        if hit:
            st = claim_standing(d, c, today)
            stated.append({"claim_id": c["id"], "phrase_found": hit, "products": c.get("products", []), **st})
    other_product = [s["claim_id"] for s in stated if pid and s["products"] and pid not in s["products"]]
    figures = []
    for f in figures_in(text):
        holders = [c for c in claims if same_figure(c.get("figure"), f)]
        usable = [c["id"] for c in holders if claim_standing(d, c, today)["usable_today"]]
        others = [{"claim_id": c["id"], "standing": why_not(claim_standing(d, c, today)), "usable_today": False}
                  for c in holders if c["id"] not in usable]
        figures.append({**f, "held_by_a_usable_claim": usable, "held_by_claims_not_usable": others,
                        "held": bool(usable)})
    barred = []
    rules = d.get("mk_rules", {})
    for w in rules.get("BRW-3", {}).get("words", []):
        if re.search(rf"(?<![\w-]){re.escape(w.lower())}(?![\w-])", low):
            barred.append({"word": w, "rule": "BRW-3", "why": "a word the company does not use"})
    for us, uk in rules.get("BRW-8", {}).get("spellings", {}).items():
        if re.search(rf"(?<![\w-]){re.escape(us)}(?![\w-])", low):
            barred.append({"word": us, "rule": "BRW-8", "why": f"not UK spelling; the company writes {uk}"})
    not_promoted = []
    for m in sorted(d.get("mk_product_messaging", {}).values(), key=lambda x: x["id"]):
        if m.get("promoted"):
            continue
        names = [m["product_id"]] + list(m.get("names_used", []))
        hit = next((n for n in names if normal(n) in low), None)
        if hit:
            not_promoted.append({"product_id": m["product_id"], "name_found": hit, "rule": "BRW-5"})
    if pid and pid not in [x["product_id"] for x in not_promoted]:
        mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == pid), {})
        if mess and not mess.get("promoted"):
            not_promoted.append({"product_id": pid, "name_found": "the product the check was asked for", "rule": "BRW-5"})
    length = length_of(text, channel)
    findings = []
    for s in stated:
        if not s["usable_today"]:
            findings.append(f"{s['claim_id']} is stated ({s['phrase_found']}) and is not usable today: {why_not(s)}.")
    for f in figures:
        if not f["held"]:
            others = "; ".join(f"{o['claim_id']} holds it, {o['standing']}" for o in f["held_by_claims_not_usable"])
            findings.append(f"{f['as_written']} is held by no usable claim" + (f" ({others})" if others else "") + ".")
    for b in barred:
        findings.append(f"\"{b['word']}\": {b['why']} ({b['rule']}).")
    for x in not_promoted:
        findings.append(f"{x['product_id']} is not promoted ({x['rule']}); found: {x['name_found']}.")
    for cid in other_product:
        findings.append(f"{cid} is a claim for another product, not {pid}.")
    if not length["within"]:
        findings.append(length["sentence"])
    return {"channel": channel["name"], "product_id": pid, "product": product_name(d, pid),
            "claims_stated": stated, "claims_of_another_product": other_product, "figures": figures,
            "figures_not_held": [f["as_written"] for f in figures if not f["held"]], "barred_words": barred,
            "products_not_promoted_named": not_promoted, "length": length, "findings": findings,
            "nothing_to_correct": not findings,
            "sentence": ("Nothing to correct: every claim stated is usable, every figure is an approved claim's, no barred word, "
                         "no product that is not promoted, and the length is within the limit." if not findings else
                         f"{plural(len(findings), 'point')} to correct.") + " The check reads only; it saves nothing."}


__all__ = ["NOTHING_SENT", "found", "looked_for", "one", "drafts_left_out", "pct1", "product_name", "product_label",
           "rule_text", "NeededText", "Author", "shows_something", "yes_or_no", "other_merge_fields", "number_of", "figures_in", "figure_words", "same_figure", "reference_of", "source_of", "figure_against_source", "claim_standing",
           "claim_line", "normal", "channel_of", "length_of", "text_check", "any_word", "days_between", "flat", "join",
           "long_date", "named", "plural", "upper", "words"]
