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
    # HR group 1, people: hiring and onboarding (hr/spec/01-hiring-and-onboarding.md)
    'REQ-5101', 'REQ-5102', 'REQ-5103', 'REQ-5104', 'REQ-5105', 'REQ-5199', 'CAN-5201', 'CAN-5202', 'CAN-5203',
    'CAN-5204', 'CAN-5205', 'CAN-5206', 'CAN-5299', 'OFR-5301', 'OFR-5302', 'OFR-5303', 'OFR-5304', 'OFR-5305',
    'OFR-5399', 'ONB-5401', 'ONB-5402', 'ONB-5403', 'ONB-5404', 'ONB-5405', 'ONB-5499',
    # HR group 3, people: employee relations and the handbook (hr/spec/03-employee-relations.md)
    'GRV-5801', 'GRV-5802', 'GRV-5803', 'GRV-5804', 'GRV-5805', 'GRV-5806', 'GRV-5899', 'PRB-5701', 'PRB-5702',
    'PRB-5703', 'PRB-5704', 'PRB-5705', 'PRB-5799', 'LVR-5901', 'LVR-5902', 'LVR-5903', 'LVR-5904', 'LVR-5905',
    'LVR-5999', 'HB-3', 'HB-5', 'HB-7', 'HB-9', 'HB-14', 'HB-18', 'HB-19', 'HB-24', 'HB-25',
    # HR group 2, people (leave and time) and payroll (hr/spec/02-pay-and-time.md)
    'LV-5501', 'LV-5502', 'LV-5503', 'LV-5504', 'LV-5505', 'LV-5599', 'PCH-6101', 'PCH-6102', 'PCH-6103', 'PCH-6104',
    'PCH-6105', 'PCH-6199', 'TS-5601', 'TS-5602', 'TS-5603', 'TS-5604', 'TS-5605', 'TS-5606', 'TS-5607', 'TS-5615',
    'TS-5616', 'TS-5617', 'TS-5699', 'VPR-6201', 'VPR-6202', 'VPR-6203', 'VPR-6204', 'VPR-6205', 'VPR-6206', 'VPR-6207',
    'VPR-6220', 'VPR-6230', 'VPR-6241', 'VPR-6299', '16 Nov 2026', '9 Nov 2026', '2 Nov 2026', '30 Nov 2026',
    # procurement group 1, procurement: requisitions and sourcing (procurement/spec/01-requisitions-and-sourcing.md)
    'PRQ-7601', 'PRQ-7602', 'PRQ-7603', 'PRQ-7604', 'PRQ-7605', 'PRQ-7699', 'RFQ-7701', 'RFQ-7702', 'RFQ-7703',
    'RFQ-7704', 'RFQ-7705', 'RFQ-7706', 'RFQ-7799', 'SSR-7901', 'SSR-7902', 'SSR-7903', 'SSR-7904', 'SSR-7905',
    'SSR-7906', 'SSR-7999', 'POC-8001', 'POC-8002', 'POC-8003', 'POC-8004', 'POC-8005', 'POC-8006', 'POC-8099',
    # procurement group 2, procurement: the supplier desk (procurement/spec/02-suppliers.md)
    'SOB-8201', 'SOB-8202', 'SOB-8203', 'SOB-8204', 'SOB-8205', 'SOB-8299', 'SCO-VEN-504-2026-Q3', 'SCO-VEN-507-2026-Q3',
    'SCO-VEN-511-2026-Q3', 'SCO-VEN-537-2026-Q3', 'SCO-VEN-512-2026-Q3', 'SCO-VEN-501-2026-Q3', 'SCO-VEN-599-2026-Q3',
    'VEN-504', 'VEN-520', 'VEN-503', 'VEN-501', 'VEN-507', 'VEN-511', 'VEN-599', 'VEN-525, November 2026',
    'VEN-538, November 2026', 'VEN-540, November 2026', 'VEN-537, November 2026', 'VEN-518, November 2026',
    'VEN-512, November 2026',
    # procurement group 3, procurement: the contracts desk and the procurement policy (procurement/spec/03-contracts.md)
    'CTR-8601', 'CTR-8602', 'CTR-8603', 'CTR-8604', 'CTR-8605', 'CTR-8606', 'CTR-8699', 'CC-113, October 2026',
    'CC-115, October 2026', 'CC-114, October 2026', 'CC-125, October 2026', 'CC-126, October 2026',
    'CC-199, October 2026', 'CTR-8650', 'CTR-8651', 'CTR-8652', 'CTR-8653', 'CTR-8654', 'CTR-8655', 'PP-2', 'PP-8',
    'PP-12', 'PP-16', 'PP-17', 'PP-27', 'PP-32',
    # legal group 1, legal: the legal contracts desk (legal/spec/01-contracts.md)
    'NDA-9601', 'NDA-9602', 'NDA-9603', 'NDA-9604', 'NDA-9605', 'NDA-9606', 'NDA-9607', 'NDA-9699', 'MKP-9701',
    'MKP-9702', 'MKP-9703', 'MKP-9704', 'MKP-9705', 'MKP-9706', 'MKP-9749', 'SIG-9801', 'SIG-9802', 'SIG-9803',
    'SIG-9804', 'SIG-9805', 'SIG-9806', 'SIG-9807', 'SIG-9849', 'AGR-9761', 'CTR-8603', 'AGR-9762', 'AGR-9763',
    'CTR-8605', 'AGR-9764', 'AGR-9751', 'AGR-9799',
    # legal group 2, legal: the matters desk (legal/spec/02-matters.md)
    'MAT-4401', 'MAT-4402', 'MAT-4403', 'MAT-4404', 'MAT-4405', 'MAT-4406', 'MAT-4411', 'MAT-4499', 'PRV-4501',
    'PRV-4502', 'PRV-4503', 'PRV-4504', 'PRV-4505', 'PRV-4506', 'PRV-4599', 'OCI-4601', 'OCI-4602', 'OCI-4603',
    'OCI-4604', 'OCI-4605', 'OCI-4606', 'OCI-4611', 'OCI-4621', 'OCI-4699', 'MAT-4401, October 2026',
    'MAT-4402, October 2026', 'MAT-4403, October 2026', 'MAT-4404, October 2026', 'MAT-4405, October 2026',
    'MAT-4406, October 2026', 'MAT-4402, November 2026',
    # legal group 3, legal: the legal front door desk and the legal policy (legal/spec/03-front-door.md)
    'LRQ-9501', 'LRQ-9502', 'LRQ-9503', 'LRQ-9504', 'LRQ-9505', 'LRQ-9599', 'DSR-4801', 'DSR-4802', 'DSR-4803',
    'DSR-4804', 'DSR-4805', 'DSR-4806', 'DSR-4807', 'DSR-4899', 'IPR-4901', 'IPR-4902', 'IPR-4903', 'IPR-4904',
    'IPR-4905', 'IPR-4906', 'IPR-4907', 'IPR-4999', 'LGP-2', 'LGP-6', 'LGP-9', 'LGP-10', 'LGP-25', 'LGP-27',
]

# The area files whose systems are built, as paths from the repository root (finance/spec/... or hr/spec/...).
BUILT_AREAS: list[str] = ["finance/spec/01-payables.md", "finance/spec/02-close-and-controls.md",
                         "finance/spec/03-receivables-and-planning.md", "hr/spec/01-hiring-and-onboarding.md",
                         "hr/spec/03-employee-relations.md", "hr/spec/02-pay-and-time.md",
                         "procurement/spec/01-requisitions-and-sourcing.md", "procurement/spec/02-suppliers.md",
                         "procurement/spec/03-contracts.md", "legal/spec/01-contracts.md",
                         "legal/spec/02-matters.md", "legal/spec/03-front-door.md"]
