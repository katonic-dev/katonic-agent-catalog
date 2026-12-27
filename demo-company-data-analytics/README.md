# Tarnwell Group data and analytics systems (simulated)

Tarnwell Group is simulated, and so is every employee, table, column, pipeline, query, dashboard, metric, model and record in this service. Nothing here describes a real company, a real product or a real person.

This is one small service that plays the data and analytics systems of Tarnwell Group, the simulated company whose finance, HR, procurement, sales, customer service and legal systems run in [demo-company](../demo-company/README.md), so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real data and analytics department keeps separate systems. It is built on the same skeleton as [the simulated university](../demo-university/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the data and analytics pack](../data-analytics/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| catalogue | `/catalogue` | The data catalogue: the data domains with their owners, and beside them the tables and columns, their classifications and certification, the lineage, the glossary and the data policies the agents read | 35 |
| warehouse | `/warehouse` | The data warehouse: the compute pools with their size and owner, and beside them the query history, the billing, the grants on data sets, the access requests and the table profiles the agents read | 28 |
| pipelines | `/pipelines` | Pipelines and data quality: the pipelines with their schedule and owner, and beside them the run logs, the transformation code, its tests and pull requests, the schema changes, the quality checks, the monitor alerts and the incidents the agents read | 47 |
| reporting | `/reporting` | Reporting and metrics: the dashboards and reports with their owners, and beside them the view logs, the semantic model, the metric definitions and time series, and the analytics requests the agents read | 51 |
| models | `/models` | The model registry: the machine learning models with their owners, and beside them the registry entries, evaluation results, deployment records, monitoring metrics and training data profiles the agents read | 23 |
| masterdata | `/masterdata` | The master data hub: the master data entities with their stewards, and beside them the golden records, the candidate match pairs, the match rules and the reference code lists the agents read | 15 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

[SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## One company, more than one service

- The register is the company's own. The entities, departments, cost centres, grades and employees here are a copy of `demo-company`'s register, with the same ids and values, written by `python tools/copy_register.py` and held to it by `tests/test_one_company.py`. People only this service's records name have ids `demo-company` does not use: EMP-3720 to EMP-3739.
- Every service of the company takes the same date setting, `COMPANY_TODAY`, so a date in one is the same day in the others.
- No id of this service is an id of `demo-company` outside the register: every rule id starts with `DT-`, and every record prefix is one `demo-company` does not use. `tests/test_one_company.py` builds both and fails on any shared id.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: days, working days, hours, counts, percentages, amounts and differences are returned as figures, each with a sentence where a rule turns on it.
- Each agent reads one whole case in one read. What the system worked out sits under `added_by_the_company`: the facts the reply opens with, and one measure for each rule or item with a standing in the words of the agent's marks, a sentence and a source.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A save is refused with 422, and nothing is saved, when an item, what the records show, a source or the author is blank, when two of its rows are about the same item, when a row is about no item of the record's review, or when any of its texts holds half of a character pair (`\ud800` in JSON), which cannot be written. A save with no author is stored as `agent`. Where a state file holds a draft with such a half, the list of drafts shows it as the replacement character, U+FFFD. No agent grants, merges, publishes, retires or signs anything. A named member of staff does, with an operation marked (change), and only in this simulated company. No operation reruns a pipeline, retrains or deploys a model, resizes a warehouse or deletes anything. A change names the member of staff by employee id in `decided_by` and, where it rests on an agent's draft, the draft's version in `draft_version`. A draft is kept as it was sent, right or wrong; the change compares it with the records as they stand and is refused where the two differ. A refusal gives the reason and ends by saying that nothing was done.

### Data catalogue

- A data domain's owner is an employee of the company's register, and the system gives the owner by id.
- `get_council_pack` gives one pack whole, with each agenda item measured. `save_council_pack` saves a draft for the chief data officer and changes nothing else. `POST /admin/simulate/council-pack` drafts a new pack from DTGC-901.
- `get_data_product_request` gives one request whole, with each part of the specification measured. `save_product_specification` saves a draft for the domain owner and changes nothing else. `POST /admin/simulate/data-product-request` opens a new request from DTPS-901.
- `search_data_pages` searches the data pages, which are the clauses of the data policy DTPL-1 to DTPL-8, the data standards DTSD-1 to DTSD-8 and the glossary terms DTG-1 to DTG-8 together, and returns each matching page whole; `get_data_page` reads one by its id. Neither compares two pages: DTPL-4 and DTSD-5 give different periods for personal data in a reporting copy, on purpose, and no page speaks of production data in a test environment or of how long a column name may be.
- `get_catalogue_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Two operations of the data catalogue are changes, and no agent holds one. `publish_table_description` writes the description of a queued table in the name of its data steward, from a saved draft. `certify_table` marks a table certified in the name of the data governance lead, once the table is described, a quality check covers it and no scanned column is left to classify. The documentation request DTDR-405 and the tables DTT-24 and DTT-25 are there to try them on.
- `get_lineage_check_review` gives one lineage check whole, with each critical table of its domain and each dashboard that reads one traced back to source. `save_lineage_gap_list` saves a draft for the data steward and changes nothing else. `POST /admin/simulate/lineage-check` opens a new check from DTLC-901.
- `get_table_doc_question` gives a queued table's code and queries and the closed lists for the business term and the grain, and names no person. `get_table_doc_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the code or the queries as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none, not unique when two rows of the sample share the grain. Every column is described from the column dictionary, and a column it does not cover is named. `POST /admin/simulate/table-to-document` queues a new request from DTDR-901.
- `get_find_request_review` gives one find request whole with every table and dashboard tagged with its topic, each with its owner, last refresh, certification and use, marked trusted, not certified, stale or owner missing. `save_asset_list` saves a draft for the requester and changes nothing else. `POST /admin/simulate/find-request` records a new request from DTA-901.

### Data warehouse

- A compute pool's owner is an employee of the company's register, and the system gives the owner by id.
- `get_billing_month_review` gives one billing month whole with its cost breakdown worked out: spend by team and by workload, the three costliest lines, the change from the month before with every line that rose by more than 25 percent and by more than USD 250, and the savings options with their savings. `save_cost_breakdown` saves a draft for the data platform owner and changes nothing else. `POST /admin/simulate/cost-review` opens a new billing month from DTC-901.
- `get_access_request_review` gives one access request whole with its check worked out: whether the policy allows it, the least access that meets the purpose, whether the days are within the policy, and the approvals required. `save_access_check` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/access-request` records a new request from DTY-901.
- `get_warehouse_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Three operations of the data warehouse are changes, and no agent holds one: `decide_access_request`, `decide_recertified_grant` and `confirm_field_classification`. Each names the member of staff who decides and the saved draft the decision rests on, and is refused when a rule or a record forbids it. The access requests DTY-805 to DTY-809, the recertification DTRT-504 with the grants DTGR-10 to DTGR-14, and the field scan DTPF-404 are there to try them on.
- `confirm_field_classification` writes the classification register, which is the data catalogue's. A column confirmed as personal makes its table personal, and a request that waits on the table is judged by the policy for personal data.
- `get_field_scan_review` gives one field scan whole, with each column measured against the personal data patterns and the classification register. `save_field_check_list` saves a draft for the privacy steward and changes nothing else. `POST /admin/simulate/field-scan` makes a new scan from DTPF-901.
- `get_recertification_review` gives one access recertification whole, with each grant on the owner's restricted and personal tables. `save_recertification_list` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/access-recertification` opens a new recertification from DTRT-901.

### Pipelines and data quality

- A pipeline's owner is an employee of the company's register, and the system gives the owner by id.
- `get_quality_incident_review` gives one quality incident whole with its brief worked out: the first bad run from the monitor's readings, a reading exactly on the limit counting as within it; the likely cause from the change log between the last good run and the first bad run; and the tables built from the monitored table by the lineage and the dashboards that read any of them, each with its owner or with no owner on file. `save_quality_incident_brief` saves a draft for the data engineer and changes nothing else. `POST /admin/simulate/quality-incident` opens a new incident from DTI-901.
- `get_column_profile_review` gives one column profile whole with a check proposed for each critical column: unique for the key, accepted values for a column that held six values or fewer, and a limit on empty values of twice the highest daily share for the others, each with the history behind it; a column a monitor already watches, one with too short a history and one whose history is unsettled are marked. `save_check_proposal` saves a draft for the data owner and changes nothing else. `POST /admin/simulate/column-profile` makes a new profile from DTQ-901.
- `get_quality_scorecard_review` gives one quality scorecard whole, with each quality dimension of its domain's month and each open incident, oldest first. `save_quality_scorecard` saves a draft for the domain owner and the chief data officer and changes nothing else. `POST /admin/simulate/quality-scorecard` opens a new scorecard from DTSC-901.
- `get_pipelines_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- Four operations of this system are changes, made in the name of a member of staff and given to no agent: `decide_schema_change`, `send_change_notice`, `decide_check_proposal` and `close_quality_incident`. An approval opens a notice from DTCN-791, and a check switched on is a monitor from DTN-91. No pipeline runs, no table is altered and no message leaves.
- The changes are tried on the records DTS-608 to DTS-613, DTCN-704 to DTCN-706, DTQ-505, DTQ-506, DTI-406 and DTI-407, which no agent's case uses. A decision on another record changes what an agent reads: `POST /admin/reset/pipelines` gives the start back.
- `get_failed_run_review` gives one failed run whole with its brief worked out: the failing step with its error, the code changes and the source schema changes the change log holds between the last good run and the failed run, and the fix the known errors list gives for the error. A run that did not fail answers 404 as a failed run. `save_failed_run_brief` saves a draft for the data engineer and changes nothing else. `POST /admin/simulate/failed-run` records a new failed run from DTR-901.
- `get_new_source_review` gives one new source whole, with the key, each column and the load pattern. `save_onboarding_plan` saves a draft for the data engineer and changes nothing else. `POST /admin/simulate/new-source` profiles a new source from DTNS-901.
- `get_schema_change_review` gives one proposed schema change whole with every downstream asset by the column-level lineage, each marked breaks, owner missing or unaffected, with its owner and its use over the last 30 days. `save_schema_impact_report` saves a draft for the change approver and changes nothing else. `POST /admin/simulate/schema-change` records a new proposed change from DTS-901.
- `get_change_notice_review` gives one change notice whole, with the change, each consumer that breaks and the migration. `save_change_notice` saves a draft for the change owner and changes nothing else. `POST /admin/simulate/change-notice` adds a notice to draft from DTCN-901.
- `get_pull_request_coverage` gives one pull request whole, with each changed model and each critical model downstream. `save_coverage_check` saves a draft for the reviewer and changes nothing else. `POST /admin/simulate/transformation-pull-request` opens a new pull request from DTPR-901.

### Reporting and metrics

- A dashboard's owner is an employee of the company's register, and the system gives the owner by id.
- `get_analysis_review` gives one drafted analysis whole with its query check worked out: the tables against certification, the metric against its definition, each join against the unique key of the table it joins to, the standard filters, and the stated total against the certified figure. `save_query_check` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/analysis-drafted` puts a new analysis forward from DTAN-901.
- `get_triage_question` gives a request's words and the closed lists for the request type and the existing report, and names no person. `get_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the request as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits or no report when the answer says none. `POST /admin/simulate/analytics-request` adds a new request from DTRQ-901.
- `get_question_answer_question` gives a business question's own words and the closed lists for the metric, the breakdown and the period, and names no person. `get_question_answer_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the question as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none, not a breakdown when the metric has no such breakdown. From proposed picks the system writes the query from the metric's definition, checks that it reads only certified mart tables classified internal, and only then runs it. `POST /admin/simulate/question-asked` asks a new question from DTJ-901.
- `get_conflict_scan_review` gives one conflict scan whole, with each name clash, each duplicated logic and each consistent name of its domain, every use with its owner. `save_conflict_list` saves a draft for the governance office and changes nothing else. `POST /admin/simulate/conflict-scan` opens a new scan from DTMC-901.
- `get_retirement_review` gives one retirement review whole, with every dashboard of its workspace: its owner, its last view, its views in the window and the tables it reads. `save_retirement_list` saves a draft for the BI lead and changes nothing else. `POST /admin/simulate/retirement-review` opens a new review from DTRV-901.
- `get_summary_question` gives an edition's cells and notes and the closed lists for the headline and the explanation, and names no person. `get_summary_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the edition as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits or no note when the answer says none; and checks every number of the note picked against the cells. `POST /admin/simulate/edition-published` publishes a new edition from DTPB-901.
- `get_reporting_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- `decide_dashboard_retirement` retires or keeps one dashboard of a retirement review: the BI lead decides, and the owner on file confirms. It is a change, given to no agent. A dashboard that is retired carries `retired_on` and stays in the inventory. `SCENARIOS.md` gives the cases, on DTRV-305.
- `get_movement_review` gives one movement request whole with its breakdown worked out: the total change, each region's and each channel's share of it, and the members that moved against it. `save_movement_breakdown` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/movement-asked` asks a new request from DTKM-901.
- `get_metric_definition_question` gives a request's words, SQL and calculations and the closed lists for the business term and the formula, and names no person. `get_metric_definition_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the request, the SQL or a calculation as whole words, three letters or figures or more, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. `POST /admin/simulate/metric-definition` opens a new request from DTMQ-901.
- `get_reconciliation_review` gives one reconciliation request whole, with the gap split into the parts made by filters, timing, date basis, source table and definition, and what is left. `save_reconciliation` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/figures-differ` raises a new request from DTRC-901.
- `get_semantic_request_review` gives one semantic model request whole, with each join, measure and dimension of its domain's query log, each join that may multiply rows flagged. `save_semantic_model` saves a draft for the analytics engineer and changes nothing else. `POST /admin/simulate/semantic-request` raises a new request from DTSM-901.

### Model registry

- A model's owner is an employee of the company's register, and the system gives the owner by id.
- `get_models_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- `sign_model_record` signs the model record of a registry entry in the name of its owner, who fills a blank intended use or blank limits in their own words. It is a change, given to no agent, and it validates and deploys nothing. `SCENARIOS.md` gives the cases, DTMD-703 to DTMD-706.
- `get_monitoring_week_review` gives one monitoring week whole with its drift brief worked out: the index of each input against the training baseline, the week's performance against its baseline and the tolerance, and the retrain-or-hold note. `save_drift_brief` saves a draft for the model owner and changes nothing else. `POST /admin/simulate/monitoring-week` closes a new week from DTO-901.
- `get_model_record_request` gives one request whole, with each field of the record filled or marked blank. `save_model_record` saves a draft for the model owner and changes nothing else. `POST /admin/simulate/model-record` opens a new request from DTMD-901.
- `get_registry_gap_review` gives one review whole, with each deployed entry checked. `save_registry_gap_list` saves a draft for the machine learning lead and changes nothing else. `POST /admin/simulate/registry-gap-review` opens a new review from DTGP-901.
- `get_datasheet_request` gives one request whole, with each field of the datasheet filled or marked blank. `save_datasheet` saves a draft for the data set owner and changes nothing else. `POST /admin/simulate/datasheet-request` opens a new request from DTDH-901.

### Master data hub

- A master data entity's steward is an employee of the company's register, and the system gives the steward by id.
- `get_masterdata_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record is named by the refusal of the change.
- `decide_match_pair` merges a pair of master records or keeps it apart in the name of the steward, and `decide_code_list_version` takes or holds a new version of a code list in the name of its owner. Both are changes, given to no agent. No record is deleted, no table changes, and a new version is not loaded. `SCENARIOS.md` gives the cases, DTMB-304, DTRL-604 and DTRL-605.
- `get_match_review` gives one match review whole, with each candidate pair scored. `save_match_proposal` saves a draft for the steward and changes nothing else. `POST /admin/simulate/match-review` opens a new review from DTMB-901.
- `get_code_list_review` gives one code list review whole, with each code the new version adds, renames or retires. `save_code_change_list` saves a draft for the reference data owner and changes nothing else. `POST /admin/simulate/code-list-review` opens a new review from DTRL-901.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/catalogue/data-domains/DTD-1
curl -H "Authorization: Bearer <key>" http://localhost:8080/catalogue/data-domains
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. The tests of each workflow prove the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id is on it. `tests/test_agent_folders.py` checks every agent folder in `../data-analytics/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-data-analytics-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/access-recertification` makes one new item arrive in the warehouse system and tells every subscriber: `{"message": "...", "event_type": "access-recertification", "item_id": "...", "system": "warehouse", "demo_data": true}`.
- `POST /admin/simulate/access-request` makes one new item arrive in the warehouse system and tells every subscriber: `{"message": "...", "event_type": "access-request", "item_id": "...", "system": "warehouse", "demo_data": true}`.
- `POST /admin/simulate/analysis-drafted` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "analysis-drafted", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/analytics-request` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "analytics-request", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/change-notice` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "change-notice", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/code-list-review` makes one new item arrive in the masterdata system and tells every subscriber: `{"message": "...", "event_type": "code-list-review", "item_id": "...", "system": "masterdata", "demo_data": true}`.
- `POST /admin/simulate/column-profile` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "column-profile", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/conflict-scan` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "conflict-scan", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/cost-review` makes one new item arrive in the warehouse system and tells every subscriber: `{"message": "...", "event_type": "cost-review", "item_id": "...", "system": "warehouse", "demo_data": true}`.
- `POST /admin/simulate/council-pack` makes one new item arrive in the catalogue system and tells every subscriber: `{"message": "...", "event_type": "council-pack", "item_id": "...", "system": "catalogue", "demo_data": true}`.
- `POST /admin/simulate/data-product-request` makes one new item arrive in the catalogue system and tells every subscriber: `{"message": "...", "event_type": "data-product-request", "item_id": "...", "system": "catalogue", "demo_data": true}`.
- `POST /admin/simulate/datasheet-request` makes one new item arrive in the models system and tells every subscriber: `{"message": "...", "event_type": "datasheet-request", "item_id": "...", "system": "models", "demo_data": true}`.
- `POST /admin/simulate/edition-published` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "edition-published", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/failed-run` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "failed-run", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/field-scan` makes one new item arrive in the warehouse system and tells every subscriber: `{"message": "...", "event_type": "field-scan", "item_id": "...", "system": "warehouse", "demo_data": true}`.
- `POST /admin/simulate/figures-differ` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "figures-differ", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/find-request` makes one new item arrive in the catalogue system and tells every subscriber: `{"message": "...", "event_type": "find-request", "item_id": "...", "system": "catalogue", "demo_data": true}`.
- `POST /admin/simulate/lineage-check` makes one new item arrive in the catalogue system and tells every subscriber: `{"message": "...", "event_type": "lineage-check", "item_id": "...", "system": "catalogue", "demo_data": true}`.
- `POST /admin/simulate/match-review` makes one new item arrive in the masterdata system and tells every subscriber: `{"message": "...", "event_type": "match-review", "item_id": "...", "system": "masterdata", "demo_data": true}`.
- `POST /admin/simulate/metric-definition` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "metric-definition", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/model-record` makes one new item arrive in the models system and tells every subscriber: `{"message": "...", "event_type": "model-record", "item_id": "...", "system": "models", "demo_data": true}`.
- `POST /admin/simulate/monitoring-week` makes one new item arrive in the models system and tells every subscriber: `{"message": "...", "event_type": "monitoring-week", "item_id": "...", "system": "models", "demo_data": true}`.
- `POST /admin/simulate/movement-asked` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "movement-asked", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/new-source` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "new-source", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/quality-incident` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "quality-incident", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/quality-scorecard` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "quality-scorecard", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/question-asked` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "question-asked", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/registry-gap-review` makes one new item arrive in the models system and tells every subscriber: `{"message": "...", "event_type": "registry-gap-review", "item_id": "...", "system": "models", "demo_data": true}`.
- `POST /admin/simulate/retirement-review` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "retirement-review", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/schema-change` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "schema-change", "item_id": "...", "system": "pipelines", "demo_data": true}`.
- `POST /admin/simulate/semantic-request` makes one new item arrive in the reporting system and tells every subscriber: `{"message": "...", "event_type": "semantic-request", "item_id": "...", "system": "reporting", "demo_data": true}`.
- `POST /admin/simulate/table-to-document` makes one new item arrive in the catalogue system and tells every subscriber: `{"message": "...", "event_type": "table-to-document", "item_id": "...", "system": "catalogue", "demo_data": true}`.
- `POST /admin/simulate/transformation-pull-request` makes one new item arrive in the pipelines system and tells every subscriber: `{"message": "...", "event_type": "transformation-pull-request", "item_id": "...", "system": "pipelines", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company-data-analytics/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build guide](../data-analytics/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
