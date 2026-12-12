"""The measure of a model's picks, shared by the parts whose agent has a model step. Not a part: it has no install.

A question gives items, each with what is asked and a closed list of passages, each by its label with its words. The
model answers one JSON object, {"picks": [{"item": ..., "choice": ..., "quote": ...}]}. The review measures each pick:
one of the passages or not, and its quote in that passage or not.
"""

import ast
import json

from fastapi import HTTPException

from .shared import measure, plural

NONE = "none"
LONGEST_QUOTE = 200


def text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    t = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(t.lower().split()).strip(" .\"'")


def parsed(answer: str) -> list:
    try:
        value = json.loads(answer)
    except ValueError:
        # A workflow builder may read the JSON text as an object before it sends it, and send that object as Python
        # writes it: single quotes, True, False and None. The same answer is read from that text. Only literal values
        # are read, so nothing in the answer is run.
        try:
            value = ast.literal_eval(answer)
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            value = None
    picks = value.get("picks") if isinstance(value, dict) else None
    if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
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
    return mine[0], ""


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
        return measure(rule, title, "not a choice",
                       f'The answer picks "{raw[:60]}", which is not one of the {plural(len(passages), "passage")} of '
                       f"{record_id}.", record_id)
    source = f"{record_id} {passage['label']}"
    if not text(quote) or len(quote) > LONGEST_QUOTE or text(quote) not in text(passage["text"]):
        said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the passage"
        return measure(rule, title, "check the words",
                       f"The answer picks {passage['label']}, {said}, and that passage does not hold those words.", source)
    if judge is not None:
        found = judge(passage)
        if found:
            return measure(rule, title, found[0], found[1], source, passage=passage["label"], quote=quote)
    where = f", {passage['where']}" if passage.get("where") else ""
    return measure(rule, title, ok_mark, f'{passage["label"]}{where}: "{quote}".', source, passage=passage["label"],
                   quote=quote)
