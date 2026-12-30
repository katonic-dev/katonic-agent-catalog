"""What the two files that read the body of a change share: a value of the caller in a sentence, and the search for a card
number. ticket_bodies.py reads tickets, article_changes.py reads articles and translations."""

from __future__ import annotations

import json

from ..routes import without_key
from .shared import card_endings, masked, spaced


def told(call, value) -> str:
    """A value of the caller as a sentence names it. The company's key goes before the cut, so no part of it is left."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = masked(without_key(call.ctx, text))
    return text if len(text) <= 100 else text[:100] + "..."


def card_number(written: str, sent: str | None = None) -> str | None:
    """The sentence that refuses a card number (the company's rule EM-6), None where there is none. It is looked for in
    the text as it would be written. sent is what an HTML field was sent as. It is read too, with a space for every
    tag."""
    endings = list(dict.fromkeys(card_endings(written, spaced(sent))))
    if not endings:
        return None
    return (f"The text holds what the company's rule EM-6 takes for a card number (13 to 19 digits, ending "
            f"{' and '.join(endings)}). The company keeps no card number in its records: leave it out, or give its last "
            "four digits only.")


def no_place(name: str) -> str:
    """The sentence for a value that the product keeps and the company cannot."""
    return f"The company's records have no place for {name}."
