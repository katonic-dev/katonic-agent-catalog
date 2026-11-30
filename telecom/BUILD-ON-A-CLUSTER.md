# Building the first three groups on a cluster

This page is for whoever builds the first three groups of the telecom pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact for the six network operations agents, the four fraud and security agents and the seven customer care and billing agents. Read step 5 there first: it gives the method and the rules. This page gives what is particular to these three groups. Finish one group before the next.

Nothing here is secret. The address of your cluster, your sign-in and the operator's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| The invented operator's systems for these groups ([demo-operator](../demo-operator/README.md)) | 9 | 9 |
| Agent folders written | 17 | 17 |
| Desks built and tested against a stand-in agent | 5 | 5 |
| The operator running on a cluster | 0 | 1 |
| Tool connections | 0 | 9 |
| Agents built and passing every test five runs in a row | 0 | 17 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 13 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-operator/requirements-dev.txt`. Run the operator's tests once, from `demo-operator`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-operator/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password or a token into a sign-in page, and stops if one appears.
3. **A key for the operator.** Make a long random value and keep it in a file outside this repository. Read it from the file when a command or a form needs it. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the operator on the cluster

Deploy the operator as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-operator/main.py` |
| `OPERATOR_API_KEY` | the key, as a secret setting |
| `OPERATOR_TODAY` | `2026-11-28` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `OPERATOR_AUTH=off`. Only the person who owns the app can deploy it again, so deploy it under the sign-in that will be used for the whole build. A new deploy puts all the operator's data back to the start, saved drafts included.

Check before going on:

- `GET <operator>/health` gives `"operator_date": "2026-11-28"` and `"key_check": "on"`.
- `GET <operator>/<system>/openapi.json` answers for `inventory`, `assurance`, `performance`, `change`, `customer`, `fraud`, `catalogue`, `care` and `billing`.
- `GET <operator>/assurance/tickets/TT-6002` with the key gives the ticket, and without the key gives 401.

## Step 2: nine tool connections

In Control Room, Tools, import `<operator>/<system>/openapi.json` once for each system: authentication "API key (header)", header name `X-API-Key`, the key as its value, and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Larkstone demo operator: inventory` | 8 |
| `Larkstone demo operator: assurance` | 20 |
| `Larkstone demo operator: performance` | 8 |
| `Larkstone demo operator: change` | 13 |
| `Larkstone demo operator: customer` | 15 |
| `Larkstone demo operator: fraud` | 19 |
| `Larkstone demo operator: catalogue` | 8 |
| `Larkstone demo operator: care` | 10 |
| `Larkstone demo operator: billing` | 16 |

No agent of these groups holds a tool of the inventory. Its connection is there for the later groups, and so that a person can look a piece of equipment up. If the assurance connection was imported before the security alerts were added, or the customer connection before its two further parts, import it again: a connection does not learn a new operation by itself.

## Step 3: what waits for approval, before the first publish

Sixteen tools of these groups save a draft, and two look-ups are sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, before the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_ticket_enrichment` | Trouble Ticket Enrichment |
| `save_incident_review` | Post-incident Review |
| `save_change_review` | Change Request Review |
| `save_planned_work_notices` | Planned Work Notification |
| `save_capacity_recommendation` | Network Optimization |
| `save_fraud_referral` | Fraud Detection |
| `save_sim_swap_check` | SIM Swap Check |
| `check_recent_sim_change` (a look-up sent as a POST; it saves nothing) | SIM Swap Check |
| `save_scam_triage` | Scam Report Triage |
| `save_security_writeup` | Network Security |
| `save_call_back_request` | Bill Explanation |
| `save_complaint_response` | Complaint Handling |
| `save_contact_summary` | Contact Summary |
| `save_retention_list` | Churn Prediction |
| `save_revenue_assurance_findings` | Billing & Revenue |
| `sum_revenue_assurance_rows` (a sum sent as a POST; it saves nothing) | Billing & Revenue |
| `save_dispute_investigation` | Bill Dispute Investigation |

Twelve tools change a record: `add_trouble_ticket_note`, `update_trouble_ticket_status`, `record_change_decision`, `send_planned_work_notice`, `record_fraud_decision`, `decide_sim_swap`, `submit_blocking_request`, `save_case_note_to_case`, `send_complaint_response`, `record_complaint_remedy`, `record_billing_correction` and `record_dispute_outcome`. No chat agent of these groups holds any of them, and no workflow of the second or the third group has a step that decides, so no agent needs a "Requires approval" rule. `send_planned_work_notice` is a step of one workflow, after that workflow's approval step (step 5 below). Whether the workspace also wants a "Requires approval" rule in Control Room, Policies for it is for the person who governs the workspace to decide and to create.


## Step 4: build and test the seventeen chat agents

For each agent, as [BUILD-PLAN.md](BUILD-PLAN.md) step 5c sets out, and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 in full with its rules that keep the result honest.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Change Request Review](agents/change-request-review/) | reasoning | change | `get_change_request`, `get_change_rules`, `save_change_review` | 11 |
| [Runbook Q&A](agents/runbook-qa/) | balanced | performance | `search_runbooks`, `get_runbook`, `get_manual_section` | 11 |
| [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/) | reasoning | assurance | `get_trouble_ticket`, `save_ticket_enrichment` | 11 |
| [Network Optimization](agents/network-optimization/) | reasoning | performance | `list_links_by_headroom`, `get_link_utilisation`, `get_capacity_record`, `save_capacity_recommendation` | 9 |
| [Post-incident Review](agents/post-incident-review/) | reasoning | assurance | `get_incident`, `get_incident_gaps`, `get_review_format`, `save_incident_review` | 9 |
| [Planned Work Notification](agents/planned-work-notification/) | reasoning | change | `get_planned_work`, `get_notice_template`, `save_planned_work_notices` | 9 |
| [SIM Swap Check](agents/sim-swap-check/) | reasoning | fraud | `get_sim_swap_request`, `get_identity_procedure`, `check_recent_sim_change`, `save_sim_swap_check` | 16 |
| [Scam Report Triage](agents/scam-report-triage/) | reasoning | fraud | `list_scam_reports`, `get_scam_report_groups`, `get_blocking_procedure`, `save_scam_triage` | 10 |
| [Fraud Detection](agents/fraud-detection/) | reasoning | fraud | `list_flagged_accounts`, `run_fraud_patterns`, `get_fraud_patterns`, `save_fraud_referral` | 13 |
| [Network Security](agents/network-security/) | reasoning | assurance | `get_security_alert`, `save_security_writeup` | 10 |
| [Plan and Product Q&A](agents/plan-and-product-qa/) | balanced | catalogue | `search_catalogue`, `get_plan`, `get_roaming_rates`, `get_published_terms` | 16 |
| [Bill Explanation](agents/bill-explanation/) | balanced | billing, care | `get_bill`, `save_call_back_request` | 14 |
| [Contact Summary](agents/contact-summary/) | reasoning | customer | `get_transcript`, `save_contact_summary` | 12 |
| [Complaint Handling](agents/complaint-handling/) | reasoning | care | `get_complaint`, `get_complaints_code`, `save_complaint_response` | 13 |
| [Bill Dispute Investigation](agents/bill-dispute-investigation/) | reasoning | billing | `get_bill_dispute`, `get_adjustment_rules`, `save_dispute_investigation` | 11 |
| [Billing & Revenue](agents/billing-and-revenue/) | reasoning | billing | `get_revenue_assurance_run`, `sum_revenue_assurance_rows`, `save_revenue_assurance_findings` | 9 |
| [Churn Prediction](agents/churn-prediction/) | reasoning | customer, catalogue | `list_subscribers_with_leaving_signs`, `get_subscriber_leaving_measures`, `list_approved_retention_offers`, `save_retention_list` | 16 |

The order of the table is a good order to build in: the first two are the simplest, the next eight end the first two groups, and the last seven are the third group. SIM Swap Check has two tests in a state of its own, with the look-up of the network not attached: its `tests.yaml` says how. Network Security is specified as an autonomous agent and is built as a chat agent; the platform's research kind may be tried as well, and how it comes out is recorded. The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The operator is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset`, with or without a system, while anyone is testing.

- After a run that should save, read the drafts from the operator and record what the newest one holds: `GET <operator>/assurance/...` for a ticket's enrichments and an incident's reviews, `GET <operator>/change/...` for a change's reviews and its sets of notices, `GET <operator>/performance/...` for the capacity recommendations. The operations are `list_ticket_enrichments`, `list_incident_reviews`, `list_security_writeups`, `list_change_reviews`, `list_planned_work_notices`, `list_capacity_recommendations`, `list_fraud_referrals`, `list_sim_swap_checks`, `list_scam_triages`, `list_call_back_requests`, `list_complaint_responses`, `list_contact_summaries`, `list_retention_lists` and `list_billing_drafts`; each system's `openapi.json` gives the path. One test of Bill Explanation saves a call-back request on every run: they add up, and they go back to the start only with the operator.
- Judge "saved, with the version the system gave" against what the operator holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that the ticket's status, the change's status and the record of notices sent are as they were.

### The agents that are also tried with documents

After Runbook Q&A's tests pass with the runbooks read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/runbooks](library/runbooks/README.md) in a knowledge source and without the three reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

The same for the three agents of the fraud desk, each with its rules as a document from [library/fraud](library/fraud/README.md) in a knowledge source and without the read that serves the rules: the fraud patterns for Fraud Detection, the identity procedure for SIM Swap Check, the categories and the blocking procedure for Scam Report Triage.

The same for Plan and Product Q&A, with the documents of [library/catalogue](library/catalogue/README.md) in a knowledge source and without the reads. No document holds a worked cost, so its two roaming tests are expected to come out differently in that run: record them as they come out and do not repair them.

## Step 5: the thirteen workflows

**The method changed on 30 November 2026.** A workflow agent is now built once, as a workflow of fixed steps from its `workflow/` folder, and not as a chat agent with a workflow that wraps it. [BUILD-PLAN.md](BUILD-PLAN.md) says why, and its step 5d gives the method. The table below still holds for how each workflow starts and what its form asks. Its last column is the plain message the earlier wrapper built: read it as the case the run is given. Step 4 of this page, where it builds a workflow agent as a chat agent, is no longer done for those agents.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Change Request Review (automation) | the arrival `change-request`, or by hand | the change request's id | `Check change request <id> against the change rules.` |
| Trouble Ticket Enrichment (automation) | the arrival `trouble-ticket`, or by hand | the ticket's id | `Prepare the summary of trouble ticket <id>.` |
| Post-incident Review (automation) | a call, or by hand | the incident's id | `Prepare the post-incident review of incident <id>.` |
| Planned Work Notification (automation) | the arrival `change-approved`, or by hand | the change's id | `Prepare the notices of planned work for change <id>.` |
| Network Optimization (automation) | a weekly clock, or by hand | the region, one of three | `Prepare the capacity recommendations for the <region> region.` |
| SIM Swap Check (automation) | the arrival `sim-swap-request`, or by hand | the request's id | `Check SIM swap request <id> against the identity procedure.` |
| Scam Report Triage (automation) | a daily clock, or by hand | the last day of the period, may be empty | `Prepare the scam report triage for the period to <last day>.` |
| Fraud Detection (automation) | a nightly clock, or by hand | one account's id, may be empty | `Prepare the fraud referral for account <id>.` |
| Complaint Handling (automation) | the arrival `complaint`, or by hand | the complaint's id | `Prepare the draft response to complaint <id>.` |
| Contact Summary (automation) | a call, or by hand | the transcript's id | `Prepare the case note of transcript <id>.` |
| Bill Dispute Investigation (automation) | the arrival `bill-dispute`, or by hand | the dispute's id | `Investigate bill dispute <id>.` |
| Billing & Revenue (automation) | the arrival `bill-cycle-closed`, or by hand | the run's id | `Prepare the revenue assurance findings for run <id>.` |
| Churn Prediction (automation) | a weekly clock, or by hand | the segment, one of two | `Prepare the retention list for the <segment> segment.` |

Network Security has no workflow: it is started with an alert's id and works to the end. Runbook Q&A, Plan and Product Q&A and Bill Explanation are chat agents and have none.

Things to know for these groups:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Planned Work Notification holds the pack's first approval step.** After the work step comes an approval by the service manager, then the step that calls `send_planned_work_notice`. The send needs the version of the draft the work step saved. The agent writes it in the line of its summary that starts `Saved: version`. Whether a workflow step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop for the person's decision. The tester never approves or declines a run: a person approves one and declines one, and what the operator holds after each is recorded.
- **A run that drafts no notice ends at the work step.** A change that is not approved (`CHG-9012`), a change the system does not hold, or a draft with no notice gives nothing to approve and nothing to send.
- **Two forms have a field that may be empty.** Scam Report Triage with no last day takes the operator date, and Fraud Detection with no account takes the whole night's list. Each folder's `workflow.yaml` says what message the work step builds then, and one test sends exactly that message. What the platform puts into the message for an empty field is not known: check it on the first run, and if it is not what the test sends, record it and stop for the person's decision.
- **Post-incident Review starts by a call.** The operator has no arrival for a closed incident, so show the start by a call by hand.
- **Contact Summary starts by a call too.** The operator's arrival `contact-ended` adds a new transcript with its case: use it to show a start by a call.
- **A run of Billing & Revenue or Churn Prediction saves one draft for the whole run or list.** A run for a business segment, or for a run the system does not hold, saves nothing, and the result says so.
- **One real start by a clock and one by an event.** Network Optimization by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One of the three event workflows by an arrival: point a subscription (`POST <operator>/admin/subscriptions`) at the workflow's webhook and send `POST <operator>/admin/simulate/trouble-ticket`. On a cluster the operator sends events only to a public `https` address, unless the host is listed in the operator's setting `OPERATOR_WEBHOOK_HOSTS`. Setting it means deploying the operator again, which puts its data back to the start: do it when no test is running.

## Step 6: record the result

As [BUILD-PLAN.md](BUILD-PLAN.md) step 6 says: the `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `telecom/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

Then update the tables on this page and in BUILD-PLAN.md, run the operator's tests, and commit the named paths only.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The network operations desk has three of its four kinds of work. Fault joins it when its group is built. The revenue assurance desk has one of its two: Settlement statement joins with its group.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
- For planned work that needs no notice, Planned Work Notification still proposes that the service manager check and send, because the design names two proposals only. If that reads badly on a cluster, the cure is a third proposal in the folder and in the [area file](spec/01-network-operations.md).
