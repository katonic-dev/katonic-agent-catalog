"""Small pieces the parts of the support system share (customer-service/spec/00-company-and-rules.md).

Amounts in cents and percentages to one decimal rounded half up come from the ledger and procurement parts. Here: the
search answer with the support system's own sentence, the first proposal that applies, the service levels SV-1 to SV-4,
the commitments an adviser makes in a conversation, card numbers masked to their last four digits, and
`case_operations` and `period_operations`, which put the three operations every workflow agent of the pack has on the
support app: the one read that gives the whole case with every rule measured (rule_measures, then
proposal_the_rules_give), the list of the drafts saved on the case, and the save of a draft. A saved draft changes
nothing else; its summary ends in "(draft)".
"""


import re
from datetime import date, datetime, timedelta
from typing import Callable, Literal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field, create_model, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import days_between, long_date, long_time
from .ledger_shared import amt, c, money, money_c, percent
from .payables_shared import (Author, blank_or_hyphen, clean_proposal, flat, join, measure, plural, standings_sentence,
                              words)
from .procurement_shared import NeededText

LIMIT_SENTENCE = ("Every count of days is in calendar days and every count of hours in calendar hours; a percentage is to "
                  "one decimal and an average score to two decimals, rounded half up, worked out in exact decimals, so a "
                  "value exactly on a limit falls the way the rule says.")
NOT_A_DECISION = ("The system names the records only and judges no person. It sends, refunds, credits, assigns, merges, "
                  "reopens, closes, escalates, publishes and changes nothing.")
SYSTEM = "support system"

# ---------------------------------------------------------------- the service levels, SV-1 to SV-4
FIRST_RESPONSE_HOURS = {"urgent": 2, "high": 8, "normal": 24, "low": 72}
RESOLUTION_DAYS = {"urgent": 2, "high": 5, "normal": 10, "low": 20}
LEVELS = ["low", "normal", "high", "urgent"]
KEY_ACCOUNT = "key account"


def raised(priority: str, tier: str | None) -> str:
    """SV-4: a key account's ticket or email is raised one level; urgent stays urgent."""
    if tier != KEY_ACCOUNT:
        return priority
    return LEVELS[min(LEVELS.index(priority) + 1, len(LEVELS) - 1)]


def plus_hours(iso: str, hours: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(hours=hours)).isoformat(timespec="minutes")


def plus_days(iso: str, days: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(days=days)).isoformat(timespec="minutes")


def has_passed(due_iso: str, today: str) -> bool:
    """SV-3: the company keeps no clock. A time due on the company's date has not passed; one on an earlier date has."""
    return due_iso[:10] < today[:10]


def target(due_iso: str, done_iso: str | None, today: str) -> str:
    """within or passed: a time recorded at or before the time due is within; nothing recorded, by SV-3."""
    if done_iso:
        return "within" if done_iso <= due_iso else "passed"
    return "passed" if has_passed(due_iso, today) else "within"


def service_level(ticket: dict, today: str, priority: str | None = None) -> dict:
    """The two targets of a ticket at its priority as it stands (or the priority given), each with its standing."""
    p = priority or ticket["priority"]
    first_due = plus_hours(ticket["opened_at"], FIRST_RESPONSE_HOURS[p])
    resolution_due = plus_days(ticket["opened_at"], RESOLUTION_DAYS[p])
    return {"priority": p, "first_response_due": first_due, "first_response_at": ticket.get("first_response_at"),
            "first_response": target(first_due, ticket.get("first_response_at"), today),
            "resolution_due": resolution_due, "resolved_at": ticket.get("resolved_at"),
            "resolution": target(resolution_due, ticket.get("resolved_at"), today)}


OPEN_STATES = ("new", "open", "waiting on us", "pending customer")


def is_open(ticket: dict) -> bool:
    return ticket.get("state") in OPEN_STATES


# ---------------------------------------------------------------- what a conversation holds
COMMITMENT = re.compile(r"\b(i will|i'll|we will|we'll)\b", re.IGNORECASE)
MONEY_WORDS = ("refund", "credit", "replacement", "replace")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")


def commitments(lines: list) -> list[dict]:
    """Each adviser line holding I will, I'll, we will or we'll, with its number."""
    return [{"line": i + 1, "at_second": x["at_second"], "text": x["text"]}
            for i, x in enumerate(lines) if x["speaker"] == "adviser" and COMMITMENT.search(x["text"])]


def money_promised(line_text: str) -> bool:
    return any(w in words(line_text) for w in MONEY_WORDS)


def mask_cards(text: str) -> tuple[str, list[str]]:
    """Every run of 13 to 19 digits masked to its last four; the endings found."""
    endings: list[str] = []

    def cut(m):
        digits = re.sub(r"\D", "", m.group(0))
        endings.append(digits[-4:])
        return f"[card number ending {digits[-4:]}]"

    return CARD.sub(cut, text or ""), endings


def minutes_seconds(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    if not m:
        return plural(s, "second")
    return f"{plural(m, 'minute')} {plural(s, 'second')}" if s else plural(m, "minute")


def offset(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def ids_named(text: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"\b(?:ORD-45\d{2}|TKT-41\d{2})\b", text or "")))


# ---------------------------------------------------------------- articles
def article_current(article: dict, today: str) -> tuple[bool, int]:
    """RD-3 and QR-3: published and reviewed within the 365 calendar days up to and including the company's date."""
    days = days_between(article["reviewed_on"], today)
    return bool(article.get("published")) and days <= 365, days


# ---------------------------------------------------------------- months and weeks
FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
LAST_YEAR = 9998  # the last year a month or a week is read in: the day after it is still a date


def month_number(word: str) -> int | None:
    """1 to 12 for a month's name or its first letters, three or more, with or without a full stop (Oct, Oct., Sept,
    October); None for any other word."""
    word = word.removesuffix(".")
    return next((i for i, name in enumerate(FULL_MONTHS, start=1) if len(word) >= 3 and name.lower().startswith(word.lower())), None)


def month_label(period: str) -> str:
    y, m = period.split("-")
    return f"{FULL_MONTHS[int(m) - 1]} {y}"


def month_end(period: str) -> str:
    y, m = (int(x) for x in period.split("-"))
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return (nxt - timedelta(days=1)).isoformat()


def previous_month(period: str) -> str:
    y, m = (int(x) for x in period.split("-"))
    return f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"


def read_month(value, today: str) -> str:
    """A month as 2026-10, October 2026, Oct 2026 or Oct. 2026. Empty, today or a hyphen: the last month ended."""
    text = str(value or "").strip().lower()
    if text in ("", "today", "-"):
        t = date.fromisoformat(today)
        first = t.replace(day=1)
        last_ended = first - timedelta(days=1) if month_end(f"{t.year}-{t.month:02d}") >= today else t
        return f"{last_ended.year}-{last_ended.month:02d}"
    year = month = None
    if m := re.fullmatch(r"([0-9]{4})-([0-9]{1,2})", text):
        year, month = m[1], int(m[2])
    elif m := re.fullmatch(r"([a-z]+\.?) ([0-9]{4})", " ".join(text.replace(",", " ").split())):
        year, month = m[2], month_number(m[1])
    if month and month <= 12 and 1 <= int(year) <= LAST_YEAR:
        return f"{year}-{month:02d}"
    raise HTTPException(422, f"'{value}' is not a month. Write it as 2026-10 or October 2026. Nothing was read.")


def month_ended(period: str, today: str) -> bool:
    """A month whose last day is the company's date or later has not ended."""
    return month_end(period) < today


def week_start(value, today: str) -> str:
    """A week as the date of its first day (2026-11-23, 23 Nov 2026 or 23 Nov. 2026), or a day in it, or SMP-2026-11-23. Empty, today or a
    hyphen: the last week ended. A week runs over seven days from its first day, the day of the week of 23 Nov 2026."""
    anchor = date(2026, 11, 23)
    text = str(value or "").strip()
    if text.upper().startswith("SMP-"):
        text = text[4:]
    if text.lower().startswith("week of "):
        text = text[8:]
    if text.lower() in ("", "today", "-"):
        t = date.fromisoformat(today)
        start = t - timedelta(days=(t - anchor).days % 7)
        return (start - timedelta(days=7)).isoformat()
    try:
        day = date.fromisoformat(text)
    except ValueError:
        m = re.fullmatch(r"([0-9]{1,2}) ([A-Za-z]+\.?) ([0-9]{4})", " ".join(text.replace(",", " ").split()))
        try:
            day = date(int(m[3]), month_number(m[2]) or 0, int(m[1])) if m else None
        except ValueError:
            day = None
    if day is None or day.year > LAST_YEAR:
        raise HTTPException(422, f"'{value}' is not a week. Write the date of its first day, as 2026-11-23 or "
                                 "23 Nov 2026. Nothing was read.")
    return (day - timedelta(days=(day - anchor).days % 7)).isoformat()


# ---------------------------------------------------------------- answers
def found(items: list, what: str, kind: str, **extra) -> dict:
    return {"count": len(items), "items": items, **extra,
            "sentence": (f"Looked for: {what}. Found {len(items)}." if items else
                         f"Looked for: {what}. The support system holds no {kind} that matches.")}


def looked_for(query=None, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if query and words(query):
        parts.append(f"any of the words {', '.join(sorted(set(words(query))))}")
    return "; ".join(parts) or "everything"


def any_word(query, *texts) -> bool:
    wanted = set(words(query))
    if not wanted:
        return True
    return bool(wanted & set(words(" ".join(str(t or "") for t in texts))))


def proposal_of(rows: list, order: list, otherwise: str) -> str:
    marks = [r["standing"] for r in rows]
    for group, proposal in order:
        if any(m in marks for m in group):
            return proposal
    return otherwise


def upper(ident) -> str:
    return str(ident or "").strip().upper()


def one(d: dict, set_name: str, kind: str, ident) -> dict:
    rid = upper(ident)
    rec = d.get(set_name, {}).get(rid)
    if rec is None:
        raise not_found(kind, rid, f"The support system holds no {kind} with that id. Nothing else was looked up and "
                                   "nothing was saved.")
    return rec


def conflict(message: str):
    raise HTTPException(409, message)


def customer_name(d: dict, cid: str | None) -> str:
    return d.get("rg_customers", {}).get(cid or "", {}).get("name", "a customer not held")


def employee_name(d: dict, eid: str | None) -> str:
    return d.get("rg_employees", {}).get(eid or "", {}).get("name", "an employee not held")


def profile_of(d: dict, cid: str | None) -> dict:
    return d.get("su_service_profiles", {}).get(f"SVP-{cid}", {})


def contact_name(d: dict, cid: str | None) -> str:
    return d.get("su_contacts", {}).get(cid or "", {}).get("name", "a contact not held")


# ---------------------------------------------------------------- the read, the drafts and the save
def row_model(name: str, name_field: str, name_help: str, marks: tuple, proposals: tuple, extra: dict | None = None):
    """The body of a save: rows with a name, what the records show, a rule and a mark; the proposal; a summary."""
    mark_type = Literal[marks]  # type: ignore[valid-type]
    proposal_type = Literal[proposals]  # type: ignore[valid-type]

    def mark_clean(cls, value):
        return clean_proposal(value, marks)

    def proposal_clean(cls, value):
        return clean_proposal(value, proposals)

    row = create_model(
        f"{name}Row", __base__=ForgivingModel,
        __validators__={"mark_as_written": field_validator("mark", mode="before")(classmethod(mark_clean))},
        **{name_field: (NeededText, Field(..., min_length=1, description=name_help + " Never a hyphen or a blank.")),
           "what_the_records_show": (NeededText, Field(..., min_length=1, description=(
               "What the records show, in one line, with the figures and dates as the system gave them."))),
           "rule": (str, Field("-", description="The rule the row is about. A hyphen when there is none.")),
           "mark": (mark_type, Field(..., description="One of: " + ", ".join(marks) + "."))})
    fields = {"rows": (list[row], Field(..., min_length=1, description="One row for each measure the system gives, in its order.")),
              "proposal": (proposal_type, Field(..., description=(
                  "One of: " + "; ".join(proposals) + ". Send the words without the word Proposal in front."))),
              "summary": (str, Field("", description="The few lines of summary. May be left empty.")),
              "drafted_by": (Author, Field("agent", description="Who wrote the draft. Free text; a blank is kept as agent."))}
    fields.update(extra or {})
    return create_model(
        name, __base__=ForgivingModel,
        __validators__={"proposal_as_written": field_validator("proposal", mode="before")(classmethod(proposal_clean))},
        **fields)


def added(out: dict, rows: list, proposal: str, decider: str) -> dict:
    silent = [r["sentence"] for r in rows if r["standing"] == "rules silent"]
    return {**out, "rule_measures": rows, "standings_sentence": standings_sentence(rows),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules cover this case.",
            "proposal_the_rules_give": proposal, "note": NOT_A_DECISION + " " + decider}


def case_operations(app, ctx: Ctx, *, base: str, param: str, example: str, what: str, find: Callable, check: Callable,
                    drafts: tuple, name: str, name_field: str, name_help: str, marks: tuple, proposals: tuple,
                    ops: tuple, read_help: str, save_help: str, decider: str, extra_fields: dict | None = None,
                    shown: Callable | None = None, save_check: Callable | None = None, read_path: str = "check",
                    drafts_path: str = "checks"):
    """Register the read, the list of drafts and the save of one kind of case, kept on its record.

    find(d, ident, today) gives the record or raises (404 not held, 409 a set reply); check(d, rec, today) gives
    {"rows", "proposal", ...extras}; shown(d, rec) gives the record as the read shows it (default: the record without its
    drafts); save_check(d, rec) raises where no draft may be saved on the record as it stands."""
    st = ctx.store
    get_op, list_op, save_op = ops
    field, label = drafts
    body_model = row_model(name, name_field, name_help, marks, proposals, extra_fields)
    path_param = Path(..., alias=param, description=f"The {what}'s id, for example {example}.")

    def today():
        return st.settings.company_today.isoformat()

    def as_read(rec):
        base_rec = shown(st.data, rec) if shown else {k: v for k, v in rec.items() if not k.startswith("drafts_")}
        return {**base_rec, "drafts_on_file": {label: len(rec.get(field, []))}}

    @reg(app, "get", f"{base}/{{{param}}}/{read_path}", get_op, f"Get a {what} with every rule worked out",
         read_help + " " + LIMIT_SENTENCE + f" A {what} not held answers 404 with the id written out. It changes nothing.")
    def read_case(ident: str = path_param):
        rec = find(st.data, ident, today())
        out = check(st.data, rec, today())
        rows, proposal = out.pop("rows"), out.pop("proposal")
        return {**as_read(rec), "added_by_the_company": added(out, rows, proposal, decider)}

    read_case.__name__ = get_op

    @reg(app, "get", f"{base}/{{{param}}}/{drafts_path}", list_op, f"List the drafts saved on a {what}",
         f"Read every draft saved on one {what}, oldest first, each with its version, who wrote it and when, its rows, its "
         "proposal and its summary. With none saved the list is empty and a sentence says so. It reads only.")
    def list_drafts(ident: str = path_param):
        rec = find(st.data, ident, today())
        items = rec.get(field, [])
        return {"count": len(items), "items": items, "id": rec["id"],
                "sentence": f"{plural(len(items), 'draft')} saved on {rec['id']}." if items else f"No draft is saved on {rec['id']}."}

    list_drafts.__name__ = list_op

    @reg(app, "post", f"{base}/{{{param}}}/{drafts_path}", save_op, f"Save a draft for the {what} (draft)",
         save_help + " This is a draft, kept with who wrote it, a time and a version number, earlier versions kept. It "
         "changes nothing else. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         f"above, no row is sent or a row's name or its words are blank; 404 for a {what} not held.")
    def save_case(body: body_model, ident: str = path_param):  # type: ignore[valid-type]
        rec = find(st.data, ident, today())
        if save_check:
            save_check(st.data, rec)
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        v = st.add_draft(rec, field, {param: rec["id"], **payload}, drafted_by)
        return {"applied": True, "kind": "draft", param: rec["id"], "draft": v,
                "message": f"Version {v['version']} is saved as a draft on {rec['id']}. Nothing else was changed."}

    save_case.__name__ = save_op
    return body_model


def period_operations(app, ctx: Ctx, *, base: str, param: str, param_help: str, what: str, resolve: Callable,
                      check: Callable, set_name: str, name: str, name_field: str, name_help: str, marks: tuple,
                      proposals: tuple, ops: tuple, read_help: str, save_help: str, decider: str,
                      extra_fields: dict | None = None):
    """The read, the list of drafts and the save of a case the system works out for a period or a choice (a month, a week,
    a day or one record), taken as the query parameter `param`. resolve(d, value, today) gives (key, label, record or
    None) or raises (a set reply is a 409 for the save and a 200 with the sentence for the read: resolve raises
    SetReply); check(d, key, rec, today) gives {"rows", "proposal", ...extras}. Drafts are kept in set_name under key."""
    st = ctx.store
    get_op, list_op, save_op = ops
    body_model = row_model(name, name_field, name_help, marks, proposals,
                           {param: (str, Field("", description=param_help)), **(extra_fields or {})})

    def today():
        return st.settings.company_today.isoformat()

    @reg(app, "get", base, get_op, f"Get the {what} with every rule worked out",
         read_help + " " + LIMIT_SENTENCE + " It changes nothing.")
    def read_case(value: str | None = Query(None, alias=param, description=param_help)):
        try:
            key, label, rec = resolve(st.data, value, today())
        except SetReply as reply:
            return {"read": reply.label, "set_reply": True, "sentence": reply.sentence, "rule_measures": []}
        out = check(st.data, key, rec, today())
        rows, proposal = out.pop("rows"), out.pop("proposal")
        kept = st.data.get(set_name, {}).get(key, {})
        return {"id": key, "read": label, "drafts_on_file": {"drafts": len(kept.get("drafts", []))},
                "added_by_the_company": added(out, rows, proposal, decider)}

    read_case.__name__ = get_op

    @reg(app, "get", f"{base}/drafts", list_op, f"List the drafts saved for the {what}",
         f"Read every draft saved for one {what}, oldest first, each with its version, who wrote it and when, its rows, "
         "its proposal and its summary. With none saved the list is empty and a sentence says so. It reads only.")
    def list_drafts(value: str | None = Query(None, alias=param, description=param_help)):
        try:
            key, label, _ = resolve(st.data, value, today())
        except SetReply as reply:
            return {"count": 0, "items": [], "read": reply.label, "sentence": reply.sentence}
        items = st.data.get(set_name, {}).get(key, {}).get("drafts", [])
        return {"count": len(items), "items": items, "id": key, "read": label,
                "sentence": f"{plural(len(items), 'draft')} saved as {key}." if items else f"No draft is saved as {key}."}

    list_drafts.__name__ = list_op

    @reg(app, "post", f"{base}/drafts", save_op, f"Save a draft of the {what} (draft)",
         save_help + f" The body names the {param}. This is a draft, kept with who wrote it, a time and a version number, "
         "earlier versions kept. It changes nothing else. Refused with 409, and nothing saved, for a set reply; 422 when a "
         "mark or the proposal is not one of the words above, no row is sent or a row's name or its words are blank.")
    def save_case(body: body_model):  # type: ignore[valid-type]
        payload = body.model_dump()
        try:
            key, label, _ = resolve(st.data, payload.get(param), today())
        except SetReply as reply:
            raise HTTPException(409, reply.sentence + " Nothing was saved.")
        drafted_by = payload.pop("drafted_by")
        holder = st.data.setdefault(set_name, {}).setdefault(key, {"id": key, "read": label})
        v = st.add_draft(holder, "drafts", {**payload, param: label}, drafted_by)
        return {"applied": True, "kind": "draft", "id": key, "draft": v,
                "message": f"Version {v['version']} is saved as a draft as {key}. Nothing else was changed."}

    save_case.__name__ = save_op
    return body_model


class SetReply(Exception):
    def __init__(self, label: str, sentence: str):
        super().__init__(sentence)
        self.label, self.sentence = label, sentence


__all__ = ["LIMIT_SENTENCE", "NOT_A_DECISION", "FIRST_RESPONSE_HOURS", "RESOLUTION_DAYS", "KEY_ACCOUNT", "raised",
           "plus_hours", "plus_days", "has_passed", "target", "service_level", "is_open", "OPEN_STATES", "commitments",
           "money_promised", "mask_cards", "minutes_seconds", "offset", "ids_named", "article_current", "month_label",
           "month_end", "previous_month", "read_month", "month_ended", "week_start", "found", "looked_for", "any_word",
           "proposal_of", "upper", "one", "conflict", "customer_name", "employee_name", "profile_of", "contact_name",
           "row_model", "added", "case_operations", "period_operations", "SetReply", "month_number", "NeededText",
           "Author", "blank_or_hyphen", "amt", "c", "money", "money_c",
           "percent", "flat", "join", "measure", "plural", "words", "days_between", "long_date", "long_time", "Body"]
