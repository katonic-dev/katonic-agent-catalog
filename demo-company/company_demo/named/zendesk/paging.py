"""The lists of the Zendesk door: the order a caller asks for, and one page of it in either style of the product.

A route puts its records into its own order and says which columns can be sorted by. sorted_as_asked gives them in the
order that was asked, and page_of cuts the page, makes the records of that page alone, and adds the paging fields.

    numbered paging   page and per_page: the answer holds count, next_page and previous_page
    cursor paging     page[size], with page[after] or page[before]: the answer holds meta and links

page[size] decides the style. Without it a cursor is not read, as in the product, and the list of calls says so.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable

from ..routes import Answer, RouteCall, cursor_for, place_of
from .shared import bad_page, past_the_search

SIZE, AFTER, BEFORE = "page[size]", "page[after]", "page[before]"
_PAGING = ("page", "per_page", SIZE, AFTER, BEFORE)


# ------------------------------------------------------------------ the style
def _styles(call: RouteCall) -> list:
    return call.record["paging"]["styles"]


def by_cursor(call: RouteCall) -> bool:
    """Whether the answer is a page of cursor paging: page[size] says so. A route that has cursor paging only, with a
    size of its own (ListTicketAudits), always answers so."""
    return SIZE in call.query or ("offset" not in _styles(call) and call.record["paging"]["default"] is not None)


def _one_style(call: RouteCall) -> None:
    """Refuse a call that asks for a page in two ways."""
    if not by_cursor(call):
        return
    mixed = [name for name in ("page", "per_page") if name in call.query]
    if mixed:
        raise bad_page(call, f"{SIZE} cannot come with {' and '.join(mixed)}. Send {SIZE} for paging by cursor, or page "
                             "and per_page for numbered pages.")
    if AFTER in call.query and BEFORE in call.query:
        raise bad_page(call, f"{AFTER} cannot come with {BEFORE}. Send one of them.")


# ------------------------------------------------------------------ the order
def ordered(records: Iterable, key: Callable[[Any], Any], ident: Callable[[Any], Any], down: bool = False) -> list:
    """The records by key. A null comes last in both directions, and equal values stand by id, ascending."""
    by_id = sorted(records, key=ident)
    held = [record for record in by_id if key(record) is not None]
    return sorted(held, key=key, reverse=down) + [record for record in by_id if key(record) is None]


def text_key(text: str | None) -> str | None:
    """A text as it is sorted: upper and lower case alike."""
    return None if text is None else text.casefold()


def sorted_as_asked(call: RouteCall, records: Iterable, columns: dict[str, Callable[[Any], Any]],
                    ident: Callable[[Any], Any], *, alone: str | None = None, falls: Iterable[str] = (),
                    turns: bool = True) -> list:
    """The records in the order that sort, or sort_by and sort_order, ask for; the order they came in without them.

    columns   what each word of sort (without its -) and of sort_by sorts by; None is a null
    ident     the id of a record, for equal values
    alone     the column that sort_order without sort_by turns. None: it turns the order the records came in
    falls     the words of sort_by that sort downwards when sort_order is left out
    turns     False: sort_order without sort_by does nothing
    """
    _one_style(call)
    query, served = call.query, call.record["query"]["properties"]
    numbered = [name for name in ("sort_by", "sort_order") if name in served]
    if "sort" in served and numbered:
        if "sort" in query and not by_cursor(call):
            raise bad_page(call, f"sort goes with paging by cursor. Send {SIZE} with it, or {' and '.join(numbered)} in its "
                                 "place.")
        wrong = [name for name in numbered if name in query]
        if wrong and by_cursor(call):
            raise bad_page(call, f"{' and '.join(wrong)} cannot come with {SIZE}. Send sort in "
                                 f"{'their' if len(wrong) > 1 else 'its'} place, or page and per_page for numbered pages.")
    if "sort" in query:
        name = query["sort"]
        return ordered(records, columns[name.removeprefix("-")], ident, name.startswith("-"))
    direction = query.get("sort_order")
    if "sort_by" in query:
        name = query["sort_by"]
        return ordered(records, columns[name], ident, direction == "desc" or (direction is None and name in falls))
    if direction == "desc" and turns:
        return ordered(records, columns[alone], ident, True) if alone else list(records)[::-1]
    return list(records)


# ------------------------------------------------------------------ the page
def page_of(call: RouteCall, records: list, wrapper: str, show: Callable[[Any], dict],
            beside: Callable[[list], dict] | None = None, more: dict | None = None, last: bool = False) -> Answer:
    """One page of a list that stands in its order.

    show     makes the product's record of one of the records
    beside   gives the side data of the records of the page, as {"users": [...]}
    more     fields of the answer that are not of paging, such as {"facets": None}
    last     True on the lists of the help centre: links holds the address of the final page as well
    """
    _one_style(call)
    if by_cursor(call):
        start, end = _by_cursor(call, len(records))
        fields, note = _cursor_fields(call, start, end, len(records), last), ""
    else:
        start, end, fields = _by_number(call, len(records))
        unread = [name for name in (AFTER, BEFORE) if name in call.query]
        note = f"The cursor in {' and '.join(unread)} was not read, because {SIZE} was missing." if unread else ""
    shown = records[start:end]
    return Answer({wrapper: [show(record) for record in shown], **(beside(shown) if beside else {}), **(more or {}), **fields},
                  reason=note)


def whole_list(wrapper: str, records: list) -> dict:
    """The answer of a list that has no paging in the reference: all of it, with the three paging fields."""
    return {wrapper: records, "count": len(records), "next_page": None, "previous_page": None}


def _address(call: RouteCall, **query) -> str:
    """This list with the same parameters and another page."""
    path = call.record["path"]
    for name, value in call.path.items():
        path = path.replace("{" + name + "}", str(value))
    return call.page_link(f"/{path}.json", **query)


def _others(call: RouteCall) -> dict:
    """In the order of the record, so that a tool, which keeps the caller's order, gives the link its route gives."""
    names = sorted(call.query, key=list(call.record["query"]["properties"]).index)
    return {name: call.query[name] for name in names if name not in _PAGING}


def _by_number(call: RouteCall, count: int) -> tuple[int, int, dict]:
    paging = call.record["paging"]
    if "offset" not in paging["styles"]:  # ListTicketFields: all in one answer
        return 0, count, {"count": count, "next_page": None, "previous_page": None}
    page, size = call.query.get("page", 1), min(call.query.get("per_page", paging["default"]), paging["max"])
    start, most = (page - 1) * size, paging.get("last") or {}
    refuse = past_the_search if most.get("status") == 422 else bad_page
    if page > most.get("page", page):
        raise refuse(call, f"page goes to {most['page']}. Narrow the list, or use {SIZE}.")
    if start >= most.get("records", start + 1):
        raise refuse(call, f"Page {page} with {size} records a page begins behind record {most['records']:,}, the last one "
                           "that numbered pages reach.")
    same = {**_others(call), **({"per_page": call.query["per_page"]} if "per_page" in call.query else {})}
    return start, start + size, {
        "count": count, "next_page": _address(call, **same, page=page + 1) if start + size < count else None,
        "previous_page": _address(call, **same, page=page - 1) if page > 1 else None}


def _by_cursor(call: RouteCall, count: int) -> tuple[int, int]:
    size = call.query.get(SIZE, call.record["paging"]["default"])
    if BEFORE in call.query:
        end = min(place_of(call, call.query[BEFORE]), count)
        return max(0, end - size), end
    start = min(place_of(call, call.query[AFTER]), count) if AFTER in call.query else 0
    return start, min(start + size, count)


def _cursor_fields(call: RouteCall, start: int, end: int, count: int, last: bool) -> dict:
    size = call.query.get(SIZE, call.record["paging"]["default"])
    same = {**_others(call), **({SIZE: size} if SIZE in call.query else {})}
    after, before = cursor_for(call, end), cursor_for(call, start)
    follows = _address(call, **same, **{AFTER: after}) if end < count else None
    stands_before = _address(call, **same, **{BEFORE: before}) if start > 0 else None
    empty = start == end
    after, before = None if empty else after, None if empty else before
    if call.record["paging"].get("answer_fields"):  # ListTicketAudits: four fields at the top, no meta and no links
        return {"after_url": follows, "after_cursor": after, "before_url": stands_before, "before_cursor": before}
    # has_more speaks of the way the caller goes: a page asked with page[before] says whether records stand before it
    more = start > 0 if BEFORE in call.query else end < count
    links = {"next": None if empty else follows, "prev": None if empty else stands_before}
    if last:
        final = max(0, (count - 1) // size * size)
        links["last"] = _address(call, **same, **{AFTER: cursor_for(call, final)}) if count else None
    return {"meta": {"has_more": more, "after_cursor": after, "before_cursor": before}, "links": links}
