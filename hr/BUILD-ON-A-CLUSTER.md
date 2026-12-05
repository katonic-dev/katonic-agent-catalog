# Building the HR pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the agents and their workflows, in the order of the agent table.

This page is written by `demo-company/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company/requirements-dev.txt`. Run the company's tests once, from `demo-company`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <company>/<system>/openapi.json` answers for `registry`, `payables`, `ledger`, `receivables`, `people`, `payroll`, `procurement`.
- `GET <company>/people/requisitions/REQ-5101` with the key gives the requisition, and without the key gives 401.

## Step 2: 2 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system the agents use (`people`, `payroll`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell demo company: people` | 60 |
| `Tarnwell demo company: payroll` | 10 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

17 tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
| `save_screening_summary` | Candidate Screening Summary |
| `save_requisition_check` | Job Requisition Check |
| `save_offer_check` | Offer Letter Check |
| `save_onboarding_readiness` | Onboarding Readiness |
| `save_leave_request_check` | Leave Request Check |
| `save_payroll_change_review` | Payroll Change Review |
| `save_time_sheet_exceptions` | Timesheet and Overtime Exceptions |
| `save_variable_pay_check` | Variable Pay Check |
| `save_offboarding_check` | Exit and Offboarding Checklist |
| `save_grievance_triage` | Grievance Case Triage |
| `save_probation_review_prep` | Probation Review Preparation |
| `save_training_compliance` | Training Compliance Check |
| `save_permit_expiry_watch` | Visa and Work Permit Expiry Watch |
| `save_absence_pattern_review` | Absence Pattern Review |
| `save_promotion_case` | Promotion Case Preparation |
| `save_reference_check_summary` | Reference Check Summary |
| `save_salary_benchmark` | Salary Benchmark Check |

Tools that change a record: `record_award`, `send_dunning_letter`, `send_offer_letter`. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_offer_letter` is a step of one workflow, after that workflow's approval by the HR business partner.

## Step 4: build and test the chat agents

For each agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Candidate Screening Summary](agents/candidate-screening-summary/) | reasoning | people | `get_screening_summary`, `save_screening_summary` | 18 |
| [Job Requisition Check](agents/job-requisition-check/) | reasoning | people | `get_requisition_check`, `save_requisition_check` | 12 |
| [Offer Letter Check](agents/offer-letter-check/) | reasoning | people | `get_offer_check`, `save_offer_check` | 12 |
| [Onboarding Readiness](agents/onboarding-readiness/) | reasoning | people | `list_onboarding_due`, `get_onboarding_readiness`, `save_onboarding_readiness` | 12 |
| [Leave Request Check](agents/leave-request-check/) | reasoning | people | `get_leave_request_check`, `save_leave_request_check` | 14 |
| [Payroll Change Review](agents/payroll-change-review/) | reasoning | payroll | `get_payroll_change_review`, `save_payroll_change_review` | 14 |
| [Timesheet and Overtime Exceptions](agents/timesheet-and-overtime-exceptions/) | reasoning | people | `get_time_sheet_exceptions`, `save_time_sheet_exceptions` | 15 |
| [Variable Pay Check](agents/variable-pay-check/) | reasoning | payroll | `get_variable_pay_check`, `save_variable_pay_check` | 15 |
| [Exit and Offboarding Checklist](agents/exit-and-offboarding-checklist/) | reasoning | people | `get_offboarding_check`, `save_offboarding_check` | 13 |
| [Grievance Case Triage](agents/grievance-case-triage/) | reasoning | people | `get_grievance_triage`, `save_grievance_triage` | 15 |
| [Handbook Q&A](agents/handbook-qa/) | balanced | people | `search_handbook`, `get_handbook_section` | 13 |
| [Probation Review Preparation](agents/probation-review-preparation/) | reasoning | people | `list_probation_reviews_due`, `get_probation_review_prep`, `save_probation_review_prep` | 14 |
| [Training Compliance Check](agents/training-compliance-check/) | reasoning | people | `get_training_compliance`, `save_training_compliance` | 12 |
| [Visa and Work Permit Expiry Watch](agents/visa-and-work-permit-expiry-watch/) | reasoning | people | `get_permit_expiry_watch`, `save_permit_expiry_watch` | 14 |
| [Absence Pattern Review](agents/absence-pattern-review/) | reasoning | people | `get_absence_pattern_review`, `save_absence_pattern_review` | 12 |
| [Promotion Case Preparation](agents/promotion-case-preparation/) | reasoning | people | `get_promotion_case`, `save_promotion_case` | 10 |
| [Reference Check Summary](agents/reference-check-summary/) | reasoning | people | `get_reference_check_summary`, `save_reference_check_summary` | 9 |
| [Salary Benchmark Check](agents/salary-benchmark-check/) | reasoning | people | `get_salary_benchmark`, `save_salary_benchmark` | 10 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The company is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the company with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the company holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Offer Letter Check, the letters recorded as sent are as they were.

### The agent that is also tried with documents

After Handbook Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/handbook](library/handbook/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 17 workflows

Each workflow hands its case to the tested chat agent of the same name, so staff can start it from Work Room, Automations, and a clock or an event can start it. The table gives how each workflow starts, what its form asks and the message its work step builds.

| Workflow | Starts by | Form field | Message the work step builds |
|---|---|---|---|
| Candidate Screening Summary (automation) | the arrival `application-complete`, or by hand | Candidate; Requisition (leave empty for the one the candidate applied to) (may be empty) | `Summarise candidate {{candidate_id}} for requisition {{requisition_id}}.` |
| Job Requisition Check (automation) | the arrival `requisition-raised`, or by hand | Job requisition | `Check job requisition {{requisition_id}}.` |
| Offer Letter Check (automation) | the arrival `offer-drafted`, or by hand | Offer | `Check offer {{offer_id}}.` Then the HR business partner's approval, then the send step. |
| Onboarding Readiness (automation) | a clock (Each working day at 08:00. A schedule carries fixed values and cannot carry a case's id, so it leaves the form's field empty, and each run checks the first case the people system lists as starting in the next ten working days (on 30 Nov 2026, ONB-5402, which starts on 1 Dec 2026). One run checks one case. The other cases the list gives are named in the result as not checked in that run; a clock that checks every case in the window needs a change in the company, written in the folder's report. The cron below runs Monday to Friday; it does not leave out the public holidays of Meridia, and a run on a holiday reads the window from that day), or by hand | Onboarding case (leave empty for the first case due) (may be empty) | `Check onboarding readiness for {{case_id}}.` |
| Leave Request Check (automation) | the arrival `leave-request-submitted`, or by hand | Leave request | `Check leave request {{leave_id}}.` |
| Payroll Change Review (automation) | the arrival `payroll-change-submitted`, or by hand | Payroll change | `Review payroll change {{change_id}}.` |
| Timesheet and Overtime Exceptions (automation) | a clock (Each Monday at 07:00, for the week before, Monday to Sunday, as its time sheets stand when they close at 07:00. A schedule carries fixed values and cannot carry the Monday of the week before, so it leaves the form's field empty, and the people system reads an empty week as the latest week ended. On the company date, 30 Nov 2026, a Monday, that is the week of 23 Nov 2026), or by hand | Week, given by its Monday (leave empty for the latest week ended) (may be empty) | `Review time sheets for the week of {{week}}.` |
| Variable Pay Check (automation) | a clock (The fifth working day after a quarter closes, at 08:00, for that quarter, in January, April, July and October. On the company date, 30 Nov 2026, the clock starts nothing; the run for the fourth quarter of 2026 is on 7 Jan 2027. A schedule carries fixed values and cannot carry the quarter, so it leaves the form's field empty, and the payroll system reads an empty quarter as the last quarter closed. A cron line cannot name the fifth working day, so the schedule fires each weekday of the first nine days of those months at 08:00 and a run on any other day than the fifth working day is not wanted (see the checks)), or by hand | Quarter, in words (leave empty for the last quarter closed) (may be empty) | `Check variable pay results for {{quarter}}.` |
| Exit and Offboarding Checklist (automation) | the arrival `leaver-recorded`, or by hand | Leaver | `Check offboarding for leaver {{leaver_id}}.` |
| Grievance Case Triage (automation) | the arrival `grievance-raised`, or by hand | Grievance | `Triage grievance case {{grievance_id}}.` |
| Probation Review Preparation (automation) | a clock (Each working day at 08:00. A schedule carries fixed values and cannot carry a review's id, so it leaves the form's field empty, and each run prepares the first review the people system lists as due in the next ten working days (on 30 Nov 2026, PRB-5703, whose review by date is 1 Dec 2026 by the register's start date). One run prepares one review. The other reviews the list gives are named in the result as not prepared in that run; a clock that prepares every review in the window needs a change in the company, written in the folder's report. The cron below runs Monday to Friday; it does not leave out the public holidays of Meridia, and a run on a holiday reads the window from that day), or by hand | Probation review (leave empty for the first review due) (may be empty) | `Prepare probation review {{review_id}}.` |
| Training Compliance Check | a clock (On the 25th of each month at 08:00, for the month after. The form's field is left empty, and the people system reads an empty month as the month after the company's month), or by hand | Month, or an employee's id (leave empty for the month after the company's month) (may be empty) | `Check training compliance for {{month}}.` |
| Visa and Work Permit Expiry Watch | a clock (Each Monday at 07:30, from that day. The form's field is left empty, and the people system reads an empty date as the company date), or by hand | Date, or an employee's id (leave empty for the company date) (may be empty) | `Watch permit expiries as at {{as_at}}.` |
| Absence Pattern Review | a clock (On the 1st of each month at 08:00, as at that day. The form's field is left empty, and the people system reads an empty date as the company date), or by hand | Date, or an employee's id (leave empty for the company date) (may be empty) | `Review absence patterns as at {{as_at}}.` |
| Salary Benchmark Check | by hand | Salary proposal | `Check the salary proposal {{proposal_id}} against its band.` |
| Reference Check Summary | by hand | Reference check | `Summarise the references for reference check {{check_id}}.` |
| Promotion Case Preparation | by hand | Promotion nomination | `Prepare the promotion case for nomination {{nomination_id}}.` |

Handbook Q&A is a chat agent and has no workflow.

Things to know:

- **If the step that hands work to a published agent cannot be made to work**, do not rebuild the agent as model steps. Record exactly what happened and stop for the person's decision.
- **Offer Letter Check holds the pack's one approval.** After the work step comes the HR business partner's approval, then the step that calls `send_offer_letter` with that person's name and the version of the draft the work step saved (the agent writes it in the summary line that starts `Saved: version`). Whether a step on your cluster can take a number out of an earlier step's text is not known: try it, and if it cannot, record it and stop. The tester never approves or declines: the person approves one run and declines one, and what the company holds after each is recorded.
- **A run that drafts no letter ends at the work step**: an offer the system does not hold.
- **A form field that may be empty.** A date or period field of a clock workflow may be left empty where the area file allows it: the agent then reads the company date or the current period. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Starts by a call.** No workflow of this pack starts by a call.
- **One real start by a clock and one by an event.** Onboarding Readiness by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send `POST <company>/admin/simulate/leave-request`. On a cluster the company sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

