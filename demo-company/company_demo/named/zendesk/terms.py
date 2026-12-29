"""The query of a search at the Zendesk door, cut into its terms: words, phrases, and keywords with a sign and a value.

Nothing here looks at a record. What cannot be read is refused with the term named, and never skipped. search.py says
what each keyword means and finds the records.
"""

from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import datetime, timezone

from ..routes import without_key
from .shared import bad_search, now, unix

MOST_TERMS = 64
LONGEST_QUERY = 10_000  # characters
LONGEST_SHOWN = 100  # characters of a term in a sentence
_KEYWORD = re.compile(r'([^:<>"]*)(<=|>=|[:<>])(.*)', re.S)
_DAY = r"([0-9]{4})-([0-9]{2})-([0-9]{2})"
_TIME = re.compile(_DAY + r"T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(\.[0-9]{1,9})?)?(Z|[+-][0-9]{2}:[0-9]{2})", re.I)
_SPAN = re.compile(r"([0-9]{1,9})(minute|hour|day|week|month|year)s?", re.I)
_SECONDS = {"minute": 60, "hour": 3600, "day": 86400, "week": 7 * 86400}


@dataclass(frozen=True)
class Term:
    """One term of a query. A free word and a phrase have no keyword and no sign."""

    sent: str              # as it was sent, for a sentence; the company's key is out of it before a sentence cuts it
    minus: bool = False
    keyword: str = ""      # in small letters
    sign: str = ""         # one of : < <= > >=
    value: str = ""        # without its quotes, and without the * at its end
    quoted: bool = False
    open: bool = False     # the value ended in *: its last word may be the beginning of a longer one

    @property
    def shown(self) -> str:
        return self.sent if len(self.sent) <= LONGEST_SHOWN else f"{self.sent[:LONGEST_SHOWN]}..."


# ------------------------------------------------------------------ cutting
def terms(call, query: str) -> list[Term]:
    """The terms of a query, each read. They are parted by white space outside double quotes."""
    if len(query) > LONGEST_QUERY:
        raise bad_search(call, f"Parameter query holds {len(query):,} characters. It takes {LONGEST_QUERY:,} at most.")
    if query.count('"') % 2:
        raise bad_search(call, "The query has an open quote. Close it with a second one.")
    pieces = re.findall(r'(?:[^\s"]|"[^"]*")+', query)
    if not pieces:
        raise bad_search(call, "The query holds no term. Send a word, or a keyword with a value such as type:ticket.")
    if len(pieces) > MOST_TERMS:
        raise bad_search(call, f"The query holds {len(pieces)} terms. It takes {MOST_TERMS} at most.")
    return [_read(call, piece) for piece in pieces]


def _read(call, sent: str) -> Term:
    """One piece of a query as a term."""
    term = Term(without_key(call.ctx, sent), minus=sent.startswith("-"))
    rest = sent[1:] if term.minus else sent
    outside = re.sub(r'"[^"]*"', "", rest)
    if "(" in outside or ")" in outside:
        raise bad_search(call, f"{term.shown}: brackets are not served. Terms are joined by and; give a keyword twice for "
                               "or.")
    if rest in ("AND", "OR", "NOT"):
        raise bad_search(call, f"{rest} is not served. Terms are joined by and; give a keyword twice for or, and put a "
                               "minus before a term that must not hold.")
    found = _KEYWORD.fullmatch(rest)
    if found:
        return _with_keyword(call, term, *found.groups())
    value, quoted = _unquoted(call, term, rest)
    if "*" in value:
        raise bad_search(call, f"{term.shown}: * is served only at the end of a keyword's value, such as subject:deliv*.")
    if not words(value):
        raise bad_search(call, f"{term.shown} holds no letter and no digit to look for.")
    return Term(term.sent, term.minus, value=value, quoted=quoted)


def _with_keyword(call, term: Term, keyword: str, sign: str, text: str) -> Term:
    if not keyword:
        raise bad_search(call, f"{term.shown} has no keyword. Write the keyword right before {sign}, without a space.")
    if not re.fullmatch(r"[A-Za-z0-9_]+", keyword):
        raise bad_search(call, f"{term.shown}: this is no keyword. Put the term in quotes to look for the text.")
    value, quoted = _unquoted(call, term, text)
    if not value:
        raise bad_search(call, f"{term.shown} has no value. Write the value right behind {sign}, without a space.")
    if "*" in value[:-1] or value == "*":
        raise bad_search(call, f"{term.shown}: * is served only at the end of a value, behind a letter or a digit.")
    return Term(term.sent, term.minus, keyword.lower(), sign, value.removesuffix("*"), quoted, value.endswith("*"))


def _unquoted(call, term: Term, text: str) -> tuple[str, bool]:
    """(the text without its quotes, whether it had any). Quotes stand around the whole of it or not at all."""
    if '"' not in text:
        return text, False
    if not re.fullmatch(r'"[^"]*"', text):
        raise bad_search(call, f"{term.shown}: quotes stand around a whole phrase or a whole value.")
    return text[1:-1].strip(), True


# ------------------------------------------------------------------ texts
def words(text) -> list[str]:
    """A text cut into its runs of letters and digits, in small letters."""
    return re.findall(r"[^\W_]+", str(text or "").casefold())


def follow(text, looked: list[str], beginning: bool) -> bool:
    """Whether the words stand in a text one after the other. beginning: the last one may begin a longer word."""
    held, many = words(text), len(looked)
    *first, final = looked
    for start in range(len(held) - many + 1):
        *before, end = held[start:start + many]
        if before == first and (end.startswith(final) if beginning else end == final):
            return True
    return False


# ------------------------------------------------------------------ dates
def date_test(call, term: Term):
    """What a date asks of a time, given in Unix seconds: a day, a moment with its zone, or a span back from now."""
    try:
        test = _day(term) or _moment(term) or _span(call, term)
    except (ValueError, OverflowError):  # no such day in the calendar, or one before the year 1
        raise bad_search(call, f"{term.shown}: there is no such date.") from None
    if test is None:
        raise bad_search(call, f"{term.shown} holds no date the search reads. Send a day (2026-11-28), a time with its zone "
                               "(2026-11-28T10:00:00Z; in an address the + of a zone is %2B), or behind < or > a span back "
                               "from now (4hours, 30days).")
    return test


def _seconds(*parts: int) -> int:
    return int((datetime(*parts, tzinfo=timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds())


def _against(sign: str, low, high):
    """The test of a sign for a stretch of time from low up to high, which is outside it."""
    return {":": lambda at: low <= at < high, "<": lambda at: at < low, "<=": lambda at: at < high,
            ">": lambda at: at >= high, ">=": lambda at: at >= low}[sign]


def a_day(term: Term) -> bool:
    """Whether a value is a whole day, such as 2026-11-28."""
    return not term.open and re.fullmatch(_DAY, term.value) is not None


def _day(term: Term):
    found = None if term.open else re.fullmatch(_DAY, term.value)
    if not found:
        return None
    low = _seconds(*map(int, found.groups()))
    return _against(term.sign, low, low + 86400)


def _moment(term: Term):
    """With : it is the minute that holds the moment. With the other signs it is the moment itself."""
    found = None if term.open else _TIME.fullmatch(term.value)
    if not found:
        return None
    *date, second, part, zone = found.groups()
    at = _seconds(*map(int, date), int(second or 0)) + float(f"0{part or '.0'}")
    if zone not in "Zz":
        hours, minutes = int(zone[1:3]), int(zone[4:6])
        if hours > 23 or minutes > 59:
            raise ValueError(zone)
        at -= (hours * 3600 + minutes * 60) * (-1 if zone[0] == "-" else 1)
    if term.sign == ":":
        return _against(":", at // 60 * 60, at // 60 * 60 + 60)
    return {"<": lambda held: held < at, "<=": lambda held: held <= at, ">": lambda held: held > at,
            ">=": lambda held: held >= at}[term.sign]


def _span(call, term: Term):
    found = None if term.open else _SPAN.fullmatch(term.value)
    if not found:
        return None
    if term.sign not in ("<", ">"):
        raise bad_search(call, f"{term.shown}: a span takes < and > only. created>4hours is less than 4 hours ago.")
    many, unit, moment = int(found[1]), found[2].lower(), now(call)
    if unit in _SECONDS:
        at = unix(moment) - many * _SECONDS[unit]
    else:
        held = datetime.fromisoformat(moment)
        months = held.year * 12 + held.month - 1 - many * (12 if unit == "year" else 1)
        year, month = months // 12, months % 12 + 1
        day = min(held.day, monthrange(year, month)[1]) if year > 0 else 0  # day 0 is refused as no date
        at = _seconds(year, month, day, held.hour, held.minute, held.second)
    return (lambda held: held < at) if term.sign == "<" else (lambda held: held > at)
