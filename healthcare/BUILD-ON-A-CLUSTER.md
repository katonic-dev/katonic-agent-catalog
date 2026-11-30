# Building the healthcare pack on a cluster

This page is for whoever builds the healthcare pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact, and the method is the telecom pack's: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5 and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 first, with their rules that keep the result honest. This page gives what is particular to this pack. Build group by group, in the order of the agent table.

This page is written by `demo-health/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the organisation's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Agent folders written | 12 | 12 |
| Desks built and tested against a stand-in agent | 3 | 3 |
| The organisation running on a cluster | 0 | 1 |
| Tool connections | 0 | 4 |
| The one chat agent built and passing every test five runs in a row | 0 | 1 |
| Workflows of fixed steps written (`workflow/`) and passing on a laptop | 11 | 11 |
| Workflows built on a cluster, started from Automations and passing every test five runs in a row | 0 | 11 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-health/requirements-dev.txt`. Run the organisation's tests once, from `demo-health`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-health/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the organisation.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the organisation on the cluster

Deploy the organisation as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-health/main.py` |
| `HEALTH_API_KEY` | the key, as a secret setting (the person pastes it) |
| `HEALTH_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `HEALTH_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the organisation's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <organisation>/health` gives `"health_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <organisation>/<system>/openapi.json` answers for `registry`, `access`, `inpatient`, `revenue`, `quality`.
- `GET <organisation>/access/referrals/REF-6101` with the key gives the referral, and without the key gives 401.

## Step 2: 4 tool connections

In Control Room, Tools, import `<organisation>/<system>/openapi.json` once for each system the agents use (`access`, `inpatient`, `revenue`, `quality`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Halverne demo health: access` | 14 |
| `Halverne demo health: inpatient` | 12 |
| `Halverne demo health: revenue` | 30 |
| `Halverne demo health: quality` | 21 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

11 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_capacity_huddle_summary` | Capacity Huddle Summary |
| `save_discharge_readiness` | Discharge Readiness Review |
| `save_referral_triage` | Referral Triage |
| `save_waiting_list_validation` | Waiting List Validation |
| `save_denial_review` | Claim Denial Review |
| `save_coding_query_review` | Coding Query Review |
| `save_patient_letter` | Patient Bill Explanation |
| `save_authorisation_check` | Prior Authorisation Check |
| `save_audit_check` | Clinical Audit Sample Check |
| `save_credentialing_check` | Credentialing and Privileges Check |
| `save_incident_review` | Incident Report Review |

Tools that change a record: `send_patient_letter`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_patient_letter` is a step of one workflow, after that workflow's approval by the billing team leader.

## Step 4: build and test the chat agents

For each agent, as [BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5c sets out: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Capacity Huddle Summary](agents/capacity-huddle-summary/) | reasoning | inpatient | `get_capacity_snapshot`, `save_capacity_huddle_summary` | 12 |
| [Discharge Readiness Review](agents/discharge-readiness-review/) | reasoning | inpatient | `get_discharge_readiness`, `save_discharge_readiness` | 12 |
| [Referral Triage](agents/referral-triage/) | reasoning | access | `get_referral_triage`, `save_referral_triage` | 12 |
| [Waiting List Validation](agents/waiting-list-validation/) | reasoning | access | `list_waiting_list_validation`, `get_waiting_list_entry`, `save_waiting_list_validation` | 11 |
| [Claim Denial Review](agents/claim-denial-review/) | reasoning | revenue | `get_denial_review_case`, `save_denial_review` | 11 |
| [Coding Query Review](agents/coding-query-review/) | reasoning | revenue | `get_coding_query_case`, `save_coding_query_review` | 12 |
| [Patient Bill Explanation](agents/patient-bill-explanation/) | reasoning | revenue | `get_bill_explanation_case`, `save_patient_letter` | 11 |
| [Prior Authorisation Check](agents/prior-authorisation-check/) | reasoning | revenue | `get_authorisation_check`, `save_authorisation_check` | 13 |
| [Clinical Audit Sample Check](agents/clinical-audit-sample-check/) | reasoning | quality | `get_audit_sample_check`, `save_audit_check` | 11 |
| [Credentialing and Privileges Check](agents/credentialing-and-privileges-check/) | reasoning | quality | `get_credentialing_check`, `save_credentialing_check` | 11 |
| [Incident Report Review](agents/incident-report-review/) | reasoning | quality | `get_incident_review_case`, `save_incident_review` | 12 |
| [Patient and Staff Guide Q&A](agents/patient-and-staff-guide-qa/) | balanced | quality | `search_patient_guide`, `get_guide_section` | 15 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The organisation is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the organisation with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the organisation holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Patient Bill Explanation, the letters recorded as sent on the bill are as they were.

### The agent that is also tried with documents

After Patient and Staff Guide Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/guide](library/guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

## Step 5: the 11 workflows

**The method changed on 30 November 2026.** A workflow agent is now built once, as a workflow of fixed steps from its `workflow/` folder, and not as a chat agent with a workflow that wraps it. [BUILD-PLAN.md](BUILD-PLAN.md) says what that means for this pack, and [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5d gives the method and what was met on earlier clusters. The table below gives how each workflow starts, what its form asks and the message its Request step receives. Each folder's `workflow/README.md` gives the steps, and its `workflow.canvas.yaml` the same steps for the builder's YAML editor. Step 4 of this page is now for the pack's one chat agent only.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Capacity Huddle Summary | a clock (Each day at 07:30, for that day, half an hour after the inpatient system takes the day's snapshot at 07:00. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the form's field empty, and each run asks for the snapshot of the organisation's day. The workflow's first Code step reads a day left empty, or written as today, as the word today, and the inpatient system reads that as the organisation's day and names the day it read), or by hand | Day (leave empty for today) (may be empty) | `Prepare the capacity huddle summary for {{day}}.` |
| Discharge Readiness Review | the arrival `nearing-discharge`, or by hand | Admission | `Review discharge readiness for admission {{encounter_id}}.` |
| Referral Triage | the arrival `referral`, or by hand | Referral | `Triage referral {{referral_id}}.` |
| Waiting List Validation | a clock (Each Monday at 07:00, once for each service the access system lists as having a waiting list (its list of the services with a waiting list gives them, each in words). Each start carries the service's name as the value of the form's field. On 30 Nov 2026 the list gives orthopaedics (9 open entries) and cardiology (3), and the runs are those two), or by hand | Service | `Validate the waiting list for the {{service}} service.` |
| Claim Denial Review | a call, or by hand | Claim | `Review the denial on claim {{claim_id}}.` |
| Coding Query Review | a call, or by hand | Coding query | `Review coding query {{query_id}}.` |
| Patient Bill Explanation | the arrival `bill-question`, or by hand | Patient bill | `Explain bill {{bill_id}}.` Then the billing team leader's approval, then the send step. |
| Prior Authorisation Check | the arrival `procedure-booked`, or by hand | Prior authorisation request | `Check prior authorisation {{request_id}}.` |
| Clinical Audit Sample Check | a clock (The first working day of each month at 07:00: the first day of the month that is not a Saturday, a Sunday or a holiday of Meridia. The clock fires at 07:00 on each of the first three days of the month and reads the quality system's list of audit samples ready for checking. The list's answer says whether the organisation date is the first working day of its month; on any other day the run starts nothing. On the first working day it starts one run for each sample the list gives, each carrying the sample's id as the value of the form's field. On 30 Nov 2026 the list says that day is not a first working day and the next run is on 1 Dec 2026, which starts AUD-9201 to AUD-9205. AUD-9212, drawn and not marked ready, is not started. The first working day of August 2027 is 2 Aug 2027), or by hand | Audit sample | `Check audit sample {{sample_id}}.` |
| Credentialing and Privileges Check | the arrival `privileges-request`, or by hand | Credentialing file | `Check credentialing file {{file_id}}.` |
| Incident Report Review | the arrival `incident-reported`, or by hand | Incident report | `Review incident report {{incident_id}}.` |

Patient and Staff Guide Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Patient Bill Explanation holds the pack's one approval.** After the work step comes the billing team leader's approval, then the step that calls `send_patient_letter` with the billing team leader's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the organisation holds after each is recorded.
- **A run that drafts no letter ends at the work step**: a bill the system does not hold (BIL-8599).
- **A form field that may be empty.** Capacity Huddle Summary's date may be left empty: the agent then reads the snapshot of the organisation date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Claim Denial Review is called when a claim response with a denial arrives, and Coding Query Review by the coding system; the organisation's arrivals for them stand in for that call.
- **One real start by a clock and one by an event.** Capacity Huddle Summary by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <organisation>/admin/subscriptions`) at the workflow's webhook and send `POST <organisation>/admin/simulate/referral`. On a cluster the organisation sends events only to a public `https` address, unless the host is listed in `HEALTH_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: record the result

The `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `healthcare/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

## What only a person does

- Signs in to the cluster, deploys or redeploys the organisation, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen; each was looked at through screenshots by its builder.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
