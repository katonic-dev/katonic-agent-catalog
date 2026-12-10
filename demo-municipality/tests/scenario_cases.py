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
    "INR-5407", "INR-5408", "INR-5409", "INR-5483", "INR-5484",
    # Licence Renewal Outreach
    "LIC-5201", "LIC-5202", "LIC-5203", "LIC-5204", "LIC-5205", "LIC-5206", "LIC-5207", "LIC-5208", "LIC-5209",
    "LIC-5210", "LIC-5211", "LIC-5214", "LIC-5240", "LIC-5299", "December 2026", "January 2027",
    # The register the cases sit on
    "BUS-2101", "BUS-2104", "BUS-2108", "BUS-2111", "BUS-2115", "BUS-2121", "BUS-2122", "BUS-2123", "BUS-2124",
    "BUS-2125", "BUS-2126", "BUS-2127", "BUS-2130", "RES-3131", "RES-3141", "OWE-1501", "OWE-1503", "OWE-1505", "OWE-1510",
]

CASES += [f"PPA-{n:02d}" for n in range(1, 11)] + ["ZR-3", "ZR-5", "ZR-9", "PG-1", "PG-9"]  # Permit Pre-Application Adviser
CASES += [f"BSE-{n}" for n in range(6101, 6109)] + ["BSE-6199", "BSH-6106-2", "BSG-4", "BSG-7"]  # Business Setup Team

# Group 2: citizen services (cases and benefits).
CASES += [
    # Citizen Case Triage
    "REQ-6101", "REQ-6102", "REQ-6103", "REQ-6104", "REQ-6105", "REQ-6106", "REQ-6199", "REQ-6111", "REQ-6112", "REQ-6113",
    "REQ-6114",
    # Citizen Correspondence Reply
    "REQ-6121", "REQ-6122", "REQ-6123", "REQ-6124", "REQ-6125", "REQ-6126", "REQ-6131", "RPL-6201", "RPL-6202", "RPL-6203",
    "RPL-6221",
    # Benefit Eligibility Assessment
    "HAA-7101", "HAA-7102", "HAA-7103", "HAA-7104", "HAA-7105", "HAA-7199", "HAA-7110", "HAA-7111",
    "PAY-7201", "PAY-7202", "PAY-7203", "PAY-7205",
    # Service and Policy Q&A
    "SG-1", "SG-2", "SG-4", "SG-7", "SG-8", "SG-13", "SG-21", "SG-22", "SG-23", "SG-25", "SG-26", "SG-27",
    "PSN-4101", "PSN-4102", "PSN-4103", "PSN-4104", "PSN-4105", "PSN-4106", "PSN-4107", "REQ-6404", "REQ-6405", "SG-30",
    # Arrivals and the register
    "REQ-6170", "HAA-7170", "RES-3197", "RES-3187", "RES-3184", "RES-3181",
]

# Group 3: grants and procurement (grants, procurement, and the information requests part of cases).
CASES += [
    # Grant Application Screening
    "GAP-8101", "GAP-8102", "GAP-8103", "GAP-8104", "GAP-8105", "GAP-8199", "GAP-8106", "GAP-8110", "GAP-8111", "GAP-8112",
    "GAP-8113", "GAP-8061", "GAP-8064", "GAP-8070", "GRP-8211", "GRP-8212", "GRP-8213", "GRP-8214", "GRP-8215", "GRD-84",
    "GAP-8121", "GAP-8122", "GAP-8123", "GAP-8124", "GAP-8125", "GAD-8121-2", "GAD-8122-1", "GAD-8123-1", "GAD-8124-3", "GAD-8125-1",
    # Tender Evaluation Support
    "TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105", "TND-9199", "TND-9110", "TND-9111",
    "BID-9201", "BID-9203", "BID-9204", "BID-9205", "BID-9207", "BID-9208", "BID-9210", "BID-9213", "BID-9221", "BID-9232",
    # Supplier Due Diligence
    "BUS-2108", "BUS-2154", "BUS-2156", "BUS-2155", "BUS-2158", "BUS-2159", "BUS-2199", "DEB-91", "DEB-93", "DEB-95",
    "CON-9301", "CON-9302", "CON-9305", "CON-9310", "CON-9312", "CON-9320", "CON-9321", "DEC-455", "DEC-456",
    "BUS-2157", "BUS-2160", "BUS-2162", "BUS-2163", "BUS-2164", "BUS-2165", "DEB-97", "DEB-98", "CON-9323",
    "SDP-2154-3", "SDP-2156-4", "SDP-2157-3", "SDP-2160-2", "SDP-2163-2", "SDP-2164-4",
    # Information Request Review
    "FOI-6301", "FOI-6302", "FOI-6303", "FOI-6304", "FOI-6305", "FOI-6306", "FOI-6399", "FOI-6310", "FOI-6311",
    "DOC-6401", "DOC-6402", "DOC-6412", "DOC-6440", "DOC-6452", "DOC-6453", "DOC-6460",
    # Arrivals and the register
    "FOI-6370", "DOC-6480", "PCL-9401", "RES-3172", "RES-3174", "DEC-451", "DEC-452", "OWE-1550", "OWE-1552", "OWE-1556",
]

# The council, parking, housing, finance and records systems.
CASES += [
    # Council Meeting Paper Preparation
    "AGI-4101", "AGI-4102", "AGI-4103", "AGI-4104", "AGI-4105", "AGI-4199",
    "AGI-4106", "AGI-4107", "AGI-4108", "AGI-4109", "AGI-4110", "PPS-4106-3", "PPS-4108-2", "PPS-4110-2", "CMD-4803",
    # Parking and Fine Appeal Review
    "PAP-4201", "PAP-4202", "PAP-4203", "PAP-4204", "PAP-4205", "PAP-4206", "PAP-4299", "PCN-4251", "PCN-4255", "PMT-4271",
    "PAP-4207", "PAP-4208", "PAP-4209", "PAP-4210", "PAP-4211", "PAP-4212", "PAP-4213", "PYS-4291", "PYS-4292", "SGN-4289",
    "PMT-4274", "OFN-4259", "PHR-4259",
    # Social Housing Application Check
    "HRA-4301", "HRA-4302", "HRA-4303", "HRA-4304", "HRA-4321", "HRA-4322", "HRA-4323", "HRA-4324",
    "HRA-4325", "HRA-4326", "HRA-4327", "HRA-4328", "HRA-4399",
    # Public Consultation Summary
    "CST-4401", "CST-4402", "CST-4403", "CST-4404", "CST-4405", "CST-4406", "CST-4499", "CSR-4415", "CSR-4425",
    "CSR-4426", "CSR-4443", "CSR-4453", "CSR-4455", "CSR-4457", "CSR-4459", "CSR-4474",
    # Budget Bid Review
    "BBD-4501", "BBD-4502", "BBD-4503", "BBD-4504", "BBD-4599",
    # Records Classification and Retention
    "FSR-4601", "FSR-4602", "FSR-4603", "FSR-4604", "FSR-4605", "FSR-4606", "FSR-4607", "FSR-4608", "FSR-4699", "RCF-4623",
    "RCF-4632", "RCF-4641", "RCF-4661", "RCF-4663", "RCF-4665", "RCF-4671", "RCF-4672", "RCF-4681", "RCF-4682", "RCF-4683",
    # Legacy Record to Data
    "LGR-4701", "LGR-4702", "LGR-4703", "LGR-4704", "LGR-4705", "LGR-4706", "LGR-4707", "LGR-4708", "LGR-4709", "LGR-4799",
    "LGR-4703-P03", "LGR-4705-P03", "P/1988/0107",
]

# Code Enforcement Case File
CASES += ["ENF-5601", "ENF-5602", "ENF-5603", "ENF-5604", "ENF-5605", "ENF-5699", "ENF-5581", "ENF-5582"]

# Premises Pre-Inspection Brief
CASES += ["INB-5701", "INB-5702", "INB-5703", "INB-5704", "INB-5705", "INB-5706", "INB-5707", "INB-5799"]

# Permit Drawing Figures Extraction
CASES += ["BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305", "BPA-5399"]

# Disclosure Redaction Proposal
CASES += ["FOI-6301", "FOI-6302", "FOI-6304", "FOI-6305", "FOI-6306", "FOI-6399", "FOI-6321", "FOI-6322", "FOI-6323",
          "FOI-6324", "DOC-6531", "DOC-6532", "DOC-6541", "DOC-6542", "DOC-6551", "PUB-7311"]

# Inspection Programme Planner
CASES += ["2026-11", "2026-12", "2027-01", "2027-02", "2027-06"]

# Committee Minutes Draft
CASES += ["MTG-4601", "MTG-4602", "MTG-4603", "MTG-4604", "MTG-4605", "MTG-4606", "MTG-4607", "MTG-4699"]

# Council Complaints Annual Report
CASES += ["2025", "2024", "2023", "2026", "2019"]

# Ombudsman Enquiry Response Pack
CASES += ["OEQ-8101", "OEQ-8102", "OEQ-8103", "OEQ-8104", "OEQ-8105", "OEQ-8106", "OEQ-8107", "OEQ-8199"]
# Member enquiries as the councillor wrote them (Member Enquiry Briefing, the model-led form).
CASES += ["MEQ-86%02d" % n for n in range(1, 12)] + ["MEQ-8699", "MEQ-8591", "MCN-8654", "DIN-8685"]

# Grant Monitoring Report Review
CASES += ["GPR-8401", "GPR-8402", "GPR-8403", "GPR-8404", "GPR-8411", "GPR-8412", "GPR-8413", "GPR-8414", "GPR-8415",
          "GPR-8416", "GPR-8499"]

# Public Contract Notice Draft
CASES += ["AWD-9401", "AWD-9402", "AWD-9403", "AWD-9404", "AWD-9499"] + ["AWD-94%d" % n for n in range(11, 18)]

# Councillor Interest Agenda Check
CASES += ["AGD-4701", "AGD-4702", "AGD-4703", "AGD-4704", "AGD-4705", "AGD-4706", "AGD-4707", "AGD-4708", "AGD-4799",
          "MIR-4815", "MIR-4816", "MIR-4817", "MIR-4818", "MIR-4819", "MIR-4820", "MIR-4821", "MIR-4822", "AGP-4707-1A"]

# Licensed Premises Complaint Review
CASES += ["PLN-5901", "PLN-5902", "PLN-5903", "PLN-5904", "PLN-5999"]

# Grant Claim and Expense Check
CASES += ["GCL-85%02d" % n for n in range(1, 12)] + ["GCL-8599", "GCE-8483", "GCE-8484"]

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-permits-and-licensing.md", "02-citizen-services.md", "03-grants-and-procurement.md"]

# The inbox: messages in residents' own words (Citizen Case Triage, the model-led form).
CASES += ["MSG-7101", "MSG-7102", "MSG-7103", "MSG-7104", "MSG-7105", "MSG-7106", "MSG-7107", "MSG-7108", "MSG-7109",
          "MSG-7110", "MSG-7111", "MSG-7112", "MSG-7199"]

# The post: items as the post room and the mailboxes receive them (Inbound Post Triage, the model-led form).
CASES += ["PST-%s" % n for n in range(7301, 7320)] + ["PST-7399"]
# Review files: the file a reviewing officer reads (Case File Summary, the model-led form).
CASES += ["RVF-9401", "RVF-9402", "RVF-9403", "RVF-9404", "RVF-9405", "RVF-9406", "RVF-9499"]
# Visits: the transcript of a home visit or an interview (Visit and Case Note Draft, the model-led form).
CASES += ["VIS-73%02d" % n for n in range(1, 12)] + ["VIS-7399"]
# Notices about to be sent: plain words and the resident's language (Plain-Language and Translated Notice, the model-led
# form).
CASES += ["ONT-84%02d" % n for n in range(1, 10)] + ["ONT-8499"]
# Budget bids as written (Budget Bid Review, the model-led form).
CASES += ["BBD-%d" % n for n in range(4511, 4519)] + ["BBP-4513-3", "BBP-4517-3", "BBP-4518-1", "BBE-4386"]
# The contact centre (Contact Adviser Assist, a chat agent).
CASES += [f"CAA-{n:02d}" for n in range(1, 11)] + ["CCH-1", "CCH-3", "CCH-4", "CCH-5", "SPK-8801", "SPK-8803", "RES-3176"]
