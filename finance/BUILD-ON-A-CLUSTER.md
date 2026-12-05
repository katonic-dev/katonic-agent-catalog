# Building the finance pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

This page is written by `demo-company/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company/requirements-dev.txt`. Run the company's tests once, from `demo-company`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <company>/<system>/openapi.json` answers for `registry`, `payables`, `ledger`, `receivables`, `people`, `payroll`, `procurement`.
- `GET <company>/payables/invoices/INV-7301` with the key gives the vendor invoice, and without the key gives 401.

## Step 2: 3 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system the agents use (`payables`, `ledger`, `receivables`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell demo company: payables` | 30 |
| `Tarnwell demo company: ledger` | 32 |
| `Tarnwell demo company: receivables` | 19 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

17 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_expense_claim_review` | Expense Claim Review |
| `save_invoice_match` | Invoice Three-Way Match |
| `save_payment_run_review` | Payment Run Review |
| `save_bank_change_check` | Vendor Bank Change Check |
| `save_bank_reconciliation_review` | Bank Reconciliation Exceptions |
| `save_intercompany_reconciliation` | Intercompany Reconciliation |
| `save_journal_review` | Journal Entry Review |
| `save_close_checklist_review` | Month-End Close Checklist |
| `save_variance_commentary` | Budget Variance Commentary |
| `save_collections_list` | Collections Prioritisation |
| `save_credit_limit_review` | Credit Limit Review |
| `save_accrual_review` | Accrual Review |
| `save_fixed_asset_check` | Fixed Asset Addition Check |
| `save_duplicate_payment_check` | Duplicate Payment Check |
| `save_cash_forecast` | Cash Forecast Preparation |
| `save_tax_invoice_check` | Tax Invoice Check |
| `save_refund_review` | Customer Refund Review |

Tools that change a record: `record_award`, `send_dunning_letter`, `send_offer_letter`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_dunning_letter` is a step of one workflow, after that workflow's approval by the credit controller.

## Step 4: build and test the chat agents

For each agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Expense Claim Review](agents/expense-claim-review/) | reasoning | payables | `get_expense_claim_review`, `save_expense_claim_review` | 12 |
| [Invoice Three-Way Match](agents/invoice-three-way-match/) | reasoning | payables | `get_invoice_match`, `save_invoice_match` | 12 |
| [Payment Run Review](agents/payment-run-review/) | reasoning | payables | `get_payment_run_review`, `save_payment_run_review` | 11 |
| [Vendor Bank Change Check](agents/vendor-bank-change-check/) | reasoning | payables | `get_bank_change_check`, `save_bank_change_check` | 11 |
| [Bank Reconciliation Exceptions](agents/bank-reconciliation-exceptions/) | reasoning | ledger | `get_bank_reconciliation`, `save_bank_reconciliation_review` | 16 |
| [Intercompany Reconciliation](agents/intercompany-reconciliation/) | reasoning | ledger | `get_intercompany_reconciliation`, `save_intercompany_reconciliation` | 14 |
| [Journal Entry Review](agents/journal-entry-review/) | reasoning | ledger | `get_journal_review`, `save_journal_review` | 13 |
| [Month-End Close Checklist](agents/month-end-close-checklist/) | reasoning | ledger | `get_close_checklist`, `save_close_checklist_review` | 14 |
| [Budget Variance Commentary](agents/budget-variance-commentary/) | reasoning | receivables | `get_variance_commentary`, `save_variance_commentary` | 14 |
| [Collections Prioritisation](agents/collections-prioritisation/) | reasoning | receivables | `get_collections_list`, `save_collections_list` | 14 |
| [Credit Limit Review](agents/credit-limit-review/) | reasoning | receivables | `get_credit_limit_review`, `save_credit_limit_review` | 12 |
| [Accrual Review](agents/accrual-review/) | reasoning | ledger | `get_accrual_review`, `save_accrual_review` | 8 |
| [Fixed Asset Addition Check](agents/fixed-asset-addition-check/) | reasoning | ledger | `get_fixed_asset_check`, `save_fixed_asset_check` | 7 |
| [Duplicate Payment Check](agents/duplicate-payment-check/) | reasoning | payables | `get_duplicate_payment_check`, `save_duplicate_payment_check` | 8 |
| [Cash Forecast Preparation](agents/cash-forecast-preparation/) | reasoning | ledger | `get_cash_forecast`, `save_cash_forecast` | 8 |
| [Tax Invoice Check](agents/tax-invoice-check/) | reasoning | payables | `get_tax_invoice_check`, `save_tax_invoice_check` | 7 |
| [Customer Refund Review](agents/customer-refund-review/) | reasoning | receivables | `get_refund_review`, `save_refund_review` | 8 |
| [Finance Policy Q&A](agents/finance-policy-qa/) | balanced | ledger | `search_finance_policy`, `get_policy_section` | 10 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The company is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the company with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the company holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Collections Prioritisation, the letters recorded as sent are as they were.

### The agent that is also tried with documents

After Finance Policy Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/policy](library/policy/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 17 workflows

Each workflow hands its case to the tested chat agent of the same name, so staff can start it from Work Room, Automations, and a clock or an event can start it. The table gives how each workflow starts, what its form asks and the message its work step builds.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Expense Claim Review (automation) | the arrival `expense-claim`, or by hand | Expense claim | `Review expense claim {{claim_id}}.` |
| Invoice Three-Way Match (automation) | the arrival `vendor-invoice`, or by hand | Vendor invoice | `Match vendor invoice {{invoice_id}}.` |
| Payment Run Review (automation) | a clock (Each Tuesday and Thursday at 10:00, for the run proposed for that day. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's field empty, and each run asks for the run of the company's day. The payables system reads a date left empty, or written as today, as the company's date and names the date it read), or by hand | Run date (leave empty for today) (may be empty) | `Review the payment run for {{run_date}}.` |
| Vendor Bank Change Check (automation) | the arrival `bank-change-request`, or by hand | Bank change request | `Check bank change request {{request_id}}.` |
| Bank Reconciliation Exceptions (automation) | a clock (Each working day at 07:00, for the statements of the working day before. The company holds five bank accounts (1010, 1015, 1030, 1035 and 1040), and one run is started for each, so the clock is five schedules at the same time, each carrying its account in the form. A schedule carries fixed values and cannot carry the date it runs on, so each leaves the date empty, and the ledger reads an empty date as the latest statement held before the company date), or by hand | Bank account; Statement date (leave empty for the latest) (may be empty) | `Review bank reconciliation exceptions for account {{account_id}} on {{statement_date}}.` |
| Intercompany Reconciliation (automation) | a clock (The third working day of each month at 07:30, for the month before. On the company date, 30 Nov 2026, the clock starts nothing; the run for November 2026 is on 3 Dec 2026. A schedule carries fixed values and cannot carry the month before, so it leaves the form's field empty, and the ledger reads an empty month as the last month ended. A cron line cannot name the third working day, so the schedule fires each weekday of the first five days at 07:30 and a run on any other day than the third working day is not wanted (see the checks)), or by hand | Month (leave empty for the last month ended) (may be empty) | `Reconcile intercompany balances for {{month}}.` |
| Journal Entry Review (automation) | the arrival `manual-journal`, or by hand | Journal | `Review journal entry {{journal_id}}.` |
| Month-End Close Checklist (automation) | a clock (Each working day of the close window at 08:00, for the month whose close window holds the day. A close window runs from the third last working day of a month to the fifth working day of the next. A schedule carries fixed values and cannot carry the month, so it leaves the form's field empty, and the ledger reads an empty month as the month whose close window holds the company's date. On the company date, 30 Nov 2026, that is November 2026, whose window runs from 26 Nov 2026 to 7 Dec 2026), or by hand | Month (leave empty for the month in its close window) (may be empty) | `Check the close checklist for {{month}}.` |
| Budget Variance Commentary (automation) | a clock (On the sixth working day of each month at 07:00, for the month before, one run for each cost centre. A schedule carries fixed values and cannot carry the month it runs for, so each schedule carries its cost centre and leaves the month empty. The company holds a budget line for each cost centre CC-101 to CC-130, so the clock is thirty schedules at the same time, each carrying its cost centre. The design starts a run only for a cost centre whose month has a line the threshold names; a fixed schedule cannot know that, so a run for a cost centre with every line within the threshold saves a draft with the proposal fully explained. October's runs were on 9 Nov 2026; the next clock day is 8 Dec 2026, for November, and with the date pinned at 30 Nov 2026 it does not come, so the cases run by hand), or by hand | Cost centre; Month (leave empty for the month the system reads) (may be empty) | `Write the variance commentary for cost centre {{cost_centre_id}} for {{month}}.` |
| Collections Prioritisation (automation) | a clock (Each Monday at 08:00, for that day and all three entities. A schedule carries fixed values and cannot carry the date it runs on, so it carries "all three entities" in the entity field and the word today in the day field, and the receivables system reads today as the company date. On the company date, 30 Nov 2026, a Monday, the clock starts one run, for 30 Nov 2026), or by hand | Entity; Day (today | `Prepare the collections list for {{entity}} for {{list_date}}.` Then the credit controller's approval, then the send step. |
| Credit Limit Review (automation) | the arrival `credit-limit-request`, or by hand | Customer | `Review credit limit request for {{customer_id}}.` |
| Accrual Review | a clock (The second working day of each month at 07:00, for the month before. A schedule carries fixed values and cannot carry the month before, so it leaves the form's field empty, and the ledger reads an empty month as the last month ended), or by hand | Month (leave empty for the last month ended) (may be empty) | `Review the accruals for {{month}}.` |
| Fixed Asset Addition Check | by hand | Capital invoice | `Check capital invoice {{invoice_id}}.` |
| Duplicate Payment Check | by hand | Invoice in the payment record | `Check invoice {{item_id}} for duplicate payments.` |
| Cash Forecast Preparation | a clock (At the start of each week at 08:00, for the week that starts that day. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's field empty, and the ledger reads an empty date as the first day of the week that holds the company's date), or by hand | Week starting (leave empty for this week) (may be empty) | `Prepare the cash forecast for the week starting {{week_starting}}.` |
| Tax Invoice Check | by hand | Tax invoice | `Check the tax on invoice {{invoice_id}}.` |
| Customer Refund Review | by hand | Refund request | `Review refund request {{request_id}}.` |

Finance Policy Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Collections Prioritisation holds the pack's one approval.** After the work step comes the credit controller's approval, then the step that calls `send_dunning_letter` with that person's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the company holds after each is recorded.
- **A run that drafts no letter ends at the work step**: a collections list with no letter due.
- **A form field that may be empty.** Payment Run Review's date and Collections Prioritisation's date may be left empty: the agent then reads the run or the list of the company date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Starts by a call.** No workflow of this pack starts by a call.
- **One real start by a clock and one by an event.** Payment Run Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send `POST <company>/admin/simulate/vendor-invoice`. On a cluster the company sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

