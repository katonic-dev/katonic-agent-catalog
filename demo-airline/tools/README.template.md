# Wrenmoor Airways (simulated)

Wrenmoor Airways and Marlow Reach Airport, its home base, are simulated, and so is every flight, aircraft, passenger, crew member, booking, claim, bag, defect, turnaround, tenant, invoice, safety report and record in this service. Nothing here describes a real airline, a real airport, a real aircraft type, a real regulator or a real person. No real rule of passenger rights, flight time limitation, dangerous goods or maintenance is reproduced: every rule here is the simulated company's own, with its own figures.

This is one small service that plays the systems of an airline and the airport that is its home base, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real airline keeps separate systems. It is built on the same skeleton as [the simulated health organisation](../demo-health/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

{status}

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
{rows}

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

{things}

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
{events}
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
