"""Dangerous goods, vessel calls and dispute invoices: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "terminal": {"changes": set(), "drafts": set()},
}
CASES: list[str] = []
