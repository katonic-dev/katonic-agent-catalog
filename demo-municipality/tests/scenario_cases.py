"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

# Group 1: permits and licensing (registry and licensing).
CASES: list[str] = [
    # Business Licence Application Check
    "LAP-5101", "LAP-5102", "LAP-5103", "LAP-5104", "LAP-5105", "LAP-5199", "LAP-5110", "LAP-5111", "LAP-5112",
    # Building Permit Review
    "BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305", "BPA-5399", "BPA-5310", "BPA-5311", "BPA-5312",
    # Inspection Report Review
    "INR-5401", "INR-5402", "INR-5403", "INR-5499", "INR-5404", "INR-5405", "INR-5406", "INR-5421", "INR-5422",
    "FND-5501", "FND-5502", "FND-5503", "FND-5504", "FND-5505", "FND-5511", "FND-5512", "FND-5513",
    "FND-5521", "FND-5522", "FND-5523", "FND-5580", "FND-5591", "FND-5592", "INR-5470", "INR-5481", "INR-5482",
    # Licence Renewal and Lapse Check
    "LIC-5201", "LIC-5202", "LIC-5203", "LIC-5204", "LIC-5205", "LIC-5206", "LIC-5207", "LIC-5208", "LIC-5209",
    "LIC-5210", "LIC-5211", "LIC-5214", "LIC-5240", "LIC-5299", "December 2026", "January 2027",
    # The register the cases sit on
    "BUS-2101", "BUS-2104", "BUS-2108", "BUS-2111", "BUS-2115", "BUS-2121", "BUS-2122", "BUS-2123", "BUS-2124",
    "BUS-2125", "BUS-2126", "BUS-2127", "BUS-2130", "RES-3131", "RES-3141", "OWE-1501", "OWE-1503", "OWE-1505", "OWE-1510",
]

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-permits-and-licensing.md"]
