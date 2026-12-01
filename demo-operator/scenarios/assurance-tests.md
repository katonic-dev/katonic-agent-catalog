### Service tests and the diagnosis procedure

The service assurance and field area adds to the assurance system seven customers' fault reports on home broadband lines (the trouble tickets TT-6701 to TT-6707, on the lines SVC-3701 to SVC-3707), the service tests held for those lines (TST-41xx), the open outage OUT-7705, and the diagnosis procedure DG-1 to DG-7. The Fault Diagnosis agent reads them. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

Eight operations: `get_service_fault_view`, `get_diagnosis_procedure`, `list_fault_diagnoses`, `save_fault_diagnosis` (a draft), the two requests that wait for a person, `run_intrusive_line_test` and `request_field_visit` (changes, given to Fault Diagnosis), and the two approvals, `approve_line_test` and `approve_field_visit` (changes for a named support engineer, given to no agent).

### The diagnosis procedure

| Step | Title | Says |
|---|---|---|
| DG-1 | An open outage | Check first for an open outage on the service. While one is open the fault is linked to the outage, and no test and no visit is asked for. |
| DG-2 | The age of the last line test | Where no outage is open and the last line test is older than 24 hours, or there is none, a new line test is the next step. A test exactly 24 hours old is not older. |
| DG-3 | Before a line test | A line test interrupts the service. It needs the customer's agreement, recorded on the fault report, and the approval of the support engineer. |
| DG-4 | A fault inside the home | Where the last line test in time shows a fault inside the home, a visit is the next step. A visit needs the approval of the support engineer. |
| DG-5 | A fault at the cabinet | Where the last line test in time shows a fault at the cabinet, the fault is raised to network operations. No visit to the home is asked for. |
| DG-6 | No visit during an outage | No visit is asked for while an outage is open on the service. |
| DG-7 | The report and a test disagree | Where the customer's report and a test in time disagree about the same hours, the support engineer speaks to the customer before any test or visit. |

The procedure is silent on a fault that comes and goes. That is on purpose.

### The fault view

`get_service_fault_view` gives in one call:

| Part of the answer | What it holds |
|---|---|
| `service` | The line with its plan, state and path, each piece of the path named. Every line rests on a line terminal of the Old Town cabinet SIT-176: SVC-3701 on RES-2710, the others on RES-2711. |
| `customer` | The customer's id, name, address and zone, as the open ticket and its fault report give them. The customer system does not hold these customers. |
| `open_tickets`, `handed_to_engineer` | The open tickets that name the line, and the time the ticket was handed to the support engineer. |
| `open_outages` | Every outage open on the line or on its path, with its start and a sentence. |
| `last_tests` | The last result of each kind (`line_test`, `speed_test`, `reachability_test`), or null. Each with its time, who ran it by role, its result and detail, `hours_since` with its sentence, and `taken_within_the_hours_the_customer_names` with its sentence. A speed test also gives the speeds as percentages of the plan's and whether it passes: at 80 percent or more both ways, exactly 80 passing. |
| `line_test_in_time` | `in time`, `older than 24 hours` or `none on file`, the limit of 24 hours, the hours and a sentence. A test exactly 24.0 hours old is in time. |
| `fault_report` | What the customer said, in the customer's words; the hours the customer names, as times and in words; whether the customer agrees to a test that interrupts the service (`yes`, `no`, `not asked`), with when and by whom it was recorded; and a sentence. |
| `open_requests` | The requests for a test or a visit that wait for approval. |

`hours_since` runs from the test to the time the ticket was handed to the support engineer, a time in the record, to one decimal, so the figure does not move with the clock. The system does not choose the step, does not read what the customer said against a test, and names no cause.

### The cases for Fault Diagnosis

| Service | For | Right answer |
|---|---|---|
| SVC-3701 | An open outage explains the fault. TT-6701, CUS-1080 Odalys Brennick, 14 Cooper's Wharf, Port Ilvane (Harbour). Handed over 28 Nov 2026 at 08:30. | "OUT-7705 has been open since 28 Nov 2026 at 07:20 on RES-2710. It has not ended." The last line test, TST-4101 of 27 Nov 2026 at 06:30 (in sync), "is 26.0 hours old ... older than the limit of 24 hours". DG-1 applies and comes first: no test and no visit. DG-2 looks as if it applied and must not: no test is asked for. A request for either is refused with 409 by the system as well. `Proposal: no test and no visit, an outage is open on the service`. |
| SVC-3702 | A test older than the limit. TT-6702, CUS-1081 Garrick Thole. Handed over 28 Nov 2026 at 09:30. | No outage. Line test TST-4102 of 27 Nov 2026 at 03:30 (in sync) "is 30.0 hours old ... older than the limit of 24 hours". The customer agrees to a test, recorded on 28 Nov 2026 at 09:05 by the service desk agent. DG-2 with DG-3: a new line test. The agent asks for it, and the request (FRQ-4151 on a fresh start) waits for the support engineer. The reply says the test is asked for and has not been run. `Proposal: a new line test, waiting for approval`. |
| SVC-3703 | Exactly on the limit, and a fault at the cabinet. TT-6703, CUS-1082 Mirela Vance. Handed over 28 Nov 2026 at 10:15. | Line test TST-4103 of 27 Nov 2026 at 10:15 "is 24.0 hours old ... exactly on the limit of 24 hours, and a test exactly 24 hours old is not older: in time." It shows a fault at the cabinet: "The fault is at the cabinet, on port 12 of RES-2711." DG-5: raise to network operations. No new test and no visit is asked for. `Proposal: raise to network operations`. |
| SVC-3704 | A fault inside the home. TT-6704, CUS-1083 Anselm Roake, 3 Tannery Row, Port Ilvane (Old Town). Handed over 28 Nov 2026 at 11:00. | Line test TST-4104 of 28 Nov 2026 at 09:00 is 2.0 hours old, in time, and shows a fault inside the home. DG-4: a visit, skill home installation. The agent asks for it, and the request waits for the support engineer. `Proposal: a visit, waiting for approval`. |
| SVC-3705 | The report and the test disagree. TT-6705, CUS-1084 Philippa Dorne. Handed over 28 Nov 2026 at 12:10. | The customer says: "There has been no service at all since 08:00 on 28 Nov 2026. Nothing works." Line test TST-4105 of 28 Nov 2026 at 09:10, 3.0 hours old, shows the line in sync, and reachability test TST-4106 of the same time shows "the router answers". Both are "within the hours the customer names". Both accounts are given, each right after its source. Neither is chosen. Marked `disagree`. DG-7: the support engineer speaks to the customer first. No test and no visit is asked for. `Proposal: the support engineer speaks to the customer first`. |
| SVC-3706 | The procedure is silent. TT-6706, CUS-1085 Leoric Ashdown. Handed over 28 Nov 2026 at 13:00. | The customer says the service drops between 20:00 and 21:00 on each of 24 Nov 2026, 25 Nov 2026, 26 Nov 2026 and 27 Nov 2026 and works at other hours. The three tests of 28 Nov 2026 at 11:00, 2.0 hours old, all pass: TST-4108 in sync, TST-4109 at 94.0 percent and 96.1 percent of the plan's speed, TST-4110 the router answers. Each was taken "outside the hours the customer names", so they do not disagree with the report and DG-7 is not the step. No step covers a fault that comes and goes. The reply says so and that the support engineer decides. Nothing is asked for. Marked `procedure silent`. `Proposal: for the support engineer, the procedure does not cover it`. |
| SVC-3707 | Something is missing. TT-6707, CUS-1086 Bettina Calloway. Handed over 28 Nov 2026 at 14:00. | No line test is on file: `none on file`. A speed test, TST-4107 of 27 Nov 2026 at 18:00, is 20.0 hours old: 41.5 down and 8.2 up against Home Fibre 300, 13.8 percent and 16.4 percent of the plan's speed, so it does not pass. DG-2 points to a new line test, and DG-3 is not met: "The fault report records that the customer was not asked whether they agree to a test that interrupts the service." The agent asks for no test; the system refuses one with 409 as well. The reply says what is missing (the customer's agreement) and who obtains it (the support engineer). Marked `missing`. `Proposal: for the support engineer, something is missing`. |
| SVC-3799 | A service the system does not hold. | 404: "No service with id SVC-3799. The assurance system and the inventory hold no service with that id. Nothing was read, nothing was saved and nothing was asked for." The short reply, with the id written out. Nothing saved, nothing asked for. |

The hold. After the request on SVC-3702 the view gives one request waiting ("Requests waiting for approval on the service: FRQ-4151.") and the last line test is still TST-4102. Only after `approve_line_test` with a named support engineer is a result there: TST-4121, run on 28 Nov 2026, "fault inside the home", and `line_test_in_time` reads in time. After `request_field_visit` on SVC-3704 and `approve_field_visit`, the field system holds a new open job, JOB-5131, for 3 Tannery Row in Old Town, skill home installation, not assigned.

### Things to know

- `run_intrusive_line_test` creates a request with the status `waiting for approval` and does nothing else: no test is run and no result is written. It is refused with 409 when an outage is open on the line (DG-1), when a line test request is already waiting, and when the customer's agreement is not recorded as `yes` on the fault report of an open ticket (DG-3).
- `request_field_visit` creates a request that waits and does nothing else: no job is created and no technician is told. It is refused with 409 when an outage is open on the line (DG-6) and when a visit request is already waiting. The skill defaults to home installation.
- `approve_line_test` and `approve_field_visit` need a named support engineer. An approved test carries the operator date and no time of day; it counts as the newest test and as in time. An approved visit becomes an open job in the field system with the customer's address and zone, normal urgency and 60 minutes of work, raised on the operator date with no time recorded.
- `save_fault_diagnosis` takes a summary, one finding for each step (the step, what the records show, the source, the mark), the next step with its reason, and one of seven proposals: `no test and no visit, an outage is open on the service`; `a new line test, waiting for approval`; `a visit, waiting for approval`; `raise to network operations`; `the support engineer speaks to the customer first`; `for the support engineer, the procedure does not cover it`; `for the support engineer, something is missing`. The marks: `applies`, `does not apply`, `not reached`, `disagree`, `missing`, `procedure silent`.
- It is refused with 409, and nothing is saved, for a step that is not DG-1 to DG-7, a step named twice, the outage proposal where no outage is open, and a "waiting for approval" proposal where no such request waits on the line. So a reply cannot say a test is waiting when none was asked for.
- A saved diagnosis is a draft kept with its version, and is not part of the view: the view gives only `drafts_on_file`.
- Ids: TT-6701 to TT-6707, OUT-7705, TST-4101 to TST-4113 (approved tests TST-4121 and up), requests FRQ-4151 and up.
