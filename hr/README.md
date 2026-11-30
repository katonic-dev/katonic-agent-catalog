# HR department pack

A department starter pack: twelve agents an HR team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against one invented company, Tarnwell Group: about 1,200 staff in three legal entities in the invented country Meridia, with one shared HR team. The [finance pack](../finance/README.md) works against the same company.

**Status: the design is written; the invented company's HR systems are built with their tests ([demo-company](../demo-company/README.md)), and the employee handbook is written as documents ([library/handbook](library/handbook/README.md)); all twelve agent folders and the three desks are written; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). Nothing is built on a cluster.** The State column says where each one stands.

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md) and [spec/00-company-and-rules.md](spec/00-company-and-rules.md). The files `01` to `03` give one group each, and [04](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent hires, rejects, makes an offer, approves leave, changes pay, ends probation, decides a grievance, disciplines anyone or sends a letter.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work an HR team does, for a customer in any industry.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. An offer letter waits for the HR business partner's approval in the workflow before anything is sent.
- **The system does the sums.** Salary bands, leave balances, hours, overtime, pay differences, notice periods and working days come from the company's systems as figures. The agent's work is the reading.
- **Fair by design.** A candidate or an employee is compared only with the criteria the record names. No protected trait is used or mentioned, a question that asks for one is refused, interview scores are the panel's own, and a medical or family detail is given only as its category.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Hiring and onboarding** ([spec](spec/01-hiring-and-onboarding.md)) | | | | |
| 1 | [Job Requisition Check](agents/job-requisition-check/) | Checks a requisition against the position, the salary band, the headcount budget, the approver and job-related criteria | Workflow, event-triggered | Hiring and onboarding desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 2 | [Candidate Screening Summary](agents/candidate-screening-summary/) | Sets out each stated criterion as met, not met or not shown, from the application and the panel's scores; no ranking, no overall score | Workflow, event-triggered | Hiring and onboarding desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 3 | [Offer Letter Check](agents/offer-letter-check/) | Checks an offer against the requisition, the band and the templates, and drafts the covering note; the HR business partner approves before it is sent | Workflow, event-triggered, with an approval | Hiring and onboarding desk | Published on a development cluster; right-answer test run once; workflow published; its approval waits for a second person |
| 4 | [Onboarding Readiness](agents/onboarding-readiness/) | Each working day, every starter's onboarding tasks with the days to start and one proposed action each | Workflow, scheduled | Hiring and onboarding desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| | **Pay and time** ([spec](spec/02-pay-and-time.md)) | | | | |
| 5 | [Leave Request Check](agents/leave-request-check/) | Checks a leave request against the balance, the leave type's rules, blocked days and team cover | Workflow, event-triggered | Pay and time desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 6 | [Payroll Change Review](agents/payroll-change-review/) | Checks a pay change against the band, the approval, the effective date and the payroll cut-off | Workflow, event-triggered | Pay and time desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 7 | [Timesheet and Overtime Exceptions](agents/timesheet-and-overtime-exceptions/) | Each week, the time sheets and overtime that break the rules, with hours the system works out | Workflow, scheduled | Pay and time desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 8 | [Variable Pay Check](agents/variable-pay-check/) | Checks each variable pay result against the plan's rules and the system's calculation | Workflow, scheduled | Pay and time desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| | **Employee relations** ([spec](spec/03-employee-relations.md)) | | | | |
| 9 | [Grievance Case Triage](agents/grievance-case-triage/) | Sets out a new grievance: the policy route, the deadlines, conflicts of interest and related cases | Workflow, event-triggered | Employee relations desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 10 | [Probation Review Preparation](agents/probation-review-preparation/) | Gathers the objectives, the manager's recorded check-ins and the dates for a probation review | Workflow, scheduled | Employee relations desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 11 | [Exit and Offboarding Checklist](agents/exit-and-offboarding-checklist/) | Each leaver's offboarding steps, assets, final pay items and access removal, due from the last day | Workflow, event-triggered | Employee relations desk | Published on a development cluster; right-answer test run once; workflow published and run once |
| 12 | [Handbook Q&A](agents/handbook-qa/) | Answers a question from the numbered sections of the employee handbook, with the section cited | Conversational, answering | Chat | Published on a development cluster; right-answer test run once |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Hiring and onboarding desk](desks/hiring-onboarding/) | Job Requisition Check, Candidate Screening Summary, Offer Letter Check, Onboarding Readiness | The HR business partner; the hiring manager; the onboarding coordinator | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Pay and time desk](desks/pay-time/) | Leave Request Check, Payroll Change Review, Timesheet and Overtime Exceptions, Variable Pay Check | The line manager; the payroll officer; the reward manager | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Employee relations desk](desks/employee-relations/) | Grievance Case Triage, Probation Review Preparation, Exit and Offboarding Checklist | The employee relations lead; the line manager; the HR operations officer | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Policies, procedures and the handbook, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented company in [`demo-company/`](../demo-company/README.md) offers the first two routes, and its [scenario list](../demo-company/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Invented data

Tarnwell Group does not exist. Every employee, candidate, offer, leave request, payslip, grievance and record of it in this repository is invented, and is labelled as invented where it appears. No employment law, union, authority or product in this pack is real.
