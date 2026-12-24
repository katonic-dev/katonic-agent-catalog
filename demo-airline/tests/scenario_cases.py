"""The case ids SCENARIOS.md must show. Each agent adds its own, and the changes of each desk keep theirs in a file of
their own."""
from scenario_cases_crew import CASES as CREW
from scenario_cases_engineering import CASES as ENGINEERING
from scenario_cases_operations_airport import CASES as OPERATIONS_AIRPORT
from scenario_cases_passenger import CASES as PASSENGER

CASES: list[str] = [
    # the operations system
    "STN-11", "ACF-301", "LEG-4001",
    # Flight Disruption Summary
    "LEG-4101", "LEG-4102", "LEG-4103", "LEG-4104", "LEG-4105", "LEG-4199", "BKG-5114", "BKG-5131",
    # Passenger Compensation Eligibility Check
    "CMC-5101", "CMC-5102", "CMC-5103", "CMC-5104", "CMC-5105", "CMC-5106", "CMC-5107", "CMC-5199", "CPA-77012",
    # Baggage Claim Assessment
    "BGC-5201", "BGC-5202", "BGC-5203", "BGC-5204", "BGC-5205", "BGC-5206", "BGC-5299",
    # Crew Duty Time Check
    "CRM-2101", "CRM-2103", "CRM-2104", "CRM-2102", "2026-11", "2026-10", "2026-09", "2026-08", "2026-05",
    # Aircraft Defect Deferral Review
    "ACF-302", "ACF-303", "ACF-304", "ACF-305", "ACF-399", "DFR-3103", "DFR-3111", "DFR-3121", "DFR-3131", "EXT-3141-1",
    # Ground Handling Service Level Report
    "SLA-1", "SLA-2", "SLA-3",
    # Slot and Schedule Change Review
    "SCH-6101", "SCH-6102", "SCH-6103", "SCH-6104", "SCH-6105", "SCH-6199",
    # Cargo Booking Exception Review
    "CGB-4201", "CGB-4202", "CGB-4203", "CGB-4204", "CGB-4205", "CGB-4299", "LEG-4141", "LEG-4142",
    # Airport Tenant Billing Check
    "TBI-7101", "TBI-7102", "TBI-7103", "TBI-7104", "TBI-7105", "TBI-7199", "LSE-7101", "MRE-7102", "TOS-7103",
    # Safety Report Triage
    "ASR-8101", "ASR-8102", "ASR-8103", "ASR-8104", "ASR-8105", "ASR-8106", "ASR-8199", "SRT-1", "SRT-2", "SRT-3",
    # Catering Uplift Reconciliation
    "2026-11-29", "2026-11-28", "2026-11-27", "2026-11-26", "2026-11-01",
    # Aircraft Maintenance Due List
    "MPT-101", "MPT-102", "MPT-103", "MPT-104", "MPT-202", "ACF-306",
    # Turnaround Delay Review
    "TNA-6101", "TNA-6111", "TNA-6121", "TNA-6122", "TNA-6123", "TNA-6131",
    # Crew Roster Rule Check
    "2026-12", "2027-01", "2027-02", "2027-06",
    # Maintenance Work Package Draft
    "CHK-9101", "CHK-9102", "CHK-9103", "CHK-9104", "CHK-9199", "DIR-0601", "DIR-0602",
    # Flight Delay Code Review
    "2026-W48", "2026-W47", "2026-W46", "2026-W40", "DLY-7101", "DLY-7102", "DLY-7103", "DLY-7111", "DLY-7113", "DLY-7121",
    # Delayed Bag Follow-Up List
    "DBF-8101", "DBF-8102", "DBF-8103", "DBF-8104", "DBF-8105", "DBF-8111", "DBF-8112", "DBF-8121", "DBF-8131", "STN-99",
    # Crew Qualification Expiry List
    "CRM-2105", "CRM-2199",
    # Technical Log Completeness Check
    "TLG-9101", "TLG-9102", "TLG-9111", "TLG-9112", "TLG-9121", "TLG-9122", "TLG-9131", "DFR-3199",
    # Repetitive Defect Report
    "RDF-1101", "RDF-1102", "RDF-1111", "RDF-1112", "RDF-1113", "RDF-1121", "RDF-1123", "RDF-1124", "RDF-1126", "RDF-1131",
    # Fuel Uplift Reconciliation
    "FUL-5101", "FUL-5103", "FUL-5111", "FUL-5112", "FUL-5113", "FUL-5121", "FUL-5122",
    # Stand Allocation Plan Check
    "SAL-6101", "SAL-6102", "SAL-6111", "SAL-6112", "SAL-6113", "SAL-6114", "SAL-6115", "SAL-6121",
    # Slot Usage Report
    "SLS-7101", "SLS-7102", "SLS-7103", "SLS-7111", "SLS-7112", "SLS-7121", "SLS-7122", "STN-16",
    # Safety Occurrence Trend Report
    "2026-10", "2026-09", "2026-08", "2026-05",
    # Ground Damage Event Review
    "GDM-4101", "GDM-4102", "GDM-4103", "GDM-4104", "GDM-4111", "GDM-4121", "GDM-4122", "GDM-4123",
    # Disruption Recovery Options Brief
    "LEG-4141", "LEG-4142", "LEG-4143", "LEG-4144", "LEG-4145", "LEG-4199", "ACF-304", "ACF-305",
    # Passenger Rebooking Options Draft
    "LEG-4151", "LEG-4152", "LEG-4153", "LEG-4161", "LEG-4162", "LEG-4163", "LEG-4164", "BKG-5181", "BKG-5183", "BKG-5184", "BKG-5191", "BKG-5195",
    # Airworthiness Directive Applicability Pack
    "DIR-0603", "DIR-0604",
    # Air Cargo Quote Draft
    "CQE-5301", "CQE-5302", "CQE-5303", "CGB-4221",
    # Passenger Policy Q&A
    "PSP-3", "PSP-6", "PSP-8", "PSP-14", "PSP-16", "PSP-17", "PSP-19", "PSP-26", "PSP-27", "PSP-31",
    # the changes made by named staff
    *PASSENGER, *ENGINEERING, *CREW, *OPERATIONS_AIRPORT,
]
