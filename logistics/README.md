# Logistics and ports pack

A starter pack: twelve agents a port operator, a customs broker or a freight and trucking company can build on the Katonic platform, and the three desks people use them through. They are specified against one invented operator, Ilvane Ports and Logistics: the container terminal at Port Ilvane, the harbour city of the invented country Meridia, a bonded warehouse in the Northgate Free Zone, and a freight forwarding and trucking arm.

**Status: the design is written; the invented operator's four systems are built with their tests ([demo-port](../demo-port/README.md)), and the customer service guide is written as documents ([library/guide](library/guide/README.md)); all twelve agent folders and the three desks are written; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). Nothing is built on a cluster.** The State column says where each one stands.

- To read the design, start at [spec/00-operator-and-rules.md](spec/00-operator-and-rules.md). The files `01` to `03` give one group each, and [04](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named officer decides. No agent clears a vessel, allocates a berth, accepts or rejects dangerous goods, waives or charges a fee, files or amends a declaration, releases goods, adjusts stock, reroutes a shipment, approves or pays an invoice, settles a dispute, takes a driver off duty or sends anything to a customer.

## Four things to know before you read the tables

- **A starter pack.** Twelve agents, one proven example of each kind of work a port and logistics operator does, rather than every agent it could use.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. The reply to a customer who disputes a demurrage or detention charge waits for the commercial manager's approval in the workflow before anything is sent.
- **The system does the sums.** Notice hours, berth overlaps, yard occupancy, segregation distances, chargeable days and charges, customs value and duty, stock balances, hours late, invoice variances, driving hours: these come from the operator's systems as figures. The agent's work is the reading.
- **The systems speak the words of public standards.** Port calls, transport documents and shipment events use the words of the DCSA standards, and trade and customs records the words of UN/CEFACT and the WCO. The invented operator is not an implementation of any of them and claims no conformance. The dangerous goods classes, tariff and location codes are invented tables.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Port and terminal** ([spec](spec/01-port-and-terminal.md)) | | | | |
| 1 | [Vessel Call Readiness](agents/vessel-call-readiness/) | Checks a vessel call against the berth and call rules: the notice, the berth's limits, the window, the declarations, the documents, the line's account | Workflow, event-triggered | Port and terminal desk | Written. Not yet built on a cluster |
| 2 | [Berth and Yard Plan Review](agents/berth-and-yard-plan-review/) | Each morning, the berth plan, crane split, yard occupancy, reefer plugs and dangerous goods blocks against the plan rules | Workflow, scheduled | Port and terminal desk | Written. Not yet built on a cluster |
| 3 | [Dangerous Goods Declaration Check](agents/dangerous-goods-declaration-check/) | Checks a dangerous goods declaration against the class and segregation table, with distances the system works out | Workflow, event-triggered | Port and terminal desk | Written. Not yet built on a cluster |
| 4 | [Demurrage and Detention Review](agents/demurrage-and-detention-review/) | Sets out a disputed charge against the contract and the container's actual events, and drafts the reply; the commercial manager approves before it is sent | Workflow, event-triggered, with an approval | Port and terminal desk | Written. Not yet built on a cluster |
| | **Customs and trade** ([spec](spec/02-customs-and-trade.md)) | | | | |
| 5 | [Import Declaration Check](agents/import-declaration-check/) | Checks a declaration against the invoice, packing list and transport document, and the tariff and origin rules | Workflow, event-triggered | Customs and trade desk | Written. Not yet built on a cluster |
| 6 | [Shipment Document Discrepancy Review](agents/shipment-document-discrepancy-review/) | Sets the invoice, packing list and transport document side by side, field by field | Workflow, API | Customs and trade desk | Written. Not yet built on a cluster |
| 7 | [Free Zone Stock Reconciliation](agents/free-zone-stock-reconciliation/) | For a month, each bonded stock line's movements against the counted balance | Workflow, scheduled | Customs and trade desk | Written. Not yet built on a cluster |
| 8 | [Customer Shipment Q&A](agents/customer-shipment-qa/) | Answers a question from the numbered sections of the customer service guide, with the section cited | Conversational, answering | Chat | Written. Not yet built on a cluster |
| | **Freight and fleet** ([spec](spec/03-freight-and-fleet.md)) | | | | |
| 9 | [Shipment Exception Triage](agents/shipment-exception-triage/) | Sets out a late, damaged, held or short shipment with the hours late the system works out, and proposes one route | Workflow, event-triggered | Freight and fleet desk | Written. Not yet built on a cluster |
| 10 | [Carrier Invoice Audit](agents/carrier-invoice-audit/) | Checks each invoice line against the rate card in force, accessorials and duplicates | Workflow, API | Freight and fleet desk | Written. Not yet built on a cluster |
| 11 | [Proof of Delivery Dispute Review](agents/proof-of-delivery-dispute-review/) | Sets out each disputed delivery fact as yes, no or unknown from the records | Workflow, event-triggered | Freight and fleet desk | Written. Not yet built on a cluster |
| 12 | [Driver Hours and Vehicle Check](agents/driver-hours-and-vehicle-check/) | Each morning, each driver's hours and each vehicle's inspection against the fleet rules | Workflow, scheduled | Freight and fleet desk | Written. Not yet built on a cluster |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Port and terminal desk](desks/port-terminal/) | Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check, Demurrage and Detention Review | The harbour master's office; the terminal planning manager; the dangerous goods officer; the commercial manager | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Customs and trade desk](desks/customs-trade/) | Import Declaration Check, Shipment Document Discrepancy Review, Free Zone Stock Reconciliation | The customs broker supervisor; the documentation officer; the free zone compliance officer | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Freight and fleet desk](desks/freight-fleet/) | Shipment Exception Triage, Carrier Invoice Audit, Proof of Delivery Dispute Review, Driver Hours and Vehicle Check | The operations controller; the freight payables officer; the customer service team leader; the fleet manager | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches the operator's systems

1. **An imported API.** The operator gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the operator's own cluster.
3. **A knowledge source.** The customer service guide, procedures and contracts, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented operator in [`demo-port/`](../demo-port/README.md) offers the first two routes, and its [scenario list](../demo-port/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Invented data

Ilvane Ports and Logistics does not exist. Every party, vessel, container, declaration, shipment, invoice, driver and record of it in this repository is invented, and is labelled as invented where it appears. No port, shipping line, carrier, customs authority, tariff, regulation or code set in this pack is real.
