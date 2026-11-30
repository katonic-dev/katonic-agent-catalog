# Building the finance pack on a cluster

This page is for whoever builds the finance pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact, and the method is the telecom pack's: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5 and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 first, with their rules that keep the result honest. This page gives what is particular to this pack. Build group by group, in the order of the agent table.

This page is written by `demo-company/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Agent folders written | 4 | 12 |
| Desks built and tested against a stand-in agent | 1 | 3 |
| The company running on a cluster | 0 | 1 |
| Tool connections | 0 | 1 |
| Agents built and passing every test five runs in a row | 0 | 4 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 4 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company/requirements-dev.txt`. Run the company's tests once, from `demo-company`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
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
- `GET <company>/<system>/openapi.json` answers for `registry`, `payables`, `ledger`, `receivables`, `people`, `payroll`.
- `GET <company>/payables/invoices/INV-7301` with the key gives the vendor invoice, and without the key gives 401.

## Step 2: 1 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system the agents use (`payables`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell demo company: payables` | 24 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

4 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_expense_claim_review` | Expense Claim Review |
| `save_invoice_match` | Invoice Three-Way Match |
| `save_payment_run_review` | Payment Run Review |
| `save_bank_change_check` | Vendor Bank Change Check |

Tools that change a record: `send_dunning_letter`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_dunning_letter` is a step of one workflow, after that workflow's approval by the credit controller.

## Step 4: build and test the chat agents

For each agent, as [BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5c sets out: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Expense Claim Review](agents/expense-claim-review/) | reasoning | payables | `get_expense_claim_review`, `save_expense_claim_review` | 12 |
| [Invoice Three-Way Match](agents/invoice-three-way-match/) | reasoning | payables | `get_invoice_match`, `save_invoice_match` | 12 |
| [Payment Run Review](agents/payment-run-review/) | reasoning | payables | `get_payment_run_review`, `save_payment_run_review` | 11 |
| [Vendor Bank Change Check](agents/vendor-bank-change-check/) | reasoning | payables | `get_bank_change_check`, `save_bank_change_check` | 11 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The company is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the company with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the company holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Collections Prioritisation, the letters recorded as sent are as they were.

### The agent that is also tried with documents

After Finance Policy Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/policy](library/policy/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

## Step 5: the 4 workflows

Only after the chat agent passes. Each folder's `workflow.yaml` gives the form, the one work step with its message, the result and, under `checks_on_a_cluster`, what to check. [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5d gives the method and what was met on earlier clusters.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Expense Claim Review (automation) | the arrival `expense-claim`, or by hand | Expense claim | `Review expense claim {{claim_id}}.` |
| Invoice Three-Way Match (automation) | the arrival `vendor-invoice`, or by hand | Vendor invoice | `Match vendor invoice {{invoice_id}}.` |
| Payment Run Review (automation) | a clock (Each Tuesday and Thursday at 10:00, for the run proposed for that day. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's field empty, and each run asks for the run of the company's day. The payables system reads a date left empty, or written as today, as the company's date and names the date it read), or by hand | Run date (leave empty for today) (may be empty) | `Review the payment run for {{run_date}}.` |
| Vendor Bank Change Check (automation) | the arrival `bank-change-request`, or by hand | Bank change request | `Check bank change request {{request_id}}.` |

Finance Policy Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Collections Prioritisation holds the pack's one approval.** After the work step comes the credit controller's approval, then the step that calls `send_dunning_letter` with that person's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the company holds after each is recorded.
- **A run that drafts no letter ends at the work step**: a collections list with no letter due.
- **A form field that may be empty.** Payment Run Review's date and Collections Prioritisation's date may be left empty: the agent then reads the run or the list of the company date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Starts by a call.** No workflow of this pack starts by a call.
- **One real start by a clock and one by an event.** Payment Run Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send `POST <company>/admin/simulate/vendor-invoice`. On a cluster the company sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: record the result

The `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `finance/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen; each was looked at through screenshots by its builder.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
