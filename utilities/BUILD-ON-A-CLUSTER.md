# Building the utilities pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

This page is written by `demo-utility/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the utility's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-utility/requirements-dev.txt`. Run the utility's tests once, from `demo-utility`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-utility/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the utility.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the utility on the cluster

Deploy the utility as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-utility/main.py` |
| `UTILITY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `UTILITY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `UTILITY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the utility's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <utility>/health` gives `"utility_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <utility>/<system>/openapi.json` answers for `network`, `outage`, `assets`, `meter`, `customer`.
- `GET <utility>/outage/outages/OUT-7001` with the key gives the outage, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<utility>/<system>/openapi.json` once for each system the agents use (`network`, `outage`, `assets`, `meter`, `customer`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Quillmoor demo utility: network` | 16 |
| `Quillmoor demo utility: outage` | 30 |
| `Quillmoor demo utility: assets` | 28 |
| `Quillmoor demo utility: meter` | 14 |
| `Quillmoor demo utility: customer` | 25 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

17 of the tools the agents hold save a draft or are a look-up sent as a POST. No agent holds `save_bill_correction`, which saves a draft too: no row is needed for it. Each of the 17 needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_permit_check` | Contractor Permit to Work Check |
| `save_outage_notices` | Customer Outage Notification |
| `save_outage_triage` | Outage Triage |
| `save_post_outage_review` | Post-outage Review |
| `save_switching_review` | Switching Plan and Permit Review |
| `save_work_order_summary` | Work Order Enrichment |
| `save_disconnection_review` | Disconnection Review |
| `save_bill_explanation` | High Bill Explanation |
| `save_read_exception_review` | Meter Read Exception Review |
| `save_arrangement_assessment` | Payment Arrangement Assessment |
| `save_rollout_exception_review` | Smart Meter Rollout Exception Review |
| `save_condition_review` | Asset Condition Review |
| `save_project_status_report` | Capital Project Status Report |
| `save_loss_review` | Leak and Loss Review |
| `save_connection_check` | New Connection Application Check |
| `save_reliability_return` | Reliability Return Preparation |
| `save_cutting_list` | Vegetation Work Prioritisation |

Tools that change a record: `approve_bill_correction`, `decide_arrangement_request`, `decide_connection_application`, `decide_disconnection_proposal`, `decide_switching_plan`, `issue_contractor_permit`, `record_account_payment`, `record_notice_call`, `record_restoration_step`, `schedule_planned_outage`, `schedule_work_order`, `send_outage_notices`, `set_outage_estimate`, `settle_read_exception`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_outage_notices` is a step of one workflow, after that workflow's approval by the duty manager. The others are made by a named member of staff and are in no workflow.

## Step 4: build and test the chat agent

Build it as a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Tariff and Service Q&A](agents/tariff-and-service-qa/) | balanced | customer | `search_tariff_sections`, `get_tariff_section` | 11 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The utility is shared, and what a run leaves behind

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version: runs that only save need no reset. Do not send `POST /admin/reset` while anyone is testing.

- A send of notices that the duty manager approved, or any change made by a member of staff, changes what later runs read. After the notices of OUT-7001 are sent, its area row reads no notice needed, and the test of OUT-7001 fails. Do the approved run of Customer Outage Notification after all its test runs, or send `POST /admin/reset/outage` after it when nobody is testing: it puts the outage system back to the start, its saved drafts included.
- After a run that should save, read the drafts from the utility with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the utility holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Customer Outage Notification, the notices recorded as sent on the outage are as they were.

### The agent that is also tried with documents

After Tariff and Service Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/tariffs](library/tariffs/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 17 workflows

Each workflow hands its case to the tested chat agent of the same name, so staff can start it from Work Room, Automations, and a clock or an event can start it. The table gives how each workflow starts, what its form asks and the message its work step builds.

| Workflow | Starts by | Form field | Message the Request step receives |
|---|---|---|---|
| Contractor Permit to Work Check | a call, or by hand | Permit request | `Check contractor permit request {{request_id}}.` |
| Customer Outage Notification | the arrival `outage`, or by hand | Outage | `Prepare the customer notices for outage {{outage_id}}.` Then the duty manager's approval, then the send step. |
| Outage Triage | the arrival `outage`, or by hand | Outage | `Triage outage {{outage_id}}.` |
| Post-outage Review | a call, or by hand | Outage | `Prepare the post-outage review of outage {{outage_id}}.` |
| Switching Plan and Permit Review | the arrival `switching-plan`, or by hand | Switching plan | `Review switching plan {{plan_id}}.` |
| Work Order Enrichment | the arrival `work-order`, or by hand | Work order | `Prepare the summary of work order {{work_order_id}}.` |
| Disconnection Review | a call, or by hand | Disconnection proposal | `Review disconnection proposal {{proposal_id}}.` |
| High Bill Explanation | the arrival `high-bill-enquiry`, or by hand | Bill | `Explain bill {{bill_id}}.` |
| Meter Read Exception Review | a clock (Every morning at 06:00, after the validation run of 05:30 has made the morning's batch. The schedule leaves the form's field empty, so each run reviews the batch that waits for review), or by hand | Read exception batch (leave empty for the batch awaiting review) (may be empty) | `Review the read exceptions of batch {{batch_id}}.` |
| Payment Arrangement Assessment | the arrival `arrangement-request`, or by hand | Payment arrangement request | `Assess payment arrangement request {{request_id}}.` |
| Smart Meter Rollout Exception Review | a call, or by hand | Rollout batch | `Review the smart meter rollout exceptions of batch {{batch_id}}.` |
| Asset Condition Review | the arrival `inspection-round-closed`, or by hand | Inspection round | `Review the condition of inspection round {{round_id}}.` |
| Capital Project Status Report | a call, or by hand | Capital project | `Prepare the status report of capital project {{project_id}}.` |
| Leak and Loss Review | a call, or by hand | Month of the balance | `Review the leakage and losses for {{period}}.` |
| New Connection Application Check | the arrival `connection-application`, or by hand | Connection application | `Check new connection application {{application_id}}.` |
| Reliability Return Preparation | a clock (At 06:00 on the first day of February, May, August and November, the first day after a quarter of the return ends. The schedule leaves the form's field empty, so each run lists the returns and prepares the latest quarter's return that awaits preparation), or by hand | Reliability return (leave empty for the latest quarter's return) (may be empty) | `Prepare reliability return {{return_id}}.` |
| Vegetation Work Prioritisation | a call, or by hand | Vegetation patrol | `Prioritise the vegetation work of patrol {{patrol_id}}.` |

Tariff and Service Q&A is a chat agent and has no workflow.

Things to know:

- **If a kind of step the folder needs cannot be made to work** (a Code step, a Tool step with named arguments, an Approve step), do not fall back to a chat agent behind one step. Record exactly what happened and stop for the person's decision.
- **A record the system does not hold ends the run at its read step**, with the system's own words, and nothing is saved. There is no Branch step, so every stop is a failed run.
- **Customer Outage Notification holds the pack's one approval.** After the save and the reply come a Code step that takes the draft's version from the save's answer, the duty manager's Approve step, then the step that calls `send_outage_notices` with that version and the approver's name. What the Approve step hands the next step, and whether its settings are read from the canvas, are settled on the first run: see the folder's `workflow/README.md`. The tester never approves or declines: the person approves one run and declines one, and what the utility holds after each is recorded.
- **A run that drafts no notice reaches no approval**: a single premises (OUT-7003), a restored outage, or an outage the system does not hold.
- **A form field that may be empty.** Meter Read Exception Review's batch may be left empty: the agent then takes the newest batch awaiting review. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Post-outage Review starts by a call.** The utility has no arrival for a restored outage, so show the start by a call by hand.
- **One real start by a clock and one by an event.** Meter Read Exception Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <utility>/admin/subscriptions`) at the workflow's webhook and send `POST <utility>/admin/simulate/outage`. On a cluster the utility sends events only to a public `https` address, unless the host is listed in `UTILITY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the utility, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

