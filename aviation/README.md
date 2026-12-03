# Aviation agents

Agents for an airline and the airport that is its home base. Each prepares work for a named person at the airline: a duty manager, an engineer, a claims officer or an accountant. None declares an aircraft serviceable, clears a crew member to fly or pays a claim, and the last line of every reply hands the decision to a named role.

Every agent runs against [`demo-airline`](../demo-airline/), the simulated airline Wrenmoor Airways and its simulated home base, Marlow Reach Airport. Everyone and everything in it is made up.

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
| [Passenger Policy Q&A](agents/passenger-policy-qa/) | Answers a passenger's question from the passenger policy PSP-1 to PSP-30 only, with the section after every statement: answered, partly answered, not in the policy or the policy disagrees | Conversational, answering | A question in chat |
