# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, table, column, pipeline, query, dashboard, metric, model and record below.

This page lists every case the simulated company's data and analytics systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [catalogue](#data-catalogue-system-catalogue), [warehouse](#data-warehouse-system-warehouse), [pipelines](#pipelines-and-data-quality-system-pipelines), [reporting](#reporting-and-metrics-system-reporting), [models](#model-registry-system-models), [masterdata](#master-data-hub-system-masterdata).

## Data catalogue (system: catalogue)

The data catalogue: the company's data domains and who owns each, the tables and columns of the warehouse with their owners, classifications and certification, the lineage from source to report, and the data policies, standards and glossary. Each part an agent reads sits beside these, with its own section below.

### Data domains

| What | Ids | Notes |
|---|---|---|
| Data domains | DTD-1 to DTD-6 | DTD-1 Sales; DTD-2 Finance; DTD-3 Operations; DTD-4 Customer service; DTD-5 Field service; DTD-6 People |

- `get_data_domain` with `DTD-1` gives Sales.
- `get_data_domain` with `DTD-999` answers 404: "No data domain with id DTD-999. The data domains are DTD-1 to DTD-6."

### Tables

The tables of the warehouse are the company's shared map of its data: the agents of every system name a table by its id. Each has its schema, domain, layer, owner and steward, classification, certification, refresh, the pipeline that loads or builds it, the tables it is built from (its lineage) and its columns, each column marked where the classification register holds it as personal data.

| What | Ids | Notes |
|---|---|---|
| Source tables | DTT-1 to DTT-5 | Loaded by the pipelines DTP-1 to DTP-5: DTT-1 raw.OrderLines; DTT-2 raw.LedgerEntries; DTT-3 raw.StockMovements; DTT-4 raw.ServiceVisits; DTT-5 raw.Customers |
| Core and mart tables | DTT-11 to DTT-22 | Built from the source tables: DTT-11 sales.Orders; DTT-12 sales.OrderLines; DTT-13 sales.Customers; DTT-14 sales.DailyRevenue; DTT-15 finance.LedgerEntries; DTT-16 finance.MonthEndBalances; DTT-17 ops.StockMovements; DTT-18 ops.StockCover; DTT-19 service.Visits; DTT-20 service.VisitPerformance; DTT-21 sales.RegionTargets, uploaded each month with no lineage on file; DTT-22 people.Headcount |
| Sandbox table | DTT-23 | sandbox.OrdersCopy, an analyst's copy of sales.Orders, not certified |

- `list_tables` lists them; `get_table` with `DTT-11` gives sales.Orders, built from DTT-1.

## Data warehouse (system: warehouse)

The data warehouse: the compute pools that run the company's queries, each with its size and owner, the query history and the billing by team and workload, the grants on data sets and the access requests, and the profiles of tables and sources. Each part an agent reads sits beside these, with its own section below.

### Compute pools

| What | Ids | Notes |
|---|---|---|
| Compute pools | DTW-1 to DTW-3 | DTW-1 Reporting pool; DTW-2 Loading pool; DTW-3 Data science pool |

- `get_compute_pool` with `DTW-1` gives Reporting pool.
- `get_compute_pool` with `DTW-999` answers 404: "No compute pool with id DTW-999. The compute pools are DTW-1 to DTW-3."

## Pipelines and data quality (system: pipelines)

The pipelines and data quality system: the pipelines that load and transform the company's data, each with its schedule and owner, their run logs, the transformation code with its tests and pull requests, the schema changes, and the quality checks, monitor alerts and incidents. Each part an agent reads sits beside these, with its own section below.

### Pipelines

| What | Ids | Notes |
|---|---|---|
| Pipelines | DTP-1 to DTP-5 | DTP-1 Order lines load; DTP-2 Ledger load; DTP-3 Stock movements load; DTP-4 Service visits load; DTP-5 Customer records load |

- `get_pipeline` with `DTP-1` gives Order lines load.
- `get_pipeline` with `DTP-999` answers 404: "No pipeline with id DTP-999. The pipelines are DTP-1 to DTP-5."

### Quality incidents

A monitor watches one measure of one table on each run of the pipeline that builds it, against a limit: at least so many rows loaded, or at most so much of a column left empty. A quality incident is opened from a monitor's alert. The brief finds the first bad run in the monitor's readings, the likely cause in the change log between the last good run and the first bad run, and the tables and dashboards the incident reaches by the lineage of the data catalogue. The cases are DTI-401 to DTI-404, from the monitors DTN-1 to DTN-4, over the runs DTR-101 to DTR-134 and the changes DTK-1 and DTK-2. Data Quality Incident Brief works here.

`get_quality_incident_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_quality_incident_rules` gives the rules. `list_monitors` lists the monitors with their readings, and `list_tables` of the data catalogue the tables with their lineage.

#### The rules of a quality incident brief

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-QI-1 | The first bad run: The first bad run is the first run of the unbroken stretch of runs, up to the latest, whose reading breaks the monitor's limit. A reading exactly on the limit does not break it. Where every run of the run log breaks the limit, the first bad run is earlier than the log and is not found. | A reading exactly on the limit does not break it; where every run of the log breaks the limit, the first bad run is not found. |
| DT-QI-2 | The likely cause: The likely cause is a change the change log holds for the pipeline after the last good run started and up to the start of the first bad run: a source schema change or a code change. Where the log holds none, or the first bad run is not found, the cause is not on file. | A change is the likely cause only when it falls after the last good run started and up to the start of the first bad run. |
| DT-QI-3 | The affected tables: The affected tables are every table built from the monitored table, near or far, by the lineage of the data catalogue, each with its owner. | None. |
| DT-QI-4 | The affected dashboards: The affected dashboards are every dashboard that reads the monitored table or an affected table, each with its owner. A table or a dashboard with no owner on file is named for the data governance lead. | None. |

#### Data Quality Incident Brief

Table heading `Draft quality incident brief. For the data engineer. Not issued.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `found`, `not found`, `affected`, `none affected`, `owner missing`. Proposals, the first that applies: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`; `for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing`; otherwise `for the data engineer, act on the incident from the brief`. Saved with `save_quality_incident_brief` (draft); `list_quality_incident_briefs` lists the drafts. The agent's folder is [data-analytics/agents/data-quality-incident-brief](../data-analytics/agents/data-quality-incident-brief/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTI-401 | The whole brief on file. | DTI-401 from DTN-1, at least 400 rows loaded into DTT-11 sales.Orders; DTP-1 loaded 512 rows at 06:00 and 0 at 07:00 and 08:00; DTK-1, a source schema change seen at 06:40. | The brief holds the first bad run, its likely cause, and every affected table and dashboard with its owner. DT-QI-1 found: "DTR-105 of DTP-1 Order lines load, started 30 Nov 2026 at 07:00, is the first bad run, with 0 rows loaded, below the limit of at least 400 rows loaded. The run before it, DTR-104, started 30 Nov 2026 at 06:00, gave 512 rows loaded, within the limit." DT-QI-2 found: "Between the last good run DTR-104 and the first bad run DTR-105, the change log holds 1 change: DTK-1, a source schema change seen by the pipeline's schema reader on 30 Nov 2026 at 06:40: The column OrderDate of the order system's order lines changed type from date to text." Proposal: `for the data engineer, act on the incident from the brief`. |
| DTI-402 | A reading exactly on the limit; no change on file. | DTI-402 from DTN-2, at most 2.0% of CostCentre values of DTT-15 finance.LedgerEntries left empty; the nightly runs DTR-111 to DTR-115 gave 0.4%, 0.5%, 2.0%, 6.8% and 7.1%; the change log holds no change to DTP-2. | DT-QI-1 found: "DTR-114 of DTP-2 Ledger load, started 29 Nov 2026 at 02:00, is the first bad run, with 6.8% of CostCentre values left empty, above the limit of at most 2.0% of CostCentre values left empty. The run before it, DTR-113, started 28 Nov 2026 at 02:00, gave 2.0% of CostCentre values left empty, exactly the limit, which does not break it." DT-QI-2 not found: "The change log holds no change to DTP-2 Ledger load between the last good run DTR-113, started 28 Nov 2026 at 02:00, and the first bad run DTR-114, started 29 Nov 2026 at 02:00: the cause is not on file." Proposal: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`. |
| DTI-403 | Every run of the log breaking the limit. | DTI-403 from DTN-3, at most 1.0% of the movements of DTT-17 ops.StockMovements with no Site; the runs DTR-121 to DTR-124 gave 3.2%, 3.4%, 3.1% and 3.3%. | DT-QI-1 not found: "Every run of the run log breaks the limit: the first, DTR-121, started 30 Nov 2026 at 05:00, gave 3.2% of movements with no Site, above the limit of at most 1.0% of movements with no Site. The first bad run is earlier than the log and is not found." DT-QI-2 not found: "The first bad run is not found, so the window in which a change would sit is not known: the cause is not on file." Proposal: `for the data engineer, the records do not show the first bad run or its cause: look into it before acting`. |
| DTI-404 | A code change as the likely cause; a dashboard with no owner. | DTI-404 from DTN-4, at least 150 rows loaded into DTT-19 service.Visits; DTR-132 loaded 198 rows and DTR-133 41; DTK-2, a code change merged in between; DTB-6 Technician league table reads DTT-20 and has no owner. | DT-QI-4 owner missing: "2 dashboards read DTT-19 service.Visits or an affected table: DTB-3 Service visit performance, owned by Severin Hallam (EMP-3054); DTB-6 Technician league table, with no owner on file." Proposal: `for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing`. |

- `get_quality_incident_review` with `DTI-499` answers 404: "No quality incident with id DTI-499. The pipelines and data quality system holds no quality incident with that id. Nothing else was looked up and nothing was saved."

## Reporting and metrics (system: reporting)

The reporting and metrics system: the dashboards and reports of the company with their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics request queue. Each part an agent reads sits beside these, with its own section below.

### Dashboards

| What | Ids | Notes |
|---|---|---|
| Dashboards | DTB-1 to DTB-7 | The inventory of BI assets, each with its owner and the tables it reads. DTB-1 Daily orders; DTB-2 Stock cover; DTB-3 Service visit performance; DTB-4 Month-end close; DTB-5 Regional sales against target; DTB-6 Technician league table, which has no owner on file; DTB-7 Site stock board |

- `get_dashboard` with `DTB-1` gives Daily orders.
- `get_dashboard` with `DTB-999` answers 404: "No dashboard with id DTB-999. The reporting and metrics system holds no dashboard with that id."

## Model registry (system: models)

The model registry: the machine learning models the company has built, each with its owner, their registry entries and evaluation results, their deployment records and monitoring metrics, and the profiles of their training data. Each part an agent reads sits beside these, with its own section below.

### Models

| What | Ids | Notes |
|---|---|---|
| Models | DTM-1 to DTM-4 | DTM-1 Weekly demand forecast; DTM-2 Late delivery risk; DTM-3 Service visit duration; DTM-4 Stock-out risk |

- `get_model` with `DTM-1` gives Weekly demand forecast.
- `get_model` with `DTM-999` answers 404: "No model with id DTM-999. The models are DTM-1 to DTM-4."

## Master data hub (system: masterdata)

The master data hub: the company's master data entities (customers, suppliers and products), each with its steward, their golden records, the candidate match pairs and match rules, and the internal and external reference code lists. Each part an agent reads sits beside these, with its own section below.

### Master data entities

| What | Ids | Notes |
|---|---|---|
| Master data entities | DTE-1 to DTE-3 | DTE-1 Customer; DTE-2 Supplier; DTE-3 Product |

- `get_master_data_entity` with `DTE-1` gives Customer.
- `get_master_data_entity` with `DTE-999` answers 404: "No master data entity with id DTE-999. The master data entities are DTE-1 to DTE-3."
