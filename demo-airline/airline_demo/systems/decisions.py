"""What every change made in the name of a member of staff needs: the name with a blank one refused, the check of the
saved draft it stands on, the check of a role's authority, a refusal in one wording, the record of who did what on the
company date, the answer of a change, and the read that lists a system's own rules.

A change makes every check before its first write, on the records as they stand, and writes while it holds the store's
lock. The company keeps no register of staff: a change is given the person's name and, where a rule limits who may do
it, the role the person acts in.
"""

from __future__ import annotations

import unicodedata
from decimal import Decimal
from typing import Annotated

from fastapi import HTTPException
from pydantic import BeforeValidator, Field

from ..common import Ctx, conflict, listing, reg
from ..seed_common import long_date
from .shared import money, plural

NOTHING = "Nothing was changed."


# ------------------------------------------------------------------ what the person sends
# Characters that show as a blank and that Python does not call white space: the Hangul fillers, letters to Python, and
# the empty Braille pattern.
FILLERS = dict.fromkeys((0x115F, 0x1160, 0x2800, 0x3164, 0xFFA0), " ")
# Marks that never show and are not format characters (Cf) to Python: the variation selectors, the grapheme joiner and
# two Khmer vowels.
UNSEEN = {0x034F, 0x17B4, 0x17B5, *range(0x180B, 0x1810), *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)}


def tidy(text: str) -> str:
    """The text with each run of white space and fillers as one space, and without the control characters and the broken
    halves of a character that no answer can carry."""
    kept = "".join(c for c in " ".join(text.translate(FILLERS).split()) if unicodedata.category(c) not in ("Cc", "Cs"))
    return " ".join(kept.split())


def _a_name(value):
    if not isinstance(value, str):
        return value
    text = tidy(value)
    if not any(c.isalpha() for c in text):
        raise ValueError(f"the name of a member of staff is needed, and this one is blank or holds no letter. {NOTHING}")
    return text


def _a_text(value):
    if not isinstance(value, str):
        return value
    text = tidy(value)
    if not any(c.isalnum() for c in text):
        raise ValueError(f"words are needed here, and this text is blank or holds no letter and no figure. {NOTHING}")
    return text


def _a_whole_number(value):
    if isinstance(value, bool):  # true would pass as 1
        raise ValueError(f"a whole number is needed. {NOTHING}")
    return value


# The types of a body's fields. Each still takes its own Field(..., description="...").
StaffName = Annotated[str, BeforeValidator(_a_name), Field(min_length=1)]
WrittenText = Annotated[str, BeforeValidator(_a_text), Field(min_length=1)]
DraftVersion = Annotated[int, Field(ge=1), BeforeValidator(_a_whole_number)]


def same_person(first: str | None, second: str | None) -> bool:
    """Whether two names are one person's: capitals, spaces and marks that do not show make no difference."""
    def plain(name):
        shown = "".join(c for c in unicodedata.normalize("NFKC", name or "")
                        if unicodedata.category(c) != "Cf" and ord(c) not in UNSEEN)
        return tidy(shown).replace(" ", "").casefold()
    return plain(first) != "" and plain(first) == plain(second)


# ------------------------------------------------------------------ the checks
def _one(role: str) -> str:
    return f"{'an' if role[:1].lower() in 'aeiou' else 'a'} {role}"


def refuse(why: str, nothing: str = NOTHING) -> HTTPException:
    """A refusal by a rule or by the state of a record: 409, the reason, then the words that nothing was done."""
    why = why.strip()
    return conflict(f"{why if why.endswith('.') else why + '.'} {nothing}")


def taken_before(what: str, step: dict, nothing: str = NOTHING) -> HTTPException:
    """The refusal of a step taken before, with who took it and when. what is the record and the step, for example
    "CMC-5101 was accepted"; step is what stamp() wrote."""
    return refuse(f"{what} by {step['by']} on {long_date(step['on'])}", nothing)


def saved_draft(rec: dict, field: str, version: int, noun: str, nothing: str = NOTHING) -> dict:
    """The saved draft with this version number, or a refusal that says which versions there are."""
    versions = rec.get(field, [])
    found = next((v for v in versions if v["version"] == version), None)
    if found is None:
        held = f"the versions saved are 1 to {len(versions)}" if len(versions) > 1 else (
            "the one version saved is 1" if versions else "none is saved")
        raise refuse(f"{rec['id']} has no saved {noun} with version {version}: {held}", nothing)
    return found


def check_role(role: str, may: tuple | list, rule: dict, what: str, nothing: str = NOTHING) -> None:
    """Refuse a role that the rule does not let take the step. what is the step, for example "Voiding a payment"."""
    if role not in may:
        raise refuse(f"{what} needs the {' or the '.join(may)} under {rule['id']}; the role given is {role}", nothing)


def check_authority(amount, role: str, levels: list[dict], rule: dict, what: str, nothing: str = NOTHING, *,
                    may: str = "decide", form=money) -> str:
    """Refuse an amount above the role's limit, and otherwise give the sentence that says how it stands to the limit.

    levels is data of the rule, the lowest first: {"role": ..., "limit_usd": ...}, with None for no limit. An amount
    exactly on the limit is within it. The amount is the whole of what the limit is for: where a rule limits a record
    and not a step, add up what the record already carries first. what is the thing that comes to the amount, for example
    "CMC-5170"; may is what the role does with it; form writes an amount the way the system's other reads do."""
    limits = {x["role"]: x["limit_usd"] for x in levels}
    value = Decimal(str(amount))

    def within(limit) -> bool:
        return limit is None or value <= Decimal(str(limit))

    if role not in limits:
        raise refuse(f"{what} needs the {' or the '.join(limits)} under {rule['id']}; the role given is {role}", nothing)
    limit = limits[role]
    if not within(limit):
        able = [r for r, most in limits.items() if within(most)]
        needs = f"it needs the {' or the '.join(able)}" if able else "no role may do it"
        raise refuse(f"{what} comes to {form(amount)}, above the {form(limit)} {_one(role)} may {may} under {rule['id']}: "
                     f"{needs}", nothing)
    if limit is None:
        return f"The {role} has no limit under {rule['id']}."
    if value == Decimal(str(limit)):
        return f"{form(amount)} is exactly the limit of {_one(role)} under {rule['id']}, and within it."
    return f"{form(amount)} is within the {form(limit)} of {_one(role)} under {rule['id']}."


# ------------------------------------------------------------------ the record and the answer
def stamp(ctx: Ctx, by: str, role: str | None = None, **facts) -> dict:
    """Who took a step, in which role, on which company date, and the facts of the step (a draft version, a reason)."""
    return {"by": by, **({"role": role} if role else {}), "on": ctx.settings.airline_today.isoformat(), **facts}


def applied(ident: str, message: str, **facts) -> dict:
    """The answer of a change that was made: the id, the facts as they stand after it, and one message."""
    return {"applied": True, "kind": "change", "id": ident, **facts, "message": message}


# ------------------------------------------------------------------ the rules of a system
def register_rules(app, ctx: Ctx, *, path: str, op: str, record_set: str, title: str, about: str) -> None:
    """The read that lists one system's rules for its changes, from the record set that holds them by id.

    title is what the rules are, for example "passenger desk rules"; about says what they govern."""
    @reg(app, "get", path, op, f"List the {title}",
         f"List the {title}: {about} Each has its id, its title and its text, with the limits it sets as figures where it "
         "has any. A change that a rule forbids is refused with the rule's id. It reads only.")
    def list_rules():
        rules = list(ctx.store.data.get(record_set, {}).values())
        return listing(rules, sentence=f"The system holds {plural(len(rules), 'rule')}"
                                       + (f": {', '.join(r['id'] for r in rules)}." if rules else "."))
