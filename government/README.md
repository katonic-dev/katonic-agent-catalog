# AI agents for government: 33 examples with tests

Thirty-three AI agent examples for a city authority or government agency: building permit review, licence (license) applications, benefit eligibility, citizen case triage, grant screening, information requests, tender evaluation, council papers and more.

A starter pack: a city authority or a government department can build them on the Katonic platform, and the three desks people use them through. They are specified against one simulated authority, Port Ilvane Municipality: the city authority of the harbour city of the simulated country Meridia. It licenses businesses, controls building, inspects premises, answers residents, pays hardship assistance, runs a grant fund, buys works, goods and services, prepares its committee papers, consults the public, hears parking appeals, keeps a housing register, sets its budget and keeps its records.

The simulated authority's systems run with their tests in [demo-municipality](../demo-municipality/README.md), and the service guide is in [library/service-guide](library/service-guide/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named official decides. No agent grants, refuses or revokes a licence, issues a permit, serves a notice, closes a case, sends a reply, pays or refuses assistance, awards a grant, awards a contract, excludes a supplier or releases a record.

## Four things to know before you read the tables

- **A starter pack.** Thirty-three agents, one worked example of each kind of work an authority does, rather than every agent it could use.
- **A workflow agent comes in one of two forms.** In a workflow of fixed steps, a Tool step reads the case from the authority's system, Code steps write every row and every line of the reply from the system's fields and sentences, a Tool step saves the draft, and an approval step stands before any change that waits for a person. A model-led agent is for a job where the thing to read is a resident's own words or a document, which no system reads: a published model agent, or two, with their own read tools chooses its look-ups and writes the finding, each point with the words or the record it rests on, and Code steps hold every quote, figure and id to what was read before the draft is saved. Where the check finds a fault, it hands the faults back to the same model agent once for a second reading, and the same check decides on the corrected answer. The table says which agents are model-led. Either way the workflow gives staff a form in Work Room, Automations, and lets a clock or an event start it. Its `workflow.yaml` holds the trigger and the form, and its `workflow/` folder the steps and the code. The [agent folder format](../docs/agent-folder-format.md#the-model-led-agent) describes the model-led form.
- **The system does the sums.** Plot coverage, setbacks, the height against the zone's limit, working days to a deadline, income against a threshold, the evaluators' weighted scores: these come from the authority's systems as figures. The agent's work is the reading.
- **The systems speak the words of public standards.** Service requests use the words of Open311 GeoReport v2, buying uses the words of the Open Contracting Data Standard, and grants use the words of the 360Giving standard. The simulated authority is not an implementation of any of them and claims no conformance.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Permits and licensing** | | | |
| 1 | [Business Licence Application Check](agents/business-licence-application-check/) | Reads the documents of a licence application in their own words and checks it rule by rule: documents, the zone of the premises, the heritage consent, the owner, money owed, earlier revocations, the inspection, the fee, with the dates and fees the system works out | Workflow, event-triggered, model-led | Licensing desk |
| 2 | [Building Permit Review](agents/building-permit-review/) | Reads the drawing sheets, documents and objections of a building permit application in their own words and checks it rule by rule: plot coverage, height, setbacks, parking, fire escape, the engineer's certificate, the heritage area, the neighbour notice, with the sums the system works out, and sets out each matter an objection raises in the objector's words | Workflow, event-triggered, model-led | Licensing desk |
| 3 | [Inspection Report Review](agents/inspection-report-review/) | Reads an inspection report as the inspector filed it, in notes and shorthand: each finding with its words, the standard item it falls under or that none covers it, the readings, the earlier reports of the premises with the same item, with the severity and follow-up the system works out | Workflow, scheduled, model-led | Licensing desk |
| 4 | [Licence Renewal and Lapse Check](agents/licence-renewal-and-lapse-check/) | For a month, every licence due to expire or lapsed, with the renewal, conditions, money owed, the last day of grace, and one proposed action each | Workflow, scheduled | Licensing desk |
| 5 | [Code Enforcement Case File](agents/code-enforcement-case-file/) | For a reported violation, prepares the case file: the violation, the premises and the business, earlier violations in 24 months, inspections, steps taken, money owed, and the options the enforcement policy lists | Workflow, event-triggered | Work Room, Automations |
| 6 | [Premises Pre-Inspection Brief](agents/premises-pre-inspection-brief/) | Prepares the inspector's brief before a booked visit: licences, the last inspection, findings to check again and open cases | Workflow, event-triggered | Work Room, Automations |
| 7 | [Permit Drawing Figures Extraction](agents/permit-drawing-figures-extraction/) | Reads the figures off a building permit application's drawing sheets in their own words, each with its sheet and sentence, beside the form's, with the same drawings reader as Building Permit Review | Workflow, acting, model-led | Work Room, Automations |
| 8 | [Premises Inspection Due List](agents/premises-inspection-due-list/) | For a month, lists the food inspections due, with each premises' risk category, last inspection and due date, and the overdue ones | Workflow, acting | Work Room, Automations |
| 9 | [Licensed Premises Complaint Review](agents/licensed-premises-complaint-review/) | Sets each resident's complaint about a licensed premises beside the licence condition it bears on, quoting the complaint, and sets apart the rest | Workflow, acting | Work Room, Automations |
| | **Citizen services** | | | |
| 10 | [Citizen Case Triage](agents/citizen-case-triage/) | Reads a resident's message in their own words: who sent it, each matter and its service, the details it gives and lacks, a sign of danger or of a vulnerable resident, a related open request, with the route and due date the system works out | Workflow, event-triggered, model-led | Citizen service desk |
| 11 | [Citizen Correspondence Reply](agents/citizen-correspondence-reply/) | Reads the resident's letters and the records and drafts the reply sentence by sentence, each with the records it rests on; a second agent checks each sentence against the records; the team leader approves before it is sent | Workflow, event-triggered, model-led, with an approval | Citizen service desk |
| 12 | [Benefit Eligibility Assessment](agents/benefit-eligibility-assessment/) | Reads the evidence of a hardship assistance application in its own words and checks it rule by rule: residence, income, savings, earlier payments, the cap, the evidence, a guardian, with the months and sums the system works out, and lists what is missing as questions | Workflow, event-triggered, model-led | Citizen service desk |
| 13 | [Service and Policy Q&A](agents/service-and-policy-qa/) | Answers a question about the authority's services from the numbered sections of the service guide, with the section cited, and says when the guide is silent or disagrees | Conversational, answering | Chat |
| 14 | [Council Complaints Annual Report](agents/council-complaints-annual-report/) | Prepares the yearly complaints report of a year, counts only: answers in time against the target, outcomes, by service, the ombudsman and changes made | Workflow, acting | Work Room, Automations |
| 15 | [Ombudsman Enquiry Response Pack](agents/ombudsman-enquiry-response-pack/) | Reads the ombudsman's letter and every document of the complaint file and drafts the authority's account point by point, each sentence with the documents and words it rests on, with the chronology, the stage times and the documents held the system works out; offers no remedy and gives no view of the resident | Workflow, acting, model-led | Work Room, Automations |
| 31 | [Case File Summary](agents/case-file-summary/) | Reads the whole file of a request for review and writes the summary the reviewing officer starts from: the ask and the decision, the events in date order, each point with what the file shows, pages that disagree or look misfiled, what is not held, signs of a vulnerable resident or of danger, each line tied to its page, with the deadline and the gaps the system works out | Workflow, event-triggered, model-led | Work Room, Automations |
| 32 | [Policy and Rulings Assistant](agents/policy-and-rulings-assistant/) | Answers a caseworker's point of law or policy from the legislation, by-laws, policies and past rulings, each passage quoted with its id and whether it was in force or still stands on the day, and says when the sources disagree, are silent or do not hold the point | Conversational, answering | Chat |
| 33 | [Inbound Post Triage](agents/inbound-post-triage/) | Reads each letter, email or paper the post room receives: what kind of paper it is, the case or cases it belongs to anywhere in the authority and how each was matched, its dates, any sign of urgency or of a vulnerable person, what it encloses, with the working days, urgency rules and teams the system works out | Workflow, event-triggered, model-led | Work Room, Automations |
| | **Grants and procurement** | | | |
| 16 | [Grant Application Screening](agents/grant-application-screening/) | Reads the proposal, the budget and the other documents of a grant application in their own words and screens it criterion by criterion, with the sums and dates the system works out and the earlier grant reports owed | Workflow, scheduled, model-led | Grants and procurement desk |
| 17 | [Tender Evaluation Support](agents/tender-evaluation-support/) | Sets out the bids of a tender against the published criteria, with the weighted scores the system works out, missing documents, abnormally low prices and the evaluators' spread | Workflow, API | Grants and procurement desk |
| 18 | [Supplier Due Diligence](agents/supplier-due-diligence/) | Before an award, reads a supplier's papers in their own words, the tax certificate, the insurance, the declaration of owners and the letters on past contracts, and checks it rule by rule against the debarment list, tax clearance, insurance, money owed, past contract performance and the staff interest declarations, with the dates, covers and counts the system works out | Workflow, API, model-led | Grants and procurement desk |
| 19 | [Information Request Review](agents/information-request-review/) | Reads an information request in the requester's own words, searches and reads the records held, and proposes the exemptions that may apply with the passage each rests on, with the statutory deadline and the hours the system works out | Workflow, event-triggered, model-led | Grants and procurement desk |
| 20 | [Disclosure Redaction Proposal](agents/disclosure-redaction-proposal/) | Proposes the passages to redact in the records marked for release on an information request, each with its exemption and whole sentence | Workflow, acting | Work Room, Automations |
| 21 | [Grant Monitoring Report Review](agents/grant-monitoring-report-review/) | Reads a recipient's progress report in its own words against the grant agreement: what the report says of each milestone against what the agreement counts as done, each line's spend, moves between lines and invoices, with the dates and sums the grants system works out | Workflow, acting, model-led | Work Room, Automations |
| 22 | [Public Contract Notice Draft](agents/public-contract-notice-draft/) | Drafts the contract details notice of a signed contract: every field the notice rules require, the fields still missing and the day the notice is due | Workflow, acting | Work Room, Automations |
| | **Council, finance and records** | | | |
| 23 | [Council Meeting Paper Preparation](agents/council-meeting-paper-preparation/) | Drafts an agenda item's committee paper in the council's format, with the decisions asked for and each council paper rule measured: the committee's powers, the implications, the forward plan, exempt information and the day to publish | Workflow, acting | Work Room, Automations |
| 24 | [Parking and Fine Appeal Review](agents/parking-and-fine-appeal-review/) | Reads an appeal against a parking penalty charge notice: whether it came in time, the allowed grounds the appellant's statement raises with what the records show for each, and the mitigation, and drafts the recommendation | Workflow, acting | Work Room, Automations |
| 25 | [Social Housing Application Check](agents/social-housing-application-check/) | Checks an application to the social housing register against the eligibility and priority rules, with the band the system works out, and lists the missing proof as requests for the applicant | Workflow, acting | Work Room, Automations |
| 26 | [Public Consultation Summary](agents/public-consultation-summary/) | Reads the responses to a public consultation, groups them under the consultation's own themes and counts each, with late responses and responses on no theme set out apart | Workflow, acting | Work Room, Automations |
| 27 | [Budget Bid Review](agents/budget-bid-review/) | Reads a department's budget bid against the bid rules, line by line, flags every unsupported figure and asks the department for its evidence | Workflow, acting | Work Room, Automations |
| 28 | [Records Retention Check](agents/records-retention-check/) | Reads a file series against the retention schedule and lists, file by file, what is due for review or disposal, with legal holds and files the schedule cannot settle | Workflow, acting | Work Room, Automations |
| 29 | [Committee Minutes Draft](agents/committee-minutes-draft/) | Drafts the minutes of a committee meeting from the officer's notes, with each resolution worded as the clerk recorded it | Workflow, acting | Work Room, Automations |
| 30 | [Councillor Interest Agenda Check](agents/councillor-interest-agenda-check/) | Checks the agenda of a meeting to come against the register of members' interests and lists each possible interest item by item | Workflow, acting | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Licensing desk](desks/licensing/) | Business Licence Application Check, Building Permit Review, Inspection Report Review, Licence Renewal and Lapse Check | The licensing officer; the licensing manager; the building control officer; the environmental health manager |
| [Citizen service desk](desks/citizen-service/) | Citizen Case Triage, Citizen Correspondence Reply, Benefit Eligibility Assessment | The case officer; the team leader; the benefits officer |
| [Grants and procurement desk](desks/grants-procurement/) | Grant Application Screening, Tender Evaluation Support, Supplier Due Diligence, Information Request Review | The grants panel secretary; the evaluation committee chair; the procurement officer; the information officer |

## How an agent reaches the authority's systems

1. **An imported API.** The authority gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the authority's own cluster.
3. **A knowledge source.** The service guide, policies and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated authority in [`demo-municipality/`](../demo-municipality/README.md) offers the first two routes, and its [scenario list](../demo-municipality/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Simulated data

Port Ilvane Municipality does not exist. Every resident, business, premises, application, licence, inspection, request, tender, grant and record of it in this repository is simulated, and is labelled as simulated where it appears. No law, regulator or authority in this pack is real.
