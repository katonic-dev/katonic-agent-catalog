"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = (
    # group 1: outage and field operations
    [f"OUT-700{n}" for n in range(1, 10)] + ["OUT-7099"]
    + [f"SWP-800{n}" for n in range(1, 5)] + ["SWP-8099"]
    + [f"WO-900{n}" for n in range(1, 6)] + ["WO-9010", "WO-9099"]
    + ["REC-1211", "TS-701", "UP-4105", "UP-4117", "UP-4112", "UP-4121"]
    # group 2: customer care and billing
    + [f"BIL-510{n}" for n in range(1, 5)] + ["BIL-5199"]
    + ["RXB-611", "RX-6101", "RX-6102", "RX-6103", "RX-6104", "RXB-613", "RX-6107", "RX-6108", "RXB-619"]
    + [f"PAR-710{n}" for n in range(1, 5)] + ["PAR-7199"]
    + ["TS-2", "TS-3", "TS-4", "TS-9", "TS-10", "TS-13", "MEV-5551", "ACC-3005"]
    # group 3: assets and compliance
    + ["INS-311", "INS-312", "INS-319", "REL-301", "REL-302", "REL-309"] + [f"NC-810{n}" for n in range(1, 6)] + ["NC-8199"]
    # new agents of the utilities pack
    + [f"CPX-110{n}" for n in range(1, 5)] + ["CPX-1199"]
    + [f"DCN-410{n}" for n in range(1, 6)] + ["DCN-4199"]
    + [f"SMB-710{n}" for n in range(1, 5)] + ["SMB-7199"]
    + [f"PRQ-510{n}" for n in range(1, 5)] + ["PRQ-5199"]
    + [f"WBL-260{n}" for n in range(7, 10)] + ["WBL-2610"]
    + [f"VGP-210{n}" for n in range(1, 5)] + ["VGP-2199"]
    # arrivals and records a member of staff decides on
    + ["SWP-8051", "SWP-8052", "SWP-8053", "WO-9052", "WO-9053", "WO-9062", "NC-8153", "NC-8156", "BIL-5162", "ACC-3011", "ACC-3012"]
    + [f"PAR-715{n}" for n in range(1, 5)]
)

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-outage-and-field.md", "02-customer-care-and-billing.md", "03-assets-and-compliance.md"]
