"""What the company asks of the four tools that change its records.

One rule of the company is enforced by refusing: EM-6, no card number is kept. The other two pieces keep an article
true to itself: the shape of a new one, and the two lists that say which rules and which figures its text holds. They
stand in support_records.py, which every door on the support records uses.

The company has other rules on tickets and articles: who decides, which team, when an article is due for review. The
product gives a workspace no means to hold a teammate to them, so this door does not. It writes each change with its
author and its time, and the company's own checks show what was done.
"""

from __future__ import annotations

from ..support_records import _says, new_article, still_true  # noqa: F401
from .shared import card_endings, refuse


def no_card_number(*texts) -> None:
    """EM-6: refuse a call that would write a card number. The texts are given as they would be written."""
    endings = list(dict.fromkeys(card_endings(*texts)))
    if endings:
        raise refuse("parameter_invalid",
                     f"The text holds what the company's rule EM-6 takes for a card number (13 to 19 digits, ending "
                     f"{' and '.join(endings)}). The company keeps no card number in its records: leave it out, or "
                     "give its last four digits only.")
