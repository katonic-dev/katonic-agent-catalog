# Aviation pack

Twelve agents an airline and the airport that is its home base can build on the Katonic platform. They are specified against one simulated company, Wrenmoor Airways, and its simulated home base, Marlow Reach Airport, in the simulated country Meridia. It flies to five stations, keeps a fleet of six aircraft, carries passengers, bags and cargo, rosters its crews, defers and rectifies defects, takes safety reports, buys ground handling and catering, and lets space in its terminal to tenants.

The simulated company's systems run with their tests in [demo-airline](../demo-airline/README.md), and the passenger policy is in [library/passenger-policy](library/passenger-policy/README.md) as documents for a knowledge source. To build the pack, read [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md).

Every agent follows one rule: it prepares the work, and a named person decides. No agent declares an aircraft serviceable, clears a crew member to fly or pays a claim, and none rebooks a passenger, moves a flight, files a slot, offloads cargo, bills a tenant, credits a supplier or files a report with an authority. The last line of every workflow's reply hands the decision to a named role.

## Three things to know before you read the table

- **A workflow of fixed steps.** Eleven agents are workflows built once as seven fixed steps: a Code step finds the record in the message, a Tool step reads it, a Code step checks the read, a Tool step saves a draft, a Code step writes the reply. No step is a model step, so the same case gives the same reply every time. Each folder's `workflow/README.md` gives the steps and its `workflow/` folder holds their code.
- **The system does the sums.** Minutes late, hours of duty and rest, days to a limit, loads against capacity, percentages against a target, amounts against a lease: these come from the company's systems as figures, each with a sentence. A value exactly on a limit meets it, and the system's sentence says so.
- **Every save is a draft.** A save keeps the draft with its author, a time and a version number, and changes nothing else.

## The agents

| Agent | What it does | Form | Started by |
|---|---|---|---|
| [Flight Disruption Summary](agents/flight-disruption-summary/) | Summarises one disrupted flight: its status, cause and events, and each group of its passengers marked rebooked, partly rebooked, not rebooked, connection holds, no action needed or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Passenger Compensation Eligibility Check](agents/passenger-compensation-eligibility-check/) | Checks one compensation claim against the rules CE-1 to CE-6 of the passenger charter, each marked met, not met, cannot tell or does not apply, with the amount by distance when every rule is met | Workflow of fixed steps | A claim received, or by hand |
| [Baggage Claim Assessment](agents/baggage-claim-assessment/) | Assesses one baggage claim against the rules BG-1 to BG-5 of the passenger charter, with the bag's tracing record: on the booking, agrees with tracing, reported in time, receipts, within the limit | Workflow of fixed steps | A claim received, or by hand |
| [Crew Duty Time Check](agents/crew-duty-time-check/) | Checks one month's crew duties against the duty limits DL-1 to DL-3: one row for each crew member, marked within limits, at the limit, over a limit or cannot tell | Workflow of fixed steps | The clock each month, or by hand |
| [Aircraft Defect Deferral Review](agents/aircraft-defect-deferral-review/) | Reviews the open deferred defects of one aircraft against their last days: each marked within limit, due, overdue or cannot tell, with any extension | Workflow of fixed steps | A call, or by hand |
| [Ground Handling Service Level Report](agents/ground-handling-service-level-report/) | Measures one month of ground handling at the home base against the service levels SLA-1 to SLA-5: one row for each, marked met target, below target or cannot tell | Workflow of fixed steps | The clock each month, or by hand |
| [Slot and Schedule Change Review](agents/slot-and-schedule-change-review/) | Reviews one schedule change request against its six constraints (the slots, the curfews, the connections at the home base and the aircraft rotation): each kept, broken, cannot tell or does not apply | Workflow of fixed steps | A call, or by hand |
| [Cargo Booking Exception Review](agents/cargo-booking-exception-review/) | Reviews one cargo booking against four checks (its weight, the load on the flight against the cargo capacity, dangerous goods and documents): each clear, exception, cannot tell or does not apply | Workflow of fixed steps | A call, or by hand |
| [Airport Tenant Billing Check](agents/airport-tenant-billing-check/) | Checks one tenant invoice of the home base's terminal line by line against the lease, the meter reading and the turnover statement: each line agrees, differs, cannot tell or not in the lease | Workflow of fixed steps | A call, or by hand |
| [Safety Report Triage](agents/safety-report-triage/) | Triages one safety report against the criteria SRT-1 to SRT-3 (accident, serious incident, mandatory occurrence) from its fixed fields only: each applies, does not apply or cannot tell, with the day to report by | Workflow of fixed steps | A safety report that is received, or by hand |
| [Catering Uplift Reconciliation](agents/catering-uplift-reconciliation/) | Reconciles one day's catering uplift from the home base: for each departure, the meals loaded against the meals ordered, marked matches, over-loaded, short-loaded or cannot tell | Workflow of fixed steps | The clock each day, or by hand |
| [Aircraft Maintenance Due List](agents/aircraft-maintenance-due-list/) | Lists the programme tasks of one aircraft against the window of 100 flight hours, 100 cycles or 30 days, overdue first: each overdue, due, not due or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Turnaround Delay Review](agents/turnaround-delay-review/) | Reviews one day's departures from the home base against the standard turnaround times: each on time, late with the first milestone that ran late, or cannot tell | Workflow of fixed steps | The clock each day, or by hand |
| [Crew Roster Rule Check](agents/crew-roster-rule-check/) | Checks one month's draft roster against the duty limits DL-1 to DL-3 before it is published: one row for each crew member, marked within limits, at the limit, over a limit or cannot tell | Workflow of fixed steps | The clock each month, or by hand |
| [Maintenance Work Package Draft](agents/maintenance-work-package-draft/) | Drafts the work package of one planned check: the due tasks, open deferred defects and open directives of the aircraft, grouped by zone, each ready, parts short or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Flight Delay Code Review](agents/flight-delay-code-review/) | Reviews one week's delay codes: each departure 5 minutes or more late marked coded, no code, miscellaneous code or disagrees with its events, with the minutes by cause and by station | Workflow of fixed steps | The clock each week, or by hand |
| [Delayed Bag Follow-Up List](agents/delayed-bag-follow-up-list/) | Lists one station's open delayed bag files, oldest first, with each bag's last scan and the next step of the tracing procedure: to forward, in tracing, due to declare lost or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Crew Qualification Expiry List](agents/crew-qualification-expiry-list/) | Lists one crew member's qualifications against a window of 60 days, with the planned duties after each lapses: current, lapses in 60 days, lapsed or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Technical Log Completeness Check](agents/technical-log-completeness-check/) | Checks one day's technical log entries for the fields each needs: each complete, incomplete with every missing field named, or cannot tell | Workflow of fixed steps | The clock each day, or by hand |
| [Repetitive Defect Report](agents/repetitive-defect-report/) | Groups one aircraft's defects of the last 60 days by system chapter against the rule of three within 15 days, repetitive first: each repetitive, not repetitive or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Fuel Uplift Reconciliation](agents/fuel-uplift-reconciliation/) | Reconciles one day's fuel uplifts across the litres planned, uplifted and invoiced: each reconciled, invoice differs, differs from plan or cannot tell | Workflow of fixed steps | The clock each day, or by hand |
| [Stand Allocation Plan Check](agents/stand-allocation-plan-check/) | Checks one day's stand plan at the home base against each stand's size, any closure and 15 minutes between turns: each fits, does not fit, too close or cannot tell | Workflow of fixed steps | The clock each evening, or by hand |
| [Slot Usage Report](agents/slot-usage-report/) | Measures one slot-coordinated station's slot series this season against the 80% that keeps each, at risk first: each kept, at risk or cannot tell | Workflow of fixed steps | A call, or by hand |
| [Safety Occurrence Trend Report](agents/safety-occurrence-trend-report/) | Measures one month's safety occurrences by event category against the alert level of the twelve months before: each above the alert level, within or cannot tell | Workflow of fixed steps | The clock each month, or by hand |
| [Ground Damage Event Review](agents/ground-damage-event-review/) | Checks one month's ground damage events for the inspection, safety report and repair each needs: each in order, steps missing, released before inspection or cannot tell | Workflow of fixed steps | The clock each month, or by hand |
| [Passenger Policy Q&A](agents/passenger-policy-qa/) | Answers a passenger's question from the passenger policy PSP-1 to PSP-30 only, with the section after every statement: answered, partly answered, not in the policy or the policy disagrees | Conversational, answering | A question in chat |

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server**, running inside the company's own cluster.
3. **A knowledge source.** The passenger policy, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-airline/`](../demo-airline/README.md) offers the first two routes, and its [scenario list](../demo-airline/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Wrenmoor Airways and Marlow Reach Airport do not exist. Every flight, aircraft, passenger, crew member, booking, claim, bag, defect, safety report, tenant, invoice and record of them in this repository is simulated, and is labelled as simulated where it appears. No real airline, airport, aircraft type, regulator or rule of passenger rights, flight time limitation, dangerous goods or maintenance is reproduced: every rule here is the simulated company's own, with its own figures.
