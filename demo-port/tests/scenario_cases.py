"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = [
    # group 1, terminal: Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check,
    # Demurrage and Detention Review
    "VC-5101", "VC-5102", "VC-5103", "VC-5104", "VC-5105", "VC-5199",
    "PLAN-2026-11-30", "PLAN-2026-11-29", "PLAN-2026-11-28", "PLAN-2026-11-27", "PLAN-2026-11-26", "PLAN-2026-12-01",
    "DGD-5201", "DGD-5202", "DGD-5203", "DGD-5204", "DGD-5205", "DGD-5299",
    "DND-5301", "DND-5302", "DND-5303", "DND-5304", "DND-5399",
    # group 1, registry
    "PTY-1101", "PTY-1140", "PTY-1199", "VSL-215", "BER-36", "WHS-41", "QMILV", "DRV-620", "VEH-720",
    # group 2, customs: Import Declaration Check, Shipment Document Discrepancy Review, Free Zone Stock Reconciliation,
    # Customer Shipment Q&A (the guide), and the register additions
    "DEC-6101", "DEC-6102", "DEC-6103", "DEC-6104", "DEC-6105", "DEC-6199",
    "DOC-6201", "DOC-6202", "DOC-6203", "DOC-6204", "DOC-6299",
    "November 2026", "October 2026", "September 2026", "December 2026", "FZM-6399",
    "CG-6", "CG-7", "CG-9", "CG-11", "CG-13", "CG-15", "CG-16", "CG-18", "CG-22", "ILVU 620178 0", "DND-5302",
    "PTY-1150", "PTY-1169", "TH-G770",
]

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-port-and-terminal.md", "02-customs-and-trade.md"]
