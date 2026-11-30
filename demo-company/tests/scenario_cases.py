"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = [
    # finance group 1, payables (finance/spec/01-payables.md)
    'INV-7301', 'INV-7302', 'INV-7303', 'INV-7304', 'INV-7305', 'INV-7306', 'INV-7399',
    'BCR-7401', 'BCR-7402', 'BCR-7403', 'BCR-7404', 'BCR-7405', 'BCR-7499', 'EXP-7501',
    'EXP-7502', 'EXP-7503', 'EXP-7504', 'EXP-7505', 'EXP-7599', 'PR-2026-12-01', 'PR-2026-12-03',
    'PR-2026-11-26', 'PR-2026-11-24', 'PR-2026-11-19',
    # finance group 2, ledger (finance/spec/02-close-and-controls.md)
    'JE-8101', 'JE-8102', 'JE-8103', 'JE-8104', 'JE-8105', 'JE-8106', 'JE-8199',
    '1010 on 27 Nov 2026', '1010 on 30 Oct 2026', '1030 on 26 Nov 2026', '1035 on 27 Nov 2026', '1015 on 27 Nov 2026',
    '1040 on 27 Nov 2026', '1030 on 27 Nov 2026', 'Account 1099',
    'IC-2026-10-12', 'IC-2026-10-13', 'IC-2026-10-23', 'IC-2026-09-13', 'IC-2026-08-12', 'IC-2026-07-13', 'IC-2026-05-13',
    'April 2026', 'November 2026', 'December 2026', 'CLK-2026-11',
    # finance group 3, receivables and the finance policy (finance/spec/03-receivables-and-planning.md)
    'CUS-601', 'CUS-602', 'CUS-603', 'CUS-604', 'CUS-605', 'CUS-699',
    'Tarnwell Distribution (ENT-2), 30 Nov 2026', 'All three entities, 30 Nov 2026', 'Tarnwell Services (ENT-3), 30 Nov 2026',
    'Tarnwell Manufacturing (ENT-1), 30 Nov 2026', 'Tarnwell Distribution (ENT-2), 23 Nov 2026', '7 Dec 2026', 'DUN-9240',
    'BUD-CC-115-2026-10', 'BUD-CC-117-2026-10', 'BUD-CC-109-2026-10', 'BUD-CC-123-2026-10', 'BUD-CC-105-2026-10',
    'BUD-CC-199-2026-10', 'FP-8', 'FP-9', 'FP-10', 'FP-12', 'FP-16', 'FP-22', 'FP-26', 'FP-28',
]

# The area files whose systems are built, as paths from the repository root (finance/spec/... or hr/spec/...).
BUILT_AREAS: list[str] = ["finance/spec/01-payables.md", "finance/spec/02-close-and-controls.md",
                         "finance/spec/03-receivables-and-planning.md"]
