"""Each check the company serves: its case read, each case with the proposal its rules give, and an id not held.
Written from the agents' specs; each agent adds its row."""

CHECKS = {
    "permit_review": ("/operations/permits/%s/review", {
        "PTW-4101": "for the area authority, ready for review",
        "PTW-4102": "for the area authority, items missing before review",
        "PTW-4103": "for the area authority, items missing before review",
        "PTW-4104": "for the area authority, conflicting work to resolve",
        "PTW-4105": "for the area authority, items missing before review",
        "PTW-4106": "for the area authority, the rules are silent",
    }, "PTW-4199"),
    "integrity_check": ("/integrity/assets/%s/integrity", {
        "AST-2201": "for the integrity engineer, nothing overdue or failed",
        "AST-2202": "for the integrity engineer, overdue or missing items to schedule",
        "AST-2204": "for the integrity engineer, failed items to assess",
        "AST-2207": "for the integrity engineer, nothing overdue or failed",
        "AST-2206": "for the integrity engineer, the programme is silent",
    }, "AST-2299"),
    "change_review": ("/operations/changes/%s/review", {
        "MOC-3101": "for the change authority, ready for decision",
        "MOC-3102": "for the change authority, items missing before decision",
        "MOC-3103": "for the change authority, items missing before decision",
        "MOC-3104": "for the change authority, items missing before decision",
        "MOC-3105": "for the change authority, the procedure is silent",
    }, "MOC-3199"),
    "allocation_reconciliation": ("/hydrocarbons/allocations/%s/reconciliation", {
        "2026-10": "for the hydrocarbon accountant, within tolerance",
        "2026-09": "for the hydrocarbon accountant, differences over tolerance to investigate",
        "2026-08": "for the hydrocarbon accountant, differences over tolerance to investigate",
        "2026-07": "for the hydrocarbon accountant, the allocation rules are silent",
    }, "2026-11"),
    "billing_check": ("/hydrocarbons/billings/%s/check", {
        "JIB-5101": "for the joint venture accountant, nothing to query",
        "JIB-5102": "for the joint venture accountant, charges to query with the operator",
        "JIB-5103": "for the joint venture accountant, charges to query with the operator",
        "JIB-5104": "for the joint venture accountant, the operating agreement is silent",
    }, "JIB-5199"),
    "prequalification_check": ("/hse/prequalification/%s/check", {
        "PQ-6101": "for the contractor HSE adviser, ready for review",
        "PQ-6102": "for the contractor HSE adviser, items expired, missing or failed",
        "PQ-6103": "for the contractor HSE adviser, items expired, missing or failed",
        "PQ-6104": "for the contractor HSE adviser, the requirements are silent",
    }, "PQ-6199"),
    "scope_review": ("/integrity/shutdowns/%s/scope-review", {
        "TAR-7101": "for the shutdown manager, scope in line with the rules",
        "TAR-7102": "for the shutdown manager, items to challenge",
        "TAR-7103": "for the shutdown manager, items to challenge",
        "TAR-7104": "for the shutdown manager, the scope rules are silent",
    }, "TAR-7199"),
    "emissions_return": ("/hydrocarbons/emissions/%s/return", {
        "2026-10": "for the environmental adviser, return ready to review",
        "2026-09": "for the environmental adviser, records missing before the return",
        "2026-08": "for the environmental adviser, a flaring limit exceeded to report",
        "2026-07": "for the environmental adviser, the return rules are silent",
    }, "2026-11"),
    "investigation_summary": ("/hse/incidents/%s/summary", {
        "IR-9101": "for the investigation lead, ready to review",
        "IR-9102": "for the investigation lead, open points to close",
        "IR-9103": "for the investigation lead, statements disagree",
        "IR-9104": "for the investigation lead, open points to close",
        "IR-9105": "for the investigation lead, the classification is silent",
    }, "IR-9199"),
    "site_reconciliation": ("/retail/reconciliations/%s/check", {
        "FRS-8101": "for the area manager, ready to review",
        "FRS-8102": "for the area manager, points to look into",
        "FRS-8103": "for the area manager, points to look into",
        "FRS-8104": "for the area manager, the wet stock rules are silent",
    }, "FRS-8199"),
    "nomination_check": ("/hydrocarbons/nominations/%s/check", {
        "NOM-5501": "for the lifting coordinator, in line with entitlement and schedule",
        "NOM-5502": "for the lifting coordinator, points that do not agree",
        "NOM-5503": "for the lifting coordinator, points that do not agree",
        "NOM-5504": "for the lifting coordinator, the lifting agreement is silent",
    }, "NOM-5599"),
    "variance_report": ("/hydrocarbons/daily-reports/%s/variance", {
        "DPR-1101": "for the production engineer, every well on target",
        "DPR-1102": "for the production engineer, wells off target to look into",
        "DPR-1103": "for the production engineer, wells off target to look into",
        "DPR-1104": "for the production engineer, the variance rules are silent",
    }, "DPR-1199"),
    "override_review": ("/operations/override-registers/%s/review", {
        "SOR-1201": "for the area authority, every override in order",
        "SOR-1202": "for the area authority, overrides to act on",
        "SOR-1203": "for the area authority, overrides to act on",
        "SOR-1204": "for the area authority, the override rules are silent",
    }, "SOR-1299"),
    "replenishment_proposal": ("/retail/stock-positions/%s/replenishment", {
        "TSP-8501": "for the supply planner, no order needed",
        "TSP-8502": "for the supply planner, orders to place",
        "TSP-8503": "for the supply planner, a booked delivery to check",
        "TSP-8504": "for the supply planner, the replenishment rules are silent",
    }, "TSP-8599"),
    "shift_handover": ("/operations/shift-logs/%s/handover", {
        "SHL-1301": "for the incoming supervisor, everything carried over in order",
        "SHL-1302": "for the incoming supervisor, items to act on at the start of the shift",
        "SHL-1303": "for the incoming supervisor, items to act on at the start of the shift",
        "SHL-1304": "for the incoming supervisor, the handover rules are silent",
    }, "SHL-1399"),
    "backlog_report": ("/integrity/backlog-reports/%s/hours", {
        "SBL-1401": "for the maintenance manager, overdue safety-critical work to respond to",
        "SBL-1402": "for the maintenance manager, no safety-critical work overdue",
        "SBL-1403": "for the maintenance manager, no safety-critical work overdue",
        "SBL-1404": "for the maintenance manager, the backlog rules are silent",
    }, "SBL-1499"),
    "deferment_report": ("/hydrocarbons/deferments/%s/report", {
        "2026-10": "for the production manager, figures ready to accept",
        "2026-09": "for the production manager, figures ready to accept",
        "2026-08": "for the production manager, deferment the loss records do not explain",
        "2026-07": "for the production manager, the deferment rules are silent",
    }, "2026-11"),
    "test_validation": ("/hydrocarbons/well-tests/%s/validation", {
        "WTR-1203": "for the production engineer, valid for allocation",
        "WTR-1204": "for the production engineer, not valid for allocation",
        "WTR-1206": "for the production engineer, a change to query before use",
        "WTR-1207": "for the production engineer, the test rules are silent",
        "WTR-1208": "for the production engineer, not valid for allocation",
    }, "WTR-1299"),
}
