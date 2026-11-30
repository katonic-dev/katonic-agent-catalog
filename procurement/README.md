# Procurement department pack

A department starter pack: twelve agents a procurement team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same invented company as the finance and HR packs, Tarnwell Group: three legal entities in the invented country Meridia, about 1,200 staff, and a shared procurement team that buys for all three.

**Status: the design is written ([spec](spec/00-company-and-rules.md), and the [open-source review](OPEN-SOURCE-REVIEW.md)); the procurement system, all twelve agent folders and the three desks are written. All twelve agents are published on a development cluster.** The State column says where each agent stands.

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md), then [procurement's own frame](spec/00-company-and-rules.md). The files `01` to `03` give one group each, and `04` gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent approves a requisition, raises or changes a purchase order, awards a request for quotation, onboards or blocks a supplier, signs or renews a contract, changes a price or writes to a supplier.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work a procurement team does, for a customer in any industry.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations, a clock or an arriving record starts it, and a desk shows its result.
- **The system does the sums.** Weighted quote scores, budget left, cumulative change percentages, on-time rates, spend shares, price differences and notice deadlines come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A split requisition under a limit, a requester who is also the approver, a quote that arrived after the closing time, a supplier's bank account already held by another vendor: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Requisitions and sourcing** ([spec](spec/01-requisitions-and-sourcing.md)) | | | | |
| 1 | [Purchase Requisition Check](agents/purchase-requisition-check/) | Checks a requisition against the catalogue and contract prices, the budget left, the approver and the purchasing rules | Workflow, event-triggered | Requisitions and sourcing desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 2 | [Quote Comparison](agents/quote-comparison/) | Scores each quote against the request's weighted criteria, names late quotes and drafts the award; the category manager approves before it is recorded | Workflow, event-triggered, with an approval | Requisitions and sourcing desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 3 | [Sole-Source Justification Check](agents/sole-source-justification-check/) | Sets out a request to buy from one supplier against the allowed reasons, limits and evidence | Workflow, event-triggered | Requisitions and sourcing desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 4 | [Purchase Order Change Review](agents/purchase-order-change-review/) | Checks a change to an issued purchase order against the original, the cumulative change and what was already received or invoiced | Workflow, event-triggered | Requisitions and sourcing desk | Published on a development cluster; right-answer test run once; run from Work Room |
| | **Suppliers** ([spec](spec/02-suppliers.md)) | | | | |
| 5 | [Supplier Onboarding Check](agents/supplier-onboarding-check/) | Checks a new supplier's documents, screening record, bank confirmation and declared conflicts of interest | Workflow, event-triggered | Supplier desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 6 | [Supplier Performance Scorecard](agents/supplier-performance-scorecard/) | For a supplier and a quarter, on-time delivery, quality and invoice accuracy with the weighted score | Workflow, scheduled | Supplier desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 7 | [Supplier Risk Review](agents/supplier-risk-review/) | Sets out a supplier's risk entries: expiring certificates, spend concentration, open incidents and recorded ratings | Workflow, scheduled | Supplier desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 8 | [Catalogue Price Check](agents/catalogue-price-check/) | Checks each invoiced or ordered price against the contract price in force, with the overcharge the system works out | Workflow, scheduled | Supplier desk | Published on a development cluster; right-answer test run once; run from Work Room |
| | **Contracts** ([spec](spec/03-contracts.md)) | | | | |
| 9 | [Contract Renewal Watch](agents/contract-renewal-watch/) | Contracts reaching their notice date, with the spend under each and the renewal terms | Workflow, scheduled | Contracts desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 10 | [Off-Contract Spend Review](agents/off-contract-spend-review/) | For a cost centre and month, spend with suppliers outside the contract that covers it | Workflow, scheduled | Contracts desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 11 | [Contract Clause Check](agents/contract-clause-check/) | Checks a draft contract's clauses against the standard clause library and its limits | Workflow, event-triggered | Contracts desk | Published on a development cluster; right-answer test run once; run from Work Room |
| 12 | [Procurement Policy Q&A](agents/procurement-policy-qa/) | Answers a question from the numbered sections of the procurement policy, with the section cited | Conversational, answering | Chat | Published on a development cluster; right-answer test run once; run from Work Room |

## Invented data

Tarnwell Group does not exist. Every entity, employee, supplier, requisition, quote, contract and record of it in this repository is invented. No law, regulator, standard body or product in this pack is real.
