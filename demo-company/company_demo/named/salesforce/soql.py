"""SOQL: reading the text of a query and running it on the org.

Three steps, one after the other. tokenize() cuts the text into tokens. Parser reads the tokens by recursive
descent into a small tree and knows nothing of the org. Engine checks the tree against the org's schema and runs
it on the org's rows. What is not understood is refused with the product's error code, never guessed.

How the product is read here:
- Text is compared without regard to case. An empty text is no value, as in the product, so it is null.
- An empty field does not equal 'x', so != 'x' and NOT IN ('x') hold for it. <, <=, >, >=, LIKE, INCLUDES and
  EXCLUDES do not. NOT turns a condition round: (NOT Name = 'x') is the same as Name != 'x', and != null finds the
  filled fields only.
- A boolean is never null in a condition: an empty one, or one of a parent that is not there, counts as false.
- A reference to several kinds of object (What) gives the few fields of the product's Name object and no others.
- Days begin and end at midnight UTC. A week starts on Sunday. A fiscal quarter or year is the calendar one.
- A picklist is sorted by the order of its values in the schema, and nulls come first in either direction.

A condition is worked out on all rows at once: the values of a field are read once and grouped, each comparison
looks at each different value once, and AND, OR and NOT join sets of positions. What a query costs is counted, and one
that costs too much is refused. Nothing is kept between two queries, and the org's rows are never changed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from difflib import get_close_matches
from typing import Any, Callable

from . import ids
from .schema import NUMBER_TYPES, Field, OrgLike, SObject

VERSION = "v67.0"
MAX_LENGTH = 100_000     # characters in one query
MAX_DEPTH = 50           # brackets inside brackets
MAX_LEVELS = 5           # relationships in one parent path
MAX_OFFSET = 2000
MAX_DIGITS = 30          # characters in one number
MAX_ALL_FIELDS = 200     # the largest LIMIT with FIELDS(ALL) and FIELDS(CUSTOM)
MAX_JOINS = 2            # subqueries after IN or NOT IN in one WHERE
MAX_NESTED = 5           # levels of parent to child, the main query included
MAX_CHILDREN = 20        # child subqueries in one query
MAX_PARENTS = 55         # parent relationships in one query
MAX_ORDER = 32           # fields in one ORDER BY
MAX_WORK = 3_000_000     # what one query may cost, in values looked at
FIRST_DAY, LAST_DAY = date(1700, 1, 1), date(4000, 12, 31)
LIKENESS = 0.7           # how like a word a name must be to be offered in its place, from 0 to 1
NOT_IN_JOINS = ("Task", "Event", "Note")  # objects a subquery after IN or NOT IN cannot read

MALFORMED, NO_FIELD, NO_TYPE = "MALFORMED_QUERY", "INVALID_FIELD", "INVALID_TYPE"
BAD_ID, OUT_OF_RANGE = "INVALID_QUERY_FILTER_OPERATOR", "NUMBER_OUTSIDE_VALID_RANGE"
TOO_MUCH = "QUERY_TOO_COMPLICATED"

AGGREGATES = ("COUNT", "COUNT_DISTINCT", "SUM", "AVG", "MIN", "MAX")
DATE_FUNCTIONS = ("CALENDAR_YEAR", "CALENDAR_QUARTER", "CALENDAR_MONTH", "DAY_IN_MONTH", "DAY_ONLY")
CLAUSES = ("SELECT", "FROM", "WHERE", "GROUP", "HAVING", "ORDER", "LIMIT", "OFFSET")
RESERVED = CLAUSES + ("AND", "OR", "NOT", "IN", "LIKE", "INCLUDES", "EXCLUDES", "NULL", "NULLS", "WITH", "USING", "FOR")
JOINS = ("JOIN", "INNER", "LEFT", "RIGHT", "OUTER", "CROSS")

# Parts of SOQL the product has and this door does not play: the word that starts one -> how a message names it.
CLAUSES_NOT_PLAYED = {"WITH": "WITH", "USING": "USING SCOPE", "FOR": "FOR", "UPDATE": "UPDATE", "ALL": "ALL ROWS"}
FUNCTIONS_NOT_PLAYED = {
    "ROLLUP": "GROUP BY ROLLUP", "CUBE": "GROUP BY CUBE", "GROUPING": "GROUPING", "TOLABEL": "toLabel",
    "FORMAT": "FORMAT", "CONVERTCURRENCY": "convertCurrency", "CONVERTTIMEZONE": "convertTimezone",
    "DISTANCE": "DISTANCE", "GEOLOCATION": "GEOLOCATION", "DAY_IN_WEEK": "DAY_IN_WEEK", "DAY_IN_YEAR": "DAY_IN_YEAR",
    "WEEK_IN_MONTH": "WEEK_IN_MONTH", "WEEK_IN_YEAR": "WEEK_IN_YEAR", "HOUR_IN_DAY": "HOUR_IN_DAY",
    "FISCAL_YEAR": "FISCAL_YEAR", "FISCAL_QUARTER": "FISCAL_QUARTER", "FISCAL_MONTH": "FISCAL_MONTH"}


def shown(message: str) -> str:
    """A message that can be read and sent: marks that do not print are given by number, and long parts are cut."""
    message = "".join(ch if ch.isprintable() else f"U+{ord(ch):04X}" for ch in message)
    message = re.sub(r"\S{81,}", lambda found: found.group()[:60] + "...", message)
    return message if len(message) <= 1000 else f"{message[:600]} ... {message[-300:]}"


class QueryError(Exception):
    """A query or a search that is refused: the product's error code and one or two plain sentences of ours."""

    def __init__(self, code: str, message: str):
        message = shown(message)
        super().__init__(message)
        self.code, self.message = code, message


def place(text: str, pos: int) -> str:
    """Where a part of the text stands, for a message."""
    line = text.count("\n", 0, pos) + 1
    return f"line {line}, character {pos - (text.rfind(chr(10), 0, pos) + 1) + 1}"


def nearest(word: str, names, whose: str = "") -> str:
    """For a message: at most three names that are close to a word in spelling, or that none is and where the names are
    listed. whose is the object the names belong to; empty when the names are objects."""
    low = word[:80].lower()
    by_low = {name.lower(): name for name in names}
    found = get_close_matches(low, list(by_low), n=3, cutoff=LIKENESS)
    if len(low) > 3:  # a whole word inside a longer name is close as well: City in BillingCity
        found += [name for name in by_low if low in name and name not in found]
    if found:
        return "Closest in spelling: " + ", ".join(by_low[name] for name in found[:3])
    listed = f"with the object-name {whose}" if whose else "without an argument"
    return f"No name there is close to it in spelling. getObjectSchema {listed} lists them"


# ---------------------------------------------------------------- patterns with wildcards

MANY, ONE = "many", "one"  # in a pattern: any run of characters, exactly one character


def pattern_test(pattern) -> Callable[[str], bool]:
    """A pattern (single characters, MANY and ONE) as a test of a whole text that is already casefolded.

    The pattern is cut at each MANY. The first piece must stand at the start and the last one at the end; the others
    are looked for one after the other. So the time grows with the text and never with the ways to fit it. A text
    shorter than the characters asked for is turned away before the pieces are made ready.
    """
    pieces: list[list] = [[]]
    for part in pattern:
        if part != MANY:
            pieces[-1].append(part)
        elif len(pieces) == 1 or pieces[-1]:  # several MANY in a row are one
            pieces.append([])
    if ONE not in pattern:
        plain = ["".join(piece) for piece in pieces]
        if len(plain) == 1:
            return lambda text: text == plain[0]
        if len(plain) == 2:
            start, end = plain
            return lambda text: len(text) >= len(start) + len(end) and text.startswith(start) and text.endswith(end)
        if len(plain) == 3 and not plain[0] and not plain[2]:
            return lambda text: plain[1] in text
    shortest, tail, ready = sum(map(len, pieces)), len(pieces[-1]), []

    def fits(text: str) -> bool:
        if len(text) < shortest:
            return False
        if not ready:
            ready.extend(re.compile("".join("." if part == ONE else re.escape(part) for part in piece), re.DOTALL)
                         for piece in pieces)
        if len(ready) == 1:
            return ready[0].fullmatch(text) is not None
        found, end = ready[0].match(text), len(text) - tail
        for piece in ready[1:-1]:
            if found is None:
                return False
            found = piece.search(text, found.end(), end)
        return found is not None and found.end() <= end and ready[-1].fullmatch(text, end) is not None

    return fits


# ---------------------------------------------------------------- tokens

@dataclass(frozen=True)
class Token:
    kind: str            # name, string, number, date, datetime, op, end
    text: str            # as written
    pos: int
    value: Any = None
    pattern: tuple = ()  # for a string: the same text as a LIKE pattern
    only_like: bool = False  # the string holds \% or \_, which only LIKE understands

    @property
    def upper(self) -> str:
        return self.text.upper() if self.kind == "name" else ""


# Each of these reads one token, never more.
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TIME = re.compile(r"T([0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.[0-9]{1,3})?(Z|[+-][0-9]{2}:?[0-9]{2})?", re.IGNORECASE)
_NUMBER = re.compile(r"[+-]?[0-9]+(\.[0-9]+)?")
_OPS = ("!=", "<>", "<=", ">=", "=", "<", ">", "(", ")", ",", ".", ":")
_ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", '"': '"', "'": "'", "\\": "\\"}


def _read_string(text: str, start: int) -> tuple[Token, int]:
    value, pattern, only_like = [], [], False
    i = start + 1
    while i < len(text) and text[i] != "'":
        ch = text[i]
        if ch != "\\":
            value.append(ch)
            pattern.extend([MANY] if ch == "%" else [ONE] if ch == "_" else ch.casefold())
            i += 1
            continue
        mark = text[i + 1:i + 2]
        if mark in ("%", "_"):
            real, only_like = mark, True
        elif mark in ("u", "U"):
            digits = text[i + 2:i + 6]
            if not re.fullmatch(r"[0-9A-Fa-f]{4}", digits):
                raise QueryError(MALFORMED, f"\\{mark} needs four hexadecimal digits after it ({place(text, i)}).")
            real = chr(int(digits, 16))
            i += 4
        elif mark and mark.lower() in _ESCAPES:
            real = _ESCAPES[mark.lower()]
        else:
            raise QueryError(MALFORMED, f"\\{mark} is not an escape SOQL knows ({place(text, i)}).")
        value.append(real)
        pattern.extend(real.casefold())
        i += 2
    if i >= len(text):
        raise QueryError(MALFORMED, f"The text that starts at {place(text, start)} has no closing single quote.")
    return Token("string", text[start:i + 1], start, "".join(value), tuple(pattern), only_like), i + 1


def _in_calendar(text: str, start: int, written: str, day: date) -> date:
    if not FIRST_DAY <= day <= LAST_DAY:
        raise QueryError(MALFORMED, f"{written} is outside the calendar, which runs from {FIRST_DAY} to {LAST_DAY} "
                                    f"({place(text, start)}).")
    return day


def _read_date(text: str, start: int, day: str) -> tuple[Token, int]:
    end = start + len(day)
    found = _TIME.match(text, end)
    try:
        if found is None:
            return Token("date", day, start, _in_calendar(text, start, day, date.fromisoformat(day))), end
        end = found.end()
        written = text[start:end]
        if not found.group(2):
            raise QueryError(MALFORMED, f"The datetime {written} has no time zone ({place(text, start)}). "
                                        "End it with Z or with an offset like +02:00.")
        zone = "+0000" if found.group(2) in ("Z", "z") else found.group(2).replace(":", "")
        fraction = re.search(r"\.([0-9]+)", written)
        micro = (fraction.group(1) if fraction else "0").ljust(6, "0")
        value = datetime.strptime(f"{day}T{found.group(1)}.{micro}{zone}", "%Y-%m-%dT%H:%M:%S.%f%z")
        value = value.astimezone(timezone.utc)
        _in_calendar(text, start, written, value.date())
        return Token("datetime", written, start, value), end
    except (ValueError, OverflowError):
        raise QueryError(MALFORMED, f"{text[start:end]} is not a day or a time that exists "
                                    f"({place(text, start)}).") from None


def tokenize(text: str, start: int = 0) -> list[Token]:
    """The tokens of the text from a position on, with an end token last."""
    out: list[Token] = []
    i = start
    while i < len(text):
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "(),.":
            out.append(Token("op", ch, i))
            i += 1
            continue
        name, day, number = _NAME.match(text, i), _DATE.match(text, i), _NUMBER.match(text, i)
        if ch == "'":
            token, i = _read_string(text, i)
        elif name:
            token, i = Token("name", name.group(), i), name.end()
        elif day or number:
            if day:
                token, i = _read_date(text, i, day.group())
            else:
                written = number.group()
                if len(written) > MAX_DIGITS:
                    raise QueryError(MALFORMED, f"The number at {place(text, i)} is longer than {MAX_DIGITS} digits.")
                value = float(written) if number.group(1) else int(written)
                token, i = Token("number", written, i, value), number.end()
            if i < len(text) and (text[i].isalnum() or text[i] in "_-"):
                raise QueryError(MALFORMED, f"{token.text}{text[i]} is neither a number nor a date "
                                            f"({place(text, token.pos)}).")
        else:
            op = next((op for op in _OPS if text.startswith(op, i)), None)
            if op is None:
                hint = {'"': " Text is written in single quotes.", "*": " Name the fields, or write COUNT() or "
                        "FIELDS(ALL)."}.get(ch, "")
                raise QueryError(MALFORMED, f"The character {ch} is not understood ({place(text, i)}).{hint}")
            token, i = Token("op", op, i), i + len(op)
        out.append(token)
    out.append(Token("end", "", len(text)))
    return out


# ---------------------------------------------------------------- the tree

@dataclass(frozen=True)
class Path:
    """A field as written, with the relationships before it: Account.Owner.Name."""

    parts: tuple
    pos: int

    @property
    def text(self) -> str:
        return ".".join(self.parts)


@dataclass(frozen=True)
class Call:
    """An aggregate or a date function over one field. COUNT() has no field."""

    name: str
    path: Path | None
    pos: int

    @property
    def text(self) -> str:
        return f"{self.name}({self.path.text if self.path else ''})"


@dataclass(frozen=True)
class AllFields:
    which: str  # ALL, STANDARD, CUSTOM
    pos: int


@dataclass(frozen=True)
class Item:
    """One entry of the SELECT list."""

    expr: Any  # Path, Call, AllFields or Query
    alias: str
    pos: int


@dataclass(frozen=True)
class Literal:
    kind: str  # string, number, boolean, null, date, datetime, range
    value: Any  # for a range: (unit, first, count), as date_range() takes it
    text: str
    pos: int
    pattern: tuple = ()
    only_like: bool = False


@dataclass(frozen=True)
class Compare:
    expr: Any  # Path or Call
    op: str    # = != < <= > >= LIKE
    literal: Literal


@dataclass(frozen=True)
class Among:
    expr: Any
    op: str             # IN, NOT IN, INCLUDES, EXCLUDES
    literals: tuple
    query: Any = None   # the subquery, in place of a list


@dataclass(frozen=True)
class Logic:
    op: str  # AND, OR, NOT
    parts: tuple


@dataclass(frozen=True)
class OrderKey:
    expr: Any
    descending: bool
    nulls_last: bool


@dataclass(frozen=True)
class Query:
    items: tuple
    source: Path
    alias: str
    where: Any
    group: tuple
    having: Any
    order: tuple
    limit: int | None
    offset: int
    pos: int


# ---------------------------------------------------------------- date literals

def _date_literals() -> tuple[dict, dict]:
    """The date literals. Fixed ones: word -> (unit, first, count): a run of `count` whole units that starts `first`
    units from the present one. Counted ones (LAST_N_DAYS:n): word -> the function that gives the same from n.

    The past n days take in today; the next n days start tomorrow. For the longer units the present one is left
    out on both sides. The FISCAL words mean the calendar units.
    """
    fixed = {"TODAY": ("DAY", 0, 1), "YESTERDAY": ("DAY", -1, 1), "TOMORROW": ("DAY", 1, 1),
             "LAST_90_DAYS": ("DAY", -90, 91), "NEXT_90_DAYS": ("DAY", 1, 90)}
    counted: dict[str, Callable] = {}
    for word, unit in (("DAY", "DAY"), ("WEEK", "WEEK"), ("MONTH", "MONTH"), ("QUARTER", "QUARTER"), ("YEAR", "YEAR"),
                       ("FISCAL_QUARTER", "QUARTER"), ("FISCAL_YEAR", "YEAR")):
        today_too = 1 if unit == "DAY" else 0
        if unit != "DAY":
            fixed.update({f"THIS_{word}": (unit, 0, 1), f"LAST_{word}": (unit, -1, 1), f"NEXT_{word}": (unit, 1, 1)})
        counted[f"LAST_N_{word}S"] = lambda n, unit=unit, more=today_too: (unit, -n, n + more)
        counted[f"NEXT_N_{word}S"] = lambda n, unit=unit: (unit, 1, n)
        counted[f"N_{word}S_AGO"] = lambda n, unit=unit: (unit, -n, 1)
    return fixed, counted


FIXED_DATES, COUNTED_DATES = _date_literals()


def _unit_start(day: date, unit: str, shift: int) -> date:
    """The first day of the unit that holds the day, moved by a number of units."""
    if unit == "DAY":
        return day + timedelta(days=shift)
    if unit == "WEEK":  # a week starts on Sunday
        return day - timedelta(days=(day.weekday() + 1) % 7) + timedelta(weeks=shift)
    size = {"MONTH": 1, "QUARTER": 3, "YEAR": 12}[unit]
    months = day.year * 12 + day.month - 1
    months = months - months % size + shift * size
    return date(months // 12, months % 12 + 1, 1)


def date_range(today: date, unit: str, first: int, count: int) -> tuple[date, date]:
    """The first day of a date literal and the first day after it."""
    return _unit_start(today, unit, first), _unit_start(today, unit, first + count)


# ---------------------------------------------------------------- the parser

class Parser:
    """Reads tokens into the tree. sosl.py uses it for what stands inside the brackets of RETURNING."""

    def __init__(self, text: str, start: int = 0):
        self.text = text
        self.tokens = tokenize(text, start)
        self.at = 0
        self.depth = 0
        self.level = 1     # levels of parent to child, where the reading stands
        self.children = 0  # child subqueries so far

    # ----- small steps

    @property
    def token(self) -> Token:
        return self.tokens[self.at]

    def ahead(self, steps: int = 1) -> Token:
        return self.tokens[min(self.at + steps, len(self.tokens) - 1)]

    def take(self) -> Token:
        token = self.token
        if token.kind != "end":
            self.at += 1
        return token

    def is_op(self, text: str) -> bool:
        return self.token.kind == "op" and self.token.text == text

    def is_word(self, *words: str) -> bool:
        return self.token.upper in words

    def refuse(self, why: str, token: Token | None = None):
        raise QueryError(MALFORMED, f"{why} ({place(self.text, (token or self.token).pos)}).")

    def not_played(self, part: str, token: Token | None = None):
        self.refuse(f"{part} is a part of SOQL that is not played here", token)

    def unexpected(self, wanted: str):
        found = f"{self.token.text} stands" if self.token.kind != "end" else "The text ends"
        self.refuse(f"{found} where {wanted} is expected")

    def need_op(self, text: str, why: str = "") -> Token:
        if not self.is_op(text):
            self.unexpected(why or text)
        return self.take()

    def need_word(self, word: str) -> Token:
        if not self.is_word(word):
            self.unexpected(word)
        return self.take()

    def whole_number(self, word: str) -> int:
        token = self.token
        if token.kind != "number" or not token.text.isdigit():
            self.unexpected(f"a whole number for {word}")
        return self.take().value

    # ----- a whole query

    def whole_query(self) -> Query:
        if self.token.kind == "end":
            self.refuse("The query is empty")
        query = self.query("main")
        if self.token.kind != "end":
            self.left_over()
        return query

    def query(self, kind: str) -> Query:
        """kind is main, child (a subquery in SELECT) or join (a subquery after IN)."""
        first = self.need_word("SELECT")
        items = [self.item(kind)]
        while self.is_op(","):
            self.take()
            items.append(self.item(kind))
        self.need_word("FROM")
        source, alias = self.path("the name of an object"), self.object_alias()
        where = having = None
        group: tuple = ()
        order: tuple = ()
        limit, offset = None, 0
        if self.is_word("WHERE"):
            self.take()
            where = self.condition(("date",))
        if self.is_word("GROUP"):
            self.take()
            self.need_word("BY")
            group = self.comma_list(lambda: self.expression(("date",)))
        if self.is_word("HAVING"):
            word = self.take()
            if not group:
                self.refuse("HAVING needs a GROUP BY before it", word)
            having = self.condition(("date", "aggregate"))
        if self.is_word("ORDER"):
            order = self.order_by()
        if self.is_word("LIMIT"):
            self.take()
            limit = self.whole_number("LIMIT")
        if self.is_word("OFFSET"):
            word = self.take()
            if kind != "main":
                self.not_played("OFFSET in a subquery", word)
            offset = self.whole_number("OFFSET")
            if offset > MAX_OFFSET:
                raise QueryError(OUT_OF_RANGE, f"OFFSET {offset} is too large: it is at most {MAX_OFFSET}.")
        if kind != "main" and not self.is_op(")"):
            self.left_over()
        return Query(tuple(items), source, alias, where, group, having, order, limit, offset, first.pos)

    def left_over(self):
        """Refuse what stands after the last part that was understood."""
        token = self.token
        if token.upper in CLAUSES_NOT_PLAYED:
            part = CLAUSES_NOT_PLAYED[token.upper]
            if token.upper in ("FOR", "UPDATE") and self.ahead().kind == "name":
                part = f"{part} {self.ahead().upper}"
            self.not_played(part)
        if token.upper in CLAUSES:
            self.refuse(f"{token.upper} stands in the wrong place or twice. The order is SELECT, FROM, WHERE, "
                        "GROUP BY, HAVING, ORDER BY, LIMIT, OFFSET")
        if token.upper in ("AND", "OR"):
            self.refuse(f"{token.upper} has no WHERE or HAVING before it")
        if self.is_op(","):
            self.refuse("Only one object can be named after FROM. Reach a parent with a path like Account.Name")
        self.unexpected("the end of the query")

    def object_alias(self) -> str:
        token = self.token
        if token.kind != "name" or token.upper in RESERVED or token.upper in CLAUSES_NOT_PLAYED:
            return ""
        if token.upper == "AS":
            self.refuse("AS is not understood here. Write the alias straight after the object")
        if token.upper in JOINS:
            self.refuse(f"SOQL has no {token.upper}. Reach a parent with a path, and children with a subquery")
        return self.take().text

    def comma_list(self, read: Callable) -> tuple:
        out = [read()]
        while self.is_op(","):
            self.take()
            out.append(read())
        return tuple(out)

    # ----- the SELECT list

    def item(self, kind: str) -> Item:
        token = self.token
        if self.is_op("("):
            self.take()
            if kind == "join":
                self.refuse("The subquery after IN or NOT IN selects one field, not a further subquery", token)
            self.children += 1
            if self.children > MAX_CHILDREN:
                self.refuse(f"A query takes at most {MAX_CHILDREN} child subqueries", token)
            if self.level == MAX_NESTED:
                self.refuse(f"Child subqueries go at most {MAX_NESTED} levels deep, and the main query is the first. "
                            "Ask for the lower levels in a query of their own", token)
            self.level += 1
            query = self.query("child")
            self.level -= 1
            self.need_op(")")
            return Item(query, "", token.pos)
        if token.upper == "TYPEOF" and self.ahead().kind == "name":
            self.not_played("TYPEOF")
        if token.upper == "DISTINCT" and self.ahead().kind == "name":
            self.refuse("SOQL has no DISTINCT. Use GROUP BY or COUNT_DISTINCT")
        if token.upper == "FIELDS" and self.ahead().text == "(":
            self.take()
            self.take()
            if not self.is_word("ALL", "STANDARD", "CUSTOM"):
                self.unexpected("ALL, STANDARD or CUSTOM")
            which = self.take().upper
            self.need_op(")")
            return Item(AllFields(which, token.pos), "", token.pos)
        expr = self.expression(("date", "aggregate"), empty_count=True)
        alias = ""
        if self.token.kind == "name" and not self.is_word("FROM"):
            if self.is_word("AS"):
                self.refuse("SOQL has no AS. Write the alias straight after the expression")
            if self.token.upper in RESERVED:
                self.unexpected("a comma or FROM")
            alias = self.take().text
        return Item(expr, alias, token.pos)

    def path(self, wanted: str = "a field") -> Path:
        token = self.token
        # A relationship or an object may carry the name of a keyword: Order.Name, FROM Order.
        is_keyword = token.upper in RESERVED and self.ahead().text != "." and wanted == "a field"
        if token.kind != "name" or is_keyword:
            self.unexpected(wanted)
        parts = [self.take().text]
        while self.is_op("."):
            self.take()
            if self.token.kind != "name":
                self.unexpected("the next name of the path")
            parts.append(self.take().text)
        return Path(tuple(parts), token.pos)

    def expression(self, functions: tuple, empty_count: bool = False):
        """A field, or a function over one field. functions says which kinds may stand here."""
        token = self.token
        if token.kind != "name" or self.ahead().text != "(" or self.ahead().kind != "op":
            return self.path()
        name = token.upper
        if name in RESERVED:
            self.unexpected("a field")
        if name in FUNCTIONS_NOT_PLAYED:
            self.not_played(FUNCTIONS_NOT_PLAYED[name])
        if name in AGGREGATES and "aggregate" not in functions:
            self.refuse(f"{name} cannot stand here. Filter groups with HAVING")
        if name not in AGGREGATES and (name not in DATE_FUNCTIONS or "date" not in functions):
            self.refuse(f"{token.text} is not a function that is understood here")
        self.take()
        self.take()
        if self.is_op(")"):
            if name != "COUNT" or not empty_count:
                self.unexpected(f"the field of {name}")
            self.take()
            return Call(name, None, token.pos)
        inner = self.token
        if inner.kind == "name" and self.ahead().text == "(":
            if inner.upper in FUNCTIONS_NOT_PLAYED:
                self.not_played(FUNCTIONS_NOT_PLAYED[inner.upper])
            self.refuse(f"{name} takes a field, not another function")
        path = self.path()
        self.need_op(")")
        return Call(name, path, token.pos)

    # ----- conditions

    def condition(self, functions: tuple):
        """One condition, or several joined by AND or by OR. The two are not mixed without brackets."""
        self.depth += 1
        if self.depth > MAX_DEPTH:
            self.refuse(f"The brackets are nested more than {MAX_DEPTH} deep")
        if self.is_word("NOT"):
            self.take()
            out = Logic("NOT", (self.simple(functions),))
            if self.is_word("AND", "OR"):
                self.refuse(f"Put the NOT and its condition in brackets before {self.token.upper}")
        else:
            out = self.simple(functions)
            if self.is_word("AND", "OR"):
                op = self.token.upper
                parts = [out]
                while self.is_word("AND", "OR"):
                    if not self.is_word(op):
                        self.refuse(f"AND and OR are mixed without brackets at {self.token.upper}")
                    self.take()
                    parts.append(self.simple(functions))
                out = Logic(op, tuple(parts))
        self.depth -= 1
        return out

    def simple(self, functions: tuple):
        if self.is_word("NOT"):
            self.refuse("NOT after AND, OR or NOT needs brackets: (NOT ...)")
        if self.is_op("("):
            self.take()
            inside = self.condition(functions)
            self.need_op(")")
            return inside
        return self.comparison(self.expression(functions))

    def comparison(self, expr):
        token = self.token
        if token.kind == "op" and token.text in ("=", "!=", "<>", "<", "<=", ">", ">="):
            self.take()
            return Compare(expr, "!=" if token.text == "<>" else token.text, self.literal())
        if token.upper == "LIKE":
            self.take()
            return Compare(expr, "LIKE", self.literal())
        if token.upper == "NOT":
            self.take()
            if self.is_word("LIKE"):
                self.refuse(f"SOQL has no NOT LIKE. Write (NOT {expr.text} LIKE ...)")
            self.need_word("IN")
            return self.among(expr, "NOT IN")
        if token.upper in ("IN", "INCLUDES", "EXCLUDES"):
            self.take()
            return self.among(expr, token.upper)
        self.unexpected("a comparison (=, !=, <, <=, >, >=, LIKE, IN, NOT IN, INCLUDES, EXCLUDES)")

    def among(self, expr, op: str) -> Among:
        self.need_op("(", f"the opening bracket of {op}")
        if self.is_word("SELECT"):
            if op not in ("IN", "NOT IN"):
                self.refuse(f"{op} takes a list of values, not a subquery")
            out = Among(expr, op, (), self.query("join"))
        else:
            out = Among(expr, op, self.comma_list(self.literal))
        self.need_op(")", "a comma or the closing bracket")
        return out

    def literal(self) -> Literal:
        token = self.token
        if token.kind in ("string", "number", "date", "datetime"):
            self.take()
            return Literal(token.kind, token.value, token.text, token.pos, token.pattern, token.only_like)
        word = token.upper
        if word in ("TRUE", "FALSE", "NULL"):
            self.take()
            return Literal("null" if word == "NULL" else "boolean", {"TRUE": True, "FALSE": False}.get(word),
                           token.text, token.pos)
        if word in FIXED_DATES:
            self.take()
            return Literal("range", FIXED_DATES[word], token.text, token.pos)
        if word in COUNTED_DATES:
            self.take()
            colon, number = self.token, self.ahead()
            joined = colon.text == ":" and colon.pos == token.pos + len(word) and number.pos == colon.pos + 1
            if not joined or number.kind != "number" or not number.text.isdigit() or number.value < 1:
                self.refuse(f"{word} needs a whole number from 1 straight after it, like {word}:3", token)
            self.take()
            self.take()
            return Literal("range", COUNTED_DATES[word](number.value), f"{token.text}:{number.text}", token.pos)
        if self.is_op(":"):
            self.refuse("A bound variable works only inside the product's own code. Write the value itself")
        if token.kind == "name":
            self.refuse(f"{token.text} is not a value. Text is written in single quotes, and a field is compared "
                        "with a value, never with another field")
        self.unexpected("a value")

    # ----- ORDER BY

    def order_by(self) -> tuple:
        self.need_word("ORDER")
        self.need_word("BY")
        first = self.token
        keys = self.comma_list(self.order_key)
        if len(keys) > MAX_ORDER:
            self.refuse(f"ORDER BY takes at most {MAX_ORDER} fields", first)
        return keys

    def order_key(self) -> OrderKey:
        expr = self.expression(("date", "aggregate"))
        descending = self.is_word("DESC")
        if self.is_word("ASC", "DESC"):
            self.take()
        nulls_last = False
        if self.is_word("NULLS"):
            self.take()
            if not self.is_word("FIRST", "LAST"):
                self.unexpected("FIRST or LAST")
            nulls_last = self.take().upper == "LAST"
        return OrderKey(expr, descending, nulls_last)


# ---------------------------------------------------------------- values

KIND_WORDS = {"id": "an id in single quotes", "text": "text in single quotes", "number": "a number without quotes",
              "boolean": "true or false without quotes", "date": "a date without quotes, like 2026-01-31, or a date "
              "literal like TODAY", "datetime": "a datetime without quotes, like 2026-01-31T09:00:00Z, or a date "
              "literal like TODAY"}
LITERALS_OF = {"id": ("string",), "text": ("string",), "number": ("number",), "boolean": ("boolean",),
               "date": ("date", "range"), "datetime": ("datetime", "range")}


def kind_of(field: Field) -> str:
    """How a field's values are compared: id, text, number, boolean, date or datetime."""
    if field.type in ("id", "reference"):
        return "id"
    if field.type in NUMBER_TYPES:
        return "number"
    return field.type if field.type in ("boolean", "date", "datetime") else "text"


def comparable(kind: str, value):
    """A value of a row in the form it is compared in, or None when there is none. A boolean is never none."""
    if kind == "boolean":
        return value is True
    if value is None or value == "":
        return None
    if kind == "number":
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    if not isinstance(value, str):
        return None
    if kind == "id":
        return value[:15]
    if kind == "text":
        return value.casefold()
    try:
        if kind == "date":
            return date.fromisoformat(value)
        found = datetime.fromisoformat(value)
        return found.astimezone(timezone.utc) if found.tzinfo else found.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def sort_form(field: Field) -> Callable:
    """How a value of the field that is not null is written to sort it. A picklist goes by the order of its values."""
    order: dict[str, int] = {}
    for number, value in enumerate(field.picklist if field.type == "picklist" else ()):
        order.setdefault(value.casefold(), number)

    def form(value) -> tuple:
        if isinstance(value, (bool, int, float)):
            return 0, value, ""
        low = value.casefold()
        return (0, order[low], "") if low in order else (1, low, value)

    return form


_ORDERED = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
# The same for a run of days: v is the day, s the first day of the run and e the first day after it.
_RANGED = {"=": lambda v, s, e: s <= v < e, "<": lambda v, s, e: v < s, "<=": lambda v, s, e: v < e,
           ">": lambda v, s, e: v >= e, ">=": lambda v, s, e: v >= s}


# ---------------------------------------------------------------- the engine

@dataclass(frozen=True, eq=False)
class Scope:
    """What the names of one SELECT refer to. Two scopes are never the same."""

    sobject: SObject
    alias: str = ""


@dataclass(frozen=True)
class Value:
    """An expression that fits the schema: how to get it, and how it compares."""

    key: tuple      # the same for two expressions that mean the same
    field: Field
    get: Callable   # from a row, or from the rows of a group
    text: str
    cost: int = 1   # how many rows are looked at to get it

    @property
    def kind(self) -> str:
        return kind_of(self.field)


# What can be read through a reference that points at several kinds of object: the product's Name object. Type is the
# name of the object the record belongs to. The others are the record's own, and null where it has no such field.
NAME_FIELDS = {field.name.lower(): field for field in (
    Field("Id", "Record ID", "id"), Field("Name", "Name", "string"), Field("Type", "Type", "string"),
    Field("FirstName", "First Name", "string"), Field("LastName", "Last Name", "string"),
    Field("Title", "Title", "string"), Field("Email", "Email", "email"), Field("Phone", "Phone", "phone"))}
THROUGH_NAME = tuple(field.name for field in NAME_FIELDS.values())


class Table:
    """The rows of one SELECT, or its groups, found by the values they hold."""

    def __init__(self, engine: "Engine", entries: list):
        self.engine, self.entries = engine, entries
        self._places: dict[tuple, dict] = {}

    def places(self, value: Value) -> dict:
        """Each different value, in the form it is compared in -> the positions that hold it. None: the empty ones."""
        if value.key not in self._places:
            self.engine.spend(len(self.entries) * value.cost)
            held: dict[Any, set] = {}
            for at, entry in enumerate(self.entries):
                held.setdefault(comparable(value.kind, value.get(entry)), set()).add(at)
            self._places[value.key] = held
        return self._places[value.key]


class Engine:
    """Checks one tree against an org and runs it. One engine serves one query, so what it keeps lives as long."""

    def __init__(self, org: OrgLike, text: str = ""):
        self.org, self.text = org, text
        self.spent = 0
        self._rows: dict[str, list] = {}
        self._index: dict[str, dict] = {}
        self._objects: dict[str, SObject | None] = {}
        self._steps: dict[tuple, tuple] = {}
        self._parents: set[tuple] = set()

    def refuse(self, code: str, why: str, pos: int):
        raise QueryError(code, f"{why} ({place(self.text, pos)}).")

    def spend(self, values: int) -> None:
        """Count what the query costs. The limit keeps every answer quick, whatever the text asks for."""
        self.spent += values
        if self.spent > MAX_WORK:
            raise QueryError(TOO_MUCH, "This asks for too much work in one go. Use fewer conditions, fewer fields or "
                                       "fewer columns, or a list after IN in place of many conditions joined by OR.")

    # ----- the org, read once

    def find_object(self, name: str) -> SObject | None:
        if name not in self._objects:
            self._objects[name] = self.org.sobject(name)
        return self._objects[name]

    def sobject(self, name: str, pos: int = 0) -> SObject:
        found = self.find_object(name)
        if found is None:
            self.refuse(NO_TYPE, f"There is no object {name} in this org. "
                                 f"{nearest(name, self.org.names())}", pos)
        return found

    def rows(self, name: str) -> list:
        if name not in self._rows:
            self._rows[name] = self.org.rows(name)
        return self._rows[name]

    def step(self, name: str, relationship: str) -> tuple:
        """(the reference field, the objects it points to) of a parent relationship."""
        key = name, relationship
        if key not in self._steps:
            field = self.find_object(name).parent(relationship)
            self._steps[key] = field.name, field.reference_to
        return self._steps[key]

    def follow(self, name: str, row: dict, relationship: str):
        """(object name, row) a parent relationship leads to, or None. The id says which object it is."""
        field, targets = self.step(name, relationship)
        target_id = row.get(field)
        if not target_id:
            return None
        target = targets[0] if len(targets) == 1 else ids.object_of(target_id)
        if target is None or self.find_object(target) is None:
            return None
        if target not in self._index:
            self._index[target] = {r["Id"][:15]: r for r in self.rows(target)}
        found = self._index[target].get(target_id[:15])
        return None if found is None else (target, found)

    # ----- fields and paths

    def own_parts(self, scope: Scope, path: Path) -> tuple:
        """The path without the alias, or without the object's own name, in front of it."""
        parts = path.parts
        if len(parts) > 1:
            first = parts[0].lower()
            if scope.alias:
                if first == scope.alias.lower():
                    return parts[1:]
            elif first == scope.sobject.name.lower() and scope.sobject.parent(parts[0]) is None:
                return parts[1:]
        return parts

    def resolve(self, scope: Scope, path: Path) -> tuple[tuple, Field]:
        """(the relationships in the schema's spelling, the field) of a path, or a refusal."""
        parts = self.own_parts(scope, path)
        if len(parts) - 1 > MAX_LEVELS:
            self.refuse(MALFORMED, f"{path.text} goes through more than {MAX_LEVELS} relationships", path.pos)
        at, steps, several = scope.sobject, [], None
        for part in parts[:-1]:
            if several:
                self.only_name(several, part, path)
            field = at.parent(part)
            if field is None:
                known = [f.relationship_name for f in at.fields.values() if f.relationship_name]
                self.refuse(NO_FIELD, f"{part} in {path.text} is not a parent relationship of {at.name}. "
                                      f"{nearest(part, known, at.name)}", path.pos)
            steps.append(field.relationship_name)
            self._parents.add((scope, *steps))
            if len(self._parents) > MAX_PARENTS:
                self.refuse(MALFORMED, f"A query goes through at most {MAX_PARENTS} parent relationships", path.pos)
            if len(field.reference_to) > 1:
                several = field
            else:
                at = self.sobject(field.reference_to[0], path.pos)
        last = parts[-1]
        if several:
            return tuple(steps), NAME_FIELDS.get(last.lower()) or self.only_name(several, last, path)
        found = at.field(last)
        if found is None:
            hint = ""
            if at.parent(last):
                hint = f" {last} is a relationship: name a field after it, like {last}.Name."
            self.refuse(NO_FIELD, f"There is no field {last} on {at.name}.{hint} "
                                  f"{nearest(last, at.fields, at.name)}", path.pos)
        return tuple(steps), found

    def only_name(self, field: Field, part: str, path: Path):
        """Refuse what cannot be read through a reference to several kinds of object."""
        kinds = " or ".join(field.reference_to)
        self.refuse(NO_FIELD, f"{part} cannot be read through {field.relationship_name}, which points at a record of "
                              f"{kinds}. Through it there are only {', '.join(THROUGH_NAME)}. For another field, ask "
                              f"{kinds} itself, or filter with {field.name} IN (SELECT Id FROM "
                              f"{field.reference_to[0]} WHERE ...)", path.pos)

    def through_name(self, field: Field, name: str, row: dict):
        """A field of the Name object of one record: what is read through a reference to several kinds of object."""
        if field.name == "Type":
            return name
        found = row.get(self.find_object(name).name_field if field.name == "Name" else field.name)
        return None if found == "" else found

    def value(self, scope: Scope, path: Path) -> Value:
        steps, field = self.resolve(scope, path)
        name = scope.sobject.name
        through = field is NAME_FIELDS.get(field.name.lower())

        def get(row):
            at = (name, row)
            for step in steps:
                at = self.follow(at[0], at[1], step)
                if at is None:
                    return None
            if through:
                return self.through_name(field, *at)
            found = at[1].get(field.name)
            return None if found == "" else found

        return Value(steps + (field.name,), field, get, path.text, 1 + len(steps))

    def call(self, scope: Scope, call: Call) -> Value:
        """A date function over a row's field, or an aggregate over the rows of a group."""
        inner = self.value(scope, call.path)
        key = (call.name, inner.key)
        if call.name in DATE_FUNCTIONS:
            return Value(key, *self.date_function(call, inner), call.text, 1 + inner.cost)
        name, field = call.name, inner.field
        able = field.type in NUMBER_TYPES if name in ("SUM", "AVG") else field.type not in ("boolean", "textarea")
        if not able:
            self.refuse(MALFORMED, f"{name} does not work on {call.path.text}, a field of the type {field.type}",
                        call.pos)
        form = sort_form(field)

        def get(rows):
            self.spend(5 + len(rows) * inner.cost)
            values = [v for v in map(inner.get, rows) if v is not None]
            if name == "COUNT":
                return len(values)
            if name == "COUNT_DISTINCT":
                return len(set(values))
            if not values:
                return None
            if name in ("MIN", "MAX"):
                return (min if name == "MIN" else max)(values, key=form)
            whole = all(isinstance(v, int) for v in values)
            total = sum(values) if whole else sum(Decimal(str(v)) for v in values)
            if name == "AVG":
                return float(Decimal(total) / len(values))
            return total if whole else float(total)

        result = field if name in ("MIN", "MAX") else Field(name, name, "double" if name in ("SUM", "AVG") else "int")
        return Value(key, result, get, call.text)

    def date_function(self, call: Call, inner: Value) -> tuple[Field, Callable]:
        if inner.kind != "datetime" and (call.name == "DAY_ONLY" or inner.kind != "date"):
            wanted = "a datetime field" if call.name == "DAY_ONLY" else "a date or a datetime field"
            self.refuse(MALFORMED, f"{call.name} works on {wanted}, and {inner.text} is of the type "
                                   f"{inner.field.type}", call.pos)
        read = {"CALENDAR_YEAR": lambda d: d.year, "CALENDAR_QUARTER": lambda d: (d.month + 2) // 3,
                "CALENDAR_MONTH": lambda d: d.month, "DAY_IN_MONTH": lambda d: d.day,
                "DAY_ONLY": lambda d: d.date().isoformat()}[call.name]

        def get(row):
            found = comparable(inner.kind, inner.get(row))
            return None if found is None else read(found)

        return Field(call.name, call.name, "date" if call.name == "DAY_ONLY" else "int"), get

    def expression(self, scope: Scope, expr) -> Value:
        return self.value(scope, expr) if isinstance(expr, Path) else self.call(scope, expr)

    # ----- conditions

    def where(self, scope: Scope, condition, nested: bool = False) -> Callable:
        """The WHERE of a scope: a function that gives, of a list of rows, the ones it keeps. nested: the scope is a
        subquery, so its WHERE takes no subquery of its own."""
        if condition is None:
            return lambda rows: rows

        def read(expr) -> Value:
            found = self.expression(scope, expr)
            if not found.field.filterable:
                self.refuse(NO_FIELD, f"{expr.text} cannot be used in WHERE", expr.pos)
            return found

        joins: list = []
        test = self.test(scope, condition, read, joins, "a subquery" if nested else "")
        return lambda rows: self.kept(test, rows)

    def kept(self, test: Callable, entries: list) -> list:
        """The entries a condition holds for, in the order they had."""
        return [entries[at] for at in sorted(test(Table(self, entries), set(range(len(entries)))))]

    def test(self, scope: Scope, node, read: Callable, joins: list, inside: str) -> Callable:
        """A condition as a function of a table and some of its positions, which gives the ones it holds for.

        joins gathers the subqueries after IN and NOT IN. inside says why none may stand here: OR, NOT, HAVING or
        "a subquery"; empty where one may.
        """
        if isinstance(node, Logic):
            under = inside or (node.op if node.op in ("OR", "NOT") else "")
            parts = [self.test(scope, part, read, joins, under) for part in node.parts]

            def turned(table, among):
                return among - parts[0](table, among)

            def every(table, among):
                for part in parts:
                    if not among:
                        break
                    among = part(table, among)
                return among

            def some(table, among):
                found, left = set(), set(among)
                for part in parts:
                    if not left:
                        break
                    more = part(table, left)
                    found |= more
                    left -= more
                return found

            return {"NOT": turned, "AND": every, "OR": some}[node.op]
        value = read(node.expr)
        if isinstance(node, Compare):
            pick, turn = self.compare(value, node.op, node.literal), node.op == "!="
        elif node.query is not None:
            self.may_join(node, joins, inside)
            pick, turn = self.equal(self.join(scope, value, node)), node.op == "NOT IN"
        elif node.op in ("INCLUDES", "EXCLUDES"):
            pick, turn = self.includes(value, node), False
        else:
            pick, turn = self.equal(self.listed(value, node)), node.op == "NOT IN"

        def holds(table, among):
            places, found = table.places(value), set()
            for held in pick(places):
                found |= places[held] & among
            return among - found if turn else found

        return holds

    # Each of the next few gives a function that picks, of the different values of a field, the ones that fit. != and
    # NOT IN pick what = and IN pick, and test() takes the other rows: so the empty fields are among them.

    @staticmethod
    def equal(wanted: set) -> Callable:
        return lambda places: places.keys() & wanted

    def fitting(self, fits: Callable, cost: int = 1) -> Callable:
        """What a test holds for. An empty field never fits."""
        def pick(places):
            self.spend(len(places) * cost // 2)
            return [held for held in places if held is not None and fits(held)]
        return pick

    def check_literal(self, value: Value, op: str, literal: Literal) -> None:
        """Refuse a value that is not of the field's kind."""
        kind = value.kind
        if literal.kind == "null":
            return
        if literal.kind not in LITERALS_OF[kind]:
            self.refuse(NO_FIELD, f"{value.text} is of the type {value.field.type} and is compared with "
                                  f"{KIND_WORDS[kind]}, not with {literal.text}", literal.pos)
        if literal.only_like and op != "LIKE":
            self.refuse(MALFORMED, f"\\% and \\_ are understood only after LIKE, not in {literal.text}", literal.pos)
        if kind == "id" and not ids.is_id(literal.value):
            self.refuse(BAD_ID, f"{literal.text} is not an id, and {value.text} holds ids of 15 or 18 characters. "
                                "The company's own key of a record is in the field External_Id__c", literal.pos)

    def wrong_operator(self, value: Value, op: str, pos: int):
        self.refuse(NO_FIELD, f"{op} does not work on {value.text}, a field of the type {value.field.type}", pos)

    def span(self, literal: Literal) -> tuple[date, date]:
        """The first day a literal names and the first day after it."""
        if literal.kind == "date":
            return literal.value, literal.value + timedelta(days=1)
        try:
            start, end = date_range(self.org.today, *literal.value)
            if FIRST_DAY <= start and end <= LAST_DAY + timedelta(days=1):
                return start, end
        except (ValueError, OverflowError):
            pass
        self.refuse(MALFORMED, f"{literal.text} leads out of the calendar, which runs from {FIRST_DAY} to {LAST_DAY}",
                    literal.pos)

    def compare(self, value: Value, op: str, literal: Literal) -> Callable:
        """What fits a comparison. For != it is what fits =."""
        kind = value.kind
        if (op == "LIKE" and kind != "text") or (kind == "boolean" and op not in ("=", "!=")):
            self.wrong_operator(value, op, literal.pos)
        self.check_literal(value, op, literal)
        op = "=" if op == "!=" else op
        if op == "LIKE":
            if literal.kind == "null":
                return self.equal(set())
            return self.fitting(pattern_test(literal.pattern), 1 if ONE not in literal.pattern else 6)
        if kind == "date" and literal.kind != "null" or literal.kind == "range":
            start, end = self.span(literal)
            in_span = _RANGED[op]
            if kind == "datetime":
                return self.fitting(lambda v: in_span(v.date(), start, end))
            return self.fitting(lambda v: in_span(v, start, end))
        wanted = literal.value if kind == "datetime" else comparable(kind, literal.value)
        if op == "=":
            return self.equal({wanted})
        if wanted is None:  # nothing is above or below a null
            return self.equal(set())
        holds = _ORDERED[op]
        return self.fitting(lambda v: holds(v, wanted))

    def listed(self, value: Value, node: Among) -> set:
        """The values of a list after IN or NOT IN. A null in it stands for the empty fields."""
        kind = value.kind
        for literal in node.literals:
            if kind == "boolean":
                self.wrong_operator(value, node.op, literal.pos)
            self.check_literal(value, node.op, literal)
            if literal.kind == "range":
                self.refuse(MALFORMED, f"The date literal {literal.text} cannot stand in a list. Use =", literal.pos)
        return {lit.value if kind in ("date", "datetime") else comparable(kind, lit.value) for lit in node.literals}

    def includes(self, value: Value, node: Among) -> Callable:
        """INCLUDES and EXCLUDES on a picklist that holds several values with a semicolon between them.

        'A;B' in the list asks for both values at once; the entries of the list are alternatives.
        """
        wanted = []
        for literal in node.literals:
            if value.field.type != "picklist":
                self.wrong_operator(value, node.op, literal.pos)
            if literal.kind != "string":
                self.refuse(NO_FIELD, f"{node.op} takes {KIND_WORDS['text']}, not {literal.text}", literal.pos)
            self.check_literal(value, node.op, literal)
            wanted.append({part.strip().casefold() for part in literal.value.split(";")})

        def fits(v):
            held = {part.strip() for part in v.split(";")}
            return any(entry <= held for entry in wanted) == (node.op == "INCLUDES")

        return self.fitting(fits, len(wanted))

    # ----- subqueries after IN and NOT IN

    def may_join(self, node: Among, joins: list, inside: str) -> None:
        """Refuse a subquery after IN or NOT IN where the product takes none."""
        joins.append(node.query)
        other = {"IN": "NOT IN", "NOT IN": "IN"}[node.op]
        why = {"OR": f"A subquery after {node.op} cannot stand under OR. Ask the sides of the OR as queries of their own",
               "NOT": f"A subquery after {node.op} cannot stand under NOT. Write {other} (SELECT ...) without the NOT",
               "HAVING": "A subquery cannot stand in HAVING. Put it in WHERE",
               "a subquery": f"A subquery after {node.op} cannot stand inside another subquery. Ask the inner one first "
                             f"and list the ids it gives after {node.op}"}.get(inside)
        if why is None and len(joins) > MAX_JOINS:
            why = f"A WHERE takes at most {MAX_JOINS} subqueries after IN or NOT IN"
        if why:
            self.refuse(MALFORMED, why, node.query.pos)

    def join(self, scope: Scope, value: Value, node: Among) -> set:
        """The ids the subquery after IN or NOT IN gives: what one field of another object holds."""
        query, expr = node.query, node.query.items[0].expr
        own = self.own_parts(scope, node.expr) if isinstance(node.expr, Path) else ()
        if len(own) > 1:
            hint = "Put the condition on the path itself, without a subquery"
            if len(own) == 2 and own[1].lower() == "id":
                hint = f"Write {scope.sobject.parent(own[0]).name} in its place"
            self.refuse(MALFORMED, f"{node.expr.text} goes through a relationship, and before {node.op} (SELECT ...) "
                                   f"stands an id or reference field of {scope.sobject.name} itself. {hint}",
                        node.expr.pos)
        for item in query.items:
            if isinstance(item.expr, Call):
                self.refuse(MALFORMED, f"{item.expr.name} cannot stand in the subquery of {node.op}: it selects one id "
                                       "or reference field", item.pos)
        if len(query.items) != 1 or not isinstance(expr, Path) or query.items[0].alias:
            self.refuse(MALFORMED, f"The subquery of {node.op} selects one field and nothing else", query.pos)
        for part, held in (("GROUP BY", query.group), ("ORDER BY", query.order), ("LIMIT", query.limit is not None)):
            if held:
                self.refuse(MALFORMED, f"{part} cannot stand in the subquery of {node.op}. Leave it out", query.pos)
        inner = self.source(query)
        name = inner.sobject.name
        first = f"Ask {name} in a query of its own and list the ids it gives after {node.op}"
        if name in NOT_IN_JOINS:
            self.refuse(MALFORMED, f"The subquery of {node.op} cannot read {', '.join(NOT_IN_JOINS[:-1])} or "
                                   f"{NOT_IN_JOINS[-1]}. {first}", query.source.pos)
        if name == scope.sobject.name:
            self.refuse(MALFORMED, f"The subquery of {node.op} cannot read {name}, the object the query itself reads. "
                                   f"{first}", query.source.pos)
        if len(self.own_parts(inner, expr)) > 1:
            self.refuse(MALFORMED, f"The subquery of {node.op} selects a field of its own object, not {expr.text}, "
                                   "which goes through a relationship", expr.pos)
        selected = self.value(inner, expr)
        left = value.field.reference_to or (scope.sobject.name,)
        right = selected.field.reference_to or (name,)
        if value.kind != "id" or selected.kind != "id" or not set(left) & set(right):
            self.refuse(MALFORMED, f"{value.text} {node.op} (SELECT {selected.text} ...) does not compare ids of the "
                                   "same object. Both sides must be an id field or a reference field that points at "
                                   "one kind of record", query.pos)
        rows = self.where(inner, query.where, nested=True)(self.rows(name))
        self.spend(len(rows))
        return {comparable("id", selected.get(row)) for row in rows} - {None}

    # ----- order

    def ordered(self, keys: list, found: list) -> list:
        """keys: (Value, descending, nulls last). Records that are equal keep the order they had."""
        for value, descending, nulls_last in reversed(keys):
            self.spend(len(found) * value.cost)
            read = [(value.get(entry), entry) for entry in found]
            form = sort_form(value.field)
            empty = [entry for v, entry in read if v is None]
            filled = sorted(((form(v), entry) for v, entry in read if v is not None), key=lambda pair: pair[0],
                            reverse=descending)
            rest = [entry for _, entry in filled]
            found = rest + empty if nulls_last else empty + rest
        return found

    def order_keys(self, scope: Scope, order: tuple) -> list:
        """ORDER BY of a query that has no groups."""
        out = []
        for key in order:
            if isinstance(key.expr, Call):
                self.refuse(MALFORMED, f"{key.expr.text} can order only a query with GROUP BY", key.expr.pos)
            out.append((self.sortable(self.value(scope, key.expr), key.expr), key.descending, key.nulls_last))
        return out

    def sortable(self, value: Value, expr) -> Value:
        if not value.field.sortable:
            self.refuse(MALFORMED, f"{expr.text} cannot be used in ORDER BY", expr.pos)
        return value

    # ----- records

    def add_field(self, tree: dict, steps: tuple, field: Field, pos: int) -> None:
        """Put one field into the shape of a record: key -> Field, or a further shape for a parent."""
        for step in steps:
            tree = tree.setdefault(step, {})
        if field.name in tree:
            self.refuse(NO_FIELD, f"The field {'.'.join(steps + (field.name,))} is selected twice", pos)
        tree[field.name] = field

    def render(self, tree: dict, name: str, row: dict, kind: str = "") -> dict:
        """One record in the product's layout. kind is what the layout calls it: "Name" for a record reached through a
        reference to several kinds of object, else the object's own name."""
        out: dict = {"attributes": {"type": kind or name,
                                    "url": f"/services/data/{VERSION}/sobjects/{name}/{row.get('Id')}"}}
        self.spend(len(tree))
        for key, node in tree.items():
            if isinstance(node, Field):
                found = self.through_name(node, name, row) if kind else row.get(key)
                out[key] = None if found == "" else found
            elif isinstance(node, dict):
                target = self.follow(name, row, key)
                several = len(self.step(name, key)[1]) > 1
                out[key] = None if target is None else self.render(node, *target, "Name" if several else "")
            else:
                out[key] = node(row)
        return out

    def shape(self, scope: Scope, query: Query) -> dict:
        """The shape of the records of a query without groups."""
        tree: dict = {}
        for item in query.items:
            expr = item.expr
            if item.alias:
                self.refuse(MALFORMED, f"{item.alias} looks like an alias, and only a query with groups or aggregates "
                                       "takes one. A comma may be missing before it", item.pos)
            if isinstance(expr, AllFields):
                if expr.which != "STANDARD" and (query.limit is None or query.limit > MAX_ALL_FIELDS):
                    self.refuse(MALFORMED, f"FIELDS({expr.which}) needs a LIMIT of at most {MAX_ALL_FIELDS}", expr.pos)
                for field in scope.sobject.fields.values():
                    if expr.which == "ALL" or field.custom == (expr.which == "CUSTOM"):
                        self.add_field(tree, (), field, expr.pos)
            elif isinstance(expr, Query):
                name, read = self.children(scope, expr)
                if name in tree:
                    self.refuse(MALFORMED, f"The children {name} are selected twice", expr.pos)
                tree[name] = read
            else:
                self.add_field(tree, *self.resolve(scope, expr), expr.pos)
        return tree

    def children(self, scope: Scope, query: Query) -> tuple[str, Callable]:
        """A subquery in SELECT: the relationship's name, and the children of one row as a result of their own.

        The children are read, filtered and sorted once for all parents, and so are the children of the children.
        """
        source = query.source
        parts = self.own_parts(scope, source)
        found = scope.sobject.child(parts[0]) if len(parts) == 1 else None
        if found is None:
            self.refuse(NO_TYPE, f"{source.text} is not a child relationship of {scope.sobject.name}. "
                                 f"{nearest(parts[-1], scope.sobject.children, scope.sobject.name)}", source.pos)
        if query.group or any(isinstance(item.expr, Call) for item in query.items):
            self.refuse(MALFORMED, "A subquery in SELECT takes no aggregate and no GROUP BY", query.pos)
        inner = Scope(self.sobject(found.child, source.pos), query.alias)
        tree = self.shape(inner, query)
        by_parent: dict[str, list] = {}
        for row in self.selected(inner, query, nested=True):
            if row.get(found.field):
                by_parent.setdefault(row[found.field][:15], []).append(row)

        def read(row):
            rows = by_parent.get(row["Id"][:15], [])[:query.limit]
            return result([self.render(tree, inner.sobject.name, r) for r in rows]) if rows else None

        return found.name, read

    # ----- running

    def source(self, query: Query) -> Scope:
        name = query.source
        if len(name.parts) > 1:
            self.refuse(NO_TYPE, f"{name.text} is not an object of this org", name.pos)
        return Scope(self.sobject(name.parts[0], name.pos), query.alias)

    def selected(self, scope: Scope, query: Query, nested: bool = False) -> list:
        """The rows WHERE keeps, in the order ORDER BY asks for."""
        keep, keys = self.where(scope, query.where, nested), self.order_keys(scope, query.order)
        return self.ordered(keys, keep(self.rows(scope.sobject.name)))

    def run(self, query: Query) -> dict:
        scope = self.source(query)
        end = None if query.limit is None else query.offset + query.limit
        calls = [item for item in query.items if isinstance(item.expr, Call)]
        if any(item.expr.path is None for item in calls):
            if len(query.items) > 1 or query.items[0].alias or query.group or query.order:
                self.refuse(MALFORMED, "COUNT() stands alone in SELECT and takes no alias, GROUP BY or ORDER BY. "
                                       "Use COUNT(Id) for that", calls[0].pos)
            return {"totalSize": len(self.selected(scope, query)[query.offset:end]), "done": True, "records": []}
        if calls or query.group:
            return self.run_groups(scope, query, end)
        tree = self.shape(scope, query)
        rows = self.selected(scope, query)[query.offset:end]
        return result([self.render(tree, scope.sobject.name, row) for row in rows])

    def run_groups(self, scope: Scope, query: Query, end: int | None) -> dict:
        """A query with GROUP BY or with aggregates: one row per group, or one row in all."""
        if not query.group and (query.limit is not None or query.offset):
            self.refuse(MALFORMED, "A query with an aggregate and no GROUP BY takes no LIMIT and no OFFSET", query.pos)
        group: dict[tuple, Value] = {}
        for expr in query.group:
            value = self.expression(scope, expr)
            kind = value.field.type
            if kind in ("datetime", "double", "currency", "percent") or (kind == "textarea" and
                                                                         not value.field.filterable):
                hint = f". Use DAY_ONLY({expr.text}) or another date function" if kind == "datetime" else ""
                self.refuse(MALFORMED, f"{expr.text}, a field of the type {kind}, cannot be grouped{hint}", expr.pos)
            group[value.key] = value

        def read(expr) -> Value:
            """An aggregate over the rows of a group, or a grouped value, which is the same in each of them."""
            value = self.expression(scope, expr)
            if isinstance(expr, Call) and expr.name in AGGREGATES:
                return value
            if value.key not in group:
                self.refuse(MALFORMED, f"{expr.text} must be in GROUP BY or inside an aggregate", expr.pos)
            return Value(value.key, value.field, lambda rows: value.get(rows[0]), value.text, value.cost)

        columns: dict[str, Value] = {}
        taken: set[str] = set()
        unnamed = 0
        for item in query.items:
            if not isinstance(item.expr, (Path, Call)):
                self.refuse(MALFORMED, "A query with groups or aggregates takes no subquery and no FIELDS()", item.pos)
            value = read(item.expr)
            name = item.alias
            if not name and isinstance(item.expr, Path):
                name = value.key[-1]
            elif not name:
                name, unnamed = f"expr{unnamed}", unnamed + 1
            if name.lower() == "attributes":
                self.refuse(MALFORMED, f"{name} cannot be an alias: every record has a part of that name", item.pos)
            if name.lower() in taken:
                self.refuse(MALFORMED, f"Two columns have the name {name}. Give one of them an alias", item.pos)
            taken.add(name.lower())
            columns[name] = value
        keep = self.where(scope, query.where)
        having = self.test(scope, query.having, read, [], "HAVING") if query.having else None
        keys = [(self.sortable(read(k.expr), k.expr), k.descending, k.nulls_last) for k in query.order]

        rows = keep(self.rows(scope.sobject.name))
        groups: dict[tuple, list] = {} if query.group else {(): rows}
        if query.group:
            self.spend(len(rows) * sum(value.cost for value in group.values()))
            for row in rows:
                groups.setdefault(tuple(value.get(row) for value in group.values()), []).append(row)
        kept = list(groups.values()) if having is None else self.kept(having, list(groups.values()))
        found = self.ordered(keys, kept)[query.offset:end]
        self.spend(len(found) * len(columns))
        return result([{"attributes": {"type": "AggregateResult"}, **{name: value.get(rows) for name, value in
                                                                     columns.items()}} for rows in found])


def result(records: list) -> dict:
    return {"totalSize": len(records), "done": True, "records": records}


# ---------------------------------------------------------------- what the other parts use

def run_query(org: OrgLike, text: str) -> dict:
    """Run one SOQL query. The answer has the layout of the product's query API. QueryError when it is refused."""
    if len(text) > MAX_LENGTH:
        raise QueryError(MALFORMED, f"The query is longer than {MAX_LENGTH} characters.")
    return Engine(org, text).run(Parser(text).whole_query())


def layout(org: OrgLike, name: str, rows: list, fields=None) -> dict:
    """Rows of one object as a query result. fields are field names or parent paths; None means every field."""
    engine = Engine(org, name)
    scope = Scope(engine.sobject(name))
    tree: dict = {}
    if fields is None:
        fields = list(scope.sobject.fields)
    for written in fields:
        engine.text = written
        engine.add_field(tree, *engine.resolve(scope, Path(tuple(written.split(".")), 0)), 0)
    return result([engine.render(tree, scope.sobject.name, row) for row in rows])
