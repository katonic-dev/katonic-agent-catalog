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

## Third-party risk system (system: thirdparty)

The third-party risk system: the register of third parties, each with its tier and its relationship owner. Each part an agent reads sits beside these, with its own section below.

### Third parties

| What | Ids | Notes |
|---|---|---|
| Third parties | RXV-1 to RXV-6 | RXV-1 Corvane Coil Supplies; RXV-2 Pellworth Payroll Bureau; RXV-3 Hallcombe Data Centres; RXV-4 Brindlecombe Haulage; RXV-5 Ostrey Office Cleaning; RXV-6 Quarrel Bay Galvanising |

- `get_third_party` with `RXV-1` gives Corvane Coil Supplies.
- `get_third_party` with `RXV-999` answers 404: "No third party with id RXV-999. The third parties are RXV-1 to RXV-6."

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
