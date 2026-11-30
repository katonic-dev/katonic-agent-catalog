# Building the logistics pack on a cluster

This page is for whoever builds the logistics pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact, and the method is the telecom pack's: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5 and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 first, with their rules that keep the result honest. This page gives what is particular to this pack. Build group by group, in the order of the agent table.

This page is written by `demo-port/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the operator's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Agent folders written | 12 | 12 |
| Desks built and tested against a stand-in agent | 3 | 3 |
| The operator running on a cluster | 0 | 1 |
| Tool connections | 0 | 3 |
| Agents built and passing every test five runs in a row | 0 | 12 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 11 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-port/requirements-dev.txt`. Run the operator's tests once, from `demo-port`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-port/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the operator.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the operator on the cluster

Deploy the operator as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-port/main.py` |
| `PORT_API_KEY` | the key, as a secret setting (the person pastes it) |
| `PORT_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `PORT_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the operator's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <operator>/health` gives `"port_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <operator>/<system>/openapi.json` answers for `registry`, `terminal`, `customs`, `freight`.
- `GET <operator>/terminal/vessel-calls/VC-5101` with the key gives the vessel call, and without the key gives 401.

## Step 2: 3 tool connections

In Control Room, Tools, import `<operator>/<system>/openapi.json` once for each system the agents use (`terminal`, `customs`, `freight`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Ilvane demo port: terminal` | 27 |
| `Ilvane demo port: customs` | 21 |
| `Ilvane demo port: freight` | 27 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

11 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_berth_and_yard_plan_review` | Berth and Yard Plan Review |
| `save_dangerous_goods_check` | Dangerous Goods Declaration Check |
| `save_dispute_review` | Demurrage and Detention Review |
| `save_vessel_call_readiness` | Vessel Call Readiness |
| `save_stock_reconciliation` | Free Zone Stock Reconciliation |
| `save_declaration_check` | Import Declaration Check |
| `save_document_review` | Shipment Document Discrepancy Review |
| `save_carrier_invoice_audit` | Carrier Invoice Audit |
| `save_driver_and_vehicle_check` | Driver Hours and Vehicle Check |
| `save_delivery_dispute_review` | Proof of Delivery Dispute Review |
| `save_exception_triage` | Shipment Exception Triage |

Tools that change a record: `send_dispute_reply`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_dispute_reply` is a step of one workflow, after that workflow's approval by the commercial manager.

## Step 4: build and test the chat agents

For each agent, as [BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5c sets out: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Berth and Yard Plan Review](agents/berth-and-yard-plan-review/) | reasoning | terminal | `get_berth_and_yard_plan`, `save_berth_and_yard_plan_review` | 11 |
| [Dangerous Goods Declaration Check](agents/dangerous-goods-declaration-check/) | reasoning | terminal | `get_dangerous_goods_check`, `save_dangerous_goods_check` | 10 |
| [Demurrage and Detention Review](agents/demurrage-and-detention-review/) | reasoning | terminal | `get_dispute_review`, `save_dispute_review` | 10 |
| [Vessel Call Readiness](agents/vessel-call-readiness/) | reasoning | terminal | `get_vessel_call_readiness`, `save_vessel_call_readiness` | 10 |
| [Customer Shipment Q&A](agents/customer-shipment-qa/) | balanced | customs | `search_customer_guide`, `get_guide_section` | 11 |
| [Free Zone Stock Reconciliation](agents/free-zone-stock-reconciliation/) | reasoning | customs | `get_stock_reconciliation`, `get_stock_movement`, `save_stock_reconciliation` | 10 |
| [Import Declaration Check](agents/import-declaration-check/) | reasoning | customs | `get_declaration_check`, `save_declaration_check` | 10 |
| [Shipment Document Discrepancy Review](agents/shipment-document-discrepancy-review/) | reasoning | customs | `get_document_set_review`, `save_document_review` | 9 |
| [Carrier Invoice Audit](agents/carrier-invoice-audit/) | reasoning | freight | `get_carrier_invoice_audit`, `save_carrier_invoice_audit` | 11 |
| [Driver Hours and Vehicle Check](agents/driver-hours-and-vehicle-check/) | reasoning | freight | `get_driver_and_vehicle_check`, `save_driver_and_vehicle_check` | 13 |
| [Proof of Delivery Dispute Review](agents/proof-of-delivery-dispute-review/) | reasoning | freight | `get_delivery_dispute_review`, `save_delivery_dispute_review` | 10 |
| [Shipment Exception Triage](agents/shipment-exception-triage/) | reasoning | freight | `get_shipment_exception_triage`, `save_exception_triage` | 12 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The operator is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the operator with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the operator holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Demurrage and Detention Review, the replies recorded as sent on the dispute are as they were.

### The agent that is also tried with documents

After Customer Shipment Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/guide](library/guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

## Step 5: the 11 workflows

**The method changed on 30 November 2026.** A workflow agent is now built once, as a workflow of fixed steps from its `workflow/` folder, and not as a chat agent with a workflow that wraps it. [BUILD-PLAN.md](BUILD-PLAN.md) says what that means for this pack, and [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5d gives the method and what was met on earlier clusters. The table below still holds for how each workflow starts and what its form asks; read the message of its work step as the case the run is given. Step 4 of this page is now for the pack's one chat agent only.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Berth and Yard Plan Review (automation) | a clock (Each day at 06:00, for that day's plan, half an hour after the terminal builds the plan at 05:30. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's field empty, and each run asks for the plan of the operator's day. The terminal system reads a date left empty, or written as today, as the operator's date and names the plan it read), or by hand | Plan date (leave empty for today) (may be empty) | `Review the berth and yard plan for {{plan_date}}.` |
| Dangerous Goods Declaration Check (automation) | the arrival `dg-declaration`, or by hand | Dangerous goods declaration | `Check dangerous goods declaration {{declaration_id}}.` |
| Demurrage and Detention Review (automation) | the arrival `dd-dispute`, or by hand | Demurrage and detention case | `Review demurrage and detention case {{case_id}}.` Then the commercial manager's approval, then the send step. |
| Vessel Call Readiness (automation) | the arrival `pre-arrival-notice`, or by hand | Vessel call | `Check readiness for vessel call {{call_id}}.` |
| Free Zone Stock Reconciliation (automation) | a clock (On the first working day of each month at 07:00, for the month before, written as its name and year in the form's field: on 1 Dec 2026, November 2026. The count of a month falls before its end, so the month before is counted by then. A schedule carries fixed values, and the customs system's month read takes only a named month: whether the platform's schedule can put the month before in the field is to be checked on a cluster, among the checks below), or by hand | Month | `Reconcile free zone stock for {{month}}.` |
| Import Declaration Check (automation) | the arrival `declaration-drafted`, or by hand | Import declaration | `Check import declaration {{declaration_id}}.` |
| Shipment Document Discrepancy Review (automation) | a call, or by hand | Document set | `Review document set {{set_id}}.` |
| Carrier Invoice Audit (automation) | a call, or by hand | Carrier invoice | `Audit carrier invoice {{invoice_id}}.` |
| Driver Hours and Vehicle Check (automation) | a clock (Each day at 05:00, for that day's plan, as the records stand at 05:00. A schedule carries fixed values and cannot carry the date it runs on, so it leaves the form's field empty, and each run asks for the check of the operator's day. The freight system reads a date left empty, or written as today, as the operator's date and names the day it read), or by hand | Day or duty record (leave empty for today) (may be empty) | `Check driver hours and vehicles for {{check_day}}.` |
| Proof of Delivery Dispute Review (automation) | the arrival `pod-dispute`, or by hand | Proof of delivery dispute | `Review proof of delivery dispute {{dispute_id}}.` |
| Shipment Exception Triage (automation) | the arrival `shipment-exception`, or by hand | Shipment | `Triage shipment exception on {{shipment_id}}.` |

Customer Shipment Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Demurrage and Detention Review holds the pack's one approval.** After the work step comes the commercial manager's approval, then the step that calls `send_dispute_reply` with the commercial manager's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the operator holds after each is recorded.
- **A run that drafts no reply ends at the work step**: a dispute the system does not hold (DND-5399).
- **A form field that may be empty.** Berth and Yard Plan Review's date may be left empty: the agent then reads the plan of the operator date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Shipment Document Discrepancy Review is called by the customs system, and Carrier Invoice Audit when a carrier invoice arrives; the operator's arrivals for them stand in for that call.
- **One real start by a clock and one by an event.** Berth and Yard Plan Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <operator>/admin/subscriptions`) at the workflow's webhook and send `POST <operator>/admin/simulate/<an event kind of the terminal>`. On a cluster the operator sends events only to a public `https` address, unless the host is listed in `PORT_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: record the result

The `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `logistics/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

## What only a person does

- Signs in to the cluster, deploys or redeploys the operator, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen; each was looked at through screenshots by its builder.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
