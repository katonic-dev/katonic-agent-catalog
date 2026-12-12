# AI agents for oil, gas and energy: 30 examples with tests

Thirty AI agent examples for an oil, gas and energy company: permit to work review, management of change, production variance and allocation, well test validation, integrity and maintenance backlogs, incident investigation, emissions returns, fuel retail reconciliation and more.

An oil, gas and energy company can build them on the Katonic platform. They are specified against one simulated company, Varrowby Energy. It operates the Tolland Alpha offshore installation and the Tolland Deep field with two partners, holds a share of the Harl North joint venture operated by another company, exports crude through the Brackwater terminal, and runs a network of service stations supplied from the Brackwater depot.

The simulated company's systems run with their tests in [demo-energy](../demo-energy/README.md), and the safety procedures are in [library/procedures](library/procedures/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

Every agent follows one rule: it prepares the work, and a named role decides. No agent authorises a permit, declares a well, a piece of plant or a job safe or fit for service, approves a change, closes a month, pays or disputes a billing, prequalifies a contractor, freezes a scope, files a return, closes an investigation, notifies a regulator, writes off a loss, accepts a cargo, places an order, changes a price, confirms a tier, grants a deferral or accepts a cause of failure. The last line of every reply names who decides.

## Four things to know before you read the table

- **Thirty agents.** The first twelve give one proven example of each kind of work an energy company does. Eighteen more cover the work the first twelve leave open: production and wells, well and pipeline integrity, safety-critical maintenance and its deferrals, safety system overrides, process safety event tiers, methane and produced water, and fuel supply and prices at the stations.
- **Twenty-nine are workflows.** Twenty-five are seven fixed steps: the request, a code step that finds the record's id (or the month) in the message, one read of the company's system, a code step that builds the draft from that read, the save of the draft, a code step that writes the reply, and the result. No step of these is a model step: the system does the measuring and code does the writing. Equipment Failure Cause Draft has one model step, because the records behind a failure are words its technicians wrote: a model picks from closed lists the system gives, with the words each pick rests on, the system measures every pick in a second read, and code writes every row. Each folder holds `workflow.yaml`, the steps under `workflow/` and the generated `workflow.canvas.yaml`.
- **Three workflows are model-led:** Safety System Override Review, Installation Shift Handover and Incident Investigation Summary. In each the system still measures every rule and the rules still give the proposal. A model agent with its own read tools reads the words people wrote (a compensating measure, a shift event, a witness statement), chooses which records to open, and writes its findings with the words quoted. Code holds every quote, id and figure to what was read, a second reading mends a fault once, and a finding can only make the proposal stricter. Each folder holds the model agent's `instructions.md` and a `sample-data/` folder. [The model-led agent](../docs/agent-folder-format.md#the-model-led-agent) gives the form.
- **The system does the sums.** Inspection due dates, allocation shares, budget left, overhead and share of a billing, flared tonnes against the consent, statement time gaps, notification deadlines, entitlement available, wet stock tolerance, well rates against their tests, deferment against the plan, annulus pressures against their limits, meter factor drift, leak repair deadlines, oil in water against the permit and days of tank cover come from the company's systems as figures with a sentence. A value exactly on a limit meets it, and the sentence says so.
- **One agent is conversational.** Safety Procedures Q&A answers from the twenty-four numbered safety procedures only, in one of four answer states, and gives both procedures where two disagree.

## The agents

| # | Agent | What it does | Type and form | Who decides |
|---|---|---|---|---|
| | **Production and wells** | | | |
| 13 | [Daily Production Variance Report](agents/daily-production-variance-report/) | Reads each well's oil for the day against its latest accepted well test, lists the wells off target with the downtime and cause recorded | Workflow, by hand | Production engineer |
| 18 | [Production Deferment Report](agents/production-deferment-report/) | Reads a closed month's production losses with their cause codes against the plan, prepares the deferment by cause, planned against unplanned, each figure traced to its loss record | Workflow, by hand | Production manager |
| 19 | [Well Test Validation](agents/well-test-validation/) | Reads a well test against the test procedure and the well's earlier tests, marks it valid or not valid for allocation with the rule behind each mark | Workflow, by hand | Production engineer |
| 20 | [Well Intervention Candidate List](agents/well-intervention-candidate-list/) | Reads each well's decline against its expected decline, its tests and past interventions with their cost, lists the wells that meet the candidate rules | Workflow, by hand | Production engineer |
| | **Operations** | | | |
| 1 | [Permit to Work Review](agents/permit-to-work-review/) | Reads a permit request against isolations, gas tests, competencies and conflicting work, lists what is missing | Workflow, event-triggered | Area authority |
| 3 | [Management of Change Review](agents/management-of-change-review/) | Reads a change request against the management-of-change procedure, lists the missing reviews and approvals | Workflow, event-triggered | Change authority |
| 14 | [Safety System Override Review](agents/safety-system-override-review/) | Reads an area's register of overrides and inhibits on safety systems, lists each one overdue, unauthorised or without a measure, and reads each compensating measure and reason against the safety function taken out | Model-led workflow, by hand | Area authority |
| 16 | [Installation Shift Handover](agents/installation-shift-handover/) | Reads a shift's live permits, overrides, standing alarms, production and events, opens the records the log's words point at, drafts the handover note with what the incoming supervisor must act on | Model-led workflow, by hand | Incoming supervisor |
| | **Asset integrity** | | | |
| 2 | [Well and Equipment Integrity Check](agents/well-and-equipment-integrity-check/) | Reads an asset's inspection and test records against the integrity programme, lists overdue and failed items | Workflow, by hand | Integrity engineer |
| 7 | [Shutdown Scope Review](agents/shutdown-scope-review/) | Reads the work list for a planned shutdown against the scope rules, lists late additions and items with no justification | Workflow, by hand | Shutdown manager |
| 17 | [Safety-Critical Maintenance Backlog Report](agents/safety-critical-maintenance-backlog-report/) | Reads an installation's open work orders on safety-critical elements at the end of the week, sets out the hours by element group, overdue against deferred | Workflow, by hand | Maintenance manager |
| 21 | [Maintenance Deferral Request Check](agents/maintenance-deferral-request-check/) | Reads a request to defer safety-critical maintenance against the deferral procedure, lists what is missing, a repeat deferral and the signatures due | Workflow, by hand | Technical authority |
| 30 | [Equipment Failure Cause Draft](agents/equipment-failure-cause-draft/) | Reads a failed item's work orders, saved readings and earlier failures against its failure mode library entry, has a model pick the record behind each possible cause, drafts the cause map | Workflow, by hand | Reliability engineer |
| | **Well and pipeline integrity** | | | |
| 22 | [Annulus Pressure Review](agents/annulus-pressure-review/) | Reads each annulus's pressure readings against its allowable pressure and its bleed-downs, lists the annuli over the limit or building up again | Workflow, by hand | Well integrity engineer |
| 23 | [Pipeline Inspection Anomaly Review](agents/pipeline-inspection-anomaly-review/) | Reads an inline inspection run's anomalies against the pipeline's design data and the response rules, lists each as immediate, scheduled or monitor with its due date | Workflow, by hand | Pipeline integrity engineer |
| | **Hydrocarbon accounting** | | | |
| 4 | [Production Allocation Reconciliation](agents/production-allocation-reconciliation/) | Reads metered production against the allocation to wells and partners, lists the differences over tolerance | Workflow, by hand | Hydrocarbon accountant |
| 5 | [Joint Venture Billing Check](agents/joint-venture-billing-check/) | Reads a joint interest billing against the operating agreement and the approved budget, lists charges to query | Workflow, API | Joint venture accountant |
| 11 | [Lifting and Nomination Check](agents/lifting-and-nomination-check/) | Reads a cargo nomination against entitlement and the lifting schedule, lists what does not agree | Workflow, event-triggered | Lifting coordinator |
| 24 | [Field Production Return Preparation](agents/field-production-return-preparation/) | Reads the closed monthly allocation, the field's licence and the flare readings, drafts the monthly production return line by line with each figure's source | Workflow, by hand | Hydrocarbon accountant |
| 25 | [Fiscal Meter Verification Review](agents/fiscal-meter-verification-review/) | Reads a fiscal meter's provings, meter factor history and instrument calibrations, lists a meter out of date, drifting or outside its limits | Workflow, by hand | Measurement engineer |
| | **Health, safety and environment** | | | |
| 6 | [Contractor Prequalification Check](agents/contractor-prequalification-check/) | Reads a contractor's prequalification submission against the requirements, lists what is expired, missing or failed | Workflow, by hand | Contractor HSE adviser |
| 8 | [Emissions Return Preparation](agents/emissions-return-preparation/) | Reads a period's flaring, venting and fuel records, drafts the return with the figures and their sources | Workflow, by hand | Environmental adviser |
| 9 | [Incident Investigation Summary](agents/incident-investigation-summary/) | Reads an incident's report, statements and actions, drafts the investigation summary with what is missing or overdue, where the accounts differ and what no action covers | Model-led workflow, event-triggered | Investigation lead |
| 12 | [Safety Procedures Q&A](agents/safety-procedures-qa/) | Answers a question from the safety procedures only, with the procedure after every statement; says where they are silent or disagree | Conversational, answering | Area authority |
| 26 | [Process Safety Event Classification](agents/process-safety-event-classification/) | Reads a release record's material, quantity, duration and consequences against the tier thresholds, prepares the proposed tier with the threshold each figure meets | Workflow, by hand | Process safety lead |
| 27 | [Methane Leak Repair Follow-Up](agents/methane-leak-repair-follow-up/) | Reads a leak detection survey's leaks with their repair attempts, repairs and re-surveys, lists each leak late or overdue against its deadline | Workflow, by hand | Environmental adviser |
| 28 | [Produced Water Discharge Check](agents/produced-water-discharge-check/) | Reads a closed month's oil-in-water samples and discharge volumes against the permit's limits, lists each sample and monthly average over a limit and each missing sample | Workflow, by hand | Environmental adviser |
| | **Fuel retail** | | | |
| 10 | [Fuel Retail Site Reconciliation](agents/fuel-retail-site-reconciliation/) | Reads a site's week of dips, deliveries and pump sales, lists tanks outside tolerance and deliveries to query | Workflow, API | Area manager |
| 15 | [Fuel Tank Replenishment Proposal](agents/fuel-tank-replenishment-proposal/) | Reads a station's tank dips, sales and booked deliveries, proposes an order for each tank short within 3 days and names a booking that would overfill | Workflow, by hand | Supply planner |
| 29 | [Pump Price Change Check](agents/pump-price-change-check/) | Reads an approved price file and the prices each station's pumps and price sign show, lists every station and grade that differs and since when | Workflow, by hand | Pricing analyst |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Safety procedures, standards and manuals, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-energy/`](../demo-energy/README.md) offers the first two routes, and its [scenario list](../demo-energy/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Varrowby Energy does not exist. Every person, permit, asset, well, partner, billing, cargo, contractor, incident, service station and record of it in this repository is simulated, and is labelled as simulated where it appears. No regulator, field, terminal or company named in this pack is real.
