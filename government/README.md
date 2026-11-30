# Government and public sector pack

A starter pack: twelve agents a city authority or a government department can build on the Katonic platform, and the three desks people use them through. They are specified against one invented authority, Port Ilvane Municipality: the city authority of the harbour city of the invented country Meridia. It licenses businesses, controls building, inspects premises, answers residents, pays hardship assistance, runs a grant fund and buys works, goods and services.

**Status: the design is written; the invented authority's six systems are built with their tests ([demo-municipality](../demo-municipality/README.md)), and the service guide is written as documents ([library/service-guide](library/service-guide/README.md)); all twelve agent folders and the three desks are written; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). Nothing is built on a cluster.** The State column says where each one stands.

- To read the design, start at [spec/00-authority-and-rules.md](spec/00-authority-and-rules.md). The files `01` to `03` give one group each, and [04](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named official decides. No agent grants, refuses or revokes a licence, issues a permit, serves a notice, closes a case, sends a reply, pays or refuses assistance, awards a grant, awards a contract, excludes a supplier or releases a record.

## Four things to know before you read the tables

- **A starter pack.** Twelve agents, one proven example of each kind of work an authority does, rather than every agent it could use.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. The reply to a resident waits for the team leader's approval in the workflow before anything is sent.
- **The system does the sums.** Plot coverage, setbacks, the height against the zone's limit, working days to a deadline, income against a threshold, the evaluators' weighted scores: these come from the authority's systems as figures. The agent's work is the reading.
- **The systems speak the words of public standards.** Service requests use the words of Open311 GeoReport v2, buying uses the words of the Open Contracting Data Standard, and grants use the words of the 360Giving standard. The invented authority is not an implementation of any of them and claims no conformance.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Permits and licensing** ([spec](spec/01-permits-and-licensing.md)) | | | | |
| 1 | [Business Licence Application Check](agents/business-licence-application-check/) | Checks a licence application rule by rule: documents, the zone of the premises, the heritage consent, the owner, money owed, earlier revocations, the inspection, the fee | Workflow, event-triggered | Licensing desk | Written. Not yet built on a cluster |
| 2 | [Building Permit Review](agents/building-permit-review/) | Sets the drawings' figures beside the system's working for each building rule: plot coverage, height, setbacks, parking, fire escape, the engineer's certificate, the heritage area, objections | Workflow, event-triggered | Licensing desk | Written. Not yet built on a cluster |
| 3 | [Inspection Report Review](agents/inspection-report-review/) | For each finding of a food or building inspection, the standard item, its severity, earlier findings at the premises, and one proposed follow-up | Workflow, scheduled | Licensing desk | Written. Not yet built on a cluster |
| 4 | [Licence Renewal and Lapse Check](agents/licence-renewal-and-lapse-check/) | For a month, every licence due to expire or lapsed, with the renewal, conditions, money owed, the last day of grace, and one proposed action each | Workflow, scheduled | Licensing desk | Written. Not yet built on a cluster |
| | **Citizen services** ([spec](spec/02-citizen-services.md)) | | | | |
| 5 | [Citizen Case Triage](agents/citizen-case-triage/) | Sets out a new service request: the service, what it lacks, the routing rule and team, the due date the system works out, related open requests, a vulnerable resident | Workflow, event-triggered | Citizen service desk | Written. Not yet built on a cluster |
| 6 | [Citizen Correspondence Reply](agents/citizen-correspondence-reply/) | Drafts the reply to a resident from the case record and the reply standards; the team leader approves before it is sent | Workflow, event-triggered, with an approval | Citizen service desk | Written. Not yet built on a cluster |
| 7 | [Benefit Eligibility Assessment](agents/benefit-eligibility-assessment/) | Checks a hardship assistance application rule by rule, with the income threshold and the difference the system works out, and lists the evidence still needed as questions | Workflow, event-triggered | Citizen service desk | Written. Not yet built on a cluster |
| 8 | [Service and Policy Q&A](agents/service-and-policy-qa/) | Answers a question about the authority's services from the numbered sections of the service guide, with the section cited, and says when the guide is silent or disagrees | Conversational, answering | Chat | Written. Not yet built on a cluster |
| | **Grants and procurement** ([spec](spec/03-grants-and-procurement.md)) | | | | |
| 9 | [Grant Application Screening](agents/grant-application-screening/) | Screens the applications of a closed grant round against the fund criteria, with the budget sums and earlier grant reports owed | Workflow, scheduled | Grants and procurement desk | Written. Not yet built on a cluster |
| 10 | [Tender Evaluation Support](agents/tender-evaluation-support/) | Sets out the bids of a tender against the published criteria, with the weighted scores the system works out, missing documents, abnormally low prices and the evaluators' spread | Workflow, API | Grants and procurement desk | Written. Not yet built on a cluster |
| 11 | [Supplier Due Diligence](agents/supplier-due-diligence/) | Before an award, checks a supplier against the debarment list, tax clearance, past contract performance and the staff interest declarations | Workflow, API | Grants and procurement desk | Written. Not yet built on a cluster |
| 12 | [Information Request Review](agents/information-request-review/) | Sets out an information request: the records held, the exemptions that may apply, and the statutory deadline the system works out | Workflow, event-triggered | Grants and procurement desk | Written. Not yet built on a cluster |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Licensing desk](desks/licensing/) | Business Licence Application Check, Building Permit Review, Inspection Report Review, Licence Renewal and Lapse Check | The licensing officer; the licensing manager; the building control officer; the environmental health manager | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Citizen service desk](desks/citizen-service/) | Citizen Case Triage, Citizen Correspondence Reply, Benefit Eligibility Assessment | The case officer; the team leader; the benefits officer | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Grants and procurement desk](desks/grants-procurement/) | Grant Application Screening, Tender Evaluation Support, Supplier Due Diligence, Information Request Review | The grants panel secretary; the evaluation committee chair; the procurement officer; the information officer | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches the authority's systems

1. **An imported API.** The authority gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the authority's own cluster.
3. **A knowledge source.** The service guide, policies and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented authority in [`demo-municipality/`](../demo-municipality/README.md) offers the first two routes, and its [scenario list](../demo-municipality/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design was written, public standards and public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.

## Invented data

Port Ilvane Municipality does not exist. Every resident, business, premises, application, licence, inspection, request, tender, grant and record of it in this repository is invented, and is labelled as invented where it appears. No law, regulator or authority in this pack is real.
