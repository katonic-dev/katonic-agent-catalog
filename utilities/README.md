# Utilities pack

A starter pack: twelve agents an electricity, water and gas utility can build on the Katonic platform, and the three desks people use them through. They are specified against one invented company, Quillmoor Utilities: distribution and retail of electricity, water and gas in the invented country Meridia.

**Status: the design is written; the invented utility's systems for the first two groups are built with their tests ([demo-utility](../demo-utility/README.md)), and the tariff sections are written as documents ([library/tariffs](library/tariffs/README.md)); all twelve agent folders and the three desks are written; the cluster page is written ([BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md)). On a development cluster the utility runs with its five tool connections; the eleven workflow agents are written as workflows of fixed steps that pass on a laptop, and those built on the cluster are recorded below one by one; the chat agent is built and passes nine of its eleven tests.** The State column says where each one stands.

- To read the design, start at [spec/00-utility-and-rules.md](spec/00-utility-and-rules.md). The files `01` to `03` give one group each, and [spec/04-desks.md](spec/04-desks.md) gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent restores supply, operates a device, issues a permit, sends a notice, changes a bill, agrees an arrangement, disconnects anyone, approves a connection or files a return.

## Four things to know before you read the tables

- **A starter pack, finished.** Twelve agents, one proven example of each kind of work a utility does, rather than every agent it could use. The banking, retail, insurance and telecom packs show the wider range.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. It is not also built as a chat agent with a workflow that wraps it: that was the first plan, and [BUILD-PLAN.md](BUILD-PLAN.md) says what changed on 30 November 2026. Where a State below speaks of a chat agent or a wrapping workflow built on a cluster, that was built under the first plan. Eleven of the twelve are workflow agents. The notices to customers wait for the duty manager's approval in the workflow before anything is sent.
- **The system does the sums.** Customers behind a device, minutes off supply, customer minutes interrupted, SAIDI and SAIFI, the headroom on a transformer, the last day a notice may go, instalment amounts: these come from the utility's systems as figures. The agent's work is the reading.
- **The systems speak the words of the public standard.** Feeders, breakers, reclosers, fuses, transformers, usage points, meter events, outages, switching plans and work orders use the names of the common information model of IEC 61968 and 61970. The invented utility is not an implementation of it and claims no conformance.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Outage and field operations** ([spec](spec/01-outage-and-field.md)) | | | | |
| 1 | [Outage Triage](agents/outage-triage/) | Sets out where the calls about an outage sit on the network, the device they are all fed through, the control system's events and the meters' reports, and the customers and life-support customers behind it | Workflow, event-triggered | Outage and field desk | Built and passing as a workflow of fixed steps. Not yet started by its event |
| 2 | [Customer Outage Notification](agents/customer-outage-notification/) | Lists who must be told about an outage under the notice rules, with the last time each notice may go, and drafts the notices; the duty manager approves before anything is sent | Workflow, event-triggered, with an approval | Outage and field desk | Built and passing as a workflow of fixed steps. Approval and decline by a person not yet done |
| 3 | [Switching Plan and Permit Review](agents/switching-plan-review/) | Checks a switching plan rule by rule: isolation points, earths before the permit, the permit holder, restoration order, customers off supply, life-support customers, the second check | Workflow, event-triggered | Outage and field desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| 4 | [Post-outage Review](agents/post-outage-review/) | Sets out the timeline of a restored outage, the gaps against the notice rules and the estimates, and drafts the review with the cause only as the crew recorded it | Workflow, API | Outage and field desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| 5 | [Work Order Enrichment](agents/work-order-enrichment/) | Gathers a work order's asset and its history, the crew's skills, the materials in stock and the switching plan it needs, and adds a summary for the planner | Workflow, event-triggered | Outage and field desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| | **Customer care and billing** ([spec](spec/02-customer-care-and-billing.md)) | | | | |
| 6 | [High Bill Explanation](agents/high-bill-explanation/) | Explains a bill a customer says is too high, change by change against the last bill and the year before, and drafts the letter | Workflow, event-triggered | Customer care desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| 7 | [Meter Read Exception Review](agents/meter-read-exception-review/) | Sets out for each read the validation rules held back what the records show, and proposes one action | Workflow, scheduled | Customer care desk | Built on a cluster. Not passing: the empty-field test fails |
| 8 | [Payment Arrangement Assessment](agents/payment-arrangement-assessment/) | Checks a request to pay in instalments against the arrangement policy and sets out the options the system works out | Workflow, event-triggered | Customer care desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| 9 | [Tariff and Service Q&A](agents/tariff-and-service-qa/) | Answers a question about tariffs, charges and the service terms from the utility's own sections, with the section cited, and says when they are silent or disagree | Conversational, answering | Chat | Built on a cluster. Nine of eleven tests pass; two do not yet |
| | **Assets and compliance** ([spec](spec/03-assets-and-compliance.md)) | | | | |
| 10 | [Asset Condition Review](agents/asset-condition-review/) | For an inspection round, sets out what was found for each asset, the health index under the condition rules, and proposes one action | Workflow, scheduled | Assets and compliance desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |
| 11 | [Reliability Return Preparation](agents/reliability-return-preparation/) | Prepares the quarterly reliability return line by line, SAIDI, SAIFI and CAIDI summed by the system, and lists what the records do not hold | Workflow, scheduled | Assets and compliance desk | Built on a cluster. Not passing: the empty-field test fails |
| 12 | [New Connection Application Check](agents/new-connection-application-check/) | Checks a connection application against the checklist, the transformer's headroom and the premises already connected | Workflow, event-triggered | Assets and compliance desk | Built and passing as a workflow of fixed steps. Not yet started from Automations |

When an agent's folder is written, its name here becomes a link to it and its State becomes "Written. Not yet built on a cluster".

## The desks

| Desk | Agents behind it | Who decides | State |
|---|---|---|---|
| [Outage and field desk](desks/outage-field/) | Outage Triage, Customer Outage Notification, Switching Plan and Permit Review, Post-outage Review, Work Order Enrichment | The control room engineer; the duty manager; the control engineer; the network operations manager; the planner | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Customer care desk](desks/customer-care/) | High Bill Explanation, Meter Read Exception Review, Payment Arrangement Assessment | The care agent; billing staff; the meter data team; the team leader | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |
| [Assets and compliance desk](desks/assets-compliance/) | Asset Condition Review, Reliability Return Preparation, New Connection Application Check | The asset manager; the regulatory manager; the connections engineer | Built and tested against a stand-in agent. Looked at through screenshots at desktop and phone width; not yet looked at by a person, and not yet run against agents on a cluster |

## How an agent reaches a utility's systems

1. **An imported API.** The utility gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the utility's own cluster.
3. **A knowledge source.** Tariffs, service terms, switching rules and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the invented utility in [`demo-utility/`](../demo-utility/README.md) offers the first two routes for the systems that are built, and its [scenario list](../demo-utility/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design of the outage group was written, two public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.
