"""Service desk, a helper of the parts a model picks for: the picks read from the model's answer, and whether the words a
pick rests on stand in the record it names. It holds no operation.
"""

import ast
import json
import re

from fastapi import HTTPException

LONGEST_QUOTE = 200
FEWEST_CHARACTERS = 3
# A quote starts and ends where a word of the record does. A hyphen, an apostrophe or the mark inside a time or a figure
# does not end a word.
WORD_STARTS, WORD_ENDS = r"(?<!\w)(?<!\w[-':.,])", r"(?!\w)(?![-':.,]\w)"


def _text(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no full stop at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def picks_of(answer: str) -> list:
    """The picks of a model's answer, each with its item, choice and quote as text."""
    try:
        try:
            value = json.loads(answer)
        except ValueError:
            # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
            # Only literal values are read, so nothing in the answer is run.
            value = ast.literal_eval(answer)
        if not isinstance(value["picks"], list):
            raise ValueError("no list of picks")
        picks = [{k: str(p.get(k) or "") for k in ("item", "choice", "quote")} for p in value["picks"]]
        json.dumps(picks, ensure_ascii=False).encode()  # half a character cannot be written in the reply
    except (ValueError, SyntaxError, TypeError, KeyError, AttributeError, MemoryError, RecursionError):
        raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing "
                                 "was measured and nothing was saved.") from None
    return picks


def not_shown(quote: str, text: str, missing: str) -> str | None:
    """Why the words of a pick do not show it, or None when they do. They do when they stand in the record's text as
    whole words, with three letters or figures or more. `missing` says that the record does not hold them."""
    want = _text(quote)
    if not want or len(quote) > LONGEST_QUOTE or not re.search(WORD_STARTS + re.escape(want) + WORD_ENDS, _text(text)):
        return missing
    if sum(c.isalnum() for c in want) < FEWEST_CHARACTERS:
        return "the words of a pick hold three letters or figures or more"
    return None
