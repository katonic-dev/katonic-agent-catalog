# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, regulator, law, obligation, policy, risk, control, test, finding, incident, third party, declaration, audit, AI system and record below.

This page lists every case the simulated company's risk and compliance systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [compliance](#compliance-system-system-compliance), [risk](#risk-system-system-risk), [controls](#control-testing-system-system-controls), [thirdparty](#third-party-risk-system-system-thirdparty), [audit](#internal-audit-system-system-audit), [privacy](#privacy-and-ai-governance-system-system-privacy).

## Compliance system (system: compliance)

The compliance system: the business lines of the company's profile, each with its entity and its owner. Each part an agent reads sits beside these, with its own section below.

### Business lines

| What | Ids | Notes |
|---|---|---|
| Business lines | RXB-1 to RXB-4 | RXB-1 Metal fittings manufacturing; RXB-2 Warehousing and road delivery; RXB-3 Installation and field maintenance; RXB-4 Trade sales and key accounts |

- `get_business_line` with `RXB-1` gives Metal fittings manufacturing.
- `get_business_line` with `RXB-999` answers 404: "No business line with id RXB-999. The business lines are RXB-1 to RXB-4."

## Risk system (system: risk)

The risk system: the risk units of the company, each with its department and its head. Each part an agent reads sits beside these, with its own section below.

### Risk units

| What | Ids | Notes |
|---|---|---|
| Risk units | RXU-1 to RXU-6 | RXU-1 Production; RXU-2 Warehouse and transport; RXU-3 Installation; RXU-4 Finance; RXU-5 Procurement; RXU-6 Information technology |

- `get_risk_unit` with `RXU-1` gives Production.
- `get_risk_unit` with `RXU-999` answers 404: "No risk unit with id RXU-999. The risk units are RXU-1 to RXU-6."

## Control testing system (system: controls)

The control testing system: the control library, each control with its owner and how often it runs. Each part an agent reads sits beside these, with its own section below.

### Controls

| What | Ids | Notes |
|---|---|---|
| Controls | RXC-1 to RXC-12 | RXC-1 Three-way match before a supplier invoice is paid; RXC-2 Call-back before a supplier's bank details change; RXC-3 Quarterly access review of the finance system; RXC-4 Monthly bank reconciliation; RXC-5 Second approval of a journal over the limit; RXC-6 Leaver's accounts disabled by the last working day; RXC-7 Final inspection before a batch is dispatched; RXC-8 Forklift licences checked; RXC-9 Restore test of the finance system backup; RXC-10 Price change approved before it takes effect; RXC-11 Due diligence before a new supplier's first order; RXC-12 Payroll changes checked by a second person |

- `get_control` with `RXC-1` gives Three-way match before a supplier invoice is paid.
- `get_control` with `RXC-999` answers 404: "No control with id RXC-999. The controls are RXC-1 to RXC-12."

### Evidence rounds

Before a control is tested, the control tester asks its owner for the evidence the test script lists, by a due date. The test calendar keeps each test of a control with the period it covers, its items and their due date; the evidence store keeps each file an owner gives, with the test it was given for. An evidence round groups the requests of the controls due for testing. The cases are RXQ-1101 to RXQ-1105, with the tests RXT-89 and RXT-101 to RXT-109 and the files RXE-1 to RXE-10. Control Evidence Request Tracker works here.

`get_evidence_round_review` gives the whole case in one call, with one measure for each control under `added_by_the_company`. `get_evidence_request_rules` gives the rules. `list_test_calendar` lists the tests with what each asks for, and `list_evidence_store` the files that have arrived.

#### Control Evidence Request Tracker

Table heading `Draft evidence request tracker. For the control tester. Not sent.`, columns `| # | Control | What the records show | Source | Mark |`, one row for each control. Marks: `all arrived`, `awaiting`, `remind`, `rules silent`. Proposals, the first that applies: `for the controls testing lead, the rules do not cover a test`; `for the control tester, check the reminder drafts and decide whether to send them`; `for the control tester, evidence is still to arrive before its due date`; otherwise `for the control tester, every item has arrived: accept or query each file`. Saved with `save_evidence_request_tracker` (draft); `list_evidence_request_trackers` lists the drafts. The agent's folder is [risk-compliance/agents/control-evidence-request-tracker](../risk-compliance/agents/control-evidence-request-tracker/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| RXQ-1101 | Every item arrived. | RXQ-1101 for RXT-101 (RXC-1) and RXT-102 (RXC-4), each with two items due 3 days before the review; RXE-1 to RXE-4 arrived, RXE-2 on the due date. | Every item asked for has arrived. RXC-1 all arrived: "Requested of Idris Kellaway (EMP-3003) for the test RXT-101 of the period 1 Jul 2026 to 30 Sep 2026, due 27 Nov 2026, 3 days before the review. Each of the 2 items has arrived: the listing of the invoices paid in the period (RXE-1, invoices-paid-listing.xlsx, arrived 24 Nov 2026); the match exceptions report (RXE-2, match-exceptions.pdf, arrived 27 Nov 2026). The control tester accepts or queries each file (RX-ER-4)." Proposal: `for the control tester, every item has arrived: accept or query each file`. |
| RXQ-1102 | An item overdue, and one due on the day of the review. | RXQ-1102 for RXT-103 (RXC-5), due 5 days before the review with RXE-5 arrived and the approvals not, and RXT-104 (RXC-2), due on the day of the review with nothing arrived. | RXC-5 remind: "Requested of Maren Throssell (EMP-3002) for the test RXT-103 of the period 1 Jul 2026 to 30 Sep 2026, due 25 Nov 2026, 5 days before the review. 1 of the 2 items has arrived: the list of journals over the limit (RXE-5, journals-over-limit.xlsx, arrived 20 Nov 2026). Still to arrive: the approvals of the journals sampled. Reminder draft to Maren Throssell (EMP-3002): for RXC-5 Second approval of a journal over the limit, the test RXT-103 still needs the approvals of the journals sampled, due on 25 Nov 2026; please add the item to the evidence store. Not sent." RXC-2 awaiting: "Requested of Wren Askell (EMP-3006) for the test RXT-104 of the period 1 Jul 2026 to 30 Sep 2026, due 30 Nov 2026, the day of the review, so not yet overdue. None of the 2 items has arrived. Still to arrive: the log of bank detail changes; the call-back records." Proposal: `for the control tester, check the reminder drafts and decide whether to send them`. |
| RXQ-1103 | An item still to arrive before its due date. | RXQ-1103 for RXT-105 (RXC-8) and RXT-107 (RXC-7), both due 4 days after the review; RXE-6 and RXE-7 arrived, the sign-off sheets not. | RXC-8 awaiting: "Requested of Fergus Wainhouse (EMP-3033) for the test RXT-105 of the period 1 Jul 2026 to 30 Sep 2026, due 4 Dec 2026, in 4 days. 1 of the 2 items has arrived: the forklift licence register (RXE-6, forklift-licence-register.xlsx, arrived 28 Nov 2026). Still to arrive: the monthly check sign-off sheets." RXC-7 all arrived: "Requested of Sorrel Haverly (EMP-3028) for the test RXT-107 of the period 1 Jul 2026 to 30 Sep 2026, due 4 Dec 2026, in 4 days. The 1 item has arrived: the final inspection records of the batches sampled (RXE-7, final-inspection-records.pdf, arrived 29 Nov 2026). The control tester accepts or queries each file (RX-ER-4)." Proposal: `for the control tester, evidence is still to arrive before its due date`. |
| RXQ-1104 | A test with no item to ask for. | RXQ-1104 for RXT-106 (RXC-12), whose script lists no item, and RXT-108 (RXC-3), with RXE-8 and RXE-9 arrived, RXE-9 on the day of the review. | RXC-12 rules silent: "The test RXT-106 of the period 1 Jul 2026 to 30 Sep 2026 lists no evidence item to ask Ansel Merriweather (EMP-3017) for. The rules say what is asked of an owner for each item a test lists, and say nothing of a test that lists none." To settle first: RXC-12. Proposal: `for the controls testing lead, the rules do not cover a test`. |
| RXQ-1105 | A file of another test, which does not count. | RXQ-1105 for RXT-109 (RXC-9), due 2 days before the review; the store holds RXE-10 for the same item, given for RXT-89 of the earlier period. | RXC-9 remind: "Requested of Kit Sandercock (EMP-3018) for the test RXT-109 of the period 1 Jul 2026 to 30 Sep 2026, due 28 Nov 2026, 2 days before the review. The 1 item has not arrived. Still to arrive: the restore test report. The store holds RXE-10, restore-test-report.pdf, for the same item, given for the test RXT-89 of another period; it does not count for this test (RX-ER-2). Reminder draft to Kit Sandercock (EMP-3018): for RXC-9 Restore test of the finance system backup, the test RXT-109 still needs the restore test report, due on 28 Nov 2026; please add the item to the evidence store. Not sent." Proposal: `for the control tester, check the reminder drafts and decide whether to send them`. |

- `get_evidence_round_review` with `RXQ-1199` answers 404: "No evidence round with id RXQ-1199. The control testing system holds no evidence round with that id. Nothing else was looked up and nothing was saved."

## Third-party risk system (system: thirdparty)

The third-party risk system: the register of third parties, each with its tier and its relationship owner. Each part an agent reads sits beside these, with its own section below.

### Third parties

| What | Ids | Notes |
|---|---|---|
| Third parties | RXV-1 to RXV-6 | RXV-1 Corvane Coil Supplies; RXV-2 Pellworth Payroll Bureau; RXV-3 Hallcombe Data Centres; RXV-4 Brindlecombe Haulage; RXV-5 Ostrey Office Cleaning; RXV-6 Quarrel Bay Galvanising |

- `get_third_party` with `RXV-1` gives Corvane Coil Supplies.
- `get_third_party` with `RXV-999` answers 404: "No third party with id RXV-999. The third parties are RXV-1 to RXV-6."

### Requests for a new third party

A member of staff who wants a new third party raises an intake request with the vendor, its company number, the service and its category, and the answers to the intake form. The third-party risk analyst pre-screens it before setting the tier: the inherent risk questionnaire is filled in from the request, and the vendor master and the services the third parties provide now are checked for the same vendor or the same service. The cases are RXN-2101 to RXN-2105, with the vendor master RXV-1 to RXV-6 and the services RXSV-1 to RXSV-6. Third-Party Intake Pre-Screen works here.

`get_intake_request_review` gives the whole case in one call, with one measure for each question under `added_by_the_company`. `get_intake_questions` gives the questions, the checks and the spend line. `list_current_services` lists the services the third parties provide now, and `list_third_parties` the vendor master.

#### The questions and checks of the questionnaire

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| RX-TI-1 | Personal data: Will the third party hold or see personal data of the company's staff or customers? | None. |
| RX-TI-2 | Access to the company's systems: Will the third party have access to a system of the company? | None. |
| RX-TI-3 | A critical operation: Would the company's operations stop if the service stopped? | None. |
| RX-TI-4 | Spend in a year: What does the company expect to spend with the third party in a year, and is it at or above USD 50,000? A spend of exactly USD 50,000 is at or above it. | A spend of exactly USD 50,000 a year is at or above the line. |
| RX-TI-5 | Where it is delivered from: From where will the service be delivered? | None. |
| RX-TI-6 | Subcontractors: Will the third party use subcontractors to deliver the service? | None. |
| RX-TI-7 | Already a vendor: Does the vendor master hold a third party with the same company number or the same name? A shared word in a name is not the same name. | A shared word in a name is not the same name; the same company number is a possible duplicate. |
| RX-TI-8 | Already a service: Does a third party already provide a service in the same category? | None. |

#### Third-Party Intake Pre-Screen

Table heading `Draft intake pre-screen. For the third-party risk analyst. No tier set.`, columns `| # | Question | What the records show | Source | Mark |`, one row for each question. Marks: `pre-filled`, `not answered`, `possible duplicate`, `no match`. Proposals, the first that applies: `for the third-party risk analyst, check the possible duplicate before the questionnaire goes on`; `for the third-party risk analyst, ask the requester the questions not answered`; otherwise `for the third-party risk analyst, every question is pre-filled: check the answers and set the tier`. Saved with `save_intake_prescreen` (draft); `list_intake_prescreens` lists the drafts. The agent's folder is [risk-compliance/agents/third-party-intake-pre-screen](../risk-compliance/agents/third-party-intake-pre-screen/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| RXN-2101 | Every question answered, no duplicate. | RXN-2101 from Viggo Larkspur (EMP-3036) for Saltmarsh Signage Works, company number 51120874, printing the livery of the delivery vans, USD 18,000 a year. | Every question is answered by the request, and neither the vendor nor the service is already held. RX-TI-4 pre-filled: "The request expects USD 18,000.00 a year, below the USD 50,000 of the question." Proposal: `for the third-party risk analyst, every question is pre-filled: check the answers and set the tier`. |
| RXN-2102 | The same company number under another name. | RXN-2102 from Fergus Wainhouse (EMP-3033) for Brindlecombe Freight, company number 48213307, which RXV-4 Brindlecombe Haulage holds; the category, road haulage, is that of RXSV-4. | RX-TI-7 possible duplicate: "RXV-4 Brindlecombe Haulage in the vendor master has the same company number, 48213307, as Brindlecombe Freight. It may be the same company under another name." RX-TI-8 possible duplicate: "RXSV-4, road haulage between Northgate and Ferry Row, by RXV-4 Brindlecombe Haulage, is in the same category as the request, road haulage." To settle first: RX-TI-7, RX-TI-8. Proposal: `for the third-party risk analyst, check the possible duplicate before the questionnaire goes on`. |
| RXN-2103 | A service in a category already provided. | RXN-2103 from Kit Sandercock (EMP-3018) for Kestrel Point Hosting, company number 60331492, in the category data centre hosting, which RXSV-3 is in. | RX-TI-8 possible duplicate: "RXSV-3, hosting of the finance system, by RXV-3 Hallcombe Data Centres, is in the same category as the request, data centre hosting." To settle first: RX-TI-8. Proposal: `for the third-party risk analyst, check the possible duplicate before the questionnaire goes on`. |
| RXN-2104 | Questions not answered; a spend exactly on the line. | RXN-2104 from Dorian Elsdon (EMP-3015) for Larkhollow Learning, USD 50,000 a year, with no answer on personal data or subcontractors. | RX-TI-1 not answered: "The request does not say whether the third party will hold or see personal data. The questionnaire leaves it open for Dorian Elsdon (EMP-3015) to answer." RX-TI-4 pre-filled: "The request expects USD 50,000.00 a year, exactly the USD 50,000 of the question, which counts as at or above it." RX-TI-6 not answered: "The request does not say whether the third party will use subcontractors. The questionnaire leaves it open for Dorian Elsdon (EMP-3015) to answer." Proposal: `for the third-party risk analyst, ask the requester the questions not answered`. |
| RXN-2105 | A shared word in a name, which is not a duplicate. | RXN-2105 from Imelda Garrow (EMP-3300) for Corvane Precision Tools, company number 72019953, beside RXV-1 Corvane Coil Supplies, 31877402. | Every question is answered by the request, and neither the vendor nor the service is already held. RX-TI-7 no match: "No third party in the vendor master has the company number 72019953 or the name Corvane Precision Tools. RXV-1 Corvane Coil Supplies shares a word of the name and has another company number, 31877402, so it is not the same name (RX-TI-7)." Proposal: `for the third-party risk analyst, every question is pre-filled: check the answers and set the tier`. |

- `get_intake_request_review` with `RXN-2199` answers 404: "No intake request with id RXN-2199. The third-party risk system holds no intake request with that id. Nothing else was looked up and nothing was saved."

## Internal audit system (system: audit)

The internal audit system: the audit universe, each auditable area with its owner. Each part an agent reads sits beside these, with its own section below.

### Auditable areas

| What | Ids | Notes |
|---|---|---|
| Auditable areas | RXA-1 to RXA-9 | RXA-1 Purchase to pay; RXA-2 Payroll; RXA-3 Inventory and warehouse; RXA-4 IT general controls; RXA-5 Health and safety at the plant; RXA-6 Order to cash; RXA-7 Treasury; RXA-8 Installation projects; RXA-9 Fleet and transport |

- `get_auditable_area` with `RXA-1` gives Purchase to pay.
- `get_auditable_area` with `RXA-999` answers 404: "No auditable area with id RXA-999. The auditable areas are RXA-1 to RXA-9."

## Privacy and AI governance system (system: privacy)

The privacy and AI governance system: the system inventory, each system with its owner and whether it is in use. Each part an agent reads sits beside these, with its own section below.

### Systems

| What | Ids | Notes |
|---|---|---|
| Systems | RXS-1 to RXS-8 | RXS-1 Finance and ERP system; RXS-2 Payroll and HR system; RXS-3 Customer service desk; RXS-4 Field service app; RXS-5 Warehouse management system; RXS-6 Time and attendance system; RXS-7 Sales pipeline system; RXS-8 Customer portal |

- `get_system` with `RXS-1` gives Finance and ERP system.
- `get_system` with `RXS-999` answers 404: "No system with id RXS-999. The systems are RXS-1 to RXS-8."
