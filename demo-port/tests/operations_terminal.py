"""Dangerous goods, vessel calls and dispute invoices: the operations that change a record, the drafts that are not a check, and the ids
the page names for them. operations_held.py joins the lists for the tests of the whole service."""

SYSTEMS: dict[str, dict[str, set[str]]] = {
    "terminal": {"changes": {"decide_dangerous_goods_declaration", "decide_vessel_call", "correct_dispute_invoice"}, "drafts": set()},
}
CASES: list[str] = ["DGD-5227", "DGD-5270", "DGD-5271", "VC-5120", "VC-5170", "VC-5172", "DND-5371", "STF-903", "STF-904", "STF-908",
                    "STF-909", "DA-10", "DA-11"]
