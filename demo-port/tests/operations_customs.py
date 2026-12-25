"""Import declarations and free zone losses: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "customs": {"changes": {"file_import_declaration", "decide_stock_loss"}, "drafts": set()},
}
CASES: list[str] = ["DEC-6111", "DEC-6170", "DEC-6171", "FZM-6305", "FZM-6306", "FZM-6309", "FZM-6370", "STF-902", "STF-910"]
