"""The texts a door reads and writes: what a body given as HTML says, and the text of a field as a record keeps it.

Nothing here knows a record or a product. support_records.py writes with these functions and offers them under the same
names. checks.py reads a body with as_text, to see whether the company's key stands in what would be written.

An HTML field goes through as_text. A plain field goes through plain_text, or through clean where it is one line that is
otherwise kept as sent. No control sign and no lone half of a character pair is left by any of them.
"""

from __future__ import annotations

import html as _html
import re

_TAG = re.compile(r"<[A-Za-z/!][^<>]*>")   # a tag starts with a letter, / or ! : "stock < 5 and price > 3" has none
_LINE = re.compile(r"(?i)<br\s*/?>")
# Where a block begins or ends, what stands on either side is kept apart: a cell, an item, a paragraph without its
# closing tag. Without that, two words or two numbers would run together into one.
_BLOCKS = ("p|div|li|ul|ol|h[1-6]|table|thead|tbody|tfoot|tr|td|th|blockquote|pre|hr|dl|dt|dd|section|article|"
           "header|footer")
_BREAK = re.compile(rf"(?i)</?(?:{_BLOCKS})\b[^<>]*>")
_NUMBER = re.compile(r"&#0*([0-9]+);?")
_MOST_DIGITS = 7                           # of the highest number of a character, 1114111
_SPACES = re.compile("[\t\x0b\x0c\r\x1c-\x1f\x85]")   # the control signs that Python counts as white space
_LEFT_OUT = re.compile("[\x00-\x08\x0e-\x1b\x7f-\x84\x86-\x9f\ud800-\udfff]")


def clean(text) -> str:
    """The text without a control sign and without a lone half of a character pair. The line feed stays, and a control
    sign that is white space, such as a tab, is one space."""
    return _LEFT_OUT.sub("", _SPACES.sub(" ", str(text).replace("\r\n", "\n")))


def _signs(text: str) -> str:
    """The text with a sign in place of every entity. A number that is no character is U+FFFD, however long it is.
    Python refuses to read a number of more than 4,300 digits, zeros in front included, so a long one never gets there
    and no such zero does."""
    return _html.unescape(
        _NUMBER.sub(lambda found: f"&#{found[1]};" if len(found[1]) <= _MOST_DIGITS else "\ufffd", text))


def _tidied(text: str) -> str:
    """One space between two words, one empty line between two paragraphs, and nothing at the ends."""
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    for line in lines:
        if line:
            out.append(line)
        elif out and out[-1] != "":
            out.append("")
    return "\n".join(out).strip().replace("\n\n\n", "\n\n")


def as_html(text) -> str | None:
    """Plain text of the company as the product gives a body: one <p> per paragraph. None stays None."""
    if text is None:
        return None
    parts = [part.strip() for part in re.split(r"\n\s*\n", str(text)) if part.strip()]
    return "".join(f"<p>{_html.escape(part, quote=False).replace(chr(10), '<br>')}</p>" for part in parts)


def spaced(body) -> str | None:
    """A body with a space in place of every tag: the second form in which a card number is looked for (EM-6).

    The stored text has the tags taken off, so a number between two tags stands right against the words beside it,
    and the company's pattern, which wants a number to stand alone, would not see it there.
    """
    if body is None:
        return None
    text = clean(_signs(_TAG.sub(" ", _BREAK.sub("\n\n", _LINE.sub("\n", str(body))))))
    return "\n".join(" ".join(line.split()) for line in text.split("\n"))  # one space: the pattern allows no more


def as_text(body) -> str:
    """The plain text of a body given as HTML: tags taken off, entities as signs, paragraphs and lines kept apart.

    A < that no tag follows is text and stays: only what starts like a tag is taken off.
    """
    return _tidied(clean(_signs(_TAG.sub("", _BREAK.sub("\n\n", _LINE.sub("\n", str(body or "")))))))


def plain_text(body) -> str:
    """The text of a field that the product reads as plain text: what looks like a tag or an entity is text and stays.
    Spaces and lines are tidied as as_text does it, so a text that is read and sent back is the same."""
    return _tidied(clean(body or ""))
