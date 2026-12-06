# AI agents for IT: 37 examples with tests

Thirty-seven AI agent examples for an IT department: service desk ticket triage and replies, access requests, joiner, mover and leaver packs, incident investigation and root cause analysis, change risk checks, patch plans, software licence (license) positions, cloud cost anomalies and more.

They are built on the Katonic platform and specified against the IT systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md). Its IT department runs a service desk, the directory and its accounts, the laptops, tablets, phones and software of some 170 people, the servers, network and backups of three sites, and four cloud accounts.

The company's IT systems run with their tests in [demo-company-it](../demo-company-it/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the IT department, and a named person decides. No agent resets a password, grants or removes access, unlocks or disables an account, closes a ticket, approves a change, buys, reclaims or wipes anything, resizes or stops a cloud resource, or publishes an article. The last line of every reply hands the decision to a named role.

## Four things to know before you read the table

- **Thirty-six workflows of fixed steps, nine of them with a model step, and one chat agent.** A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved. Where a step reads free text, such as a ticket's words or an incident's timeline, a model picks from a closed list and copies words, and code checks its answer before anything is saved. IT How-To and Policy Q&A is a chat agent over the IT help pages: the clauses of the IT policy and the how-to pages.
- **The system does the sums.** Days, working days, hours, counts, costs and differences come from the company's IT systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.** A text message as a stopgap for exactly 30 days keeps to the most.
- **Every rule comes from the IT policy.** The company's IT policy is in the service desk system, and each rule an agent measures names its clause.

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
| | **Service desk** | | |
| 1 | [Service Desk Ticket Triage](agents/service-desk-ticket-triage/) | Proposes a new ticket's category, impact and urgency from its own words, with the priority from the matrix and the group of the category, before the service desk lead accepts or changes the triage | Workflow, event-triggered |
| 2 | [Service Desk Reply Draft](agents/service-desk-reply-draft/) | Drafts the reply to a staff question in the words of the one IT help page that answers it, flagging pages that disagree and records a page cannot answer, before the service desk analyst sends it | Workflow, event-triggered |
| 3 | [Ticket Resolution Notes Draft](agents/ticket-resolution-notes-draft/) | Drafts a resolved ticket's resolution note from its work notes, the cause, the fix and the person's confirmation each with the note it rests on, and the time to resolve against the target, before the technician closes the ticket | Workflow, event-triggered |
| 4 | [Service Desk Breach Risk List](agents/service-desk-breach-risk-list/) | Lists the open tickets of a support group's queue, marked past target, at risk, on track or rules silent, with the time left on each ticket's clock | Workflow, event-triggered |
| | **Identity and access** | | |
| 5 | [Credential Reset Request Check](agents/credential-reset-request-check/) | Checks a password reset or sign-in request against the reset rules before anyone resets anything; lists what is met, not met and missing | Workflow, event-triggered |
| 6 | [Application Access Request Preparation](agents/application-access-request-preparation/) | Prepares an access request for the approvers and the identity administrator; lists each access rule as met, not met or missing before anyone grants anything | Workflow, event-triggered |
| 7 | [Joiner Access and Device Pack](agents/joiner-access-and-device-pack/) | Prepares what a starter needs from the role profile, the account, groups, software and devices, and checks the joiner rules before the start date | Workflow, event-triggered |
| 8 | [Leaver Access and Asset Checklist](agents/leaver-access-and-asset-checklist/) | Lists every account, device, seat and the mailbox of a leaver, marked done, to do, overdue or rules silent, with the day each is due | Workflow, event-triggered |
| 9 | [Business System Access Review Preparation](agents/business-system-access-review-preparation/) | Lists every account that holds a sensitive or privileged group for the quarter's access review, marked in order, for the owner, for the IT manager or rules silent | Workflow, event-triggered |
| 10 | [Mover Access Change Pack](agents/mover-access-change-pack/) | Lists every group a move to another department changes, to remove or to give, marked done, to do, overdue or rules silent, with the day each is due | Workflow, event-triggered |
| 11 | [Contractor Account Expiry Review](agents/contractor-account-expiry-review/) | Lists the enabled contractor accounts a department sponsors, marked in order, ask the sponsor, disable or rules silent, with each end date and extension | Workflow, event-triggered |
| | **Incidents and problems** | | |
| 12 | [IT Incident Investigation Brief](agents/it-incident-investigation-brief/) | Drafts an incident's investigation brief from its reports, the symptom, the start, the reach and the change before each with the report it rests on, and the first response against the target, before the technician investigates | Workflow, event-triggered |
| 13 | [IT Root Cause Analysis Draft](agents/it-root-cause-analysis-draft/) | Drafts a problem record's root cause analysis from its timeline, the trigger, the cause, the detection and the recovery each with the entry it rests on, and the time to restore against the target, for the problem manager | Workflow, event-triggered |
| 14 | [IT Post-Incident Review Draft](agents/it-post-incident-review-draft/) | Drafts a major incident's post-incident review from the notes of its review meeting, what went well, what went badly and the action each with the note it rests on and no person named, for the major incident manager | Workflow, event-triggered |
| 15 | [IT Problem Record Proposal](agents/it-problem-record-proposal/) | Proposes whether a flagged item's repeat incidents or P1 call for a problem record, with the changes made before them, for the problem manager | Workflow, event-triggered |
| 16 | [IT Major Incident Update Draft](agents/it-major-incident-update-draft/) | Drafts the next update of an open major incident from the log of its call, where it stands, who is affected, what is done next and what people can do meanwhile each with the entry it rests on, for the major incident manager to send | Workflow, event-triggered |
| | **Changes** | | |
| 17 | [IT Change Risk Check](agents/it-change-risk-check/) | Checks a change request's risk, window, freezes, clashes and approval against the change rules before the change manager decides | Workflow, event-triggered |
| 18 | [IT Change Request Quality Check](agents/it-change-request-quality-check/) | Checks that a change request names what it changes, its risk, its test, its way back out, who does the work and who approved it, before the risk check | Workflow, event-triggered |
| 19 | [IT Post-Change Review](agents/it-post-change-review/) | Reviews a made change's time, outage, check after the work, back-out and the incidents of the 3 days after, before the change manager closes it | Workflow, event-triggered |
| | **Assets and licences** | | |
| 20 | [Software Licence Reclamation List](agents/software-licence-reclamation-list/) | Lists the seats of a software product not used for 90 days, marked take back, tell the manager first, keep or rules silent, with the year's cost of the seats to take back | Workflow, event-triggered |
| 21 | [Software Renewal Usage Brief](agents/software-renewal-usage-brief/) | Briefs a software renewal on the seats in use, the seats assigned to no one, the notice date and the cost of the new term, before the contract owner decides | Workflow, event-triggered |
| 22 | [Software Licence Position](agents/software-licence-position/) | Sets the installs of a software product against its seats, each marked covered, no seat, remove or rules silent, with the seats short and what they cost | Workflow, event-triggered |
| 23 | [IT Asset Register Reconciliation](agents/it-asset-register-reconciliation/) | Sets the asset register beside what the device management service saw, each difference marked no change, add a record, confirm the holder or rules silent | Workflow, event-triggered |
| 24 | [End-of-Support and Refresh List](agents/end-of-support-and-refresh-list/) | Lists the devices whose warranty or model support is ending, each marked replace, retire, not yet due or rules silent, with the cost of the replacements | Workflow, event-triggered |
| | **Devices** | | |
| 25 | [Patch Deployment Plan](agents/patch-deployment-plan/) | Prepares the ring-by-ring plan of a security update, with the day each ring is set for, the devices that have not taken it by holder and the exception of each device held back | Workflow, event-triggered |
| 26 | [Device Compliance Exception List](agents/device-compliance-exception-list/) | Lists the devices out of compliance by who keeps them, with the rule each fails and the exception on file, each marked in order, bring into compliance, exception ended, exception not valid or rules silent | Workflow, event-triggered |
| | **Infrastructure** | | |
| 27 | [Infrastructure Alert Digest](agents/infrastructure-alert-digest/) | Groups a night's monitoring alerts by configuration item and time, sets aside those inside a maintenance window and suggests a ticket for each group that calls for one | Workflow, event-triggered |
| 28 | [Backup Failure Review](agents/backup-failure-review/) | Lists each failed, missed or overdue backup of a night and each configuration item with no recent restore test, each marked in order, failed, missed, overdue, restore test due or rules silent | Workflow, event-triggered |
| | **Cloud** | | |
| 29 | [Cloud Rightsizing List](agents/cloud-rightsizing-list/) | Lists the resources of a cloud account to resize or shut down, with the use, the saving a month and the owner of each, each marked shut down, resize, no change or rules silent | Workflow, event-triggered |
| 30 | [Cloud Cost Anomaly Note](agents/cloud-cost-anomaly-note/) | Prepares a note for each daily cloud cost that breaks its expected range, with the deployment or tag change that matches it and who it goes to, each marked matched, no match, within range or rules silent | Workflow, event-triggered |
| 31 | [Cloud Cost Showback Report](agents/cloud-cost-showback-report/) | Prepares the month's allocation of a cloud account's bill by cost centre, with shared charges shared in proportion and untagged cost on its own line, each line marked allocated, untagged, untagged above the limit, tag not valid or rules silent | Workflow, event-triggered |
| 32 | [Cloud Commitment Purchase Brief](agents/cloud-commitment-purchase-brief/) | Briefs a proposal to buy cloud capacity ahead on the steady use, the commitments held, the cost, the saving and the break-even, before the IT finance manager decides | Workflow, event-triggered |
| | **Knowledge** | | |
| 33 | [IT Knowledge Article Draft](agents/it-knowledge-article-draft/) | Drafts a how-to page from a resolved ticket's work notes, the symptom, the cause, the steps and the check each with the note it rests on, and whether a page on the topic exists, for the knowledge manager | Workflow, event-triggered |
| 34 | [IT How-To and Policy Q&A](agents/it-how-to-and-policy-qa/) | Answers a member of staff's question on passwords, sign-in, remote access, access, software, devices and the IT policy from the IT help pages only, with the page after every statement, in one of four answer states | Conversational, answering |
| 35 | [IT Knowledge Gap Report](agents/it-knowledge-gap-report/) | Drafts the report of a knowledge gap from its questions, the question people ask and the answer given each with the words it rests on, the count in 30 days and whether a page exists, for the knowledge manager | Workflow, event-triggered |
| | **Running IT** | | |
| 36 | [IT Service Level Report](agents/it-service-level-report/) | Prepares the month's service level report of an IT service, with the availability and the two ticket levels met or missed and each miss with the reason on record, before the service owner signs it off | Workflow, event-triggered |
| 37 | [IT Control Evidence Pack](agents/it-control-evidence-pack/) | Prepares the evidence pack of an audit request, one row for each IT control with the records that show it and each gap marked, before the IT compliance lead decides what is submitted | Workflow, event-triggered |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's IT systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The IT policy and the knowledge articles, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-company-it/`](../demo-company-it/README.md) offers the first two routes, and its [scenario list](../demo-company-it/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every employee, account, device, licence, ticket, incident, change, alert, backup, cloud resource and record of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor, cloud provider or standard named as a product in this pack is real.
