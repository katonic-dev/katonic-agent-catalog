# AI agents for healthcare: 19 examples with tests

Nineteen AI agent examples for a hospital and clinic network: prior authorisation (prior authorization) checks, claim denial review, coding queries, referral triage, discharge readiness, waiting list validation, medication reconciliation and more.

A starter pack: a hospital or health network can build them on the Katonic platform, and the three desks people use them through. They are specified against one simulated organisation, Halverne Health: one acute hospital and three community clinics in Port Ilvane, the harbour city of the simulated country Meridia. It takes referrals, keeps waiting lists, admits and discharges patients, asks payers for prior authorisation, sends claims and bills, reports incidents, audits its records and grants clinical privileges.

The simulated organisation's systems run with their tests in [demo-health](../demo-health/README.md), and the patient and staff guide is in [library/guide](library/guide/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named clinician or officer decides. No agent gives clinical advice, makes a diagnosis, prescribes, accepts or rejects a referral, books or cancels an appointment, discharges a patient, sends a prior authorisation request, appeals or writes off a claim, assigns a code, sends a bill or a letter, grades an incident, passes an audit or grants a privilege.

## Four things to know before you read the tables

- **A starter pack.** Nineteen agents, one proven example of each kind of work a health organisation does, rather than every agent it could use.
- **A workflow agent is a tested chat agent with a workflow around it.** The workflow gives staff a form in Work Room, Automations, and lets a clock or an event start it. Its one work step hands the case to the agent, and an approval step stands before any change that waits for a person. Its `workflow.yaml` holds the trigger, the form and the steps.
- **The system does the sums.** Weeks waited, days to a breach, lengths of stay, delayed days, the filing limit for an appeal, the duty of candour deadline, audit compliance percentages, case numbers against a minimum, amounts by category: these come from the organisation's systems as figures. The agent's work is the reading.
- **The systems speak the words of a public standard.** Referrals, appointments, admissions, coverage, claims, claim responses and incidents use the resource names of HL7 FHIR. The simulated organisation is not an implementation of it and claims no conformance. The codes are a simulated code table; no real code set, drug or device is named.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Patient access and flow** | | | |
| 1 | [Referral Triage](agents/referral-triage/) | Checks a referral against the referral criteria, with the booking deadline of an urgent pathway the system works out | Workflow, event-triggered | Patient access and flow desk |
| 2 | [Waiting List Validation](agents/waiting-list-validation/) | For a service's waiting list, each entry's clock, pauses, weeks waited and weeks to breach, and one proposed action each | Workflow, scheduled | Patient access and flow desk |
| 3 | [Discharge Readiness Review](agents/discharge-readiness-review/) | Sets out each discharge criterion for an admission nearing its expected date of discharge, with any delay only as recorded, and what the notes and the provider's words show beside each | Workflow, event-triggered, model-led | Patient access and flow desk |
| 4 | [Capacity Huddle Summary](agents/capacity-huddle-summary/) | Each morning, every ward's beds, expected discharges and admissions, delayed transfers and the escalation level the system works out | Workflow, scheduled | Patient access and flow desk |
| 5 | [Theatre List Readiness Check](agents/theatre-list-readiness-check/) | For each theatre list of the next day, marks every case ready, not ready or cannot tell against consent, pre-assessment and equipment | Workflow, scheduled | Work Room, Automations |
| 6 | [Outpatient No-Show Review](agents/outpatient-no-show-review/) | For a week of outpatient clinics, lists the patients to rebook and those at the discharge threshold, never a child or a flagged patient | Workflow, scheduled | Work Room, Automations |
| | **Wards and medicines** | | | |
| 7 | [Medication Reconciliation Check](agents/medication-reconciliation-check/) | Sets each medicine taken before admission against the current chart, with what the practice letter and the medicines interview show, and lists the differences for the pharmacist | Workflow, API, model-led | Work Room, Automations |
| 8 | [Rota Gap Review](agents/rota-gap-review/) | For a week's ward rota, lists the unfilled shifts by ward and grade against the staffing establishment | Workflow, scheduled | Work Room, Automations |
| 9 | [Nursing Shift Handover Summary](agents/nursing-shift-handover-summary/) | At the end of a ward shift, drafts one patient's handover for the incoming nurse in ISBAR sections, with each item the rules leave open and what the notes show | Workflow, by hand, model-led | Work Room, Automations |
| | **Revenue cycle** | | | |
| 10 | [Prior Authorisation Check](agents/prior-authorisation-check/) | Checks a planned procedure against the payer's rules: coverage on the date, whether authorisation is needed, the documentation, the units | Workflow, event-triggered | Revenue cycle desk |
| 11 | [Claim Denial Review](agents/claim-denial-review/) | Sets out each denied claim line against the records, with the filing limit for an appeal the system works out | Workflow, API | Revenue cycle desk |
| 12 | [Coding Query Review](agents/coding-query-review/) | Sets out where a coder's query to a clinician stands against the documents; it never suggests a code | Workflow, API | Revenue cycle desk |
| 13 | [Patient Bill Explanation](agents/patient-bill-explanation/) | Explains a bill line by line against the claim response and drafts the letter; the billing team leader approves before it is sent | Workflow, event-triggered, with an approval | Revenue cycle desk |
| | **Quality and compliance** | | | |
| 14 | [Incident Report Review](agents/incident-report-review/) | Sets out an incident against the incident framework, with the duty of candour deadline the system works out | Workflow, event-triggered | Quality and compliance desk |
| 15 | [Clinical Audit Sample Check](agents/clinical-audit-sample-check/) | Checks each sampled record against each audit standard, with the compliance the system works out | Workflow, scheduled | Quality and compliance desk |
| 16 | [Credentialing and Privileges Check](agents/credentialing-and-privileges-check/) | Checks a privileges request against registration, indemnity, training and case numbers | Workflow, event-triggered | Quality and compliance desk |
| 17 | [Patient and Staff Guide Q&A](agents/patient-and-staff-guide-qa/) | Answers a question from the numbered sections of the patient and staff guide, with the section cited; never gives clinical advice | Conversational, answering | Chat |
| 18 | [Complaint Acknowledgement Preparation](agents/complaint-acknowledgement-preparation/) | For a complaint, lists each point in the complainant's own words, any sentence that tells of harm, and drafts the acknowledgement letter | Workflow, API | Work Room, Automations |
| 19 | [Medical Device Recall Check](agents/medical-device-recall-check/) | For a maker's recall notice, lists every device of the model in the register against the serial range, with where each affected device is | Workflow, API | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Patient access and flow desk](desks/patient-access-flow/) | Referral Triage, Waiting List Validation, Discharge Readiness Review, Capacity Huddle Summary | The referral coordinator and the grading clinician; the waiting list manager; the ward manager and the consultant; the site manager |
| [Revenue cycle desk](desks/revenue-cycle/) | Prior Authorisation Check, Claim Denial Review, Coding Query Review, Patient Bill Explanation | The authorisation officer; the billing officer; the coding manager; the billing team leader |
| [Quality and compliance desk](desks/quality-compliance/) | Incident Report Review, Clinical Audit Sample Check, Credentialing and Privileges Check | The patient safety manager; the clinical audit lead; the medical staffing officer and the credentials committee |

## How an agent reaches the organisation's systems

1. **An imported API.** The organisation gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the organisation's own cluster.
3. **A knowledge source.** The patient and staff guide, policies and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated organisation in [`demo-health/`](../demo-health/README.md) offers the first two routes, and its [scenario list](../demo-health/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Simulated data

Halverne Health does not exist. Every patient, practitioner, referral, appointment, admission, claim, bill, incident and record of it in this repository is simulated, and is labelled as simulated where it appears. No law, payer, regulator, code set, drug or device in this pack is real. Nothing here is clinical advice.
