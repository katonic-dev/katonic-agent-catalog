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
]

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-port-and-terminal.md"]
