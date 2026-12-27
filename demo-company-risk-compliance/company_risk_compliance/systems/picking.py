"""The measure of a model's picks, shared by the parts whose agent has a model step. Not a part: it has no install.

A question gives items, each with what is asked and a closed list of passages, each by its label with its words. The
model answers one JSON object, {"picks": [{"item": ..., "choice": ..., "quote": ...}]}. The review measures each pick:
one of the passages or not, and its quote in that passage, as whole words, or not.
"""

import ast
import json
import re

from fastapi import HTTPException

from .shared import measure, plural, visible

NONE = "none"
LONGEST_QUOTE = 200
FEWEST_CHARACTERS = 3
# A quote starts and ends where a word of the passage does. A hyphen, an apostrophe or the mark inside a time or a figure
# does not end a word.
WORD_STARTS, WORD_ENDS = r"(?<!\w)(?<!\w[-':.,])", r"(?!\w)(?![-':.,]\w)"


def text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    t = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(t.lower().split()).strip(" .\"'")


def parsed(answer: str) -> list:
    try:
        value = json.loads(answer)
    except RecursionError:  # nested too deep to be read
        value = None
    except ValueError:
        # A workflow builder may read the JSON text as an object before it sends it, and send that object as Python
        # writes it: single quotes, True, False and None. The same answer is read from that text. Only literal values
        # are read, so nothing in the answer is run.
        try:
            value = ast.literal_eval(answer)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            value = None
    picks = value.get("picks") if isinstance(value, dict) else None
    sound = isinstance(picks, list) and all(isinstance(p, dict) for p in picks)
    try:
        if sound:  # half of a character pair, such as \ud800, cannot be written in the review
            "".join(str(v) for p in picks for v in p.values()).encode("utf-8")
    except (ValueError, RecursionError):
        sound = False
    if not sound:
        raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing was "
                                 "measured and nothing was saved.")
    return picks


def choices(passages: list) -> list:
    return [{"choice": p["label"], "means": p["text"]} for p in passages]


def one_pick(picks: list, item: str):
    """(pick, problem): the one pick for the item, or a sentence that says why there is none to measure."""
    mine = [p for p in picks if text(p.get("item")) == text(item)]
    if not mine:
        return None, "The answer gives no pick for it."
    if len(mine) > 1:
        return None, f"The answer gives {len(mine)} picks for it, and one is asked for."
    if not visible(mine[0].get("choice") or ""):
        return None, "The answer gives no choice for it."
    return mine[0], ""


def not_shown(quote: str, passage: str, missing: str) -> str | None:
    """Why the words of a pick do not show it, or None when they do. They do when they stand in the passage as whole
    words, with three letters or figures or more. `missing` says that the passage does not hold them."""
    want = text(quote)
    if not want or len(quote) > LONGEST_QUOTE or not re.search(WORD_STARTS + re.escape(want) + WORD_ENDS, text(passage)):
        return missing
    if sum(c.isalnum() for c in want) < FEWEST_CHARACTERS:
        return "the words of a pick hold three letters or figures or more"
    return None


def measure_pick(rule: str, title: str, picks: list, item: str, passages: list, record_id: str, *, none_mark: str,
                 none_sentence: str, judge=None, ok_mark: str = "proposed") -> dict:
    """The measure of the pick for one item. judge(passage) may return (standing, sentence) to mark a pick that is a
    passage with its words but fails a check of the records, or None."""
    pick, problem = one_pick(picks, item)
    if pick is None:
        return measure(rule, title, "not a choice", problem, record_id)
    raw, quote = str(pick.get("choice") or "").strip(), " ".join(str(pick.get("quote") or "").split())
    if text(raw) == NONE:
        return measure(rule, title, none_mark, none_sentence, record_id)
    by = {p["label"].upper(): p for p in passages}
    passage = by.get(raw.upper())
    if passage is None:
        listed = "the one passage" if len(passages) == 1 else f'one of the {plural(len(passages), "passage")}'
        return measure(rule, title, "not a choice",
                       f'The answer picks "{raw[:60]}", which is not {listed} of '
                       f"{record_id}.", record_id)
    source = f"{record_id} {passage['label']}"
    fault = not_shown(quote, passage["text"], "that passage does not hold those words")
    if fault:
        said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the passage"
        return measure(rule, title, "check the words",
                       f"The answer picks {passage['label']}, {said}, and {fault}.", source)
    if judge is not None:
        found = judge(passage)
        if found:
            return measure(rule, title, found[0], found[1], source, passage=passage["label"], quote=quote)
    where = f", {passage['where']}" if passage.get("where") else ""
    return measure(rule, title, ok_mark, f'{passage["label"]}{where}: "{quote}".', source, passage=passage["label"],
                   quote=quote)
