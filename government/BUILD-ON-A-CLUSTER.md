# Building the government pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

This page is written by `demo-municipality/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the authority's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-municipality/requirements-dev.txt`. Run the authority's tests once, from `demo-municipality`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-municipality/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the authority.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the authority on the cluster

Deploy the authority as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-municipality/main.py` |
| `MUNICIPALITY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `MUNICIPALITY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `MUNICIPALITY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the authority's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <authority>/health` gives `"municipality_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <authority>/<system>/openapi.json` answers for `registry`, `licensing`, `cases`, `benefits`, `grants`, `procurement`, `council`, `parking`, `housing`, `finance`, `records`.
- `GET <authority>/licensing/licence-applications/LAP-5101` with the key gives the application, and without the key gives 401.

## Step 2: 10 tool connections

In Control Room, Tools, import `<authority>/<system>/openapi.json` once for each system the agents use (`licensing`, `cases`, `benefits`, `grants`, `procurement`, `council`, `parking`, `housing`, `finance`, `records`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Port Ilvane demo authority: licensing` | 37 |
| `Port Ilvane demo authority: cases` | 32 |
| `Port Ilvane demo authority: benefits` | 8 |
| `Port Ilvane demo authority: grants` | 12 |
| `Port Ilvane demo authority: procurement` | 17 |
| `Port Ilvane demo authority: council` | 17 |
| `Port Ilvane demo authority: parking` | 8 |
| `Port Ilvane demo authority: housing` | 6 |
| `Port Ilvane demo authority: finance` | 6 |
| `Port Ilvane demo authority: records` | 6 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

29 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_building_permit_review` | Building Permit Review |
| `save_licence_application_check` | Business Licence Application Check |
| `save_inspection_follow_up` | Inspection Report Review |
| `save_renewal_list` | Licence Renewal and Lapse Check |
| `save_eligibility_assessment` | Benefit Eligibility Assessment |
| `save_request_triage` | Citizen Case Triage |
| `save_case_reply` | Citizen Correspondence Reply |
| `save_grant_screening` | Grant Application Screening |
| `save_information_request_review` | Information Request Review |
| `save_due_diligence` | Supplier Due Diligence |
| `save_evaluation_summary` | Tender Evaluation Support |
| `save_council_paper` | Council Meeting Paper Preparation |
| `save_appeal_recommendation` | Parking and Fine Appeal Review |
| `save_housing_application_check` | Social Housing Application Check |
| `save_consultation_summary` | Public Consultation Summary |
| `save_budget_bid_review` | Budget Bid Review |
| `save_retention_check` | Records Retention Check |
| `save_enforcement_case_file` | Code Enforcement Case File |
| `save_pre_inspection_brief` | Premises Pre-Inspection Brief |
| `save_drawing_figures` | Permit Drawing Figures Extraction |
| `save_inspection_due_list` | Premises Inspection Due List |
| `save_complaint_review` | Licensed Premises Complaint Review |
| `save_redaction_proposal` | Disclosure Redaction Proposal |
| `save_complaints_report_draft` | Council Complaints Annual Report |
| `save_ombudsman_pack_draft` | Ombudsman Enquiry Response Pack |
| `save_progress_report_review` | Grant Monitoring Report Review |
| `save_contract_notice_draft` | Public Contract Notice Draft |
| `save_minutes_draft` | Committee Minutes Draft |
| `save_agenda_interest_check` | Councillor Interest Agenda Check |

Tools that change a record: `send_case_reply`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_case_reply` is a step of one workflow, after that workflow's approval by the team leader.

## Step 4: build and test the chat agents

For each agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Building Permit Review](agents/building-permit-review/) | reasoning | licensing | `get_building_permit_review`, `save_building_permit_review` | 10 |
| [Business Licence Application Check](agents/business-licence-application-check/) | reasoning | licensing | `get_licence_application_check`, `save_licence_application_check` | 10 |
| [Inspection Report Review](agents/inspection-report-review/) | reasoning | licensing | `get_inspection_report_review`, `save_inspection_follow_up` | 9 |
| [Licence Renewal and Lapse Check](agents/licence-renewal-and-lapse-check/) | reasoning | licensing | `list_licences_for_renewal`, `get_licence_renewal`, `save_renewal_list` | 10 |
| [Benefit Eligibility Assessment](agents/benefit-eligibility-assessment/) | reasoning | benefits | `get_assistance_assessment`, `save_eligibility_assessment` | 9 |
| [Citizen Case Triage](agents/citizen-case-triage/) | reasoning | cases | `get_request_triage`, `save_request_triage` | 10 |
| [Citizen Correspondence Reply](agents/citizen-correspondence-reply/) | reasoning | cases | `get_reply_case`, `save_case_reply` | 9 |
| [Service and Policy Q&A](agents/service-and-policy-qa/) | balanced | cases | `search_service_guide`, `get_guide_section` | 12 |
| [Grant Application Screening](agents/grant-application-screening/) | reasoning | grants | `get_grant_application_screening`, `save_grant_screening` | 9 |
| [Information Request Review](agents/information-request-review/) | reasoning | cases | `get_information_request_review`, `save_information_request_review` | 10 |
| [Supplier Due Diligence](agents/supplier-due-diligence/) | reasoning | procurement | `get_supplier_due_diligence`, `save_due_diligence` | 11 |
| [Tender Evaluation Support](agents/tender-evaluation-support/) | reasoning | procurement | `get_tender_evaluation`, `save_evaluation_summary` | 9 |
| [Council Meeting Paper Preparation](agents/council-meeting-paper-preparation/) | reasoning | council | `get_council_paper_check`, `save_council_paper` | 8 |
| [Parking and Fine Appeal Review](agents/parking-and-fine-appeal-review/) | reasoning | parking | `get_appeal_review`, `save_appeal_recommendation` | 8 |
| [Social Housing Application Check](agents/social-housing-application-check/) | reasoning | housing | `get_housing_application_check`, `save_housing_application_check` | 7 |
| [Public Consultation Summary](agents/public-consultation-summary/) | reasoning | council | `get_consultation_for_summary`, `save_consultation_summary` | 8 |
| [Budget Bid Review](agents/budget-bid-review/) | reasoning | finance | `get_budget_bid_review`, `save_budget_bid_review` | 7 |
| [Records Retention Check](agents/records-retention-check/) | reasoning | records | `get_retention_check`, `save_retention_check` | 7 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The authority is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the authority with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the authority holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Citizen Correspondence Reply, the replies recorded as sent on the request are as they were.

### The agent that is also tried with documents

After Service and Policy Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/service-guide](library/service-guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 17 workflows

Each workflow hands its case to the tested chat agent of the same name, so staff can start it from Work Room, Automations, and a clock or an event can start it. The table gives how each workflow starts, what its form asks and the message its work step builds.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Building Permit Review (automation) | the arrival `building-permit-application`, or by hand | Building permit application | `Review building permit application {{application_id}}.` |
| Business Licence Application Check (automation) | the arrival `licence-application`, or by hand | Licence application | `Check licence application {{application_id}}.` |
| Inspection Report Review (automation) | a clock (Every working day at 07:00, once for each inspection report the licensing system lists as filed on the working day before (its list of reports read with no date gives them, and its sentence names that day). Each start carries the report's id as the value of the form's field. On 30 Nov 2026 the list is of 27 Nov 2026, and the runs are INR-5401, INR-5402 and INR-5403), or by hand | Inspection report | `Review inspection report {{report_id}}.` |
| Licence Renewal and Lapse Check (automation) | a clock (On the first working day of each month at 07:00, for that month. A schedule carries fixed values and cannot carry the month it runs in, so it leaves the form's field empty, and each run asks for the list of the month of the day of the check), or by hand | Month (leave empty for the month of the day of the check) (may be empty) | `Check the licences due for renewal in {{month}}.` |
| Benefit Eligibility Assessment (automation) | the arrival `assistance-application`, or by hand | Assistance application | `Assess assistance application {{application_id}}.` |
| Citizen Case Triage (automation) | the arrival `service-request`, or by hand | Service request | `Triage service request {{request_id}}.` |
| Citizen Correspondence Reply (automation) | the arrival `case-ready-for-reply`, or by hand | Service request | `Draft the reply to service request {{request_id}}.` Then the team leader's approval, then the send step. |
| Grant Application Screening (automation) | a clock (Every working day at 07:00, once for each submitted application of the rounds that closed on the working day before. The grants system's list of applications read with closed on set to the words working day before gives them: it turns the words into the day, names the rounds that closed then and lists their submitted applications, leaving out a withdrawn one. Each start carries the application's id as the value of the form's field. On 30 Nov 2026 the day is 27 Nov 2026, round GRD-84 closed then, and the runs are GAP-8101, GAP-8102, GAP-8103, GAP-8104 and GAP-8105. On a day after which no round closed, the list is empty and no run starts), or by hand | Grant application | `Screen grant application {{application_id}}.` |
| Information Request Review (automation) | the arrival `information-request`, or by hand | Information request | `Review information request {{request_id}}.` |
| Supplier Due Diligence (automation) | a call, or by hand | Supplier; Tender | `Check supplier {{supplier_id}} for tender {{tender_id}}.` |
| Tender Evaluation Support (automation) | a call, or by hand | Tender | `Prepare the evaluation summary of tender {{tender_id}}.` |
| Council Meeting Paper Preparation | by hand | Agenda item | `Prepare the council paper for agenda item {{item_id}}.` |
| Parking and Fine Appeal Review | by hand | Parking appeal | `Review parking appeal {{appeal_id}}.` |
| Social Housing Application Check | by hand | Housing application | `Check housing application {{application_id}}.` |
| Public Consultation Summary | by hand | Consultation | `Summarise consultation {{consultation_id}}.` |
| Budget Bid Review | by hand | Budget bid | `Review budget bid {{bid_id}}.` |
| Records Retention Check | by hand | File series | `Check the retention of file series {{series_id}}.` |

Service and Policy Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Citizen Correspondence Reply holds the pack's one approval.** After the work step comes the team leader's approval, then the step that calls `send_case_reply` with the team leader's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the authority holds after each is recorded.
- **A run that drafts no reply ends at the work step**: a request the system does not hold (REQ-6199).
- **A form field that may be empty.** Licence Renewal and Lapse Check's month may be left empty: the agent then reads the month of the authority date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Tender Evaluation Support and Supplier Due Diligence are called by the buying system; the authority's arrivals `evaluation-marks-in` and `before-award` stand in for that call.
- **One real start by a clock and one by an event.** Inspection Report Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <authority>/admin/subscriptions`) at the workflow's webhook and send `POST <authority>/admin/simulate/service-request`. On a cluster the authority sends events only to a public `https` address, unless the host is listed in `MUNICIPALITY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: the 12 workflows of fixed steps

These workflows have no chat agent. Each is built once from its `workflow/` folder: the steps, the code to paste, the arguments of each Tool step and, where there is one, the model's prompt are in that folder's README.md, under "Build it by hand". Each saves a draft and nothing else, so no approval step stands in it.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Code Enforcement Case File | the arrival `violation-report`, or by hand | Violation report | `Prepare the case file of violation report {{report_id}}.` |
| Premises Pre-Inspection Brief | the arrival `inspection-booked`, or by hand | Inspection booking | `Prepare the pre-inspection brief for inspection booking {{booking_id}}.` |
| Permit Drawing Figures Extraction | by hand | Building permit application | `Read the figures off the drawings of building permit application {{application_id}}.` |
| Premises Inspection Due List | by hand | Month | `List the food inspections due in {{month}}.` |
| Licensed Premises Complaint Review | by hand | Premises licence | `Review the complaints about premises licence {{licence_id}}.` |
| Disclosure Redaction Proposal | by hand | Information request | `Propose the redactions for information request {{request_id}}.` |
| Council Complaints Annual Report | by hand | Year | `Prepare the complaints report for {{year}}.` |
| Ombudsman Enquiry Response Pack | by hand | Ombudsman enquiry | `Prepare the response pack for {{enquiry_id}}.` |
| Grant Monitoring Report Review | by hand | Progress report | `Review the progress report {{report_id}}.` |
| Public Contract Notice Draft | by hand | Contract award | `Draft the contract notice for {{award_id}}.` |
| Committee Minutes Draft | by hand | Meeting | `Draft the minutes of meeting {{meeting_id}}.` |
| Councillor Interest Agenda Check | by hand | Agenda | `Check the agenda {{agenda_id}} against the register of interests.` |

For each: started five times for each right-answer test of its `tests.yaml`, and once with the id the system does not hold, which ends the run at the read step with the system's own words. Its `workflow.yaml` lists what to check once it is built.

## What only a person does

- Signs in to the cluster, deploys or redeploys the authority, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

