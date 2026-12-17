# Building the healthcare pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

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
| `Halverne demo health: access` | 20 |
| `Halverne demo health: inpatient` | 36 |
| `Halverne demo health: revenue` | 30 |
| `Halverne demo health: quality` | 32 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

18 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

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
| `save_device_recall_check` | Medical Device Recall Check |
| `save_complaint_acknowledgement` | Complaint Acknowledgement Preparation |
| `save_rota_gap_review` | Rota Gap Review |
| `save_outpatient_no_show_review` | Outpatient No-Show Review |
| `save_medicines_reconciliation_check` | Medication Reconciliation Check (a Tool step of the workflow) |
| `save_theatre_readiness_check` | Theatre List Readiness Check |
| `save_nursing_handover` | Nursing Shift Handover Summary (a Tool step of the workflow) |

Tools that change a record: `send_patient_letter`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_patient_letter` is a step of one workflow, after that workflow's approval by the billing team leader.

## Step 4: build and test the chat agents

For each agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Capacity Huddle Summary](agents/capacity-huddle-summary/) | reasoning | inpatient | `get_capacity_snapshot`, `save_capacity_huddle_summary` | 12 |
| [Discharge Readiness Review](agents/discharge-readiness-review/) | reasoning | inpatient | `get_discharge_readiness`, `save_discharge_readiness` | 12 |
| [Theatre List Readiness Check](agents/theatre-list-readiness-check/) | reasoning | inpatient | `get_theatre_list_readiness`, `save_theatre_readiness_check` | 8 |
| [Medication Reconciliation Check](agents/medication-reconciliation-check/): the medicines reader, a model agent the workflow calls | reasoning | inpatient | `get_medicines_reconciliation`, `get_medicines_reconciliation_check`, `read_ward_records`, `get_medicines_rules` (no save: the workflow saves) | 8 |
| [Outpatient No-Show Review](agents/outpatient-no-show-review/) | reasoning | access | `get_outpatient_no_show_review`, `save_outpatient_no_show_review` | 7 |
| [Rota Gap Review](agents/rota-gap-review/) | reasoning | inpatient | `get_rota_gap_review`, `save_rota_gap_review` | 7 |
| [Nursing Shift Handover Summary](agents/nursing-shift-handover-summary/): the handover reader, a model agent the workflow calls | reasoning | inpatient | `get_nursing_shift`, `get_nursing_handover_case`, `search_ward_records`, `read_ward_records` (no save: the workflow saves) | 11 |
| [Complaint Acknowledgement Preparation](agents/complaint-acknowledgement-preparation/) | reasoning | quality | `get_complaint_acknowledgement_check`, `save_complaint_acknowledgement` | 8 |
| [Medical Device Recall Check](agents/medical-device-recall-check/) | reasoning | quality | `get_device_recall_check`, `save_device_recall_check` | 7 |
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

After Patient and Staff Guide Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/guide](library/guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 18 workflows

Each workflow hands its case to the tested chat agent of the same name, so staff can start it from Work Room, Automations, and a clock or an event can start it. The table gives how each workflow starts, what its form asks and the message its work step builds.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Capacity Huddle Summary (automation) | a clock (Each day at 07:30, for that day, half an hour after the inpatient system takes the day's snapshot at 07:00. A schedule carries fixed values and cannot carry the day it runs on, so it leaves the form's field empty, and each run asks for the snapshot of the organisation's day. The inpatient system reads the day left empty, or written as today, as the organisation's day and names the day it read), or by hand | Day (leave empty for today) (may be empty) | `Prepare the capacity huddle summary for {{day}}.` |
| Discharge Readiness Review (automation) | the arrival `nearing-discharge`, or by hand | Admission | `Review discharge readiness for admission {{encounter_id}}.` |
| Theatre List Readiness Check | a clock (Each day at 14:00, one run for each theatre list of the next day that the inpatient system lists; on 30 Nov 2026 the lists of 1 Dec 2026 are THL-4101 to THL-4105), or by hand | Theatre list | `Check the readiness of theatre list {{list_id}}.` |
| Medication Reconciliation Check (model-led) | a call (the pharmacy system, when an admission's list of medicines is recorded), or by hand | Medicines reconciliation | `Check the medicines reconciliation {{reconciliation_id}}.` The graph of its `workflow/README.md` calls the medicines reader twice and saves the draft in a Tool step. |
| Outpatient No-Show Review | a clock (Each Monday at 08:00, for the week before; the field takes any day of the week), or by hand | Week (any day of it) | `Review the missed outpatient appointments for the week of {{week}}.` |
| Rota Gap Review | a clock (Each Thursday at 09:00, for the week after; the field takes any day of the week), or by hand | Week (any day of it) | `Review the rota for the week of {{week}}.` |
| Nursing Shift Handover Summary (model-led) | by hand, by the outgoing nurse at the end of each shift | Nursing shift | `Draft the handover for nursing shift {{shift_id}}.` The graph of its `workflow/README.md` calls the handover reader twice and saves the draft in a Tool step. |
| Complaint Acknowledgement Preparation | a call when a complaint is logged, or by hand | Complaint | `Prepare the acknowledgement of complaint {{complaint_id}}.` |
| Medical Device Recall Check | a call when a recall notice is logged, or by hand | Recall notice | `Check the device recall notice {{notice_id}}.` |
| Referral Triage (automation) | the arrival `referral`, or by hand | Referral | `Triage referral {{referral_id}}.` |
| Waiting List Validation (automation) | a clock (Each Monday at 07:00, once for each service the access system lists as having a waiting list (its list of the services with a waiting list gives them, each in words). Each start carries the service's name as the value of the form's field. On 30 Nov 2026 the list gives orthopaedics (9 open entries) and cardiology (3), and the runs are those two), or by hand | Service | `Validate the waiting list for the {{service}} service.` |
| Claim Denial Review (automation) | a call, or by hand | Claim | `Review the denial on claim {{claim_id}}.` |
| Coding Query Review (automation) | a call, or by hand | Coding query | `Review coding query {{query_id}}.` |
| Patient Bill Explanation (automation) | the arrival `bill-question`, or by hand | Patient bill | `Explain bill {{bill_id}}.` Then the billing team leader's approval, then the send step. |
| Prior Authorisation Check (automation) | the arrival `procedure-booked`, or by hand | Prior authorisation request | `Check prior authorisation {{request_id}}.` |
| Clinical Audit Sample Check (automation) | a clock (The first working day of each month at 07:00: the first day of the month that is not a Saturday, a Sunday or a holiday of Meridia. The clock fires at 07:00 on each of the first three days of the month and reads the quality system's list of audit samples ready for checking. The list's answer says whether the organisation date is the first working day of its month; on any other day the run starts nothing. On the first working day it starts one run for each sample the list gives, each carrying the sample's id as the value of the form's field. On 30 Nov 2026 the list says that day is not a first working day and the next run is on 1 Dec 2026, which starts AUD-9201 to AUD-9205. AUD-9212, drawn and not marked ready, is not started. The first working day of August 2027 is 2 Aug 2027), or by hand | Audit sample | `Check audit sample {{sample_id}}.` |
| Credentialing and Privileges Check (automation) | the arrival `privileges-request`, or by hand | Credentialing file | `Check credentialing file {{file_id}}.` |
| Incident Report Review (automation) | the arrival `incident-reported`, or by hand | Incident report | `Review incident report {{incident_id}}.` |

Patient and Staff Guide Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Patient Bill Explanation holds the pack's one approval.** After the work step comes the billing team leader's approval, then the step that calls `send_patient_letter` with the billing team leader's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the organisation holds after each is recorded.
- **A run that drafts no letter ends at the work step**: a bill the system does not hold (BIL-8599).
- **A form field that may be empty.** Capacity Huddle Summary's date may be left empty: the agent then reads the snapshot of the organisation date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Claim Denial Review is called when a claim response with a denial arrives, and Coding Query Review by the coding system; the organisation's arrivals for them stand in for that call.
- **One real start by a clock and one by an event.** Capacity Huddle Summary by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <organisation>/admin/subscriptions`) at the workflow's webhook and send `POST <organisation>/admin/simulate/referral`. On a cluster the organisation sends events only to a public `https` address, unless the host is listed in `HEALTH_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the organisation, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

