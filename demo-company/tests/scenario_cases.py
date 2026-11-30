"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = [
    # finance group 1, payables (finance/spec/01-payables.md)
    'INV-7301', 'INV-7302', 'INV-7303', 'INV-7304', 'INV-7305', 'INV-7306', 'INV-7399',
    'BCR-7401', 'BCR-7402', 'BCR-7403', 'BCR-7404', 'BCR-7405', 'BCR-7499', 'EXP-7501',
    'EXP-7502', 'EXP-7503', 'EXP-7504', 'EXP-7505', 'EXP-7599', 'PR-2026-12-01', 'PR-2026-12-03',
    'PR-2026-11-26', 'PR-2026-11-24', 'PR-2026-11-19',
]

# The area files whose systems are built, as paths from the repository root (finance/spec/... or hr/spec/...).
BUILT_AREAS: list[str] = ["finance/spec/01-payables.md"]
