# AI agents for HR: 18 examples with tests

Eighteen AI agent examples for an HR department: candidate (resume) screening summaries, offer letters, onboarding readiness, leave requests, payroll changes, timesheet exceptions, grievance triage, probation reviews, handbook questions and more.

A department starter pack: an HR team can build them on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against one simulated company, Tarnwell Group: about 1,200 staff in three legal entities in the simulated country Meridia, with one shared HR team. The [finance pack](../finance/README.md) works against the same company.

The simulated company's HR systems run with their tests in [demo-company](../demo-company/README.md), and the employee handbook is in [library/handbook](library/handbook/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent hires, rejects, makes an offer, approves leave, changes pay, ends probation, decides a grievance, disciplines anyone or sends a letter.

## Four things to know before you read the tables

- **A department pack.** Eighteen agents, one proven example of each kind of work an HR team does, for a customer in any industry.
- **A workflow agent is a tested chat agent with a workflow around it.** The workflow gives staff a form in Work Room, Automations, and lets a clock or an event start it. Its one work step hands the case to the agent, and an approval step stands before any change that waits for a person. Its `workflow.yaml` holds the trigger, the form and the steps.
- **The system does the sums.** Salary bands, leave balances, hours, overtime, pay differences, notice periods and working days come from the company's systems as figures. The agent's work is the reading.
- **Fair by design.** A candidate or an employee is compared only with the criteria the record names. No protected trait is used or mentioned, a question that asks for one is refused, interview scores are the panel's own, and a medical or family detail is given only as its category.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Hiring and onboarding** | | | |
| 1 | [Job Requisition Check](agents/job-requisition-check/) | Checks a requisition against the position, the salary band, the headcount budget, the approver and job-related criteria | Workflow, event-triggered | Hiring and onboarding desk |
| 2 | [Candidate Screening Summary](agents/candidate-screening-summary/) | Sets out each stated criterion as met, not met or not shown, from the application and the panel's scores; no ranking, no overall score | Workflow, event-triggered | Hiring and onboarding desk |
| 3 | [Offer Letter Check](agents/offer-letter-check/) | Checks an offer against the requisition, the band and the templates, and drafts the covering note; the HR business partner approves before it is sent | Workflow, event-triggered, with an approval | Hiring and onboarding desk |
| 4 | [Onboarding Readiness](agents/onboarding-readiness/) | Each working day, every starter's onboarding tasks with the days to start and one proposed action each | Workflow, scheduled | Hiring and onboarding desk |
| | **Pay and time** | | | |
| 5 | [Leave Request Check](agents/leave-request-check/) | Checks a leave request against the balance, the leave type's rules, blocked days and team cover | Workflow, event-triggered | Pay and time desk |
| 6 | [Payroll Change Review](agents/payroll-change-review/) | Checks a pay change against the band, the approval, the effective date and the payroll cut-off | Workflow, event-triggered | Pay and time desk |
| 7 | [Timesheet and Overtime Exceptions](agents/timesheet-and-overtime-exceptions/) | Each week, the time sheets and overtime that break the rules, with hours the system works out | Workflow, scheduled | Pay and time desk |
| 8 | [Variable Pay Check](agents/variable-pay-check/) | Checks each variable pay result against the plan's rules and the system's calculation | Workflow, scheduled | Pay and time desk |
| | **Employee relations** | | | |
| 9 | [Grievance Case Triage](agents/grievance-case-triage/) | Sets out a new grievance: the policy route, the deadlines, conflicts of interest and related cases | Workflow, event-triggered | Employee relations desk |
| 10 | [Probation Review Preparation](agents/probation-review-preparation/) | Gathers the objectives, the manager's recorded check-ins and the dates for a probation review | Workflow, scheduled | Employee relations desk |
| 11 | [Exit and Offboarding Checklist](agents/exit-and-offboarding-checklist/) | Each leaver's offboarding steps, assets, final pay items and access removal, due from the last day | Workflow, event-triggered | Employee relations desk |
| 12 | [Handbook Q&A](agents/handbook-qa/) | Answers a question from the numbered sections of the employee handbook, with the section cited | Conversational, answering | Chat |
| | **People records** | | | |
| 13 | [Training Compliance Check](agents/training-compliance-check/) | Each month, the mandatory courses overdue and falling due in the month, with the due dates the system works out | Workflow, scheduled | Work Room, Automations |
| 14 | [Visa and Work Permit Expiry Watch](agents/visa-and-work-permit-expiry-watch/) | Each week, the work permits and visas expiring in the next 90 days, with the renewal lead time and the latest date to apply | Workflow, scheduled | Work Room, Automations |
| 15 | [Absence Pattern Review](agents/absence-pattern-review/) | Each month, who has reached an absence trigger over the 26 weeks and which one, with the spells and working days the system counts | Workflow, scheduled | Work Room, Automations |
| 16 | [Promotion Case Preparation](agents/promotion-case-preparation/) | Sets out a promotion nomination against the promotion criteria, met and not met, for the promotion panel; recommends no outcome | Workflow, acting | Work Room, Automations |
| 17 | [Reference Check Summary](agents/reference-check-summary/) | Sets out the references received against the offer's conditions, with each gap and contradiction flagged, for the HR business partner | Workflow, acting | Work Room, Automations |
| 18 | [Salary Benchmark Check](agents/salary-benchmark-check/) | Checks a proposed salary against the band for its grade and location, and flags an out-of-band offer with the amount over or under | Workflow, acting | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Hiring and onboarding desk](desks/hiring-onboarding/) | Job Requisition Check, Candidate Screening Summary, Offer Letter Check, Onboarding Readiness | The HR business partner; the hiring manager; the onboarding coordinator |
| [Pay and time desk](desks/pay-time/) | Leave Request Check, Payroll Change Review, Timesheet and Overtime Exceptions, Variable Pay Check | The line manager; the payroll officer; the reward manager |
| [Employee relations desk](desks/employee-relations/) | Grievance Case Triage, Probation Review Preparation, Exit and Offboarding Checklist | The employee relations lead; the line manager; the HR operations officer |

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Policies, procedures and the handbook, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated company in [`demo-company/`](../demo-company/README.md) offers the first two routes, and its [scenario list](../demo-company/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Simulated data

Tarnwell Group does not exist. Every employee, candidate, offer, leave request, payslip, grievance and record of it in this repository is simulated, and is labelled as simulated where it appears. No employment law, union, authority or product in this pack is real.
