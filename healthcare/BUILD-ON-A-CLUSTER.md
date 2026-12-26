# Building the healthcare pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the model agents and the chat agent, then the workflows.

This page is written by `demo-health/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the organisation's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-health/requirements-dev.txt`. Run the organisation's tests once, from `demo-health`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-health/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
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
| `Halverne demo health: access` | 23 |
| `Halverne demo health: inpatient` | 39 |
| `Halverne demo health: revenue` | 33 |
| `Halverne demo health: quality` | 37 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

18 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent or workflow that uses it is published:

| Tool | Used by |
|---|---|
| `save_capacity_huddle_summary` | Capacity Huddle Summary |
| `save_discharge_readiness` | Discharge Readiness Review |
| `save_outpatient_no_show_review` | Outpatient No-Show Review |
| `save_referral_triage` | Referral Triage |
| `save_theatre_readiness_check` | Theatre List Readiness Check |
| `save_waiting_list_validation` | Waiting List Validation |
| `save_medicines_reconciliation_check` | Medication Reconciliation Check |
| `save_nursing_handover` | Nursing Shift Handover Summary |
| `save_rota_gap_review` | Rota Gap Review |
| `save_denial_review` | Claim Denial Review |
| `save_coding_query_review` | Coding Query Review |
| `save_patient_letter` | Patient Bill Explanation |
| `save_authorisation_check` | Prior Authorisation Check |
| `save_audit_check` | Clinical Audit Sample Check |
| `save_complaint_acknowledgement` | Complaint Acknowledgement Preparation |
| `save_credentialing_check` | Credentialing and Privileges Check |
| `save_incident_review` | Incident Report Review |
| `save_device_recall_check` | Medical Device Recall Check |

Tools that change a record: `approve_discharge`, `book_first_appointment`, `correct_patient_bill`, `cover_unfilled_shift`, `decide_claim_denial`, `decide_privileges_request`, `decide_referral`, `record_candour_conversation`, `restart_waiting_list_clock`, `send_authorisation_request`, `send_board_report`, `send_complaint_acknowledgement`, `send_patient_letter`, `set_incident_harm_level`, `sign_off_safeguarding_plan`. No model agent holds one, so no model agent needs a "Requires approval" rule. `send_patient_letter` is a step of Patient Bill Explanation, after the approval of the billing team leader.

## Step 4: build and test the model agents

The model-led workflows hand the reading of words no system reads to a published chat agent, the model agent. Three model agents are listed below; build each before its workflow: a blank chat agent ("Answer questions", tool calling) with the model agent's name and the tier below; its instructions pasted whole and proved the same byte for byte; the "nothing connected" test on the draft with no tools; then exactly the tools below, which are the `tools` of its entry under `model_agents` in `agent.yaml`; publish it. Its workflow's agent steps then point at the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`. The tests of the folder are run through the workflow, as its `workflow.yaml` says.

| Agent | Model agent and its instructions | Tier | Connection | Tools to attach | Tests |
|---|---|---|---|---|---|
| [Discharge Readiness Review](agents/discharge-readiness-review/) | [Discharge reader](agents/discharge-readiness-review/instructions.md) | reasoning | inpatient | `get_encounter`, `get_discharge_readiness`, `read_ward_records`, `get_discharge_criteria` | 13 |
| [Medication Reconciliation Check](agents/medication-reconciliation-check/) | [Medicines reader](agents/medication-reconciliation-check/instructions.md) | reasoning | inpatient | `get_medicines_reconciliation`, `get_medicines_reconciliation_check`, `read_ward_records`, `get_medicines_rules` | 8 |
| [Nursing Shift Handover Summary](agents/nursing-shift-handover-summary/) | [Handover reader](agents/nursing-shift-handover-summary/instructions.md) | reasoning | inpatient | `get_nursing_shift`, `get_nursing_handover_case`, `search_ward_records`, `read_ward_records` | 11 |

### The chat agent

The pack has one agent people talk to, with no workflow. Build it the same way: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Patient and Staff Guide Q&A](agents/patient-and-staff-guide-qa/) | balanced | quality | `search_patient_guide`, `get_guide_section` | 15 |

The `needs` block of each `agent.yaml` is the truth for the operations; these tables repeat it.

### The organisation is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the organisation with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the organisation holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Patient Bill Explanation, the letters recorded as sent on the bill are as they were.

### The agent that is also tried with documents

After Patient and Staff Guide Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/guide](library/guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 18 workflows

Each workflow is imported through the builder's YAML editor from its folder's `workflow.canvas.yaml`: New agent, "Automate a process", "Blank workflow", open YAML, put the canvas in place of what is there and press Apply. Its Code steps are the `workflow/code-step-*.py.txt` files of the folder, already in the canvas. Then pick each Tool step's tool on your own connection, set each Approve step's settings by hand, and in each agent step put the published model agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Staff start a workflow from Work Room, Automations, and a clock or an event can start it. The `workflow/README.md` of each folder gives the steps, and its `workflow.yaml` lists under `checks_on_a_cluster` what to run and record.

Fifteen workflows are fixed steps, where code writes every row from the system's fields (one of them has a model step of its own, and no model agent). Three are model-led: their agent steps hand the reading to the model agent of Step 4, and code steps check its answer before anything is saved.

| Workflow | Starts by | Form field | Message | Its form |
|---|---|---|---|---|
| Capacity Huddle Summary | a clock (Each day at 07:30, for that day, half an hour after the inpatient system takes the day's snapshot at 07:00. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the form's field empty. The first Code step then asks for the snapshot of today, which the inpatient system reads as the organisation's day, and the read names the day it read), or by hand | Day (leave empty for today) (may be empty) | `Prepare the capacity huddle summary for {{day}}.` | fixed steps, no model call |
| Discharge Readiness Review | the arrival `nearing-discharge`, or by hand | Admission | `Review discharge readiness for admission {{encounter_id}}.` | model-led: two agent steps to the Discharge reader |
| Outpatient No-Show Review | a clock (Each Monday at 08:00, for the week before. A schedule carries fixed values and cannot carry the day it runs on, so the schedule's run carries the Monday of the week before only where the platform can fill a date from the clock; where it cannot, the outpatient manager starts the run by hand with any day of the week before. On 30 Nov 2026 that week is 23 Nov 2026 to 29 Nov 2026), or by hand | Week (any day of it) | `Review the missed outpatient appointments for the week of {{week}}.` | fixed steps, no model call |
| Referral Triage | the arrival `referral`, or by hand | Referral | `Triage referral {{referral_id}}.` | fixed steps, no model call |
| Theatre List Readiness Check | a clock (Each day at 14:00, one run for each theatre list of the next day. A schedule carries fixed values, so the clock reads the inpatient system's list of the theatre lists of the next day (list_theatre_lists with that day) and starts one run for each, carrying the list's id as the value of the form's field. On 30 Nov 2026 the lists of 1 Dec 2026 are THL-4101 to THL-4105), or by hand | Theatre list | `Check the readiness of theatre list {{list_id}}.` | fixed steps, no model call |
| Waiting List Validation | a clock (Each Monday at 07:00, one run for each service the access system lists as having a waiting list. A schedule carries fixed values, so each service has a schedule of its own that carries the service's name in the form's field. list_services_with_waiting_lists gives the services; on 30 Nov 2026 they are orthopaedics (9 open entries) and cardiology (3), and the runs are those two), or by hand | Service | `Validate the waiting list for the {{service}} service.` | fixed steps, no model call |
| Medication Reconciliation Check | a call (the organisation's pharmacy system, when an admission's list of the medicines taken before admission is recorded), or by hand | Medicines reconciliation | `Check the medicines reconciliation {{reconciliation_id}}.` | model-led: two agent steps to the Medicines reader |
| Nursing Shift Handover Summary | by hand | Nursing shift | `Draft the handover for nursing shift {{shift_id}}.` | model-led: two agent steps to the Handover reader |
| Rota Gap Review | a clock (Each Thursday at 09:00, for the week after. A schedule carries fixed values and cannot carry the day it runs on, so the schedule's run carries a day of the week after only where the platform can fill a date from the clock; where it cannot, the staffing manager starts the run by hand with any day of that week. On 30 Nov 2026 the next week is 7 Dec 2026 to 13 Dec 2026), or by hand | Week (any day of it) | `Review the rota for the week of {{week}}.` | fixed steps, no model call |
| Claim Denial Review | a call (the organisation's revenue system, when a claim response with at least one denied line arrives), or by hand | Claim | `Review the denial on claim {{claim_id}}.` | fixed steps, no model call |
| Coding Query Review | a call (the organisation's coding system, when a coder raises a query with a clinician), or by hand | Coding query | `Review coding query {{query_id}}.` | fixed steps, no model call |
| Patient Bill Explanation | the arrival `bill-question`, or by hand | Patient bill | `Explain bill {{bill_id}}.` | fixed steps, no model call; then an Approve step (the billing team leader) and the Tool step `send_patient_letter` |
| Prior Authorisation Check | the arrival `procedure-booked`, or by hand | Prior authorisation request | `Check prior authorisation {{request_id}}.` | fixed steps, no model call |
| Clinical Audit Sample Check | a clock (The first working day of each month at 07:00: the first day of the month that is not a Saturday, a Sunday or a holiday of Meridia. The clock fires at 07:00 on each of the first three days of the month and reads the quality system's list of audit samples ready for checking. The list's answer says whether the organisation date is the first working day of its month; on any other day the clock starts nothing. On the first working day it starts one run for each sample the list gives, each carrying the sample's id as the value of the form's field. A run checks one sample: a run with the field empty names no sample and stops at its first Code step. On 30 Nov 2026 the list says that day is not a first working day and the next run is on 1 Dec 2026, which starts AUD-9201 to AUD-9205. AUD-9212, drawn and not marked ready, is not started. The first working day of August 2027 is 2 Aug 2027), or by hand | Audit sample | `Check audit sample {{sample_id}}.` | fixed steps, no model call |
| Complaint Acknowledgement Preparation | a call (the organisation's quality system, when a complaint is logged), or by hand | Complaint | `Prepare the acknowledgement of complaint {{complaint_id}}.` | fixed steps, with one model step and no model agent |
| Credentialing and Privileges Check | the arrival `privileges-request`, or by hand | Credentialing file | `Check credentialing file {{file_id}}.` | fixed steps, no model call |
| Incident Report Review | the arrival `incident-reported`, or by hand | Incident report | `Review incident report {{incident_id}}.` | fixed steps, no model call |
| Medical Device Recall Check | a call (the organisation's quality system, when a maker's recall notice is logged), or by hand | Recall notice | `Check the device recall notice {{notice_id}}.` | fixed steps, no model call |

Patient and Staff Guide Q&A is a chat agent and has no workflow.

Things to know:

- **If an agent step cannot be made to call the published model agent**, record exactly what happened and stop for the person's decision.
- **Patient Bill Explanation holds the pack's one approval.** After the draft is saved comes an Approve step for the billing team leader, then the Tool step that calls `send_patient_letter` with the name of the person who decided and the version the save gave. The Approve step's own settings (who may approve, how they are told, how long it waits) are set on the canvas by hand. The tester never approves or declines: the person approves one run and declines one, and what the organisation holds after each is recorded.
- **A form field that may be empty.** Capacity Huddle Summary: Day (leave empty for today). What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Five workflows start by a call:** Medication Reconciliation Check, Claim Denial Review, Coding Query Review, Complaint Acknowledgement Preparation and Medical Device Recall Check. The organisation's arrivals `claim-response-denial` for Claim Denial Review, `coding-query-raised` for Coding Query Review, `complaint-received` for Complaint Acknowledgement Preparation and `recall-notice` for Medical Device Recall Check stand in for that call. The organisation has no arrival for Medication Reconciliation Check: start it by hand to try it.
- **One real start by a clock and one by an event.** Capacity Huddle Summary by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <organisation>/admin/subscriptions`) at the workflow's webhook and send `POST <organisation>/admin/simulate/referral`. On a cluster the organisation sends events only to a public `https` address, unless the host is listed in `HEALTH_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the organisation, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

