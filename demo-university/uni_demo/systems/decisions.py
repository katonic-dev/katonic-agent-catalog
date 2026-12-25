"""What every change made in the name of a member of staff needs: the words of a refusal, the member of staff and their
role from the register, the saved draft a decision follows and whether it still agrees with the records, a decision made
once, the note of who did what and on which day, the answer, and the read of a system's decision rules.

Every function here reads. A change makes all its checks first, and writes only when every one has passed. A refusal
gives its reason and ends with a sentence saying that nothing was done, which the caller passes as `nothing`.
"""

import unicodedata

from fastapi import FastAPI, HTTPException

from ..common import conflict, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import staff_of
from .shared import join, plural

NOTHING = "Nothing was changed."
SHOWS_NOTHING = "\u115f\u1160\u2800\u3164\uffa0"  # the fillers of Hangul and the blank of Braille, which are no spaces by category


# ------------------------------------------------------------------ words
def said(text) -> str:
    """The text without the blanks around it, or an empty string when it says nothing. Spaces, tabs, line ends,
    non-breaking spaces and characters that show nothing are all blanks, and so is an accent with no letter under it."""
    text = str(text or "").strip()
    return text if any(not c.isspace() and c not in SHOWS_NOTHING and
                       unicodedata.category(c) not in ("Cf", "Cc", "Mn", "Me", "Mc") for c in text) else ""


def refused(reason: str, nothing: str = NOTHING) -> HTTPException:
    """409: the records or a rule forbid it."""
    return conflict(f"{reason} {nothing}")


def not_valid(reason: str, nothing: str = NOTHING) -> HTTPException:
    """422: a field is blank, missing for this decision, or cannot be used."""
    return HTTPException(422, f"{reason} {nothing}")


# ------------------------------------------------------------------ the member of staff
def roles_of(d: dict, rule_set: str, operation: str) -> tuple:
    """The roles that may call an operation, from the rule of the set that names it."""
    for rule in d[rule_set].values():
        if operation in rule.get("roles", {}):
            return tuple(rule["roles"][operation])
    raise KeyError(f"no rule of {rule_set} names the roles of {operation}")


def named_staff(d: dict, ident, *, field: str, act: str, roles: tuple = (), nothing: str = NOTHING) -> dict:
    """The member of staff a change is made in the name of, as the register holds them.

    field is the name of the body field, act what the person does, as in "decides an extension request". A blank is
    422, an id the register does not hold 404, and a role that is not one of roles 409. With no roles given any
    member of staff passes, and the caller checks what makes this one the right person."""
    if not said(ident):
        raise not_valid(f"{field} is blank. Give the staff id of the person who {act}.", nothing)
    person = staff_of(d, said(ident))
    if person is None:
        raise not_found("member of staff", said(ident).upper(),
                        f"{field} takes a staff id the register holds, for example STF-405. {nothing}")
    if roles and person["role"] not in roles:
        who = " or the ".join(roles)
        raise refused(f"{person['id']} {person['name']} holds the role of {person['role']}. The {who} {act}.", nothing)
    return person


# ------------------------------------------------------------------ the saved draft
def saved_draft(record: dict, field: str, version: int, what: str, nothing: str = NOTHING) -> dict:
    """The saved draft with this version number. field is where the record keeps its drafts, what the name of the draft,
    as in "extension review"."""
    drafts = record.get(field) or []
    for draft in drafts:
        if draft["version"] == version:
            return draft
    if not drafts:
        raise refused(f"No {what} is saved on {record['id']}, so there is no version {version}. Save one first.", nothing)
    raise refused(f"No version {version} of the {what} is saved on {record['id']}, which holds "
                  f"{plural(len(drafts), 'version')}: {join(x['version'] for x in drafts)}.", nothing)


def measure_of(item: str, measures: list) -> dict | None:
    """The measure a draft's row is about: the row's item starts with the measure's id. The longest id wins."""
    text = " ".join(str(item).split()).upper()
    found = [m for m in measures if text.startswith(m["item"].upper()) and not text[len(m["item"]):][:1].isalnum()]
    return max(found, key=lambda m: len(m["item"]), default=None)


def draft_agrees(draft: dict, measures: list, what: str, *, passed_over: tuple = (), nothing: str = NOTHING) -> None:
    """Refuse a draft that does not agree with the records as they stand: a mark that differs from the measure's
    standing, a row about nothing the system measures, or a measure without a row.

    measures are the ones the case's review gives at this moment. A row whose mark is in passed_over states nothing the
    records can confirm, such as "not asked", and is not compared."""
    faults, seen = [], set()
    for row in draft["rows"]:
        m = measure_of(row["item"], measures)
        if m is not None:
            seen.add(m["item"])
        if row["mark"] in passed_over:
            continue
        if m is None:
            faults.append(f"has a row for {row['item']}, which the records do not measure.")
        elif row["mark"] != m["standing"]:
            faults.append(f"marks {m['item']} {row['mark']}; the records show {m['standing']}.")
    missing = [m["item"] for m in measures if m["item"] not in seen]
    if missing:
        faults.append(f"has no row for {join(missing)}.")
    if faults:
        raise refused(f"Version {draft['version']} " + " It also ".join(faults) + f" Save a new {what} first.", nothing)


# ------------------------------------------------------------------ who did what, and once
def signed(st, person: dict, **facts) -> dict:
    """The note a change keeps on its record: who, in which role, on which university date, and the facts given."""
    return {"by": person["id"], "name": person["name"], "role": person["role"],
            "on": st.settings.university_today.isoformat(), **facts}


def signed_words(note: dict) -> str:
    """STF-405 Wenna Thorley on 30 Nov 2026."""
    return f"{note['by']} {note['name']} on {long_date(note['on'])}"


def only_once(note: dict | None, done: str, nothing: str = NOTHING) -> None:
    """Refuse a second decision. note is the one the record keeps, or None, and done what it did, as in "EXR-5401 was
    granted"."""
    if note:
        raise refused(f"{done} by {signed_words(note)}, and that is done once.", nothing)


def applied(message: str, **fields) -> dict:
    """The answer of a change that was made."""
    return {"applied": True, "kind": "change", **fields, "message": message}


# ------------------------------------------------------------------ the read of the rules
def decision_rules_read(app: FastAPI, st, *, path: str, op: str, rule_set: str, of_what: str):
    """Register the read of one system's decision rules. of_what says what they govern, as in "student records"."""
    def read():
        rules = list(st.data.get(rule_set, {}).values())
        return listing(rules, sentence=f"The {of_what} decision rules are {rules[0]['id']} to {rules[-1]['id']}." if rules
                       else f"No {of_what} decision rule is held.")

    reg(app, "get", path, op, f"Get the {of_what} decision rules",
        f"Read the {of_what} decision rules, each with its id, title and words. A rule that names who decides gives, under "
        "roles, the roles for each operation, and a rule with a limit of authority gives it under limits, in USD for each "
        "role. The register's staff list says who holds a role. It judges no case and it reads only.")(read)
