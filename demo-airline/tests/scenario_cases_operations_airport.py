"""The case ids SCENARIOS.md must show for the changes of the operations and airport systems: the ids of the rules and the records
those changes write."""

CASES: list[str] = [
    # the cargo move and the arrival of a cargo enquiry
    "CGR-1", "CGR-2", "CGR-3", "CGR-4", "CGB-4212", "CGB-4213", "CGB-4214", "CQE-5370", "CQE-5371",
    # the decision on a schedule change request
    "SCR-1", "SCR-2",
    "Slot and Schedule Change Review gives a decided request the same proposal as before the decision",
    "The answer to whether the request is decided is in the field `decision` of the read",
    # the credit notes to tenants and the arrival of a tenant invoice
    "CNA-1", "CNA-2", "CNA-3", "TCN-7901", "TBI-7170", "TBI-7171", "TBI-7172",
]
