# Wrenmoor Airways (simulated)

Wrenmoor Airways and Marlow Reach Airport, its home base, are simulated, and so is every flight, aircraft, passenger, crew member, booking, claim, bag, defect, turnaround, tenant, invoice, safety report and record in this service. Nothing here describes a real airline, a real airport, a real aircraft type, a real regulator or a real person. No real rule of passenger rights, flight time limitation, dangerous goods or maintenance is reproduced: every rule here is the simulated company's own, with its own figures.

This is one small service that plays the systems of an airline and the airport that is its home base, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real airline keeps separate systems. It is built on the same skeleton as [the simulated health organisation](../demo-health/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the aviation pack](../aviation/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| operations | `/operations` | Operations control: the stations with their slots, curfews and distances, the fleet with its seats and cargo capacity, the flights with their times, status, cause and events, the schedule change requests with their slots, curfews, connections and rotation measured, the cargo bookings with their weight, load, dangerous goods and documents checked, and each day's catering uplift measured against the meals ordered | 20 |
| passenger | `/passenger` | The passenger desk: the bookings with their passengers, journeys, rebookings and compensation paid, the compensation and baggage claims with the charter's rules, the bags' tracing records, and the passenger policy PSP-1 to PSP-30, searched by any word | 10 |
| crew | `/crew` | Crew management: the crew members, the duty limits DL-1 to DL-3 and the duty records, with each month's duties measured against the limits | 6 |
| engineering | `/engineering` | Maintenance and safety: the deferred defects of each aircraft with the deferral categories and any extension, each aircraft's open deferrals measured against their last days, and the safety reports with the triage criteria measured from their fixed fields | 8 |
| airport | `/airport` | The home base: the ground handling service levels SLA-1 to SLA-5 with the handler's monthly records, each month measured against the targets, and the terminal's tenants with their leases, meter readings, turnover statements and invoices | 8 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `AIRLINE_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: minutes of delay, hours of duty and rest, days to a limit, amounts, weights, percentages and differences are returned as figures, each with a sentence where a rule turns on it.
- A value exactly on a limit meets it, and the system's sentence says so.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. No operation delays, cancels or rebooks a flight, pays a claim, clears a crew member to fly, declares an aircraft serviceable, issues an invoice or files a report.
- A flight number is the airline's name and a number (`Wrenmoor 101`), a station is an id and a name (`STN-11 Marlow Reach Airport`) and an aircraft is an id and a name (`ACF-301 Kittiwake`): no code of a real register is used.

### Operations

- A flight number is the airline's name and a number; a station and an aircraft are an id and a name. The home base is STN-11 Marlow Reach Airport, with a minimum connection time of 45 minutes and a night curfew from 23:30 to 06:00 (a movement at 06:00 is allowed).
- A flight's cause category is what operations control recorded, or empty when none is recorded. The system never decides a cause.

### Passenger

- A booking's rebookings are what the rebooking desk recorded. A rebooking onto a flight the operations system does not hold is shown as such, and never treated as a seat.
- A compensation claim's statement is the claimant's own words. No rule reads it: every rule of the charter turns on a field of the booking or the flight.

### Crew

- A month is read as YYYY-MM, or as `last` for the month before the company's month; the read names the month it read. A duty with no end recorded cannot be told, and a value exactly on its limit is at the limit and within it.

### Engineering

- A deferral on its last day is due and not yet overdue; a deferral with no category cannot be told; a closed deferral is not counted. The maintenance controller's extension moves the last day.

### Airport

- A month is read as YYYY-MM, or as `last` for the month before the company's month; the read names the month it read. A figure exactly on its target meets it, compared on the whole counts. A figure the handler has not reported cannot be told.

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
- `POST /admin/simulate/compensation-claim` makes one new item arrive in the passenger system and tells every subscriber: `{"message": "...", "event_type": "compensation-claim", "item_id": "...", "system": "passenger", "demo_data": true}`.
- `POST /admin/simulate/safety-report` makes one new item arrive in the engineering system and tells every subscriber: `{"message": "...", "event_type": "safety-report", "item_id": "...", "system": "engineering", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-airline/main.py` and the settings `AIRLINE_API_KEY` and `AIRLINE_TODAY`. [The build guide](../aviation/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
