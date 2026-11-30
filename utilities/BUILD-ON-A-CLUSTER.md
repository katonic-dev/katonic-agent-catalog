# Building the utilities pack on a cluster

This page is for whoever builds the utilities pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact, and the method is the telecom pack's: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5 and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 first, with their rules that keep the result honest. This page gives what is particular to this pack. Build group by group, in the order of the agent table.

This page is written by `demo-utility/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the utility's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Agent folders written | 12 | 12 |
| Desks built and tested against a stand-in agent | 3 | 3 |
| The utility running on a cluster | 0 | 1 |
| Tool connections | 0 | 5 |
| Agents built and passing every test five runs in a row | 0 | 12 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 11 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-utility/requirements-dev.txt`. Run the utility's tests once, from `demo-utility`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-utility/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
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
| `Quillmoor demo utility: network` | 10 |
| `Quillmoor demo utility: outage` | 24 |
| `Quillmoor demo utility: assets` | 13 |
| `Quillmoor demo utility: meter` | 8 |
| `Quillmoor demo utility: customer` | 14 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

11 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_outage_notices` | Customer Outage Notification |
| `save_outage_triage` | Outage Triage |
| `save_post_outage_review` | Post-outage Review |
| `save_switching_review` | Switching Plan and Permit Review |
| `save_work_order_summary` | Work Order Enrichment |
| `save_bill_explanation` | High Bill Explanation |
| `save_read_exception_review` | Meter Read Exception Review |
| `save_arrangement_assessment` | Payment Arrangement Assessment |
| `save_condition_review` | Asset Condition Review |
| `save_connection_check` | New Connection Application Check |
| `save_reliability_return` | Reliability Return Preparation |

Tools that change a record: `send_outage_notices`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_outage_notices` is a step of one workflow, after that workflow's approval by the duty manager.

## Step 4: build and test the chat agents

For each agent, as [BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5c sets out: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Customer Outage Notification](agents/customer-outage-notification/) | reasoning | outage | `get_outage_notice_case`, `save_outage_notices` | 11 |
| [Outage Triage](agents/outage-triage/) | reasoning | outage | `get_outage_triage`, `save_outage_triage` | 8 |
| [Post-outage Review](agents/post-outage-review/) | reasoning | outage | `get_outage_timeline`, `save_post_outage_review` | 8 |
| [Switching Plan and Permit Review](agents/switching-plan-review/) | reasoning | outage | `get_switching_plan`, `save_switching_review` | 8 |
| [Work Order Enrichment](agents/work-order-enrichment/) | reasoning | assets | `get_work_order`, `save_work_order_summary` | 9 |
| [High Bill Explanation](agents/high-bill-explanation/) | reasoning | customer | `get_bill_comparison`, `get_tariff_section`, `save_bill_explanation` | 9 |
| [Meter Read Exception Review](agents/meter-read-exception-review/) | reasoning | meter | `get_read_exception_batch`, `list_read_exception_batches`, `save_read_exception_review` | 9 |
| [Payment Arrangement Assessment](agents/payment-arrangement-assessment/) | reasoning | customer | `get_arrangement_request`, `save_arrangement_assessment` | 9 |
| [Tariff and Service Q&A](agents/tariff-and-service-qa/) | balanced | customer | `search_tariff_sections`, `get_tariff_section` | 11 |
| [Asset Condition Review](agents/asset-condition-review/) | reasoning | assets | `get_inspection_round`, `save_condition_review` | 8 |
| [New Connection Application Check](agents/new-connection-application-check/) | reasoning | network | `get_connection_application`, `save_connection_check` | 10 |
| [Reliability Return Preparation](agents/reliability-return-preparation/) | reasoning | outage | `get_reliability_return`, `list_reliability_returns`, `save_reliability_return` | 9 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The utility is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the utility with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the utility holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Customer Outage Notification, the notices recorded as sent on the outage are as they were.

### The agent that is also tried with documents

After Tariff and Service Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/tariffs](library/tariffs/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

## Step 5: the 11 workflows

**The method changed on 30 November 2026.** A workflow agent is now built once, as a workflow of fixed steps from its `workflow/` folder, and not as a chat agent with a workflow that wraps it. [BUILD-PLAN.md](BUILD-PLAN.md) says what that means for this pack, and [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5d gives the method and what was met on earlier clusters. The table below still holds for how each workflow starts and what its form asks; read the message of its work step as the case the run is given. Step 4 of this page is now for the pack's one chat agent only.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Customer Outage Notification (automation) | the arrival `outage`, or by hand | Outage | `Prepare the customer notices for outage {{outage_id}}.` Then the duty manager's approval, then the send step. |
| Outage Triage (automation) | the arrival `outage`, or by hand | Outage | `Triage outage {{outage_id}}.` |
| Post-outage Review (automation) | a call, or by hand | Outage | `Prepare the post-outage review of outage {{outage_id}}.` |
| Switching Plan and Permit Review (automation) | the arrival `switching-plan`, or by hand | Switching plan | `Review switching plan {{plan_id}}.` |
| Work Order Enrichment (automation) | the arrival `work-order`, or by hand | Work order | `Prepare the summary of work order {{work_order_id}}.` |
| High Bill Explanation (automation) | the arrival `high-bill-enquiry`, or by hand | Bill | `Explain bill {{bill_id}}.` |
| Meter Read Exception Review (automation) | a clock (Every morning at 06:00, after the validation run of 05:30 has made the morning's batch. The schedule leaves the form's field empty, so each run reviews the batch that waits for review), or by hand | Read exception batch (leave empty for the batch awaiting review) (may be empty) | `Review the read exceptions of batch {{batch_id}}.` |
| Payment Arrangement Assessment (automation) | the arrival `arrangement-request`, or by hand | Payment arrangement request | `Assess payment arrangement request {{request_id}}.` |
| Asset Condition Review (automation) | the arrival `inspection-round-closed`, or by hand | Inspection round | `Review the condition of inspection round {{round_id}}.` |
| New Connection Application Check (automation) | the arrival `connection-application`, or by hand | Connection application | `Check new connection application {{application_id}}.` |
| Reliability Return Preparation (automation) | a clock (At 06:00 on the first day of February, May, August and November, the first day after a quarter of the return ends. The schedule leaves the form's field empty, so each run lists the returns and prepares the latest quarter's return that awaits preparation), or by hand | Reliability return (leave empty for the latest quarter's return) (may be empty) | `Prepare reliability return {{return_id}}.` |

Tariff and Service Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Customer Outage Notification holds the pack's one approval.** After the work step comes the duty manager's approval, then the step that calls `send_outage_notices` with the duty manager's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the utility holds after each is recorded.
- **A run that drafts no notice ends at the work step**: a single premises (OUT-7003), a restored outage, or an outage the system does not hold.
- **A form field that may be empty.** Meter Read Exception Review's batch may be left empty: the agent then takes the newest batch awaiting review. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Post-outage Review starts by a call.** The utility has no arrival for a restored outage, so show the start by a call by hand.
- **One real start by a clock and one by an event.** Meter Read Exception Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <utility>/admin/subscriptions`) at the workflow's webhook and send `POST <utility>/admin/simulate/outage`. On a cluster the utility sends events only to a public `https` address, unless the host is listed in `UTILITY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: record the result

The `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `utilities/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

## What only a person does

- Signs in to the cluster, deploys or redeploys the utility, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen; each was looked at through screenshots by its builder.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
