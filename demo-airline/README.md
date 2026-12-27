# Wrenmoor Airways (simulated)

Wrenmoor Airways and Marlow Reach Airport, its home base, are simulated, and so is every flight, aircraft, passenger, crew member, booking, claim, bag, defect, turnaround, tenant, invoice, safety report and record in this service. Nothing here describes a real airline, a real airport, a real aircraft type, a real regulator or a real person. No real rule of passenger rights, flight time limitation, dangerous goods or maintenance is reproduced: every rule here is the simulated company's own, with its own figures.

This is one small service that plays the systems of an airline and the airport that is its home base, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real airline keeps separate systems. It is built on the same skeleton as [the simulated health organisation](../demo-health/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the aviation pack](../aviation/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| operations | `/operations` | Operations control: the stations with their slots, curfews and distances, the fleet with its seats and cargo capacity, the flights with their times, status, cause and events, the schedule change requests with their slots, curfews, connections and rotation measured, the cargo bookings with their weight, load, dangerous goods and documents checked, each day's catering uplift measured against the meals ordered, each week's late departures with their delay codes measured against the delay and its events, each day's fuel uplifts reconciled across the litres planned, uplifted and invoiced, the slot series at each slot-coordinated station with their usage this season, the recovery cases of disrupted flights with each option measured, and the cargo enquiries forwarders sent with the cargo tariff, the surcharges and the dangerous goods list | 45 |
| passenger | `/passenger` | The passenger desk: the bookings with their passengers, journeys, rebookings and compensation paid, the compensation and baggage claims with the charter's rules, the bags' tracing records, the open delayed bag files of each station with the next step of the tracing procedure, the bookings of cancelled flights waiting for a new seat with the seats free on later flights, the ledger of payments with the passenger desk's rules PDA-1 to PDA-6, and the passenger policy PSP-1 to PSP-30, searched by any word | 26 |
| crew | `/crew` | Crew management: the crew members, the duty limits DL-1 to DL-3 and the duty records, with each month's duties measured against the limits, and the draft rosters of the months ahead, measured against the same limits before they are published, changed one planned duty at a time and published by a named member of staff, and each crew member's qualifications measured against a window of 60 days | 17 |
| engineering | `/engineering` | Maintenance and safety: the deferred defects of each aircraft with the deferral categories, any extension and any closure, each aircraft's open deferrals measured against their last days, the maintenance programme with each aircraft's hours, cycles and task history measured against the due window, the planned checks with the job cards, stores and directives that make up each work package, the technical log entries checked for the fields each needs, the defects of the last 60 days on each aircraft grouped by system chapter against the repeat rule, the monthly tally of occurrences by event category measured against the alert level of the twelve months before, the ground damage events checked for the steps that follow damage, the new airworthiness directives with their text and the parts installed on the fleet with their serial numbers and modifications, the safety reports with the triage criteria measured from their fixed fields and any filing with the authority, and the rules for extending a deferral, closing a defect and filing a report | 42 |
| airport | `/airport` | The home base: the ground handling service levels SLA-1 to SLA-5 with the handler's monthly records, each month measured against the targets, the turnaround milestones of each departure measured against the standard times, the stands with their size limits and closures and each day's stand plan checked against them, and the terminal's tenants with their leases, meter readings, turnover statements, invoices and credit notes | 19 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `AIRLINE_TODAY`; the right answers are written for `2026-11-30`.
- A day or a week that is not in the calendar, such as `2026-02-30` or `2027-W53`, is not held: it answers 404 with the day or the week as it was sent.
- The system does the sums: minutes of delay, hours of duty and rest, days to a limit, amounts, weights, percentages and differences are returned as figures, each with a sentence where a rule turns on it.
- A value exactly on a limit meets it, and the system's sentence says so.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A draft with a blank author is stored as written by `agent`; one with a row whose item or text is blank is refused with 422, and nothing is saved. No agent holds more than reads and drafts.
- 14 operations change a record, each in the name of a member of staff. They decide a compensation claim, a baggage claim or a schedule change request, pay an accepted claim, void a payment, confirm a rebooking, declare a bag lost, extend a deferral, close a deferred defect, record the filing of a mandatory occurrence with the authority, move a planned duty, publish a roster, move a cargo booking, and issue a credit note to a tenant. They are given to no agent: each is for the person, or for the step of a workflow that comes after a person's approval.
- A change that follows an agent's draft names the version of the saved draft. The rules are measured again on the records as they stand, the system works out the amount, and a decision or a payment is made once. A change a rule forbids is refused with 409, with the rule and the figures, and nothing is changed. Each system lists its rules for changes with one read, and operations with two. The company keeps no register of staff: the caller gives the name and, where a rule limits who may act, the role.
- No operation delays or cancels a flight, clears a crew member to fly, declares an aircraft serviceable, issues an invoice or sends anything outside the service.
- A flight number is the airline's name and a number (`Wrenmoor 101`), a station is an id and a name (`STN-11 Marlow Reach Airport`) and an aircraft is an id and a name (`ACF-301 Kittiwake`): no code of a real register is used.

### Operations

- A flight number is the airline's name and a number; a station and an aircraft are an id and a name. The home base is STN-11 Marlow Reach Airport, with a minimum connection time of 45 minutes and a night curfew from 23:30 to 06:00 (a movement at 06:00 is allowed).
- A flight's cause category is what operations control recorded, or empty when none is recorded. The system never decides a cause.
- A delay code is the airline's own, DC-11 to DC-99; DC-99 is miscellaneous and names no cause. A week is read as YYYY-Www, or as `last` for the week before the company's week; a departure 5 minutes or more late is a delay.
- A fuel uplift is reconciled when the invoice is within 1% of the uplifted litres and the uplift within 5% of the planned litres; exactly the share is within it, and an uplift with a figure not on file cannot be told.
- A slot series is kept when the slots operated, with those not operated for a reason that counts as used, are at least 80% of the slots held so far; exactly 80% keeps it. The day of the week is a number, 1 to 7.
- A recovery option is possible when it misses the curfews at both ends and arrives by the end of the crew's duty, exactly the end within it; a swap also needs the seats and hold, and cancel and rebook a later seat for every passenger.
- A cargo quote charges the higher of the actual and the volume weight (the sides times the pieces over 6,000), up to the next whole kilogram, at the rate of the highest weight break reached; a flight has space when its space free is at least the actual weight, exactly enough being enough.
- `move_cargo_booking` moves a cargo booking to a later flight of the same route with room for it, under CGR-1 to CGR-4, and `decide_schedule_change` records a schedule change request as approved or rejected, under SCR-1 and SCR-2. Each is made in the name of a member of staff on a saved review, is refused with 409 where a rule forbids it, and is given to no agent. The decision files no slot and moves no flight.

### Passenger

- A booking's rebookings are what the rebooking desk recorded. A rebooking onto a flight the operations system does not hold is shown as such, and never treated as a seat.
- A compensation claim's statement is the claimant's own words. No rule reads it: every rule of the charter turns on a field of the booking or the flight.
- A delayed bag file's age counts from the day it was reported. A bag not found is due to be declared lost on day 21, and a file with no day of report cannot be told.
- A waiting booking is placed, in booking order and with its party kept together, on the earliest later flight of the same route within 24 hours that has the seats left; exactly 24 hours is within.
- A decision on a claim is made once, on a saved assessment. The system works the amount out; a claims officer accepts up to USD 750, exactly USD 750 included, and the manager above it.
- An accepted claim is paid once, by someone other than the person who decided it. A payment voided by the claims manager stays in the ledger, and its claim is to be paid again.
- A rebooking is confirmed only onto the flight the rebooking options give, and a bag is declared lost only from day 21 with no scan. Neither tells the passenger.

### Crew

- A month is read as YYYY-MM, or as `last` for the month before the company's month; the read names the month it read. A duty with no end recorded cannot be told, and a value exactly on its limit is at the limit and within it.
- A draft roster is read as YYYY-MM, or as `next` for the month after the company's month. The rest is measured between planned duties of the month, and a planned duty with no end planned cannot be told.
- A planned duty is moved only where the duty and the rest on either side of it stay within the limits, exactly on a limit included, and a published roster is not changed. A roster is published once, when no crew member is over a limit and none cannot be told; a qualification that runs out is a warning and stops nothing (CRR-1 to CRR-4).
- A qualification is valid up to and including its date; it lapses in 60 days when its date falls within 60 days of the review, exactly 60 included, and one with no date recorded cannot be told.

### Engineering

- A deferral on its last day is due and not yet overdue; a deferral with no category cannot be told; a closed deferral is not counted. An extension moves the last day.
- A deferral is extended once, up to and including its last day, by at most half its category's interval (B 1 day, C 5, D 60). A deferred defect is closed with a rectification and a certifying signature, and its job card's parts are taken from stores; with a part short or no job card it stays open.
- Only a safety report to which SRT-3 applies is filed with the authority, once, by the safety manager. A filing after the third day is recorded as late.
- A maintenance task is due when it falls due within 100 flight hours, 100 cycles or 30 days, and overdue once that point has passed; a task with two measures falls due at whichever comes first, and a task with no accomplishment recorded cannot be told.
- A planned check's work package draws in the tasks overdue, due or cannot tell on the due list, the open deferred defects and the directives still open on the aircraft. A part is short when stores hold fewer than the job card needs, and a line with no job card cannot be told.
- A technical log entry needs a defect description and a certifying signature; a rectified one also the rectification and the number of a part replaced, a deferred one a deferral reference the system holds.
- A system chapter is repetitive on an aircraft when three or more defects fall on it within 15 days, first to last; exactly 15 days is within, and defects with no chapter recorded cannot be told.
- A category's alert level is the average of the twelve months before plus two standard deviations; a month's count more than it is above, a count exactly on it is within, and a count not recorded cannot be told.
- A ground damage event needs an inspection by a certifying engineer before release and a safety report by the third day after it, exactly the third day in time; a structural one also a repair reference.
- A directive's serial range includes both ends; a part with the excluding modification embodied is left out; a serial or a modification record not held cannot be told.

### Airport

- A month is read as YYYY-MM, or as `last` for the month before the company's month; the read names the month it read. A figure exactly on its target meets it, compared on the whole counts. A figure the handler has not reported cannot be told.
- A departure is late when off blocks was recorded after the scheduled departure; off blocks exactly at the scheduled time is on time. A late departure's first late milestone is the first recorded after its standard time, and a milestone not recorded before it leaves it untold.
- A stand allocation fits when the aircraft's wingspan is no larger than the stand takes, the stand is open that day, and the turns either side on the same stand are at least 15 minutes away; exactly 15 is enough. A day is read as YYYY-MM-DD, or as `next` for the day after the company date.
- `issue_tenant_credit_note` issues the credit note for one charge of a tenant invoice, under CNA-1 to CNA-3: the system works out the amount, a property accountant issues at most USD 1,000 on one invoice, and above that it needs the property manager. It is made in the name of a member of staff on a saved billing check, is refused with 409 where a rule forbids it, and is given to no agent. The invoice stays as issued.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `AIRLINE_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/operations/flights/LEG-4001
curl -H "Authorization: Bearer <key>" http://localhost:8080/operations/stations
```

For play on your own laptop only, `AIRLINE_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`). `tests/test_agent_folders.py` checks every agent folder in `../aviation/agents` against the service, and the `tests/test_workflow_steps*.py` files run each workflow's code steps against it. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `AIRLINE_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `AIRLINE_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `AIRLINE_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-airline-state`. |
| `AIRLINE_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `AIRLINE_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `AIRLINE_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/baggage-claim` makes one new item arrive in the passenger system and tells every subscriber: `{"message": "...", "event_type": "baggage-claim", "item_id": "...", "system": "passenger", "demo_data": true}`.
- `POST /admin/simulate/cargo-enquiry` makes one new item arrive in the operations system and tells every subscriber: `{"message": "...", "event_type": "cargo-enquiry", "item_id": "...", "system": "operations", "demo_data": true}`.
- `POST /admin/simulate/compensation-claim` makes one new item arrive in the passenger system and tells every subscriber: `{"message": "...", "event_type": "compensation-claim", "item_id": "...", "system": "passenger", "demo_data": true}`.
- `POST /admin/simulate/duty-record` makes one new item arrive in the crew system and tells every subscriber: `{"message": "...", "event_type": "duty-record", "item_id": "...", "system": "crew", "demo_data": true}`.
- `POST /admin/simulate/safety-report` makes one new item arrive in the engineering system and tells every subscriber: `{"message": "...", "event_type": "safety-report", "item_id": "...", "system": "engineering", "demo_data": true}`.
- `POST /admin/simulate/tenant-invoice` makes one new item arrive in the airport system and tells every subscriber: `{"message": "...", "event_type": "tenant-invoice", "item_id": "...", "system": "airport", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.

## Connecting an agent directly

Open `/connect` on the running service; the landing page links to it. Pick the systems and what the agent may do, and the page writes, with the service's own address filled in: a line that checks the address and the key, the servers as a `.mcp.json` project file for an MCP client, the plain facts for any other client, and the three calls that mark a run and show what the agent did. The key is never shown: the file and the lines carry `YOUR_KEY`. The page offers the read-and-draft address first, so an agent joined from it cannot change anything until the full address is picked.

Each tool definition is standard JSON Schema. The OpenAPI document is version 3.0, which writes "more than" its own way (`"exclusiveMinimum": true`), and a model provider refuses a tool list written like that. So the MCP tool list writes the same limit the standard way, and `tests/test_tool_definitions_are_standard.py` checks every tool.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-airline/main.py` and the settings `AIRLINE_API_KEY` and `AIRLINE_TODAY`. [The build guide](../aviation/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
