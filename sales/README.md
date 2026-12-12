# AI agents for sales: 19 examples with tests

Nineteen AI agent examples for a sales team: inbound lead checks (lead qualification) and routing, deal approval packs, quote and order form checks, forecast preparation, stalled deals, renewals, account plans, commission statements and more.

A department starter pack: a sales team can build them on the Katonic platform, whatever the company's industry, and the three desks people use twelve of them through. They are specified against the same simulated company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the simulated country Meridia, about 1,200 staff, and a sales team that sells the group's fittings, installation and maintenance to building, housing, facilities, utility, marine and rail customers.

The simulated company's systems run with their tests in [demo-company](../demo-company/README.md). [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) says what was read before the design was written.

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent sends an email or a quote to a customer, changes a deal's stage, approves a discount, signs or sends a quote or an order form, assigns a lead, merges or changes a record of the customer relationship system, approves a partner's registration, renews a contract, pays or changes commission, assigns an account or asks a customer for a reference.

## Four things to know before you read the tables

- **A department pack.** Nineteen agents, one proven example of each kind of work a sales team does, for a customer in any industry. The names of the first twelve are the names of the Sales page of the Katonic website.
- **A workflow agent is a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. Its `workflow/` folder holds the steps and the code. One agent, Customer Proposal Deck Draft, is model-led: a model agent with read tools chooses what to read and drafts, and code checks every quote and figure of its answer.
- **The system does the sums.** Fit scores, open leads per owner, discounts, margins, totals against quotes, days since the last activity, forecast totals and gaps, notice dates, usage rates and capped price uplifts come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A lead from a competitor's domain, a lead routed to the person who qualified it, a quote approved by its preparer, an order form countersigned by the deal's own owner, an activity recorded long after its date: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Leads and accounts** | | | |
| 1 | [Inbound Lead Check](agents/inbound-lead-check/) | Checks an inbound lead against the served list, the consent, the competitor list and the records held, with the fit score and its band | Workflow, event-triggered | Leads and accounts desk |
| 2 | [Lead Routing](agents/lead-routing/) | Proposes the owner of a sales-ready lead by segment, territory, the account held and each owner's open leads | Workflow, event-triggered | Leads and accounts desk |
| 3 | [Duplicate Record Check](agents/duplicate-record-check/) | Sets out the accounts that may be the same company, the record that would survive and what a merge would move | Workflow, event-triggered | Leads and accounts desk |
| 4 | [Partner Deal Registration Check](agents/partner-deal-registration-check/) | Checks a partner's deal registration against its agreement, its tier's limit and the account's other records | Workflow, event-triggered | Leads and accounts desk |
| | **Deals and quotes** | | | |
| 5 | [Record Check](agents/record-check/) | Checks an opportunity's fields for its stage, its close date, amount, stage history, next step and close date moves | Workflow, event-triggered | Deal desk |
| 6 | [Quote Check](agents/quote-check/) | Checks each quote line against the price book, with the discount and who approves it, the margin, the validity and the terms | Workflow, event-triggered | Deal desk |
| 7 | [Deal Approval Pack](agents/deal-approval-pack/) | Sets out the discount, the approver the matrix names, the margin and the terms, and drafts the approval pack; the approver approves before it is recorded | Workflow, event-triggered, with an approval | Deal desk |
| 8 | [Order Form Check](agents/order-form-check/) | Checks a returned order form against the accepted quote, the signatory, the date signed, the deal approval and the countersignature | Workflow, event-triggered | Deal desk |
| | **Pipeline, forecast and renewals** | | | |
| 9 | [Stalled Deal List](agents/stalled-deal-list/) | For an owner, each open opportunity with its days since the last activity against the stage's limit and its close date | Workflow, scheduled | Pipeline desk |
| 10 | [Forecast Preparation](agents/forecast-preparation/) | For an owner and a quarter, the quota, closed won, commit, best case, the forecast and gap, and the owner's call against it | Workflow, scheduled | Pipeline desk |
| 11 | [Renewal Preparation](agents/renewal-preparation/) | For a maintenance subscription, the notice date, the usage, the price after the capped uplift and the open support cases | Workflow, scheduled | Pipeline desk |
| 12 | [Product and Policy Q&A](agents/product-and-policy-qa/) | Answers a question from the numbered sections of the sales policy, with the section cited | Conversational, answering | Chat |
| | **Accounts, commission and reviews** | | | |
| 13 | [Account Plan Preparation](agents/account-plan-preparation/) | Drafts an account's plan from its contacts, the orders of the last 12 months, its support cases and its open opportunities | Workflow, acting | Work Room, Automations |
| 14 | [Discount Approval Check](agents/discount-approval-check/) | Reads a quote's discount against the approval matrix and names the approver it requires, with the approver named and any rebate | Workflow, acting | Work Room, Automations |
| 15 | [Commission Statement Check](agents/commission-statement-check/) | Reads the deals a payee closed won in the month against the commission plan and names each line that differs from the statement | Workflow, acting | Work Room, Automations |
| 16 | [Win and Loss Review](agents/win-and-loss-review/) | For a month that has ended, the closed deals grouped by outcome and recorded reason, with the deals that hold no reason | Workflow, scheduled | Work Room, Automations |
| 17 | [Territory Coverage Check](agents/territory-coverage-check/) | For a territory, each account against its owner and its last activity, with the accounts with no owner or no activity in 90 days | Workflow, scheduled | Work Room, Automations |
| 18 | [Reference Customer Check](agents/reference-customer-check/) | Reads a reference request against the customer's consent and its uses in the last 90 days, and names an overused reference | Workflow, acting | Work Room, Automations |
| 19 | [Customer Proposal Deck Draft](agents/customer-proposal-deck-draft/) | Drafts the proposal deck for an open deal as an outline of slides, each point with the record it rests on and every figure the system's, for the seller to edit and send | Workflow, acting, model-led | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## Simulated data

Tarnwell Group does not exist, and neither do its customers, prospects, partners and competitors. Every entity, employee, account, contact, lead, opportunity, quote, order form, partner and record of it in this repository is simulated. No law, regulator, standard body, product or company in this pack is real.
