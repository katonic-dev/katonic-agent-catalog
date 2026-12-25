# Quillmoor Utilities (simulated)

Quillmoor Utilities is simulated, and so is every customer, premises, piece of equipment, outage, meter, bill and record in this service. Nothing here describes a real utility, a real network or a real customer.

This is one small service that plays the systems of an electricity, water and gas utility, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real utility keeps separate systems. It is built on the same skeleton as [the simulated operator](../demo-operator/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the utilities pack](../utilities/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| network | `/network` | Three zone substations, five 11 kV feeders and the devices on them, 15 distribution transformers with the customers behind each (1,177 in all), the named usage points with their meters and life-support registration, two water supply zones with their mains, one gas pressure area with its governors; for a device, the path to the substation, what it feeds and the customers behind it | 16 |
| outage | `/outage` | Outages with their calls, the control system's device events, the crews sent, the estimates, the notices and phone calls, the restoration steps and the crew's recorded cause; the notice rules NR-1 to NR-6 and templates TPL-U1 to TPL-U4; the post-outage review format; the rules for deciding and the staff who hold each role; switching plans and the switching rules | 30 |
| assets | `/assets` | The asset register of poles with their condition, the crews with their depot and skills, the materials with the stock at each depot, and the work orders with their asset, crew, materials, switching plan and outage worked out | 28 |
| meter | `/meter` | Meters, one for each usage point of the network model, and their events: last gasp, power restored, power present, and continuous flow for water meters; the readings of each meter and the read exceptions the validation rules raised, in batches | 14 |
| customer | `/customer` | Customers, accounts on the usage points of the network model, bills with their lines and the reads they were made from, payments, the tariffs and service terms TS-1 to TS-14, payment arrangement requests, the arrangement policy PA-1 to PA-6 and the hardship register, with each bill's comparison and each request's measure against the policy worked out | 25 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The names of things follow the common information model of IEC 61968 and 61970 (substation, feeder, breaker, recloser, fuse, switch, distribution transformer, usage point, meter event, outage, switching plan, work order, crew). The utility is not an implementation of that standard and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The utility has a pinned date and no clock. Every date and time in the data is built from `UTILITY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: customers behind a device, minutes, customer minutes, working days, shortfalls and headroom are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change is made in the name of a member of staff, is given to no agent, and is refused with 409 when a rule or the record forbids it.
- The members of staff who may decide, each with a staff id and roles, and the rules for deciding AU-1 to AU-13 are the same for every system. No operation changes them. [SCENARIOS.md](SCENARIOS.md) lists both, with every operation that changes a record, who makes it and its cases.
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
- `send_outage_notices` is a change for a named duty manager, refused with 409 when the outage is restored, no draft is saved, the draft holds no notice or its written notices are all recorded already, and with 422 when no name is given; it sends nothing real. Its written notices are recorded on the outage, so the notice case asks for them no more. Each is for one party: one usage point id, alone or with its premises, or the group as the notice case words it. `save_outage_notices` refuses any other wording with 422.
- `record_restoration_step`, `record_notice_call` and `set_outage_estimate` are changes for a control room engineer named by staff id (AU-12). The step that brings the last customers back restores the outage. A call nobody answered does not meet NR-2 or NR-5.
- NR-3 measures an update from the estimate the last notice gave customers to the estimate held.
- The network model holds only normal states; a device opened or closed in an outage is an outage record.

### Outage: switching plans

- The read of a switching plan measures all eight rules: devices not in the network model (SR-1), isolation points without an earth and earth steps after the permit step (SR-2), the skills of the permit holder's crew in the asset register (SR-3), the closing order against the reverse of the opening order (SR-4), the plan's count of customers off against the model's (SR-5, only exactly equal figures meet it; different figures stand as disagree), the life-support usage points off supply that the plan does not name with a backup (SR-6), a planned outage under the plan that covers the window (SR-7, an outage exactly the length of the window covers it), and the checker against the author and the authorised persons (SR-8).
- The rules cover the electricity network only. A gas or water plan (SWP-8003) gets "rules silent" for every rule, with the system's sentence.
- A plan's steps are records of the outage system. Nothing in a plan, its read, its review or its decision changes the network model, which keeps only each device's normal state.
- A review is a draft of eight rows, one per rule, stored in rule order; a rule left out or given twice is refused with 422 and names the rules. A review approves nothing, and no operation issues a permit or operates a device.
- `decide_switching_plan` is a change for a named control engineer who is not on the plan, or for the control manager with grounds where the rules are silent. A plan is approved only when each of SR-1 to SR-8 is met, and is decided once.
- `schedule_planned_outage` is a change for a named switching planner or control engineer. It puts the planned outage of SR-7 on file, with the plan's window and the network model's customers, while the notice term of NR-1 can still be kept.
- Arrivals: `switching-plan` adds SWP-8051 onwards from three rotating templates. Each names no planned outage yet, so SR-7 is not met and every other rule is met.

### Assets and work

- The asset register holds the poles (PL-3301 to PL-3312). Transformers, switchgear, water mains and gas governors are read from the network model and a meter from the meter system, never copied. An id held nowhere gets the system's sentence that the register holds no such asset, and the work order and the register disagree (WO-9004, PL-3399).
- The read of a work order works out the skills the work needs that the crew lacks, each material's shortfall at the crew's depot (never below 0; stock equal to the need leaves none short), whether the work needs the network made dead and names no switching plan, the earlier work orders on the same asset, and the outage it came from. `points_worked_out` gives each point a standing in the words of the summary's marks.
- WO-9010 (completed meter exchange at UP-4116, MTR-5116 removed, MTR-5199 fitted) gives what the meter system holds for each meter: it keeps MTR-5116 on UP-4116 and holds no MTR-5199, on purpose.
- A summary is a draft and schedules nothing. No operation moves stock between depots.
- `schedule_work_order` is a change for a named work planner: a crew and a working day, from the utility date to 365 days after it. The asset, crew skills, materials and switching plan points must be ready for that crew, a switching plan must be approved and cover the day, and a crew has one work order a day. The materials are reserved at the crew's depot and count as taken for every other work order.
- Arrivals: `work-order` adds WO-9051 onwards from three rotating templates, each with every point ready. `material-delivery` puts one MAT-14 in stock at Marlow Reach, which makes WO-9003 ready.

### Meter data

- `get_meter` gives the meter with every event it sent, oldest first, and the usage point from the network model.
- No event from a meter says nothing either way about supply.
- MTR-5116 stays on UP-4116 and MTR-5199 is not held, although work order WO-9010 records the exchange: the disagreement is on purpose for group 2.
- The meters and events only read. The system saves two drafts, the review of a read exception batch (`save_read_exception_review`) and the review of a rollout exception batch (`save_rollout_exception_review`), and makes one change, the outcome a meter data analyst gives a read exception (`settle_read_exception`).

### Customer

- `get_bill_comparison` gives a whole high bill case in one call: the bill before and the bill of the same period a year before (nearest start within 31 days), the change of each charge in USD and percent, the use the estimated bills missed, the split of a period across a change of rate, and the meter's flags read from the meter system (continuous flow days, a read that differs from the bill's). `points_worked_out` gives each point a standing in the words of the marks. A daily average that moved by 15 percent or less, exactly 15 included, is about the same.
- `get_arrangement_request` measures the account against PA-1 to PA-6, each with a standing and a sentence, and works out the options for 6, 12 and 26 fortnightly instalments; the last instalment takes the rounding, the TS-11 fee of USD 10.00 is added to the first where it applies, and the first falls on the date asked when within 14 days, otherwise on the 14th day. A balance of exactly USD 50.00 may be paid by arrangement.
- `search_tariff_sections` matches any word, a plural matches its singular, and lists all fourteen sections when empty. The same texts are documents in `utilities/library/tariffs/`, written by `tools/make_tariff_documents.py` and kept in step by `tests/test_tariff_documents.py`.
- Every bill is made from two reads the meter system holds, priced from its account's tariff section. BIL-5104's closing read (18,402) differs from the meter system's (18,240) on purpose.
- An explanation, an assessment and a corrected bill are drafts (`save_bill_explanation`, `save_arrangement_assessment`, `save_bill_correction`). The system works a corrected bill out from the meter system's reads; the caller gives no figure.
- A change is made in the name of a member of staff and is given to no agent. `decide_arrangement_request` agrees a request on one of the system's options, or declines it. `record_account_payment` sets a payment against the oldest bill first. `approve_bill_correction` puts a corrected bill in place of the one issued and keeps the first one beside it. `get_customer_decision_rules` says who may make them. No operation waives a fee or gives a credit of its own.
- Arrivals: `high-bill-enquiry` logs an enquiry on BIL-5162, BIL-5164 and BIL-5167 in turn and gives the bill's id as its item id; `arrangement-request` adds PAR-7151 onwards from three rotating templates (exactly USD 50.00 owed; no first date asked; monthly instalments asked).

### Meter reads

- `get_read_exception_batch` gives a whole batch in one call: each exception with the reads before it, the daily average, the use since the read before and since the last actual read with the times the daily average, whether the reads before explain a high read, the work orders on the meter or the usage point, the accounts on the usage point with their move-in and move-out dates, and whether the records disagree.
- RX-6107 (RXB-613) is the case for the action estimate: a read day with no value (the reader recorded no access, no read came from the meter) and no later read, so `no_read_can_be_used` is true.
- High read: more than 3 times the daily average; exactly 3 times is not high. A held-back read is not counted in the daily average.
- MTR-5116 stays on UP-4116 and MTR-5199 is not a meter the meter system holds; the read of RX-6104 is held under MTR-5199 as the reader wrote it, and WO-9010 records the exchange. The three disagree on purpose.
- A review is a draft, saved with `save_read_exception_review`: it accepts, estimates or edits no read and sends no one.
- `settle_read_exception` is a change in the name of a meter data analyst: accept the read, estimate, send a reader or meter check. It refuses to accept a read lower than the last actual read, a third read in a row with no use, a read with no value and a read whose records disagree, and it estimates only a read with no value. An exception is settled once, and its batch when the last one is.
- No arrival: the batch is started by a clock each morning.

### Assets condition

- The read of a round works out, for each asset: its age, the grade of each test result, whether a test series is rising (at least three results, each higher than the one before; equal is not rising), the failures in the 36 months to the utility date (its first day included), the open work orders, whether the inspection is overdue and by how many days (due exactly on the utility date is not overdue), the health index from 1 to 5, and the one rule that applies, the first of AC-4, AC-5, AC-6, AC-1, AC-2, AC-3, with the later rules set aside.
- The health index is the highest of the inspector's finding grades and the grade of the latest result of the test the class needs (an oil test for a transformer, an outlet pressure test for a gas governor). A value on a band's lower bound takes that band's grade.
- Each asset of a round names the usage points it serves that are registered for life support (electricity, behind a transformer or behind the device a pole stands below) or as priority customers (water in the main's zone, gas in the governor's area), with a sentence; an empty list and a sentence where there are none. In INS-311: TX-622 UP-4105, PL-3307 UP-4117, WM-804 UP-4121.
- Failures come from two places: the outages of the outage system on the asset (OUT-7006 on WM-804, OUT-7011 on WM-805) and the failures held on the asset's condition record.
- Condition records are keyed CR-<asset id> so that they do not collide with the asset ids of the network model and the register.
- A review is a draft of one row per asset of the round, stored in the round's order; an asset left out, repeated or not in the round is refused with 422. Nothing raises a work order or changes an asset record.
- Arrivals: `inspection-round-closed` adds INS-351 onwards from three rotating templates.

### Outage reliability

- A quarter is the three whole months that end on the last day of the last full month before the utility date (1 Aug 2026 to 31 Oct 2026 for 30 Nov 2026). Its interruptions are the electricity outages whose start falls in it, the first and last days included, from the outages of the outage system and the interruption records of the return.
- An interruption with no end time or no customer count cannot be counted, whatever its kind; otherwise a planned one is reported on its own line; otherwise one shorter than 3 minutes is momentary. Exactly 3 minutes is not momentary. Every other interruption counts.
- Customer minutes are summed over the restoration steps. SAIDI, SAIFI and CAIDI are given to two decimals, a half rounded away from zero. CAIDI is worked out before SAIDI and SAIFI are rounded (customer minutes over customer interruptions).
- The interruption records (OUT-7013 to OUT-7021, record set `ou_interruptions`) are not outages of the first part: the outage list, its counts and every read of the first part are unchanged. Their dates count from the first day of their quarter. The arrival of a new outage still starts at OUT-7051.
- The return covers the electricity network; water and gas outages of the quarter are listed apart.
- A draft holds one row for each of the 12 lines, stored in line order; a line may be sent by number or title. Nothing files a return. No arrival: a clock starts the return each quarter.

### Network connections

- The read of an application measures each checklist item: each document supplied (met) or not (not met); the load against the headroom of the transformer named to supply it, rating less peak load (a load exactly equal to the headroom fits); and any electricity usage point the network model holds at the same address, matched word for word ignoring case and punctuation (disagree); each usage point at the address comes with whether it is registered for life support. A usage point of another service at the address is listed and does not count.
- The headroom of CL-5 is measured against the recorded peak load alone; other applications not yet connected are not taken off it. Where approved applications name the same transformer, the read also gives their loads and the headroom they leave.
- A check is a draft and approves nothing. No operation quotes a charge or changes the network model. The network system saves two drafts: the connection check (`save_connection_check`) and the loss review of a month's water balance (`save_loss_review`).
- `decide_connection_application` is a change for a named connections engineer: approve, send to a network study, or return with reasons. An application is approved only when each of CL-1 to CL-6 is met and its load fits what approved applications have left of the headroom, and is decided once.
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates.

### Assets vegetation

- The read of a patrol measures each span against the bands of VG-1 to VG-6, counts the tree faults over the 24 months to the utility date (an earlier fault is listed and not counted), and ranks the spans for cutting: by band, then faults, then clearance, then customers behind.
- A span with no clearance measured is cannot be told and is not ranked.
- A cutting list is a draft; nothing raises a work order or books a crew.

### Network water balance

- The balances held are of the four whole months before the month of the utility date. A month is read as 2026-10, Oct 2026 or October 2026.
- The read works out for each district the allowance for meter under-registration (2% of the volume billed), the unexplained loss and its share of the inflow, and the one loss rule that applies. Use more than the inflow gives no loss; data missing on more than 3 days gives no inflow.
- A loss review is a draft; nothing raises a leak job or changes a bill.

### Assets permits

- The read of a request checks each point of isolation (locked off and earthed), the permit holder's authorised person card, each worker's cards against the competencies the work needs (in date on the planned start; a card that expires that day is in date) and the method statement.
- A person whose competency record is not held cannot be told.
- A permit check is a draft and issues no permit. No operation applies an isolation.
- `issue_contractor_permit` is a change for a named permit issuer: issue the permit, or refuse it with reasons. A permit is issued only when every check of PW-1 to PW-4 is in place, and a request is decided once.

### Meter rollout

- The read of a batch groups the failed installations by the cause the installer recorded, in the order of the rules, and says for each whether a revisit is needed and what it needs. A cause not recorded cannot be told.
- An exception review is a draft; nothing books a revisit or contacts a customer.

### Customer disconnection

- The read of a proposal measures each protection rule: life support (a register that has not answered cannot be told), an arrangement kept (a broken one protects nothing), an open dispute, and the notices with the days from the final notice to the proposed date (at least 14).
- A disconnection review is a draft; no operation disconnects anyone or sends a notice.
- `decide_disconnection_proposal` is a change in the name of the credit manager: approve, give a later date or withdraw. It is refused while a rule protects the household, cannot be told or finds the notice short, and a proposal is decided once.
- Arrivals: `register-answer` brings the life support register's answer for DCN-4105: not registered, so every rule is clear.

### Assets capital

- The read of a project measures each milestone against its baseline (done or forecast before or on it is on track, after it slipped by the system's days, no forecast cannot be told) and the forecast at completion against the approved budget, with the amount and share over.
- A status report is a draft; nothing changes a plan, a budget or an order, or issues the report.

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
- `POST /admin/simulate/connection-application` makes one new item arrive in the network system and tells every subscriber: `{"message": "...", "event_type": "connection-application", "item_id": "...", "system": "network", "demo_data": true}`.
- `POST /admin/simulate/high-bill-enquiry` makes one new item arrive in the customer system and tells every subscriber: `{"message": "...", "event_type": "high-bill-enquiry", "item_id": "...", "system": "customer", "demo_data": true}`.
- `POST /admin/simulate/inspection-round-closed` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "inspection-round-closed", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/material-delivery` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "material-delivery", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/outage` makes one new item arrive in the outage system and tells every subscriber: `{"message": "...", "event_type": "outage", "item_id": "...", "system": "outage", "demo_data": true}`.
- `POST /admin/simulate/register-answer` makes one new item arrive in the customer system and tells every subscriber: `{"message": "...", "event_type": "register-answer", "item_id": "...", "system": "customer", "demo_data": true}`.
- `POST /admin/simulate/switching-plan` makes one new item arrive in the outage system and tells every subscriber: `{"message": "...", "event_type": "switching-plan", "item_id": "...", "system": "outage", "demo_data": true}`.
- `POST /admin/simulate/work-order` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "work-order", "item_id": "...", "system": "assets", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-utility/main.py` and the settings `UTILITY_API_KEY` and `UTILITY_TODAY`. [The build guide](../utilities/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
