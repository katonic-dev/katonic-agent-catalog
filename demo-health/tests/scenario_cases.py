"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = [
    # group 1: patient access and flow
    "REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106", "REF-6199",
    "WLE-6301", "WLE-6302", "WLE-6303", "WLE-6304", "WLE-6305", "WLE-6306", "WLE-6307", "WLE-6308", "WLE-6309",
    "WLE-6320", "WLE-6321", "WLE-6322", "WLE-6399",
    "ENC-7101", "ENC-7102", "ENC-7103", "ENC-7104", "ENC-7105", "ENC-7199",
    "CAP-2026-11-30", "CAP-2026-11-29", "CAP-2026-11-28", "CAP-2026-11-27", "CAP-2026-12-01",
    # group 2: revenue cycle
    "PA-8101", "PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8199",
    "CLM-8201", "CLM-8202", "CLM-8203", "CLM-8204", "CLM-8205", "CLM-8299",
    "CQ-8401", "CQ-8402", "CQ-8403", "CQ-8404", "CQ-8405", "CQ-8499",
    "BIL-8501", "BIL-8502", "BIL-8503", "BIL-8504", "BIL-8505", "BIL-8599",
]

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-patient-access-and-flow.md", "02-revenue-cycle.md"]
