# Ilvane Ports and Logistics (simulated)

Ilvane Ports and Logistics is simulated, and so is every party, vessel, container, declaration, shipment, invoice and record in this service. Nothing here describes a real port, shipping line, carrier, customs authority or person. No real tariff, code set or regulation is named.

This is one small service that plays the systems of a port and logistics operator, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the simulated utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the logistics pack](../logistics/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed register every system reads: 76 parties (PTY-1101 to PTY-1140 from group 1, PTY-1150 to PTY-1169 from group 2, PTY-1170 to PTY-1185 from group 3), the simulated countries QO, QV and QW, with their kind (shipping lines, a vessel operator, customers, customs brokers, road and rail carriers), 20 vessels with length overall and maximum draught, the six berths with their limits, the ten yard blocks, the bonded warehouse, nine depots and the simulated location codes, 21 drivers (DRV-601 to DRV-620 and DRV-640) and 20 vehicles, the 17 members of staff who decide (STF-901 to STF-917) with their roles, and a container number check | 13 |
| terminal | `/terminal` | Vessel calls with their pre-arrival notices, documents, dangerous goods manifests and stowage plans and the berth rules BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5; containers with their events and holds; dangerous goods declarations with the simulated class table and SG-1 to SG-9; contracts, closures, demurrage and detention disputes with DD-1 to DD-9 and the reply sent; release requests with their delivery orders, holds and charges and CR-1 to CR-7; the equipment groups with their machines, meters and service plans and EM-1 to EM-6; the decision rules and the staff who decide | 46 |
| customs | `/customs` | Import declarations with their document sets and certificates, the simulated tariff, import tax and country list with CU-1 to CU-9; document sets with DR-1 to DR-6; the free zone stock of WHS-41 with its lines, movements, count calendar and FZ-1 to FZ-9; the customer service guide CG-1 to CG-40; the customs holds on each consignee's shipments and HS-1 to HS-6; the decision rules and the staff who decide | 30 |
| freight | `/freight` | Shipments with their events and exceptions, the customer contracts and EX-1 to EX-9; carrier contracts with their rate cards, carrier invoices and AU-1 to AU-9; proofs of delivery, disputes and PD-1 to PD-8; driver duty records with logs, licences, medical certificates, vehicle inspections and defects, and FL-1 to FL-9; cycle counts of the distribution centre and WC-1 to WC-6; route cost months of the own fleet and RC-1 to RC-6; reefer shipments with their temperature logs and CC-1 to CC-6; the decision rules and the staff who decide | 52 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

Where a public standard has words for the records, the systems use them: the DCSA words for port calls, transport documents and shipment events, and the UN/CEFACT and WCO words for trade and customs. The operator is not an implementation of any of them and claims no conformance.

## Things to know

- The operator has a pinned date and no clock. Every date and time in the data is built from `PORT_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A text a draft needs is refused with 422 when it is blank, and a blank `drafted_by` is stored as `agent`. A text that cannot be written as UTF-8, such as half an emoji, is refused with 422 in every body. A change needs a named person, by staff id (`send_dispute_reply` takes a name), and is refused with 409 when its precondition fails.
- The register (parties, vessels, locations, drivers, vehicles, staff) is fixed: every other system reads it and none changes it.

### Registry

- The register is fixed: no operation writes. Later groups add their parties, countries, drivers and vehicles by appending to the lists in `seed_registry.py`; the helpers other systems import (`party_of`, `vessel_of`, `location_of`, `driver_of`, `vehicle_of`, `name_of`, `named`) read with `.get`.
- The members of staff and the decision rules DA-1 to DA-14 are in `seed_authority.py`. The checks a change made in a person's name shares (the person and the role, the limit of the role, a decision made once, the saved draft it rests on, the entry kept on the record) are in `systems/decisions.py`.
- `check_digit` and `read_container_number` in `seed_registry.py` work out a container number's check digit the standard way; `check_container_number` gives the same through the service.
- The terminal holds 10 quay cranes; only the ten yard blocks listed are held of BLK-A1 to BLK-F9; the location codes use QM, a code kept for user assignment.

### Terminal

- Four reads give a whole case each: `get_vessel_call_readiness`, `get_berth_and_yard_plan` (by date: 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30), `get_dangerous_goods_check` and `get_dispute_review`. Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- `get_container_release_check` gives a release request whole with CR-1 to CR-7 measured, and `save_container_release_check` saves its draft.
- `get_equipment_maintenance_check` gives an equipment group whole with EM-1 to EM-6 measured, and `save_equipment_maintenance_check` saves its draft.
- Six saves are drafts (`save_vessel_call_readiness`, `save_berth_and_yard_plan_review`, `save_dangerous_goods_check`, `save_dispute_review`, `save_container_release_check`, `save_equipment_maintenance_check`). Seven operations are changes, and no agent holds one. `send_dispute_reply` needs `sent_by`, a name, and a saved draft. It is refused with 422 with no name, and with 409 with no draft or on a case already answered.
- The other six changes name a member of staff by id: `decide_vessel_call` (the harbour duty officer or the harbour master), `decide_dangerous_goods_declaration` (the dangerous goods officer), `correct_dispute_invoice` (the commercial officer up to USD 500.00, or the commercial manager), `lift_container_hold` and `decide_release_request` (the release desk officer; the terminal duty manager for a decision where the rules are silent) and `record_container_charge_payment` (the terminal cashier). Each is refused with 409 when a rule, a role, a limit or an earlier decision forbids it, and with 422 when needed reasons or grounds are missing.
- The steps on a container release: a hold is lifted or a charge paid, the check is saved again, then the container is released, once.
- A plan is the snapshot built at 05:30 on its date; it assigns its own cranes, so the same call can carry different cranes in two plans. A dangerous goods pair takes a row of its own when it is short or exactly on the table's distance; a pair further apart is counted in a sentence.
- Distances are straight lines between positions in metres (east and north in a yard block, along and across on board), measured by the system to one decimal place; SG-4 measures against containers in the same block and in the yard now.
- A dispute read gives one reading per way the records can be read: each gate record where the two differ, and both ways on public holidays where the contract says nothing and a day would be taken out for a holiday alone. A figure above the invoice goes to the commercial manager as not covered by the rules.
- DND-5304, the dispute on a contract silent on public holidays, has one in its days on every operator date. Where none falls 7 to 16 days before the date, the container's stay lies up to five and a half months back, with the call VC-5148 and the closure TCL-10.

### Customs

- Three reads give a whole case each: `get_declaration_check`, `get_document_set_review` and `get_stock_reconciliation` (by month: 2026-11, November 2026 or Nov 2026). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. The MCP read is `get_import_declaration` (parameter `declaration_id`).
- `get_customs_hold_summary` gives the customs holds on one consignee's shipments whole with HS-1 to HS-6 measured, and `save_customs_hold_summary` saves its draft.
- Four saves are drafts (`save_declaration_check`, `save_document_review`, `save_stock_reconciliation`, `save_customs_hold_summary`). Two operations are changes, each made by staff id and given to no agent: `file_import_declaration` (the customs broker supervisor, on a saved check) and `decide_stock_loss` (the free zone compliance officer). Each is refused with 409 when a rule, a role or an earlier decision forbids it, and with 422 when needed grounds, a rate or reasons are missing. A reconciliation of a month whose count is not taken is refused with 409.
- The count calendar holds four calendar months in a row on every operator date, one count in each: three counts taken and the next one due. The last count taken is 3 to 19 days before the operator date.
- Percentages are to two decimals and money to the cent, rounded half up. A limit (CU-2's 0.5 per cent, CU-5's and DR-6's 2.0 per cent, FZ-7's 0.5 per cent) is compared exactly, before rounding, and a value on it falls inside.
- Values of a declaration or a document are kept as printed: a blank word is empty text and a blank figure is empty, and no read fills it from another document.
- The guide's CG-6 to CG-9 end with the terminal's rules DD-1 to DD-9 they repeat, word for word, and CG-7 and CG-8 take their charges from the terminal's tariffs. `tools/make_guide_documents.py` writes the forty sections as documents in `logistics/library/guide/`.
- The register holds group 2's parties PTY-1150 to PTY-1169 and the simulated countries Ostrenia (QO), Calvaro (QV) and Belmark (QW), each with the names the customs system takes as the same country.

### Freight

- Four reads give a whole case each: `get_shipment_exception_triage`, `get_carrier_invoice_audit`, `get_delivery_dispute_review` and `get_driver_and_vehicle_check` (one day of the fleet plan, by `check_date`: a date, today, empty or -, or a duty record id; `parts=measures` leaves out the working of each duty record, so that the read of a busy day stays short). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. The MCP read is `get_shipment` (parameter `shipment_id`).
- `get_cycle_count_review` gives a cycle count whole with WC-1 to WC-6 measured, and `save_cycle_count_review` saves its draft.
- `get_route_cost_review` gives a month of route costs whole with RC-1 to RC-6 measured (asked for as November 2026, Nov 2026 or 2026-11), and `save_route_cost_review` saves its draft.
- `get_cold_chain_excursion_review` gives a reefer shipment's temperature log whole with CC-1 to CC-6 measured, and `save_cold_chain_excursion_review` saves its draft.
- Eight saves are drafts (`save_exception_triage`, `save_carrier_invoice_audit`, `save_delivery_dispute_review`, `save_driver_and_vehicle_check`, `save_cycle_count_review`, `save_route_cost_review`, `save_cold_chain_excursion_review`, and `save_carrier_query`, a query to a carrier on the lines withheld). A triage of a shipment with no exception raised is refused with 409.
- Five operations are changes, each made by staff id and given to no agent: `decide_carrier_invoice` (the freight payables officer up to USD 1,000.00, or the freight finance manager), `pay_carrier_invoice` (the payments clerk, never the one who approved), `settle_delivery_dispute` (the customer service team leader, or the customer service manager where the records or the rules give no answer), `decide_duty_record` (the fleet manager) and `decide_reefer_goods` (the quality manager). Each is refused with 409 when a rule, a role, a limit or an earlier decision forbids it, and with 422 when needed reasons or grounds are missing.
- Every clock runs from an actual event. An estimated time is shown as an estimate and never makes a shipment late. Where two records give different times (the carrier's event feed and the driver's handheld; the handheld and the site's gate log; the delivery event and the tracker), the read gives the figures and the route or answer by each, and neither is chosen.
- Money is to the cent, rounded half up; a line's tolerance is the higher of USD 10.00 and 2.0% of its expected amount, compared exactly, and a variance on it is within. A rate card is in force from its first day to its last, both included, and prices a line by the shipment date, the day of the actual collection.
- The driver check reads the records as they stood at 05:00 on its date. Driving is counted from the log's driving entries only; a gap of 30 minutes or more is neither driving nor rest, and only FL-3 turns on it (the rest without and with the gap).
- The register holds group 3's customers PTY-1170 to PTY-1185 and the driver DRV-640 Ulla Brenner. The freight system reads the terminal's container ILVU 400377 0 and its declaration DGD-5227 with `.get`, so it works while the terminal is a stub.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `PORT_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/terminal/vessel-calls/VC-5101
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/parties/PTY-1101
```

For play on your own laptop only, `PORT_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../logistics/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `PORT_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `PORT_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `PORT_TODAY` | The operator date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-port-state`. |
| `PORT_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `PORT_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `PORT_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/carrier-invoice` makes one new item arrive in the freight system and tells every subscriber: `{"message": "...", "event_type": "carrier-invoice", "item_id": "...", "system": "freight", "demo_data": true}`.
- `POST /admin/simulate/dd-dispute` makes one new item arrive in the terminal system and tells every subscriber: `{"message": "...", "event_type": "dd-dispute", "item_id": "...", "system": "terminal", "demo_data": true}`.
- `POST /admin/simulate/declaration-drafted` makes one new item arrive in the customs system and tells every subscriber: `{"message": "...", "event_type": "declaration-drafted", "item_id": "...", "system": "customs", "demo_data": true}`.
- `POST /admin/simulate/dg-declaration` makes one new item arrive in the terminal system and tells every subscriber: `{"message": "...", "event_type": "dg-declaration", "item_id": "...", "system": "terminal", "demo_data": true}`.
- `POST /admin/simulate/document-set-complete` makes one new item arrive in the customs system and tells every subscriber: `{"message": "...", "event_type": "document-set-complete", "item_id": "...", "system": "customs", "demo_data": true}`.
- `POST /admin/simulate/pod-dispute` makes one new item arrive in the freight system and tells every subscriber: `{"message": "...", "event_type": "pod-dispute", "item_id": "...", "system": "freight", "demo_data": true}`.
- `POST /admin/simulate/pre-arrival-notice` makes one new item arrive in the terminal system and tells every subscriber: `{"message": "...", "event_type": "pre-arrival-notice", "item_id": "...", "system": "terminal", "demo_data": true}`.
- `POST /admin/simulate/reefer-delivery` makes one new item arrive in the freight system and tells every subscriber: `{"message": "...", "event_type": "reefer-delivery", "item_id": "...", "system": "freight", "demo_data": true}`.
- `POST /admin/simulate/release-request` makes one new item arrive in the terminal system and tells every subscriber: `{"message": "...", "event_type": "release-request", "item_id": "...", "system": "terminal", "demo_data": true}`.
- `POST /admin/simulate/shipment-exception` makes one new item arrive in the freight system and tells every subscriber: `{"message": "...", "event_type": "shipment-exception", "item_id": "...", "system": "freight", "demo_data": true}`.
- `POST /admin/simulate/stock-loss` makes one new item arrive in the customs system and tells every subscriber: `{"message": "...", "event_type": "stock-loss", "item_id": "...", "system": "customs", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-port/main.py` and the settings `PORT_API_KEY` and `PORT_TODAY`. [The build guide](../logistics/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
