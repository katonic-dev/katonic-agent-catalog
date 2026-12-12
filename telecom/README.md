# AI agents for telecom: 32 examples with tests

Thirty-two AI agent examples for a telecom operator: trouble ticket enrichment and fault diagnosis for network operations, SIM swap and fraud checks, bill explanations and disputes, number porting, order fallout, churn prediction, wholesale settlement and more.

A telecom operator can build them on the Katonic platform, and the desks people use them through. Each agent has its own folder: the instructions, what it needs connected, its tests and how to build it.

The pack is built against Larkstone Telecom, a simulated operator with mobile, home broadband, business services and wholesale in the simulated country Meridia. Its systems run as one small service in [`demo-operator/`](../demo-operator/README.md), so every agent here can be built and tested before any real system is connected.

One rule holds for every agent: it prepares the work, and an engineer or a named member of staff decides. No agent changes the network, a bill or a customer's account. What an agent saves is a draft, and a step that sends or submits something runs only after a named person approves it.

## A short way in

Three agents show the pack in a quarter of an hour, against the simulated operator:

1. **[Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/)** on ticket `TT-6002`: the alarms, what depends on the router, and a software upgrade carried out on it 19 hours before the first alarm. The agent puts the change first among the points worth a look and does not say the change caused the fault.
2. **[Post-incident Review](agents/post-incident-review/)** on incident `INC-8002`: the service came back after a restart and nobody recorded why it failed. The review says the records name no cause.
3. **[Change Request Review](agents/change-request-review/)** on change `CHG-9003`: another change in the same window is on the second path of the same service.

## Get started

1. **Run the simulated operator.** From [`demo-operator/`](../demo-operator/README.md): `pip install -r requirements.txt`, then set `OPERATOR_TODAY=2026-11-28` and run `python -m uvicorn main:app --port 8080`. With that date every case gives the answer the scenario list shows. Its [scenario list](../demo-operator/SCENARIOS.md) gives every case and its right answer.
2. **Read an agent's folder.** `README.md` says what the agent does and what you set up. `instructions.md` is what the agent is told. `agent.yaml` lists the operations it needs. `tests.yaml` holds its tests.
3. **Build it on your Katonic cluster.** [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through deploying the operator, creating the connections, and building the agents and the desks.
4. **Plan for your own systems.** [YOUR-SYSTEMS.md](YOUR-SYSTEMS.md) says what an operator builds between its systems and the agents, and each agent's folder lists what its reads must return. [MODEL-AND-RECORDS.md](MODEL-AND-RECORDS.md) says where the model runs and what the platform keeps of a run.
5. **Write your own.** [The agent folder format](../docs/agent-folder-format.md) describes every file, so a new agent can be written the same way.

## What is in the pack

| Folder | What it holds |
|---|---|
| [`agents/`](agents/) | One folder for each agent |
| [`desks/`](desks/) | The settings and cases of each desk, for the shared [case desk](https://github.com/katonic-dev/katonic-case-desk) |
| [`library/`](library/) | The operator's runbooks and manuals, its catalogue and published terms, and its fraud rules, as Markdown and PDF, for a knowledge source |
| [`../demo-operator/`](../demo-operator/README.md) | Larkstone Telecom's systems behind an API, each with an OpenAPI file and an MCP address, with their tests |

## The agents

| Agent | What it does | Type and form | How people meet it |
|---|---|---|---|
| **Network operations** | | | |
| [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/) | Gathers the alarms on the same equipment, the services and customers that depend on it, recent changes and past tickets like it, and adds a summary to the ticket | Workflow, event-triggered | Network operations desk |
| [Post-incident Review](agents/post-incident-review/) | Sets out the timeline of an incident from the tickets, the alarms and the bridge notes, lists the decisions and the gaps, and drafts the review in the operator's own format | Workflow, API | Network operations desk |
| [Change Request Review](agents/change-request-review/) | Checks a change request against the change rules: the method of procedure, the rollback plan, the window, the services affected and other changes on the same equipment | Workflow, event-triggered | Change desk |
| [Planned Work Notification](agents/planned-work-notification/) | For a piece of planned work, lists the services and customers it will affect and drafts the notice each contract requires | Workflow, event-triggered | Change desk |
| [Network Optimization](agents/network-optimization/) | Finds where load is heading towards congestion and recommends rerouting or capacity changes, with the readings behind each | Workflow, scheduled | Sent to the capacity planning team |
| [Runbook Q&A](agents/runbook-qa/) | Answers an engineer's question from the operator's own runbooks and equipment manuals, with the section cited, and says when they are silent or disagree | Conversational, answering | Chat |
| **Fraud and security** | | | |
| [Network Security](agents/network-security/) | Takes a security alert, gathers the readings and logs around it and past incidents like it, and writes up what it found, with the system's urgency mark | Workflow, API | Network operations desk |
| [SIM Swap Check](agents/sim-swap-check/) | Sets a SIM swap request against the identity procedure, one row for each step, with the system's comparisons and the network's record of the last SIM change, for the member of staff who decides the swap | Workflow, event-triggered | Fraud desk |
| [Scam Report Triage](agents/scam-report-triage/) | Each morning, classes the reports customers made of a suspicious call or message, sets each sender against the blocking procedure with the system's own counts, and drafts a blocking request where the procedure allows one | Workflow, scheduled | Fraud desk |
| [Fraud Detection](agents/fraud-detection/) | Reads the accounts the night's screening put up, each measured against the written fraud patterns, sets the notes on each account beside the measures and prepares a draft referral list for the fraud desk | Workflow, scheduled | Sent to the fraud desk |
| **Customer care** | | | |
| [Bill Explanation](agents/bill-explanation/) | For care staff. Explains a bill line by line: what each charge is, which tariff or usage produced it and what changed since the last bill, and says when it cannot account for a charge | Conversational, answering | Chat |
| [Plan and Product Q&A](agents/plan-and-product-qa/) | For care and shop staff. Answers a question about plans, roaming, devices and terms from the operator's own catalogue and published terms, with the source, and says when they are silent | Conversational, answering | Chat |
| [Contact Summary](agents/contact-summary/) | Reads the transcript of a call or a chat when it ends and drafts the case note: why the customer made contact, what was agreed and what is still to do, each with the turn it rests on; a promise is recorded as said and a gap in the speech is never filled | Workflow, event-triggered | Customer care desk; staff can also start it from Work Room, Automations |
| [Complaint Handling](agents/complaint-handling/) | Prepares the draft response to a complaint: whether it is one under the complaints code, its category, the timeline, where each date of the code stands by the system's count, the response and the log entry, offering nothing | Workflow, event-triggered | Customer care desk |
| [Churn Prediction](agents/churn-prediction/) | Lists the subscribers on whom the operator's leaving measures are met, sets the notes and the status history beside them, and proposes an approved retention offer only where its conditions are met | Workflow, scheduled | Sent to the retention team |
| **Billing and revenue** | | | |
| [Billing & Revenue](agents/billing-and-revenue/) | After a bill cycle closes, reads why each row of the comparison of rated and billed amounts differs, groups the rows by likely cause with the system's totals, and drafts the findings | Workflow, event-triggered | Revenue assurance desk; staff can also start it from Work Room, Automations |
| [Bill Dispute Investigation](agents/bill-dispute-investigation/) | Reads a disputed charge with its bill, usage, tariff terms, earlier bills and contacts, sets them against the adjustment rules point by point, and proposes an outcome for billing staff | Workflow, event-triggered | Customer care desk |
| **Orders and activation** | | | |
| [Number Porting Check](agents/number-porting-check/) | Checks a request to bring a number, or a range of numbers, from another operator against the porting rules, one row for each rule, and leaves the decision to the porting desk | Workflow, event-triggered | Work Room, Automations |
| [Order Fallout](agents/order-fallout/) | Each morning, finds where each stopped order stands and why from the step's message and the inventory's records, and drafts the fallout list with a fix proposed for each | Workflow, scheduled | Sent to the order desk |
| [Inventory Reconciliation](agents/inventory-reconciliation/) | Sets what the inventory says is in service beside what the network reports, groups the differences by the likely cause the orders and changes behind them show, and says where the records show none | Workflow, scheduled | Sent to the inventory team |
| **Business customers** | | | |
| [Enterprise Quote Preparation](agents/enterprise-quote-preparation/) | Reads a business customer's requirement, checks each site and service against the catalogue and the serviceability records, and drafts the quote with what could not be confirmed listed | Workflow, event-triggered | Business desk |
| [Tender Response](agents/tender-response/) | Drafts answers to a tender's questions from the approved answers and certificates, each with its source, and lists the questions nothing answers | Workflow, API | Business desk |
| [Service Level Report](agents/service-level-report/) | Prepares a business customer's service report from tickets, outages and measured performance against the contract's targets, and marks each target that was missed, with the evidence | Workflow, scheduled | Business desk |
| **Service assurance and field** | | | |
| [Predictive Maintenance](agents/predictive-maintenance/) | Lists the equipment whose readings sit in the range of earlier faults of the same model, sets the site notes and the planned work beside them, and proposes maintenance with the evidence | Workflow, scheduled | Sent to the maintenance planners |
| [Fault Diagnosis](agents/fault-diagnosis/) | For a fault a customer reports, reads the service's fault view against the diagnosis procedure and proposes the next step with the reason; a line test or a visit it asks for waits for the support engineer | Conversational, acting | Network operations desk, and chat |
| [Field Operations](agents/field-operations/) | Proposes which technician to send to each job from the system's measures and the dispatcher's practice, and answers a technician's question on site from the site manuals, citing the page | Multi-agent, manager | Chat |
| **Wholesale and partners** | | | |
| [Wholesale Agreement Review](agents/wholesale-agreement-review/) | Reads a roaming, interconnect or wholesale agreement against the standard terms and lists each clause that differs, with the standard wording beside it | Workflow, API | Sent to the wholesale manager |
| [Settlement Reconciliation](agents/settlement-reconciliation/) | Sets a partner's settlement statement beside the operator's own records of the same traffic and lists the differences by route, period and likely cause | Workflow, event-triggered | Revenue assurance desk; staff can also start it from Work Room, Automations |
| **Regulatory and compliance** | | | |
| [Regulatory Monitoring](agents/regulatory-monitoring/) | Reads the regulators the operator names, summarises what changed and maps each change to the obligations register | Workflow, scheduled | Work Room, Automations |
| [Regulatory Return Preparation](agents/regulatory-return-preparation/) | Prepares a return the regulator requires from the operator's records and in the regulator's format, and lists what the records do not hold | Workflow, scheduled | Compliance desk |
| [Data Subject Request](agents/data-subject-request/) | For a request to see or erase personal data, lists the systems that hold it, assembles what is in scope and marks what concerns other people or must be kept by law | Workflow, event-triggered | Compliance desk |
| [Policy and Procedure Q&A](agents/policy-and-procedure-qa/) | Answers a member of staff's question from the operator's own policies and procedures, with the section cited, and says when they are silent | Conversational, answering | Chat |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

Every telecom use case is also described at [katonic.ai/solutions/telecommunications](https://www.katonic.ai/solutions/telecommunications).

## The desks

A desk is the shared [case desk](https://github.com/katonic-dev/katonic-case-desk) with a different queue. Each one shows the cases, the agent's findings and draft, approve or send back, and a register of who decided what.

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Network operations desk](desks/network-operations/) | Trouble Ticket Enrichment, Post-incident Review, Fault Diagnosis, Network Security | The engineer who owns the ticket; the incident manager; the security team |
| [Change desk](desks/change/) | Change Request Review, Planned Work Notification | The change board; the service manager |
| [Business desk](desks/business/) | Enterprise Quote Preparation, Tender Response, Service Level Report | The account manager and the pricing desk; the bid manager; the service manager |
| [Compliance desk](desks/compliance/) | Regulatory Return Preparation, Data Subject Request | The compliance officer; the privacy officer |
| [Fraud desk](desks/fraud/) | SIM Swap Check, Scam Report Triage | The member of staff who decides the swap; the fraud team |
| [Customer care desk](desks/customer-care/) | Contact Summary, Complaint Handling, Bill Dispute Investigation | The care agent who took the contact; the complaints officer; billing staff |
| [Revenue assurance desk](desks/revenue-assurance/) | Billing & Revenue, Settlement Reconciliation | The revenue assurance team; the settlement analyst |

## Four things to know

- **A workflow agent is a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. Its `workflow/` folder holds the steps and the code. All twenty-six workflow agents are model-led: Trouble Ticket Enrichment, Post-incident Review, Change Request Review, SIM Swap Check, Bill Dispute Investigation, Network Security, Complaint Handling, Contact Summary, Service Level Report, Wholesale Agreement Review, Tender Response, Enterprise Quote Preparation, Data Subject Request, Regulatory Monitoring, Number Porting Check, Predictive Maintenance, Churn Prediction, Fraud Detection, Scam Report Triage, Settlement Reconciliation, Regulatory Return Preparation, Order Fallout, Inventory Reconciliation, Planned Work Notification, Billing & Revenue and Network Optimization. Complaint Handling is a team of three model agents: a reader, a drafter and a checker. In each a model agent with its own read tools reads the records and writes the findings with the words quoted, code holds every quote, id and figure to what was read, and a second reading mends a fault once. The other six agents keep their form and check their work in code. Runbook Q&A, Plan and Product Q&A, Policy and Procedure Q&A and Bill Explanation each send an answer to a check in the operator's system before they give it, and so does the manuals specialist of Field Operations. The check holds every section, page, quote and figure to the records and refuses an answer that fails. Fault Diagnosis is checked in its save, which holds each row's test, time and quoted report to the fault view. [The agent folder format](../docs/agent-folder-format.md) describes the form.
- **Rules and documents are records here.** A real operator keeps its runbooks, tariffs and change rules as documents. The simulated operator serves them as numbered sections, so that an agent can be tried before any document store is connected. The same texts are in [`library/`](library/) as documents, for the agents that answer from a knowledge source.
- **The system does the sums.** Minutes between two alarms, working days to a deadline, a bill line against the last bill, a reading against its threshold: these come from the operator's systems as figures. The agent's work is the reading: which rule bears on the facts, what a note contradicts, what a document does not say, where two records disagree. A real operator's systems hold the records and not the sums. [YOUR-SYSTEMS.md](YOUR-SYSTEMS.md) says what an operator builds between its systems and each agent.
- **The systems speak the words of the public standards.** Tickets, alarms, services, bills, orders and change requests use the resource names, field names and status values of TM Forum's Open APIs. The simulated operator is not an implementation of those standards and claims no conformance.

## How an agent reaches an operator's systems

1. **An imported API.** The operator gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool. Where a system follows a TM Forum Open API, or the network follows CAMARA, the file is already public. A public file gives the operations of the standard. An agent needs the operations its `agent.yaml` lists, which are the operator's own to write: see [YOUR-SYSTEMS.md](YOUR-SYSTEMS.md).
2. **An MCP server** from the Catalog, running inside the operator's own cluster.
3. **A knowledge source.** Runbooks, manuals, tariffs, product terms and policies, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

The simulated operator offers the first two routes for every one of its systems.

## Where the designs come from

The agents and desks are our own. Before the design was written, public code was read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names every repository, its licence, what was read in it and what was taken from it as a design. The vocabulary of the systems comes from TM Forum's Open APIs and CAMARA's APIs, both Apache-2.0.
