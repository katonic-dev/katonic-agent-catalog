# AI agents for universities: 31 examples with tests

Thirty-one AI agent examples for a university: admission application checks, applicant enquiries, scholarship eligibility, transfer credit, graduation audits, timetable and exam clashes, student fee accounts, academic integrity cases, research grant budgets, maps of the research that cites a paper and more.

A university can build them on the Katonic platform. They are specified against one simulated university, Corrowdale University, in Marlow Reach, a city of the simulated country Meridia. It takes applications, makes offers and awards scholarships, keeps attendance, grants extensions and interruptions, hears academic integrity cases, registers students on modules, holds exam boards, runs course evaluations and monitors its programmes, makes its statutory returns, timetables its rooms, staff and exams, allocates workload, bills fees, costs and spends research grants, advises its students and looks after their safety.

The simulated university's systems run with their tests in [demo-university](../demo-university/README.md), and the student handbook is in [library/handbook](library/handbook/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

Every agent follows one rule: it prepares the work for registry, academic and welfare staff, and a named member of staff decides. No agent admits a student, makes an offer, awards a scholarship, grants or refuses an extension, an interruption or an adjustment, finds a student in breach, penalises, changes a mark, a record, a timetable, an allocation, a fee account or a grant, pays a refund, submits a return or a proposal, reports to an authority, contacts a student, rates a student or assesses a risk. The last line of every reply hands the decision to a named role.

## Four things to know before you read the table

- **Thirty-one agents.** Proven examples of the work a university's admissions office, registry, schools, exams office, quality office, finance office and student support do, rather than every agent a university could use.
- **Thirty workflows and one chat agent.** A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved. Four workflows have one model step each, where the case holds free text: Course Evaluation Summary sorts each comment into one theme of a closed list; Student Finance Enquiry Reply and Applicant Enquiry Reply give each sentence of a question one topic; Transcript Grade Entry Check gives each line of an uploaded transcript one field and copies its value. Code checks every answer before anything is saved. Research Literature Map is model-led: a model agent reads a paper and the abstracts of the works that cite it, chooses its own look-ups in the library's index and quotes each finding, code checks every quote, and the system gives every count. Student Handbook Q&A is a chat agent over the handbook.
- **The system does the sums.** Points, ages, attendance percentages, days late, hours, amounts and differences come from the university's systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.** A result on the minimum meets it; 80.0% attendance is not below 80%; a request on the deadline day is in time; a line spent exactly to its budget keeps to it.

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
| | **Admissions and awards** | | |
| 1 | [Admission Application Check](agents/admission-application-check/) | Checks an application against the programme's entry requirements; lists what is met, not met and missing | Workflow, event-triggered |
| 2 | [Scholarship Eligibility Assessment](agents/scholarship-eligibility-assessment/) | Assesses a scholarship application against the award's criteria and drafts the assessment | Workflow, api |
| 3 | [Offer Conditions Results Check](agents/offer-conditions-results-check/) | Lists every condition of a conditional offer as met, not met or still awaited, from the results and English test scores received | Workflow, api |
| 4 | [Applicant Enquiry Reply](agents/applicant-enquiry-reply/) | Drafts a reply to an applicant's question from the application's status, the entry requirements and the intake dates, citing each record | Workflow, api |
| 5 | [Transcript Grade Entry Check](agents/transcript-grade-entry-check/) | Lists every grade keyed onto an application as matching, differing or not readable on the uploaded transcript, with the line behind each | Workflow, api |
| | **Registry and academic** | | |
| 6 | [Student Attendance Exception Review](agents/attendance-exception-review/) | For a month, every monitored student's attendance against the attendance rules, with the thresholds the system works out | Workflow, api |
| 7 | [Assessment Extension Request Review](agents/extension-request-review/) | Reads an extension request against the extension rules and the evidence given, and drafts the recommendation | Workflow, api |
| 8 | [Academic Integrity Case Preparation](agents/integrity-case-preparation/) | Sets out a referred academic integrity case against the procedure's steps, as the case file for the panel | Workflow, api |
| 9 | [Course Evaluation Summary](agents/course-evaluation-summary/) | Groups a course's evaluation comments by theme and counts each, with one model step | Workflow, api |
| 10 | [Transfer Credit Evaluation Pack](agents/transfer-credit-evaluation/) | Prepares course-by-course match proposals for an incoming transcript, with the rule behind each and the courses left unmatched | Workflow, api |
| 11 | [Graduation Requirements Audit](agents/graduation-requirements-audit/) | Lists every graduation requirement of an applicant as met, unmet or in progress, with the credits and any hold | Workflow, api |
| 12 | [Module Registration Prerequisite Check](agents/module-registration-prerequisite-check/) | Lists each prerequisite of a module registration request as held or missing, each timetable clash and the places left | Workflow, api |
| 13 | [Exam Board Marks Readiness Check](agents/exam-board-marks-readiness/) | Lists, before an exam board, each module's missing marks, missing moderation and marks changed after moderation | Workflow, api |
| 14 | [Sponsored Student Reporting Duty List](agents/sponsored-student-reporting/) | Lists each reportable event of sponsored students with the day it must be reported by, and any report overdue or late | Workflow, api |
| 15 | [Interruption of Studies Request Check](agents/interruption-request-check/) | Sets out each rule of a request to interrupt studies as met or not, with the fee effect and the visa effect listed | Workflow, api |
| 16 | [Annual Programme Monitoring Pack](agents/programme-monitoring-pack/) | Prepares a programme's yearly monitoring pack with counts only, every count under 5 shown as fewer than 5, for the programme leader's commentary | Workflow, api |
| 17 | [Student Outcomes Threshold Report](agents/student-outcomes-threshold/) | Sets each programme's continuation and completion rates against the regulator's thresholds, with the programmes below them | Workflow, api |
| 18 | [Student Data Return Check](agents/student-data-return-check/) | Lists each record of the statutory student data return that fails a validation rule, with the field and the rule | Workflow, api |
| | **Planning and resources** | | |
| 19 | [Timetable Clash Review](agents/timetable-clash-review/) | Lists the clashes of rooms, staff and student groups in a school's timetable for a term | Workflow, api |
| 20 | [Staff Workload Allocation Check](agents/workload-allocation-check/) | Checks each member of staff's allocated hours against the workload model; lists who is over or under | Workflow, api |
| 21 | [Exam Clash and Capacity Check](agents/exam-clash-capacity-check/) | Lists each student group with two exams at once or back to back, and each exam room too small, in a draft exam timetable | Workflow, api |
| 22 | [Exam Adjustment Arrangement List](agents/exam-adjustment-arrangements/) | Lists for each exam the adjustments due to students and whether the room booked provides them | Workflow, api |
| | **Finance** | | |
| 23 | [Student Fee Account Review](agents/fee-account-review/) | Reads a student's fee account against the fee schedule, the payments and the awards; lists the differences | Workflow, api |
| 24 | [Research Grant Budget Check](agents/grant-budget-check/) | Reads a grant's spend against its approved budget and the funder's rules; lists the lines over or not allowed | Workflow, api |
| 25 | [Student Finance Enquiry Reply](agents/student-finance-enquiry-reply/) | Drafts a reply to a student's finance question from the fee account, awards, payments and aid status, citing each record | Workflow, api |
| 26 | [Research Proposal Costing Check](agents/research-proposal-costing/) | Lists each line of a grant proposal's budget as costed to the rules or not, with the difference | Workflow, api |
| 27 | [Withdrawal Fee Liability Check](agents/withdrawal-fee-liability/) | Sets out the fee owed and any refund when a student withdraws, under the withdrawal fee rules | Workflow, api |
| | **Student support** | | |
| 28 | [Safeguarding Concern Triage](agents/safeguarding-concern-triage/) | Sets out a reported concern against the safeguarding procedure's steps, for the safeguarding lead; assesses no risk | Workflow, api |
| 29 | [Student Handbook Q&A](agents/student-handbook-qa/) | Answers a question from the numbered sections of the student handbook, with the section cited | Conversational, answering |
| 30 | [Advising Appointment Brief](agents/advising-appointment-brief/) | Prepares a one-page brief of facts for an advising appointment: progress, deadlines, holds and open requests | Workflow, api |
| | **Research** | | |
| 31 | [Research Literature Map](agents/research-literature-map/) | Maps the later works the library's index records as citing a paper, grouped by what each does with it and quoted, with the open questions they name | Workflow, api |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the university's systems

1. **An imported API.** The university gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the university's own cluster.
3. **A knowledge source.** The student handbook and the university's rules, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated university in [`demo-university/`](../demo-university/README.md) offers the first two routes, and its [scenario list](../demo-university/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Corrowdale University does not exist. Every student, member of staff, applicant, award, timetable, fee account, grant, funder, concern and record of it in this repository is simulated, and is labelled as simulated where it appears. No law, funder, regulator, test or qualification in this pack is real.
