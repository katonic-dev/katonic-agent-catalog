"""Duty records, delivery disputes and reefer goods: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "freight": {"changes": {"decide_duty_record", "settle_delivery_dispute", "decide_reefer_goods"}, "drafts": set()},
}
CASES: list[str] = ["DTY-7402", "DTY-7410", "POD-7310", "RFS-7770", "RFS-7771", "STF-914", "STF-915", "STF-916", "STF-917"]
