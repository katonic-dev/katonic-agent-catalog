"""Pieces every data and analytics system of the company shares: words, a choice as an agent writes it, the picks of a
model's answer and the words each rests on, a record as received without its drafts, lists written out, one measure of a
rule or an item, the two operations of a draft (list and save), and the finding of a system's parts by file name.

Every agent of the data and analytics pack reads one whole case in one read. The case is the record as held, then under
added_by_the_company what the system worked out: the facts the reply opens with, and one measure for each rule or
item, each with a standing in the words of the agent's marks, a sentence, a source and the facts it turns on. The save of
each agent is a draft kept with its author, a time and a version number; it changes nothing else.
"""

import ast
import importlib
import json
import pkgutil
import re
import unicodedata
from typing import Callable, Literal

from fastapi import FastAPI, HTTPException
from pydantic import Field, create_model, field_validator

from ..common import ForgivingModel, listing, reg


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def join(items) -> str:
    items = [str(x) for x in items]
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def plain(value) -> str:
    """Words as a reader compares them: lower case, plain quotes, single spaces, no mark at either end."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split()).strip(" .?\"'")


def visible(text) -> bool:
    """Whether a reader sees anything in the text. Spaces, control and format characters, marks with no letter under them
    and the letters that print as a blank (the Hangul fillers and the empty Braille cell) show nothing."""
    return any(unicodedata.category(c)[0] in "LNPS" and c not in "\u115f\u1160\u2800\u3164\uffa0" for c in str(text))


def is_blank(text) -> bool:
    """Whether a reader sees nothing in the text."""
    return not visible(text)


HALF_A_PAIR = re.compile("[\ud800-\udfff]")  # a character outside the basic plane sent as its two halves is read as one


def writable(value):
    """The value with every half of a character pair in its texts shown as the replacement character, U+FFFD. JSON can
    hold such a half, as \\ud800, and UTF-8 cannot, so an answer that held one could not be sent."""
    if isinstance(value, str):
        return HALF_A_PAIR.sub("\ufffd", value)
    if isinstance(value, dict):
        return {k: writable(v) for k, v in value.items()}
    return [writable(v) for v in value] if isinstance(value, list) else value


def picks_of(answer: str) -> list:
    """The picks of a model's answer, one JSON object with a list of picks. Anything else answers 422."""
    try:
        value = json.loads(answer)
    except RecursionError:  # nested too deep to be read
        value = None
    except ValueError:
        # A workflow builder may send the JSON answer as Python writes it (single quotes, True, None).
        # Only literal values are read, so nothing in the answer is run.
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
        raise HTTPException(422, "The answer is not one JSON object with a list of picks, each an object. Nothing "
                                 "was measured and nothing was saved.")
    return picks


NO_PICKS = '{"picks": []}'
LONGEST_QUOTE = 200
FEWEST_CHARACTERS = 3
# Words start and end where a word of the text does. A hyphen, an apostrophe or a colon between two letters or figures
# does not end a word, nor does the mark inside a figure. A full stop between two names of a query does.
WORD_STARTS, WORD_ENDS = r"(?<!\w)(?<!\w[-':])(?<!\d[.,])", r"(?!\w)(?![-':]\w)(?![.,]\d)"


def not_shown(quote: str, text: str, missing: str) -> str | None:
    """Why the words of a pick do not show it, or None when they do. They do when they stand in the record's text as
    whole words, with three letters or figures or more. `missing` says that the record does not hold them."""
    want = plain(quote)
    if not want or len(quote) > LONGEST_QUOTE or not re.search(WORD_STARTS + re.escape(want) + WORD_ENDS, plain(text)):
        return missing
    if sum(c.isalnum() for c in want) < FEWEST_CHARACTERS:
        return "the words of a pick hold three letters or figures or more"
    return None


def clean_choice(value, choices):
    """A proposal or a mark may arrive as the agent wrote it: with the word Proposal in front, a full stop at the end, or
    in capitals."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if flat(choice) == flat(text):
            return choice
    return text


def received_only(record: dict, draft_sets: dict) -> dict:
    """A record as held: the saved drafts left out, every agent's (a field ending _drafts), and only the count of this
    agent's given. Two agents may read the same record, as the quality check and the risk check read a change request."""
    return {**{k: v for k, v in record.items() if k not in draft_sets and not k.endswith("_drafts")},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in draft_sets.items()}}


def measure(item: str, title: str, standing: str, sentence: str, source: str, **facts) -> dict:
    """One row the system worked out: the rule's id (or the item's id), its title (or name), the standing in the words
    of the agent's marks, the sentence the reply gives whole, the record it comes from, and the facts it turns on."""
    return {"item": item, "title": title, "standing": standing, "sentence": sentence, "source": source or "-",
            "facts": facts}


def worked(day: str, facts: list, measures: list, **extra) -> dict:
    """What the system worked out for one case: the day of the review, the facts the reply opens with (label and value),
    the measures, the standing of each, and a sentence that lists the items by standing."""
    by: dict = {}
    for m in measures:
        by.setdefault(m["standing"], []).append(m["item"])
    return {"day_of_the_review": day, "facts": [{"label": k, "value": v} for k, v in facts], "measures": measures,
            "standing_by_item": {m["item"]: m["standing"] for m in measures},
            "standings_sentence": "; ".join(f"{k[0].upper()}{k[1:]}: {join(v)}" for k, v in by.items()) + "." if by
            else "Nothing was measured.", **extra}


def draft_models(name: str, marks: tuple, proposals: tuple, item_words: str):
    """The body of a save: rows (item, what the records show, source, mark), a proposal, a summary and the author."""
    mark_type = Literal[marks]  # type: ignore[valid-type]
    proposal_type = Literal[proposals]  # type: ignore[valid-type]

    def _mark(cls, value):
        return clean_choice(value, marks)

    def _proposal(cls, value):
        return clean_choice(value, proposals)

    def _shown(cls, value):
        if not visible(value):
            raise ValueError("the text is blank, with no visible character. Nothing was saved.")
        return value

    def _author_shown(cls, value):
        return _shown(cls, value) if value else value

    def _whole(cls, value):
        if isinstance(value, str) and HALF_A_PAIR.search(value):
            raise ValueError("the text holds half of a character pair, which cannot be written. Nothing was saved.")
        return value

    row = create_model(
        f"{name}Row", __base__=ForgivingModel,
        __validators__={"_mark_as_written": field_validator("mark", mode="before")(classmethod(_mark)),
                        "_text_is_shown": field_validator("item", "what_the_records_show", "source")(classmethod(_shown)),
                        "_text_is_whole": field_validator("item", "what_the_records_show", "source", "mark",
                                                          mode="before")(classmethod(_whole))},
        item=(str, Field(..., min_length=1, description=f"What the row is about: {item_words}, by its id and title.")),
        what_the_records_show=(str, Field(..., min_length=1, description="What the records show for the row, in one line, "
                                                                          "with the figures and dates as the system gave them.")),
        source=(str, Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")),
        mark=(mark_type, Field(..., description="One of: " + ", ".join(marks) + ".")),
    )
    body = create_model(
        name, __base__=ForgivingModel,
        __validators__={"_proposal_as_written": field_validator("proposal", mode="before")(classmethod(_proposal)),
                        "_author_is_shown": field_validator("drafted_by")(classmethod(_author_shown)),
                        "_text_is_whole": field_validator("proposal", "summary", "drafted_by",
                                                          mode="before")(classmethod(_whole))},
        rows=(list[row], Field(..., min_length=1, description="One row for each row of the reply's table, in order.")),
        proposal=(proposal_type, Field(..., description="One of: " + "; ".join(proposals) + ". Send the words without "
                                                                                            "the word Proposal in front.")),
        summary=(str, Field("", description="The few lines of summary. May be left empty.")),
        drafted_by=(str, Field("agent", description="Who wrote the draft. Free text. Left out or empty, it is stored as "
                                                      "agent.")),
    )
    return body


def item_of(text: str, items: list) -> str | None:
    """The item of the case a row of a draft is about, or None: the row's text starts with it, as a whole word. Where one
    item starts with another (DTT-11, and DTT-11 to DTT-13), it is the longer."""
    said = plain(text)
    return next((i for i in sorted(items, key=len, reverse=True) if re.match(re.escape(plain(i)) + WORD_ENDS, said)), None)


def repeated_item(rows: list, items: list) -> str | None:
    """The first item two rows of a draft are about, or None."""
    seen = set()
    for row in rows:
        known = item_of(row.item, items)
        if known in seen:
            return " ".join(row.item.split())
        seen.add(known)
    return None


def draft_operations(app: FastAPI, st, *, path: str, id_name: str, id_example: str, record_or_404: Callable,
                     review_of: Callable, field: str, label: str, what: str, list_op: str, save_op: str, for_whom: str, marks: tuple,
                     proposals: tuple, item_words: str, unchanged: str, model_name: str):
    """Register the two operations of a draft on one kind of record: list what is saved, and save a new version.
    review_of gives the review of a record: a row of a draft is about one of its measures."""
    from fastapi import Path as P

    body_model = draft_models(model_name, marks, proposals, item_words)
    ident = P(..., alias=id_name, description=f"The id, for example {id_example}.")

    def list_drafts(record_id: str = ident):
        r = record_or_404(record_id)
        items = writable(r.get(field, []))  # a state file may hold a draft with a text that cannot be written
        return listing(items, **{id_name: r["id"]}, sentence=(
            f"{plural(len(items), 'saved ' + what)} on {r['id']}." if items else f"No {what} is saved on {r['id']}."))

    reg(app, "get", path, list_op, f"List the {what}s saved on a record",
        f"Read every {what} saved on one record, oldest first, each with its version number, who wrote it and when, its "
        "rows (item, what the records show, source, mark), its proposal and its summary. A saved draft is a proposal for "
        f"the {for_whom}, not a decision. With none saved the list is empty and a sentence says so. An id the system does "
        "not hold answers 404 with the id written out. It reads only.")(list_drafts)

    def save_draft(body: body_model, record_id: str = ident):  # type: ignore[valid-type]
        r = record_or_404(record_id)
        items = [m["item"] for m in review_of(r)["added_by_the_company"]["measures"]]
        other = next((" ".join(x.item.split()) for x in body.rows if item_of(x.item, items) is None), None)
        if other:
            raise HTTPException(422, f'The draft has a row for "{other[:80]}", which is not an item of the review of '
                                     f"{r['id']}: its items are {join(items)}. Nothing was saved.")
        twice = repeated_item(body.rows, items)
        if twice:
            raise HTTPException(422, f'The draft has more than one row for "{twice[:80]}", and one row is asked for each '
                                     "row of the table. Nothing was saved.")
        v = st.add_draft(r, field, {id_name: r["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", id_name: r["id"], "draft": v,
                "message": f"{what[0].upper()}{what[1:]} version {v['version']} is saved on {r['id']} as a draft. {unchanged}"}

    reg(app, "post", path, save_op, f"Save a {what} for the {for_whom} (draft)",
        f"Save a {what} of one record: one row for each row of the table, each with what the records show, the source and "
        "a mark (" + ", ".join(marks) + "), then the proposal (" + "; ".join(proposals) + ") and an optional summary. This "
        "is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing "
        f"else: {unchanged[0].lower()}{unchanged[1:]} Refused with 422, and nothing saved, when a mark or the proposal is "
        "not one of the words above, no row is sent, a row is about no item of the record's review, two rows are about the "
        "same item, an item, what the records show, a source or the author is blank, or a text holds half of a character "
        "pair. An id the system does not hold answers 404 and nothing is saved.")(save_draft)
    return body_model


def parts_of(system: str) -> list:
    """The parts of a system, found by file name: systems/<system>_<part>.py, in name order, each a module with
    install(app, ctx). A module of that name without install (a helper) is passed over."""
    package = importlib.import_module(__package__)
    names = sorted(m.name for m in pkgutil.iter_modules(package.__path__) if m.name.startswith(system + "_"))
    modules = [importlib.import_module(f"{package.__name__}.{name}") for name in names]
    return [m for m in modules if hasattr(m, "install")]
