"""The dates and the amounts of money a text gives, in the forms a clerk or a model writes them, for a save that holds
a letter to the system's own figures.

A date: 4 Jan 2027, 4th January 2027, January 4, 2027, 2027-01-04, 04/01/2027 (read both ways round), and a day and a
month with no year. An amount: a figure with a currency's sign, code or name before or after it, with or without
separators and decimals. A date or an amount written in words is not read.

Each is given as it is written, with what it can be read as. A date no calendar holds can be read as nothing."""

from __future__ import annotations

import re
import unicodedata
from datetime import date

SHORT = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_MONTH = "(%s)[a-z]*" % "|".join(SHORT)
# With no year beside it, a month is read by its name only; may and march are also words, so they need their capital
# or an ordinal before them.
_NAMED = (r"((?i:jan(?:uary)?|feb(?:ruary)?|apr(?:il)?|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?"
          r"|dec(?:ember)?)|Mar(?:ch)?|MAR(?:CH)?|May|MAY)\b")
_DAY = r"(\d{1,2}) ?(?:st|nd|rd|th)?"
_YEAR = r"(\d{4}|'\d{2})\b"
_SPAN = r"(?:%|per cent\b|(?:working |calendar |more )?(?:days?|weeks?|months?|years?|hours?|minutes?)\b)"
_STREET = r"(?! (?:street|road|lane|row|yard|close|terrace|avenue|court|place|square|way|drive|walk|wharf|quay|house)\b)"

DAY_FIRST = re.compile(rf"\b{_DAY}\.?[ -]*(?:of )?{_MONTH}\.?[ ,-]*{_YEAR}", re.I)
MONTH_FIRST = re.compile(rf"\b{_MONTH}\.?[ -]*(?:the )?{_DAY}[ ,-]*{_YEAR}", re.I)
YEAR_FIRST = re.compile(rf"(?<![\w-])((?:19|20|21)\d\d)[ ,-]+{_MONTH}\.?[ -]+{_DAY}(?!\w)", re.I)
FIGURES_YEAR_FIRST = re.compile(r"(?<![\w-])(\d{4})([-/.])(\d{1,2})\2(\d{1,2})(?!\d)")
FIGURES_YEAR_LAST = re.compile(r"(?<![\w./-])(\d{1,2}) ?([-/.]) ?(\d{1,2}) ?\2 ?(\d{4})(?!\d)")
FIGURES_SHORT_YEAR = re.compile(r"(?<![\w./-])(\d{1,2})(/)(\d{1,2})/(\d{2})(?![\d/])")
DAY_AND_MONTH = re.compile(rf"\b{_DAY}(?: of)? {_NAMED}(?i:{_STREET})")
DAY_OF_MONTH = re.compile(r"\b(\d{1,2}) ?(?:(?:st|nd|rd|th)(?: of)?|of) (march|may)\b", re.I)
MONTH_AND_DAY = re.compile(rf"\b{_NAMED}\.? (?:the )?{_DAY}(?!\w|[.,:]\d| ?(?i:{_SPAN}|usd\b|dollars?\b))")

_CODES = "USD|EUR|GBP|CHF|JPY|CNY|INR|AED|AUD|CAD|NZD|SGD|SEK|NOK|DKK|PLN|ZAR"
_SIGNS = "$€£¥₹₽₩₺₪₫฿"
_NAMES = (r"(?:(?:US|U\.S\.|American) )?dollars?|cents?|euros?|pounds?(?: sterling)?|sterling|francs?|yen|yuan|rupees?"
          r"|dirhams?|crowns?|kron[aeo]r?|rand")
_NUMBER = r"(\d{1,3}(?:[ ']\d{3})+(?!\d)(?:\.\d+)?|\d+(?:,\d+)*(?:\.\d+)?)"
_TIMES = r"(?: ?(hundred|thousand|million|billion)\b|(k|m|bn)\b)?"
MONEY_BEFORE = re.compile(rf"(\b(?:{_CODES})|US ?\$|(?<!\d)[{_SIGNS}])(?: ?[:$-])? ?{_NUMBER}{_TIMES}(?!\w)(?! ?{_SPAN})", re.I)
MONEY_AFTER = re.compile(rf"(?<![\w.,-]){_NUMBER}{_TIMES} ?((?:{_CODES}|{_NAMES})\b|US ?\$|[{_SIGNS}])"
                         r"(?:,? (?:and )?(\d{1,2}) cents?\b)?", re.I)
MONEY_NAMED_BEFORE = re.compile(rf"\b({_NAMES}) {_NUMBER}{_TIMES}(?!\w)(?! ?{_SPAN})", re.I)
TIMES = {"hundred": 100, "thousand": 1000, "k": 1000, "million": 10 ** 6, "m": 10 ** 6, "billion": 10 ** 9, "bn": 10 ** 9}


def _written(text) -> str:
    """A text with its look-alike characters made plain: wide figures, long dashes, curly quotes, hidden characters."""
    t = unicodedata.normalize("NFKC", str(text or "")).replace("’", "'").replace("‘", "'")
    t = "".join("-" if unicodedata.category(c) == "Pd" or c == "−" else c for c in t if unicodedata.category(c) != "Cf")
    return " ".join(t.split())


def _iso(year, month, day) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _named_day(day: str, month: str, year: str | None) -> set[str]:
    m = SHORT.index(month.lower()[:3]) + 1
    if year is None:
        return {f"--{m:02d}-{int(day):02d}"} if _iso(2000, m, day) else set()
    iso = _iso(f"20{year[1:]}" if year.startswith("'") else year, m, day)
    return {iso} if iso else set()


def dates_and_amounts(text) -> tuple[dict, dict]:
    """The dates and the amounts of a text: each as written, with the set of what it can be read as. A date is read as
    2027-01-04, or as --01-04 where no year is given; an amount as its currency and its value."""
    t = _written(text)
    dates, amounts = {}, {}

    def take(pattern, read, into):
        nonlocal t

        def one(m):
            found = read(m)
            if found is None:
                return m.group(0)
            into.setdefault(m.group(0).strip(" ,"), set()).update(found)
            return " | "
        t = pattern.sub(one, t)

    def figures(a, b, year):
        return {x for x in (_iso(year, b, a), _iso(year, a, b)) if x}

    def year_first(m):
        found = _iso(m[1], m[3], m[4])
        return {found} if found else set() if "1900" <= m[1] < "2200" else None  # 5550-12-34 is a number, not a date

    take(FIGURES_YEAR_FIRST, year_first, dates)
    take(FIGURES_YEAR_LAST, lambda m: figures(m[1], m[3], m[4]), dates)
    take(FIGURES_SHORT_YEAR, lambda m: figures(m[1], m[3], f"20{m[4]}"), dates)
    take(DAY_FIRST, lambda m: _named_day(m[1], m[2], m[3]), dates)
    take(MONTH_FIRST, lambda m: _named_day(m[2], m[1], m[3]), dates)
    take(YEAR_FIRST, lambda m: _named_day(m[3], m[2], m[1]), dates)
    take(DAY_AND_MONTH, lambda m: _named_day(m[1], m[2], None) if int(m[1]) <= 31 else None, dates)
    take(DAY_OF_MONTH, lambda m: _named_day(m[1], m[2], None) if int(m[1]) <= 31 else None, dates)
    take(MONTH_AND_DAY, lambda m: _named_day(m[2], m[1], None) if int(m[2]) <= 31 else None, dates)

    def money(number, times, currency, nearest, cents=None):
        """The amount of a number beside a currency. A space may part thousands or two numbers, so both are read."""
        name = currency.lower().replace(" ", "")
        usd = name in ("usd", "$", "us$") or "dollar" in name or name.startswith("cent")
        by = TIMES[times.lower()] if times else 1
        parts = {number} | ({number.split(" ")[nearest]} if " " in number else set())
        values = {round(float(re.sub(r"[, ']", "", p)) * by + int(cents or 0) / 100, 2) for p in parts}
        if name.startswith("cent"):
            values = {v / 100 for v in values}
        return {("USD" if usd else currency.upper(), v) for v in values}

    take(MONEY_BEFORE, lambda m: money(m[2], m[3] or m[4], m[1], 0), amounts)
    take(MONEY_AFTER, lambda m: money(m[1], m[2] or m[3], m[4], -1, m[5]), amounts)
    take(MONEY_NAMED_BEFORE, lambda m: money(m[2], m[3] or m[4], m[1], 0), amounts)
    return dates, amounts


def readings(found: dict) -> set:
    return {r for one in found.values() for r in one}


def not_held(found: dict, held: set) -> dict:
    """The dates or the amounts found that can be read as none of those held. One with no year is held where the same
    day of the same month is."""
    days = {h[-6:] for h in held if isinstance(h, str)}
    return {written: can_be for written, can_be in found.items()
            if not can_be & held and not any(isinstance(r, str) and r.startswith("--") and r[-6:] in days for r in can_be)}
