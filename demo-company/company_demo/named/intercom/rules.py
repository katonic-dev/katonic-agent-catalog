"""What the company asks of the four tools that change its records.

One rule of the company is enforced by refusing: EM-6, no card number is kept. The other two pieces keep an article
true to itself: the shape of a new one, and the two lists that say which rules and which figures its text holds.

The company has other rules on tickets and articles: who decides, which team, when an article is due for review. The
product gives a workspace no means to hold a teammate to them, so this door does not. It writes each change with its
author and its time, and the company's own checks show what was done.
"""

from __future__ import annotations

import re

from .shared import card_endings, refuse


def no_card_number(*texts) -> None:
    """EM-6: refuse a call that would write a card number. The texts are given as they would be written."""
    endings = list(dict.fromkeys(card_endings(*texts)))
    if endings:
        raise refuse("parameter_invalid",
                     f"The text holds what the company's rule EM-6 takes for a card number (13 to 19 digits, ending "
                     f"{' and '.join(endings)}). The company keeps no card number in its records: leave it out, or "
                     "give its last four digits only.")


def new_article(key: str, title: str, text: str, topics: list, published: bool, by: str, at: str, today) -> dict:
    """A new article with the ten keys the company's code reads, then the keys that only a door writes."""
    return {
        "id": key, "title": title, "text": text, "topics": topics, "reviewed_on": str(today)[:10],
        "published": published,
        "written_in_full": bool(text), "restates": [], "figures": [], "owner_id": by,
        "created_at": at, "changed_at": at, "created_by": by, "changed_by": by}


def still_true(data: dict, article: dict, text: str) -> dict:
    """restates and figures of an article once its text is this one: what the new text no longer says is taken out.

    Nothing is added. The product has no field for either list, so a new rule or figure in a text is not in them.
    """
    held = data["su_rules"]
    return {"restates": [key for key in article["restates"] if key in held and held[key]["text"] in text],
            "figures": [entry for entry in article["figures"] if _says(text, entry["figure"])]}


def _says(text: str, words: str) -> bool:
    """Whether the words stand in the text as words of their own: "3 calendar days" is not in "13 calendar days"."""
    return re.search(rf"(?<!\w)(?<!\d[.,]){re.escape(words)}(?!\w)", text) is not None
