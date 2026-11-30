# Finance department pack

A department starter pack: twelve agents a finance team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against one invented company, Tarnwell Group: three legal entities in the invented country Meridia (a manufacturer, a distributor and a services business) with one shared finance team. The [HR pack](../hr/README.md) works against the same company.

**Status: the design is written; the invented company's four finance systems are built with their tests ([demo-company](../demo-company/README.md)), and the finance policy is written as documents ([library/policy](library/policy/README.md)); all twelve agent folders and the three desks are written; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). Nothing is built on a cluster.** The State column says where each one stands.

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md). The files `01` to `03` give one group each, and [04](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent approves, posts, pays, changes bank details, writes off, extends credit, sends a letter or files anything.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work a finance team does, for a customer in any industry.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. A dunning letter waits for the credit controller's approval in the workflow before anything is sent.
- **The system does the sums.** Tolerances, duplicates, limits, balances, differences, ageing, variances and working days come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A bank detail changed shortly before a payment, a split claim, a preparer who is also the approver: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Payables** ([spec](spec/01-payables.md)) | | | | |
| 1 | [Invoice Three-Way Match](agents/invoice-three-way-match/) | Matches a vendor invoice to its purchase order and goods receipt, line by line, with tolerances and duplicates the system works out | Workflow, event-triggered | Payables desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 2 | [Vendor Bank Change Check](agents/vendor-bank-change-check/) | Sets out the signals around a request to change a vendor's bank details, each as the record that holds it | Workflow, event-triggered | Payables desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 3 | [Expense Claim Review](agents/expense-claim-review/) | Checks each line of an expense claim against the policy limits, receipts and approver, and finds split claims | Workflow, event-triggered | Payables desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 4 | [Payment Run Review](agents/payment-run-review/) | Reviews a proposed payment run: due dates, discounts, approver limits, duplicates and recent bank changes | Workflow, scheduled | Payables desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| | **Close and controls** ([spec](spec/02-close-and-controls.md)) | | | | |
| 5 | [Journal Entry Review](agents/journal-entry-review/) | Checks a manual journal: balance, segregation of duties, approval limit, open period, and recorded flags | Workflow, event-triggered | Close and controls desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 6 | [Bank Reconciliation Exceptions](agents/bank-reconciliation-exceptions/) | Each morning, the unmatched bank lines and ledger items with the system's unexplained difference | Workflow, scheduled | Close and controls desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 7 | [Intercompany Reconciliation](agents/intercompany-reconciliation/) | For a month, each entity pair's balances, the difference and what explains it | Workflow, scheduled | Close and controls desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 8 | [Month-End Close Checklist](agents/month-end-close-checklist/) | Each close task's owner, due day, evidence and dependencies, with the days of the close left | Workflow, scheduled | Close and controls desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| | **Receivables and planning** ([spec](spec/03-receivables-and-planning.md)) | | | | |
| 9 | [Credit Limit Review](agents/credit-limit-review/) | Sets out a request for credit against the credit rules, payment history and exposure | Workflow, event-triggered | Receivables and planning desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 10 | [Collections Prioritisation](agents/collections-prioritisation/) | Orders the overdue accounts by the system's priority and drafts the dunning letter; the credit controller approves before it is sent | Workflow, scheduled, with an approval | Receivables and planning desk | Published on a development cluster; right-answer test run once; workflow built, waiting for a release manager's approval to go live |
| 11 | [Budget Variance Commentary](agents/budget-variance-commentary/) | For a cost centre and month, the variance and the parts that explain it, with what is left unexplained | Workflow, scheduled | Receivables and planning desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 12 | [Finance Policy Q&A](agents/finance-policy-qa/) | Answers a question from the numbered sections of the finance policy, with the section cited | Conversational, answering | Chat | Published on a development cluster; right-answer test run once |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Payables desk](desks/payables/) | Invoice Three-Way Match, Vendor Bank Change Check, Expense Claim Review, Payment Run Review | The accounts payable officer; the vendor master team lead; the expenses team lead; the finance controller | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Close and controls desk](desks/close-controls/) | Journal Entry Review, Bank Reconciliation Exceptions, Intercompany Reconciliation, Month-End Close Checklist | The finance controller; the treasury accountant; the group reporting accountant | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Receivables and planning desk](desks/receivables-planning/) | Credit Limit Review, Collections Prioritisation, Budget Variance Commentary | The credit controller; the finance business partner | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Policies, procedures and the handbook, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented company in [`demo-company/`](../demo-company/README.md) offers the first two routes, and its [scenario list](../demo-company/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Invented data

Tarnwell Group does not exist. Every entity, employee, vendor, customer, invoice, journal, bank and record of it in this repository is invented, and is labelled as invented where it appears. No bank, tax authority, accounting standard body or law in this pack is real.
