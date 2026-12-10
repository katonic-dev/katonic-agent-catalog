# AI agents for utilities: 18 examples with tests

Eighteen AI agent examples for an electricity, water and gas utility: outage triage and customer notifications, switching plans and permits, high bill explanations, meter read exceptions, payment arrangements, asset condition, vegetation work and more.

A starter pack: an electricity, water and gas utility can build them on the Katonic platform, and the three desks people use them through. They are specified against one simulated company, Quillmoor Utilities: distribution and retail of electricity, water and gas in the simulated country Meridia.

The simulated utility's systems run with their tests in [demo-utility](../demo-utility/README.md), and the tariff sections are in [library/tariffs](library/tariffs/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

- To build it, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).
- To see what open source was read first, read [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent restores supply, operates a device, issues a permit, sends a notice, changes a bill, agrees an arrangement, disconnects anyone, approves a connection or files a return.

## Four things to know before you read the tables

- **A starter pack, finished.** Eighteen agents, one proven example of each kind of work a utility does, rather than every agent it could use. The banking, retail, insurance and telecom packs show the wider range.
- **A workflow agent is a graph of steps.** In Switching Plan and Permit Review, Outage Triage and High Bill Explanation a model agent reads the case with its own read tools and writes the finding, code checks every quote and figure against what was read, the faults go back to the same agent once, and code saves the draft and writes the reply. The other workflows are still fixed steps with no model step, and are being rebuilt the same way, three at a time. Staff start a workflow from Work Room, Automations with a form, and a clock or an event can start it. Its `workflow/` folder holds the steps and the code.
- **The system does the sums.** Customers behind a device, minutes off supply, customer minutes interrupted, SAIDI and SAIFI, the headroom on a transformer, the last day a notice may go, instalment amounts: these come from the utility's systems as figures. The agent's work is the reading.
- **The systems speak the words of the public standard.** Feeders, breakers, reclosers, fuses, transformers, usage points, meter events, outages, switching plans and work orders use the names of the common information model of IEC 61968 and 61970. The simulated utility is not an implementation of it and claims no conformance.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Outage and field operations** | | | |
| 1 | [Outage Triage](agents/outage-triage/) | Sets out where the calls about an outage sit on the network, the device they are all fed through, the control system's events and the meters' reports, and the customers and life-support customers behind it | Workflow, event-triggered | Outage and field desk |
| 2 | [Customer Outage Notification](agents/customer-outage-notification/) | Lists who must be told about an outage under the notice rules, with the last time each notice may go, and drafts the notices; the duty manager approves before anything is sent | Workflow, event-triggered, with an approval | Outage and field desk |
| 3 | [Switching Plan and Permit Review](agents/switching-plan-review/) | Checks a switching plan rule by rule: isolation points, earths before the permit, the permit holder, restoration order, customers off supply, life-support customers, the second check | Workflow, event-triggered | Outage and field desk |
| 4 | [Post-outage Review](agents/post-outage-review/) | Sets out the timeline of a restored outage, the gaps against the notice rules and the estimates, and drafts the review with the cause only as the crew recorded it | Workflow, API | Outage and field desk |
| 5 | [Work Order Enrichment](agents/work-order-enrichment/) | Gathers a work order's asset and its history, the crew's skills, the materials in stock and the switching plan it needs, and adds a summary for the planner | Workflow, event-triggered | Outage and field desk |
| | **Customer care and billing** | | | |
| 6 | [High Bill Explanation](agents/high-bill-explanation/) | Explains a bill a customer says is too high, change by change against the last bill and the year before, and drafts the letter | Workflow, event-triggered | Customer care desk |
| 7 | [Meter Read Exception Review](agents/meter-read-exception-review/) | Sets out for each read the validation rules held back what the records show, and proposes one action | Workflow, scheduled | Customer care desk |
| 8 | [Payment Arrangement Assessment](agents/payment-arrangement-assessment/) | Checks a request to pay in instalments against the arrangement policy and sets out the options the system works out | Workflow, event-triggered | Customer care desk |
| 9 | [Tariff and Service Q&A](agents/tariff-and-service-qa/) | Answers a question about tariffs, charges and the service terms from the utility's own sections, with the section cited, and says when they are silent or disagree | Conversational, answering | Chat |
| | **Assets and compliance** | | | |
| 10 | [Asset Condition Review](agents/asset-condition-review/) | For an inspection round, sets out what was found for each asset, the health index under the condition rules, and proposes one action | Workflow, scheduled | Assets and compliance desk |
| 11 | [Reliability Return Preparation](agents/reliability-return-preparation/) | Prepares the quarterly reliability return line by line, SAIDI, SAIFI and CAIDI summed by the system, and lists what the records do not hold | Workflow, scheduled | Assets and compliance desk |
| 12 | [New Connection Application Check](agents/new-connection-application-check/) | Checks a connection application against the checklist, the transformer's headroom and the premises already connected | Workflow, event-triggered | Assets and compliance desk |
| | **More workflow agents** | | | |
| 13 | [Vegetation Work Prioritisation](agents/vegetation-work-prioritisation/) | Ranks the spans of a vegetation patrol for cutting from the clearance measured and the tree faults recorded, with the rule for each span | Workflow, event-triggered | Work Room, Automations |
| 14 | [Leak and Loss Review](agents/leak-and-loss-review/) | For a month's water balance, sets each district meter's inflow against the volume billed and lists the districts with loss the records cannot explain | Workflow, event-triggered | Work Room, Automations |
| 15 | [Contractor Permit to Work Check](agents/contractor-permit-to-work-check/) | Sets a contractor's permit request against the isolation and competency records, check by check, and flags each gap | Workflow, event-triggered | Work Room, Automations |
| 16 | [Smart Meter Rollout Exception Review](agents/smart-meter-rollout-exception-review/) | For a weekly rollout batch, groups the failed installations by the cause the installer recorded and lists the revisits needed with what each needs | Workflow, event-triggered | Work Room, Automations |
| 17 | [Disconnection Review](agents/disconnection-review/) | Sets an account proposed for disconnection for arrears against the protection rules, rule by rule, and flags a protected customer | Workflow, event-triggered | Work Room, Automations |
| 18 | [Capital Project Status Report](agents/capital-project-status-report/) | Drafts a capital project's monthly status report: each milestone against its baseline with the slippage in days, and the forecast at completion against the budget | Workflow, API | Work Room, Automations, the project office's reporting |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Outage and field desk](desks/outage-field/) | Outage Triage, Customer Outage Notification, Switching Plan and Permit Review, Post-outage Review, Work Order Enrichment | The control room engineer; the duty manager; the control engineer; the network operations manager; the planner |
| [Customer care desk](desks/customer-care/) | High Bill Explanation, Meter Read Exception Review, Payment Arrangement Assessment | The care agent; billing staff; the meter data team; the team leader |
| [Assets and compliance desk](desks/assets-compliance/) | Asset Condition Review, Reliability Return Preparation, New Connection Application Check | The asset manager; the regulatory manager; the connections engineer |

## How an agent reaches a utility's systems

1. **An imported API.** The utility gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the utility's own cluster.
3. **A knowledge source.** Tariffs, service terms, switching rules and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated utility in [`demo-utility/`](../demo-utility/README.md) offers the first two routes for the systems that are built, and its [scenario list](../demo-utility/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Before the design of the outage group was written, two public repositories were read for ideas, and no code and no sample data was taken: [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) names each, its licence, and what was taken from it as a design.
