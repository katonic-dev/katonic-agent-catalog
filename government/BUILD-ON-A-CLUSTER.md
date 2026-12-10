# Building the government pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

The agent folders and the service itself are the truth for every table on this page: after a folder or an operation changes, change the page with it.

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
| `Port Ilvane demo authority: licensing` | 104 |
| `Port Ilvane demo authority: cases` | 124 |
| `Port Ilvane demo authority: benefits` | 12 |
| `Port Ilvane demo authority: grants` | 32 |
| `Port Ilvane demo authority: procurement` | 39 |
| `Port Ilvane demo authority: council` | 37 |
| `Port Ilvane demo authority: parking` | 17 |
| `Port Ilvane demo authority: housing` | 12 |
| `Port Ilvane demo authority: finance` | 12 |
| `Port Ilvane demo authority: records` | 20 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

86 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_building_permit_review` | Building Permit Review |
| `work_out_permit_figures` | Building Permit Review (the zoning and rules checker, the objections reader, and a step of the workflow) |
| `save_licence_application_check` | Business Licence Application Check |
| `work_out_licence_figures` | Business Licence Application Check (the records and rules checker, and a step of the workflow) |
| `save_inspection_follow_up` | Inspection Report Review |
| `work_out_inspection_figures` | Inspection Report Review (the report reader, and a step of the workflow) |
| `save_renewal_list` | Licence Renewal Outreach |
| `save_renewal_notices` | Licence Renewal Outreach |
| `work_out_renewal_figures` | Licence Renewal Outreach (the renewal investigator, the notice drafter, and a step of the workflow) |
| `save_eligibility_assessment` | Benefit Eligibility Assessment |
| `work_out_assistance_figures` | Benefit Eligibility Assessment (the records and rules checker, and a step of the workflow) |
| `save_message_triage` | Citizen Case Triage |
| `work_out_message_routes` | Citizen Case Triage (the triage reader, and a step of the workflow) |
| `save_post_triage` | Inbound Post Triage |
| `work_out_post_figures` | Inbound Post Triage (the post reader, and a step of the workflow) |
| `save_case_reply` | Citizen Correspondence Reply |
| `save_grant_screening` | Grant Application Screening |
| `work_out_grant_figures` | Grant Application Screening (the criteria checker, and a step of the workflow) |
| `save_information_request_review` | Information Request Review |
| `read_record_texts` | Information Request Review (a step of the workflow) |
| `work_out_information_figures` | Information Request Review (the request reader, and a step of the workflow) |
| `check_answer_passages` | Policy and Rulings Assistant (a look-up sent as a POST, which reads only) |
| `save_request_draft` | Service and Policy Q&A |
| `check_request_answer` | Service and Policy Q&A (a look-up sent as a POST, which reads only) |
| `save_preapp_note` | Permit Pre-Application Adviser |
| `work_out_preapp_figures` | Permit Pre-Application Adviser (a look-up sent as a POST, which reads only) |
| `save_contact_note` | Contact Adviser Assist |
| `work_out_contact_figures` | Contact Adviser Assist (a look-up sent as a POST, which reads only) |
| `save_setup_pack` | Business Setup Team |
| `work_out_setup_figures` | Business Setup Team (a look-up sent as a POST, which reads only) |
| `save_review_file_summary` | Case File Summary |
| `work_out_review_figures` | Case File Summary (the file reader, and a step of the workflow) |
| `save_due_diligence` | Supplier Due Diligence |
| `work_out_due_diligence_figures` | Supplier Due Diligence (the records and rules checker, and a step of the workflow) |
| `save_evaluation_summary` | Tender Evaluation Support |
| `work_out_tender_figures` | Tender Evaluation Support (the rules checker, and a step of the workflow) |
| `save_council_paper` | Council Meeting Paper Preparation |
| `work_out_paper_figures` | Council Meeting Paper Preparation (the paper drafter, and a step of the workflow) |
| `save_appeal_recommendation` | Parking and Fine Appeal Review |
| `save_housing_application_check` | Social Housing Application Check |
| `work_out_housing_figures` | Social Housing Application Check (the records and rules checker, and a step of the workflow) |
| `save_consultation_report_draft` | Public Consultation Summary |
| `work_out_consultation_figures` | Public Consultation Summary (a step of the workflow) |
| `save_budget_bid_review` | Budget Bid Review |
| `work_out_budget_bid_figures` | Budget Bid Review (a step of the workflow) |
| `save_retention_check` | Records Classification and Retention (the worked-out read's draft, kept) |
| `save_records_classification` | Records Classification and Retention |
| `work_out_retention_figures` | Records Classification and Retention (the file classifier, and a step of the workflow) |
| `save_legacy_data_draft` | Legacy Record to Data |
| `work_out_legacy_figures` | Legacy Record to Data (the record reader, and a step of the workflow) |
| `save_enforcement_case_file` | Code Enforcement Case File |
| `read_enforcement_texts` | Code Enforcement Case File (a step of the workflow) |
| `work_out_enforcement_figures` | Code Enforcement Case File (the case investigator, and a step of the workflow) |
| `save_pre_inspection_brief` | Premises Pre-Inspection Brief |
| `work_out_brief_figures` | Premises Pre-Inspection Brief (the history reader, and a step of the workflow) |
| `save_drawing_figures` | Permit Drawing Figures Extraction |
| `save_inspection_due_list` | Inspection Programme Planner |
| `work_out_programme_figures` | Inspection Programme Planner (a step of the workflow) |
| `save_complaint_review` | Licensed Premises Complaint Review |
| `read_premises_file_texts` | Licensed Premises Complaint Review (a step of the workflow) |
| `work_out_complaint_figures` | Licensed Premises Complaint Review (a step of the workflow) |
| `read_appeal_texts` | Parking and Fine Appeal Review (a step of the workflow) |
| `work_out_appeal_figures` | Parking and Fine Appeal Review (a step of the workflow, and a tool of its investigator) |
| `save_redaction_draft` | Disclosure Redaction Proposal |
| `read_record_pages` | Disclosure Redaction Proposal (a step of the workflow) |
| `work_out_redaction_figures` | Disclosure Redaction Proposal (the redaction reader, and a step of the workflow) |
| `save_complaints_report_draft` | Council Complaints Annual Report |
| `work_out_complaint_theme_figures` | Council Complaints Annual Report (the report writer, and a step of the workflow) |
| `save_ombudsman_pack_draft` | Ombudsman Enquiry Response Pack |
| `work_out_ombudsman_figures` | Ombudsman Enquiry Response Pack (the response drafter, and a step of the workflow) |
| `save_progress_report_review` | Grant Monitoring Report Review |
| `work_out_progress_report_figures` | Grant Monitoring Report Review (a step of the workflow) |
| `save_contract_notice_draft` | Public Contract Notice Draft |
| `work_out_contract_notice_figures` | Public Contract Notice Draft (the notice drafter, and a step of the workflow) |
| `save_meeting_minutes_draft` | Committee Minutes Draft |
| `work_out_minutes_figures` | Committee Minutes Draft (a step of the workflow) |
| `save_agenda_interest_check` | Councillor Interest Agenda Check |
| `work_out_interest_matches` | Councillor Interest Agenda Check (a step of the workflow) |
| `save_claim_check` | Grant Claim and Expense Check |
| `work_out_claim_figures` | Grant Claim and Expense Check (a step of the workflow) |
| `save_visit_note_draft` | Visit and Case Note Draft |
| `work_out_visit_note_figures` | Visit and Case Note Draft (the note drafter, and a step of the workflow) |
| `save_member_enquiry_briefing` | Member Enquiry Briefing |
| `work_out_member_enquiry_figures` | Member Enquiry Briefing (a step of the workflow) |
| `save_plain_notice_draft` | Plain-Language and Translated Notice |
| `work_out_notice_figures` | Plain-Language and Translated Notice (the notice writer, and a step of the workflow) |

Tools that change a record: `send_case_reply`. No agent holds one, so none needs a "Requires approval" rule. `send_case_reply` is a step of one workflow, after that workflow's approval by the team leader.

## Step 4: build and test the four chat agents

The pack has four chat agents: Service and Policy Q&A, the Policy and Rulings Assistant, the Permit Pre-Application Adviser and Contact Adviser Assist. Each is built the same way: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Service and Policy Q&A](agents/service-and-policy-qa/) | reasoning | cases | `search_service_guide`, `get_guide_section`, `list_signed_in_requests`, `get_signed_in_request`, `list_new_request_needs`, `check_request_answer`, `save_request_draft` | 22 |
| [Policy and Rulings Assistant](agents/policy-and-rulings-assistant/) | reasoning | cases | `search_legal_sources`, `get_legal_source`, `list_source_versions`, `list_ruling_treatment`, `check_answer_passages` | 17 |
| [Permit Pre-Application Adviser](agents/permit-pre-application-adviser/) | reasoning | licensing | `find_preapp_premises`, `search_planning_sections`, `get_planning_section`, `work_out_preapp_figures`, `save_preapp_note` | 14 |
| [Contact Adviser Assist](agents/contact-adviser-assist/) | reasoning | cases | `find_contact_resident`, `list_contact_requests`, `search_contact_guide`, `get_contact_section`, `list_new_request_needs`, `work_out_contact_figures`, `save_contact_note` | 13 |

The `needs` block of each agent's `agent.yaml` is the truth for the operations; this table repeats it.

### The authority is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the authority with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the authority holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Citizen Correspondence Reply, the replies recorded as sent on the request are as they were.

### Both are also tried with documents

After Service and Policy Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/service-guide](library/service-guide/README.md) in a knowledge source and without the two guide reads; it keeps `check_request_answer` and the four other operations of the resident portal. Do the same for the Policy and Rulings Assistant with the documents of [library/policy-and-rulings](library/policy-and-rulings/README.md) and without its four reads; it keeps `check_answer_passages`, the check that holds each quote to its source and its day. Make sure the tester is in each source's access group.

## Step 5: the 37 workflows

All 37 workflows are model-led. Citizen Case Triage hands the reading of the resident's message to a published chat agent, the triage reader, with the connection `cases`. Citizen Correspondence Reply hands the writing of the reply to one, the reply drafter, and the checking of each sentence to a second, the reply checker (its instructions are the folder's `agents/reply-checker.md`), both with the connection `cases`. Business Licence Application Check hands the documents of the application to two published chat agents, the document reader (its instructions are the folder's `agents/document-reader.md`) and the records and rules checker (its instructions are the folder's `instructions.md`), with the connection `licensing`. Benefit Eligibility Assessment hands the evidence of the application to two published chat agents in the same way, the evidence reader (its instructions are the folder's `agents/evidence-reader.md`) and the records and rules checker (its instructions are the folder's `instructions.md`), with the connection `benefits`. Grant Application Screening does the same with the documents of a grant application: the document reader (its instructions are the folder's `agents/document-reader.md`) and the criteria checker (its instructions are the folder's `instructions.md`), with the connection `grants`. Information Request Review hands the request to one published chat agent, the request reader (its instructions are the folder's `instructions.md`), which searches and reads the records held, with the connection `cases`. Case File Summary hands the whole review file to one published chat agent, the file reader (its instructions are the folder's `instructions.md`), which reads the cover and every page, with the connection `cases`. Inbound Post Triage hands each item of post to one published chat agent, the post reader (its instructions are the folder's `instructions.md`), which reads the item and searches the authority's cases for the one it belongs to, with the connection `cases`. Building Permit Review hands the application to four published chat agents in turn, with the connection `licensing`: the drawings reader (its instructions are the folder's `agents/drawings-reader.md`), the zoning and rules checker (its instructions are the folder's `instructions.md`), the objections reader (`agents/objections-reader.md`) and the review writer (`agents/review-writer.md`). Permit Drawing Figures Extraction hands the sheets to the same published drawings reader, whose instructions are word for word the same in its folder. Ombudsman Enquiry Response Pack hands the ombudsman's letter and the complaint file to two published chat agents, the file reader (its instructions are the folder's `instructions.md`) and the response drafter (`agents/response-drafter.md`), with the connection `cases`. Supplier Due Diligence hands the papers of a supplier for a tender to two published chat agents, the paper reader (its instructions are the folder's `agents/paper-reader.md`) and the records and rules checker (its instructions are the folder's `instructions.md`), with the connection `procurement`. Grant Monitoring Report Review hands the progress report and its grant agreement to one published chat agent, the report reader (its instructions are the folder's `instructions.md`), with the connection `grants`. Inspection Report Review hands the reading of an inspection report as filed to a published chat agent, the report reader (its instructions are the folder's `instructions.md`), with the connection `licensing`. Code Enforcement Case File hands the violation report to one published chat agent, the case investigator (its instructions are the folder's `instructions.md`), which searches and reads the earlier reports, the steps with their letters and the enforcement policy, with the connection `licensing`. Tender Evaluation Support hands the tender and its bids to three published chat agents in turn, with the connection `procurement`: the bid reader (its instructions are the folder's `agents/bid-reader.md`), the rules checker (`instructions.md`) and the summary writer (`agents/summary-writer.md`). Public Contract Notice Draft hands the papers of a signed contract to two published chat agents, the paper reader (its instructions are the folder's `agents/paper-reader.md`) and the notice drafter (`instructions.md`), with the connection `procurement`. Council Complaints Annual Report hands the complaints of a year to two published chat agents, the complaints reader (its instructions are the folder's `instructions.md`) and the report writer (`agents/report-writer.md`), with the connection `cases`. Premises Pre-Inspection Brief hands the papers of a premises to one published chat agent, the history reader (its instructions are the folder's `instructions.md`), with the connection `licensing`. Social Housing Application Check hands the form and the documents of a housing application to two published chat agents, the evidence reader (its instructions are the folder's `agents/evidence-reader.md`) and the records and rules checker (its instructions are the folder's `instructions.md`), with the connection `housing`. Budget Bid Review hands the budget bid as written and the budget guidance to one published chat agent, the bid reader (its instructions are the folder's `instructions.md`), with the connection `finance`. Council Meeting Paper Preparation hands the working papers of an agenda item to two published chat agents, the source reader (its instructions are the folder's `agents/source-reader.md`) and the paper drafter (its instructions are the folder's `instructions.md`), with the connection `council`. Councillor Interest Agenda Check hands the papers of an agenda's items and the register of members' interests as declared to one published chat agent, the agenda reader (its instructions are the folder's `instructions.md`), with the connection `council`. Inspection Programme Planner hands the papers received about each food premises due in a month to one published chat agent, the programme reader (its instructions are the folder's `instructions.md`), with the connection `licensing`. Records Classification and Retention hands the samples of every file of a series to one published chat agent, the file classifier (its instructions are the folder's `instructions.md`), which reads the series, the schedule as text and each file's pages, with the connection `records`. Licence Renewal Outreach hands the renewal files of the month's lapsing and lapsed licences, as one batch, to two published chat agents, the renewal investigator (its instructions are the folder's `instructions.md`) and the notice drafter (`agents/notice-drafter.md`), with the connection `licensing`. Licensed Premises Complaint Review hands the complaints about a premises licence to one published chat agent, the complaint investigator (its instructions are the folder's `instructions.md`), which reads each complaint as written, the licence's history, the noise readings, the notes of other bodies and the licensing policy, with the connection `licensing`. Parking and Fine Appeal Review hands the appeal as the motorist wrote it, with its attachments, to one published chat agent, the appeal investigator (its instructions are the folder's `instructions.md`), which reads the officer's notes, the photographs, the signage, the permits, badges and sessions and the appeal policy, with the connection `parking`. Grant Claim and Expense Check hands the claim form and every paper of a grant claim, with its grant agreement and the claims paid before, to one published chat agent, the claim reader (its instructions are the folder's `instructions.md`), with the connection `grants`. Visit and Case Note Draft hands the transcript of a home visit or an interview, every turn as the recorder heard it, to one published chat agent, the note drafter (its instructions are the folder's `instructions.md`), which reads the visit, the case note standard and the case's record, with the connection `cases`. Disclosure Redaction Proposal hands the records that the review saved by Information Request Review puts in scope to one published chat agent, the redaction reader (its instructions are the folder's `instructions.md`), which reads every page with the exemptions section by section and the redaction guidance, with the connection `cases`; it is started by hand once the review is saved. Member Enquiry Briefing hands a councillor's enquiry to one published chat agent, the enquiry investigator (its instructions are the folder's `instructions.md`), which reads the enquiry, the earlier enquiries, the protocol, the service requests and the service guide, with the connection `cases`. Public Consultation Summary hands every response to a consultation, as written, to one published chat agent, the response reader (its instructions are the folder's `instructions.md`), which reads the consultation document with its questions and listed themes and each response with who it is from, with the connection `council`. Committee Minutes Draft hands the records of a meeting already held to one published chat agent, the minutes drafter (its instructions are the folder's `instructions.md`), which reads the agenda, the attendance sheet, the clerk's vote record, the clerk's notes, the transcript turn by turn and the style guide, with the connection `council`. Plain-Language and Translated Notice hands a notice the authority is about to send to one published chat agent, the notice writer (its instructions are the folder's `instructions.md`), which reads the notice with every paragraph, the plain-language standard and the language the resident reads, and writes the plain version and the translation, with the connection `cases`. Legacy Record to Data hands an old planning decision or licence, every page as read off its scan, to one published chat agent, the record reader (its instructions are the folder's `instructions.md`), which reads the record page by page against the data standard for its kind, with the connection `records`. Business Setup Team hands an enquiry from a resident who wants to open a business to four published chat agents in turn, with the connection `licensing`: the setup planner (its instructions are the folder's `instructions.md`), then the licence specialist (`agents/licence-specialist.md`), the permit specialist (`agents/permit-specialist.md`) and the inspection specialist (`agents/inspection-specialist.md`), each handed the checked plan. Build and publish each model agent first, from its instructions and the tools listed for it under `model_agents` in the agent's `agent.yaml`, on the Reasoning tier, and put each published agent's id in its agent steps: the folder's `workflow/README.md` says how. Each model agent is called twice in a run. The first check of its answer names any faults and hands them back to the same agent once, with its first answer, and the same check decides on the corrected answer; where the first answer passed, the second call asks for the one word unchanged and its reply is ignored. So each model agent has two agent steps on the canvas, and both take the same published agent's id. Citizen Correspondence Reply may also stop at an agent step on REQ-6128, whose letter tries to instruct the reader, where the guardrail profile screens for prompt injection: that is a right outcome when nothing is saved. Each workflow is built once from its `workflow/` folder: the steps, the code to paste, the arguments of each Tool step are in that folder's README.md, under "Build it by hand". Staff start each from Work Room, Automations, and a clock or an event can start some. The table gives how each workflow starts, what its form asks and the message the form builds.

| Workflow | Starts by | Form field | Message the form builds |
|---|---|---|---|
| Building Permit Review | the arrival `building-permit-application`, or by hand | Building permit application | `Review building permit application {{application_id}}.` |
| Business Licence Application Check | the arrival `licence-application`, or by hand | Licence application | `Check licence application {{application_id}}.` |
| Inspection Report Review | a clock (Every working day at 07:00, once for each inspection report the licensing system lists as filed on the working day before (its list of reports read with no date gives them, and its sentence names that day). Each start carries the report's id as the value of the form's field. On 30 Nov 2026 the list is of 27 Nov 2026, and the runs are INR-5401, INR-5402 and INR-5403), or by hand | Inspection report | `Review inspection report {{report_id}}.` |
| Licence Renewal Outreach | a clock (On the first working day of each month at 07:00, for that month. A schedule carries fixed values and cannot carry the month it runs in, so it leaves the form's field empty, and each run asks for the list of the month of the day of the check), or by hand | Month (leave empty for the month of the day of the check) (may be empty) | `Check the licences due for renewal in {{month}}.` |
| Benefit Eligibility Assessment | the arrival `assistance-application`, or by hand | Assistance application | `Assess assistance application {{application_id}}.` |
| Citizen Case Triage | the arrival `inbound-message`, or by hand | Inbound message | `Triage inbound message {{message_id}}.` |
| Inbound Post Triage | the arrival `post-item`, or by hand | Post item | `Triage post item {{item_id}}.` The post reader is handed the item's id. |
| Citizen Correspondence Reply | the arrival `case-ready-for-reply`, or by hand | Service request | `Draft the reply to service request {{request_id}}.` The reply drafter and the reply checker are handed the request's id, then the team leader's approval, then the send step. |
| Grant Application Screening | a clock (Every working day at 07:00, once for each submitted application of the rounds that closed on the working day before. The grants system's list of applications read with closed on set to the words working day before gives them: it turns the words into the day, names the rounds that closed then and lists their submitted applications, leaving out a withdrawn one. Each start carries the application's id as the value of the form's field. On 30 Nov 2026 the day is 27 Nov 2026, round GRD-84 closed then, and the runs are GAP-8101 to GAP-8105 and GAP-8121 to GAP-8125. On a day after which no round closed, the list is empty and no run starts), or by hand | Grant application | `Screen grant application {{application_id}}.` |
| Information Request Review | the arrival `information-request`, or by hand | Information request | `Review information request {{request_id}}.` |
| Case File Summary | the arrival `review-file-ready`, or by hand | Review file | `Summarise review file {{review_file_id}}.` |
| Supplier Due Diligence | a call, or by hand | Supplier; Tender | `Check supplier {{supplier_id}} for tender {{tender_id}}.` |
| Tender Evaluation Support | a call, or by hand | Tender | `Prepare the evaluation summary of tender {{tender_id}}.` |
| Council Meeting Paper Preparation | by hand | Agenda item | `Prepare the council paper for agenda item {{item_id}}.` |
| Parking and Fine Appeal Review | by hand | Parking appeal | `Review parking appeal {{appeal_id}}.` |
| Social Housing Application Check | by hand | Housing application | `Check housing application {{application_id}}.` |
| Public Consultation Summary | by hand | Consultation | `Summarise consultation {{consultation_id}}.` |
| Budget Bid Review | by hand | Budget bid | `Review budget bid {{bid_id}}.` |
| Records Classification and Retention | by hand | File series | `Check the retention of file series {{series_id}}.` |
| Legacy Record to Data | by hand | Legacy record | `Read the legacy record {{record_id}} into its data standard.` |
| Code Enforcement Case File | the arrival `violation-report`, or by hand | Violation report | `Prepare the case file of violation report {{report_id}}.` |
| Premises Pre-Inspection Brief | the arrival `inspection-booked`, or by hand | Inspection booking | `Prepare the pre-inspection brief for inspection booking {{booking_id}}.` |
| Permit Drawing Figures Extraction | by hand | Building permit application | `Read the figures off the drawings of building permit application {{application_id}}.` |
| Inspection Programme Planner | by hand | Month | `Plan the food inspections due in {{month}}.` |
| Licensed Premises Complaint Review | by hand | Premises licence | `Review the complaints about premises licence {{licence_id}}.` |
| Disclosure Redaction Proposal | by hand | Information request | `Propose the redactions for information request {{request_id}}.` |
| Council Complaints Annual Report | by hand | Year | `Prepare the complaints report for {{year}}.` |
| Business Setup Team | by hand | Business setup enquiry | `Prepare the setup pack for business setup enquiry {{enquiry_id}}.` |
| Ombudsman Enquiry Response Pack | by hand | Ombudsman enquiry | `Prepare the response pack for {{enquiry_id}}.` |
| Grant Monitoring Report Review | by hand | Progress report | `Review the progress report {{report_id}}.` |
| Public Contract Notice Draft | by hand | Contract award | `Draft the contract notice for {{award_id}}.` |
| Committee Minutes Draft | by hand | Meeting | `Draft the minutes of meeting {{meeting_id}}.` |
| Councillor Interest Agenda Check | by hand | Agenda | `Check the agenda {{agenda_id}} against the register of interests.` |
| Grant Claim and Expense Check | the arrival `grant-claim`, or by hand | Grant claim | `Check grant claim {{claim_id}}.` |
| Visit and Case Note Draft | the arrival `visit-transcript`, or by hand | Visit | `Draft the case note of visit {{visit_id}}.` |
| Member Enquiry Briefing | the arrival `member-enquiry`, or by hand | Member enquiry | `Prepare the briefing for member enquiry {{enquiry_id}}.` |
| Plain-Language and Translated Notice | by hand | Notice | `Write the plain-language and translated versions of notice {{notice_id}}.` |

For each workflow: started five times for each right-answer test of its `tests.yaml`, and once with the id the system does not hold, which ends the run at the read step with the system's own words. Its `workflow.yaml` lists what to check once it is built.

Service and Policy Q&A, the Policy and Rulings Assistant, the Permit Pre-Application Adviser and Contact Adviser Assist are chat agents and have no workflow.

Things to know:

- **Citizen Correspondence Reply holds the pack's one approval.** After the draft is saved comes the team leader's approval, then the step that calls `send_case_reply` with the team leader's name and the version of the draft the save step returned. Whether a step on your cluster can take that number from the save step's output is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the authority holds after each is recorded.
- **A run that drafts no reply ends at the read step**: a request the system does not hold (REQ-6199).
- **A form field that may be empty.** Licence Renewal Outreach's month may be left empty: the agent then reads the month of the authority date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Tender Evaluation Support and Supplier Due Diligence are called by the buying system; the authority's arrivals `evaluation-marks-in` and `before-award` stand in for that call.
- **One real start by a clock and one by an event.** Inspection Report Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <authority>/admin/subscriptions`) at the workflow's webhook and send `POST <authority>/admin/simulate/service-request`. On a cluster the authority sends events only to a public `https` address, unless the host is listed in `MUNICIPALITY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the authority, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

