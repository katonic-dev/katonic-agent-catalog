# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, account, device, licence, ticket, change, alert, cloud resource and record below.

This page lists every case the simulated company's IT systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [servicedesk](#service-desk-system-servicedesk), [identity](#identity-and-access-system-identity), [assets](#it-assets-system-assets), [operations](#operations-system-operations), [cloud](#cloud-costs-system-cloud).

## Service desk (system: servicedesk)

The IT service management system holds the IT services the company runs, the configuration items they run on, the support groups that work tickets, the ticket categories, the priority matrix with the targets of each priority, and the IT policy ITP-1 to ITP-17 that every rule of the IT pack comes from. Each part an agent reads sits beside these, with its own section below.

### The service catalogue and the IT policy

| What | Ids | Notes |
|---|---|---|
| IT services | SVC-101 to SVC-112 | each with its tier, owner, support group and hours |
| Configuration items | CI-2001 to CI-2020 | the servers, network, applications and cloud account the services run on, each with its service and owner |
| Support groups | SDG-1 to SDG-8 | SDG-1 Service desk; SDG-2 End-user computing; SDG-3 Infrastructure; SDG-4 Network; SDG-5 Identity and access; SDG-6 Business applications; SDG-7 Cloud platform; SDG-8 Change and problem |
| Ticket categories | SDC-1 to SDC-12 | each with the support group it goes to |
| Priorities | P1 to P4 | from impact and urgency, each with its response and resolution targets |
| IT policy | ITP-1 to ITP-17 | the clauses every rule of the pack cites |

The IT staff who decide are on the copy of the register: EMP-3600 Isolde Penwarden, service desk lead; EMP-3601 Garrick Trenoweth, service desk analyst; EMP-3602 Lowenna Bassett, service desk analyst; EMP-3603 Hal Kernick, infrastructure lead; EMP-3604 Morgelyn Yeo, infrastructure engineer; EMP-3605 Treve Polsue, network engineer; EMP-3606 Ennor Cardinham, cloud engineer; EMP-3607 Bryher Lugg, change manager; EMP-3608 Talan Mennear, problem manager; EMP-3609 Nessa Trethewey, IT asset manager; EMP-3610 Austol Coad, identity administrator; EMP-3611 Elowyn Rodda, knowledge manager; EMP-3612 Pasco Hendra, cloud cost lead; EMP-3613 Rosenwyn Bolver, IT compliance lead; EMP-3614 Ythan Carne, IT finance manager; EMP-3615 Ebrel Hoskin, end-user computing engineer; EMP-3616 Dowr Penhallow, major incident manager. EMP-3018 Kit Sandercock, IT manager, heads the department, and EMP-3019 Rhian Polgrean is an IT support analyst on the service desk.

- `get_it_service` with `SVC-101` gives Email and calendar, tier 2, owned by Kit Sandercock (EMP-3018), worked by SDG-2 End-user computing.
- `get_it_service` with `SVC-199` answers 404: "No IT service with id SVC-199. The service desk holds no IT service with that id."
- `get_it_policy_clause` with `ITP-5` gives the clause on confirming a person before a reset.

## Identity and access (system: identity)

The directory and identity governance system holds every account of the company's people and what each may reach: one employee account for each person on the register who has started (USR- and the number of the person's id), the admin accounts of the IT staff who administer servers, the directory and the cloud, the groups and their members, the business systems with their owners, and the role profile of each department, which says what a person of that department is given. It holds the copy of the company's register it is fed from. Each part an agent reads sits beside these, with its own section below.

### The register and the directory

| What | Ids | Notes |
|---|---|---|
| Entities | ENT-1 to ENT-3 | Tarnwell Manufacturing; Tarnwell Distribution; Tarnwell Services |
| Departments | DEP-11 to DEP-25 | DEP-13 is Information technology |
| Employees | EMP-3001 to EMP-3616, as the register numbers them | a copy of `demo-company`'s register, with the IT staff EMP-3600 to EMP-3616 added |
| Employee accounts | USR- and the number of the employee's id, for example USR-3018 | 158 accounts: everyone on the register who has started, but the people the leaver records hold |
| Admin accounts | ADM-3018, ADM-3603, ADM-3604, ADM-3605, ADM-3606, ADM-3610 | each in an administrators group |
| Groups | GRP-1 to GRP-64 | everyone, each entity, each department, each business system's users, and the administrators groups GRP-60 to GRP-64 |
| Business systems | BSY-1 to BSY-12 | each with its owner, who approves access to it |
| Role profiles | RLP-11 to RLP-25 | one for each department: its groups, its software and its devices |

A starter whose first day is after the company date has no account yet.

- `get_directory_account` with `USR-3018` gives the account of Kit Sandercock (EMP-3018), enabled, with an authenticator app as its sign-in method.
- `get_directory_account` with `USR-9999` answers 404: "No account with id USR-9999. The directory holds no account with that id."

### Credential reset requests

A reset request is what the service desk logs when someone asks for a password reset, a new sign-in method or an unlock: the account, who it is for, who asked and how it came in, how the person was confirmed, and where the new password is to go. The cases are PWR-5001 to PWR-5007. One service account, SVA-401 Warehouse scanner sync, owned by Fergus Wainhouse (EMP-3033), sits beside the employee accounts. Credential Reset Request Check works here.

`get_reset_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_reset_rules` gives the rules, the three methods of confirming a person the rules allow and the most days a text message may stand in.

#### The reset rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-CR-1 | The account: The account named is one the directory holds, is enabled, and belongs to the person the request is for. (ITP-2) | None. |
| IT-CR-2 | Who asks: The request comes from the account holder, or from the holder's line manager on the holder's behalf. (ITP-5) | None. |
| IT-CR-3 | The person confirmed: Before a reset the person is confirmed by one of three methods: a prompt approved in the authenticator app already registered on the account, a video call in which the person shows the photo identity card held on the staff register, or a recorded call in which the line manager confirms them. Security questions, a personal email address and a phone number not on record are never enough. (ITP-5) | None. |
| IT-CR-4 | Where the new password goes: A new password or sign-in method goes only to the account holder, in the call or through the sign-in page, and never to an address outside the company. (ITP-5) | None. |
| IT-CR-5 | Admin accounts: The reset of an admin account needs a second service desk analyst to confirm the person as well. (ITP-5) | None. |
| IT-CR-6 | Stopgap text message: A text message is set up as a sign-in method only as a stopgap, for at most 30 days, while a new authenticator app is set up. (ITP-4) | Exactly 30 days keeps to the most. |

#### Credential Reset Request Check

Table heading `Draft reset request check. For the service desk analyst. Not issued.`, columns `| # | Rule | What the request shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the service desk lead, the rules do not cover it`; `for the service desk analyst, no reset while a rule is not met`; `for the service desk analyst, complete what is missing before any reset`; otherwise `for the service desk analyst, every rule met`. Saved with `save_reset_request_check` (draft); `list_reset_request_checks` lists the drafts. The agent's folder is [it/agents/credential-reset-request-check](../it/agents/credential-reset-request-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| PWR-5001 | Every rule met; an everyday account. | USR-3004 of Petra Ollerby, asked for by the holder by phone, confirmed in the authenticator app; the new password through the sign-in page. | Every rule that applies is met. Proposal: `for the service desk analyst, every rule met`. |
| PWR-5002 | Exactly on the limit of 30 days. | USR-3047 of Elodie Sparrowe, a new authenticator app with a text message as a stopgap for 30 days, confirmed on a video call with the photo identity card. | Every rule that applies is met. IT-CR-6 met: "PWR-5002 asks for a text message as a stopgap for 30 days, exactly the most of 30 days, which keeps to it." Proposal: `for the service desk analyst, every rule met`. |
| PWR-5003 | A confirmation missing and the password asked to go outside the company. | USR-3021 of Ottilie Varden, asked by email from an address not on record, with no confirmation, the new password asked for at that address. | IT-CR-3 missing: "No confirmation of the person is on PWR-5003." IT-CR-4 not met: "The request asks for the new password to go to a personal email address, which is not the account holder in the call or through the sign-in page." Proposal: `for the service desk analyst, no reset while a rule is not met`. |
| PWR-5004 | An admin account with one analyst's confirmation. | ADM-3604 of Morgelyn Yeo, in the server administrators group, confirmed by one analyst on a video call. | IT-CR-5 missing: "ADM-3604 is an admin account, and no second analyst's confirmation is on PWR-5004." Proposal: `for the service desk analyst, complete what is missing before any reset`. |
| PWR-5005 | The wrong person asks, the wrong method, the wrong place for the password. | USR-3012 of Halla Prothero, asked for by Odette Quarmby (EMP-3010), who is not her line manager, confirmed by security questions, the new password to go to the requester. | IT-CR-2 not met: "The request comes from Odette Quarmby (EMP-3010), who is neither the account holder, Halla Prothero (EMP-3012), nor the holder's line manager, Maren Throssell (EMP-3002)." IT-CR-3 not met: "Garrick Trenoweth (EMP-3601) confirmed the person by security questions, on 30 Nov 2026 at 09:15, which the rules never accept: the three methods are a prompt in the registered authenticator app, a video call with the photo identity card on the staff register, or a recorded call with the line manager." IT-CR-4 not met: "The request asks for the new password to go to the requester, in the call, which is not the account holder in the call or through the sign-in page." Proposal: `for the service desk analyst, no reset while a rule is not met`. |
| PWR-5006 | A service account, which has an owner and no holder. | SVA-401 Warehouse scanner sync, owned by Fergus Wainhouse (EMP-3033), asked for by Linnea Torbett (EMP-3034), confirmed on a video call. | IT-CR-2 rules silent: "The request comes from Linnea Torbett (EMP-3034). The reset rules speak of an account holder and the holder's line manager. SVA-401 is a service account with an owner and no holder, so the rules hold nothing for who may ask." To settle first: IT-CR-2. Proposal: `for the service desk lead, the rules do not cover it`. |
| PWR-5007 | A stopgap past the limit; a manager who may ask. | USR-3026 of Emrys Collander, asked for by his line manager Tamsin Rookwood on a recorded call, a text message as a stopgap for 90 days. | IT-CR-6 not met: "PWR-5007 asks for a text message as a stopgap for 90 days, 60 days more than the most of 30 days." Proposal: `for the service desk analyst, no reset while a rule is not met`. |

- `get_reset_request_review` with `PWR-5099` answers 404: "No credential reset request with id PWR-5099. The identity system holds no credential reset request with that id. Nothing else was looked up and nothing was saved."

## IT assets (system: assets)

The hardware and software asset system, with device management, holds the device models with their warranty years and end-of-support dates, every device with its model, serial, holder, state, encryption and last check-in, the devices in stock, the software products of the approved catalogue with the seats bought and their price, and the seats each person holds with the date each was last used. Each part an agent reads sits beside these, with its own section below.

### Devices and software

| What | Ids | Notes |
|---|---|---|
| Device models | MDL-1 to MDL-7 | MDL-1 Standard laptop, 14-inch; MDL-2 Engineering laptop, 16-inch; MDL-3 Rugged tablet; MDL-4 Plant floor desktop; MDL-5 Company phone; MDL-6 Standard laptop, 14-inch, earlier model; MDL-7 Handheld scanner |
| Devices | DVC- and the number of the holder's id, for example DVC-3018; a second device of the same holder adds -2 | 201 in use, each from the holder's role profile |
| Stock | DVC-9001 to DVC-9010 | 10 devices in stock |
| Software | SWP-1 to SWP-6 | the approved catalogue, each with the seats bought, the price of a seat for a year and the contract owner |
| Seats | SEAT- with the product's number and the holder's number, for example SEAT-1-3018 | 241 seats, each with the date it was last used |

- `get_device` with `DVC-3018` gives the engineering laptop of Kit Sandercock (EMP-3018), encrypted and managed.
- `get_device` with `DVC-9999` answers 404: "No device with id DVC-9999. The asset system holds no device with that id."

## Operations (system: operations)

The monitoring and backup system holds what is monitored on each configuration item and the maintenance windows with their next dates. Each part an agent reads sits beside these, with its own section below.

### Monitoring and the maintenance windows

| What | Ids | Notes |
|---|---|---|
| Monitored items | the configuration items of the service desk system | 18 items, each with what it is watched for |
| Maintenance windows | MW-1 to MW-4 | MW-1 Weekly infrastructure window, 02:00 to 06:00; MW-2 Monthly ERP and warehouse window, 01:00 to 05:00; MW-3 Monthly plant floor window, while the lines are stopped, 22:00 to 04:00 the next day; MW-4 Daily end-user devices window, 12:00 to 13:30 and 18:00 to 22:00 |

- `get_maintenance_window` with `MW-1` gives the weekly infrastructure window and its next four dates.
- `get_maintenance_window` with `MW-9` answers 404: "No maintenance window with id MW-9. The windows are MW-1 to MW-4."

## Cloud costs (system: cloud)

The cloud cost management system holds the company's cloud accounts with their environment, owner and default cost centre, and the price of each size it runs. The cloud provider is simulated, and so is every price. Each part an agent reads sits beside these, with its own section below.

### Cloud accounts and prices

| What | Ids | Notes |
|---|---|---|
| Cloud accounts | CLA-1 to CLA-4 | CLA-1 Production; CLA-2 Staging; CLA-3 Development; CLA-4 Data platform |
| Prices | the sizes of the price list | 8 sizes, each with its virtual processors, memory and price per hour in USD |

- `get_cloud_account` with `CLA-1` gives the production account, owned by Hal Kernick (EMP-3603).
- `get_cloud_account` with `CLA-9` answers 404: "No cloud account with id CLA-9. The cloud accounts are CLA-1 to CLA-4."
