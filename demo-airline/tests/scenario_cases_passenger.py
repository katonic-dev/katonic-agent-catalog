"""The case ids SCENARIOS.md must show for the changes of the passenger system: the ids of the rules and the records
those changes write."""

CASES: list[str] = [
    "PDA-1", "PDA-2", "PDA-3", "PDA-4", "PDA-5", "PDA-6", "CMC-5170", "CMC-5173", "BGC-5270", "BGC-5271", "BGC-5272",
    "TPY-7701", "TPY-7702", "TPY-7703", "CPA-77013", "BKG-5182", "BKG-5196", "LEG-4115",
    # a decided claim keeps its proposal, and the read holds the decision
    "Baggage Claim Assessment give a decided claim the same proposal as before the decision",
    "The answer to whether the claim is decided is in the field `decision` of the read",
    # a flight with no booking left waiting
    "Passenger Rebooking Options Draft then stops with", "for LEG-4153, BKG-5195 and BKG-5196",
]
