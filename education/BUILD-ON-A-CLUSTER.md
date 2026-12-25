# Building the education pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated university first, then its tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-university/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the university's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-university/requirements-dev.txt`. Run the university's tests once, from `demo-university`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-university/SCENARIOS.md) and hold each workflow's code to the university.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the university.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the university on the cluster

Deploy the university as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-university/main.py` |
| `UNI_API_KEY` | the key, as a secret setting (the person pastes it) |
| `UNI_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `UNI_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the university's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <university>/health` gives `"university_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <university>/<system>/openapi.json` answers for `records`, `admissions`, `timetabling`, `finance`, `welfare`.
- `GET <university>/admissions/applications/APP-5101` with the key gives the application, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<university>/<system>/openapi.json` once for each system the agents use (`records`, `admissions`, `timetabling`, `finance`, `welfare`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Corrowdale demo university: records` | 68 |
| `Corrowdale demo university: admissions` | 28 |
| `Corrowdale demo university: timetabling` | 20 |
| `Corrowdale demo university: finance` | 27 |
| `Corrowdale demo university: welfare` | 6 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

30 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_application_check` | Admission Application Check |
| `save_applicant_enquiry_reply` | Applicant Enquiry Reply |
| `save_offer_conditions_check` | Offer Conditions Results Check |
| `save_scholarship_assessment` | Scholarship Eligibility Assessment |
| `save_transcript_grade_check` | Transcript Grade Entry Check |
| `save_integrity_case_file` | Academic Integrity Case Preparation |
| `save_extension_review` | Assessment Extension Request Review |
| `save_exam_board_readiness_check` | Exam Board Marks Readiness Check |
| `save_graduation_audit` | Graduation Requirements Audit |
| `save_interruption_request_check` | Interruption of Studies Request Check |
| `save_module_registration_check` | Module Registration Prerequisite Check |
| `save_sponsor_reporting_list` | Sponsored Student Reporting Duty List |
| `save_attendance_review` | Student Attendance Exception Review |
| `save_data_return_check` | Student Data Return Check |
| `save_transfer_credit_evaluation` | Transfer Credit Evaluation Pack |
| `save_programme_monitoring_pack` | Annual Programme Monitoring Pack |
| `save_course_evaluation_summary` | Course Evaluation Summary |
| `save_student_outcomes_report` | Student Outcomes Threshold Report |
| `save_exam_adjustment_list` | Exam Adjustment Arrangement List |
| `save_exam_clash_check` | Exam Clash and Capacity Check |
| `save_timetable_clash_review` | Timetable Clash Review |
| `save_workload_allocation_check` | Staff Workload Allocation Check |
| `save_fee_account_review` | Student Fee Account Review |
| `save_finance_enquiry_reply` | Student Finance Enquiry Reply |
| `save_withdrawal_fee_check` | Withdrawal Fee Liability Check |
| `save_grant_budget_check` | Research Grant Budget Check |
| `save_literature_map` | Research Literature Map |
| `save_proposal_costing_check` | Research Proposal Costing Check |
| `save_advising_brief` | Advising Appointment Brief |
| `save_safeguarding_note` | Safeguarding Concern Triage |

Tools that change a record: `award_transfer_credit`, `change_exam_booking`, `credit_notified_award`, `decide_conditional_offer`, `decide_extension_request`, `decide_mark_change`, `decide_module_registration`, `move_timetable_event`, `post_bank_payment`, `publish_timetable`, `record_sponsor_report`, `reverse_account_entry`, `send_finance_enquiry_reply`, `settle_withdrawal`. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the 30 workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

Research Literature Map is model-led: build and publish its model agent first, as its `workflow/README.md` says (the instructions, the tools listed under `model_agents` in its `agent.yaml`, the Reasoning tier), and put the published agent's id in each of its agent steps.

For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
| [Admission Application Check](agents/admission-application-check/workflow/README.md) | admissions | the arrival `application-received`, or by hand | Application | 7 | no | 9 |
| [Applicant Enquiry Reply](agents/applicant-enquiry-reply/workflow/README.md) | admissions | a call, or by hand | Applicant enquiry | 9 | yes | 10 |
| [Offer Conditions Results Check](agents/offer-conditions-results-check/workflow/README.md) | admissions | a call, or by hand | Conditional offer | 7 | no | 9 |
| [Scholarship Eligibility Assessment](agents/scholarship-eligibility-assessment/workflow/README.md) | admissions | a call, or by hand | Scholarship application | 7 | no | 9 |
| [Transcript Grade Entry Check](agents/transcript-grade-entry-check/workflow/README.md) | admissions | a call, or by hand | Transcript upload | 9 | yes | 9 |
| [Academic Integrity Case Preparation](agents/integrity-case-preparation/workflow/README.md) | records | a call, or by hand | Academic integrity case | 7 | no | 9 |
| [Assessment Extension Request Review](agents/extension-request-review/workflow/README.md) | records | a call, or by hand | Extension request | 7 | no | 9 |
| [Exam Board Marks Readiness Check](agents/exam-board-marks-readiness/workflow/README.md) | records | a call, or by hand | Exam board | 7 | no | 9 |
| [Graduation Requirements Audit](agents/graduation-requirements-audit/workflow/README.md) | records | a call, or by hand | Graduation application | 7 | no | 9 |
| [Interruption of Studies Request Check](agents/interruption-request-check/workflow/README.md) | records | a call, or by hand | Interruption request | 7 | no | 9 |
| [Module Registration Prerequisite Check](agents/module-registration-prerequisite-check/workflow/README.md) | records | a call, or by hand | Module registration request | 7 | no | 9 |
| [Sponsored Student Reporting Duty List](agents/sponsored-student-reporting/workflow/README.md) | records | a call, or by hand | Reporting review | 7 | no | 9 |
| [Student Attendance Exception Review](agents/attendance-exception-review/workflow/README.md) | records | a call, or by hand | Month | 7 | no | 7 |
| [Student Data Return Check](agents/student-data-return-check/workflow/README.md) | records | a call, or by hand | Return check | 7 | no | 9 |
| [Transfer Credit Evaluation Pack](agents/transfer-credit-evaluation/workflow/README.md) | admissions | a call, or by hand | Transfer credit request | 7 | no | 9 |
| [Annual Programme Monitoring Pack](agents/programme-monitoring-pack/workflow/README.md) | records | a call, or by hand | Monitoring review | 7 | no | 9 |
| [Course Evaluation Summary](agents/course-evaluation-summary/workflow/README.md) | records | a call, or by hand | Course evaluation | 9 | yes | 9 |
| [Student Outcomes Threshold Report](agents/student-outcomes-threshold/workflow/README.md) | records | a call, or by hand | Outcome report | 7 | no | 9 |
| [Exam Adjustment Arrangement List](agents/exam-adjustment-arrangements/workflow/README.md) | timetabling | a call, or by hand | Adjustment list | 7 | no | 9 |
| [Exam Clash and Capacity Check](agents/exam-clash-capacity-check/workflow/README.md) | timetabling | a call, or by hand | Exam timetable | 7 | no | 9 |
| [Timetable Clash Review](agents/timetable-clash-review/workflow/README.md) | timetabling | a call, or by hand | Timetable | 7 | no | 9 |
| [Staff Workload Allocation Check](agents/workload-allocation-check/workflow/README.md) | timetabling | a call, or by hand | Workload allocation | 7 | no | 9 |
| [Student Fee Account Review](agents/fee-account-review/workflow/README.md) | finance | a call, or by hand | Fee account | 7 | no | 9 |
| [Student Finance Enquiry Reply](agents/student-finance-enquiry-reply/workflow/README.md) | finance | a call, or by hand | Finance enquiry | 9 | yes | 10 |
| [Withdrawal Fee Liability Check](agents/withdrawal-fee-liability/workflow/README.md) | finance | a call, or by hand | Withdrawal | 7 | no | 9 |
| [Research Grant Budget Check](agents/grant-budget-check/workflow/README.md) | finance | a call, or by hand | Grant | 7 | no | 10 |
| [Research Literature Map](agents/research-literature-map/workflow/README.md) | records | a call, or by hand | Paper in the library index | 12 | model agent | 10 |
| [Research Proposal Costing Check](agents/research-proposal-costing/workflow/README.md) | finance | a call, or by hand | Grant proposal | 7 | no | 9 |
| [Advising Appointment Brief](agents/advising-appointment-brief/workflow/README.md) | records | a call, or by hand | Advising appointment | 7 | no | 9 |
| [Safeguarding Concern Triage](agents/safeguarding-concern-triage/workflow/README.md) | welfare | a call, or by hand | Safeguarding concern | 7 | no | 9 |

Things to know:

- **Applicant Enquiry Reply, Course Evaluation Summary, Student Finance Enquiry Reply and Transcript Grade Entry Check each have one model step, and only they.** Each model is given a closed list and the case's own words, and nothing else: in Course Evaluation Summary it sorts each comment into one theme; in Student Finance Enquiry Reply and Applicant Enquiry Reply it gives each sentence of the question one topic and copies words from it; in Transcript Grade Entry Check it gives each line of the uploaded transcript one field and copies the value it shows, never seeing the grades keyed. A Code step checks every answer before anything is saved, and a run whose answer fails the check saves nothing. The check holds the answer to the case's words; it cannot tell whether a theme, a topic or a field is the right one. Set each step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
- **If a step cannot be built as written**, do not rebuild the agent as a chat agent or as more model steps. Record exactly what happened and stop for the person's decision.
- **A case the university does not hold ends the run at the read**, with the system's own words, and nothing is saved. Each `workflow.yaml` names the id to try.
- **One workflow starts by an arrival.** Admission Application Check: point a subscription (`POST <university>/admin/subscriptions`) at the workflow's webhook and send `POST <university>/admin/simulate/application-received`. On a cluster the university sends events only to a public `https` address, unless the host is listed in `UNI_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start. The others start by a call: one call through each workflow's API with a case of its tests, and record what started.

### The university is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the university with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the university holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged.

## Step 5: the chat agent

For the chat agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Student Handbook Q&A](agents/student-handbook-qa/) | balanced | welfare | `search_student_handbook`, `get_handbook_section` | 13 |

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

### The agent that is also tried with documents

After Student Handbook Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/handbook](library/handbook/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## What only a person does

- Signs in to the cluster, deploys or redeploys the university, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
