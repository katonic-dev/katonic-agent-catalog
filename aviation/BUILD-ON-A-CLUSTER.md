# Building the aviation pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated airline first, then its tool connections, then the twenty-nine workflows and the one chat agent, in the order of the agent table.

The tables are taken from the agent folders and the service itself: after a folder or an operation changes, check them again. Each workflow's own `workflow/README.md` gives its steps one by one; this page gives what is common to all of them.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-airline/requirements-dev.txt`. Run the company's tests once, from `demo-airline`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-airline/SCENARIOS.md), and every workflow's steps against the service.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-airline/main.py` |
| `AIRLINE_API_KEY` | the key, as a secret setting (the person pastes it) |
| `AIRLINE_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/<system>/openapi.json` answers for `operations`, `passenger`, `crew`, `engineering`, `airport`.
- `GET <company>/operations/flights/LEG-4001` with the key gives the flight, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system: authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Wrenmoor demo airline: operations` | 45 |
| `Wrenmoor demo airline: passenger` | 26 |
| `Wrenmoor demo airline: crew` | 17 |
| `Wrenmoor demo airline: engineering` | 42 |
| `Wrenmoor demo airline: airport` | 19 |

14 of these tools change a record in the name of a member of staff: `move_cargo_booking`, `decide_schedule_change`, `decide_compensation_claim`, `decide_baggage_claim`, `pay_passenger_claim`, `void_passenger_payment`, `confirm_rebooking`, `declare_bag_lost`, `change_planned_duty`, `publish_roster`, `grant_deferral_extension`, `close_deferred_defect`, `file_occurrence_report` and `issue_tenant_credit_note`. No agent of the pack holds one. To leave them out of a connection, import `<company>/<system>/openapi.json?effects=read,draft` instead.

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

29 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that holds it is published:

| Tool | Held by |
|---|---|
| `save_disruption_summary` | Flight Disruption Summary |
| `save_compensation_assessment` | Passenger Compensation Eligibility Check |
| `save_baggage_assessment` | Baggage Claim Assessment |
| `save_crew_duty_check` | Crew Duty Time Check |
| `save_deferral_review` | Aircraft Defect Deferral Review |
| `save_service_level_report` | Ground Handling Service Level Report |
| `save_schedule_change_review` | Slot and Schedule Change Review |
| `save_cargo_exception_review` | Cargo Booking Exception Review |
| `save_tenant_billing_check` | Airport Tenant Billing Check |
| `save_safety_report_triage` | Safety Report Triage |
| `save_catering_reconciliation` | Catering Uplift Reconciliation |
| `save_maintenance_due_list` | Aircraft Maintenance Due List |
| `save_turnaround_delay_review` | Turnaround Delay Review |
| `save_roster_rule_check` | Crew Roster Rule Check |
| `save_work_package` | Maintenance Work Package Draft |
| `save_delay_code_review` | Flight Delay Code Review |
| `save_bag_follow_up_list` | Delayed Bag Follow-Up List |
| `save_qualification_expiry_list` | Crew Qualification Expiry List |
| `save_tech_log_completeness_check` | Technical Log Completeness Check |
| `save_repetitive_defect_report` | Repetitive Defect Report |
| `save_fuel_uplift_reconciliation` | Fuel Uplift Reconciliation |
| `save_stand_plan_check` | Stand Allocation Plan Check |
| `save_slot_usage_report` | Slot Usage Report |
| `save_occurrence_trend_report` | Safety Occurrence Trend Report |
| `save_ground_damage_review` | Ground Damage Event Review |
| `save_recovery_options_brief` | Disruption Recovery Options Brief |
| `save_rebooking_options_draft` | Passenger Rebooking Options Draft |
| `save_directive_applicability_pack` | Airworthiness Directive Applicability Pack |
| `save_cargo_quote_draft` | Air Cargo Quote Draft |

No tool that an agent of the pack holds changes a record, so no workflow holds an approval step and no agent needs a "Requires approval" rule.

## Step 4: the 29 workflows

Each workflow is built once, as the seven fixed steps its `workflow/README.md` gives: Request, a Code step that finds the record, a Tool step that reads it, a Code step that checks the read and builds the save, a Tool step that saves the draft (each field its own argument), a Code step that writes the reply, and the Result. The code of each Code step is in the folder's `workflow/` as `code-step-*.py.txt`, word for word. No step is a model step, but in two: Airworthiness Directive Applicability Pack and Air Cargo Quote Draft have nine steps, a Code step that builds the question and one model step on the Reasoning tier, at temperature 0 and with no tools, between the read and the Code step that builds the save. Each gives the model's prompt word for word under "The model's prompt" in its `workflow/README.md`. The canvas each folder holds as `workflow.canvas.yaml` is written from the same steps.

| Workflow | System | Read, then save | Starts by | Form field | Message the Request step receives | Tests |
|---|---|---|---|---|---|---|
| [Flight Disruption Summary](agents/flight-disruption-summary/) | operations | `get_flight_disruption`, `save_disruption_summary` | a call, or by hand | Flight | `Summarise the disruption of flight {{flight_id}}.` | 9 |
| [Passenger Compensation Eligibility Check](agents/passenger-compensation-eligibility-check/) | passenger | `get_compensation_eligibility`, `save_compensation_assessment` | the arrival `compensation-claim`, or by hand | Compensation claim | `Check the eligibility of compensation claim {{claim_id}}.` | 11 |
| [Baggage Claim Assessment](agents/baggage-claim-assessment/) | passenger | `get_baggage_claim_assessment`, `save_baggage_assessment` | the arrival `baggage-claim`, or by hand | Baggage claim | `Assess baggage claim {{claim_id}}.` | 10 |
| [Crew Duty Time Check](agents/crew-duty-time-check/) | crew | `get_crew_duty_check`, `save_crew_duty_check` | a clock (`0 6 2 * *`), or by hand | Month (leave empty for the month before) | `Check the crew duty times for {{month}}.` | 8 |
| [Aircraft Defect Deferral Review](agents/aircraft-defect-deferral-review/) | engineering | `get_deferral_review`, `save_deferral_review` | a call, or by hand | Aircraft | `Review the deferred defects of aircraft {{aircraft_id}}.` | 9 |
| [Ground Handling Service Level Report](agents/ground-handling-service-level-report/) | airport | `get_service_level_report`, `save_service_level_report` | a clock (`0 7 3 * *`), or by hand | Month (leave empty for the month before) | `Report the ground handling service levels for {{month}}.` | 8 |
| [Slot and Schedule Change Review](agents/slot-and-schedule-change-review/) | operations | `get_schedule_change_review`, `save_schedule_change_review` | a call, or by hand | Schedule change request | `Review schedule change {{change_id}}.` | 9 |
| [Cargo Booking Exception Review](agents/cargo-booking-exception-review/) | operations | `get_cargo_exception_review`, `save_cargo_exception_review` | a call, or by hand | Cargo booking | `Review cargo booking {{booking_id}} for exceptions.` | 9 |
| [Airport Tenant Billing Check](agents/airport-tenant-billing-check/) | airport | `get_tenant_billing_check`, `save_tenant_billing_check` | a call, or by hand | Tenant invoice | `Check tenant invoice {{invoice_id}} against the lease.` | 9 |
| [Safety Report Triage](agents/safety-report-triage/) | engineering | `get_safety_report_triage`, `save_safety_report_triage` | the arrival `safety-report`, or by hand | Safety report | `Triage safety report {{report_id}}.` | 10 |
| [Catering Uplift Reconciliation](agents/catering-uplift-reconciliation/) | operations | `get_catering_reconciliation`, `save_catering_reconciliation` | a clock (`30 5 * * *`), or by hand | Day (leave empty for the day before) | `Reconcile the catering uplift for {{day}}.` | 8 |
| [Aircraft Maintenance Due List](agents/aircraft-maintenance-due-list/) | engineering | `get_maintenance_due_list`, `save_maintenance_due_list` | a call, or by hand | Aircraft | `List the maintenance tasks due on aircraft {{aircraft_id}}.` | 9 |
| [Turnaround Delay Review](agents/turnaround-delay-review/) | airport | `get_turnaround_delay_review`, `save_turnaround_delay_review` | a clock (`30 6 * * *`), or by hand | Day (leave empty for the day before) | `Review the turnaround delays for {{day}}.` | 8 |
| [Crew Roster Rule Check](agents/crew-roster-rule-check/) | crew | `get_roster_rule_check`, `save_roster_rule_check` | a clock (`0 6 20 * *`), or by hand | Month (leave empty for the month after) | `Check the draft roster for {{month}}.` | 7 |
| [Maintenance Work Package Draft](agents/maintenance-work-package-draft/) | engineering | `get_work_package_draft`, `save_work_package` | a call, or by hand | Planned check | `Draft the work package for planned check {{check_id}}.` | 8 |
| [Flight Delay Code Review](agents/flight-delay-code-review/) | operations | `get_delay_code_review`, `save_delay_code_review` | a clock (`0 7 * * 1`), or by hand | Week (leave empty for the week before) | `Review the delay codes for {{week}}.` | 7 |
| [Delayed Bag Follow-Up List](agents/delayed-bag-follow-up-list/) | passenger | `get_bag_follow_up_list`, `save_bag_follow_up_list` | a call, or by hand | Station | `List the delayed bags to follow up at station {{station_id}}.` | 8 |
| [Crew Qualification Expiry List](agents/crew-qualification-expiry-list/) | crew | `get_qualification_expiry_list`, `save_qualification_expiry_list` | a call, or by hand | Crew member | `List the qualifications lapsing for crew member {{crew_id}}.` | 9 |
| [Technical Log Completeness Check](agents/technical-log-completeness-check/) | engineering | `get_tech_log_completeness_check`, `save_tech_log_completeness_check` | a clock (`0 7 * * *`), or by hand | Day (leave empty for the day before) | `Check the technical log entries of {{day}}.` | 8 |
| [Repetitive Defect Report](agents/repetitive-defect-report/) | engineering | `get_repetitive_defect_report`, `save_repetitive_defect_report` | a call, or by hand | Aircraft | `Report the repetitive defects on aircraft {{aircraft_id}}.` | 8 |
| [Fuel Uplift Reconciliation](agents/fuel-uplift-reconciliation/) | operations | `get_fuel_uplift_reconciliation`, `save_fuel_uplift_reconciliation` | a clock (`0 7 * * *`), or by hand | Day (leave empty for the day before) | `Reconcile the fuel uplifts of {{day}}.` | 7 |
| [Stand Allocation Plan Check](agents/stand-allocation-plan-check/) | airport | `get_stand_plan_check`, `save_stand_plan_check` | a clock (`0 18 * * *`), or by hand | Day (leave empty for the day after) | `Check the stand plan of {{day}}.` | 7 |
| [Slot Usage Report](agents/slot-usage-report/) | operations | `get_slot_usage_report`, `save_slot_usage_report` | a call, or by hand | Station | `Report the slot usage at station {{station_id}}.` | 7 |
| [Safety Occurrence Trend Report](agents/safety-occurrence-trend-report/) | engineering | `get_occurrence_trend_report`, `save_occurrence_trend_report` | a clock (`0 6 3 * *`), or by hand | Month (leave empty for the month before) | `Report the safety occurrence trend for {{month}}.` | 7 |
| [Ground Damage Event Review](agents/ground-damage-event-review/) | engineering | `get_ground_damage_review`, `save_ground_damage_review` | a clock (`30 6 3 * *`), or by hand | Month (leave empty for the month before) | `Review the ground damage events of {{month}}.` | 7 |
| [Disruption Recovery Options Brief](agents/disruption-recovery-options-brief/) | operations | `get_recovery_options`, `save_recovery_options_brief` | a call, or by hand | Flight | `Brief the recovery options for flight {{flight_id}}.` | 8 |
| [Passenger Rebooking Options Draft](agents/passenger-rebooking-options-draft/) | passenger | `get_rebooking_options`, `save_rebooking_options_draft` | a call, or by hand | Cancelled flight | `Draft the rebooking options for cancelled flight {{flight_id}}.` | 7 |
| [Airworthiness Directive Applicability Pack](agents/airworthiness-directive-applicability-pack/) | engineering | `get_directive_applicability_inputs`, `save_directive_applicability_pack` | by hand | Directive | `Prepare the applicability pack for {{directive_id}}.` | 6 |
| [Air Cargo Quote Draft](agents/air-cargo-quote-draft/) | operations | `get_cargo_quote_inputs`, `save_cargo_quote_draft` | by hand | Cargo enquiry | `Draft a quote for cargo enquiry {{enquiry_id}}.` | 7 |

Things to know:

- **The company is shared, and needs no reset.** A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing. After a run that saves, read the drafts with the operation that lists them (each save has a `list_...` beside it) and record what the newest holds.
- **A form field that may be empty.** Crew Duty Time Check, Ground Handling Service Level Report, Catering Uplift Reconciliation, Turnaround Delay Review, Flight Delay Code Review, Technical Log Completeness Check, Fuel Uplift Reconciliation, Safety Occurrence Trend Report and Ground Damage Event Review start by a clock with the field empty. The first Code step then asks for `last`, which the system reads as the month, the week or the day before the company date, and the read names what it read. Crew Roster Rule Check and Stand Allocation Plan Check do the same with `next`, the month or the day after. What the platform puts into the message for an empty field is not known: record it on the first run.
- **Three workflows start by an arrival.** Point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send `POST <company>/admin/simulate/<kind>` with the kind the table gives. On a cluster the company sends events only to a public `https` address.
- **One real start by a clock.** Start one clock workflow by its schedule, record what started and when, then pause the schedule, and check after every publish that it is still paused.
- **If a step cannot be built as its README says**, do not replace it with a model step, and do not add one to a workflow that has none. Record exactly what happened and stop for the person's decision.

## Step 5: the chat agent

A blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Passenger Policy Q&A](agents/passenger-policy-qa/) | balanced | passenger | `search_passenger_policy`, `get_policy_section` | 15 |

After it passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/passenger-policy](library/passenger-policy/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
