"""Carrier invoices: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "freight": {"changes": {"decide_carrier_invoice", "pay_carrier_invoice"}, "drafts": {"save_carrier_query"}},
}
CASES: list[str] = ["CIN-7270", "CIN-7271", "CIN-7272"]
