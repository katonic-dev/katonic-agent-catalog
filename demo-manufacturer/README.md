# Tessmoor Components (simulated)

Tessmoor Components is simulated, and so is every plant, person, item, order, supplier, customer, asset, batch, incident and record in this service. Nothing here describes a real manufacturer, a real product, a real supplier or a real person. No real standard, regulator or product is named.

This is one small service that plays the systems of a discrete manufacturer, so that AI agents have something realistic to read from and act on. The simulated company makes centrifugal pumps and gate valves at two plants in Meridia: Ostler Lane Works in Tallowby (housing machining, pump assembly, test and paint) and Fenmarch Works in Marlow Reach (seal compound mixing and moulding, valve assembly). Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real manufacturer keeps separate systems. It is built on the same skeleton as [the simulated health organisation](../demo-health/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the manufacturing pack](../manufacturing/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| erp | `/erp` | Master data: plants, lines, work centres, people with their skills, items, suppliers, customers; and the planning records | 55 |
| qms | `/qms` | Quality management: specifications, gauges, rework instructions, non-conformance reports with their measurements, the plant procedures, and the other quality records the agents read | 77 |
| cmms | `/cmms` | Maintenance management: assets with their criticality and isolation points, spare parts, permits to work and maintenance work orders | 37 |
| mes | `/mes` | Manufacturing execution: stoppages with their reason codes, production and scrap counts, batch records and shift logs | 38 |
| ehs | `/ehs` | Environment, health and safety: safety incident reports, witness statements and reports to the regulator | 9 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The systems are named the way a manufacturer names them: the ERP (planning and master data), the QMS (quality management), the CMMS (maintenance management), the MES (manufacturing execution on the shop floor) and the EHS system (environment, health and safety). [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `PLANT_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: quantities short, rates against an allowance, minutes of downtime, working days to a due date, days since a ship date. Each comes back as a figure, with a sentence where a rule turns on it.
- One read gives each whole check: the record as held, then under `added_by_the_company` one row for each point with the rule, a standing in the words of the agent's marks, a sentence and a source, and `proposal_the_rules_give`.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change is made in the name of a member of staff, given by employee id, and is refused when a rule of the company forbids it: each system lists those rules in one read, such as `get_erp_decision_rules`. No agent of the pack holds a change: it is for that person, or for a workflow step after an approval. [SCENARIOS.md](SCENARIOS.md) gives the cases of every change, and three chains of steps that cross the systems.
- The master data of the ERP (plants, lines, work centres, people, items, suppliers, customers) is fixed: every other system reads it and none changes it.

### ERP

- The master data is fixed. `list_lines`, `list_people` (by role, plant or skill), `get_person`, `list_items`, `get_item` (the MCP read), `list_suppliers` and `get_supplier` read it.
- Planning groups PLG-6101 to PLG-6105 each plan made items at one plant; `get_shortage_outlook` sets out the components their open orders need in the next ten working days against stock and open purchase orders (`list_purchase_orders`).
- `get_late_order_list` lists each planning group's released orders that have started and are not complete, late, likely late or on time against the due day, at 8 hours a working day; exactly enough working days is on time (PJ-1 to PJ-5).
- `get_exception_review` sets out one planner's exception messages of the night's planning run, MPR-7701 to MPR-7706, grouped by item: each still standing or settled by the records, with on hand, allocated and the other open orders; an order due on the company date is not past due (SY-1 to SY-5).
- `get_completion_variance` holds a completed order, PRO-7231 to PRO-7236, to its standards: materials within 5 per cent and labour within 10 per cent either way (exactly on the tolerance is within), scrap up to 2 per cent, and nothing recorded is missing (FV-1 to FV-5).
- Arrival: `production-order-completed` (PRO-7270 onwards), from two rotating templates.
- An alternate component proposal ALT-8101 to ALT-8106 is read by `get_substitution_check`: the alternate's engineering and part approvals, each released bill of materials that uses the original, each open production and purchase order that needs it, and the stock of both (AS-1 to AS-5).
- Arrival: `alternate-component-proposed` (ALT-8170 onwards), from two rotating templates.
- `get_erp_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-12, DR-13, DR-16).
- `release_production_order` releases a planned order in the name of its planner and reserves its components (`list_reservations`); the checks of every other order count the reservation. `act_on_exception_message` moves or cancels the purchase order a planning message names, and `decide_engineering_change` records the change board's decision on an engineering change.

### QMS

- One read gives each whole check, for example `get_non_conformance_review`; `get_non_conformance` (the MCP read) gives the report as held.
- A value exactly on a specification limit is within it; a value taken with a gauge due for calibration before the day of the measurement cannot be told either way.
- A warranty runs two years from shipping, to and including the same day two years later; a claim exactly 30 days after the failure is in time.
- The plant procedures PP-1 to PP-20 are searched by any word with `search_plant_procedures` and read one at a time with `get_procedure_section`; PP-7 and PP-8 give different times for reporting a near miss, on purpose.
- Arrival: `non-conformance-raised` (NCR-8170 onwards), from two rotating templates.
- Arrival: `warranty-claim-received` (WCL-9170 onwards), from two rotating templates.
- A failed calibration GCR-7401 to GCR-7406 is traced by `get_gauge_impact`: measurements from the day of the gauge's last good calibration to the day of the failure, both days included, and the lots they passed with what was shipped of each (GI-1 to GI-5).
- Arrival: `gauge-calibration-failed` (GCR-7470 onwards), from two rotating templates.
- An inspection lot ILT-7601 to ILT-7606 is checked by `get_inspection_readiness`: the plan at the lot's revision, each specification at the plan's revision, each gauge due for calibration on or after the day the lot is due, and the inspector authorised for the plan's highest class (IK-1 to IK-5).
- Arrival: `inspection-lot-created` (ILT-7670 onwards), from two rotating templates.
- A quality review area QRA-7801 to QRA-7804 is read by `get_pattern_list`: the non-conformance reports of the 90 days up to the company date at its work centres (the first day counts), grouped by specification, work centre and supplier, three, four and three reports making a pattern (RN-1 to RN-5).
- A part approval package PAP-7901 to PAP-7906 is checked by `get_part_approval_check`: the drawing at its current revision, then each element its submission level requires, every balloon inside its tolerance (a limit included) and every key characteristic with an index of at least 1.67 (PA-1 to PA-5).
- Arrival: `part-approval-submitted` (PAP-7970 onwards), from two rotating templates.
- A report caused by supplier material NCR-7821 to NCR-7824 is read by `get_supplier_notice`: the supplier, the supplier lot and goods receipt with the quantity affected, each measurement outside its specification, each cost with the total, and the request to contain within 2 and answer within 10 working days (SN-1 to SN-5).
- Arrival: `supplier-non-conformance-raised` (NCR-7870 onwards), from three rotating templates; the third, such as NCR-7872, was measured with a gauge out of calibration.
- Arrival: `supplier-response-received`: a supplier answers SCA-8503, then SCA-8509, then the other requests that wait, the highest number first; with none waiting, a request raised and answered on the company date arrives (SCA-8570 onwards).
- A first article report FAI-8001 to FAI-8006 is checked by `get_first_article_check`: the drawing revision it was measured to, then each ballooned characteristic in tolerance (a limit included), out of tolerance or not measured, each value counting only with a gauge in calibration on the day (FA-1 to FA-5).
- Arrival: `first-article-submitted` (FAI-8070 onwards), from two rotating templates.
- A warranty trend scope WFT-8801 to WFT-8803 is read by `get_warranty_trend_report`: the warranty claims of the six months up to the company date on one finished item, by failed component against the scope's threshold and by build lot against 2 per cent of the units built, each with the months in service; a claim with no failed component and a lot with no units built cannot be told (WT-1 to WT-5).
- A compliance scope MCG-9001 to MCG-9003 is read by `get_declaration_gaps`: for each finished item, the components of its released bill of materials whose substance declaration is missing, expired, failing or incomplete against the restricted substance list RSL-9001 to RSL-9005, the item taking its first gap (MC-1 to MC-5).
- Five operations of the QMS are changes, each made in the name of a member of staff: `record_containment`, `record_disposition`, `send_supplier_notice`, `record_effectiveness_check` and `decide_warranty_claim`. A disposition, a notice and a decision on a claim rest on a saved draft, named by its version.
- `get_qms_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-4, DR-5, DR-6, DR-7, DR-15).

### CMMS

- One read gives each whole job pack, `get_job_pack`; `get_maintenance_work_order` (the MCP read) gives the work order as held.
- Exactly the quantity needed of a spare part is in stock; a permit must be issued and valid on the planned day; the day 90 days before a work order counts in its history. The job pack and the request review read the maintenance work orders (MWO); the history of corrective work orders (MWH) is read by the repeat failure review.
- Arrival: `maintenance-work-order-raised` (MWO-5170 onwards), from two rotating templates.
- Maintenance requests MNR-5401 to MNR-5406 are reviewed by `get_request_review`: the asset, the details, open work orders and requests on the same asset as possible duplicates, the maintenance work orders of the year before and the proposed priority (MX-1 to MX-6).
- Arrival: `maintenance-request-raised` (MNR-5470 onwards), from two rotating templates.
- A maintenance report scope PMR-8201 to PMR-8203 is read by `get_pm_compliance`: for the seven days before the company date, each line's tasks due and done on time against 80 per cent, with its backlog, and each overdue task on an asset of criticality A (PM-1 to PM-5).
- A reliability review scope RFR-8601 to RFR-8603 is read by `get_repeat_failure_review`: the corrective work orders of the 12 months up to the company date by asset and failure code, three failures making a repeat, each with the days between them, the downtime and the cost; a work order with no failure code cannot be told (RF-1 to RF-5).
- A finished maintenance job MJD-8701 to MJD-8704 is debriefed in two reads: `get_debrief_question` gives the technician's notes line by line with the failure code list and the lines of the notes as closed lists, and `get_job_debrief_check` measures an answer, the code and the follow-up line picked with the words they rest on, and sets the parts issued against the parts planned and the labour booked against the estimate (MD-1 to MD-5).
- Arrival: `maintenance-job-finished` (MJD-8770 onwards), from two rotating templates.
- `issue_permit_to_work` issues a requested permit in the name of the safety manager, `schedule_work_order` plans a work order and names its technician, and `decide_maintenance_request` accepts or declines a request, both in the name of the maintenance planner. An accepted request raises a work order from MWO-5201 with one requested permit from PTW-5311 for each hazard. `list_permits_to_work` lists the permits.
- Arrival: `permit-requested` (PTW-5370 onwards), for the first open work order that lacks a permit; when there is none, a work order arrives with it.
- `get_cmms_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-9, DR-10, DR-11).

### MES

- One read gives each whole check, for example `get_downtime_review`; `get_downtime_week` (the MCP read) gives the week as held.
- A week is written YYYY-Wnn and runs seven days from its first day; a stoppage counts in the week it starts. Exactly 120 minutes of one cause on one line is above the limit.
- A month is written YYYY-MM; the company date's own month runs to the company date. A scrap rate exactly on the work centre's target is within it; a work centre with no production count for the month cannot be told.
- A critical step of a batch record signed twice by the same person is unsigned; a lot released on the day of the batch is released; a result exactly on a limit is within.
- A line at exactly 95 per cent of plan is on plan; a line with a stoppage open at the end of the shift is stopped; a hold released before the end of the shift is not carried over.
- Arrival: `batch-record-closed` (BR-4170 onwards), from two rotating templates.
- A suspect lot LOT-7501 to LOT-7506 is traced by `get_lot_trace` through the lots made from it to the stock left, the units in the plant and the units shipped to each customer (RY-1 to RY-5).
- Arrival: `lot-held-as-suspect` (LOT-7570 onwards), from two rotating templates.
- `get_mes_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-8).
- `decide_batch_release` (change) records the quality assurance reviewer's decision on a batch record: release, reject or send back. DR-8 allows one of the three for each result of the check, and it is taken once.

### EHS

- One read gives each whole review, `get_incident_review`; `get_safety_incident` (the MCP read) gives the report as held.
- Exactly 24 hours to report is in time; exactly 7 days lost is not reportable; the regulator's report is due up to and on the fifteenth day after the incident.
- Arrival: `safety-incident-reported` (SIR-2170 onwards), from two rotating templates.
- `get_ehs_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-14).
- `record_days_lost` (change) and `record_regulator_report` (change) are made in the name of the safety manager. Days lost are only corrected upward and never beyond the days since the injury; an eighth day makes the injury reportable. A report to the regulator is recorded, not sent.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `PLANT_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/erp/items/ITM-2201
curl -H "Authorization: Bearer <key>" http://localhost:8080/erp/people/EMP-403
```

For play on your own laptop only, `PLANT_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`). `tests/test_agent_folders.py` checks every agent folder in `../manufacturing/agents` against the service, and the `test_workflow_steps*.py` files run each workflow's code against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `PLANT_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `PLANT_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `PLANT_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-manufacturer-state`. |
| `PLANT_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `PLANT_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `PLANT_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/alternate-component-proposed` makes one new item arrive in the erp system and tells every subscriber: `{"message": "...", "event_type": "alternate-component-proposed", "item_id": "...", "system": "erp", "demo_data": true}`.
- `POST /admin/simulate/batch-record-closed` makes one new item arrive in the mes system and tells every subscriber: `{"message": "...", "event_type": "batch-record-closed", "item_id": "...", "system": "mes", "demo_data": true}`.
- `POST /admin/simulate/engineering-change-raised` makes one new item arrive in the erp system and tells every subscriber: `{"message": "...", "event_type": "engineering-change-raised", "item_id": "...", "system": "erp", "demo_data": true}`.
- `POST /admin/simulate/first-article-submitted` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "first-article-submitted", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/gauge-calibration-failed` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "gauge-calibration-failed", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/inspection-lot-created` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "inspection-lot-created", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/lot-held-as-suspect` makes one new item arrive in the mes system and tells every subscriber: `{"message": "...", "event_type": "lot-held-as-suspect", "item_id": "...", "system": "mes", "demo_data": true}`.
- `POST /admin/simulate/maintenance-job-finished` makes one new item arrive in the cmms system and tells every subscriber: `{"message": "...", "event_type": "maintenance-job-finished", "item_id": "...", "system": "cmms", "demo_data": true}`.
- `POST /admin/simulate/maintenance-request-raised` makes one new item arrive in the cmms system and tells every subscriber: `{"message": "...", "event_type": "maintenance-request-raised", "item_id": "...", "system": "cmms", "demo_data": true}`.
- `POST /admin/simulate/maintenance-work-order-raised` makes one new item arrive in the cmms system and tells every subscriber: `{"message": "...", "event_type": "maintenance-work-order-raised", "item_id": "...", "system": "cmms", "demo_data": true}`.
- `POST /admin/simulate/non-conformance-raised` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "non-conformance-raised", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/order-planned` makes one new item arrive in the erp system and tells every subscriber: `{"message": "...", "event_type": "order-planned", "item_id": "...", "system": "erp", "demo_data": true}`.
- `POST /admin/simulate/part-approval-submitted` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "part-approval-submitted", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/permit-requested` makes one new item arrive in the cmms system and tells every subscriber: `{"message": "...", "event_type": "permit-requested", "item_id": "...", "system": "cmms", "demo_data": true}`.
- `POST /admin/simulate/production-order-completed` makes one new item arrive in the erp system and tells every subscriber: `{"message": "...", "event_type": "production-order-completed", "item_id": "...", "system": "erp", "demo_data": true}`.
- `POST /admin/simulate/safety-incident-reported` makes one new item arrive in the ehs system and tells every subscriber: `{"message": "...", "event_type": "safety-incident-reported", "item_id": "...", "system": "ehs", "demo_data": true}`.
- `POST /admin/simulate/supplier-non-conformance-raised` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "supplier-non-conformance-raised", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/supplier-response-received` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "supplier-response-received", "item_id": "...", "system": "qms", "demo_data": true}`.
- `POST /admin/simulate/warranty-claim-received` makes one new item arrive in the qms system and tells every subscriber: `{"message": "...", "event_type": "warranty-claim-received", "item_id": "...", "system": "qms", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-manufacturer/main.py` and the settings `PLANT_API_KEY` and `PLANT_TODAY`. [The build guide](../manufacturing/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
