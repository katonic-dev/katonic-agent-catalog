# Tarnwell Group IT systems (simulated)

Tarnwell Group is simulated, and so is every employee, account, device, licence, ticket, change, alert, cloud resource and record in this service. Nothing here describes a real company, a real product or a real person.

This is one small service that plays the IT systems of Tarnwell Group, the simulated company whose finance, HR, procurement, sales, customer service and legal systems run in [demo-company](../demo-company/README.md), so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real IT department keeps separate systems. It is built on the same skeleton as [the simulated university](../demo-university/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the IT pack](../it/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| servicedesk | `/servicedesk` | IT service management: the IT services and the configuration items they run on, the support groups, the ticket categories, the priority matrix and the IT policy, and beside them the tickets, incidents, problems, changes, knowledge articles, service levels and the control list the agents read | 60 |
| identity | `/identity` | The directory and identity governance: the copy of the company's register, the employee, admin and service accounts with their sign-in methods, the groups and their members, the business systems with their owners and the role profile of each department, and beside them the reset requests, access requests, joiners, movers, leavers, access reviews and contractor accounts the agents read | 32 |
| assets | `/assets` | Hardware and software asset management with device management: the device models with their end-of-support dates, the devices with their holder, state, encryption and last check-in, the stock, the approved software with the seats bought and the seats each person holds, and beside them the licence, renewal, register, refresh, patch and compliance records the agents read | 35 |
| operations | `/operations` | Monitoring and backup: what is monitored on each configuration item and the maintenance windows with their next dates, and beside them the alerts, availability, backup jobs, runs and restore tests the agents read | 14 |
| cloud | `/cloud` | Cloud cost management: the cloud accounts with their owner and default cost centre and the price list, and beside them the resources, daily costs, tags, anomalies and commitments the agents read | 24 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

[SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## One company, two services

- The register is the company's own. The entities, departments, cost centres, grades and employees here are a copy of `demo-company`'s register, with the same ids and values, written by `python tools/copy_register.py` and held to it by `tests/test_one_company.py`. People only IT's records name have ids `demo-company` does not use: the IT staff EMP-3600 to EMP-3616.
- Both services take the same date setting, `COMPANY_TODAY`, so a date in one is the same day in the other.
- No id of this service is an id of `demo-company` outside the register: every rule id starts with `IT-`, and every record prefix is one `demo-company` does not use. `tests/test_one_company.py` builds both and fails on any shared id.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: days, working days, hours, counts, percentages, amounts and differences are returned as figures, each with a sentence where a rule turns on it.
- Each agent reads one whole case in one read. What the system worked out sits under `added_by_the_company`: the facts the reply opens with, and one measure for each rule or item with a standing in the words of the agent's marks, a sentence and a source.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. There is no operation that resets a password, grants or removes access, unlocks an account, closes a ticket, approves a change, buys, wipes or deletes anything.

### Service desk

- The IT policy is what every rule of the IT pack comes from: each rule names its clause. `list_it_policy_clauses` searches the clauses by a word and `get_it_policy_clause` reads one.
- The priority matrix gives each priority its targets in minutes, hours or working days; the system counts working days and says where a target falls exactly on its limit.
- `get_change_quality_review` gives one change request whole with each rule IT-CQ-1 to IT-CQ-6 measured. A test that left a fault open has not passed; a contractor's account counts to its end date, or to the end of an extension asked for before the end date and at most 6 months long; an emergency change made before its request was raised, with no test on file, is a case the rules hold nothing for.
- `get_change_risk_review` gives one change request whole with each rule IT-CK-1 to IT-CK-5 measured. The matrix's risk is the highest over the services the change works on, one step higher with no way back out; work that ends exactly at a window's end keeps to it; a service with no maintenance window on file is a case the rules hold nothing for.
- `get_evidence_request_review` gives one evidence request whole with the pack worked out, one line for each control. A control is evidenced when each item the request lists has a signed record dated in the period, the first and the last day included. An item with no record, a record dated outside the period and a record nobody signed are gaps; a control with no item to show is a case the rules hold nothing for.
- `search_it_help` searches the IT help pages, which are the clauses of the IT policy and the how-to pages HOW-1 to HOW-8 together, and returns each matching page whole; `get_it_help_page` reads one by its id. Neither compares two pages: ITP-3 and HOW-3 give different lengths for a password, on purpose, and no page speaks of a personal phone or of a hardware key.
- `get_investigation_question` gives an incident's own words and its reports R1 onwards, and names no person. `get_investigation_review` takes an answer with one pick for each of the symptom, the start, the reach and the change, each a report and the words it rests on, and measures each: proposed when it is one of the reports and its words stand in that report, check the words when they are not, not a choice when it is not a report or is missing, none fits when the answer says none. IT-IB-5 counts the time to the first response on the incident's clock against the target of its priority. The incidents SDT-4501 to SDT-4505 are under investigation, hold no configuration item and sit with support groups no queue scan reads. `POST /admin/simulate/investigation-started` puts a new incident under investigation from SDT-5961.
- `get_post_change_review` gives one made change whole with each rule IT-PC-1 to IT-PC-5 measured. Work that ends exactly at the planned end keeps to it; an incident counts when it is on one of the change's configuration items and began in the 3 days after the work ended, exactly 3 days included; an emergency change raised after its work began has a planned time the rules hold nothing for; a change not yet made, or whose 3 days have not ended, answers 409.
- `get_problem_candidate_review` gives one problem candidate whole with each rule IT-PB-1 to IT-PB-4 measured. Incidents count by the days they began, exactly 30 days apart included; a request is not an incident and a duplicate is not counted again; a count that reaches 3 only with an incident resolved with no fault found is a case the rules hold nothing for; an open problem record on the item takes the incidents; a change counts when its work on the item ended in the 3 days before an incident, exactly 3 days included.
- `get_service_level_run_review` gives one service level run whole with the report worked out: the availability against the minutes the service's tier allows, the share of the month's tickets with a first response within target and the share resolved within target, and each ticket that missed a target with the reason on record. Exactly on a limit is met. A miss with no reason on record goes back to the lead of the support group; a ticket resolved twice is a case the rules hold nothing for.
- `get_queue_scan_tickets` gives one queue scan whole with each open ticket it found measured. A ticket with exactly a quarter of a target left is at risk; the clock of a P3 or P4 ticket counts working hours only; the clock stops while a ticket waits on the person who raised it; a ticket waiting on a supplier is a case the rules hold nothing for.
- `get_reply_question` gives a question's own words (title, description) and the closed list of IT help pages HOW-1 to HOW-8, and names no person. `get_reply_review` takes an answer with one pick for the page and the words it rests on, and measures it: proposed when on the list and its words stand in the ticket, check the words when they are not, not a choice when off the list or missing, none fits when the answer says none. A proposed page's words are the reply; HD-1 holds ITP-3 and HOW-3 as disagreeing; an id of one person's own record in the question is look it up. The questions SDT-4801 to SDT-4806 hold no configuration item and sit with the service desk group, so no other part counts them. `POST /admin/simulate/question-raised` raises a new question from SDT-5951.
- `get_ticket_triage_question` gives a new ticket's own words (kind, title, description) and the closed lists for the category, the impact and the urgency, and names no person. `get_ticket_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the ticket, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. The priority comes from the matrix for a proposed impact and urgency, and the group from a proposed category; otherwise each is not worked out. The new tickets SDT-4701 to SDT-4706 hold no configuration item and no group, so no other part counts them. `POST /admin/simulate/ticket-raised` raises a new ticket from SDT-4901.
- `get_resolution_question` gives a resolved ticket's own words and its work notes N1 onwards, and names no person. `get_resolution_review` takes an answer with one pick for each of the cause, the fix and the confirmation, each a note and the words it rests on, and measures each: proposed when it is one of the notes and its words stand in that note, check the words when they are not, not a choice when it is not a note or is missing, none fits when the answer says none. IT-RS-4 counts the time to resolve on the ticket's clock against the target of its priority. The tickets SDT-4611 to SDT-4615 are resolved, hold no configuration item and are in no queue scan. `POST /admin/simulate/ticket-resolved` resolves a new ticket from SDT-5981.

### Identity and access

- The register here is a copy of `demo-company`'s register, with the same ids and values, and the IT staff EMP-3600 to EMP-3616 added. `get_directory_person` reads one person with their accounts.
- An employee account is USR- and the number of the person's id. A starter whose first day is after the company date has no account yet.
- `get_access_request_review` gives one access request whole with each rule IT-AR-1 to IT-AR-7 measured. A privileged group goes only to a separate admin account; an approval from the person the access is for counts for nothing; where the owner of a sensitive group's business system is also the line manager and gave one approval, the rules hold nothing on whether it stands for both.
- `get_access_review_holdings` gives one access review whole with each account that holds the group measured. An account last signed in exactly 90 days before counts as no sign-in for 90 days; the owner's own access is for the IT manager; a service account, and the owner's own access where the owner is the IT manager, are cases the rules hold nothing for.
- `get_contractor_scan_accounts` gives one contractor scan whole with each enabled contractor account the department sponsors measured. An account ending exactly 10 working days after the review is for the sponsor to be asked; an extension of exactly 6 months is at most 6 months; an extension that came after the end date keeps nothing open; a sponsor who leaves before the end date is a case the rules hold nothing for.
- `get_reset_request_review` gives one credential reset request whole with each rule IT-CR-1 to IT-CR-6 measured. A text message as a stopgap for exactly 30 days keeps to the most; security questions, an email from an address not on record and a phone number not on record never confirm a person; a service account has an owner and no holder, so the rules hold nothing on who may ask for it.
- `get_joiner_request_review` gives one joiner request whole with each rule IT-JN-1 to IT-JN-5 measured. An account made exactly 5 working days before the start date keeps to the rule; a device set aside for one starter is not free for another; an earlier contractor account of the same person is a case the rules hold nothing for.
- `get_leaver_record_review` gives one leaver record whole with each item of the leaver measured: each account, each account the leaver owns, each device, each seat and the mailbox. An item not done after its day is overdue; a device due back on the day of the review is still to do; a service account the leaver owns is a case the rules hold nothing for.
- `get_mover_record_review` gives one mover record whole with each group the move changes measured: the groups to remove, the groups to give, then any other group the mover holds. An old group still held after the fifth working day is overdue, and on that day still to do; a group given by an earlier access request is a case the rules hold nothing for.

### IT assets

- A device id is DVC- and the number of its holder's id; a seat id is SEAT- with the product's number and the holder's number. `list_assets_of_person` gives everything one person holds.
- Every date of use, check-in and end of support is a day counted from the company date.
- `get_compliance_scan_review` gives one compliance scan whole with each device it found measured. A device out of compliance with no exception on file is to bring into compliance; an exception that has ended, or that the IT compliance lead did not approve, or that ends more than 90 days after it was approved, does not hold; an exception that follows another for the same device is a case the rules hold nothing for.
- `get_refresh_run_review` gives one refresh run whole with each device it found measured. A device whose warranty has ended, or has 90 days or fewer left, is to replace, with the approved replacement of its model and its price; a device in stock whose model's support ends within 180 days is to retire; a device an extended warranty covers is a case the rules hold nothing for. The cost of the replacements is the sum of the prices for the devices to replace.
- `get_reconciliation_run_review` gives one reconciliation run whole with each device it found a difference on measured. A company device the service saw with no record is to add; a device whose holder did not sign in, or that another person signed in to on 14 or more of the 30 days, has its holder confirmed, and so has a device in stock a person signed in to; a personal device the service saw is a case the rules hold nothing for.
- `get_update_review` gives one security update whole with each rule IT-PD-1 to IT-PD-5 measured. A ring set for exactly the last day its rule gives is in time; a ring is late where its last day has passed and a device of it has not taken the update; a critical update is measured against 7 days on every ring; a device held back needs an exception approved by the IT compliance lead that has not ended; a pilot ring with no device of the kind is a case the rules hold nothing for.
- `get_position_run_review` gives one licence position run whole with each install it found measured. An install is covered when the device's holder holds a seat of the product, on every device the holder holds; an install on a device in stock is to remove; a viewer edition on the device of a person with no seat is a case the rules hold nothing for. The seats short are the installs without a seat less the seats free.
- `get_reclamation_run_review` gives one reclamation run whole with each seat it found measured. A seat last used exactly 90 days before counts as not used for 90 days; a seat never used is counted from the day it was assigned; a seat is taken back only once its line manager has been told, and a line manager's answer asking to keep it is a case the rules hold nothing for.
- `get_renewal_review` gives one software renewal whole with each rule IT-RN-1 to IT-RN-5 measured, the seats proposed and both costs. A seat is in use when it was used in the 90 days before the brief, or assigned in them; exactly 90 days is not in use. The seats proposed are the seats in use, and no fewer than the contract's minimum. A brief on the notice date is in time; after it, the rules hold nothing. A new term that costs more than the term before, at the seats proposed, goes to the IT finance manager.

### Operations

- A maintenance window gives its hours and its next four dates, each a day counted from the company date.
- `get_backup_report_review` gives one backup report whole with each configuration item of its backup set measured. A run that failed is failed and one that did not start is missed; a configuration item with no good backup for 2 nights or more is overdue; one whose run ended well but with no restore test that passed within 92 days has a restore test due; a run that completed with warnings is a case the rules hold nothing for.
- `get_alert_report_review` gives one alert report whole with its alerts grouped and each group measured. Alerts on one configuration item are one group where each began within 30 minutes of the one before; a group that began inside a maintenance window of its item's service and cleared before the window ended is set aside; a group on an item with an open incident is added to that incident; a critical alert, a warning of 30 minutes or longer and an alert still on when the period ended call for a ticket, and the read gives the suggested ticket; an alert on an item the configuration records do not hold is a case the rules hold nothing for.

### Cloud costs

- The cloud provider is simulated, and so is every price. Every cost is in USD and every sum is the system's.
- `get_commitment_proposal_review` gives one commitment proposal whole with each rule IT-CM-1 to IT-CM-5 measured, the units to commit and the cost. Steady use is the resources of the size that have run for 90 days or more; one on the rightsizing list is left out; the units of a commitment held are taken off, unless it ends in 30 days or fewer. A commitment is for 12 months at 30% below the price list and breaks even after 8.4 months of full use. One of USD 10,000 or more goes to the chief financial officer as well.
- `get_cost_report_review` gives one daily cost report whole with each cost line it lists measured. A cost more than 25% and USD 20 or more above the average of the 14 days before breaks its range; a deployment that touched resources of the cost centre, made on the day or in the 2 days before, or a change of a resource's cost centre tag to it, made on the day or the day before, matches it; a line with a cost on fewer than 14 of the days before is a case the rules hold nothing for. The note goes to the manager of the cost centre, or to the owner of the account where the line carries no cost centre tag.
- `get_showback_run_review` gives one showback run whole with the allocation worked out, and the lines add up to the bill. The cost of a resource goes to the cost centre its tag names; a charge that belongs to no resource is shared in proportion, to the cent; untagged cost and a cost whose tag names no cost centre stay on lines of their own; a cost billed for a resource that is not on record is a case the rules hold nothing for.
- `get_rightsizing_scan_review` gives one rightsizing scan whole with each resource it found measured. A resource whose highest processor use was 5% or lower is idle and to shut down; one that is not idle, with processor and memory use both 40% or lower, is to resize to the size below its own; one that has run for fewer than 14 days is not measured; one already on the smallest size is a case the rules hold nothing for. The saving is counted for a month of 730 hours at the price list.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/identity/accounts/USR-3018
curl -H "Authorization: Bearer <key>" http://localhost:8080/servicedesk/services
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. The tests of each workflow prove the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id is on it. `tests/test_agent_folders.py` checks every agent folder in `../it/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-it-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/access-request` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "access-request", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/access-review` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "access-review", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/alert-report` makes one new item arrive in the operations system and tells every subscriber: `{"message": "...", "event_type": "alert-report", "item_id": "...", "system": "operations", "demo_data": true}`.
- `POST /admin/simulate/backup-report` makes one new item arrive in the operations system and tells every subscriber: `{"message": "...", "event_type": "backup-report", "item_id": "...", "system": "operations", "demo_data": true}`.
- `POST /admin/simulate/change-request` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "change-request", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/change-review-due` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "change-review-due", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/commitment-proposal` makes one new item arrive in the cloud system and tells every subscriber: `{"message": "...", "event_type": "commitment-proposal", "item_id": "...", "system": "cloud", "demo_data": true}`.
- `POST /admin/simulate/compliance-scan` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "compliance-scan", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/contractor-scan` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "contractor-scan", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/cost-report` makes one new item arrive in the cloud system and tells every subscriber: `{"message": "...", "event_type": "cost-report", "item_id": "...", "system": "cloud", "demo_data": true}`.
- `POST /admin/simulate/evidence-request` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "evidence-request", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/investigation-started` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "investigation-started", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/joiner-request` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "joiner-request", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/leaver-notice` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "leaver-notice", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/licence-position-run` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "licence-position-run", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/mover-notice` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "mover-notice", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/problem-candidate` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "problem-candidate", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/question-raised` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "question-raised", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/queue-scan` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "queue-scan", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/reclamation-run` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "reclamation-run", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/reconciliation-run` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "reconciliation-run", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/refresh-run` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "refresh-run", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/renewal-due` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "renewal-due", "item_id": "...", "system": "assets", "demo_data": true}`.
- `POST /admin/simulate/reset-request` makes one new item arrive in the identity system and tells every subscriber: `{"message": "...", "event_type": "reset-request", "item_id": "...", "system": "identity", "demo_data": true}`.
- `POST /admin/simulate/rightsizing-scan` makes one new item arrive in the cloud system and tells every subscriber: `{"message": "...", "event_type": "rightsizing-scan", "item_id": "...", "system": "cloud", "demo_data": true}`.
- `POST /admin/simulate/service-level-run` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "service-level-run", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/showback-run` makes one new item arrive in the cloud system and tells every subscriber: `{"message": "...", "event_type": "showback-run", "item_id": "...", "system": "cloud", "demo_data": true}`.
- `POST /admin/simulate/ticket-raised` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "ticket-raised", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/ticket-resolved` makes one new item arrive in the servicedesk system and tells every subscriber: `{"message": "...", "event_type": "ticket-resolved", "item_id": "...", "system": "servicedesk", "demo_data": true}`.
- `POST /admin/simulate/update-released` makes one new item arrive in the assets system and tells every subscriber: `{"message": "...", "event_type": "update-released", "item_id": "...", "system": "assets", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company-it/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build guide](../it/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
