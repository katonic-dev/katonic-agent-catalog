# AI agents for finance: 18 examples with tests

Eighteen AI agent examples for a finance department: invoice three-way match, duplicate payment and vendor bank change checks, bank reconciliation exceptions, month-end close, journal entry review, accruals, collections, cash forecast, expense claims and more.

A department starter pack: a finance team can build them on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against one simulated company, Tarnwell Group: three legal entities in the simulated country Meridia (a manufacturer, a distributor and a services business) with one shared finance team. The [HR pack](../hr/README.md) works against the same company.

The simulated company's finance systems run with their tests in [demo-company](../demo-company/README.md), and the finance policy is in [library/policy](library/policy/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent approves, posts, pays, changes bank details, writes off, extends credit, sends a letter or files anything.

## Four things to know before you read the tables

- **A department pack.** Eighteen agents, one proven example of each kind of work a finance team does, for a customer in any industry.
- **A workflow agent is a tested chat agent with a workflow around it.** The workflow gives staff a form in Work Room, Automations, and lets a clock or an event start it. Its one work step hands the case to the agent, and an approval step stands before any change that waits for a person. Its `workflow.yaml` holds the trigger, the form and the steps.
- **The system does the sums.** Tolerances, duplicates, limits, balances, differences, ageing, variances and working days come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A bank detail changed shortly before a payment, a split claim, a preparer who is also the approver: each is given as the record that holds it, in a row of its own, and no one is accused.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Payables** | | | |
| 1 | [Invoice Three-Way Match](agents/invoice-three-way-match/) | Matches a vendor invoice to its purchase order and goods receipt, line by line, with tolerances and duplicates the system works out | Workflow, event-triggered | Payables desk |
| 2 | [Vendor Bank Change Check](agents/vendor-bank-change-check/) | Sets out the signals around a request to change a vendor's bank details, each as the record that holds it | Workflow, event-triggered | Payables desk |
| 3 | [Expense Claim Review](agents/expense-claim-review/) | Checks each line of an expense claim against the policy limits, receipts and approver, and finds split claims | Workflow, event-triggered | Payables desk |
| 4 | [Payment Run Review](agents/payment-run-review/) | Reviews a proposed payment run: due dates, discounts, approver limits, duplicates and recent bank changes | Workflow, scheduled | Payables desk |
| 5 | [Duplicate Payment Check](agents/duplicate-payment-check/) | Checks an invoice proposed for payment against the vendor's paid and proposed invoices and lists the likely duplicates by vendor, amount, date and reference | Workflow, acting | Payables desk |
| 6 | [Tax Invoice Check](agents/tax-invoice-check/) | Checks each line of an incoming invoice against the tax rules for the vendor's registration and names a missing or wrong tax line | Workflow, acting | Payables desk |
| | **Close and controls** | | | |
| 7 | [Journal Entry Review](agents/journal-entry-review/) | Checks a manual journal: balance, segregation of duties, approval limit, open period, and recorded flags | Workflow, event-triggered | Close and controls desk |
| 8 | [Bank Reconciliation Exceptions](agents/bank-reconciliation-exceptions/) | Each morning, the unmatched bank lines and ledger items with the system's unexplained difference | Workflow, scheduled | Close and controls desk |
| 9 | [Intercompany Reconciliation](agents/intercompany-reconciliation/) | For a month, each entity pair's balances, the difference and what explains it | Workflow, scheduled | Close and controls desk |
| 10 | [Month-End Close Checklist](agents/month-end-close-checklist/) | Each close task's owner, due day, evidence and dependencies, with the days of the close left | Workflow, scheduled | Close and controls desk |
| 11 | [Accrual Review](agents/accrual-review/) | At a month's end, the open purchase order lines with the accruals to book at the order's price, the lines with no support and the receipts over the order | Workflow, scheduled | Close and controls desk |
| 12 | [Fixed Asset Addition Check](agents/fixed-asset-addition-check/) | Checks each line of a capital invoice against the capitalisation rules and names a line expensed or capitalised wrongly | Workflow, acting | Close and controls desk |
| | **Receivables and planning** | | | |
| 13 | [Credit Limit Review](agents/credit-limit-review/) | Sets out a request for credit against the credit rules, payment history and exposure | Workflow, event-triggered | Receivables and planning desk |
| 14 | [Collections Prioritisation](agents/collections-prioritisation/) | Orders the overdue accounts by the system's priority and drafts the dunning letter; the credit controller approves before it is sent | Workflow, scheduled, with an approval | Receivables and planning desk |
| 15 | [Customer Refund Review](agents/customer-refund-review/) | Checks a refund request against its receipt, its credit note and the approval, and names a mismatch or a missing approval | Workflow, acting | Receivables and planning desk |
| 16 | [Budget Variance Commentary](agents/budget-variance-commentary/) | For a cost centre and month, the variance and the parts that explain it, with what is left unexplained | Workflow, scheduled | Receivables and planning desk |
| 17 | [Cash Forecast Preparation](agents/cash-forecast-preparation/) | From the receivables, the payables and the payment calendar, the 13-week cash view with each week against the minimum and the assumptions shown | Workflow, scheduled | Receivables and planning desk |
| 18 | [Finance Policy Q&A](agents/finance-policy-qa/) | Answers a question from the numbered sections of the finance policy, with the section cited | Conversational, answering | Chat |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Payables desk](desks/payables/) | Invoice Three-Way Match, Vendor Bank Change Check, Expense Claim Review, Payment Run Review | The accounts payable officer; the vendor master team lead; the expenses team lead; the finance controller |
| [Close and controls desk](desks/close-controls/) | Journal Entry Review, Bank Reconciliation Exceptions, Intercompany Reconciliation, Month-End Close Checklist | The finance controller; the treasury accountant; the group reporting accountant |
| [Receivables and planning desk](desks/receivables-planning/) | Credit Limit Review, Collections Prioritisation, Budget Variance Commentary | The credit controller; the finance business partner |

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Policies, procedures and the handbook, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated company in [`demo-company/`](../demo-company/README.md) offers the first two routes, and its [scenario list](../demo-company/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Simulated data

Tarnwell Group does not exist. Every entity, employee, vendor, customer, invoice, journal, bank and record of it in this repository is simulated, and is labelled as simulated where it appears. No bank, tax authority, accounting standard body or law in this pack is real.
