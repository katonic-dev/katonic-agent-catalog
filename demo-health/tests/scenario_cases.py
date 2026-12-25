"""The case ids each built system must show on SCENARIOS.md. Each system adds its own in scenario_cases_<system>.py."""

import scenario_cases_access
import scenario_cases_inpatient
import scenario_cases_quality
import scenario_cases_revenue

CASES: list[str] = [
    # group 1: patient access and flow
    "REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106", "REF-6199",
    "WLE-6301", "WLE-6302", "WLE-6303", "WLE-6304", "WLE-6305", "WLE-6306", "WLE-6307", "WLE-6308", "WLE-6309",
    "WLE-6320", "WLE-6321", "WLE-6322", "WLE-6399",
    "ENC-7101", "ENC-7102", "ENC-7103", "ENC-7104", "ENC-7105", "ENC-7106", "ENC-7199",
    "CAP-2026-11-30", "CAP-2026-11-29", "CAP-2026-11-28", "CAP-2026-11-27", "CAP-2026-12-01",
    "THL-4101", "THL-4102", "THL-4103", "THL-4104", "THL-4105", "THL-4199",
    "MRC-5101", "MRC-5102", "MRC-5103", "MRC-5104", "MRC-5105", "MRC-5199",
    "OPA-7301", "OPA-7304", "OPA-7305", "OPA-7306", "OPA-7307", "OPA-7309", "OPA-7310", "OPA-7312", "OPA-7313",
    "RS-1", "RS-2", "RS-3", "RS-4",
    "NSH-7401", "NSH-7402", "NSH-7403", "NSH-7404", "NSH-7405", "NSH-7406", "NSH-7407", "NSH-7408", "NSH-7499",
    # group 2: revenue cycle
    "PA-8101", "PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8199",
    "CLM-8201", "CLM-8202", "CLM-8203", "CLM-8204", "CLM-8205", "CLM-8299",
    "CQ-8401", "CQ-8402", "CQ-8403", "CQ-8404", "CQ-8405", "CQ-8499",
    "BIL-8501", "BIL-8502", "BIL-8503", "BIL-8504", "BIL-8505", "BIL-8599",
    # group 3: quality and compliance
    "INC-9101", "INC-9102", "INC-9103", "INC-9104", "INC-9105", "INC-9199",
    "AUD-9201", "AUD-9202", "AUD-9203", "AUD-9204", "AUD-9205", "AUD-9299",
    "CRD-9301", "CRD-9302", "CRD-9303", "CRD-9304", "CRD-9305", "CRD-9399",
    "GS-2", "GS-5", "GS-6", "GS-8", "GS-10", "GS-11", "GS-12", "GS-20", "GS-21", "GS-28", "GS-30", "GS-31", "GS-33",
    "CH-1", "CH-2", "CH-3", "CH-4", "CH-5", "CMP-9401", "CMP-9402", "CMP-9403", "CMP-9404", "CMP-9405", "CMP-9499",
    "MD-1", "MD-2", "MD-3", "MD-4", "RCL-7701", "RCL-7702", "RCL-7703", "RCL-7704", "RCL-7799",
    # who decides
    "AU-1", "AU-17", "STF-9901", "STF-9908",
]
for part in (scenario_cases_access, scenario_cases_inpatient, scenario_cases_revenue, scenario_cases_quality):
    CASES += part.CASES

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-patient-access-and-flow.md", "02-revenue-cycle.md", "03-quality-and-compliance.md"]
