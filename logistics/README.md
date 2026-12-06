# AI agents for logistics and ports: 18 examples with tests

Eighteen AI agent examples for a port and logistics operator: import declaration checks and customs holds, shipping document discrepancies, demurrage and detention, carrier invoice audit, shipment exceptions, cold chain excursions, berth and yard plans and more.

A starter pack: a port operator, a customs broker or a freight and trucking company can build them on the Katonic platform, and the three desks people use them through. They are specified against one simulated operator, Ilvane Ports and Logistics: the container terminal at Port Ilvane, the harbour city of the simulated country Meridia, a bonded warehouse in the Northgate Free Zone, and a freight forwarding and trucking arm.

The simulated operator's systems run with their tests in [demo-port](../demo-port/README.md), and the customer service guide is in [library/guide](library/guide/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named officer decides. No agent clears a vessel, allocates a berth, accepts or rejects dangerous goods, waives or charges a fee, files or amends a declaration, releases goods, adjusts stock, reroutes a shipment, approves or pays an invoice, settles a dispute, takes a driver off duty or sends anything to a customer.

## Four things to know before you read the tables

- **A starter pack.** Eighteen agents, one proven example of each kind of work a port and logistics operator does, rather than every agent it could use.
- **A workflow agent is a tested chat agent with a workflow around it.** The workflow gives staff a form in Work Room, Automations, and lets a clock or an event start it. Its one work step hands the case to the agent, and an approval step stands before any change that waits for a person. Its `workflow.yaml` holds the trigger, the form and the steps.
- **The system does the sums.** Notice hours, berth overlaps, yard occupancy, segregation distances, chargeable days and charges, customs value and duty, stock balances, hours late, invoice variances, driving hours: these come from the operator's systems as figures. The agent's work is the reading.
- **The systems speak the words of public standards.** Port calls, transport documents and shipment events use the words of the DCSA standards, and trade and customs records the words of UN/CEFACT and the WCO. The simulated operator is not an implementation of any of them and claims no conformance. The dangerous goods classes, tariff and location codes are simulated tables.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Port and terminal** | | | |
| 1 | [Vessel Call Readiness](agents/vessel-call-readiness/) | Checks a vessel call against the berth and call rules: the notice, the berth's limits, the window, the declarations, the documents, the line's account | Workflow, event-triggered | Port and terminal desk |
| 2 | [Berth and Yard Plan Review](agents/berth-and-yard-plan-review/) | Each morning, the berth plan, crane split, yard occupancy, reefer plugs and dangerous goods blocks against the plan rules | Workflow, scheduled | Port and terminal desk |
| 3 | [Dangerous Goods Declaration Check](agents/dangerous-goods-declaration-check/) | Checks a dangerous goods declaration against the class and segregation table, with distances the system works out | Workflow, event-triggered | Port and terminal desk |
| 4 | [Demurrage and Detention Review](agents/demurrage-and-detention-review/) | Sets out a disputed charge against the contract and the container's actual events, and drafts the reply; the commercial manager approves before it is sent | Workflow, event-triggered, with an approval | Port and terminal desk |
| 13 | [Container Release Check](agents/container-release-check/) | Sets a haulier's release request against the delivery order, the holds and the charges, and lists what blocks release | Workflow, API | Port and terminal desk |
| 18 | [Equipment Maintenance Due Check](agents/equipment-maintenance-due-check/) | Each week, each machine's hours since service against the maintenance schedule, overdue first | Workflow, scheduled | Port and terminal desk |
| | **Customs and trade** | | | |
| 5 | [Import Declaration Check](agents/import-declaration-check/) | Checks a declaration against the invoice, packing list and transport document, and the tariff and origin rules | Workflow, event-triggered | Customs and trade desk |
| 6 | [Shipment Document Discrepancy Review](agents/shipment-document-discrepancy-review/) | Sets the invoice, packing list and transport document side by side, field by field | Workflow, API | Customs and trade desk |
| 7 | [Free Zone Stock Reconciliation](agents/free-zone-stock-reconciliation/) | For a month, each bonded stock line's movements against the counted balance | Workflow, scheduled | Customs and trade desk |
| 8 | [Customer Shipment Q&A](agents/customer-shipment-qa/) | Answers a question from the numbered sections of the customer service guide, with the section cited | Conversational, answering | Chat |
| 17 | [Customs Hold Summary](agents/customs-hold-summary/) | For a consignee, the open customs holds grouped by reason with their age, the aged ones named first | Workflow, API | Customs and trade desk |
| | **Freight and fleet** | | | |
| 9 | [Shipment Exception Triage](agents/shipment-exception-triage/) | Sets out a late, damaged, held or short shipment with the hours late the system works out, and proposes one route | Workflow, event-triggered | Freight and fleet desk |
| 10 | [Carrier Invoice Audit](agents/carrier-invoice-audit/) | Checks each invoice line against the rate card in force, accessorials and duplicates | Workflow, API | Freight and fleet desk |
| 11 | [Proof of Delivery Dispute Review](agents/proof-of-delivery-dispute-review/) | Sets out each disputed delivery fact as yes, no or unknown from the records | Workflow, event-triggered | Freight and fleet desk |
| 12 | [Driver Hours and Vehicle Check](agents/driver-hours-and-vehicle-check/) | Each morning, each driver's hours and each vehicle's inspection against the fleet rules | Workflow, scheduled | Freight and fleet desk |
| 14 | [Warehouse Cycle Count Review](agents/warehouse-cycle-count-review/) | Sets a cycle count against the book stock and lists each variance over tolerance, both ways | Workflow, event-triggered | Freight and fleet desk |
| 15 | [Route Cost Variance Review](agents/route-cost-variance-review/) | Each month, each route's planned trip cost against the actual, with the planner's cause for each route over plan | Workflow, scheduled | Freight and fleet desk |
| 16 | [Cold Chain Excursion Review](agents/cold-chain-excursion-review/) | Reads a reefer shipment's temperature log against the product's limit and lists each excursion and gap | Workflow, API | Freight and fleet desk |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Port and terminal desk](desks/port-terminal/) | Vessel Call Readiness, Berth and Yard Plan Review, Dangerous Goods Declaration Check, Demurrage and Detention Review | The harbour master's office; the terminal planning manager; the dangerous goods officer; the commercial manager |
| [Customs and trade desk](desks/customs-trade/) | Import Declaration Check, Shipment Document Discrepancy Review, Free Zone Stock Reconciliation | The customs broker supervisor; the documentation officer; the free zone compliance officer |
| [Freight and fleet desk](desks/freight-fleet/) | Shipment Exception Triage, Carrier Invoice Audit, Proof of Delivery Dispute Review, Driver Hours and Vehicle Check | The operations controller; the freight payables officer; the customer service team leader; the fleet manager |

## How an agent reaches the operator's systems

1. **An imported API.** The operator gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the operator's own cluster.
3. **A knowledge source.** The customer service guide, procedures and contracts, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated operator in [`demo-port/`](../demo-port/README.md) offers the first two routes, and its [scenario list](../demo-port/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Simulated data

Ilvane Ports and Logistics does not exist. Every party, vessel, container, declaration, shipment, invoice, driver and record of it in this repository is simulated, and is labelled as simulated where it appears. No port, shipping line, carrier, customs authority, tariff, regulation or code set in this pack is real.
