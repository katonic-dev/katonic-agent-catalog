"""Container releases: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "terminal": {"changes": {"decide_release_request", "lift_container_hold", "record_container_charge_payment"}, "drafts": set()},
}
CASES: list[str] = ["HLD-5402", "HLD-5403", "HLD-5406", "RRQ-5470", "RRQ-5471"]
