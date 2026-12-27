# Halverne Health (simulated)

Halverne Health is simulated, and so is every patient, practitioner, referral, appointment, admission, claim, bill, incident and record in this service. Nothing here describes a real hospital, a real payer, a real patient or a real person. No real code set, drug or device is named.

This is one small service that plays the systems of a hospital and clinic network, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the simulated utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the healthcare pack](../healthcare/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed register every system reads: patients with date of birth, cover, practice, contact preference and the register's safeguarding or vulnerability flag; practitioners with role and specialty; the six wards, their 130 beds and the three clinics; the payers, referring practices and care and transport providers; the rules on who decides, AU-1 to AU-17 | 9 |
| access | `/access` | The service table and the referral criteria RC-1 to RC-9; referrals with their urgency on the form and in the letter, the items attached and the referrer; appointments; waiting list entries with their clock start and pauses, and the waiting list rules WL-1 to WL-8; first appointments booked, referrals accepted or returned and clocks restarted by named staff | 23 |
| inpatient | `/inpatient` | Encounters with their discharge plan and the records behind each of the discharge criteria DC-1 to DC-9; bed closures as each record gives them; the daily capacity snapshots with the escalation rules EL-1 to EL-6; discharges approved, safeguarding plans signed off and unfilled shifts covered by named staff | 39 |
| revenue | `/revenue` | Coverage with the payers' eligibility replies; prior authorisation requests with the payers' rules PR-1 to PR-9; claims with their lines and claim responses with the payers' reason codes, fee tables, filing limits and the denial rules DN-1 to DN-7; coding queries with the encounters' documents and codes, the HX- code table and the coding rules CO-1 to CO-6; patient bills with the billing rules BL-1 to BL-7, and letters | 33 |
| quality | `/quality` | Incident reports with the incident framework IF-1 to IF-9; audit samples with their documents and the audit standards AS-1 to AS-9; practitioner credentialing files with the privileges register and the privileges rules CP-1 to CP-9; the patient and staff guide GS-1 to GS-40; requests for privileges decided, harm levels of record set, candour conversations recorded, Board reports and complaint acknowledgements sent by named staff | 37 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The records use the resource names of the HL7 FHIR standard where they fit (Patient, Practitioner, Location, Organization, ServiceRequest, Appointment, Encounter, Coverage, Claim, ClaimResponse, AdverseEvent). The organisation is not an implementation of that standard and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The organisation has a pinned date and no clock. Every date and time in the data is built from `HEALTH_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: weeks waited, working days, deadlines, occupancy percentages, amounts and instalments, and case numbers are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A draft with a blank author is kept as the agent's, and a row with a blank item or finding is refused with 422. A text in a draft or a change that holds half of a surrogate pair, a character that cannot be written, is refused with 422 and nothing is kept. A change needs a named person, with at least one letter in the name, and is refused with 409 when its precondition fails. A change under the rules AU-1 to AU-17 takes the person's staff id in place of a name (`get_decision_rules` says who holds each role); `send_patient_letter` takes the name. No agent holds a change: a person makes it, or a workflow step after a person approves. The name of a sender or of a draft's author is stored as it was sent, less any white space, U+200B, U+FEFF and U+2060 at its two ends.
- The register (patients, practitioners, locations, organisations) is fixed: every other system reads it and none changes it. A safeguarding or vulnerability flag on a patient is a record of the register, never a judgement.

### Registry

- Nine patients carry a flag: PAT-1105, PAT-1122 and PAT-1171 (safeguarding) and PAT-1114, PAT-1153, PAT-1159, PAT-1167, PAT-1186 and PAT-1190 (vulnerability). The reason is the register's own words, and an agent quotes it in a row of its own.
- A cover that ends on a date is in force on that date. PAT-1106's cover ended on 25 Nov 2026; PAT-1118, PAT-1128 and PAT-1140 pay for themselves.
- `get_decision_rules` gives the rules on who decides, AU-1 to AU-17, with who holds each role. The billing officer, the patient safety manager and six others have an id from STF-9901 to STF-9908 and are not in the list of practitioners. A decision on a limit counts the limit itself as within it: exactly USD 300.00 is the billing officer's.
- Later groups add their patients and practitioners by appending to the lists in `seed_registry.py` (group 2 PAT-1150 to PAT-1169 and PRC-291 to PRC-298; group 3 PAT-1170 to PAT-1190 and PRC-240 to PRC-254, with PRC-255 to PRC-270 free). The helpers other systems import read with `.get`.

### Access

- `get_referral_triage` gives one referral whole with each criterion measured; `list_waiting_list_validation` gives one service's whole waiting list with each entry measured (`get_waiting_list_entry` for one entry). What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit meets it: a two week booking on the last day to book; a cover ending on the received date; a birthday on the received date gives the new age; a breach date on the day of the read has not breached; 84 days with no activity is due a letter; 4 weeks to breach is to be booked.
- The form's urgency and the letter's urgency are kept apart. The system sets no urgency.
- Waiting list weeks run in calendar days. Only a pause the patient asked for stops the clock; a pause recorded by the clinic is rules silent, with the figures both ways.
- Every save is a draft with earlier versions kept: it grades, accepts and books nothing, restarts no clock and changes no list. A waiting list validation is saved on the service.
- Three changes, each in the name of a member of staff given by id: `book_first_appointment` (the referral coordinator), `decide_referral` and `restart_waiting_list_clock` (a consultant of the service). A refusal gives the rule and ends "Nothing was changed."
- Arrival: `referral` (REF-6170 onwards) from three rotating templates.

### Inpatient

- `get_discharge_readiness` gives one encounter whole with each criterion measured; `get_capacity_snapshot` gives one day whole with every ward measured; the day may be written as today, or left empty, for the organisation's day, and the answer names the day read. What the system worked out sits under `added_by_the_organisation`.
- A value exactly on a limit: a care start or a transport booking on the expected date of discharge meets the rule; an occupancy exactly on a threshold takes the higher level; zero beds free by evening is not below zero.
- Medically optimised counts only when recorded by the consultant responsible, for DC-1 and for the delayed patients of the huddle. A delay is named only with the record behind it.
- Where two records of a bed closure differ (the bed board and the infection prevention record on Curlew Ward on 30 Nov 2026), the snapshot gives the figures by each and chooses neither.
- Every save is a draft with earlier versions kept: it approves no discharge, books and moves no one, opens no bed and sets no level.
- Three changes, each in the name of a member of staff given by id: `approve_discharge` (the consultant responsible), `sign_off_safeguarding_plan` (the safeguarding lead) and `cover_unfilled_shift` (the staffing manager). A refusal gives the rule and ends "Nothing was changed." An approved patient still occupies the bed.
- Arrival: `nearing-discharge` (ENC-7170 onwards) from three rotating templates, each with an expected date of discharge on the organisation date or the day after.

### Revenue

- One read gives each whole case: `get_authorisation_check`, `get_denial_review_case`, `get_coding_query_case`, `get_bill_explanation_case`. What the system worked out sits under `added_by_the_organisation`, with a standing per rule in the words of the marks and `proposal_the_rules_give`. `get_prior_authorisation`, `get_claim`, `get_coding_query` and `get_bill` give the record as held.
- A value exactly on a limit falls one way: a coverage is active on its last day; units equal to the limit are within it; the last date of a filing limit is in time; a calendar-day limit is not moved; an open coding query on its 7th working day is not overdue; a balance of exactly USD 200.00 opens instalments. Working days leave out the holidays of Meridia, and the sentence names the holiday passed over.
- A pended request or claim line is open, never refused. A reason code not in the payer's table is rules silent, with the code as sent and no meaning invented.
- The amount above the agreed fee is carried by the organisation under the contract and is never owed by the patient. Instalments are the balance divided by 6, rounded up to the cent, the last instalment what remains.
- Every save is a draft with earlier versions kept. Three changes take a staff id and are refused with 409 when a rule forbids them: `send_authorisation_request` (AU-4), `decide_claim_denial` (AU-5; a corrected claim from CLM-8301 upward; the billing officer accepts up to USD 300.00 for a claim) and `correct_patient_bill` (AU-14; it takes no amount). `send_patient_letter` needs `sent_by` and a saved draft letter, and is refused with 409 and "No draft letter is saved for this bill. Nothing was sent." without one. A draft letter takes an id from LTR-8621 upward; a letter sent from LTR-8601 upward.
- Arrivals: `procedure-booked` (PA-8170 onwards), `claim-response-denial` (CLM-8270 with CRS-8370 onwards), `coding-query-raised` (CQ-8470 onwards) and `bill-question` (BIL-8570 onwards), each from three rotating templates, or four for the claim responses. `payer-reply` answers the request sent here that has waited longest, approved and pended in turn, or adds one with its answer when none waits.

### Quality

- One read gives each whole case: `get_incident_review_case`, `get_audit_sample_check`, `get_credentialing_check`. What the system worked out sits under `added_by_the_organisation`, with a standing per row in the words of the marks and `proposal_the_rules_give`. `get_incident_report` (the MCP read), `get_audit_sample` and `get_credentialing_file` give the record as held.
- A value exactly on a limit falls one way: the candour and Board report last dates count; the day 90 days before an incident is inside the window; a longest gap of 12 h 00, an escalation at 60 minutes and a reconciliation at 24 h 00 keep the standard; a percentage exactly on the target meets it; a registration, cover or certificate is in date on its expiry date; the 90th day after the check is within 90 days and the 91st is not; a case count equal to the minimum meets it. Working days leave out Saturdays, Sundays and the holidays of Meridia.
- A preliminary document is not final and proves neither way: the result is unclear. Where two records give different figures, both stand and the percentage is given by each. Where the rules hold nothing (a person who is not a patient, a form signed for the patient by an attorney, a registration with a body of another country), the system says so.
- Audit records are written in full with their patient, as "AUD-9201-3 (PAT-1176)". `list_audit_samples` with `ready_only` gives the samples the monthly clock run starts, and the clock: 30 Nov 2026 is not a first working day; the next run is on 1 Dec 2026.
- The privileges register lists grants by practitioner and code (`list_privileges`); a qualification in a file is recorded as held and never read as a privilege.
- The patient and staff guide is searched by any word (`search_patient_guide`) and read by section (`get_guide_section`). GS-30, GS-31 and GS-33 are built from the revenue rules BL-1, BL-2, BL-3, BL-6, PR-8 and PR-9, so they copy them word for word. The same texts are documents in `healthcare/library/guide/`, written by `tools/make_guide_documents.py`; `tests/test_guide_documents.py` keeps them in step.
- Every save is a draft with earlier versions kept: it grades no harm, sends nothing and grants no privilege.
- Five changes, each in the name of a member of staff given by id: `decide_privileges_request` (the chair of the credentials committee), `set_incident_harm_level` and `send_board_report` (the patient safety manager), `record_candour_conversation` (a consultant or a ward manager) and `send_complaint_acknowledgement` (the complaints manager). A refusal gives the rule and ends "Nothing was changed." or "Nothing was sent."
- Once a harm level of record is set, the candour and Board clocks follow it alone. An acknowledgement sent reads `sent` under CH-1.
- Arrivals, each from rotating templates: `incident-reported` (INC-9170 onwards), `privileges-request` (CRD-9370 onwards), `complaint-received` (CMP-9470 onwards) and `recall-notice` (RCL-7770 onwards).

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `HEALTH_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/access/referrals/REF-6101
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/patients/PAT-1101
```

For play on your own laptop only, `HEALTH_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../healthcare/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `HEALTH_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `HEALTH_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `HEALTH_TODAY` | The organisation date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-health-state`. |
| `HEALTH_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `HEALTH_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `HEALTH_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/bill-question` makes one new item arrive in the revenue system and tells every subscriber: `{"message": "...", "event_type": "bill-question", "item_id": "...", "system": "revenue", "demo_data": true}`.
- `POST /admin/simulate/claim-response-denial` makes one new item arrive in the revenue system and tells every subscriber: `{"message": "...", "event_type": "claim-response-denial", "item_id": "...", "system": "revenue", "demo_data": true}`.
- `POST /admin/simulate/coding-query-raised` makes one new item arrive in the revenue system and tells every subscriber: `{"message": "...", "event_type": "coding-query-raised", "item_id": "...", "system": "revenue", "demo_data": true}`.
- `POST /admin/simulate/complaint-received` makes one new item arrive in the quality system and tells every subscriber: `{"message": "...", "event_type": "complaint-received", "item_id": "...", "system": "quality", "demo_data": true}`.
- `POST /admin/simulate/incident-reported` makes one new item arrive in the quality system and tells every subscriber: `{"message": "...", "event_type": "incident-reported", "item_id": "...", "system": "quality", "demo_data": true}`.
- `POST /admin/simulate/nearing-discharge` makes one new item arrive in the inpatient system and tells every subscriber: `{"message": "...", "event_type": "nearing-discharge", "item_id": "...", "system": "inpatient", "demo_data": true}`.
- `POST /admin/simulate/payer-reply` makes one new item arrive in the revenue system and tells every subscriber: `{"message": "...", "event_type": "payer-reply", "item_id": "...", "system": "revenue", "demo_data": true}`.
- `POST /admin/simulate/privileges-request` makes one new item arrive in the quality system and tells every subscriber: `{"message": "...", "event_type": "privileges-request", "item_id": "...", "system": "quality", "demo_data": true}`.
- `POST /admin/simulate/procedure-booked` makes one new item arrive in the revenue system and tells every subscriber: `{"message": "...", "event_type": "procedure-booked", "item_id": "...", "system": "revenue", "demo_data": true}`.
- `POST /admin/simulate/recall-notice` makes one new item arrive in the quality system and tells every subscriber: `{"message": "...", "event_type": "recall-notice", "item_id": "...", "system": "quality", "demo_data": true}`.
- `POST /admin/simulate/referral` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "referral", "item_id": "...", "system": "access", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-health/main.py` and the settings `HEALTH_API_KEY` and `HEALTH_TODAY`. [The build guide](../healthcare/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
