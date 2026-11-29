# Quillmoor Utilities (invented)

Quillmoor Utilities is invented, and so is every customer, premises, piece of equipment, outage, meter, bill and record in this service. Nothing here describes a real utility, a real network or a real customer.

This is one small service that plays the systems of an electricity, water and gas utility, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real utility keeps separate systems. It is built on the same skeleton as [the invented operator](../demo-operator/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: invented`.

Licence: Apache-2.0.

**Status: work in progress.** All five systems of the [design](../utilities/spec/00-utility-and-rules.md) are written for the first two groups of the [utilities pack](../utilities/README.md): network, outage, assets, meter and customer, for the five outage and field operations agents and the four customer care and billing agents. The inspection rounds, the reliability return and the connection applications come with group 3 of the [build plan](../utilities/BUILD-PLAN.md).

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| network | `/network` | Three zone substations, five 11 kV feeders and the devices on them, 15 distribution transformers with the customers behind each (1,177 in all), the named usage points with their meters and life-support registration, two water supply zones with their mains, one gas pressure area with its governors; for a device, the path to the substation, what it feeds and the customers behind it | 5 |
| outage | `/outage` | Outages with their calls, the control system's device events, the crews sent, the estimates, the notices and phone calls, the restoration steps and the crew's recorded cause; the notice rules NR-1 to NR-6 and templates TPL-U1 to TPL-U4; the post-outage review format; switching plans and the switching rules | 20 (15, and the 5 of the switching plans) |
| assets | `/assets` | The asset register of poles with their condition, the crews with their depot and skills, the materials with the stock at each depot, and the work orders with their asset, crew, materials, switching plan and outage worked out | 8 |
| meter | `/meter` | Meters, one for each usage point of the network model, and their events: last gasp, power restored, power present, and continuous flow for water meters; the readings of each meter and the read exceptions the validation rules raised, in batches | 8 (3, and the 5 of the readings) |
| customer | `/customer` | Customers, accounts on the usage points of the network model, bills with their lines and the reads they were made from, payments, the tariffs and service terms TS-1 to TS-14, payment arrangement requests, the arrangement policy PA-1 to PA-6 and the hardship register, with each bill's comparison and each request's measure against the policy worked out | 14 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The names of things follow the common information model of IEC 61968 and 61970 (substation, feeder, breaker, recloser, fuse, switch, distribution transformer, usage point, meter event, outage, switching plan, work order, crew). The utility is not an implementation of that standard and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The utility has a pinned date and no clock. Every date and time in the data is built from `UTILITY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: customers behind a device, minutes, customer minutes, working days, shortfalls and headroom are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- The network model holds the normal state of each device. A device opened or closed during an outage or for planned work is a record of the outage system.

### Network

- The model is fixed and holds no date. Every other system reads it; none changes it.
- A normally open switch feeds nothing while it is open.
- Customers behind a device are the sum of the customers behind each transformer it feeds.

### Outage

- `get_outage_triage`, `get_outage_notice_case` and `get_outage_timeline` each give one whole case in one call; the figures sit under `added_by_the_utility`.
- The triage groups calls by feeder and names the lowest device each group is fed through; device events are read on that device and its path from 60 minutes before the group's first call (exactly 60 included); earlier outages on the same device within 90 days (exactly 90 included).
- A meter with no event is "cannot be told", never no supply.
- NR-1's last day to send is the latest working day that leaves 4 working days after it, up to and including the day the work starts, with the holidays of Meridia passed over. A notice on the last day is inside the term.
- NR-2: a call exactly 30 minutes after the start is within. NR-3: a move of exactly 60 minutes needs no update.
- Customer minutes interrupted are the sum over the restoration steps of customers back times minutes from the start.
- `send_outage_notices` is a change for a named duty manager, refused with 409 when no draft is saved; it sends nothing real.
- The network model holds only normal states; a device opened or closed in an outage is an outage record.

### Outage: switching plans

- The read of a switching plan measures all eight rules: devices not in the network model (SR-1), isolation points without an earth and earth steps after the permit step (SR-2), the skills of the permit holder's crew in the asset register (SR-3), the closing order against the reverse of the opening order (SR-4), the plan's count of customers off against the model's (SR-5, only exactly equal figures meet it; different figures stand as disagree), the life-support usage points off supply that the plan does not name with a backup (SR-6), a planned outage under the plan that covers the window (SR-7, an outage exactly the length of the window covers it), and the checker against the author and the authorised persons (SR-8).
- The rules cover the electricity network only. A gas or water plan (SWP-8003) gets "rules silent" for every rule, with the system's sentence.
- A plan's steps are records of the outage system. Nothing in a plan, its read or its review changes the network model, which keeps only each device's normal state.
- A review is a draft of eight rows, one per rule, stored in rule order; a rule left out or given twice is refused with 422 and names the rules. No operation approves a plan, issues a permit or operates a device.
- Arrivals: `switching-plan` adds SWP-8051 onwards from three rotating templates. Each names no planned outage yet, so SR-7 is not met and every other rule is met.

### Assets and work

- The asset register holds the poles (PL-3301 to PL-3312). Transformers, switchgear, water mains and gas governors are read from the network model and a meter from the meter system, never copied. An id held nowhere gets the system's sentence that the register holds no such asset, and the work order and the register disagree (WO-9004, PL-3399).
- The read of a work order works out the skills the work needs that the crew lacks, each material's shortfall at the crew's depot (never below 0; stock equal to the need leaves none short), whether the work needs the network made dead and names no switching plan, the earlier work orders on the same asset, and the outage it came from. `points_worked_out` gives each point a standing in the words of the summary's marks.
- WO-9010 (completed meter exchange at UP-4116, MTR-5116 removed, MTR-5199 fitted) gives what the meter system holds for each meter: it keeps MTR-5116 on UP-4116 and holds no MTR-5199, on purpose.
- A summary is a draft; nothing schedules work, assigns a crew or moves stock.
- Arrivals: `work-order` adds WO-9051 onwards from three rotating templates, each with every point ready.

### Meter data

- `get_meter` gives the meter with every event it sent, oldest first, and the usage point from the network model.
- No event from a meter says nothing either way about supply.
- MTR-5116 stays on UP-4116 and MTR-5199 is not held, although work order WO-9010 records the exchange: the disagreement is on purpose for group 2.
- The meters and events only read; the readings part adds the one draft, the review of a read exception batch.

### Customer

- `get_bill_comparison` gives a whole high bill case in one call: the bill before and the bill of the same period a year before (nearest start within 31 days), the change of each charge in USD and percent, the use the estimated bills missed, the split of a period across a change of rate, and the meter's flags read from the meter system (continuous flow days, a read that differs from the bill's). `points_worked_out` gives each point a standing in the words of the marks. A daily average that moved by 15 percent or less, exactly 15 included, is about the same.
- `get_arrangement_request` measures the account against PA-1 to PA-6, each with a standing and a sentence, and works out the options for 6, 12 and 26 fortnightly instalments; the last instalment takes the rounding, the TS-11 fee of USD 10.00 is added to the first where it applies, and the first falls on the date asked when within 14 days, otherwise on the 14th day. A balance of exactly USD 50.00 may be paid by arrangement.
- `search_tariff_sections` matches any word, a plural matches its singular, and lists all fourteen sections when empty. The same texts are documents in `utilities/library/tariffs/`, written by `tools/make_tariff_documents.py` and kept in step by `tests/test_tariff_documents.py`.
- Every bill is made from two reads the meter system holds, priced from its account's tariff section. BIL-5104's closing read (18,402) differs from the meter system's (18,240) on purpose.
- An explanation or an assessment is a draft; nothing changes a bill, gives a credit, agrees an arrangement, waives a fee or disconnects anyone.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn and gives the bill's id as its item id; `arrangement-request` adds PAR-7151 onwards from three rotating templates (exactly USD 50.00 owed; no first date asked; monthly instalments asked).

### Meter reads

- `get_read_exception_batch` gives a whole batch in one call: each exception with the reads before it, the daily average, the use since the read before and since the last actual read with the times the daily average, whether the reads before explain a high read, the work orders on the meter or the usage point, the accounts on the usage point with their move-in and move-out dates, and whether the records disagree.
- High read: more than 3 times the daily average; exactly 3 times is not high. A held-back read is not counted in the daily average.
- MTR-5116 stays on UP-4116 and MTR-5199 is not a meter the meter system holds; the read of RX-6104 is held under MTR-5199 as the reader wrote it, and WO-9010 records the exchange. The three disagree on purpose.
- A review is a draft; nothing accepts, estimates or edits a read or sends anyone. `save_read_exception_review` is the meter system's only POST.
- No arrival: the batch is started by a clock each morning.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `UTILITY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/outage/outages/OUT-7001/triage
curl -H "Authorization: Bearer <key>" http://localhost:8080/network/devices/REC-1211
```

For play on your own laptop only, `UTILITY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../utilities/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `UTILITY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `UTILITY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `UTILITY_TODAY` | The utility date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-utility-state`. |
| `UTILITY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `UTILITY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `UTILITY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/arrangement-request` makes one new item arrive in the customer system and tells every subscriber: `{"message": "...", "event_type": "arrangement-request", "item_id": "...", "system": "customer", "demo_data": true}`.
- `POST /admin/simulate/high-bill-enquiry` makes one new item arrive in the customer system and tells every subscriber: `{"message": "...", "event_type": "high-bill-enquiry", "item_id": "...", "system": "customer", "demo_data": true}`.
- `POST /admin/simulate/outage` makes one new item arrive in the outage system and tells every subscriber: `{"message": "...", "event_type": "outage", "item_id": "...", "system": "outage", "demo_data": true}`.
- `POST /admin/simulate/switching-plan` makes one new item arrive in the outage system and tells every subscriber: `{"message": "...", "event_type": "switching-plan", "item_id": "...", "system": "outage", "demo_data": true}`.
- `POST /admin/simulate/work-order` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "work-order", "item_id": "...", "system": "assets", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the invented bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-utility/main.py` and the settings `UTILITY_API_KEY` and `UTILITY_TODAY`. [The build plan](../utilities/BUILD-PLAN.md) says how the agents are then built and tested.
