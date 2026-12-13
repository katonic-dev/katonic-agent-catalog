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
    'BUD-CC-199-2026-10', 'ACW-2026-10', 'ACW-2026-09', 'ACW-2026-08', 'ACW-2026-07', 'June 2026', 'CAP-4101', 'CAP-4102', 'CAP-4103', 'CAP-4104', 'CAP-4199', 'PYI-6301', 'PYI-6311', 'PYI-6321', 'PYI-6331', 'PYI-6341', 'PYI-6399', 'CFW-2026-11-30', 'CFW-2026-11-23', 'CFW-2026-11-16', 'CFW-2026-11-09', 'TXI-6601', 'TXI-6602', 'TXI-6603', 'TXI-6605', 'TXI-6699', 'RFR-6701', 'RFR-6702', 'RFR-6703', 'RFR-6704', 'RFR-6706', 'RFR-6799', 'FP-8', 'FP-9', 'FP-10', 'FP-12', 'FP-16', 'FP-22', 'FP-26', 'FP-28',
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
    # HR, the later people checks (no area file): training
    'TRR-5701', 'TRR-5702', 'TRR-5703', 'TRR-5705', 'TRR-5706', 'TRR-5708', 'TRR-5709', 'EMP-3060', 'EMP-4299',
    'WPM-5801', 'WPM-5802', 'WPM-5803', 'WPM-5804', 'WPM-5805', 'WPM-5806', 'WPM-5807', 'WPM-5808', 'WPM-5809',
    'ABR-5901', 'ABR-5902', 'ABR-5903', 'ABR-5904', 'ABR-5905', 'ABR-5906', 'ABR-5907', 'ABR-5908', 'ABR-5909', 'ABR-5910',
    'PRN-5601', 'PRN-5602', 'PRN-5603', 'PRN-5604', 'PRN-5605', 'PRN-5699',
    'RFC-5401', 'RFC-5402', 'RFC-5403', 'RFC-5404', 'RFC-5499',
    'SBP-5501', 'SBP-5502', 'SBP-5503', 'SBP-5504', 'SBP-5505', 'SBP-5599',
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
    # sales groups 1 to 3, sales (sales/spec/01-leads-and-accounts.md, 02-deals-and-quotes.md, 03-pipeline-forecast-and-renewals.md)
    'LD-1401', 'LD-1402', 'LD-1403', 'LD-1404', 'LD-1405', 'LD-1406', 'LD-1499', 'LD-1411', 'LD-1412', 'LD-1413',
    'LD-1414', 'LD-1415', 'ACC-1201', 'ACC-1202', 'ACC-1203', 'ACC-1204', 'ACC-1205', 'ACC-1206', 'ACC-1299',
    'DR-2201', 'DR-2202', 'DR-2203', 'DR-2204', 'DR-2205', 'DR-2299', 'OPP-1501', 'OPP-1502', 'OPP-1503', 'OPP-1504',
    'OPP-1505', 'OPP-1599', 'QUO-1801', 'QUO-1802', 'QUO-1803', 'QUO-1804', 'QUO-1805', 'QUO-1806', 'QUO-1899',
    'OPP-1511', 'OPP-1512', 'OPP-1513', 'OPP-1514', 'OPP-1515', 'ORF-1901', 'ORF-1902', 'ORF-1903', 'ORF-1904',
    'ORF-1905', 'ORF-1999', 'EMP-3040', 'EMP-3041', 'EMP-3351', 'EMP-3352', 'EMP-3353', 'EMP-3399',
    'FCS-EMP-3040-2026-Q4', 'FCS-EMP-3041-2026-Q4', 'FCS-EMP-3351-2026-Q4', 'FCS-EMP-3352-2026-Q4',
    'FCS-EMP-3353-2026-Q4', 'FCS-EMP-3399-2026-Q4', 'SUB-2301', 'SUB-2302', 'SUB-2303', 'SUB-2304', 'SUB-2305',
    'SUB-2399', 'SLP-2', 'SLP-10', 'SLP-12', 'SLP-16', 'SLP-18', 'SLP-31', 'SLP-38',
    # sales part 5, proposal decks (sales/agents/customer-proposal-deck-draft)
    'OPP-1661', 'OPP-1662', 'OPP-1663', 'OPP-1664', 'OPP-1665', 'OPP-1666', 'OPP-1667', 'OPP-1689',
    # customer service groups 1 to 3, support (customer-service/spec/01-contacts.md, 02-resolutions.md, 03-quality-and-knowledge.md)
    'EML-4201', 'EML-4202', 'EML-4203', 'EML-4204', 'EML-4205', 'EML-4206', 'EML-4207', 'EML-4299', 'TKT-4101',
    'TKT-4102', 'TKT-4103', 'TKT-4104', 'TKT-4105', 'TKT-4106', 'TKT-4199', 'CUS-607', 'CUS-610', 'CUS-612', 'CUS-614',
    'CUS-619', 'CUS-699', 'CALL-4301', 'CALL-4302', 'CALL-4303', 'CALL-4304', 'CALL-4305', 'CALL-4399', 'TKT-4121',
    'TKT-4122', 'TKT-4123', 'TKT-4124', 'TKT-4125', 'TKT-4151', 'TKT-4152', 'TKT-4153', 'TKT-4154', 'TKT-4155',
    'TKT-4156', '30 Nov 2026', '23 Nov 2026', '24 Nov 2026', '25 Nov 2026', '26 Nov 2026', '27 Nov 2026', '20 Nov 2026', 'July 2026', 'June 2026', 'GWC-4851', 'GWC-4852', 'GWC-4853', 'GWC-4854', 'GWC-4855', 'GWC-4856', 'GWC-4841', 'GWC-4899', 'CNV-4901', 'CNV-4902', 'CNV-4903', 'CNV-4904', 'CNV-4905', 'CNV-4906', 'CNV-4999', 'TPS-4951', 'TPS-4952', 'TPS-4953', 'TPS-4954', 'TPS-4955', 'TPS-4999', 'HND-4961', 'HND-4962', 'HND-4963', 'HND-4964', 'HND-4965', 'HND-4999', 'CMP-4701', 'CMP-4702', 'CMP-4703', 'CMP-4704', 'CMP-4705', 'CMP-4706', 'CMP-4799',
    'RFD-4601', 'RFD-4602', 'RFD-4603', 'RFD-4604', 'RFD-4605', 'RFD-4606', 'RFD-4607', 'RFD-4699', 'CHT-4401',
    'CHT-4402', 'CHT-4403', 'CHT-4404', 'CHT-4405', 'CALL-4311', 'CALL-4312', 'CHT-4499', 'Week of 23 Nov 2026',
    'Week of 30 Nov 2026', 'October 2026', 'September 2026', 'August 2026', 'November 2026', 'KB-8', 'KB-12', 'KB-15',
    'KB-27', 'KB-30', 'KB-31',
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
    # marketing: the brand, the market, the content, the campaigns and the audience
    'BNR-7101', 'BNR-7104', 'BNR-7105', 'BNR-7106', 'BNR-7108', 'MCL-7206', 'MCL-7208', 'MCL-7213', 'MCL-7214',
    'MCL-7216', 'MCL-7218', 'MCL-7223', 'MCL-7299', 'PMS-1701', 'PMS-1709', 'MNT-7402', 'MNT-7409', 'MNT-7420',
    'MNT-7425', 'MNT-7428', 'CPT-7303', 'CPT-7399', 'RRS-7501', 'RRS-7502', 'RRS-7503', 'RRS-7504', 'RRS-7505',
    'RRS-7506', 'CLB-7604', 'CLB-7615', 'CBF-7801', 'CBF-7802', 'CBF-7803', 'CBF-7804', 'CBF-7805', 'CBF-7806',
    'CBF-7899', 'CMP-7901', 'CMP-7902', 'CMP-7903', 'CMP-7904', 'CMP-7905', 'CMP-7906', 'CMP-7907', 'CMP-7908',
    'CMP-7999', 'ASR-8002', 'SEG-8101', 'SEG-8104', 'SEG-8107', 'SEG-8199', 'CLB-7618', 'CLB-7629', 'ACC-1238',
    'ACC-1253', 'ACC-1261', 'ACC-1999',
    # marketing: the launch part and the competitive part
    'DAS-8801', 'DAS-8802', 'DAS-8803', 'DAS-8804', 'DAS-8805', 'DAS-8806', 'DAS-8807', 'DAS-8808', 'DAS-8899',
    'CRQ-8901', 'CRQ-8902', 'CRQ-8903', 'CRQ-8904', 'CRQ-8905', 'CRQ-8906', 'CRQ-8999', 'LCH-9001', 'LCH-9002',
    'LCH-9003', 'LCH-9004', 'LCH-9005', 'LCH-9099', 'PFT-9104', 'PFT-9109', 'PFT-9110', 'TQN-8601', 'TQN-8602',
    'TQN-8603', 'TQN-8604', 'TQN-8605', 'TQN-8606', 'TQN-8607', 'TQN-8608', 'TQN-8699', 'BCD-9201', 'BCD-9202',
    'BCD-9203', 'BCD-9204', 'BCD-9205', 'BCD-9299', 'CPT-7305', 'CCN-9306',
    # marketing: the channels part and the demand part
    'CMP-7901', 'CMP-7906', 'CMP-7910', 'CMP-7902', 'CMP-7999', 'ADG-9402', 'ADG-9404', 'ADG-9405', 'ADG-9406',
    'STM-9501', 'STM-9503', 'STM-9504', 'STM-9507', 'STM-9508', 'STM-9509', 'STM-9510', 'STM-9515', 'NGT-9601',
    'SAS-9701', 'SAS-9702', 'SAS-9703', 'SAS-9704', 'SAS-9705', 'SAS-9799', 'SQR-9801', 'SQR-9802', 'SQR-9803',
    'SQR-9804', 'SQR-9805', 'SQR-9806', 'SQR-9899', 'ESQ-9901', 'ESQ-9903', 'SQY-6101', 'SQY-6102', 'SQY-6103',
    'SQY-6104', 'SQY-6105', 'SQY-6106', 'SQY-6107', 'SQY-6108', 'SQY-6199', 'ACC-1266', 'ACC-1231', 'ACC-1239',
    'ACC-1238', 'ACC-1241', 'ACC-1204', 'ACC-1252', 'TAC-6299',
    # marketing: the enablement part and the reach part
    'RFP-6401', 'RFP-6402', 'RFP-6403', 'RFP-6499', 'APA-6505', 'APA-6506', 'APA-6507', 'APA-6508', 'APA-6599',
    'CSQ-6601', 'CSQ-6602', 'CSQ-6603', 'CSQ-6699', 'OCF-6801', 'OCF-6804', 'OCF-6807', 'QTN-6903', 'QTN-6904',
    'QTN-6905', 'FQR-6001', 'FQR-6002', 'FQR-6003', 'FQR-6004', 'FQR-6099', 'BQN-5903', 'BQN-5906', 'BQN-5907',
    'BQN-5913', 'MKT-1', 'MKT-2', 'MKT-3', 'MKC-5701', 'MKC-5703', 'LOC-5801', 'LOC-5802', 'LOC-5803', 'LOC-5804',
    'LOC-5805', 'LOC-5899', 'EVN-5601', 'EVN-5602', 'EVN-5603', 'EVN-5699', 'ABS-5502',
]

# The area files whose systems are built, as paths from the repository root (finance/spec/... or hr/spec/...).
BUILT_AREAS: list[str] = ["finance/spec/01-payables.md", "finance/spec/02-close-and-controls.md",
                         "finance/spec/03-receivables-and-planning.md", "hr/spec/01-hiring-and-onboarding.md",
                         "hr/spec/03-employee-relations.md", "hr/spec/02-pay-and-time.md",
                         "procurement/spec/01-requisitions-and-sourcing.md", "procurement/spec/02-suppliers.md",
                         "procurement/spec/03-contracts.md", "sales/spec/01-leads-and-accounts.md",
                         "sales/spec/02-deals-and-quotes.md", "sales/spec/03-pipeline-forecast-and-renewals.md",
                         "customer-service/spec/01-contacts.md", "customer-service/spec/02-resolutions.md",
                         "customer-service/spec/03-quality-and-knowledge.md",
                         "legal/spec/01-contracts.md", "legal/spec/02-matters.md", "legal/spec/03-front-door.md"]
