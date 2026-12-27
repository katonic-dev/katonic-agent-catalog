"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""
from operations_held import PART_CASES

CASES: list[str] = [
    # group 1, terminal: Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check,
    # Demurrage and Detention Review
    "VC-5101", "VC-5102", "VC-5103", "VC-5104", "VC-5105", "VC-5199",
    "PLAN-2026-11-30", "PLAN-2026-11-29", "PLAN-2026-11-28", "PLAN-2026-11-27", "PLAN-2026-11-26", "PLAN-2026-12-01",
    "DGD-5201", "DGD-5202", "DGD-5203", "DGD-5204", "DGD-5205", "DGD-5299",
    "DND-5301", "DND-5302", "DND-5303", "DND-5304", "DND-5399",
    # Container Release Check
    "RRQ-5401", "RRQ-5402", "RRQ-5403", "RRQ-5404", "RRQ-5405", "RRQ-5406", "RRQ-5499",
    # Equipment Maintenance Due Check
    "EQG-5501", "EQG-5502", "EQG-5503", "EQG-5504", "EQG-5505", "EQG-5599",
    # group 1, registry
    "PTY-1101", "PTY-1140", "PTY-1199", "VSL-215", "BER-36", "WHS-41", "QMILV", "DRV-620", "VEH-720",
    # the members of staff and the decision rules
    "STF-901", "STF-917", "DA-1", "DA-14",
    # group 2, customs: Import Declaration Check, Shipment Document Discrepancy Review, Free Zone Stock Reconciliation,
    # Customer Shipment Q&A (the guide), and the register additions
    "DEC-6101", "DEC-6102", "DEC-6103", "DEC-6104", "DEC-6105", "DEC-6199",
    "DOC-6201", "DOC-6202", "DOC-6203", "DOC-6204", "DOC-6299",
    "November 2026", "October 2026", "September 2026", "December 2026", "FZM-6399",
    "CG-6", "CG-7", "CG-9", "CG-11", "CG-13", "CG-15", "CG-16", "CG-18", "CG-22", "ILVU 620178 0", "DND-5302",
    "PTY-1150", "PTY-1169", "TH-G770",
    # Customs Hold Summary
    "CSA-6401", "CSA-6402", "CSA-6403", "CSA-6404", "CSA-6405", "CSA-6499",
    # group 3, freight: Shipment Exception Triage, Carrier Invoice Audit, Proof of Delivery Dispute Review, Driver Hours and
    # Vehicle Check, and the register additions
    "SHP-7101", "SHP-7102", "SHP-7103", "SHP-7104", "SHP-7105", "SHP-7199", "SHP-7115",
    "CIN-7201", "CIN-7202", "CIN-7203", "CIN-7204", "CIN-7205", "CIN-7213", "CIN-7299",
    "POD-7301", "POD-7302", "POD-7303", "POD-7304", "POD-7305", "POD-7399",
    "DTY-7401", "DTY-7403", "DTY-7404", "DTY-7405", "DTY-7406", "DTY-7407", "DTY-7411", "DTY-7413", "DTY-7415", "DTY-7499",
    "PTY-1170", "PTY-1185", "DRV-640", "ILVU 400377 0",
    # Warehouse Cycle Count Review
    "CYC-7601", "CYC-7602", "CYC-7603", "CYC-7604", "CYC-7605", "CYC-7699",
    # Route Cost Variance Review
    "RTE-7801", "RTE-7802", "RTE-7803", "RTE-7804", "RTE-7805", "December 2026",
    # Cold Chain Excursion Review
    "RFS-7701", "RFS-7702", "RFS-7703", "RFS-7704", "RFS-7705", "RFS-7799",
] + PART_CASES

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-port-and-terminal.md", "02-customs-and-trade.md", "03-freight-and-fleet.md"]
