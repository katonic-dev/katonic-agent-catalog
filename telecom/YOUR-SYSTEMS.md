# What your systems must give

The agents of this pack were built against a simulated operator. Its systems answer a read with the whole case, already joined and measured: a ticket with every alarm placed against the topology, a bill with each line set against the last bill, a complaint with its deadlines counted in working days. The systems of a real operator hold the records. They do not return the case.

So an operator builds a layer between its systems and the agents before any agent runs. The layer offers the operations an agent needs, does the joins and the sums, makes the checks the simulated operator makes on a save, and keeps the drafts. For most agents that layer is the larger part of the work, and it comes before any model is chosen.

Each agent's folder has a page, `YOUR-SYSTEMS.md`, that lists what every read returns, part by part. Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

Across the 32 agents the pages list 946 parts: 325 raw, 133 joined and 488 computed.

## Agent by agent

| Agent | Reads | Raw | Joined | Computed | The largest piece of work |
|---|---|---|---|---|---|
| [Bill Dispute Investigation](agents/bill-dispute-investigation/YOUR-SYSTEMS.md) | 8 | 8 | 9 | 17 | A dispute case service on top of rating and billing. |
| [Bill Explanation](agents/bill-explanation/YOUR-SYSTEMS.md) | 2 | 3 | 7 | 17 | A bill explanation service on top of rating and billing. |
| [Billing & Revenue](agents/billing-and-revenue/YOUR-SYSTEMS.md) | 5 | 8 | 8 | 17 | A revenue assurance comparison engine. |
| [Change Request Review](agents/change-request-review/YOUR-SYSTEMS.md) | 5 | 14 | 3 | 18 | A change rule measures service over change management, the inventory and the change calendar. |
| [Churn Prediction](agents/churn-prediction/YOUR-SYSTEMS.md) | 5 | 13 | 6 | 19 | A churn feature pipeline. |
| [Complaint Handling](agents/complaint-handling/YOUR-SYSTEMS.md) | 6 | 14 | 4 | 12 | A working-day calendar with the operator's public holidays, and a deadline service on top of the complaints log that counts every date of the code from the day received and gives each a status on the operator date. |
| [Contact Summary](agents/contact-summary/YOUR-SYSTEMS.md) | 5 | 8 | 5 | 7 | A transcript service that gives every contact as numbered turns with speakers told apart, joined to the CRM's account with its lines and to the case by id. |
| [Data Subject Request](agents/data-subject-request/YOUR-SYSTEMS.md) | 5 | 9 | 4 | 16 | A personal data index. |
| [Enterprise Quote Preparation](agents/enterprise-quote-preparation/YOUR-SYSTEMS.md) | 4 | 11 | 5 | 12 | A requirement read that sets each keyed line beside the serviceability record of its address and prices it by the rules with its working. |
| [Fault Diagnosis](agents/fault-diagnosis/YOUR-SYSTEMS.md) | 2 | 9 | 2 | 8 | A fault view service that joins ticketing, the fault report, the service inventory, the outage record and the test systems, and works out each test's age against the time of handover and its place against the customer's hours. |
| [Field Operations](agents/field-operations/YOUR-SYSTEMS.md) | 5 | 10 | 0 | 19 | A dispatch measurement service. |
| [Fraud Detection](agents/fraud-detection/YOUR-SYSTEMS.md) | 4 | 7 | 7 | 14 | A fraud measurement service that gathers, for each account, registrations, line openings across all accounts, call detail records and bills, and measures the seven patterns with the records behind each value. |
| [Inventory Reconciliation](agents/inventory-reconciliation/YOUR-SYSTEMS.md) | 3 | 6 | 5 | 13 | A discovery-versus-inventory reconciliation engine. |
| [Network Optimization](agents/network-optimization/YOUR-SYSTEMS.md) | 4 | 10 | 1 | 22 | A capacity measures service over performance monitoring. |
| [Network Security](agents/network-security/YOUR-SYSTEMS.md) | 6 | 8 | 3 | 20 | A security case read across the SIEM, log collection and the inventory. |
| [Number Porting Check](agents/number-porting-check/YOUR-SYSTEMS.md) | 6 | 10 | 5 | 14 | A porting case read that joins the request and the losing operator's response to the CRM and to open orders, compares the fields, and counts days and working days against a calendar of weekends and public holidays. |
| [Order Fallout](agents/order-fallout/YOUR-SYSTEMS.md) | 2 | 2 | 0 | 10 | A step clock in order management. |
| [Plan and Product Q&A](agents/plan-and-product-qa/YOUR-SYSTEMS.md) | 5 | 12 | 3 | 25 | Small. Most of it is a product catalogue and a document of terms that the operator already holds, indexed so that a search returns only what is on sale. |
| [Planned Work Notification](agents/planned-work-notification/YOUR-SYSTEMS.md) | 6 | 15 | 4 | 12 | A notice obligations service. |
| [Policy and Procedure Q&A](agents/policy-and-procedure-qa/YOUR-SYSTEMS.md) | 3 | 8 | 0 | 11 | Small. It is a document store that holds the five policies with their section numbers intact, and a search over it that returns whole policies or whole sections. |
| [Post-incident Review](agents/post-incident-review/YOUR-SYSTEMS.md) | 7 | 14 | 5 | 20 | A timeline service over incident management, ticketing, alarms and the outage record. |
| [Predictive Maintenance](agents/predictive-maintenance/YOUR-SYSTEMS.md) | 5 | 8 | 7 | 21 | A fault signs service over performance monitoring and the fault history. |
| [Regulatory Monitoring](agents/regulatory-monitoring/YOUR-SYSTEMS.md) | 5 | 13 | 4 | 13 | A collector that reads each regulator's publications into one store, whole and with every annex they came with, keeps a record of every attempt to read a feed, and picks out every date in a publication's text. |
| [Regulatory Return Preparation](agents/regulatory-return-preparation/YOUR-SYSTEMS.md) | 3 | 7 | 4 | 19 | A quarter-end return service. |
| [Runbook Q&A](agents/runbook-qa/YOUR-SYSTEMS.md) | 4 | 12 | 0 | 11 | The work is small: a document store that keeps each runbook and manual as numbered sections. |
| [Scam Report Triage](agents/scam-report-triage/YOUR-SYSTEMS.md) | 4 | 5 | 3 | 17 | A grouping and counting service over the scam reports of a period. |
| [Service Level Report](agents/service-level-report/YOUR-SYSTEMS.md) | 6 | 12 | 5 | 21 | A service level measurement service. |
| [Settlement Reconciliation](agents/settlement-reconciliation/YOUR-SYSTEMS.md) | 4 | 13 | 6 | 22 | A settlement reconciliation service. |
| [SIM Swap Check](agents/sim-swap-check/YOUR-SYSTEMS.md) | 6 | 16 | 7 | 10 | A request read that joins SIM swap intake to the CRM, line provisioning and contact history, compares the requester's details to the customer record and counts the days of each account change before the request. |
| [Tender Response](agents/tender-response/YOUR-SYSTEMS.md) | 4 | 13 | 1 | 7 | Small. A library of approved answers and certificates, each with its approval date, its owner and its expiry date, that can be read whole in one call and searched by words, and that marks each source in date against today. |
| [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/YOUR-SYSTEMS.md) | 8 | 8 | 8 | 15 | A correlation read across ticketing, alarms, inventory and change management. |
| [Wholesale Agreement Review](agents/wholesale-agreement-review/YOUR-SYSTEMS.md) | 5 | 19 | 2 | 9 | An agreement register that keeps each agreement as numbered clauses and schedule paragraphs, with the figures of each part held as named records and the schedules each clause refers to, beside the standard terms and the checklist kept the same way. |

## The systems

The simulated operator has fourteen systems. Each stands for a class of system an operator already runs.

| System | Stands for | Agents that read it |
|---|---|---|
| `inventory` | Network and service inventory, topology, network discovery, address serviceability | Enterprise Quote Preparation, Inventory Reconciliation |
| `assurance` | Trouble ticketing, fault and alarm management, incident management, security monitoring, line test | Fault Diagnosis, Network Security, Post-incident Review, Service Level Report, Trouble Ticket Enrichment |
| `performance` | Performance management, capacity planning, equipment readings, the runbook store | Network Optimization, Predictive Maintenance, Runbook Q&A |
| `change` | Change management, customer notification | Change Request Review, Planned Work Notification |
| `customer` | The customer record, contact-centre transcripts, the measures of customers who may leave | Churn Prediction, Contact Summary |
| `fraud` | Fraud management, the record of SIM changes, scam reports | Fraud Detection, Scam Report Triage, SIM Swap Check |
| `catalogue` | Product catalogue, published terms, retention offers | Churn Prediction, Plan and Product Q&A |
| `care` | Complaints and case management | Bill Explanation, Complaint Handling |
| `billing` | Rating and billing, revenue assurance, bill disputes | Bill Dispute Investigation, Bill Explanation, Billing & Revenue |
| `orders` | Order management, number porting | Number Porting Check, Order Fallout |
| `field` | Workforce management and dispatch, site manuals | Field Operations |
| `business` | Quoting for business customers, the bid library, service level management | Enterprise Quote Preparation, Service Level Report, Tender Response |
| `wholesale` | Interconnect and roaming settlement, wholesale agreements | Settlement Reconciliation, Wholesale Agreement Review |
| `compliance` | The obligations register, regulatory returns, the privacy data map, the policy library | Data Subject Request, Policy and Procedure Q&A, Regulatory Monitoring, Regulatory Return Preparation |

## What the layer does

- **It offers the agent's own operations.** An agent needs the operations its `agent.yaml` lists, such as `get_trouble_ticket`. Importing the OpenAPI file of a ticketing system gives create, read, update and list of a ticket. It does not give the case. The systems here use the field names and status values of TM Forum's Open APIs, so the records map across. The operations are the operator's own to write.
- **It does the joins and the sums.** Every part marked joined or computed on an agent's page is work for the layer. The agents add up nothing and count no time: each figure in a reply is the system's.
- **It writes the sentences, or the agent's code does.** Many parts of a read carry a sentence written by the system, and the replies are written from those sentences. Return the same sentences, or change the step that writes the reply to build them from the figures.
- **It refuses what the simulated operator refuses.** A save is refused when it contradicts a measure, names an id the read did not return or leaves a fixed choice out. Each agent's page lists the refusals. Your systems will not make them, so the layer does, or the code step before the save.
- **It keeps the drafts.** Every agent saves a draft with who wrote it, a time and a version number, and changes nothing else. A ticketing or billing system has no such object. Choose a store, and give the desk a read of it.
- **It gives each agent its own identity.** The simulated operator takes one key for every system. In your estate, give each agent a credential that reaches its own operations and no others, and take the name of whoever approves from the platform's approval record.

## Where to start

Start with an agent whose reads are mostly raw: the agents that answer from documents, and the ones that read one record. Leave the agents whose reads are mostly computed until the service behind them exists. The table above gives the counts, and each agent's page names its largest piece of work.
