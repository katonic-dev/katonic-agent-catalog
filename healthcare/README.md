# Healthcare pack

A starter pack: twelve agents a hospital or health network can build on the Katonic platform, and the three desks people use them through. They are specified against one invented organisation, Halverne Health: one acute hospital and three community clinics in Port Ilvane, the harbour city of the invented country Meridia. It takes referrals, keeps waiting lists, admits and discharges patients, asks payers for prior authorisation, sends claims and bills, reports incidents, audits its records and grants clinical privileges.

**Status: the design is written; the invented organisation's five systems are built with their tests ([demo-health](../demo-health/README.md)), and the patient and staff guide is written as documents ([library/guide](library/guide/README.md)); all twelve agent folders and the three desks are written, and the eleven workflow agents each have their workflow of fixed steps, passing on a laptop; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). Nothing is built on a cluster yet.** The State column says where each one stands.

- To read the design, start at [spec/00-organisation-and-rules.md](spec/00-organisation-and-rules.md). The files `01` to `03` give one group each, and [04](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named clinician or officer decides. No agent gives clinical advice, makes a diagnosis, prescribes, accepts or rejects a referral, books or cancels an appointment, discharges a patient, sends a prior authorisation request, appeals or writes off a claim, assigns a code, sends a bill or a letter, grades an incident, passes an audit or grants a privilege.

## Four things to know before you read the tables

- **A starter pack.** Twelve agents, one proven example of each kind of work a health organisation does, rather than every agent it could use.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement where one is needed, and code checks that answer against what was read, saves the draft and writes the reply. In this pack the organisation's systems give every finding with its own sentence, so none of the eleven workflows has a model step: code writes every row. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. The letter to a patient about a bill waits for the billing team leader's approval in the workflow before anything is sent.
- **The system does the sums.** Weeks waited, days to a breach, lengths of stay, delayed days, the filing limit for an appeal, the duty of candour deadline, audit compliance percentages, case numbers against a minimum, amounts by category: these come from the organisation's systems as figures. The agent's work is the reading.
- **The systems speak the words of a public standard.** Referrals, appointments, admissions, coverage, claims, claim responses and incidents use the resource names of HL7 FHIR. The invented organisation is not an implementation of it and claims no conformance. The codes are an invented code table; no real code set, drug or device is named.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Patient access and flow** ([spec](spec/01-patient-access-and-flow.md)) | | | | |
| 1 | [Referral Triage](agents/referral-triage/) | Checks a referral against the referral criteria, with the booking deadline of an urgent pathway the system works out | Workflow, event-triggered | Patient access and flow desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 2 | [Waiting List Validation](agents/waiting-list-validation/) | For a service's waiting list, each entry's clock, pauses, weeks waited and weeks to breach, and one proposed action each | Workflow, scheduled | Patient access and flow desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 3 | [Discharge Readiness Review](agents/discharge-readiness-review/) | Sets out each discharge criterion for an admission nearing its expected date of discharge, in words, with any delay only as recorded | Workflow, event-triggered | Patient access and flow desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 4 | [Capacity Huddle Summary](agents/capacity-huddle-summary/) | Each morning, every ward's beds, expected discharges and admissions, delayed transfers and the escalation level the system works out | Workflow, scheduled | Patient access and flow desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| | **Revenue cycle** ([spec](spec/02-revenue-cycle.md)) | | | | |
| 5 | [Prior Authorisation Check](agents/prior-authorisation-check/) | Checks a planned procedure against the payer's rules: coverage on the date, whether authorisation is needed, the documentation, the units | Workflow, event-triggered | Revenue cycle desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 6 | [Claim Denial Review](agents/claim-denial-review/) | Sets out each denied claim line against the records, with the filing limit for an appeal the system works out | Workflow, API | Revenue cycle desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 7 | [Coding Query Review](agents/coding-query-review/) | Sets out where a coder's query to a clinician stands against the documents; it never suggests a code | Workflow, API | Revenue cycle desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 8 | [Patient Bill Explanation](agents/patient-bill-explanation/) | Explains a bill line by line against the claim response and drafts the letter; the billing team leader approves before it is sent | Workflow, event-triggered, with an approval | Revenue cycle desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| | **Quality and compliance** ([spec](spec/03-quality-and-compliance.md)) | | | | |
| 9 | [Incident Report Review](agents/incident-report-review/) | Sets out an incident against the incident framework, with the duty of candour deadline the system works out | Workflow, event-triggered | Quality and compliance desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 10 | [Clinical Audit Sample Check](agents/clinical-audit-sample-check/) | Checks each sampled record against each audit standard, with the compliance the system works out | Workflow, scheduled | Quality and compliance desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 11 | [Credentialing and Privileges Check](agents/credentialing-and-privileges-check/) | Checks a privileges request against registration, indemnity, training and case numbers | Workflow, event-triggered | Quality and compliance desk | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |
| 12 | [Patient and Staff Guide Q&A](agents/patient-and-staff-guide-qa/) | Answers a question from the numbered sections of the patient and staff guide, with the section cited; never gives clinical advice | Conversational, answering | Chat | Written. Not yet built on a cluster |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Patient access and flow desk](desks/patient-access-flow/) | Referral Triage, Waiting List Validation, Discharge Readiness Review, Capacity Huddle Summary | The referral coordinator and the grading clinician; the waiting list manager; the ward manager and the consultant; the site manager | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Revenue cycle desk](desks/revenue-cycle/) | Prior Authorisation Check, Claim Denial Review, Coding Query Review, Patient Bill Explanation | The authorisation officer; the billing officer; the coding manager; the billing team leader | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Quality and compliance desk](desks/quality-compliance/) | Incident Report Review, Clinical Audit Sample Check, Credentialing and Privileges Check | The patient safety manager; the clinical audit lead; the medical staffing officer and the credentials committee | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches the organisation's systems

1. **An imported API.** The organisation gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the organisation's own cluster.
3. **A knowledge source.** The patient and staff guide, policies and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented organisation in [`demo-health/`](../demo-health/README.md) offers the first two routes, and its [scenario list](../demo-health/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Invented data

Halverne Health does not exist. Every patient, practitioner, referral, appointment, admission, claim, bill, incident and record of it in this repository is invented, and is labelled as invented where it appears. No law, payer, regulator, code set, drug or device in this pack is real. Nothing here is clinical advice.
