# Building the IT pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company's IT systems first, then their tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-company-it/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the service's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company-it/requirements-dev.txt`. Run the service's tests once, from `demo-company-it`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company-it/SCENARIOS.md) and hold each workflow's code to the service.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the service.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the IT systems on the cluster

Deploy the service as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company-it/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <service>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <service>/<system>/openapi.json` answers for `servicedesk`, `identity`, `assets`, `operations`, `cloud`.
- `GET <service>/servicedesk/incidents/investigation-rules` with the key gives the five investigation rules, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<service>/<system>/openapi.json` once for each system the agents use (`servicedesk`, `identity`, `assets`, `operations`, `cloud`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell IT: servicedesk` | 92 |
| `Tarnwell IT: identity` | 36 |
| `Tarnwell IT: assets` | 38 |
| `Tarnwell IT: operations` | 16 |
| `Tarnwell IT: cloud` | 27 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

36 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_breach_risk_list` | Service Desk Breach Risk List |
| `save_reply_draft` | Service Desk Reply Draft |
| `save_triage_proposal` | Service Desk Ticket Triage |
| `save_resolution_note` | Ticket Resolution Notes Draft |
| `save_access_request_preparation` | Application Access Request Preparation |
| `save_access_review_preparation` | Business System Access Review Preparation |
| `save_contractor_expiry_review` | Contractor Account Expiry Review |
| `save_reset_request_check` | Credential Reset Request Check |
| `save_joiner_pack` | Joiner Access and Device Pack |
| `save_leaver_checklist` | Leaver Access and Asset Checklist |
| `save_mover_pack` | Mover Access Change Pack |
| `save_investigation_brief` | IT Incident Investigation Brief |
| `save_major_incident_update_draft` | IT Major Incident Update Draft |
| `save_incident_review_draft` | IT Post-Incident Review Draft |
| `save_problem_record_proposal` | IT Problem Record Proposal |
| `save_root_cause_analysis` | IT Root Cause Analysis Draft |
| `save_change_quality_check` | IT Change Request Quality Check |
| `save_change_risk_check` | IT Change Risk Check |
| `save_post_change_review` | IT Post-Change Review |
| `save_refresh_list` | End-of-Support and Refresh List |
| `save_reconciliation_list` | IT Asset Register Reconciliation |
| `save_licence_position` | Software Licence Position |
| `save_seat_reclamation_list` | Software Licence Reclamation List |
| `save_renewal_usage_brief` | Software Renewal Usage Brief |
| `save_compliance_exception_list` | Device Compliance Exception List |
| `save_patch_plan` | Patch Deployment Plan |
| `save_backup_review` | Backup Failure Review |
| `save_alert_digest` | Infrastructure Alert Digest |
| `save_commitment_purchase_brief` | Cloud Commitment Purchase Brief |
| `save_anomaly_note` | Cloud Cost Anomaly Note |
| `save_showback_report` | Cloud Cost Showback Report |
| `save_rightsizing_list` | Cloud Rightsizing List |
| `save_article_draft` | IT Knowledge Article Draft |
| `save_gap_report_draft` | IT Knowledge Gap Report |
| `save_control_evidence_pack` | IT Control Evidence Pack |
| `save_service_level_report` | IT Service Level Report |

Tools that change a record: `close_ticket`, `decide_access_holding`, `decide_change_request`, `decide_commitment_proposal`, `decide_device_exception`, `decide_software_renewal`, `grant_access_request`, `open_alert_ticket`, `open_problem_record`, `publish_help_page`, `record_access_approval`, `reopen_ticket`, `send_major_incident_update`, `sign_off_showback_run`. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the 36 workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
| [Service Desk Breach Risk List](agents/service-desk-breach-risk-list/workflow/README.md) | servicedesk | the arrival `queue-scan`, or by hand | Queue scan | 7 | no | 9 |
| [Service Desk Reply Draft](agents/service-desk-reply-draft/workflow/README.md) | servicedesk | the arrival `question-raised`, or by hand | Question | 11 | yes | 10 |
| [Service Desk Ticket Triage](agents/service-desk-ticket-triage/workflow/README.md) | servicedesk | the arrival `ticket-raised`, or by hand | Ticket | 11 | yes | 10 |
| [Ticket Resolution Notes Draft](agents/ticket-resolution-notes-draft/workflow/README.md) | servicedesk | the arrival `ticket-resolved`, or by hand | Ticket | 11 | yes | 9 |
| [Application Access Request Preparation](agents/application-access-request-preparation/workflow/README.md) | identity | the arrival `access-request`, or by hand | Access request | 7 | no | 11 |
| [Business System Access Review Preparation](agents/business-system-access-review-preparation/workflow/README.md) | identity | the arrival `access-review`, or by hand | Access review | 7 | no | 10 |
| [Contractor Account Expiry Review](agents/contractor-account-expiry-review/workflow/README.md) | identity | the arrival `contractor-scan`, or by hand | Contractor scan | 7 | no | 9 |
| [Credential Reset Request Check](agents/credential-reset-request-check/workflow/README.md) | identity | the arrival `reset-request`, or by hand | Credential reset request | 7 | no | 11 |
| [Joiner Access and Device Pack](agents/joiner-access-and-device-pack/workflow/README.md) | identity | the arrival `joiner-request`, or by hand | Joiner request | 7 | no | 10 |
| [Leaver Access and Asset Checklist](agents/leaver-access-and-asset-checklist/workflow/README.md) | identity | the arrival `leaver-notice`, or by hand | Leaver record | 7 | no | 10 |
| [Mover Access Change Pack](agents/mover-access-change-pack/workflow/README.md) | identity | the arrival `mover-notice`, or by hand | Mover record | 7 | no | 9 |
| [IT Incident Investigation Brief](agents/it-incident-investigation-brief/workflow/README.md) | servicedesk | the arrival `investigation-started`, or by hand | Incident | 11 | yes | 9 |
| [IT Major Incident Update Draft](agents/it-major-incident-update-draft/workflow/README.md) | servicedesk | the arrival `update-due`, or by hand | Major incident | 11 | yes | 9 |
| [IT Post-Incident Review Draft](agents/it-post-incident-review-draft/workflow/README.md) | servicedesk | the arrival `review-meeting-held`, or by hand | Post-incident review | 11 | yes | 9 |
| [IT Problem Record Proposal](agents/it-problem-record-proposal/workflow/README.md) | servicedesk | the arrival `problem-candidate`, or by hand | Problem candidate | 7 | no | 10 |
| [IT Root Cause Analysis Draft](agents/it-root-cause-analysis-draft/workflow/README.md) | servicedesk | the arrival `analysis-due`, or by hand | Problem record | 11 | yes | 9 |
| [IT Change Request Quality Check](agents/it-change-request-quality-check/workflow/README.md) | servicedesk | the arrival `change-request`, or by hand | Change request | 7 | no | 11 |
| [IT Change Risk Check](agents/it-change-risk-check/workflow/README.md) | servicedesk | the arrival `change-request`, or by hand | Change request | 7 | no | 11 |
| [IT Post-Change Review](agents/it-post-change-review/workflow/README.md) | servicedesk | the arrival `change-review-due`, or by hand | Change | 7 | no | 10 |
| [End-of-Support and Refresh List](agents/end-of-support-and-refresh-list/workflow/README.md) | assets | the arrival `refresh-run`, or by hand | Refresh run | 7 | no | 8 |
| [IT Asset Register Reconciliation](agents/it-asset-register-reconciliation/workflow/README.md) | assets | the arrival `reconciliation-run`, or by hand | Reconciliation run | 7 | no | 9 |
| [Software Licence Position](agents/software-licence-position/workflow/README.md) | assets | the arrival `licence-position-run`, or by hand | Licence position run | 7 | no | 8 |
| [Software Licence Reclamation List](agents/software-licence-reclamation-list/workflow/README.md) | assets | the arrival `reclamation-run`, or by hand | Reclamation run | 7 | no | 9 |
| [Software Renewal Usage Brief](agents/software-renewal-usage-brief/workflow/README.md) | assets | the arrival `renewal-due`, or by hand | Software renewal | 7 | no | 10 |
| [Device Compliance Exception List](agents/device-compliance-exception-list/workflow/README.md) | assets | the arrival `compliance-scan`, or by hand | Compliance scan | 7 | no | 9 |
| [Patch Deployment Plan](agents/patch-deployment-plan/workflow/README.md) | assets | the arrival `update-released`, or by hand | Security update | 7 | no | 10 |
| [Backup Failure Review](agents/backup-failure-review/workflow/README.md) | operations | the arrival `backup-report`, or by hand | Backup report | 7 | no | 9 |
| [Infrastructure Alert Digest](agents/infrastructure-alert-digest/workflow/README.md) | operations | the arrival `alert-report`, or by hand | Alert report | 7 | no | 10 |
| [Cloud Commitment Purchase Brief](agents/cloud-commitment-purchase-brief/workflow/README.md) | cloud | the arrival `commitment-proposal`, or by hand | Commitment proposal | 7 | no | 11 |
| [Cloud Cost Anomaly Note](agents/cloud-cost-anomaly-note/workflow/README.md) | cloud | the arrival `cost-report`, or by hand | Daily cost report | 7 | no | 9 |
| [Cloud Cost Showback Report](agents/cloud-cost-showback-report/workflow/README.md) | cloud | the arrival `showback-run`, or by hand | Showback run | 7 | no | 9 |
| [Cloud Rightsizing List](agents/cloud-rightsizing-list/workflow/README.md) | cloud | the arrival `rightsizing-scan`, or by hand | Rightsizing scan | 7 | no | 8 |
| [IT Knowledge Article Draft](agents/it-knowledge-article-draft/workflow/README.md) | servicedesk | the arrival `article-candidate`, or by hand | Article candidate | 11 | yes | 9 |
| [IT Knowledge Gap Report](agents/it-knowledge-gap-report/workflow/README.md) | servicedesk | the arrival `gap-scan`, or by hand | Knowledge gap | 11 | yes | 9 |
| [IT Control Evidence Pack](agents/it-control-evidence-pack/workflow/README.md) | servicedesk | the arrival `evidence-request`, or by hand | Evidence request | 7 | no | 9 |
| [IT Service Level Report](agents/it-service-level-report/workflow/README.md) | servicedesk | the arrival `service-level-run`, or by hand | Service level run | 7 | no | 9 |

Things to know:

- **9 workflows have one model step each.** Where a record holds free text (a ticket's words, work notes, reports, a timeline, meeting notes, a call log), a model picks from a closed list the system gives, with the words each pick rests on; a Code step holds the answer to its shape, and the system measures every pick in a second read before anything is saved. The measure holds a pick to the record; it cannot tell whether the words say what they are picked for. Set the step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
- **If a step cannot be built as written**, do not rebuild the agent as a chat agent or as more model steps. Record exactly what happened and stop for the person's decision.
- **A case the service does not hold ends the run at the read**, with the system's own words, and nothing is saved. Each `workflow.yaml` names the id to try.
- **36 workflows start by an arrival.** For each, point a subscription (`POST <service>/admin/subscriptions`) at the workflow's webhook and send `POST <service>/admin/simulate/<event>`, with the event of its row above. On a cluster the service sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

### The service is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the service with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the service holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged.

## Step 5: the chat agent

For the chat agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [IT How-To and Policy Q&A](agents/it-how-to-and-policy-qa/) | balanced | servicedesk | `search_it_help`, `get_it_help_page` | 10 |

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

## What only a person does

- Signs in to the cluster, deploys or redeploys the service, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
