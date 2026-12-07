# AI agents for procurement: 18 examples with tests

Eighteen AI agent examples for a procurement department: purchase requisition checks, quote comparison, supplier onboarding and risk, sole-source justification, contract clauses and renewals, off-contract spend, goods receipt discrepancies and more.

A department starter pack: a procurement team can build them on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same simulated company as the finance and HR packs, Tarnwell Group: three legal entities in the simulated country Meridia, about 1,200 staff, and a shared procurement team that buys for all three.

The simulated company's procurement system runs with its tests in [demo-company](../demo-company/README.md). [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) says what was read before the design was written.

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent approves a requisition, raises or changes a purchase order, awards a request for quotation, onboards or blocks a supplier, signs or renews a contract, changes a price or writes to a supplier.

## Four things to know before you read the tables

- **A department pack.** Eighteen agents, one proven example of each kind of work a procurement team does, for a customer in any industry.
- **A workflow agent is built in one of two forms.** Most hand the case to a tested chat agent from a workflow with a form, a trigger and, where a change waits for a person, an approval step. Those with a `workflow/` folder are a workflow of fixed steps: tools read, one model step gives the judgement, and code checks it, saves the draft and writes the reply.
- **The system does the sums.** Weighted quote scores, budget left, cumulative change percentages, on-time rates, spend shares, price differences and notice deadlines come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A split requisition under a limit, a requester who is also the approver, a quote that arrived after the closing time, a supplier's bank account already held by another vendor: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Requisitions and sourcing** | | | |
| 1 | [Purchase Requisition Check](agents/purchase-requisition-check/) | Checks a requisition against the catalogue and contract prices, the budget left, the approver and the purchasing rules | Workflow, event-triggered | Requisitions and sourcing desk |
| 2 | [Quote Comparison](agents/quote-comparison/) | Scores each quote against the request's weighted criteria, names late quotes and drafts the award; the category manager approves before it is recorded | Workflow, event-triggered, with an approval | Requisitions and sourcing desk |
| 3 | [Sole-Source Justification Check](agents/sole-source-justification-check/) | Sets out a request to buy from one supplier against the allowed reasons, limits and evidence | Workflow, event-triggered | Requisitions and sourcing desk |
| 4 | [Purchase Order Change Review](agents/purchase-order-change-review/) | Checks a change to an issued purchase order against the original, the cumulative change and what was already received or invoiced | Workflow, event-triggered | Requisitions and sourcing desk |
| | **Suppliers** | | | |
| 5 | [Supplier Onboarding Check](agents/supplier-onboarding-check/) | Checks a new supplier's documents, screening record, bank confirmation and declared conflicts of interest | Workflow, event-triggered | Supplier desk |
| 6 | [Supplier Performance Scorecard](agents/supplier-performance-scorecard/) | For a supplier and a quarter, on-time delivery, quality and invoice accuracy with the weighted score | Workflow, scheduled | Supplier desk |
| 7 | [Supplier Risk Review](agents/supplier-risk-review/) | Sets out a supplier's risk entries: expiring certificates, spend concentration, open incidents and recorded ratings | Workflow, scheduled | Supplier desk |
| 8 | [Catalogue Price Check](agents/catalogue-price-check/) | Checks each invoiced or ordered price against the contract price in force, with the overcharge the system works out | Workflow, scheduled | Supplier desk |
| | **Contracts** | | | |
| 9 | [Contract Renewal Watch](agents/contract-renewal-watch/) | Contracts reaching their notice date, with the spend under each and the renewal terms | Workflow, scheduled | Contracts desk |
| 10 | [Off-Contract Spend Review](agents/off-contract-spend-review/) | For a cost centre and month, spend with suppliers outside the contract that covers it | Workflow, scheduled | Contracts desk |
| 11 | [Contract Clause Check](agents/contract-clause-check/) | Checks a draft contract's clauses against the standard clause library and its limits | Workflow, event-triggered | Contracts desk |
| 12 | [Procurement Policy Q&A](agents/procurement-policy-qa/) | Answers a question from the numbered sections of the procurement policy, with the section cited | Conversational, answering | Chat |
| | **Checks beside the desks** | | | |
| 13 | [Goods Receipt Discrepancy Review](agents/goods-receipt-discrepancy-review/) | Reads a goods receipt against its purchase order and lists the short, over and wrong-item lines | Workflow, event-triggered | Work Room, Automations |
| 14 | [Tender Clarification Log](agents/tender-clarification-log/) | Reads bidders' questions on a tender, groups them and drafts each answer as a whole sentence of the tender documents | Workflow, event-triggered, with one model step | Work Room, Automations |
| 15 | [Supplier Insurance and Certificate Check](agents/supplier-insurance-and-certificate-check/) | Reads a supplier's certificates against those its supply kind needs and lists the expired, the expiring and the missing | Workflow, scheduled | Work Room, Automations |
| 16 | [Savings Tracker Check](agents/savings-tracker-check/) | Reads claimed savings against the purchase orders raised and flags savings with no order behind them | Workflow, scheduled | Work Room, Automations |
| 17 | [Maverick Buyer Report](agents/maverick-buyer-report/) | Reads card and other spend outside a purchase order by cost centre and lists repeat buying outside the agreed routes | Workflow, scheduled | Work Room, Automations |
| 18 | [Contract Award Recommendation](agents/contract-award-recommendation/) | Reads the scored evaluation and due-diligence results and drafts the award paper for the approver | Workflow, event-triggered | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## Simulated data

Tarnwell Group does not exist. Every entity, employee, supplier, requisition, quote, contract and record of it in this repository is simulated. No law, regulator, standard body or product in this pack is real.
