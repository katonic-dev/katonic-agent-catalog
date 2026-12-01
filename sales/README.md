# Sales department pack

A department starter pack: twelve agents a sales team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same invented company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the invented country Meridia, about 1,200 staff, and a sales team that sells the group's fittings, installation and maintenance to building, housing, facilities, utility, marine and rail customers.

**Status: the design is written ([spec](spec/00-company-and-rules.md), and the [open-source review](OPEN-SOURCE-REVIEW.md)); the sales system of the invented company, the sales policy documents, all twelve agent folders and the three desks ([leads and accounts](desks/leads-accounts/), [deal](desks/deal/), [pipeline](desks/pipeline/)) are written. The desks are tested against the engine's stand-in agent through its API; no person has looked at them yet. No agent is built on a cluster yet.** The State column says where each agent stands.

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md), then [sales's own frame](spec/00-company-and-rules.md). The files `01` to `03` give one group each, and `04` gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent sends an email or a quote to a customer, changes a deal's stage, approves a discount, signs or sends a quote or an order form, assigns a lead, merges or changes a record of the customer relationship system, approves a partner's registration or renews a contract.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work a sales team does, for a customer in any industry. Their names are the names of the Sales page of the Katonic website.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, code checks the read and writes the reply, and the system saves the draft. Staff start it from Work Room, Automations, a clock or an arriving record starts it, and a desk shows its result.
- **The system does the sums.** Fit scores, open leads per owner, discounts, margins, totals against quotes, days since the last activity, forecast totals and gaps, notice dates, usage rates and capped price uplifts come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A lead from a competitor's domain, a lead routed to the person who qualified it, a quote approved by its preparer, an order form countersigned by the deal's own owner, an activity recorded long after its date: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Leads and accounts** ([spec](spec/01-leads-and-accounts.md)) | | | | |
| 1 | [Inbound Lead Check](agents/inbound-lead-check/) | Checks an inbound lead against the served list, the consent, the competitor list and the records held, with the fit score and its band | Workflow, event-triggered | Leads and accounts desk | Written. Not yet built on a cluster |
| 2 | [Lead Routing](agents/lead-routing/) | Proposes the owner of a sales-ready lead by segment, territory, the account held and each owner's open leads | Workflow, event-triggered | Leads and accounts desk | Written. Not yet built on a cluster |
| 3 | [Duplicate Record Check](agents/duplicate-record-check/) | Sets out the accounts that may be the same company, the record that would survive and what a merge would move | Workflow, event-triggered | Leads and accounts desk | Written. Not yet built on a cluster |
| 4 | [Partner Deal Registration Check](agents/partner-deal-registration-check/) | Checks a partner's deal registration against its agreement, its tier's limit and the account's other records | Workflow, event-triggered | Leads and accounts desk | Written. Not yet built on a cluster |
| | **Deals and quotes** ([spec](spec/02-deals-and-quotes.md)) | | | | |
| 5 | [Record Check](agents/record-check/) | Checks an opportunity's fields for its stage, its close date, amount, stage history, next step and close date moves | Workflow, event-triggered | Deal desk | Written. Not yet built on a cluster |
| 6 | [Quote Check](agents/quote-check/) | Checks each quote line against the price book, with the discount and who approves it, the margin, the validity and the terms | Workflow, event-triggered | Deal desk | Written. Not yet built on a cluster |
| 7 | [Deal Approval Pack](agents/deal-approval-pack/) | Sets out the discount, the approver the matrix names, the margin and the terms, and drafts the approval pack; the approver approves before it is recorded | Workflow, event-triggered, with an approval | Deal desk | Written. Not yet built on a cluster |
| 8 | [Order Form Check](agents/order-form-check/) | Checks a returned order form against the accepted quote, the signatory, the date signed, the deal approval and the countersignature | Workflow, event-triggered | Deal desk | Written. Not yet built on a cluster |
| | **Pipeline, forecast and renewals** ([spec](spec/03-pipeline-forecast-and-renewals.md)) | | | | |
| 9 | [Stalled Deal List](agents/stalled-deal-list/) | For an owner, each open opportunity with its days since the last activity against the stage's limit and its close date | Workflow, scheduled | Pipeline desk | Written. Not yet built on a cluster |
| 10 | [Forecast Preparation](agents/forecast-preparation/) | For an owner and a quarter, the quota, closed won, commit, best case, the forecast and gap, and the owner's call against it | Workflow, scheduled | Pipeline desk | Written. Not yet built on a cluster |
| 11 | [Renewal Preparation](agents/renewal-preparation/) | For a maintenance subscription, the notice date, the usage, the price after the capped uplift and the open support cases | Workflow, scheduled | Pipeline desk | Written. Not yet built on a cluster |
| 12 | [Product and Policy Q&A](agents/product-and-policy-qa/) | Answers a question from the numbered sections of the sales policy, with the section cited | Conversational, answering | Chat | Written. Not yet built on a cluster |

## Invented data

Tarnwell Group does not exist, and neither do its customers, prospects, partners and competitors. Every entity, employee, account, contact, lead, opportunity, quote, order form, partner and record of it in this repository is invented. No law, regulator, standard body, product or company in this pack is real.
