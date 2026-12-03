# Energy pack

| # | Agent | What it does | Type and form | Who decides |
|---|---|---|---|---|
| 1 | [Permit to Work Review](agents/permit-to-work-review/) | Reads a permit request against isolations, gas tests, competencies and conflicting work, lists what is missing | Workflow, event-triggered | Area authority |
| 2 | [Well and Equipment Integrity Check](agents/well-and-equipment-integrity-check/) | Reads an asset's inspection and test records against the integrity programme, lists overdue and failed items | Workflow, by-hand | Integrity engineer |
| 3 | [Management of Change Review](agents/management-of-change-review/) | Reads a change request against the management-of-change procedure, lists the missing reviews and approvals | Workflow, event-triggered | Change authority |
| 4 | [Production Allocation Reconciliation](agents/production-allocation-reconciliation/) | Reads metered production against the allocation to wells and partners, lists the differences over tolerance | Workflow, by-hand | Hydrocarbon accountant |
| 5 | [Joint Venture Billing Check](agents/joint-venture-billing-check/) | Reads a joint interest billing against the operating agreement and the approved budget, lists charges to query | Workflow, API | Joint venture accountant |
| 6 | [Contractor Prequalification Check](agents/contractor-prequalification-check/) | Reads a contractor's prequalification submission against the requirements, lists what is expired, missing or failed | Workflow, by-hand | Contractor hse adviser |
| 7 | [Shutdown Scope Review](agents/shutdown-scope-review/) | Reads the work list for a planned shutdown against the scope rules, lists late additions and items with no justification | Workflow, by-hand | Shutdown manager |
| 8 | [Emissions Return Preparation](agents/emissions-return-preparation/) | Reads a period's flaring, venting and fuel records, drafts the return with the figures and their sources | Workflow, by-hand | Environmental adviser |
| 9 | [Incident Investigation Summary](agents/incident-investigation-summary/) | Reads an incident's report, statements and actions, drafts the investigation summary with what is missing or overdue | Workflow, event-triggered | Investigation lead |
| 10 | [Fuel Retail Site Reconciliation](agents/fuel-retail-site-reconciliation/) | Reads a site's week of dips, deliveries and pump sales, lists tanks outside tolerance and deliveries to query | Workflow, API | Area manager |
| 11 | [Lifting and Nomination Check](agents/lifting-and-nomination-check/) | Reads a cargo nomination against entitlement and the lifting schedule, lists what does not agree | Workflow, event-triggered | Lifting coordinator |
| 12 | [Safety Procedures Q&A](agents/safety-procedures-qa/) | Answers a question from the safety procedures only, with the procedure after every statement; says where they are silent or disagree | Conversational, answering | Area authority |
