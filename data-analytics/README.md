# AI agents for data and analytics: 34 examples with tests

Thirty-four AI agent examples for a data and analytics team: business questions answered from the semantic model with the query shown (text to SQL), data quality scorecards and incidents, failed pipeline runs, schema change impact, table documentation, access requests, model drift and more.

They are built on the Katonic platform and specified against the data and analytics systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md).

The company's data and analytics systems run with their tests in [demo-company-data-analytics](../demo-company-data-analytics/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the data and analytics department, and a named person decides. No agent changes data, reruns a pipeline, grants or revokes access, merges a record, publishes a metric, retrains or deploys a model, resizes a warehouse or deletes anything. The last line of every reply hands the decision to a named role.

## Three things to know before you read the table

- **Thirty-three workflows of fixed steps, five of them with a model step, and one chat agent.** A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved. Where a step reads free text, a model picks from a closed list and copies words, and code checks its answer before anything is saved. Data Standards and Glossary Q&A is a chat agent over the data and analytics department's own pages.
- **The system does the sums.** Days, working days, hours, counts, amounts and differences come from the company's data and analytics systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.**

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
| | **Questions and self-service analytics** | | |
| 1 | [Business Data Question Answer](agents/business-data-question-answer/) | Drafts the answer to a business question from the semantic model, with the query the system wrote and checked against the tables an answer may read, the tables it read and the metric's caveat, for an analyst to check before anyone shares it | Workflow, event-triggered |
| 2 | [Trusted Data Asset Finder](agents/trusted-data-asset-finder/) | Lists the tables and dashboards that already cover a topic, from the catalogue's tags, certification, refresh times and usage, each with its owner, last refresh and use, marked trusted, not certified, stale or owner missing | Workflow, event-triggered |
| 3 | [Analytics Request Triage](agents/analytics-request-triage/) | Prepares a triage note for a new analytics request, with the request type, an existing report that may answer it, the data needed and a size, each pick checked against the fixed lists, for the analytics lead | Workflow, event-triggered |
| 4 | [Analysis Query Check](agents/analysis-query-check/) | Checks a drafted analysis and its query against the metric definitions and the certified tables, with any uncertified table, metric worked out otherwise, join that multiplies rows, missing standard filter or total that does not match, for the analyst to fix | Workflow, event-triggered |
| | **Reports and dashboards** | | |
| 5 | [KPI Movement Breakdown](agents/kpi-movement-breakdown/) | Breaks down a metric's change between two months by region and channel, with each member's share of the change and the members that moved against it, for the analyst to explain | Workflow, event-triggered |
| 6 | [Dashboard Summary Draft](agents/dashboard-summary-draft/) | Drafts a short summary of what moved in a published operational dashboard, each figure tied to its cell, and checks every number of the note picked against the edition, for the report owner to edit and send | Workflow, event-triggered |
| 7 | [Dashboard Retirement Review](agents/dashboard-retirement-review/) | Lists the dashboards of a BI workspace with no views in the window, each with its owner, last view and the tables it reads, for the BI lead to decide on retirement and the owners to confirm | Workflow, event-triggered |
| | **Metrics and semantic layer** | | |
| 8 | [Report Figure Reconciliation](agents/report-figure-reconciliation/) | Splits the gap between two reports' figures for the same measure into filters, timing, date basis, source table and definition, with the size of each part and what is left unexplained, for the analyst to rule which is right | Workflow, event-triggered |
| 9 | [Semantic Model Draft](agents/semantic-model-draft/) | Drafts a semantic model of a domain from the query log, the tables' keys and the glossary, with the joins seen in use, measures, dimensions and synonyms, and flags each join that may multiply rows, for the analytics engineer to review and merge | Workflow, event-triggered |
| 10 | [Metric Definition Draft](agents/metric-definition-draft/) | Drafts a metric specification from the SQL and BI calculations behind a measure and the glossary, with the term, formula, grain, filters, owner and description, and checks the formula against the source SQL, for the metric owner | Workflow, event-triggered |
| 11 | [Conflicting Metric Check](agents/conflicting-metric-check/) | Lists the metrics of a domain shown under one name with different logic, or under different names with the same logic, across the semantic layer, dashboards and transformations, each use with its owner, for the governance office to rule | Workflow, event-triggered |
| | **Data quality and observability** | | |
| 12 | [Data Quality Incident Brief](agents/data-quality-incident-brief/) | Prepares the brief of a data quality incident from the monitor's readings, the run log, the change log and the lineage, with the first bad run, the likely cause with its evidence, and the affected tables and dashboards with their owners | Workflow, event-triggered |
| 13 | [Data Quality Rule Proposal](agents/data-quality-rule-proposal/) | Proposes data quality checks and thresholds for each critical column of a table from its profile, its value history and its usage, with the history behind each threshold, each column marked proposed, already checked, history too short or unsettled | Workflow, event-triggered |
| 14 | [Data Quality Scorecard](agents/data-quality-scorecard/) | Prepares a domain's monthly data quality scorecard, with the pass rate of each quality dimension against its target and its trend against the quarter before, and each open incident with its age, for the domain owner and the chief data officer | Workflow, event-triggered |
| | **Pipelines and transformations** | | |
| 15 | [Failed Pipeline Run Brief](agents/failed-pipeline-run-brief/) | Prepares the brief of a failed pipeline run from its steps and log, the change log and the known errors list, with the failing step and its error, the code and source schema changes since the last good run, and the suggested fix | Workflow, event-triggered |
| 16 | [Schema Change Impact Report](agents/schema-change-impact-report/) | Lists every downstream table, dashboard and model feature a proposed schema change reaches, from the column-level lineage, each marked breaks, owner missing or unaffected, with its owner and how often it was used | Workflow, event-triggered |
| 17 | [Transformation Test Coverage Check](agents/transformation-test-coverage-check/) | Lists the models a pull request to the transformation code changes with the tests each keeps, the models left with no test, the tests removed and the critical models downstream, with each model's recent incidents, for the reviewer | Workflow, event-triggered |
| 18 | [New Source Onboarding Plan](agents/new-source-onboarding-plan/) | Prepares the ingestion plan of a new source from the profile of a sample and its catalogue entry, with the key, each column's empty values, range and proposed check, the likely personal data fields and the load pattern, for the data engineer | Workflow, event-triggered |
| 19 | [Schema Change Notice](agents/schema-change-notice/) | Drafts the notice of an approved schema change, with what changes and when, each table, dashboard and model feature that breaks with its owner, and how a consumer migrates, for the change owner to edit and send | Workflow, event-triggered |
| | **Catalogue, documentation and lineage** | | |
| 20 | [Table Documentation Draft](agents/table-documentation-draft/) | Drafts a table's description from its transformation code and queries, with the business term, a grain checked against a sample of rows and every column described from the column dictionary, for the steward to approve | Workflow, event-triggered |
| 21 | [Data Standards and Glossary Q&A](agents/data-standards-and-glossary-qa/) | Answers a member of staff's question on the data policy, the data standards and the business glossary from the data pages only, with the page after every statement, in one of four answer states; it does not query data | Conversational, answering |
| 22 | [Lineage Gap Check](agents/lineage-gap-check/) | Lists the critical tables of a domain and the dashboards that read them whose lineage back to source is missing or broken, each with its owner and where the chain stops, for the data steward to investigate | Workflow, event-triggered |
| | **Access, privacy and sharing** | | |
| 23 | [Data Set Access Request Check](agents/data-set-access-request-check/) | Checks a request for read access to a data set against the access policy, with whether the policy allows it, the least access that meets the purpose, the duration and the approvals required, for the data owner to decide | Workflow, event-triggered |
| 24 | [Sensitive Data Access Recertification](agents/sensitive-data-access-recertification/) | Lists, for a data owner, the grants on restricted and personal tables unused for 90 days or held by someone whose department has changed, each with its last use, for the owner to revoke or keep | Workflow, event-triggered |
| 25 | [Personal Data Field Check](agents/personal-data-field-check/) | Lists the columns of a new or changed table that match a personal data pattern but are not classified as personal, with the pattern matched, for the privacy steward to confirm | Workflow, event-triggered |
| | **Master and reference data** | | |
| 26 | [Master Data Match Review](agents/master-data-match-review/) | Prepares a merge or keep proposal for each candidate match pair of customers, suppliers or products, with its score and the fields that agree and differ, and names the unclear ones, for the steward to merge or keep | Workflow, event-triggered |
| 27 | [Reference Code List Change Review](agents/reference-code-list-change-review/) | Lists the codes a new version of an external code list adds, renames and retires, with the internal codes, tables and dashboards that use each, and names the retired codes still in use, for the reference data owner | Workflow, event-triggered |
| | **Model operations and model records** | | |
| 28 | [Model Record Draft](agents/model-record-draft/) | Drafts the model record of one model version from the registry, with intended use, training data, metrics by segment, limits and owner, and marks each field the registry lacks as blank, for the model owner | Workflow, event-triggered |
| 29 | [Training Data Datasheet](agents/training-data-datasheet/) | Drafts the datasheet of a training data set, with its permitted uses, composition, collection, known gaps, personal data and owner, and marks each field the records lack as blank, for the data set owner | Workflow, event-triggered |
| 30 | [Model Drift Brief](agents/model-drift-brief/) | Prepares the weekly drift brief of a deployed model from its monitoring metrics and input distributions against the training baseline, with input drift, the change in performance and a retrain-or-hold note | Workflow, event-triggered |
| 31 | [Model Registry Gap Review](agents/model-registry-gap-review/) | Checks each model version deployed to an environment for an owner, a validation and a signed model record, and lists the gaps for the machine learning lead | Workflow, event-triggered |
| | **Data products, platform cost and the governance office** | | |
| 32 | [Data Platform Cost Breakdown](agents/data-platform-cost-breakdown/) | Prepares the month's breakdown of the data warehouse's compute spend from the query history, the bill and the warehouse settings, with spend by team and workload, the top cost drivers, the change from last month and the savings options | Workflow, event-triggered |
| 33 | [Data Governance Council Pack](agents/data-governance-council-pack/) | Prepares the monthly data governance council pack from the issue log, quality scorecards, policy exceptions and open access and lineage gaps, with each decision needed and each one carried over, for the chief data officer | Workflow, event-triggered |
| 34 | [Data Product Specification Draft](agents/data-product-specification-draft/) | Drafts a data product specification from a domain's tables, consumers, refresh history and quality checks, with schema, service level, checks, permitted uses and owner, for the domain owner to publish | Workflow, event-triggered |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's data and analytics systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The department's own pages, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-company-data-analytics/`](../demo-company-data-analytics/README.md) offers the first two routes, and its [scenario list](../demo-company-data-analytics/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every employee, table, column, pipeline, query, dashboard, metric, model and record of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor or standard named as a product in this pack is real.
