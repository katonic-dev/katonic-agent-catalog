"""SOSL: reading the text of a search and running it on the org.

A search has two languages in it. What stands in the braces after FIND is read here: words, phrases, AND, OR,
AND NOT, brackets, * and ?. What stands after the braces is read with the tokens and the parser of soql.py, and
the WHERE and ORDER BY inside the brackets of an object are SOQL's own.

How the product is read here:
- Words are runs of letters and digits, compared without regard to case. A word finds a whole word of a field;
  Acme* finds a word that starts with acme. A name with a mark in it (tarn-well, acme.com) is found as its words
  side by side in one field.
- Words with nothing between them are joined by AND. Each word may be found in another field of the record.
- AND and AND NOT bind closer than OR.
- Text fields, picklists, addresses and phone numbers are searched. Ids, numbers, dates and check boxes are not.
- A closing LIMIT is shared out evenly among the objects.

The words of an object's records are gathered once, each with the records that hold it, and the search text joins
such sets. What a search costs is counted by the engine of soql.py, and one that costs too much is refused.
"""

from __future__ import annotations

import re
from typing import Callable

from .schema import OrgLike, SObject
from .soql import (CLAUSES_NOT_PLAYED, MALFORMED, MANY, MAX_DEPTH, MAX_LENGTH, NO_TYPE, ONE, Engine, Parser, Path,
                   TOO_MUCH, QueryError, Scope, pattern_test, place)

BAD_SEARCH = "MALFORMED_SEARCH"
MAX_RECORDS = 2000
MIN_LETTERS = 2  # letters and digits a search must hold
SEARCHED = ("string", "textarea", "picklist", "email", "phone", "url")
GROUPS = ("ALL", "NAME", "EMAIL", "PHONE")
_WORD = re.compile(r"[^\W_]+")
ESCAPED = "?&|!{}[]()^~*:\\\"'+-"  # marks with a meaning of their own: a backslash before one makes it plain


def words_of(text: str) -> list[str]:
    """The words of a field's text: runs of letters and digits, without regard to case."""
    return _WORD.findall(text.casefold())


class Index:
    """The words of the searched fields of some rows, and the rows that hold each word, by their positions."""

    def __init__(self, engine: Engine, rows: list, names: list):
        self.engine = engine
        self.texts = [[words_of(row[name]) for name in names if isinstance(row.get(name), str)] for row in rows]
        self.everywhere: dict[str, set] = {}
        for at, texts in enumerate(self.texts):
            for words in texts:
                for word in words:
                    self.everywhere.setdefault(word, set()).add(at)
        self._terms: dict[tuple, set] = {}

    def term(self, words: tuple) -> set:
        """The rows in which the words of a term stand side by side in one field. A word is a pattern."""
        if words not in self._terms:
            rows = self.word(words[0])
            for word in set(words[1:]):
                if not rows:
                    break
                rows = rows & self.word(word)
            if len(words) > 1 and rows:
                tests = [pattern_test(word) for word in words]
                self.engine.spend(sum(len(held) for at in rows for held in self.texts[at]))
                rows = {at for at in rows if any(self.stand_in(tests, held) for held in self.texts[at])}
            self._terms[words] = rows
        return self._terms[words]

    def word(self, pattern: tuple) -> set:
        if MANY not in pattern and ONE not in pattern:
            return self.everywhere.get("".join(pattern), set())
        self.engine.spend(len(self.everywhere) // 2 if ONE not in pattern else len(self.everywhere) * 3)
        fits = pattern_test(pattern)
        return set().union(*(rows for word, rows in self.everywhere.items() if fits(word)))

    @staticmethod
    def stand_in(tests: list, held: list) -> bool:
        return any(all(test(held[at + k]) for k, test in enumerate(tests))
                   for at in range(len(held) - len(tests) + 1))


# ---------------------------------------------------------------- what stands in the braces

class Finder:
    """Reads the text in the braces into a function that takes an Index and gives the positions of the rows found."""

    def __init__(self, text: str, start: int):
        self.text = text
        self.end = start       # after reading: the position after the closing brace
        self.tokens: list = []  # (kind, value, position): kind is term, AND, OR, NOT, ( or )
        self.at = 0
        self.depth = 0
        self.read_tokens(start)

    def refuse(self, why: str, pos: int):
        raise QueryError(BAD_SEARCH, f"{why} ({place(self.text, pos)}).")

    def read_tokens(self, start: int) -> None:
        text, i = self.text, start
        while True:
            if i >= len(text):
                self.refuse("The search text has no closing brace", start)
            ch = text[i]
            if ch == "}":
                break
            if ch.isspace():
                i += 1
            elif ch in "()":
                self.tokens.append((ch, None, i))
                i += 1
            elif ch == '"':
                i = self.read_term(i + 1, True)
            else:
                i = self.read_term(i, False)
        self.end = i + 1

    def read_term(self, start: int, phrase: bool) -> int:
        """One word or one phrase, as a row of word patterns that must be found side by side."""
        text, i = self.text, start
        words: list[list] = [[]]
        plain = True  # nothing was escaped, so the word may be an operator
        while i < len(text):
            ch = text[i]
            if ch == '"' and phrase:
                break
            if not phrase and (ch.isspace() or ch in '}()"'):
                break
            if ch == "\\":
                ch, plain = text[i + 1:i + 2], False
                if ch not in ESCAPED or not ch:
                    self.refuse(f"\\{ch} is not an escape SOSL knows", i)
                i += 1
                words.append([])
            elif ch in "*?":
                if phrase:
                    self.refuse(f"{ch} is not understood inside a phrase in quotes", i)
                if not words[-1]:
                    self.refuse(f"{ch} cannot start a word", i)
                words[-1].append(MANY if ch == "*" else ONE)
            elif ch.isalnum():
                for part in ch.casefold():  # a letter can fold to a letter and a mark, and a mark ends a word
                    if part.isalnum():
                        words[-1].append(part)
                    else:
                        words.append([])
            elif ch in ESCAPED and not (ch in "-'" and (phrase or i > start)):
                self.refuse(f"{ch} has a meaning of its own in a search. Put a backslash before it", i)
            else:
                words.append([])
            i += 1
        if phrase and i >= len(text):
            self.refuse("The phrase has no closing quote", start - 1)
        written = text[start:i]
        if not phrase and plain and written.upper() in ("AND", "OR", "NOT"):
            self.tokens.append((written.upper(), None, start))
        elif any(words):  # a term of marks only finds nothing by itself and is passed over
            self.tokens.append(("term", tuple(tuple(w) for w in words if w), start))
        return i + 1 if phrase else i

    # ----- the grammar

    def kind(self) -> str:
        return self.tokens[self.at][0] if self.at < len(self.tokens) else ""

    def pos(self) -> int:
        return self.tokens[self.at][2] if self.at < len(self.tokens) else self.end - 1

    def whole(self) -> Callable:
        letters = sum(1 for kind, words, _ in self.tokens if kind == "term" for w in words for ch in w
                      if ch not in (MANY, ONE))
        if letters < MIN_LETTERS:
            self.refuse(f"A search needs at least {MIN_LETTERS} letters or digits", self.end - 1)
        test = self.any_of()
        if self.kind():
            self.refuse(f"{self.kind()} stands where the search text should end", self.pos())
        return test

    def any_of(self) -> Callable:
        self.depth += 1
        if self.depth > MAX_DEPTH:
            self.refuse(f"The brackets are nested more than {MAX_DEPTH} deep", self.pos())
        parts = [self.all_of()]
        while self.kind() == "OR":
            self.at += 1
            parts.append(self.all_of())
        self.depth -= 1
        return parts[0] if len(parts) == 1 else (lambda index: set().union(*(part(index) for part in parts)))

    def all_of(self) -> Callable:
        parts = [(self.unit(), True)]
        while self.kind() in ("AND", "term", "("):
            wanted = True
            if self.kind() == "AND":
                self.at += 1
                if self.kind() == "NOT":
                    self.at += 1
                    wanted = False
            parts.append((self.unit(), wanted))

        def every(index: Index) -> set:
            found = parts[0][0](index)
            for part, wanted in parts[1:]:
                if not found:
                    break
                found = found & part(index) if wanted else found - part(index)
            return found

        return every if len(parts) > 1 else parts[0][0]

    def unit(self) -> Callable:
        kind, pos = self.kind(), self.pos()
        if kind == "(":
            self.at += 1
            inside = self.any_of()
            if self.kind() != ")":
                self.refuse("A bracket of the search text is not closed", pos)
            self.at += 1
            return inside
        if kind != "term":
            if kind == "NOT":
                self.refuse("NOT is understood only after AND: one AND NOT two", pos)
            self.refuse(f"{kind or 'The end of the search text'} stands where a word or a phrase is expected", pos)
        words = self.tokens[self.at][1]
        self.at += 1
        return lambda index: index.term(words)


# ---------------------------------------------------------------- what stands after the braces

class Asked:
    """One object of RETURNING: what to give of it, and which records."""

    def __init__(self, engine: Engine, sobject: SObject):
        self.sobject = sobject
        self.scope = Scope(sobject)
        self.tree: dict = {}
        self.keep: Callable = lambda rows: rows
        self.keys: list = []
        self.limit: int | None = None
        self.engine = engine

    def add(self, path: Path) -> None:
        engine = self.engine
        if len(engine.own_parts(self.scope, path)) > 1:
            engine.refuse(BAD_SEARCH, f"A search gives fields of {self.sobject.name} itself, not {path.text}. Use a "
                                      "SOQL query to follow a relationship", path.pos)
        engine.add_field(self.tree, *engine.resolve(self.scope, path), path.pos)


def _returning(parser: Parser, engine: Engine, named: set) -> Asked:
    """One entry of RETURNING: Account, or Account(Id, Name WHERE ... ORDER BY ... LIMIT n). named: those before it."""
    path = parser.path("the name of an object")
    if len(path.parts) > 1:
        engine.refuse(NO_TYPE, f"{path.text} is not an object of this org", path.pos)
    asked = Asked(engine, engine.sobject(path.parts[0], path.pos))
    if not asked.sobject.searchable:
        engine.refuse(NO_TYPE, f"{asked.sobject.name} is not searched. Use a SOQL query to read it", path.pos)
    if asked.sobject.name in named:
        engine.refuse(BAD_SEARCH, f"{asked.sobject.name} is named twice in RETURNING", path.pos)
    named.add(asked.sobject.name)
    if parser.is_op("("):
        parser.take()
        if parser.is_word("WHERE", "ORDER", "LIMIT"):
            parser.refuse(f"Name at least one field before {parser.token.upper}")
        for field in parser.comma_list(lambda: parser.expression(())):
            asked.add(field)
        if parser.is_word("WHERE"):
            parser.take()
            asked.keep = engine.where(asked.scope, parser.condition(("date",)))
        if parser.is_word("ORDER"):
            asked.keys = engine.order_keys(asked.scope, parser.order_by())
        if parser.is_word("LIMIT"):
            parser.take()
            asked.limit = _limit(parser)
        if parser.is_word("OFFSET", "USING"):
            parser.refuse(f"{parser.token.upper} in RETURNING is a part of SOSL that is not played here")
        parser.need_op(")", "a comma or the closing bracket")
    else:
        asked.tree["Id"] = asked.sobject.field("Id")
    return asked


def _limit(parser: Parser) -> int:
    token = parser.token
    limit = parser.whole_number("LIMIT")
    if limit > MAX_RECORDS:
        parser.refuse(f"LIMIT {limit} is too large: a search gives at most {MAX_RECORDS} records", token)
    return limit


def _fields(sobject: SObject, group: str) -> list[str]:
    """The names of the fields a search group looks in."""
    if group == "NAME":
        return [f.name for f in sobject.fields.values() if f.name_field]
    types = SEARCHED if group == "ALL" else (group.lower(),)
    return [f.name for f in sobject.fields.values() if f.type in types]


def _share(found: list[list], limit: int) -> list:
    """At most `limit` records of several lists: one of each in turn, then written list by list."""
    taken = [0] * len(found)
    left = min(limit, sum(map(len, found)))
    while left:
        for i, records in enumerate(found):
            if left and taken[i] < len(records):
                taken[i] += 1
                left -= 1
    return [record for records, count in zip(found, taken) for record in records[:count]]


def _search(org: OrgLike, text: str) -> dict:
    start = len(text) - len(text.lstrip())
    word = text[start:start + 4]
    brace = start + 4 + len(text[start + 4:]) - len(text[start + 4:].lstrip())
    if word.upper() != "FIND" or text[brace:brace + 1] != "{":
        raise QueryError(BAD_SEARCH, "A search starts with FIND and the search text in braces: FIND {acme}.")
    finder = Finder(text, brace + 1)
    test = finder.whole()
    parser, engine = Parser(text, finder.end), Engine(org, text)

    group = "ALL"
    if parser.is_word("IN"):
        parser.take()
        if not parser.is_word(*GROUPS):
            if parser.is_word("SIDEBAR"):
                parser.refuse("IN SIDEBAR FIELDS is a part of SOSL that is not played here")
            parser.unexpected("ALL, NAME, EMAIL or PHONE")
        group = parser.take().upper
        parser.need_word("FIELDS")
    if parser.is_word("RETURNING"):
        parser.take()
        named: set[str] = set()
        asked = list(parser.comma_list(lambda: _returning(parser, engine, named)))
    else:
        asked = [Asked(engine, one) for one in map(engine.sobject, org.names()) if one.searchable]
        for one in asked:
            one.tree["Id"] = one.sobject.field("Id")
    limit = MAX_RECORDS
    if parser.is_word("LIMIT"):
        parser.take()
        limit = _limit(parser)
    if parser.token.kind != "end":
        if parser.token.upper in CLAUSES_NOT_PLAYED:
            parser.refuse(f"{CLAUSES_NOT_PLAYED[parser.token.upper]} is a part of SOSL that is not played here")
        parser.unexpected("the end of the search")

    found = []
    for one in asked:
        rows = one.keep(engine.rows(one.sobject.name))
        rows = [rows[at] for at in sorted(test(Index(engine, rows, _fields(one.sobject, group))))]
        found.append([(one, row) for row in engine.ordered(one.keys, rows)[:one.limit]])
    return {"searchRecords": [engine.render(one.tree, one.sobject.name, row) for one, row in _share(found, limit)]}


def run_search(org: OrgLike, text: str) -> dict:
    """Run one SOSL search. The answer has the layout of the product's search API. QueryError when it is refused."""
    if len(text) > MAX_LENGTH:
        raise QueryError(BAD_SEARCH, f"The search is longer than {MAX_LENGTH} characters.")
    try:
        return _search(org, text)
    except QueryError as refused:
        # The parts read by soql.py speak of a malformed query. In a search the same fault is a malformed search.
        if refused.code in (MALFORMED, TOO_MUCH):
            raise QueryError(BAD_SEARCH, refused.message) from None
        raise
