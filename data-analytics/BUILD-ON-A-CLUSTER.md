# Building the data and analytics pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company's data and analytics systems first, then their tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-company-data-analytics/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the service's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company-data-analytics/requirements-dev.txt`. Run the service's tests once, from `demo-company-data-analytics`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company-data-analytics/SCENARIOS.md) and hold each workflow's code to the service.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the service.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the data and analytics systems on the cluster

Deploy the service as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company-data-analytics/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <service>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <service>/<system>/openapi.json` answers for `catalogue`, `warehouse`, `pipelines`, `reporting`, `models`, `masterdata`.
- `GET <service>/catalogue/data-domains` with the key gives the data domains, and without the key gives 401.

## Step 2: 6 tool connections

In Control Room, Tools, import `<service>/<system>/openapi.json` once for each system the agents use (`catalogue`, `warehouse`, `pipelines`, `reporting`, `models`, `masterdata`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell Data and analytics: catalogue` | 35 |
| `Tarnwell Data and analytics: warehouse` | 28 |
| `Tarnwell Data and analytics: pipelines` | 47 |
| `Tarnwell Data and analytics: reporting` | 51 |
| `Tarnwell Data and analytics: models` | 23 |
| `Tarnwell Data and analytics: masterdata` | 15 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

33 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_query_check` | Analysis Query Check |
| `save_triage_note` | Analytics Request Triage |
| `save_answer_draft` | Business Data Question Answer |
| `save_asset_list` | Trusted Data Asset Finder |
| `save_retirement_list` | Dashboard Retirement Review |
| `save_dashboard_summary` | Dashboard Summary Draft |
| `save_movement_breakdown` | KPI Movement Breakdown |
| `save_conflict_list` | Conflicting Metric Check |
| `save_metric_definition` | Metric Definition Draft |
| `save_reconciliation` | Report Figure Reconciliation |
| `save_semantic_model` | Semantic Model Draft |
| `save_quality_incident_brief` | Data Quality Incident Brief |
| `save_check_proposal` | Data Quality Rule Proposal |
| `save_quality_scorecard` | Data Quality Scorecard |
| `save_failed_run_brief` | Failed Pipeline Run Brief |
| `save_onboarding_plan` | New Source Onboarding Plan |
| `save_schema_impact_report` | Schema Change Impact Report |
| `save_change_notice` | Schema Change Notice |
| `save_coverage_check` | Transformation Test Coverage Check |
| `save_lineage_gap_list` | Lineage Gap Check |
| `save_table_description` | Table Documentation Draft |
| `save_access_check` | Data Set Access Request Check |
| `save_field_check_list` | Personal Data Field Check |
| `save_recertification_list` | Sensitive Data Access Recertification |
| `save_match_proposal` | Master Data Match Review |
| `save_code_change_list` | Reference Code List Change Review |
| `save_drift_brief` | Model Drift Brief |
| `save_model_record` | Model Record Draft |
| `save_registry_gap_list` | Model Registry Gap Review |
| `save_datasheet` | Training Data Datasheet |
| `save_council_pack` | Data Governance Council Pack |
| `save_cost_breakdown` | Data Platform Cost Breakdown |
| `save_product_specification` | Data Product Specification Draft |

Tools that change a record: `certify_table`, `close_quality_incident`, `confirm_field_classification`, `decide_access_request`, `decide_check_proposal`, `decide_code_list_version`, `decide_dashboard_retirement`, `decide_match_pair`, `decide_recertified_grant`, `decide_schema_change`, `publish_table_description`, `send_change_notice`, `sign_model_record`. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the 33 workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
| [Analysis Query Check](agents/analysis-query-check/workflow/README.md) | reporting | the arrival `analysis-drafted`, or by hand | Analysis | 7 | no | 9 |
| [Analytics Request Triage](agents/analytics-request-triage/workflow/README.md) | reporting | the arrival `analytics-request`, or by hand | Analytics request | 11 | yes | 7 |
| [Business Data Question Answer](agents/business-data-question-answer/workflow/README.md) | reporting | the arrival `question-asked`, or by hand | Business question | 11 | yes | 9 |
| [Trusted Data Asset Finder](agents/trusted-data-asset-finder/workflow/README.md) | catalogue | the arrival `find-request`, or by hand | Find request | 7 | no | 8 |
| [Dashboard Retirement Review](agents/dashboard-retirement-review/workflow/README.md) | reporting | the arrival `retirement-review`, or by hand | Retirement review | 7 | no | 8 |
| [Dashboard Summary Draft](agents/dashboard-summary-draft/workflow/README.md) | reporting | the arrival `edition-published`, or by hand | Edition | 11 | yes | 7 |
| [KPI Movement Breakdown](agents/kpi-movement-breakdown/workflow/README.md) | reporting | the arrival `movement-asked`, or by hand | Movement request | 7 | no | 8 |
| [Conflicting Metric Check](agents/conflicting-metric-check/workflow/README.md) | reporting | the arrival `conflict-scan`, or by hand | Conflict scan | 7 | no | 7 |
| [Metric Definition Draft](agents/metric-definition-draft/workflow/README.md) | reporting | the arrival `metric-definition`, or by hand | Metric definition request | 11 | yes | 7 |
| [Report Figure Reconciliation](agents/report-figure-reconciliation/workflow/README.md) | reporting | the arrival `figures-differ`, or by hand | Reconciliation request | 7 | no | 8 |
| [Semantic Model Draft](agents/semantic-model-draft/workflow/README.md) | reporting | the arrival `semantic-request`, or by hand | Semantic model request | 7 | no | 7 |
| [Data Quality Incident Brief](agents/data-quality-incident-brief/workflow/README.md) | pipelines | the arrival `quality-incident`, or by hand | Quality incident | 7 | no | 8 |
| [Data Quality Rule Proposal](agents/data-quality-rule-proposal/workflow/README.md) | pipelines | the arrival `column-profile`, or by hand | Column profile | 7 | no | 8 |
| [Data Quality Scorecard](agents/data-quality-scorecard/workflow/README.md) | pipelines | the arrival `quality-scorecard`, or by hand | Quality scorecard | 7 | no | 7 |
| [Failed Pipeline Run Brief](agents/failed-pipeline-run-brief/workflow/README.md) | pipelines | the arrival `failed-run`, or by hand | Failed run | 7 | no | 8 |
| [New Source Onboarding Plan](agents/new-source-onboarding-plan/workflow/README.md) | pipelines | the arrival `new-source`, or by hand | New source | 7 | no | 7 |
| [Schema Change Impact Report](agents/schema-change-impact-report/workflow/README.md) | pipelines | the arrival `schema-change`, or by hand | Schema change | 7 | no | 8 |
| [Schema Change Notice](agents/schema-change-notice/workflow/README.md) | pipelines | the arrival `change-notice`, or by hand | Change notice | 7 | no | 7 |
| [Transformation Test Coverage Check](agents/transformation-test-coverage-check/workflow/README.md) | pipelines | the arrival `transformation-pull-request`, or by hand | Pull request | 7 | no | 7 |
| [Lineage Gap Check](agents/lineage-gap-check/workflow/README.md) | catalogue | the arrival `lineage-check`, or by hand | Lineage check | 7 | no | 7 |
| [Table Documentation Draft](agents/table-documentation-draft/workflow/README.md) | catalogue | the arrival `table-to-document`, or by hand | Documentation request | 11 | yes | 8 |
| [Data Set Access Request Check](agents/data-set-access-request-check/workflow/README.md) | warehouse | the arrival `access-request`, or by hand | Access request | 7 | no | 8 |
| [Personal Data Field Check](agents/personal-data-field-check/workflow/README.md) | warehouse | the arrival `field-scan`, or by hand | Field scan | 7 | no | 7 |
| [Sensitive Data Access Recertification](agents/sensitive-data-access-recertification/workflow/README.md) | warehouse | the arrival `access-recertification`, or by hand | Access recertification | 7 | no | 7 |
| [Master Data Match Review](agents/master-data-match-review/workflow/README.md) | masterdata | the arrival `match-review`, or by hand | Match review | 7 | no | 7 |
| [Reference Code List Change Review](agents/reference-code-list-change-review/workflow/README.md) | masterdata | the arrival `code-list-review`, or by hand | Code list review | 7 | no | 7 |
| [Model Drift Brief](agents/model-drift-brief/workflow/README.md) | models | the arrival `monitoring-week`, or by hand | Monitoring week | 7 | no | 8 |
| [Model Record Draft](agents/model-record-draft/workflow/README.md) | models | the arrival `model-record`, or by hand | Model record request | 7 | no | 7 |
| [Model Registry Gap Review](agents/model-registry-gap-review/workflow/README.md) | models | the arrival `registry-gap-review`, or by hand | Registry gap review | 7 | no | 7 |
| [Training Data Datasheet](agents/training-data-datasheet/workflow/README.md) | models | the arrival `datasheet-request`, or by hand | Datasheet request | 7 | no | 7 |
| [Data Governance Council Pack](agents/data-governance-council-pack/workflow/README.md) | catalogue | the arrival `council-pack`, or by hand | Council pack | 7 | no | 7 |
| [Data Platform Cost Breakdown](agents/data-platform-cost-breakdown/workflow/README.md) | warehouse | the arrival `cost-review`, or by hand | Billing month | 7 | no | 8 |
| [Data Product Specification Draft](agents/data-product-specification-draft/workflow/README.md) | catalogue | the arrival `data-product-request`, or by hand | Data product request | 7 | no | 7 |

Things to know:

- **5 workflows have one model step each.** Where a record holds free text, a model picks from a closed list the system gives, with the words each pick rests on; a Code step holds the answer to its shape, and the system measures every pick in a second read before anything is saved. The measure holds a pick to the record; it cannot tell whether the words say what they are picked for. Set the step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
- **If a step cannot be built as written**, do not rebuild the agent as a chat agent or as more model steps. Record exactly what happened and stop for the person's decision.
- **A case the service does not hold ends the run at the read**, with the system's own words, and nothing is saved. Each `workflow.yaml` names the id to try.
- **33 workflows start by an arrival.** For each, point a subscription (`POST <service>/admin/subscriptions`) at the workflow's webhook and send `POST <service>/admin/simulate/<event>`, with the event of its row above. On a cluster the service sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

### The service is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the service with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the service holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged.

## Step 5: the chat agent

For the chat agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Data Standards and Glossary Q&A](agents/data-standards-and-glossary-qa/) | balanced | catalogue | `search_data_pages`, `get_data_page` | 11 |

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

## What only a person does

- Signs in to the cluster, deploys or redeploys the service, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
