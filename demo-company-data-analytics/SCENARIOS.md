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

## Reporting and metrics (system: reporting)

The reporting and metrics system: the dashboards and reports of the company with their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics request queue. Each part an agent reads sits beside these, with its own section below.

### Dashboards

| What | Ids | Notes |
|---|---|---|
| Dashboards | DTB-1 to DTB-4 | DTB-1 Daily orders; DTB-2 Stock cover; DTB-3 Service visit performance; DTB-4 Month-end close |

- `get_dashboard` with `DTB-1` gives Daily orders.
- `get_dashboard` with `DTB-999` answers 404: "No dashboard with id DTB-999. The dashboards are DTB-1 to DTB-4."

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
