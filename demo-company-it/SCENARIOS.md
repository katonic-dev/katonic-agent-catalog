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

### Change request quality

A change request is read for its quality before its risk: whether it names the configuration items it changes and each is in the configuration database, whether it gives a risk, where it was tested and whether the test passed, how it is backed out and in how long or why it cannot be, who carries the work out and whether their account is enabled on the planned day, and whether its approvals name who gave them and when, none by the person who asked for the change or carries it out. The cases are CHG-7101 to CHG-7107, held with the other change requests, so the risk check reads them too. The contractors' accounts and their extensions are the identity system's (CNA-431, CNA-432): an extension counts when it was asked for before the end date and runs at most 6 months. IT Change Request Quality Check works here.

`get_change_quality_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_change_quality_rules` gives the rules and the risks a request may give.

#### The change quality rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-CQ-1 | What changes: The request names each configuration item it changes, and each is one the configuration database holds. (ITP-15) | None. |
| IT-CQ-2 | The risk given: The request gives the change a risk: low, medium or high. (ITP-15) | None. |
| IT-CQ-3 | How it was tested: The request says where the change was tested and that the test passed. (ITP-15) | A test that left a fault open has not passed. |
| IT-CQ-4 | How it is backed out: The request gives the steps to back the change out and the minutes they take, or says it cannot be backed out and why. (ITP-15) | None. |
| IT-CQ-5 | Who does the work: The request names who carries the work out, with an account that is enabled on the planned day. (ITP-15, ITP-10) | A contractor's account is disabled on its end date. |
| IT-CQ-6 | Who approved it: Each approval names who gave it and when, and nobody approves a change they asked for or carry out. (ITP-15) | None. |

#### IT Change Request Quality Check

Table heading `Draft change quality check. For the change manager. Not issued.`, columns `| # | Rule | What the request shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the change manager, send it back to the requester`; otherwise `for the change manager, ready for the risk check`. Saved with `save_change_quality_check` (draft); `list_change_quality_checks` lists the drafts. The agent's folder is [it/agents/it-change-request-quality-check](../it/agents/it-change-request-quality-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| CHG-7101 | Every rule met. | CHG-7101 on CI-2001 Mail gateway, given low risk, tested on the mail gateway's test policy, backed out in about 10 minutes, carried out by EMP-3615, asked for by EMP-3600 and approved by the change manager, EMP-3607. | Every rule is met. IT-CQ-6 met: "Each approval names who gave it and when: the change manager, Bryher Lugg (EMP-3607), on 30 Nov 2026 at 08:50. None is by Isolde Penwarden (EMP-3600), who asked for it, or by Ebrel Hoskin (EMP-3615), who carries it out." Proposal: `for the change manager, ready for the risk check`. |
| CHG-7102 | No test, and a way back out without its minutes. | CHG-7102 on CI-2017 Sign-in service, asked for and carried out by EMP-3610, no test on file, steps to back it out with no minutes, approved by the change manager. | IT-CQ-3 not met: "CHG-7102 says nothing of a test: no test is on file." IT-CQ-4 not met: "CHG-7102 gives the steps to back it out, "Turn number matching off again in the sign-in service's settings", and not the minutes they take." Proposal: `for the change manager, send it back to the requester`. |
| CHG-7103 | Three gaps in one request; a test that left a fault open. | CHG-7103 on CI-2009 Warehouse management server and CI-2099, which the configuration database does not hold, no risk given, tested with a fault left open, no approval yet. | IT-CQ-1 not met: "CHG-7103 names CI-2099, which the configuration database does not hold. It also names CI-2009 Warehouse management server, which the configuration database holds." IT-CQ-2 not met: "CHG-7103 gives the change no risk." IT-CQ-3 not met: "CHG-7103 was tested on the warehouse test server with two handhelds, on 26 Nov 2026, and the result on file is passed with a fault open: the handheld beeps twice on a short pick. A test that left a fault open has not passed." Proposal: `for the change manager, send it back to the requester`. |
| CHG-7104 | A contractor whose account ends before the work. | CHG-7104 on CI-2019 Production cloud account, planned 20 days after the company date, carried out by the contractor CNA-432, whose account ends 9 working days after the company date and whose sponsor asked for an extension of 7 months. | IT-CQ-5 not met: "CHG-7104 names Kitto Rowse (CNA-432), a contractor, to carry out the work on 20 Dec 2026, and the account ends on 11 Dec 2026, before the planned day. The extension asked for on 25 Nov 2026, to 11 Jul 2027, runs more than the 6 months an extension may run, so the end date stands." Proposal: `for the change manager, send it back to the requester`. |
| CHG-7105 | An emergency change raised after the work. | CHG-7105 on CI-2004 Ferry Row site router, an emergency change made 2 working days before the company date from 16:40 to 17:10 and raised at 18:10, no test on file, carried out by the contractor CNA-431, approved by the IT manager by phone at 16:30. | IT-CQ-3 rules silent: "CHG-7105 is an emergency change, made on 26 Nov 2026 from 16:40 to 17:10 and raised at 18:10 that day, after the work, with no test on file. The rules say a request says where the change was tested and that the test passed, and say nothing of an emergency change made before its request was raised." IT-CQ-5 met: "CHG-7105 names Hedra Polkinghorne (CNA-431), a contractor, to carry out the work on 26 Nov 2026, and the account runs to 4 Jun 2027, past the planned day, as Hal Kernick (EMP-3603) extended it on 18 Nov 2026." To settle first: IT-CQ-3. Proposal: `for the IT manager, the rules do not cover it`. |
| CHG-7106 | Approved by the person who does the work; no way back out, with the reason. | CHG-7106 on CI-2018 Backup server, which cannot be backed out, with the reason given, carried out by EMP-3604 and approved as the change manager by EMP-3604, as deputy. | IT-CQ-4 met: "CHG-7106 says it cannot be backed out, and why: the storage firmware cannot be taken back to the earlier version once it is loaded; the vendor supports only the new one." IT-CQ-6 not met: "Morgelyn Yeo (EMP-3604) approved CHG-7106 as the change manager on 27 Nov 2026 at 17:05, as deputy while the change manager is away, and carries the work out. Nobody approves a change they asked for or carry out." Proposal: `for the change manager, send it back to the requester`. |
| CHG-7107 | No one named to do the work. | CHG-7107 on CI-2020 Device management service, tested, backed out in about 30 minutes, approved by the change manager, and no one named to carry out the work. | IT-CQ-5 not met: "CHG-7107 names no one to carry out the work." Proposal: `for the change manager, send it back to the requester`. |

- `get_change_quality_review` with `CHG-7199` answers 404: "No change request with id CHG-7199. The service desk system holds no change request with that id. Nothing else was looked up and nothing was saved."

### Change requests

A change request is what IT raises before work on a production system: the configuration items it works on and so its services, when the work is planned, whether the service stops and for how long, how it is backed out, the risk given to it and the approvals so far. The cases are CHG-7001 to CHG-7007; CHG-7010, a backup agent update, works on the same file server as CHG-7005 at the same time. The risk matrix sets the risk from the service's tier and whether it stops, one step higher with no way back out. Two change freezes are on file: CFZ-1 Finance close freeze, for the ERP and the payroll and HR system, and CFZ-2 Stocktake freeze, for the warehouse system and the network. The maintenance windows are the operations system's. IT Change Risk Check works here.

`get_change_risk_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_change_rules` gives the rules, the risk matrix and the change freezes.

#### The change rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-CK-1 | The risk the matrix gives: The risk given to the change is at least the risk the risk matrix gives it. (ITP-15) | None. |
| IT-CK-2 | Inside a maintenance window: The planned work starts and ends inside a maintenance window of each service it works on. (ITP-15) | Work that ends exactly at the window's end keeps to it. |
| IT-CK-3 | Outside a change freeze: The planned work falls outside every change freeze of its services, unless it is an emergency change approved by the IT manager. (ITP-15) | None. |
| IT-CK-4 | No clash: No other change works on the same configuration item at the same time. (ITP-15) | None. |
| IT-CK-5 | The approval the risk needs: A change of high risk by the matrix is approved by the change board, and any other change by the change manager. (ITP-15) | None. |

#### IT Change Risk Check

Table heading `Draft change risk check. For the change manager. Not issued.`, columns `| # | Rule | What the change shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `missing`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the change manager, not ready while a rule is not met`; `for the change manager, an approval is missing`; otherwise `for the change manager, every rule met`. Saved with `save_change_risk_check` (draft); `list_change_risk_checks` lists the drafts. The agent's folder is [it/agents/it-change-risk-check](../it/agents/it-change-risk-check/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| CHG-7001 | Every rule met; work that ends exactly at the window's end. | CHG-7001 on CI-2002 Head office core switch (SVC-102, tier 1), stops the network for 20 minutes, given high risk, in MW-1 from 02:00 to 06:00, approved by the change board. | Every rule is met. IT-CK-2 met: "CHG-7001 is planned on 6 Dec 2026 from 02:00 to 06:00, inside MW-1 Weekly infrastructure window, 02:00 to 06:00 that day. The work ends exactly at the window's end, which keeps to it." Proposal: `for the change manager, every rule met`. |
| CHG-7002 | A risk given below the matrix. | CHG-7002 on CI-2006 ERP database (SVC-103, tier 1), stops nothing, given low risk, in MW-2, approved by the change manager. | IT-CK-1 not met: "CHG-7002 is given low risk, one step below the medium the risk matrix gives: SVC-103 ERP (finance, purchasing and orders) is a tier 1 service and the change stops nothing." Proposal: `for the change manager, not ready while a rule is not met`. |
| CHG-7003 | A change inside a change freeze. | CHG-7003 on CI-2005 ERP application server (SVC-103), a normal change in MW-2 on a date inside CFZ-1 Finance close freeze, approved by the change board. | IT-CK-3 not met: "CHG-7003 is planned on 3 Jan 2027, inside CFZ-1 Finance close freeze (28 Dec 2026 to 7 Jan 2027) of SVC-103 ERP (finance, purchasing and orders), and it is a normal change, not an emergency change approved by the IT manager." Proposal: `for the change manager, not ready while a rule is not met`. |
| CHG-7004 | Work past the window's end. | CHG-7004 on CI-2003 Remote access gateway (SVC-102), planned from 05:00 to 06:30 on a MW-1 date, approved by the change board. | IT-CK-2 not met: "CHG-7004 is planned on 13 Dec 2026 from 05:00 to 06:30, and MW-1 Weekly infrastructure window closes at 06:00 that day: the work ends 30 minutes after the window." Proposal: `for the change manager, not ready while a rule is not met`. |
| CHG-7005 | Two changes on one configuration item at once. | CHG-7005 on CI-2011 File server, Northgate from 03:00 to 05:00, and CHG-7010 on CI-2011 and CI-2018 from 02:30 to 04:00 the same day. | IT-CK-4 not met: "CHG-7010 Backup agent update on the file server works on CI-2011 File server, Northgate on 6 Dec 2026 from 02:30 to 04:00, at the same time as CHG-7005, planned on 6 Dec 2026 from 03:00 to 05:00." Proposal: `for the change manager, not ready while a rule is not met`. |
| CHG-7006 | The change board's approval missing. | CHG-7006 on CI-2016 Directory servers (SVC-111, tier 1), stops nothing, no way back out, given high risk, approved by the change manager only. | IT-CK-1 met: "CHG-7006 is given high risk, as the risk matrix gives: SVC-111 Sign-in and directory is a tier 1 service and the change stops nothing, which gives medium, and with no way back out it is one step higher." IT-CK-5 missing: "CHG-7006 is high risk by the matrix, so the change board approves, and no approval of the change board is on CHG-7006. The change manager's approval of 29 Nov 2026 does not stand for it." Proposal: `for the change manager, an approval is missing`. |
| CHG-7007 | A service with no maintenance window. | CHG-7007 on CI-2008 Payroll and HR application (SVC-104, tier 2), stops it for 30 minutes, given medium risk, approved by the change manager. | IT-CK-2 rules silent: "SVC-104 Payroll and HR system has no maintenance window on file. The rules say work is done inside a window of its service, and say nothing of a service that has none." To settle first: IT-CK-2. Proposal: `for the IT manager, the rules do not cover it`. |

- `get_change_risk_review` with `CHG-7099` answers 404: "No change request with id CHG-7099. The service desk system holds no change request with that id. Nothing else was looked up and nothing was saved."

### Post-change reviews

A change is reviewed after it is made, once the 3 days after its work have ended: whether the work kept to its planned time and to the outage the request gave, whether the service was checked after the work and works, whether the change was backed out, and whether an incident on its configuration items began in those 3 days. The cases are CHG-7201 to CHG-7206, made 5 to 12 days before the company date and held with the other change requests. The incidents are service desk tickets: SDT-4101 on the backup server the morning after CHG-7201, and SDT-4102 on the field service app's back end exactly 3 days after CHG-7203. A change not yet made, or whose 3 days have not ended, is not reviewed: the system answers 409 with the sentence that says so. IT Post-Change Review works here.

`get_post_change_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_post_change_rules` gives the rules and the hours after the work in which an incident counts.

#### The post-change rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-PC-1 | The planned time: The work started and ended inside the planned time. (ITP-15) | Work that ends exactly at the planned end keeps to it. |
| IT-PC-2 | The outage given: The service stopped for no longer than the request said, and not at all where the request said it does not stop. (ITP-15) | None. |
| IT-PC-3 | Checked after the work: The service was checked after the work, and the check found that it works. (ITP-15) | None. |
| IT-PC-4 | Not backed out: The change was kept: it was not backed out. (ITP-15) | None. |
| IT-PC-5 | No incident after it: No incident on the change's configuration items began in the 3 days after the work ended. (ITP-15) | An incident that began exactly 3 days after the work ended is within the 3 days. |

#### IT Post-Change Review

Table heading `Draft post-change review. For the change manager. Not issued.`, columns `| # | Rule | What the change shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the change manager, review it with the implementer before closing`; otherwise `for the change manager, close it as made to plan`. Saved with `save_post_change_review` (draft); `list_post_change_reviews` lists the drafts. The agent's folder is [it/agents/it-post-change-review](../it/agents/it-post-change-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| CHG-7201 | Every rule met; work that ends exactly at the planned end; an incident on another item of the same service. | CHG-7201 on CI-2011 File server, Northgate, planned from 02:00 to 04:00 and done from 02:05 to 04:00, checked after the work, and SDT-4101 on CI-2018 Backup server the next morning. | Every rule is met. IT-PC-1 met: "CHG-7201 was planned on 21 Nov 2026 from 02:00 to 04:00, and the work ran from 02:05 to 04:00 that day, inside it. The work ended exactly at the planned end, which keeps to it." IT-PC-5 met: "No incident on CI-2011 File server, Northgate began in the 3 days after the work ended, to 24 Nov 2026 at 04:00. SDT-4101, on CI-2018 Backup server of the same service, is not on the change's configuration items." Proposal: `for the change manager, close it as made to plan`. |
| CHG-7202 | Work past its planned time and its outage. | CHG-7202 on CI-2005 ERP application server, planned from 01:00 to 03:00 with an outage of about 30 minutes, done from 01:10 to 03:35 with the ERP stopped for 65 minutes. | IT-PC-1 not met: "CHG-7202 was planned on 22 Nov 2026 from 01:00 to 03:00, and the work ran from 01:10 to 03:35 that day: it ended 35 minutes after the planned end." IT-PC-2 not met: "The request for CHG-7202 gave an outage of about 30 minutes, and the service stopped for 1 hour and 5 minutes, 35 minutes longer." Proposal: `for the change manager, review it with the implementer before closing`. |
| CHG-7203 | An incident exactly 3 days after the work. | CHG-7203 on CI-2015 Field service app back end, done from 05:00 to 05:40, and SDT-4102 on CI-2015 opened at 05:40 exactly 3 days later. | IT-PC-5 not met: "SDT-4102 Job sheets saved offline lose the new fields, on CI-2015 Field service app back end, began on 26 Nov 2026 at 05:40, exactly 3 days after the work ended, which is within the 3 days." Proposal: `for the change manager, review it with the implementer before closing`. |
| CHG-7204 | A change backed out. | CHG-7204 on CI-2012 Print server, done from 19:00 to 19:50 and backed out at 19:35, checked after the back-out. | IT-PC-4 not met: "CHG-7204 was backed out on 24 Nov 2026 at 19:35: the warehouse label printers printed blank labels with the new drivers." Proposal: `for the change manager, review it with the implementer before closing`. |
| CHG-7205 | No check after the work. | CHG-7205 on CI-2010 Warehouse handheld network, done from 01:05 to 02:30 inside its planned time, with no check after the work. | IT-PC-3 not met: "No check of the service after the work on CHG-7205 is on file." Proposal: `for the change manager, review it with the implementer before closing`. |
| CHG-7206 | An emergency change raised after the work. | CHG-7206 on CI-2003 Remote access gateway, an emergency change done from 21:05 to 21:25 and raised at 22:40, approved by the IT manager by phone at 20:55. | IT-PC-1 rules silent: "CHG-7206 is an emergency change, raised on 18 Nov 2026 at 22:40, after the work began at 21:05; its planned time, on 18 Nov 2026 from 21:00 to 21:30, was written after the work. The rules say the work keeps to its planned time, and say nothing of a planned time written afterwards." To settle first: IT-PC-1. Proposal: `for the IT manager, the rules do not cover it`. |

- `get_post_change_review` with `CHG-7299` answers 404: "No change request with id CHG-7299. The service desk system holds no change request with that id. Nothing else was looked up and nothing was saved."

### Problem candidates

The trend scan of the service desk tool runs each morning. It flags a configuration item with more than one incident, or with a P1 incident, and lists the tickets on the item opened in the 60 days before the scan that are on no problem record: a problem candidate, for the problem manager. Three incidents on one item within 30 days, or one P1 incident, call for a problem record; incidents on an item with an open problem record go on it; and the record names each change whose work on the item ended in the 3 days before an incident. The cases are PBC-4401 to PBC-4406, flagged on the company date. The tickets are SDT-4301 to SDT-4363, the problem records PBR-4381 (closed) and PBR-4382 (open), and the made changes CHG-7301 and CHG-7302. IT Problem Record Proposal works here.

`get_problem_candidate_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_problem_rules` gives the rules, the days within which incidents are counted, the hours before an incident in which a change is named and the days the trend scan looks back.

#### The problem rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-PB-1 | Three incidents in 30 days: Three or more incidents on one configuration item that began within 30 days, the first to the last, call for a problem record. A ticket closed as a duplicate of another is counted once. (ITP-19) | Incidents that began exactly 30 days apart, the first to the last, are within 30 days. A request is not an incident, and a duplicate is not counted again. |
| IT-PB-2 | A P1 incident: One P1 incident calls for a problem record. (ITP-19) | None. |
| IT-PB-3 | One record for an item: Incidents on a configuration item that has an open problem record are added to it, not to a new one. (ITP-19) | None. |
| IT-PB-4 | Changes before an incident: A problem record names each change on the configuration item whose work ended in the 3 days before one of its incidents began. (ITP-19) | A change whose work ended exactly 3 days before an incident began is within the 3 days. |

#### IT Problem Record Proposal

Table heading `Draft problem record proposal. For the problem manager. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `calls for a record`, `add to the open record`, `change to name`, `nothing called for`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the problem manager, add the incidents to the open problem record`; `for the problem manager, open a problem record`; otherwise `for the problem manager, no problem record is called for`. Saved with `save_problem_record_proposal` (draft); `list_problem_record_proposals` lists the drafts. The agent's folder is [it/agents/it-problem-record-proposal](../it/agents/it-problem-record-proposal/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| PBC-4401 | Three incidents within 30 days; a change that ended exactly 3 days before an incident. | PBC-4401 on CI-2009 Warehouse management server with SDT-4301, SDT-4302 and SDT-4303, and CHG-7301, whose work on CI-2009 ended exactly 3 days before SDT-4302 began. | IT-PB-1 calls for a record: "3 incidents on CI-2009 Warehouse management server began within 30 days: SDT-4301 on 4 Nov 2026, SDT-4302 on 17 Nov 2026 and SDT-4303 on 29 Nov 2026, 25 days from the first to the last." IT-PB-4 change to name: "CHG-7301 Warehouse management server database maintenance, on CI-2009, ended on 14 Nov 2026 at 05:30, exactly 3 days before SDT-4302 began, which is within the 3 days." Proposal: `for the problem manager, open a problem record`. |
| PBC-4402 | Incidents exactly 30 days apart; a closed problem record; a change outside the 3 days. | PBC-4402 on CI-2016 Directory servers with SDT-4313, SDT-4314 and SDT-4315, PBR-4381 on CI-2016 closed after the replication fix, and CHG-7302, whose work ended 4 days, 2 hours and 20 minutes before SDT-4314 began. | IT-PB-1 calls for a record: "3 incidents on CI-2016 Directory servers began within 30 days: SDT-4313 on 30 Oct 2026, SDT-4314 on 13 Nov 2026 and SDT-4315 on 29 Nov 2026, exactly 30 days from the first to the last, which is within 30 days." IT-PB-3 nothing called for: "PBR-4381 Directory replication lag between sites, on CI-2016 Directory servers, was closed on 16 Oct 2026; no problem record is open on the item." IT-PB-4 nothing called for: "No change on CI-2016 Directory servers ended in the 3 days before one of its incidents began. CHG-7302 Directory servers operating system patch, on CI-2016, ended on 9 Nov 2026 at 05:00, 4 days, 2 hours and 20 minutes before SDT-4314 began, outside the 3 days." Proposal: `for the problem manager, open a problem record`. |
| PBC-4403 | An open problem record on the item. | PBC-4403 on CI-2006 ERP database with SDT-4323, SDT-4324 and SDT-4325, and PBR-4382 open on CI-2006 with SDT-4321 and SDT-4322. | IT-PB-1 calls for a record: "3 incidents on CI-2006 ERP database began within 30 days: SDT-4323 on 6 Nov 2026, SDT-4324 on 26 Nov 2026 and SDT-4325 on 27 Nov 2026, 21 days from the first to the last." IT-PB-3 add to the open record: "PBR-4382 ERP database slows under heavy reporting has been open on CI-2006 ERP database since 2 Nov 2026, and holds SDT-4321 and SDT-4322. SDT-4323, SDT-4324 and SDT-4325 are not on it." Proposal: `for the problem manager, add the incidents to the open problem record`. |
| PBC-4404 | One P1 incident. | PBC-4404 on CI-2013 Press shop control server with SDT-4331, a P1 incident that stopped the press line. | IT-PB-2 calls for a record: "SDT-4331 Press shop control server stopped, opened on 27 Nov 2026 at 14:20, is a P1 incident." Proposal: `for the problem manager, open a problem record`. |
| PBC-4405 | A duplicate and a request, not counted. | PBC-4405 on CI-2001 Mail gateway with SDT-4341 and SDT-4342, SDT-4343 closed as a duplicate of SDT-4342, and the request SDT-4344. | No rule calls for a problem record. IT-PB-1 nothing called for: "2 incidents on CI-2001 Mail gateway are among the tickets found: SDT-4341 on 10 Nov 2026 and SDT-4342 on 24 Nov 2026. The rule calls for 3 within 30 days. SDT-4343 is a duplicate of SDT-4342 and is not counted again. SDT-4344 is a request, not an incident." Proposal: `for the problem manager, no problem record is called for`. |
| PBC-4406 | A count of 3 only with an incident resolved with no fault found. | PBC-4406 on CI-2014 Finishing line control server with SDT-4351, SDT-4352, resolved with no fault found, and SDT-4353. | IT-PB-1 rules silent: "Counted with SDT-4352, resolved with no fault found, 3 incidents on CI-2014 Finishing line control server began within 30 days: SDT-4351 on 5 Nov 2026, SDT-4352 on 18 Nov 2026 and SDT-4353 on 28 Nov 2026, 23 days from the first to the last. Without it, 2. The rules count incidents on a configuration item and say nothing of an incident resolved with no fault found." To settle first: IT-PB-1. Proposal: `for the IT manager, the rules do not cover it`. |

- `get_problem_candidate_review` with `PBC-4499` answers 404: "No problem candidate with id PBC-4499. The service desk system holds no problem candidate with that id. Nothing else was looked up and nothing was saved."

### Queue scans

A queue scan is what the service desk tool runs each morning for one support group: the open tickets in its queue at that moment. Each ticket has a priority from its impact and urgency, and a first response and a resolution due within the targets of that priority: the clock of a P1 or P2 ticket runs every hour, the clock of a P3 or P4 ticket runs in working hours, and the clock stops while a ticket waits on the person who raised it. The cases are SDQ-4501 to SDQ-4505, one for each of five support groups, run at 10:00 on the company date. Service Desk Breach Risk List works here.

`get_queue_scan_tickets` gives the whole case in one call, with one measure for each ticket under `added_by_the_company`. `get_breach_rules` gives the rules and the targets of each priority with the clock they run on.

#### Service Desk Breach Risk List

Table heading `Draft breach risk list. For the service desk lead. Not issued.`, columns `| # | Ticket | What the records show | Source | Mark |`, one row for each ticket. Marks: `past target`, `at risk`, `on track`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover a ticket`; `for the service desk lead, act on the tickets past their target first`; `for the service desk lead, act on the tickets at risk`; otherwise `for the service desk lead, every ticket on track`. Saved with `save_breach_risk_list` (draft); `list_breach_risk_lists` lists the drafts. The agent's folder is [it/agents/service-desk-breach-risk-list](../it/agents/service-desk-breach-risk-list/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SDQ-4501 | A ticket past its first response target, and a clock stopped while waiting on the person who raised it. | SDT-4211 (P3) opened 5 working hours before the scan with no first response; SDT-4212 (P3) opened 2 working hours and 30 minutes before; SDT-4213 (P3) waits on the person who raised it. | SDT-4211 past target: "SDT-4211 has had no first response for 5 working hours, 1 working hour past the first response target of 4 working hours for P3." SDT-4213 on track: "SDT-4213 has 20 working hours of the resolution target of 3 working days for P3 left. The clock has stopped since 26 Nov 2026 at 15:00, while the ticket waits on the person who raised it." Proposal: `for the service desk lead, act on the tickets past their target first`. |
| SDQ-4502 | A ticket with exactly a quarter of its target left. | SDT-4221 (P1) opened 3 hours and 20 minutes before the scan; SDT-4222 (P2) opened 6 hours before; SDT-4223 (P3) opened 8 working hours and 20 minutes before. | SDT-4221 at risk: "SDT-4221 has 40 minutes of the resolution target of 4 hours for P1 left, a quarter of it or less." SDT-4222 at risk: "SDT-4222 has 2 hours of the resolution target of 8 hours for P2 left, exactly a quarter, which is at risk." Proposal: `for the service desk lead, act on the tickets at risk`. |
| SDQ-4503 | A ticket waiting on a supplier. | SDT-4231 (P3) waits on the line supplier since the working day before the scan; SDT-4232 (P3) is open. | SDT-4231 rules silent: "SDT-4231 has waited on the line supplier since 27 Nov 2026 at 08:20. The rules stop the clock while a ticket waits on the person who raised it, and say nothing of a ticket waiting on the line supplier." To settle first: SDT-4231. Proposal: `for the IT manager, the rules do not cover a ticket`. |
| SDQ-4504 | Every ticket on track. | SDT-4241 (P3) and SDT-4242 (P4), both answered and well inside their targets. | Every ticket is on track. Proposal: `for the service desk lead, every ticket on track`. |
| SDQ-4505 | A first response that came late. | SDT-4251 (P4) answered 11 working hours and 40 minutes after it was opened; SDT-4252 (P3) opened 23 working hours and 20 minutes before the scan. | SDT-4251 past target: "The first response to SDT-4251 came after 11 working hours and 40 minutes, 1 working hour and 40 minutes past the first response target of 1 working day for P4. The resolution target of 5 working days has 35 working hours left." SDT-4252 at risk: "SDT-4252 has 6 working hours and 40 minutes of the resolution target of 3 working days for P3 left, a quarter of it or less." Proposal: `for the service desk lead, act on the tickets past their target first`. |

- `get_queue_scan_tickets` with `SDQ-4599` answers 404: "No queue scan with id SDQ-4599. The service desk system holds no queue scan with that id. Nothing else was looked up and nothing was saved."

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

### Access requests

An access request is what someone logs when they need a group beyond their role profile: who it is for, the account the access is to go to, the group, who asked and why, and the approvals given so far. The cases are ARQ-6001 to ARQ-6007. A sensitive group needs its business system owner's approval as well as the line manager's, and a privileged group goes only to a separate admin account with the IT manager's approval. Two pairs of groups are kept apart: ERP purchasing and ERP finance posting, and the payroll and HR system's users and its administrators. Application Access Request Preparation works here.

`get_access_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_access_rules` gives the rules and the pairs of groups kept apart.

#### The access rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-AR-1 | The account: The access goes to an enabled account of the person: the everyday account for a group that is not privileged, and the person's separate admin account for a privileged group. (ITP-2, ITP-6) | None. |
| IT-AR-2 | Beyond the role profile: The group is one the person does not hold already, by the role profile or by an earlier request: only access beyond the role profile needs a request. (ITP-6) | None. |
| IT-AR-3 | The line manager approves: The person's line manager approves the request. (ITP-6) | None. |
| IT-AR-4 | The owner approves a sensitive group: Access to a sensitive group is approved by the owner of its business system as well. (ITP-6) | None. |
| IT-AR-5 | The IT manager approves a privileged group: Access to a privileged group is approved by the IT manager. (ITP-6) | None. |
| IT-AR-6 | Nobody approves their own request: No approval comes from the person the access is for or from the person who asked. (ITP-6) | None. |
| IT-AR-7 | Groups kept apart: Nobody holds both groups of a pair kept apart: ERP purchasing and ERP finance posting, and the payroll and HR system's users and its administrators. (ITP-6) | None. |

#### Application Access Request Preparation

Table heading `Draft access request preparation. For the identity administrator and the approvers. Not issued.`, columns `| # | Rule | What the request shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the IT compliance lead, the rules do not cover it`; `for the identity administrator, do not grant while a rule is not met`; `for the identity administrator, an approval is missing`; otherwise `for the identity administrator, every rule met`. Saved with `save_access_request_preparation` (draft); `list_access_request_preparations` lists the drafts. The agent's folder is [it/agents/application-access-request-preparation](../it/agents/application-access-request-preparation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| ARQ-6001 | Every rule met; a standard group. | USR-3013 of Bastian Ormsby (finance), GRP-51 File share Engineering drawings, approved by the line manager, Maren Throssell (EMP-3002). | Every rule that applies is met. Proposal: `for the identity administrator, every rule met`. |
| ARQ-6002 | A sensitive group, the owner's approval missing. | USR-3041 of Mila Overend (sales), GRP-49 File share Finance, approved by the line manager, Saskia Brandreth (EMP-3039), only. | IT-AR-4 missing: "GRP-49 File share: Finance is a sensitive group of BSY-6 File shares, and no approval by its owner, Kit Sandercock (EMP-3018), is on ARQ-6002." Proposal: `for the identity administrator, an approval is missing`. |
| ARQ-6003 | A privileged group on an everyday account. | USR-3615 of Ebrel Hoskin (IT), GRP-60 Server administrators, no admin account, approved by the line manager, Hal Kernick (EMP-3603), only. | IT-AR-1 not met: "GRP-60 Server administrators is a privileged group, and USR-3615 is the everyday account of Ebrel Hoskin (EMP-3615). Privileged access goes only to a separate admin account, and Ebrel Hoskin (EMP-3615) holds no separate admin account." IT-AR-5 missing: "GRP-60 Server administrators is a privileged group, and no approval by the IT manager, Kit Sandercock (EMP-3018), is on ARQ-6003." Proposal: `for the identity administrator, do not grant while a rule is not met`. |
| ARQ-6004 | An approval from the person the access is for. | USR-3020 of Magnus Threlfall (procurement manager), GRP-49 File share Finance, the line manager's approval given by the requester; the line manager is Corin Vasselby (EMP-3001). | IT-AR-3 not met: "The approval as line manager is by Magnus Threlfall (EMP-3020), the person the access is for, not the line manager. The line manager is Corin Vasselby (EMP-3001)." IT-AR-4 missing: "GRP-49 File share: Finance is a sensitive group of BSY-6 File shares, and no approval by its owner, Kit Sandercock (EMP-3018), is on ARQ-6004." IT-AR-6 not met: "The approval as line manager is by Magnus Threlfall (EMP-3020), the person the access is for." Proposal: `for the identity administrator, do not grant while a rule is not met`. |
| ARQ-6005 | Two groups kept apart; every approval in place. | USR-3022 of Caspar Nolloth (buyer), who holds GRP-42 ERP purchasing by the role profile, asks for GRP-41 ERP finance posting, approved by Magnus Threlfall (EMP-3020) and the ERP owner Maren Throssell (EMP-3002). | IT-AR-7 not met: "Caspar Nolloth (EMP-3022) holds GRP-42 ERP purchasing on USR-3022, and GRP-41 ERP finance posting is the other of a pair kept apart, so with it the person would hold both." Proposal: `for the identity administrator, do not grant while a rule is not met`. |
| ARQ-6006 | One person holds both approving roles. | USR-3614 of Ythan Carne (IT), GRP-49 File share Finance, one approval, as line manager, by Kit Sandercock (EMP-3018), who also owns BSY-6 File shares. | IT-AR-4 rules silent: "GRP-49 File share: Finance is a sensitive group of BSY-6 File shares. Its owner, Kit Sandercock (EMP-3018), is also the line manager of Ythan Carne (EMP-3614), and gave one approval, as line manager. The rules ask for the owner's approval as well, and say nothing of whether one approval stands for both when one person holds both roles." To settle first: IT-AR-4. Proposal: `for the IT compliance lead, the rules do not cover it`. |
| ARQ-6007 | Access the role profile gives already. | USR-3005 of Tobin Rasquell (accounts payable), who holds GRP-49 File share Finance by the role profile RLP-11, approved by the line manager and by the owner Kit Sandercock (EMP-3018). | IT-AR-2 not met: "Tobin Rasquell (EMP-3005) already holds GRP-49 File share: Finance on USR-3005, given by the role profile RLP-11 Finance office, since 7 Mar 2023. Only access beyond the role profile needs a request." Proposal: `for the identity administrator, do not grant while a rule is not met`. |

- `get_access_request_review` with `ARQ-6099` answers 404: "No access request with id ARQ-6099. The identity system holds no access request with that id. Nothing else was looked up and nothing was saved."

### Access reviews

An access review is what the identity system opens each quarter for one sensitive or privileged group of a business system: the group, its business system and owner, the quarter, the day it opened and the day it is due. The accounts that hold the group are the directory's own, read when the review is read. The cases are UAR-6401 to UAR-6406, one for each group under review. Business System Access Review Preparation works here.

`get_access_review_holdings` gives the whole case in one call, with one measure for each holding under `added_by_the_company`. `get_access_review_rules` gives the rules, the days without a sign-in after which an account is marked, and the pairs of groups kept apart.

#### Business System Access Review Preparation

Table heading `Draft access review preparation. For the business system owner. Not issued.`, columns `| # | Account | What the records show | Source | Mark |`, one row for each holding. Marks: `in order`, `for the owner`, `for the IT manager`, `rules silent`. Proposals, the first that applies: `for the IT compliance lead, the rules do not cover a holding`; `for the business system owner, decide on the marked holdings`; `for the IT manager, review the owner's own access`; otherwise `for the business system owner, every holding in order`. Saved with `save_access_review_preparation` (draft); `list_access_review_preparations` lists the drafts. The agent's folder is [it/agents/business-system-access-review-preparation](../it/agents/business-system-access-review-preparation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| UAR-6401 | The owner is the IT manager and holds the group. | GRP-61 Directory administrators is held by ADM-3018 of Kit Sandercock (EMP-3018), the IT manager who owns BSY-8 Directory, and by ADM-3610 of Austol Coad (EMP-3610). | ADM-3018 rules silent: "ADM-3018 is an account of Kit Sandercock (EMP-3018), who owns BSY-8 Directory and is the IT manager. The rules have the IT manager review an owner's own access, and say nothing of who reviews it when the owner is the IT manager." ADM-3610 in order: "ADM-3610 holds GRP-61 through an approved access request, and last signed in on 28 Nov 2026." To settle first: ADM-3018. Proposal: `for the IT compliance lead, the rules do not cover a holding`. |
| UAR-6402 | The owner's own access, and an account exactly on the limit of 90 days. | GRP-60 Server administrators is held by ADM-3603 of Hal Kernick (EMP-3603), the owner of BSY-9 Servers; ADM-3608 last signed in exactly 90 days before, and ADM-3616 89 days before. | ADM-3603 for the IT manager: "ADM-3603 is an account of Hal Kernick (EMP-3603), the owner of BSY-9 Servers. The owner does not review their own access: the IT manager does." ADM-3608 for the owner: "ADM-3608 last signed in on 1 Sep 2026, exactly 90 days before the review, which counts as no sign-in for 90 days." ADM-3616 in order: "ADM-3616 holds GRP-60 through the approved access request ARQ-5102, and last signed in on 2 Sep 2026, 89 days before the review, within the 90 days." Proposal: `for the business system owner, decide on the marked holdings`. |
| UAR-6403 | A pair kept apart, and access with no reason on file. | GRP-64 Payroll administrators is held by ADM-3017 of Ansel Merriweather (EMP-3017), who also holds GRP-43 through USR-3017; by ADM-3605 through ARQ-5104; and by ADM-3606 of Ennor Cardinham (EMP-3606), added by hand. | ADM-3017 for the owner: "Ansel Merriweather (EMP-3017) also holds GRP-43 Payroll and HR system users through USR-3017, and the two groups are kept apart." ADM-3606 for the owner: "Neither the role profile RLP-13 IT team nor an approved access request gives GRP-64; the directory shows it added by hand on 16 Oct 2026." Proposal: `for the business system owner, decide on the marked holdings`. |
| UAR-6404 | A service account, the owner's own access and a pair kept apart. | GRP-43 Payroll and HR system users is held by the eleven people of HR through RLP-12, the owner Ines Wakefold (EMP-3014) among them, and by SVA-403 Payroll bank file export, owned by Hesper Quiller (EMP-3211). | SVA-403 rules silent: "SVA-403 is a service account, owned by Hesper Quiller (EMP-3211), and holds GRP-43 Payroll and HR system users. The rules are written for the account of a person: a service account has no role profile, and the rules say nothing of one holding a sensitive group." USR-3014 for the IT manager: "USR-3014 is an account of Ines Wakefold (EMP-3014), the owner of BSY-2 Payroll and HR system. The owner does not review their own access: the IT manager does." USR-3017 for the owner: "Ansel Merriweather (EMP-3017) also holds GRP-64 Payroll administrators through ADM-3017, and the two groups are kept apart." To settle first: SVA-403. Proposal: `for the IT compliance lead, the rules do not cover a holding`. |
| UAR-6405 | Accounts of leavers. | GRP-49 File share, Finance is held by the eighteen people of finance through RLP-11, and through approved access requests by USR-3214 of Tristan Bolitho (EMP-3214, OFB-6204) and USR-3260 of Bersaba Nankivell (EMP-3260, OFB-6202). | USR-3214 for the owner: "USR-3214 is an account of a leaver: OFB-6204 gives the last working day, 8 Jan 2027." USR-3260 for the owner: "USR-3260 is an account of a leaver: OFB-6202 gives the last working day, 20 Nov 2026; the account is disabled and still holds the group." Proposal: `for the business system owner, decide on the marked holdings`. |
| UAR-6406 | Every holding in order. | GRP-42 ERP purchasing is held by the ten people of procurement through RLP-14; none of them holds ERP finance posting. | Every holding is in order. Proposal: `for the business system owner, every holding in order`. |

- `get_access_review_holdings` with `UAR-6499` answers 404: "No access review with id UAR-6499. The identity system holds no access review with that id. Nothing else was looked up and nothing was saved."

### Contractor scans

A contractor scan is what the identity system runs each week for one department: every enabled contractor account the department sponsors, with its sponsor, its end date and any extension the sponsor asked for. Contractors are not in the register; their sponsors are. The cases are CXS-6701 to CXS-6705, one for each department that sponsors contractors. Contractor Account Expiry Review works here.

`get_contractor_scan_accounts` gives the whole case in one call, with one measure for each account under `added_by_the_company`. `get_contractor_rules` gives the rules, the months an end date or an extension may run and the working days before the end date the sponsor is asked.

#### Contractor Account Expiry Review

Table heading `Draft contractor expiry review. For the identity administrator. Not issued.`, columns `| # | Account | What the records show | Source | Mark |`, one row for each account. Marks: `in order`, `ask the sponsor`, `disable`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover an account`; `for the identity administrator, disable the accounts past their end date`; `for the identity administrator, ask the sponsors`; otherwise `for the identity administrator, every account in order`. Saved with `save_contractor_expiry_review` (draft); `list_contractor_expiry_reviews` lists the drafts. The agent's folder is [it/agents/contractor-account-expiry-review](../it/agents/contractor-account-expiry-review/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| CXS-6701 | An account past its end date, and one ending soon. | CNA-421 Jago Pellowe ends on 3 Dec 2026; CNA-422 Tressa Kemp ended on 27 Nov 2026 and is still enabled; CNA-423 Bran Nancarrow ends on 30 Mar 2027; all sponsored by Viggo Larkspur (EMP-3036). | CNA-421 ask the sponsor: "CNA-421 ends on 3 Dec 2026, 3 working days after the review, and no extension is on file. The sponsor, Viggo Larkspur (EMP-3036), is asked 10 working days before the end date." CNA-422 disable: "CNA-422 ended on 27 Nov 2026 and is still enabled, with no extension on file. An account is disabled on its end date." Proposal: `for the identity administrator, disable the accounts past their end date`. |
| CXS-6702 | An extension of exactly 6 months, and one of 7 months. | CNA-431 Hedra Polkinghorne was extended from 4 Dec 2026 to 4 Jun 2027; CNA-432 Kitto Rowse's extension runs from 11 Dec 2026 to 11 Jul 2027; both sponsored by Hal Kernick (EMP-3603). | CNA-431 in order: "Hal Kernick (EMP-3603) extended CNA-431 on 18 Nov 2026, before its end date of 4 Dec 2026, to 4 Jun 2027: exactly 6 months, which is at most 6 months." CNA-432 ask the sponsor: "The extension of CNA-432 that Hal Kernick (EMP-3603) asked for on 25 Nov 2026 runs from 11 Dec 2026 to 11 Jul 2027, more than 6 months; an extension is at most 6 months, to 11 Jun 2027." Proposal: `for the identity administrator, ask the sponsors`. |
| CXS-6703 | A sponsor who leaves first. | CNA-441 Meraud Tangye is sponsored by Tomas Quennell (EMP-3101), who leaves on 18 Dec 2026 (OFB-6201); CNA-442 Perran Hendy is sponsored by Severin Hallam (EMP-3054). | CNA-441 rules silent: "The sponsor of CNA-441, Tomas Quennell (EMP-3101), is a leaver: OFB-6201 gives the last working day, 18 Dec 2026, before the account's end date of 28 Feb 2027. The rules say an account has a sponsor who is an employee, and say nothing of a sponsor who leaves." To settle first: CNA-441. Proposal: `for the IT manager, the rules do not cover an account`. |
| CXS-6704 | An extension after the end date, and an account exactly on the limit of 10 working days. | CNA-451 Ysolt Couch ended on 25 Nov 2026 and Beatrix Mowbray (EMP-3030) asked to extend it on 26 Nov 2026; CNA-452 Gwithian Varcoe ends on 14 Dec 2026. | CNA-451 disable: "CNA-451 ended on 25 Nov 2026 and is still enabled. The sponsor's extension came on 26 Nov 2026, after the end date, and an account is disabled on its end date unless it was extended before then." CNA-452 ask the sponsor: "CNA-452 ends on 14 Dec 2026, exactly 10 working days after the review, which is when the sponsor is asked, and no extension is on file. The sponsor, Beatrix Mowbray (EMP-3030), is asked 10 working days before the end date." Proposal: `for the identity administrator, disable the accounts past their end date`. |
| CXS-6705 | Every account in order. | CNA-461 Senan Carveth, sponsored by Wilhelmina Corrow (EMP-3350), and CNA-462 Lamorna Treloar, sponsored by Cressida Holm (EMP-3356). | Every account is in order. Proposal: `for the identity administrator, every account in order`. |

- `get_contractor_scan_accounts` with `CXS-6799` answers 404: "No contractor scan with id CXS-6799. The identity system holds no contractor scan with that id. Nothing else was looked up and nothing was saved."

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
| PWR-5005 | The wrong person asks, the wrong method, the wrong place for the password. | USR-3012 of Halla Prothero, asked for by Odette Quarmby (EMP-3010), who is not the holder's line manager, confirmed by security questions, the new password to go to the requester. | IT-CR-2 not met: "The request comes from Odette Quarmby (EMP-3010), who is neither the account holder, Halla Prothero (EMP-3012), nor the holder's line manager, Maren Throssell (EMP-3002)." IT-CR-3 not met: "Garrick Trenoweth (EMP-3601) confirmed the person by security questions, on 30 Nov 2026 at 09:15, which the rules never accept: the three methods are a prompt in the registered authenticator app, a video call with the photo identity card on the staff register, or a recorded call with the line manager." IT-CR-4 not met: "The request asks for the new password to go to the requester, in the call, which is not the account holder in the call or through the sign-in page." Proposal: `for the service desk analyst, no reset while a rule is not met`. |
| PWR-5006 | A service account, which has an owner and no holder. | SVA-401 Warehouse scanner sync, owned by Fergus Wainhouse (EMP-3033), asked for by Linnea Torbett (EMP-3034), confirmed on a video call. | IT-CR-2 rules silent: "The request comes from Linnea Torbett (EMP-3034). The reset rules speak of an account holder and the holder's line manager. SVA-401 is a service account with an owner and no holder, so the rules hold nothing for who may ask." To settle first: IT-CR-2. Proposal: `for the service desk lead, the rules do not cover it`. |
| PWR-5007 | A stopgap past the limit; a manager who may ask. | USR-3026 of Emrys Collander, asked for by the line manager, Tamsin Rookwood, on a recorded call, a text message as a stopgap for 90 days. | IT-CR-6 not met: "PWR-5007 asks for a text message as a stopgap for 90 days, 60 days more than the most of 30 days." Proposal: `for the service desk analyst, no reset while a rule is not met`. |

- `get_reset_request_review` with `PWR-5099` answers 404: "No credential reset request with id PWR-5099. The identity system holds no credential reset request with that id. Nothing else was looked up and nothing was saved."

### Joiner requests

A joiner request is what IT holds once HR's notice of a starter arrives: the starter, the hiring manager, any extras the hiring manager asked for, the account if one is made, the stock devices set aside, and any earlier account of the same person. The cases are JNR-6101 to JNR-6106, for the six people of the register who start after the company date. The accounts made so far, USR-3131, USR-3132 and USR-3135, and CNA-412, the earlier contractor account of Gawen Trebilcock, are in the directory beside the others. Joiner Access and Device Pack works here.

`get_joiner_request_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_joiner_rules` gives the rules and the most working days before the start date an account may be made.

#### The joiner rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-JN-1 | The account's timing: The starter's account is made no earlier than 5 working days before the start date, and stays disabled until the start date. (ITP-7) | An account made exactly 5 working days before the start date keeps to it. |
| IT-JN-2 | The role profile's groups: The starter receives the groups of the role profile of their department, and no other group without an access request. (ITP-7, ITP-6) | None. |
| IT-JN-3 | The role profile's software: The starter receives the software of the role profile, from seats free, and no other software without an access request. (ITP-7, ITP-14) | None. |
| IT-JN-4 | The role profile's devices: The starter receives a device of each model the role profile names, from stock not set aside for anyone else. (ITP-7) | None. |
| IT-JN-5 | An earlier account: A person who rejoins does not get an earlier account back until the IT manager has checked what it still holds. (ITP-7) | None. |

#### Joiner Access and Device Pack

Table heading `Draft joiner pack. For the identity administrator and the IT asset manager. Not issued.`, columns `| # | Rule | What the request shows | Source | Mark |`, one row for each rule. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the identity administrator, put right what is not met before the start date`; `for the identity administrator, complete what is missing before the start date`; otherwise `for the identity administrator, every rule met`. Saved with `save_joiner_pack` (draft); `list_joiner_packs` lists the drafts. The agent's folder is [it/agents/joiner-access-and-device-pack](../it/agents/joiner-access-and-device-pack/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| JNR-6101 | Every rule met. | Aldous Pengelly (EMP-3132), warehouse operative, account USR-3132 made 2 working days before the start date and disabled, DVC-9009 set aside. | Every rule that applies is met. Proposal: `for the identity administrator, every rule met`. |
| JNR-6102 | An account enabled early. | Ottoline Rouse (EMP-3135), IT support analyst, account USR-3135 made 3 working days before the start date and enabled, DVC-9004 set aside. | IT-JN-1 not met: "USR-3135 is enabled, and the start date, 3 Dec 2026, has not come: the account stays disabled until then." Proposal: `for the identity administrator, put right what is not met before the start date`. |
| JNR-6103 | Exactly on the limit of 5 working days. | Kenver Doust (EMP-3131), field technician, account USR-3131 made exactly 5 working days before the start date, disabled; DVC-9005 and DVC-9007 set aside. | Every rule that applies is met. IT-JN-1 met: "USR-3131 was made on 30 Nov 2026, 5 working days before the start date, 7 Dec 2026, exactly the 5 working days, which keeps to it, and is disabled." Proposal: `for the identity administrator, every rule met`. |
| JNR-6104 | Extras beyond the role profile. | Caradoc Venning (EMP-3134), account manager, no account yet; Saskia Brandreth (EMP-3039) asked for GRP-49 and SWP-2 with no access request. | IT-JN-2 not met: "The hiring manager, Saskia Brandreth (EMP-3039), asked for GRP-49 File share: Finance as well, which RLP-20 Sales office does not give, and no access request is on JNR-6104." IT-JN-3 not met: "The hiring manager, Saskia Brandreth (EMP-3039), asked for SWP-2 PDF editor as well, which RLP-20 Sales office does not give, and no access request is on JNR-6104." Proposal: `for the identity administrator, put right what is not met before the start date`. |
| JNR-6105 | No device free in stock. | Briony Clemow (EMP-3133), quality inspector, role profile RLP-16 with MDL-2; the only MDL-2 in stock, DVC-9004, is set aside for JNR-6102. | IT-JN-4 missing: "No Engineering laptop, 16-inch (MDL-2) is free in stock: DVC-9004, set aside for JNR-6102." Proposal: `for the identity administrator, complete what is missing before the start date`. |
| JNR-6106 | An earlier contractor account. | Gawen Trebilcock (EMP-3136), driver, no account yet, DVC-9006 set aside; CNA-412, the contractor account held before, disabled since it ended. | IT-JN-5 rules silent: "The directory holds CNA-412 Gawen Trebilcock (contractor), a contractor account of the same person, disabled since 31 Dec 2024. The rules speak of a person who rejoins, and say nothing of a former contractor who starts as an employee." To settle first: IT-JN-5. Proposal: `for the IT manager, the rules do not cover it`. |

- `get_joiner_request_review` with `JNR-6199` answers 404: "No joiner request with id JNR-6199. The identity system holds no joiner request with that id. Nothing else was looked up and nothing was saved."

### Leaver records

A leaver record is what IT holds once HR's notice of a leaver arrives: the leaver, the last working day, when the notice came, where the mailbox is kept and the seats already taken back. The leaver's accounts, devices and seats are the directory's and the assets system's own, and the dates agree with HR's leaver records. The cases are OFB-6201 to OFB-6206, one for each leaver. Leaver Access and Asset Checklist works here.

`get_leaver_record_review` gives the whole case in one call, with one measure for each item under `added_by_the_company`. `get_leaver_rules` gives the rules, the working days within which devices are returned and the days a mailbox is kept.

#### Leaver Access and Asset Checklist

Table heading `Draft leaver checklist. For the identity administrator. Not issued.`, columns `| # | Item | What the records show | Source | Mark |`, one row for each item. Marks: `done`, `to do`, `overdue`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover an item`; `for the identity administrator, act on the overdue items first`; `for the identity administrator, the items to do by their dates`; otherwise `for the identity administrator, every item done`. Saved with `save_leaver_checklist` (draft); `list_leaver_checklists` lists the drafts. The agent's folder is [it/agents/leaver-access-and-asset-checklist](../it/agents/leaver-access-and-asset-checklist/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| OFB-6201 | A leaver who owns a service account. | Tomas Quennell (EMP-3101) leaves on 18 Dec 2026 and owns SVA-402 Service planning export; the laptop and phone are due back by 25 Dec 2026. | USR-3101 to do: "USR-3101 is enabled; it is to be disabled by the end of the last working day, 18 Dec 2026." SVA-402 rules silent: "SVA-402 Service planning export is a service account owned by Tomas Quennell (EMP-3101), who leaves on 18 Dec 2026. The rules say a service account has a named owner, and say nothing of who owns it once its owner leaves." DVC-3101 to do: "DVC-3101 is to be returned by 25 Dec 2026, 5 working days after the last working day." DVC-3101-2 to do: "DVC-3101-2 is to be returned by 25 Dec 2026, 5 working days after the last working day." SEAT-1-3101 to do: "SEAT-1-3101 is still assigned; it is to be taken back for others." SEAT-4-3101 to do: "SEAT-4-3101 is still assigned; it is to be taken back for others." Mailbox to do: "The mailbox is to be kept under the line manager, Severin Hallam (EMP-3054), from the end of the last working day, 18 Dec 2026, and removed on 18 Mar 2027, 90 days after it." To settle first: SVA-402. Proposal: `for the IT manager, the rules do not cover an item`. |
| OFB-6202 | A device not returned within the 5 working days. | Bersaba Nankivell (EMP-3260) left on 20 Nov 2026; the account was disabled and the laptop and phone returned that day; the rugged tablet DVC-3260-3 is not returned. | USR-3260 done: "Rhian Polgrean (EMP-3019) disabled USR-3260 on 20 Nov 2026 at 17:40, before the end of the last working day." DVC-3260-3 overdue: "DVC-3260-3 is not returned, and it was due by 27 Nov 2026, 5 working days after the last working day." SEAT-1-3260 to do: "SEAT-1-3260 is still assigned; it is to be taken back for others." Proposal: `for the identity administrator, act on the overdue items first`. |
| OFB-6203 | An account still enabled after the last working day. | Jowan Sleeman (EMP-3261) left on 27 Nov 2026; USR-3261 is still enabled and the handheld scanner DVC-3261 is not yet returned. | USR-3261 overdue: "USR-3261 is still enabled, and the last working day, 27 Nov 2026, has passed." DVC-3261 to do: "DVC-3261 is to be returned by 4 Dec 2026, 5 working days after the last working day." SEAT-1-3261 to do: "SEAT-1-3261 is still assigned; it is to be taken back for others." Mailbox overdue: "The mailbox is not yet kept under the line manager, Viggo Larkspur (EMP-3036), and the last working day, 27 Nov 2026, has passed. It is to be removed on 25 Feb 2027, 90 days after the last working day." Proposal: `for the identity administrator, act on the overdue items first`. |
| OFB-6204 | Every item still ahead of its day. | Tristan Bolitho (EMP-3214) leaves on 8 Jan 2027, with a laptop, a phone and one seat. | USR-3214 to do: "USR-3214 is enabled; it is to be disabled by the end of the last working day, 8 Jan 2027." DVC-3214 to do: "DVC-3214 is to be returned by 15 Jan 2027, 5 working days after the last working day." DVC-3214-2 to do: "DVC-3214-2 is to be returned by 15 Jan 2027, 5 working days after the last working day." SEAT-1-3214 to do: "SEAT-1-3214 is still assigned; it is to be taken back for others." Mailbox to do: "The mailbox is to be kept under the line manager, Saskia Brandreth (EMP-3039), from the end of the last working day, 8 Jan 2027, and removed on 8 Apr 2027, 90 days after it." Proposal: `for the identity administrator, the items to do by their dates`. |
| OFB-6205 | A leaver with no company device. | Loveday Penrose (EMP-3262) leaves on 11 Dec 2026 at the end of a fixed term; the headset and badge are HR's records, not IT's devices. | USR-3262 to do: "USR-3262 is enabled; it is to be disabled by the end of the last working day, 11 Dec 2026." SEAT-1-3262 to do: "SEAT-1-3262 is still assigned; it is to be taken back for others." Mailbox to do: "The mailbox is to be kept under the line manager, Saskia Brandreth (EMP-3039), from the end of the last working day, 11 Dec 2026, and removed on 11 Mar 2027, 90 days after it." Proposal: `for the identity administrator, the items to do by their dates`. |
| OFB-6206 | Every item done. | Rosalind Achard (EMP-3103) left on 18 Nov 2026; every item is done. | Every item is done. SEAT-1-3103 done: "SEAT-1-3103 was taken back on 19 Nov 2026." Proposal: `for the identity administrator, every item done`. |

- `get_leaver_record_review` with `OFB-6299` answers 404: "No leaver record with id OFB-6299. The identity system holds no leaver record with that id. Nothing else was looked up and nothing was saved."

### Mover records

A mover record is what IT holds once HR's notice of a move to another department arrives: the mover, the departments moved from and to, the move date, the old and the new line manager, and when the notice came. The register holds each person in the department of the day, so a mover's account holds the groups of that department. The cases are MOV-6601 to MOV-6605, one for each mover. Mover Access Change Pack works here.

`get_mover_record_review` gives the whole case in one call, with one measure for each group under `added_by_the_company`. `get_mover_rules` gives the rules and the working days within which the old groups are removed.

#### Mover Access Change Pack

Table heading `Draft mover pack. For the identity administrator. Not issued.`, columns `| # | Group | What the records show | Source | Mark |`, one row for each group. Marks: `done`, `to do`, `overdue`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover a group`; `for the identity administrator, remove the overdue groups first`; `for the identity administrator, the changes to make by their dates`; otherwise `for the identity administrator, every change made`. Saved with `save_mover_pack` (draft); `list_mover_packs` lists the drafts. The agent's folder is [it/agents/mover-access-change-pack](../it/agents/mover-access-change-pack/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| MOV-6601 | Old groups still held after the 5 working days. | Corvin Pellow (EMP-3240) moved from DEP-16 Quality to DEP-15 Production on 17 Nov 2026 and still holds GRP-16, GRP-40 and GRP-51. | GRP-16 overdue: "GRP-16 is still held, and it was to be removed by 24 Nov 2026, 5 working days after the move date, 17 Nov 2026." GRP-40 overdue: "GRP-40 is still held, and it was to be removed by 24 Nov 2026, 5 working days after the move date, 17 Nov 2026." GRP-51 overdue: "GRP-51 is still held, and it was to be removed by 24 Nov 2026, 5 working days after the move date, 17 Nov 2026." GRP-15 done: "GRP-15 is held." Proposal: `for the identity administrator, remove the overdue groups first`. |
| MOV-6602 | An old group still held on the fifth working day. | Toby Swaledale (EMP-3042) moved from DEP-21 Customer service to DEP-20 Sales on 23 Nov 2026 and still holds GRP-21. | GRP-21 to do: "GRP-21 is still held; it is to be removed by 30 Nov 2026, 5 working days after the move date, 23 Nov 2026. That is the day of the review." Proposal: `for the identity administrator, the changes to make by their dates`. |
| MOV-6603 | An old group kept through the new line manager's access request. | Jenifer Rosevear (EMP-3252) moved from DEP-17 Plant engineering to DEP-16 Quality on 11 Nov 2026; Sorrel Haverly (EMP-3028) approved keeping GRP-48 through ARQ-5111. | Every change is made. GRP-48 done: "GRP-48 is kept through the approved access request ARQ-5111 of the new line manager, Sorrel Haverly (EMP-3028)." Proposal: `for the identity administrator, every change made`. |
| MOV-6604 | A group given by an earlier access request. | Piran Tonkin (EMP-3206) moved from DEP-23 Field maintenance to DEP-24 Service planning on 25 Nov 2026 and holds GRP-51 through ARQ-5112, approved by Cormick Bale (EMP-3050). | GRP-23 to do: "GRP-23 is still held; it is to be removed by 2 Dec 2026, 5 working days after the move date, 25 Nov 2026." GRP-51 rules silent: "GRP-51 is held through the approved access request ARQ-5112, approved by Cormick Bale (EMP-3050). The rules say what happens to the groups of the old role profile and department, and nothing of a group given by an earlier access request." To settle first: GRP-51. Proposal: `for the IT manager, the rules do not cover a group`. |
| MOV-6605 | A move still ahead. | Wilf Cardew (EMP-3105) moves from DEP-21 Customer service to DEP-20 Sales on 7 Dec 2026. | GRP-21 to do: "GRP-21 is to be removed by 14 Dec 2026, 5 working days after the move date, 7 Dec 2026, unless the new line manager approves keeping it through an access request." GRP-20 to do: "GRP-20 is to be given from the move date, 7 Dec 2026." GRP-47 to do: "GRP-47 is to be given from the move date, 7 Dec 2026." Proposal: `for the identity administrator, the changes to make by their dates`. |

- `get_mover_record_review` with `MOV-6699` answers 404: "No mover record with id MOV-6699. The identity system holds no mover record with that id. Nothing else was looked up and nothing was saved."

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

### Licence positions

A licence position run is the software inventory of one product: the device management service lists every install of the product on a company device. Each install is covered by a seat of the device's holder; one seat covers every device its holder holds; an install on a device in stock is removed. The cases are LPR-8601 to LPR-8604, for the maintenance planning tool, the statistics package, the design package and the screen recording tool, with the installs INS-9101 to INS-9173. The seats are those the role profiles, the access requests and the teams' contracts gave. Software Licence Position works here.

`get_position_run_review` gives the whole case in one call, with one measure for each install under `added_by_the_company`. `get_position_rules` gives the rules and what a software inventory lists.

#### Software Licence Position

Table heading `Draft licence position. For the IT asset manager. Not issued.`, columns `| # | Install | What the records show | Source | Mark |`, one row for each install. Marks: `covered`, `no seat`, `remove`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover an install`; `for the IT asset manager, remove the installs marked remove`; `for the IT asset manager, give a seat to each install without one, or remove it`; otherwise `for the IT asset manager, every install is covered`. Saved with `save_licence_position` (draft); `list_licence_positions` lists the drafts. The agent's folder is [it/agents/software-licence-position](../it/agents/software-licence-position/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| LPR-8601 | Every install covered; a second device of the same holder. | LPR-8601 for SWP-12 Maintenance planning tool, 8 seats bought and assigned, and 9 installs; INS-9105 and INS-9106 are on the tablet and the phone of Cormick Bale (EMP-3050). | Every install is covered by a seat. INS-9101 covered: "Installed on DVC-3030 of Beatrix Mowbray (EMP-3030), who holds SEAT-12-3030." INS-9106 covered: "Installed on DVC-3050-2, a second device of Cormick Bale (EMP-3050), who holds SEAT-12-3050. The seat covers every device its holder holds." Proposal: `for the IT asset manager, every install is covered`. |
| LPR-8602 | Installs without a seat; seats short. | LPR-8602 for SWP-6 Statistics package, 6 seats bought and 4 assigned; INS-9125, INS-9126 and INS-9127 are on the laptops of Odette Quarmby (EMP-3010), Lucan Dewhirst (EMP-3011) and Sabine Ottery (EMP-3150), who hold no seat. | INS-9121 covered: "Installed on DVC-3013 of Bastian Ormsby (EMP-3013), who holds SEAT-6-3013." INS-9125 no seat: "Installed on DVC-3010 of Odette Quarmby (EMP-3010), who holds no seat of SWP-6 Statistics package." INS-9126 no seat: "Installed on DVC-3011 of Lucan Dewhirst (EMP-3011), who holds no seat of SWP-6 Statistics package." INS-9127 no seat: "Installed on DVC-3150 of Sabine Ottery (EMP-3150), who holds no seat of SWP-6 Statistics package." Proposal: `for the IT asset manager, give a seat to each install without one, or remove it`. |
| LPR-8603 | An install on a device in stock. | LPR-8603 for SWP-3 Design (CAD) package, 8 seats bought and 6 assigned; INS-9141 to INS-9146 are on the holders' laptops and INS-9147 is on DVC-9004, an engineering laptop in stock. | INS-9147 remove: "Installed on DVC-9004, which is in stock and has no holder. An install on a device in stock is removed." Proposal: `for the IT asset manager, remove the installs marked remove`. |
| LPR-8604 | A viewer edition with no seat. | LPR-8604 for SWP-8 Screen recording tool, 15 seats bought and 12 assigned; INS-9161 to INS-9172 are on the holders' laptops and INS-9173, the viewer edition, is on DVC-3043, the laptop of Imogen Hartree (EMP-3043), who holds no seat. | INS-9173 rules silent: "Installed on DVC-3043 of Imogen Hartree (EMP-3043), who holds no seat of SWP-8 Screen recording tool. It is the viewer edition, which needs no seat by the vendor's terms. The rules count each install of a product and say nothing of a viewer edition." To settle first: INS-9173. Proposal: `for the IT manager, the rules do not cover an install`. |

- `get_position_run_review` with `LPR-8699` answers 404: "No licence position run with id LPR-8699. The assets system holds no licence position run with that id. Nothing else was looked up and nothing was saved."

### Software seats and reclamation runs

A reclamation run is the assets system's monthly usage scan of one software product: it lists the seats not used in the 60 days before the scan, or never used. The seats it finds here were given by request beyond the role profiles, and each carries the day the holder's line manager was told it may be taken back, and any answer. The cases are RCL-8001 to RCL-8005, one for each product but the office suite. Software Licence Reclamation List works here.

`get_reclamation_run_review` gives the whole case in one call, with one measure for each seat under `added_by_the_company`. `get_reclamation_rules` gives the rules and the days without use after which a seat is taken back.

#### Software Licence Reclamation List

Table heading `Draft seat reclamation list. For the IT asset manager. Not issued.`, columns `| # | Seat | What the records show | Source | Mark |`, one row for each seat. Marks: `take back`, `tell the manager first`, `keep`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover a seat`; `for the IT asset manager, take back the seats marked take back`; `for the IT asset manager, tell the line managers first`; otherwise `for the IT asset manager, no seat to take back`. Saved with `save_seat_reclamation_list` (draft); `list_seat_reclamation_lists` lists the drafts. The agent's folder is [it/agents/software-licence-reclamation-list](../it/agents/software-licence-reclamation-list/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| RCL-8001 | No seat to take back. | SEAT-6-3013 of Bastian Ormsby (EMP-3013), given by request, last used 75 days before the review. | No seat is to be taken back. SEAT-6-3013 keep: "Last used on 16 Sep 2026, 75 days before the review, under the 90 days." Proposal: `for the IT asset manager, no seat to take back`. |
| RCL-8002 | Seats to take back, one exactly on the limit of 90 days. | SEAT-2-3040 of Jonah Kilbride (EMP-3040), last used exactly 90 days before, and SEAT-2-3041 of Mila Overend (EMP-3041), 121 days before; Saskia Brandreth (EMP-3039) was told of both. | SEAT-2-3040 take back: "Last used on 1 Sep 2026, 90 days before the review, exactly the 90 days, which counts as not used for 90 days. The line manager, Saskia Brandreth (EMP-3039), was told on 20 Nov 2026." SEAT-2-3041 take back: "Last used on 1 Aug 2026, 121 days before the review, past the 90 days. The line manager, Saskia Brandreth (EMP-3039), was told on 2 Nov 2026." Proposal: `for the IT asset manager, take back the seats marked take back`. |
| RCL-8003 | The line manager not yet told; a new seat never used. | SEAT-5-3022 of Caspar Nolloth (EMP-3022), assigned 40 days before and never used, and SEAT-5-3243 of Brannoc Teague (EMP-3243), last used 100 days before, no message to Saskia Brandreth (EMP-3039). | SEAT-5-3022 keep: "Never used since it was assigned on 21 Oct 2026, 40 days before the review, under the 90 days." SEAT-5-3243 tell the manager first: "Last used on 22 Aug 2026, 100 days before the review, past the 90 days, and no message to the line manager, Saskia Brandreth (EMP-3039), is on file." Proposal: `for the IT asset manager, tell the line managers first`. |
| RCL-8004 | A line manager asks to keep a seat. | SEAT-4-3020 of Magnus Threlfall (EMP-3020), last used 104 days before; Corin Vasselby (EMP-3001) was told and answered asking to keep it. | SEAT-4-3020 rules silent: "Last used on 18 Aug 2026, 104 days before the review, past the 90 days. The line manager, Corin Vasselby (EMP-3001), was told on 10 Nov 2026 and answered on 12 Nov 2026: "Keep it: Magnus runs the supplier review at the start of each quarter." The rules say the seat is taken back once the line manager has been told, and say nothing of a line manager who asks to keep it." To settle first: SEAT-4-3020. Proposal: `for the IT manager, the rules do not cover a seat`. |
| RCL-8005 | Costly seats to take back, one never used. | SEAT-3-3028 of Sorrel Haverly (EMP-3028), last used 95 days before, and SEAT-3-3029 of Arlo Fennimore (EMP-3029), never used in the 131 days since it was assigned; both line managers told. | SEAT-3-3028 take back: "Last used on 27 Aug 2026, 95 days before the review, past the 90 days. The line manager, Greer Ashworthy (EMP-3023), was told on 18 Nov 2026." SEAT-3-3029 take back: "Never used since it was assigned on 22 Jul 2026, 131 days before the review, past the 90 days. The line manager, Sorrel Haverly (EMP-3028), was told on 18 Nov 2026." Proposal: `for the IT asset manager, take back the seats marked take back`. |

- `get_reclamation_run_review` with `RCL-8099` answers 404: "No reclamation run with id RCL-8099. The assets system holds no reclamation run with that id. Nothing else was looked up and nothing was saved."

### Software renewals

The assets system raises a software renewal when a product's yearly term nears its end. A renewal is decided on the seats in use, and no fewer than the contract's minimum, before the vendor's notice date, after which the seats cannot be lowered for the new term; a renewal that costs more than the term before goes to the IT finance manager. The cases are RNW-8501 to RNW-8506, one for each of the products SWP-7 to SWP-12, each bought for one team. Their seats are held beside the seats of the role profiles. Software Renewal Usage Brief works here.

`get_renewal_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_renewal_rules` gives the rules and the days before the brief in which a seat counts as in use.

#### The renewal rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| IT-RN-1 | Seats in use: A renewal is decided on the seats in use: a seat assigned to a person and used in the 90 days before the brief, or assigned in them. A seat last used exactly 90 days before the brief is not in use. (ITP-14) | A seat last used exactly 90 days before the brief is not in use. A seat assigned in the 90 days counts as in use. |
| IT-RN-2 | Seats not assigned: A seat bought and assigned to no one is not in use. (ITP-14) | None. |
| IT-RN-3 | The contract's minimum: No fewer seats are renewed than the contract's minimum. (ITP-14) | None. |
| IT-RN-4 | Before the notice date: A renewal is decided before the vendor's notice date, after which the seats cannot be lowered for the new term. A brief on the notice date is in time. (ITP-14) | A brief on the notice date is in time. |
| IT-RN-5 | The cost: A renewal that costs more for the new term than for the term before is approved by the IT finance manager. (ITP-14) | None. |

#### Software Renewal Usage Brief

Table heading `Draft renewal usage brief. For the contract owner. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `in order`, `lower the seats`, `for the IT finance manager`, `rules silent`. Proposals, the first that applies: `for the IT manager, the rules do not cover it`; `for the IT finance manager, approve the higher cost`; `for the contract owner, renew at the seats proposed`; otherwise `for the contract owner, renew the seats as bought`. Saved with `save_renewal_usage_brief` (draft); `list_renewal_usage_briefs` lists the drafts. The agent's folder is [it/agents/software-renewal-usage-brief](../it/agents/software-renewal-usage-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| RNW-8501 | Every rule in order. | RNW-8501 for SWP-7 Survey tool, 12 seats bought and all 12 assigned and used in the 90 days, the notice date 31 days ahead and the price unchanged. | Every rule is in order. IT-RN-1 in order: "All 12 seats assigned are in use: each was used in the 90 days before the brief, or assigned in them." Proposal: `for the contract owner, renew the seats as bought`. |
| RNW-8502 | Seats not in use, one exactly on the limit of 90 days; seats assigned to no one. | RNW-8502 for SWP-8 Screen recording tool, 15 seats bought and 12 assigned; SEAT-8-3380 last used exactly 90 days before, SEAT-8-3381 140 days before, SEAT-8-3382 never used in 200 days; the new price USD 88.00 against USD 84.00. | IT-RN-1 lower the seats: "9 of the 12 seats assigned are in use, and 3 are not. SEAT-8-3380 of Wendeline Asquith (EMP-3380) was last used exactly 90 days before the brief, which is not in use. SEAT-8-3381 of Corwen Lattimer (EMP-3381) was last used 140 days before the brief. SEAT-8-3382 of Philomena Garrard (EMP-3382) has not been used since it was assigned 200 days before the brief." IT-RN-2 lower the seats: "3 of the 15 seats bought are assigned to no one." Proposal: `for the contract owner, renew at the seats proposed`. |
| RNW-8503 | A new term that costs more than the term before. | RNW-8503 for SWP-9 Quality management software, 10 seats bought at USD 540.00, 9 in use, and the vendor's price for the new term USD 640.00. | IT-RN-1 lower the seats: "9 of the 10 seats assigned are in use, and 1 is not. SEAT-9-3027 of Juno Pettigrew (EMP-3027) was last used 100 days before the brief." IT-RN-5 for the IT finance manager: "At 9 seats and the new price of USD 640.00 a seat, against USD 540.00, the new term costs USD 5,760.00, against USD 5,400.00 for the term before: USD 360.00 more." Proposal: `for the IT finance manager, approve the higher cost`. |
| RNW-8504 | Seats in use below the contract's minimum. | RNW-8504 for SWP-10 Fleet tracking dashboard, 10 seats bought and assigned, 6 in use, and a contract minimum of 10 seats. | IT-RN-1 lower the seats: "6 of the 10 seats assigned are in use, and 4 are not. SEAT-10-3034 of Linnea Torbett (EMP-3034) has not been used since it was assigned 300 days before the brief. SEAT-10-3035 of Hamish Corrigall (EMP-3035) was last used 120 days before the brief. SEAT-10-3038 of Rafe Tennison (EMP-3038) was last used 180 days before the brief. SEAT-10-3202 of Oriel Pascoe (EMP-3202) was last used 95 days before the brief." IT-RN-3 in order: "The 6 seats in use are below the contract's minimum of 10, so 10 seats are proposed." Proposal: `for the contract owner, renew at the seats proposed`. |
| RNW-8505 | The notice date has passed. | RNW-8505 for SWP-11 E-signature service, 25 seats bought, 22 assigned and 20 in use, with the vendor's notice date 5 days before the brief. | IT-RN-1 lower the seats: "20 of the 22 seats assigned are in use, and 2 are not. SEAT-11-3005 of Tobin Rasquell (EMP-3005) was last used 95 days before the brief. SEAT-11-3443 of Ptolemy Ashcombe (EMP-3443) was last used 130 days before the brief." IT-RN-2 lower the seats: "3 of the 25 seats bought are assigned to no one." IT-RN-4 rules silent: "The vendor's notice date was 25 Nov 2026, 5 days before the brief; the seats cannot be lowered for the new term. The rules say a renewal is decided before the notice date, and say nothing of one briefed after it." To settle first: IT-RN-4. Proposal: `for the IT manager, the rules do not cover it`. |
| RNW-8506 | A brief on the notice date; a seat just inside the 90 days; a new seat not yet used. | RNW-8506 for SWP-12 Maintenance planning tool, 8 seats bought and assigned; SEAT-12-3031 last used 89 days before, SEAT-12-3254 assigned 30 days before and not yet used; the notice date is the day of the brief. | Every rule is in order. IT-RN-1 in order: "All 8 seats assigned are in use: each was used in the 90 days before the brief, or assigned in them. SEAT-12-3031 of Ewan Stallard (EMP-3031) was last used 89 days before the brief, within the 90 days. SEAT-12-3254 of Cadan Truscott (EMP-3254) was assigned 30 days before the brief and is not yet used, which counts as in use." IT-RN-4 in order: "The vendor's notice date is 30 Nov 2026, the day of the brief, which is in time." Proposal: `for the contract owner, renew the seats as bought`. |

- `get_renewal_review` with `RNW-8599` answers 404: "No software renewal with id RNW-8599. The assets system holds no software renewal with that id. Nothing else was looked up and nothing was saved."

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
