# Building the risk and compliance pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company's risk and compliance systems first, then their tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-company-risk-compliance/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the service's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company-risk-compliance/requirements-dev.txt`. Run the service's tests once, from `demo-company-risk-compliance`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company-risk-compliance/SCENARIOS.md) and hold each workflow's code to the service.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the service.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the risk and compliance systems on the cluster

Deploy the service as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company-risk-compliance/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <service>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <service>/<system>/openapi.json` answers for `compliance`, `risk`, `controls`, `thirdparty`, `audit`, `privacy`.
- `GET <service>/compliance/business-lines` with the key gives the business lines, and without the key gives 401.

## Step 2: 6 tool connections

In Control Room, Tools, import `<service>/<system>/openapi.json` once for each system the agents use (`compliance`, `risk`, `controls`, `thirdparty`, `audit`, `privacy`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell Risk and compliance: compliance` | 50 |
| `Tarnwell Risk and compliance: risk` | 27 |
| `Tarnwell Risk and compliance: controls` | 39 |
| `Tarnwell Risk and compliance: thirdparty` | 27 |
| `Tarnwell Risk and compliance: audit` | 41 |
| `Tarnwell Risk and compliance: privacy` | 39 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

35 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_obligation_control_map` | Obligation Control Mapping |
| `save_publication_triage` | Regulatory Publication Triage |
| `save_policy_update_draft` | Compliance Policy Update Draft |
| `save_attestation_follow_up` | Policy Attestation Follow-Up |
| `save_compliance_risk_assessment` | Compliance Risk Assessment Preparation |
| `save_indicator_breach_review` | Key Risk Indicator Breach Review |
| `save_committee_paper` | Risk Committee Report Preparation |
| `save_self_assessment_pre_read` | Risk Self-Assessment Pre-Read |
| `save_evidence_request_tracker` | Control Evidence Request Tracker |
| `save_evidence_sufficiency_check` | Control Evidence Sufficiency Check |
| `save_monitoring_exception_digest` | Control Monitoring Exceptions Digest |
| `save_test_workpaper` | Control Test Workpaper Preparation |
| `save_notification_readiness_pack` | Incident Notification Readiness Pack |
| `save_remediation_plan` | Issue Remediation Plan Draft |
| `save_overdue_action_digest` | Overdue Remediation Action Digest |
| `save_register_batch` | Register of Information Preparation |
| `save_diligence_summary` | Third-Party Due Diligence Summary |
| `save_intake_prescreen` | Third-Party Intake Pre-Screen |
| `save_reassessment_due_list` | Third-Party Reassessment Due List |
| `save_investigation_chronology` | Ethics Investigation Chronology |
| `save_declaration_review` | Gifts and Conflicts Declaration Review |
| `save_speak_up_summary` | Speak-Up Report Intake |
| `save_planning_memo` | Audit Engagement Planning Memo |
| `save_audit_report_finding` | Audit Report Preparation |
| `save_request_list_tracker` | Audit Request List Tracker |
| `save_sample_selection_proposal` | Audit Sample Selection Proposal |
| `save_workpaper_review_notes` | Audit Workpaper Review Notes |
| `save_closure_evidence_pack` | Finding Closure Evidence Pack |
| `save_internal_audit_plan` | Internal Audit Plan Preparation |
| `save_findings_note` | AI Agent Run Quality Review |
| `save_inventory_record` | AI System Inventory Record |
| `save_ai_classification_preparation` | AI System Risk Classification Preparation |
| `save_technical_file_check` | AI System Technical File Check |
| `save_impact_assessment` | Data Protection Impact Assessment Preparation |
| `save_processing_records_check` | Processing Records Update Check |

Tools that change a record: `classify_ai_system`, `conclude_impact_assessment`, `decide_declaration`, `decide_finding_closure`, `decide_intake_request`, `decide_regulator_notification`, `decide_remediation_action`, `open_ethics_case`, `raise_control_issue`, `rate_third_party`, `set_self_assessment_ratings`, `sign_off_audit_workpaper`. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the 35 workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
| [Obligation Control Mapping](agents/obligation-control-mapping/workflow/README.md) | compliance | the arrival `mapping-review`, or by hand | Mapping review | 7 | no | 9 |
| [Regulatory Publication Triage](agents/regulatory-publication-triage/workflow/README.md) | compliance | the arrival `regulator-publication`, or by hand | Publication | 11 | yes | 9 |
| [Compliance Policy Update Draft](agents/compliance-policy-update-draft/workflow/README.md) | compliance | the arrival `policy-update`, or by hand | Policy update request | 11 | yes | 9 |
| [Policy Attestation Follow-Up](agents/policy-attestation-follow-up/workflow/README.md) | compliance | the arrival `attestation-follow-up`, or by hand | Attestation follow-up | 7 | no | 9 |
| [Compliance Risk Assessment Preparation](agents/compliance-risk-assessment-preparation/workflow/README.md) | compliance | the arrival `assessment-round`, or by hand | Assessment round | 7 | no | 9 |
| [Key Risk Indicator Breach Review](agents/key-risk-indicator-breach-review/workflow/README.md) | risk | the arrival `indicator-readings`, or by hand | Indicator breach review | 7 | no | 9 |
| [Risk Committee Report Preparation](agents/risk-committee-report-preparation/workflow/README.md) | risk | the arrival `committee-lines`, or by hand | Committee paper lines | 11 | yes | 9 |
| [Risk Self-Assessment Pre-Read](agents/risk-self-assessment-pre-read/workflow/README.md) | risk | the arrival `self-assessment`, or by hand | Self-assessment | 7 | no | 9 |
| [Control Evidence Request Tracker](agents/control-evidence-request-tracker/workflow/README.md) | controls | the arrival `evidence-round`, or by hand | Evidence round | 7 | no | 9 |
| [Control Evidence Sufficiency Check](agents/control-evidence-sufficiency-check/workflow/README.md) | controls | the arrival `evidence-submitted`, or by hand | Evidence submission | 11 | yes | 9 |
| [Control Monitoring Exceptions Digest](agents/control-monitoring-exceptions-digest/workflow/README.md) | controls | the arrival `monitoring-digest`, or by hand | Monitoring digest | 7 | no | 9 |
| [Control Test Workpaper Preparation](agents/control-test-workpaper-preparation/workflow/README.md) | controls | the arrival `workpaper`, or by hand | Workpaper | 11 | yes | 9 |
| [Incident Notification Readiness Pack](agents/incident-notification-readiness-pack/workflow/README.md) | risk | the arrival `incident-reported`, or by hand | Incident notification case | 7 | no | 9 |
| [Issue Remediation Plan Draft](agents/issue-remediation-plan-draft/workflow/README.md) | controls | the arrival `plan-request`, or by hand | Plan request | 11 | yes | 9 |
| [Overdue Remediation Action Digest](agents/overdue-remediation-action-digest/workflow/README.md) | controls | the arrival `action-digest`, or by hand | Action digest | 7 | no | 9 |
| [Register of Information Preparation](agents/register-of-information-preparation/workflow/README.md) | thirdparty | the arrival `register-batch`, or by hand | Register batch | 7 | no | 9 |
| [Third-Party Due Diligence Summary](agents/third-party-due-diligence-summary/workflow/README.md) | thirdparty | the arrival `diligence-file`, or by hand | Due diligence file | 11 | yes | 9 |
| [Third-Party Intake Pre-Screen](agents/third-party-intake-pre-screen/workflow/README.md) | thirdparty | the arrival `intake-request`, or by hand | Intake request | 7 | no | 9 |
| [Third-Party Reassessment Due List](agents/third-party-reassessment-due-list/workflow/README.md) | thirdparty | the arrival `reassessment-list`, or by hand | Reassessment due list | 7 | no | 9 |
| [Ethics Investigation Chronology](agents/ethics-investigation-chronology/workflow/README.md) | compliance | the arrival `ethics-case`, or by hand | Ethics case | 7 | no | 9 |
| [Gifts and Conflicts Declaration Review](agents/gifts-and-conflicts-declaration-review/workflow/README.md) | compliance | the arrival `declaration-week`, or by hand | Declaration week | 7 | no | 9 |
| [Speak-Up Report Intake](agents/speak-up-report-intake/workflow/README.md) | compliance | the arrival `speak-up-report`, or by hand | Speak-up report | 11 | yes | 9 |
| [Audit Engagement Planning Memo](agents/audit-engagement-planning-memo/workflow/README.md) | audit | the arrival `engagement-planning`, or by hand | Engagement | 11 | yes | 9 |
| [Audit Report Preparation](agents/audit-report-preparation/workflow/README.md) | audit | the arrival `audit-finding`, or by hand | Finding | 11 | yes | 9 |
| [Audit Request List Tracker](agents/audit-request-list-tracker/workflow/README.md) | audit | the arrival `request-list`, or by hand | Request list | 7 | no | 9 |
| [Audit Sample Selection Proposal](agents/audit-sample-selection-proposal/workflow/README.md) | audit | the arrival `sampling-request`, or by hand | Sampling request | 7 | no | 9 |
| [Audit Workpaper Review Notes](agents/audit-workpaper-review-notes/workflow/README.md) | audit | the arrival `workpaper-review`, or by hand | Workpaper | 11 | yes | 9 |
| [Finding Closure Evidence Pack](agents/finding-closure-evidence-pack/workflow/README.md) | audit | the arrival `closure-request`, or by hand | Closure request | 7 | no | 9 |
| [Internal Audit Plan Preparation](agents/internal-audit-plan-preparation/workflow/README.md) | audit | the arrival `plan-draft`, or by hand | Plan draft | 7 | no | 9 |
| [AI Agent Run Quality Review](agents/ai-agent-run-quality-review/workflow/README.md) | privacy | the arrival `run-sample-drawn`, or by hand | Run review | 11 | yes | 11 |
| [AI System Inventory Record](agents/ai-system-inventory-record/workflow/README.md) | privacy | the arrival `ai-system-found`, or by hand | AI system found | 11 | yes | 9 |
| [AI System Risk Classification Preparation](agents/ai-system-risk-classification-preparation/workflow/README.md) | privacy | the arrival `classification-request`, or by hand | Classification request | 7 | no | 9 |
| [AI System Technical File Check](agents/ai-system-technical-file-check/workflow/README.md) | privacy | the arrival `technical-file-check`, or by hand | Technical file check | 7 | no | 9 |
| [Data Protection Impact Assessment Preparation](agents/data-protection-impact-assessment-preparation/workflow/README.md) | privacy | the arrival `impact-assessment`, or by hand | Impact assessment | 11 | yes | 9 |
| [Processing Records Update Check](agents/processing-records-update-check/workflow/README.md) | privacy | the arrival `records-check`, or by hand | Update check | 7 | no | 9 |

Things to know:

- **14 workflows have one model step each.** Where a record holds free text, a model picks from a closed list the system gives, with the words each pick rests on; a Code step holds the answer to its shape, and the system measures every pick in a second read before anything is saved. The measure holds a pick to the record; it cannot tell whether the words say what they are picked for. Set the step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
- **If a step cannot be built as written**, do not rebuild the agent as a chat agent or as more model steps. Record exactly what happened and stop for the person's decision.
- **A case the service does not hold ends the run at the read**, with the system's own words, and nothing is saved. Each `workflow.yaml` names the id to try.
- **35 workflows start by an arrival.** For each, point a subscription (`POST <service>/admin/subscriptions`) at the workflow's webhook and send `POST <service>/admin/simulate/<event>`, with the event of its row above. On a cluster the service sends events only to a public `https` address, unless the host is listed in `COMPANY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

### The service is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the service with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the service holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged.

## Step 5: the chat agent

For the chat agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Compliance Policy Q&A](agents/compliance-policy-qa/) | balanced | compliance | `search_compliance_policies`, `get_compliance_policy_page` | 10 |

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

## What only a person does

- Signs in to the cluster, deploys or redeploys the service, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
