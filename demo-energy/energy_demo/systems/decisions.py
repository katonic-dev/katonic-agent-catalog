"""What every change made by a named person shares: the input types, who holds which authority, the saved draft a decision
rests on, one decision for each record, and the words of a refusal.

A change checks everything first and writes last, inside one lock, so a refusal leaves the data as it was:

  with st.lock:
      p = held_or_404(d, "op_permits", permit_id, "permit to work", "operations system")
      once(d, p, "authorisation", NOTHING)
      holder_for(d, body.authorised_by, AREA_AUTHORITY, NOTHING, on=p["start_at"])
      draft = saved_draft(p, CHECK, body.draft_version, NOTHING)
      measures = still_true(d, CHECK, p, draft, today, NOTHING)
      refuse_open_rows(p["id"], measures, ("met", "does not apply"), NOTHING)
      p["authorisation"] = signed("authorised", body.authorised_by, today, draft_version=draft["version"])
      st.save()
      return applied("permit_id", p["id"], "permit", p, "...")

NOTHING is the last sentence of every refusal of the change, for example "Nothing was authorised."
"""

from __future__ import annotations

import copy
import re
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import HTTPException
from pydantic import BeforeValidator

from ..common import listing, reg
from ..seed_common import long_date, usd
from .shared import Check, competence_on, join, proposal_of, seen, who

AREA_AUTHORITY = "area authority"  # a competence with an expiry date; every other authority is in op_authorities


# ---------------------------------------------------------------- what a body holds

def _says_something(text: str) -> bool:
    """At least one letter or digit: spaces of any kind, invisible signs and bare punctuation say nothing."""
    return any(c.isalnum() and seen(c) for c in text)


def _sound(value: str) -> str:
    """Half of a two-part sign cannot be written in an answer, so it is refused before anything is saved."""
    if any("\ud800" <= c <= "\udfff" for c in value):
        raise ValueError("the text holds a sign that cannot be written. Nothing was done")
    return value


def _person(value):
    if not isinstance(value, str):
        return value
    _sound(value)
    if not _says_something(value):
        raise ValueError("a person is named by id, for example PER-3002, and this is blank. Nothing was done")
    return value.strip().upper()


def _text(value):
    if not isinstance(value, str):
        return value
    _sound(value)
    if not _says_something(value):
        raise ValueError("the text is blank. Nothing was done")
    return value.strip()


def _optional_text(value):
    if isinstance(value, str) and not _says_something(value):
        return None
    return _text(value)


def _day(value):
    if not isinstance(value, str):
        return value
    text = value.strip()
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            raise ValueError
        date.fromisoformat(text)
    except ValueError:
        raise ValueError("a date is a day of the calendar written YYYY-MM-DD, with no time. Nothing was done") from None
    return text


def _whole(value):
    if isinstance(value, bool):
        raise ValueError("a whole number is needed, not true or false. Nothing was done")
    return value


PersonId = Annotated[str, BeforeValidator(_person)]                   # a person's id; blank is refused with 422
Text = Annotated[str, BeforeValidator(_text)]                         # words that must be there; blank is refused with 422
OptionalText = Annotated[str | None, BeforeValidator(_optional_text)]  # words needed in some cases; blank is None
Day = Annotated[str, BeforeValidator(_day)]                           # YYYY-MM-DD
Whole = Annotated[int, BeforeValidator(_whole)]                       # a version or litres; add ge=1 in the Field


# ---------------------------------------------------------------- refusals

def refusal(reason: str, rules, nothing: str) -> HTTPException:
    """409: the reason with its figures, the rules by id, then what was not done. rules is one id or a list."""
    ids = [rules] if isinstance(rules, str) else list(dict.fromkeys(rules))
    return HTTPException(409, f"{reason} {'Rule' if len(ids) == 1 else 'Rules'} {join(ids)}. {nothing}")


def held_or_404(d: dict, records: str, ident: str, kind: str, system_words: str) -> dict:
    """The record with this id, or a 404 in the words of the system."""
    key = ident.strip().upper()
    r = d.get(records, {}).get(key)
    if r is None:
        raise HTTPException(404, f"No {kind} with id {key}. The {system_words} holds no {kind} with that id. Nothing else was "
                                 "looked up and nothing was saved.")
    return r


# ---------------------------------------------------------------- who may decide

def holder_for(d: dict, person_id: str, authorities, nothing: str, *, on: str | None = None, amount=None) -> dict:
    """The authority the person decides under: {"authority", "person_id", "name", "limit_usd"}. Refused when the person is not
    held, holds none of the authorities (one name, or several any of which will do), or the amount is over their limit.
    The area authority is a competence: it must be in date on the day given as on."""
    wanted = (authorities,) if isinstance(authorities, str) else tuple(authorities)
    held = [a for a in d["op_authorities"].values() if a["person_id"] == person_id]
    person = d["op_people"].get(person_id)
    if not held and person is None:
        raise refusal(f"The company holds no person with id {person_id}.", "AR-1", nothing)
    name = who(d, person_id)
    if AREA_AUTHORITY in wanted:
        if on is None:
            raise TypeError("the area authority is held to a day: give on")
        standing, _ = competence_on(d, person_id, AREA_AUTHORITY, on)
        if standing == "met":
            return {"authority": AREA_AUTHORITY, "person_id": person_id, "name": person["name"], "limit_usd": None}
        if standing == "missing" and len(wanted) == 1:
            raise refusal(f"{name} holds no area authority competence.", "AR-1", nothing)
        if len(wanted) == 1:
            ended = next(c["expires_on"] for c in person["competences"] if c["competence"] == AREA_AUTHORITY)
            raise refusal(f"{name}'s area authority competence expired on {long_date(ended)}, before {long_date(on)}.", "AR-1",
                          nothing)
    fits = [a for a in held if a["authority"] in wanted]
    if not fits:
        raise refusal(f"{name} does not hold the authority of the {' or the '.join(wanted)}.", "AR-1", nothing)
    if amount is not None:
        within = [a for a in fits if a["limit_usd"] is None or Decimal(str(amount)) <= a["limit_usd"]]
        if not within:
            top = max(fits, key=lambda a: a["limit_usd"])
            raise refusal(f"{name}, {top['authority']}, decides up to {usd(top['limit_usd'])}, and this is {usd(amount)}.",
                          ("AR-1", top["limit_rule"]), nothing)
        fits = within
    return {k: fits[0][k] for k in ("authority", "person_id", "name", "limit_usd")}


# ---------------------------------------------------------------- the draft a decision rests on

def saved_version(record: dict, field: str, name: str, version: int, nothing: str) -> dict:
    """The saved draft with this version in a field of the record. name is the draft in words, for example "permit review"."""
    drafts = record.get(field) or []
    for v in drafts:
        if v["version"] == version:
            return v
    saved = f"Versions saved: {join(v['version'] for v in drafts)}." if drafts else f"No {name} is saved on it."
    raise refusal(f"{record['id']} has no saved {name} with version {version}. {saved} Save the {name} first.", "AR-3", nothing)


def saved_draft(record: dict, check: Check, version: int, nothing: str) -> dict:
    """The saved draft of a check with this version."""
    return saved_version(record, check.drafts_field, check.name, version, nothing)


def still_true(d: dict, check: Check, record: dict, draft: dict, today: str, nothing: str) -> list[dict]:
    """Read the check again and return its measures. Refused when the draft's proposal is not the one the rules give."""
    measures = check.build(d, record, today)["rule_measures"]
    gives = proposal_of(measures, check.proposals, check.default)
    if draft["proposal"] != gives:
        raise refusal(f"Version {draft['version']} of the {check.name} on {record['id']} proposes \"{draft['proposal']}\", and the "
                      f"rules give \"{gives}\". Save a {check.name} that agrees with the rules first.", "AR-3", nothing)
    return measures


def refuse_open_rows(record_id: str, measures: list[dict], fine, nothing: str, also=()) -> None:
    """Refuse when any measure has a standing that is not in fine, with each such row's sentence and rule. also is one more
    rule id, or several, to name after the rows' own."""
    rows = [m for m in measures if m["standing"] not in fine]
    if rows:
        said = " ".join(f"{m['item'][:1].upper() + m['item'][1:]}, {m['standing']}: {m['sentence']}" for m in rows)
        raise refusal(f"{record_id} has {'a row' if len(rows) == 1 else 'rows'} the rules do not pass. {said}",
                      [m["rule"] for m in rows] + ([also] if isinstance(also, str) else list(also)), nothing)


# ---------------------------------------------------------------- the decision itself

def once(d: dict, record: dict, field: str, nothing: str) -> None:
    """Refuse a second decision: the record already holds one in the field, as signed wrote it."""
    held = record.get(field)
    if held:
        raise refusal(f"A decision is already recorded on {record['id']}: {held['decision']} by {who(d, held['by'])} on "
                      f"{long_date(held['on'])}.", "AR-2", nothing)


def signed(decision: str, person_id: str, today: str, **more) -> dict:
    """A decision as a record holds it: what was decided, by whom, on the company date, and what more the change keeps."""
    return {"decision": decision, "by": person_id, "on": today[:10], **more}


def applied(id_param: str, ident: str, name: str, record: dict, message: str) -> dict:
    """The answer of a change. The record is given as it stands after it, without its saved drafts."""
    return {"applied": True, "kind": "change", id_param: ident,
            name: copy.deepcopy({k: v for k, v in record.items() if not k.endswith("_drafts")}), "message": message}


# ---------------------------------------------------------------- the read of the rules

def register_authority_rules(app, store, system: str) -> None:
    """The read of one system's decision rules and of who holds each authority in it: get_<system>_authority_rules."""

    @reg(app, "get", "/authority-rules", f"get_{system}_authority_rules",
         f"Get the decision rules of the {system} system and who holds each authority",
         f"Read the rules a decision in the {system} system is held to, each with its id, title and words, and under authorities "
         "who may decide: the authority, the person's id and name, the most they may decide in USD where there is a limit, and, "
         "for an area authority, the day the competence expires. It judges no decision and reads only.")
    def get_authority_rules():
        d = store.data
        rules = [{k: v for k, v in r.items() if k != "systems"} for r in d["op_authority_rules"].values() if system in r["systems"]]
        holders = [{k: a[k] for k in ("authority", "person_id", "name", "limit_usd")}
                   for a in d["op_authorities"].values() if system in a["systems"]]
        if system == "operations":
            holders += [{"authority": AREA_AUTHORITY, "person_id": p["id"], "name": p["name"], "limit_usd": None,
                         "expires_on": c["expires_on"]}
                        for p in d["op_people"].values() for c in p["competences"] if c["competence"] == AREA_AUTHORITY]
        return listing(rules, authorities=holders, sentence=f"The decision rules are {join(r['id'] for r in rules)}.")
