# Telecom pack

32 agents a telecom operator can build on the Katonic platform, and the desks people use them through. They are specified against one invented company, Larkstone Telecom: mobile, home broadband, business services and wholesale in the invented country Meridia.

**Status: all seven groups are written, and nothing is built on a cluster.** The design is written for the whole pack. The invented operator's fourteen systems are built with their tests ([demo-operator](../demo-operator/README.md)), and seven sets of documents are written from its data in [library/](library/runbooks/README.md): the runbooks, the catalogue, the fraud desk's rules, the site manuals, the diagnosis procedure with the fault history, the wholesale terms and agreements, and the staff policies. All thirty-two agent folders are written, and the nine workflow agents of groups 5, 6 and 7 have their fixed steps written and passing on a laptop. All eight desks are built and tested against a stand-in agent; no person has looked at them yet, and Regulatory Monitoring's settings folder for the catalog's regulatory change desk is not written yet. No agent is built on a cluster yet, and no workflow has been started from Automations: that is step 5 of the [build plan](BUILD-PLAN.md). The State column says where each one stands.

- To read the design, start at [spec/00-operator-and-rules.md](spec/00-operator-and-rules.md). The files `01` to `09` give one area each, and [spec/10-desks.md](spec/10-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md): the order of the work, how each piece is checked, and what "done" means. To build the first group on a cluster, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, and what was taken from it, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and an engineer or a named member of staff decides. No agent changes the network, a bill or a customer's account. A tool that changes something waits for approval unless the operator has decided otherwise for that tool.

## Four things to know before you read the tables

- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says why it changed on 30 November 2026. The ten workflow agents marked "Built on a cluster as a draft" below were built as chat agents under the first plan.
- **Rules and documents are records here.** A real operator keeps its runbooks, tariffs, complaints code and change rules as documents. The invented operator serves them as numbered sections, so that an agent can be tried before any document store is connected. The same texts are kept as documents in `library/`, and the four agents that answer from documents are also tried with them in a knowledge source.
- **The system does the sums.** Minutes between two alarms, working days to a deadline, a bill line against the last bill, a reading against its threshold, a statement against the operator's own records: these come from the operator's systems as figures. The agent's work is the reading: which rule bears on the facts, what a note contradicts, what a document does not say, where two records disagree.
- **The systems speak the words of the public standards.** Tickets, alarms, services, bills, orders and change requests use the resource names, field names and status values of TM Forum's Open APIs, and the SIM swap look-up has the shape of CAMARA's. The invented operator is not an implementation of either and claims no conformance.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Customer care** ([spec](spec/03-customer-care.md)) | | | | |
| 1 | [Bill Explanation](agents/bill-explanation/) | Explains a bill line by line: what each charge is, which tariff or usage produced it and what changed since the last bill, and says when it cannot account for a charge | Conversational, answering | Chat | Built on a cluster as a draft, not passed |
| 2 | [Plan and Product Q&A](agents/plan-and-product-qa/) | Answers a question about plans, roaming, devices and terms from the operator's own catalogue and published terms, with the source, and says when they are silent | Conversational, answering | Chat | Built on a cluster as a draft, not passed |
| 3 | [Complaint Handling](agents/complaint-handling/) | Classifies a complaint, sets out the timeline from the account and the contact history, and drafts the response and the log entry with the dates the complaints code sets | Workflow, event-triggered | Customer care desk | Built on a cluster as a draft, not passed |
| 4 | [Contact Summary](agents/contact-summary/) | Writes the case note after a call or a chat: why the customer made contact, what was agreed and what is still to do, each point with its place in the transcript | Workflow, API | Customer care desk | Built on a cluster as a draft, not passed |
| 5 | [Churn Prediction](agents/churn-prediction/) | Lists the subscribers whose records show signs of leaving, with the reason for each, and proposes an offer from the approved list | Workflow, scheduled | Sent to the retention team | Written. Not yet built on a cluster |
| | **Business customers** ([spec](spec/06-business-customers.md)) | | | | |
| 6 | [Enterprise Quote Preparation](agents/enterprise-quote-preparation/) | Reads a business customer's requirement, checks each site and service against the catalogue and the serviceability records, and drafts the quote with what could not be confirmed listed | Workflow, event-triggered | Business desk | Written. Not yet built on a cluster |
| 7 | [Tender Response](agents/tender-response/) | Drafts answers to a tender's questions from the approved answers and certificates, each with its source, and lists the questions nothing answers | Workflow, API | Business desk | Written. Not yet built on a cluster |
| 8 | [Service Level Report](agents/service-level-report/) | Prepares a business customer's service report from tickets, outages and measured performance against the contract's targets, and marks each target that was missed, with the evidence | Workflow, scheduled | Business desk | Written. Not yet built on a cluster |
| | **Orders and activation** ([spec](spec/05-orders-and-activation.md)) | | | | |
| 9 | [Order Fallout](agents/order-fallout/) | Lists the orders that have stopped part-way, finds where each one stopped and why, and proposes the fix | Workflow, scheduled | Order desk | Written. Not yet built on a cluster |
| 10 | [Number Porting Check](agents/number-porting-check/) | Checks a porting request against the porting rules and the account: the details that must match, what is missing and the date the rules allow | Workflow, event-triggered | Order desk | Written. Not yet built on a cluster |
| 11 | [Inventory Reconciliation](agents/inventory-reconciliation/) | Sets what the inventory says is in service beside what the network reports, and lists the differences by likely cause | Workflow, scheduled | Order desk | Written. Not yet built on a cluster |
| | **Billing and revenue** ([spec](spec/04-billing-and-revenue.md)) | | | | |
| 12 | [Billing & Revenue](agents/billing-and-revenue/) | Compares usage records with billing records, lists where the two disagree and groups the differences by likely cause | Workflow, scheduled | Revenue assurance desk | Written. Not yet built on a cluster |
| 13 | [Bill Dispute Investigation](agents/bill-dispute-investigation/) | For a disputed charge, assembles the usage, the tariff, the earlier bills and the contacts, sets out what the records show and proposes an outcome under the adjustment rules | Workflow, event-triggered | Customer care desk | Written. Not yet built on a cluster |
| | **Fraud and security** ([spec](spec/02-fraud-and-security.md)) | | | | |
| 14 | [Fraud Detection](agents/fraud-detection/) | Flags patterns that suggest SIM cloning, subscription fraud, call spoofing or a billing anomaly, with the records that show it | Workflow, scheduled | Fraud desk | Built on a cluster as a draft, not passed |
| 15 | [SIM Swap Check](agents/sim-swap-check/) | Sets a request to move a number to a new SIM against the identity procedure and the account's recent history, and lists what is missing or unusual | Workflow, event-triggered | Fraud desk | Built on a cluster as a draft, not passed |
| 16 | [Scam Report Triage](agents/scam-report-triage/) | Classifies the scam calls and messages customers report, groups the reports that share a sender or a wording, and drafts the blocking request with the evidence | Workflow, scheduled | Fraud desk | Built on a cluster as a draft, not passed |
| 17 | [Network Security](agents/network-security/) | Takes a security alert, gathers the readings and logs around it and past incidents like it, and writes up what it found | Autonomous | Network operations desk | Built on a cluster as a draft, not passed |
| | **Network operations** ([spec](spec/01-network-operations.md)) | | | | |
| 18 | [Network Optimization](agents/network-optimization/) | Finds where load is heading towards congestion and recommends rerouting or capacity changes, with the readings behind each | Workflow, scheduled | Sent to the capacity planning team | Built on a cluster as a draft, not passed |
| 19 | [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/) | Gathers the alarms on the same equipment, the services and customers that depend on it, recent changes and past tickets like it, and adds a summary to the ticket | Workflow, event-triggered | Network operations desk | Built on a cluster as a draft, not passed |
| 20 | [Change Request Review](agents/change-request-review/) | Checks a change request against the change rules: the method of procedure, the rollback plan, the window, the services affected and other changes on the same equipment | Workflow, event-triggered | Change desk | Built on a cluster as a draft, not passed |
| 21 | [Post-incident Review](agents/post-incident-review/) | Sets out the timeline of an incident from the tickets, the alarms and the bridge notes, lists the decisions and the gaps, and drafts the review in the operator's own format | Workflow, API | Network operations desk | Built on a cluster as a draft, not passed |
| 22 | [Planned Work Notification](agents/planned-work-notification/) | For a piece of planned work, lists the services and customers it will affect and drafts the notice each contract requires | Workflow, event-triggered | Change desk | Built on a cluster as a draft, not passed |
| 23 | [Runbook Q&A](agents/runbook-qa/) | Answers an engineer's question from the operator's own runbooks and equipment manuals, with the section cited, and says when they are silent or disagree | Conversational, answering | Chat | Built on a cluster as a draft, not passed |
| | **Service assurance and field** ([spec](spec/07-service-assurance-and-field.md)) | | | | |
| 24 | [Predictive Maintenance](agents/predictive-maintenance/) | Lists the equipment whose readings sit in the range of earlier faults of the same model, sets the site notes and the planned work beside them, and proposes maintenance with the evidence | Workflow, scheduled | Sent to the maintenance planners | Written. Not yet built on a cluster |
| 25 | [Fault Diagnosis](agents/fault-diagnosis/) | For a fault a customer reports, reads the service's fault view against the diagnosis procedure and proposes the next step with the reason; a line test or a visit it asks for waits for the support engineer | Conversational, acting | Network operations desk, and chat | Written. Not yet built on a cluster |
| 26 | [Field Operations](agents/field-operations/) | Proposes which technician to send to each job from the system's measures and the dispatcher's practice, and answers a technician's question on site from the site manuals, citing the page | Multi-agent, manager | Chat | Written. Not yet built on a cluster |
| | **Wholesale and partners** ([spec](spec/08-wholesale-and-partners.md)) | | | | |
| 27 | [Wholesale Agreement Review](agents/wholesale-agreement-review/) | Reads a roaming, interconnect or wholesale agreement against the standard terms and lists each clause that differs, with the standard wording beside it | Workflow, API | Sent to the wholesale manager | Written. Not yet built on a cluster |
| 28 | [Settlement Reconciliation](agents/settlement-reconciliation/) | Sets a partner's settlement statement beside the operator's own records of the same traffic and lists the differences by route, period and likely cause | Workflow, event-triggered | Revenue assurance desk | Written. Not yet built on a cluster |
| | **Regulatory and compliance** ([spec](spec/09-regulatory-and-compliance.md)) | | | | |
| 29 | [Regulatory Monitoring](agents/regulatory-monitoring/) | Reads the regulators the operator names, summarises what changed and maps each change to the obligations register | Workflow, scheduled | Regulatory change desk | Written. Not yet built on a cluster |
| 30 | [Regulatory Return Preparation](agents/regulatory-return-preparation/) | Prepares a return the regulator requires from the operator's records and in the regulator's format, and lists what the records do not hold | Workflow, scheduled | Compliance desk | Written. Not yet built on a cluster |
| 31 | [Data Subject Request](agents/data-subject-request/) | For a request to see or erase personal data, lists the systems that hold it, assembles what is in scope and marks what concerns other people or must be kept by law | Workflow, event-triggered | Compliance desk | Written. Not yet built on a cluster |
| 32 | [Policy and Procedure Q&A](agents/policy-and-procedure-qa/) | Answers a member of staff's question from the operator's own policies and procedures, with the section cited, and says when they are silent | Conversational, answering | Chat | Written. Not yet built on a cluster |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a different queue. Each one shows the cases, the agent's findings and draft, approve or send back, and a register of who decided what. [spec/10-desks.md](spec/10-desks.md) specifies each.

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Network operations desk](desks/network-operations/) | Trouble Ticket Enrichment, Post-incident Review, Fault Diagnosis, Network Security | The engineer who owns the ticket; the incident manager; the security team | Built for all four kinds of work (ticket, fault, incident review, security alert) and tested against a stand-in agent; the kind Fault through the engine's API, not in a browser. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Change desk](desks/change/) | Change Request Review, Planned Work Notification | The change board; the service manager | Built and tested against a stand-in agent. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Fraud desk](desks/fraud/) | Fraud Detection, SIM Swap Check, Scam Report Triage | The fraud team | Built and tested against a stand-in agent. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Customer care desk](desks/customer-care/) | Complaint Handling, Contact Summary, Bill Dispute Investigation | The complaints officer; the care agent; billing staff | Built and tested against a stand-in agent. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Order desk](desks/orders/) | Order Fallout, Number Porting Check, Inventory Reconciliation | The order desk; the porting desk; the inventory team | Built for its three kinds of work and tested against a stand-in agent. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Revenue assurance desk](desks/revenue-assurance/) | Billing & Revenue, Settlement Reconciliation | The revenue assurance team; the settlement analyst | Built for both kinds of work (bill cycle, settlement statement) and tested against a stand-in agent. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Business desk](desks/business/) | Enterprise Quote Preparation, Tender Response, Service Level Report | The account manager and the pricing desk; the bid manager; the service manager | Built for its three kinds of work (quote, tender, service report) and tested against a stand-in agent through its API. Not yet looked at by a person, and not yet run against agents on a cluster |
| [Compliance desk](desks/compliance/) | Regulatory Return Preparation, Data Subject Request | The compliance officer; the privacy officer | Built for its two kinds of work (regulatory return, data subject request) and tested against a stand-in agent through its API. Not yet looked at by a person, and not yet run against agents on a cluster |

Regulatory Monitoring uses the regulatory change desk the catalog already has.

## A short way in

Three agents of the first group show the pack in a quarter of an hour, against the invented operator. Their folders are written and they are not built on a cluster yet:

1. **Trouble Ticket Enrichment** on ticket `TT-6002`: the alarms, what depends on the router, and a software upgrade carried out on it 19 hours before the first alarm. The agent puts the change first among the points worth a look and does not say the change caused the fault.
2. **Post-incident Review** on incident `INC-8002`: the service came back after a restart and nobody recorded why it failed. The review says the records name no cause.
3. **Change Request Review** on change `CHG-9003`: another change in the same window is on the second path of the same service.

## How an agent reaches an operator's systems

1. **An imported API.** The operator gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool. Where a system follows a TM Forum Open API, or the network follows CAMARA, the file is already public.
2. **An MCP server** from the Catalog, running inside the operator's own cluster.
3. **A knowledge source.** Runbooks, manuals, tariffs, product terms, policies and the complaints code, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented operator in [`demo-operator/`](../demo-operator/README.md) offers the first two routes for its fourteen systems, and its [scenario list](../demo-operator/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public code was read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names every repository, its licence, what was read in it and what was taken from it as a design. The vocabulary of the systems comes from TM Forum's Open APIs and CAMARA's APIs, both Apache-2.0.
