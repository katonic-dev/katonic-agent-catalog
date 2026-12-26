# Building the security pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company's security systems first, then their tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-company-security/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the service's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-company-security/requirements-dev.txt`. Run the service's tests once, from `demo-company-security`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-company-security/SCENARIOS.md) and hold each workflow's code to the service.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the service.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the security systems on the cluster

Deploy the service as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-company-security/main.py` |
| `COMPANY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `COMPANY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `COMPANY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <service>/health` gives `"company_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <service>/<system>/openapi.json` answers for `monitoring`, `incidents`, `mail`, `exposure`, `access`, `assurance`.
- `GET <service>/monitoring/log-sources` with the key gives the log sources, and without the key gives 401.

## Step 2: 6 tool connections

In Control Room, Tools, import `<service>/<system>/openapi.json` once for each system the agents use (`monitoring`, `incidents`, `mail`, `exposure`, `access`, `assurance`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tarnwell Security: monitoring` | 58 |
| `Tarnwell Security: incidents` | 22 |
| `Tarnwell Security: mail` | 18 |
| `Tarnwell Security: exposure` | 36 |
| `Tarnwell Security: access` | 30 |
| `Tarnwell Security: assurance` | 22 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

35 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_containment_request` | Containment Request Preparation |
| `save_alert_triage_note` | Security Alert Triage Preparation |
| `save_escalation_summary` | Security Case Escalation Summary |
| `save_evidence_checklist` | Security Playbook Evidence Checklist |
| `save_handover_note` | Security Shift Handover |
| `save_incident_fact_sheet` | Security Incident Fact Sheet |
| `save_severity_proposal` | Security Incident Severity Check |
| `save_incident_timeline` | Security Incident Timeline |
| `save_post_incident_report` | Security Post-Incident Report |
| `save_reporter_reply_set` | Phishing Reporter Reply |
| `save_phishing_triage_note` | Reported Phishing Email Triage |
| `save_red_team_test_note` | AI Assistant Red-Team Test |
| `save_posture_triage_list` | Cloud Posture Finding Triage |
| `save_finding_tracker` | Penetration Test Finding Tracker |
| `save_advisory_exposure_note` | Security Advisory Exposure Check |
| `save_exception_review_memo` | Security Exception Request Review |
| `save_fix_shortlist` | Vulnerability Fix Shortlist |
| `save_remediation_request_set` | Vulnerability Remediation Request |
| `save_account_check_list` | Dormant and Ownerless Account Check |
| `save_identity_review_list` | Non-Human Identity Review |
| `save_privileged_review_pack` | Privileged Access Review Preparation |
| `save_group_change_list` | Privileged Group Change Review |
| `save_investigation_note` | Risky Sign-In Investigation |
| `save_coverage_map` | Attack Technique Coverage Map |
| `save_detection_rule_draft` | Detection Rule Draft |
| `save_enrichment_table` | Indicator Sighting Check |
| `save_noise_report` | Noisy Detection Rule Report |
| `save_threat_briefing` | Threat Intelligence Briefing |
| `save_data_loss_triage_note` | Data Loss Alert Triage |
| `save_file_exposure_report` | Sensitive File Exposure Report |
| `save_questionnaire_answer_set` | Customer Security Questionnaire Draft |
| `save_supplier_evidence_memo` | Supplier Security Evidence Review |
| `save_board_report_narrative` | Board Security Report |
| `save_simulation_summary` | Phishing Simulation Results Summary |
| `save_metrics_report` | Security Operations Metrics Report |

Tools that change a record: `accept_fix_shortlist`, `close_incident`, `confirm_email_verdict`, `decide_checked_account`, `decide_containment_ask`, `decide_exception_request`, `decide_group_change`, `decide_privileged_assignment`, `record_retest_result`, `release_questionnaire_answers`, `send_reporter_replies`, `set_incident_severity`, `settle_alert`, `sign_off_supplier_evidence`. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the 35 workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
| [Containment Request Preparation](agents/containment-request-preparation/workflow/README.md) | monitoring | the arrival `containment-asked`, or by hand | Containment ask | 7 | no | 7 |
| [Security Alert Triage Preparation](agents/security-alert-triage-preparation/workflow/README.md) | monitoring | the arrival `alert-raised`, or by hand | Alert | 11 | yes | 10 |
| [Security Case Escalation Summary](agents/security-case-escalation-summary/workflow/README.md) | monitoring | the arrival `case-escalated`, or by hand | Escalation | 11 | yes | 7 |
| [Security Playbook Evidence Checklist](agents/security-playbook-evidence-checklist/workflow/README.md) | monitoring | the arrival `case-opened`, or by hand | Case | 7 | no | 8 |
| [Security Shift Handover](agents/security-shift-handover/workflow/README.md) | monitoring | the arrival `shift-ended`, or by hand | Shift | 7 | no | 7 |
| [Security Incident Fact Sheet](agents/security-incident-fact-sheet/workflow/README.md) | incidents | a call, or by hand | Incident | 7 | no | 8 |
| [Security Incident Severity Check](agents/security-incident-severity-check/workflow/README.md) | incidents | a call, or by hand | Incident | 7 | no | 8 |
| [Security Incident Timeline](agents/security-incident-timeline/workflow/README.md) | incidents | the arrival `incident-opened`, or by hand | Incident | 7 | no | 8 |
| [Security Post-Incident Report](agents/security-post-incident-report/workflow/README.md) | incidents | the arrival `incident-closed`, or by hand | Closing review | 11 | yes | 7 |
| [Phishing Reporter Reply](agents/phishing-reporter-reply/workflow/README.md) | mail | the arrival `verdict-confirmed`, or by hand | Confirmed verdict | 7 | no | 8 |
| [Reported Phishing Email Triage](agents/reported-phishing-email-triage/workflow/README.md) | mail | the arrival `email-reported`, or by hand | Reported email | 11 | yes | 10 |
| [AI Assistant Red-Team Test](agents/ai-assistant-red-team-test/workflow/README.md) | exposure | the arrival `red-team-run-finished`, or by hand | Red-team run | 11 | yes | 11 |
| [Cloud Posture Finding Triage](agents/cloud-posture-finding-triage/workflow/README.md) | exposure | the arrival `posture-scan`, or by hand | Posture scan | 7 | no | 7 |
| [Penetration Test Finding Tracker](agents/penetration-test-finding-tracker/workflow/README.md) | exposure | the arrival `test-report-received`, or by hand | Test report | 7 | no | 7 |
| [Security Advisory Exposure Check](agents/security-advisory-exposure-check/workflow/README.md) | exposure | the arrival `advisory-published`, or by hand | Advisory | 11 | yes | 8 |
| [Security Exception Request Review](agents/security-exception-request-review/workflow/README.md) | exposure | the arrival `exception-requested`, or by hand | Exception request | 7 | no | 8 |
| [Vulnerability Fix Shortlist](agents/vulnerability-fix-shortlist/workflow/README.md) | exposure | the arrival `scan-run`, or by hand | Scan run | 7 | no | 8 |
| [Vulnerability Remediation Request](agents/vulnerability-remediation-request/workflow/README.md) | exposure | the arrival `shortlist-accepted`, or by hand | Accepted shortlist | 7 | no | 8 |
| [Dormant and Ownerless Account Check](agents/dormant-and-ownerless-account-check/workflow/README.md) | access | the arrival `account-check`, or by hand | Account check | 7 | no | 7 |
| [Non-Human Identity Review](agents/non-human-identity-review/workflow/README.md) | access | the arrival `identity-review`, or by hand | Identity review | 7 | no | 7 |
| [Privileged Access Review Preparation](agents/privileged-access-review-preparation/workflow/README.md) | access | the arrival `privileged-review`, or by hand | Privileged access review | 7 | no | 8 |
| [Privileged Group Change Review](agents/privileged-group-change-review/workflow/README.md) | access | the arrival `group-change-review`, or by hand | Group change review | 7 | no | 7 |
| [Risky Sign-In Investigation](agents/risky-sign-in-investigation/workflow/README.md) | access | the arrival `sign-in-risk`, or by hand | Sign-in investigation | 7 | no | 8 |
| [Attack Technique Coverage Map](agents/attack-technique-coverage-map/workflow/README.md) | monitoring | the arrival `coverage-review`, or by hand | Coverage review | 7 | no | 7 |
| [Detection Rule Draft](agents/detection-rule-draft/workflow/README.md) | monitoring | the arrival `rule-requested`, or by hand | Rule request | 11 | yes | 7 |
| [Indicator Sighting Check](agents/indicator-sighting-check/workflow/README.md) | monitoring | the arrival `indicator-list`, or by hand | Indicator list | 7 | no | 7 |
| [Noisy Detection Rule Report](agents/noisy-detection-rule-report/workflow/README.md) | monitoring | the arrival `detection-review`, or by hand | Detection review | 7 | no | 8 |
| [Threat Intelligence Briefing](agents/threat-intelligence-briefing/workflow/README.md) | monitoring | the arrival `intelligence-week-closed`, or by hand | Briefing | 11 | yes | 7 |
| [Data Loss Alert Triage](agents/data-loss-alert-triage/workflow/README.md) | monitoring | the arrival `data-loss-alert`, or by hand | Data loss alert | 11 | yes | 8 |
| [Sensitive File Exposure Report](agents/sensitive-file-exposure-report/workflow/README.md) | access | the arrival `file-scan`, or by hand | File scan | 7 | no | 7 |
| [Customer Security Questionnaire Draft](agents/customer-security-questionnaire-draft/workflow/README.md) | assurance | the arrival `questionnaire-received`, or by hand | Questionnaire | 11 | yes | 7 |
| [Supplier Security Evidence Review](agents/supplier-security-evidence-review/workflow/README.md) | assurance | the arrival `supplier-evidence-received`, or by hand | Supplier evidence set | 11 | yes | 8 |
| [Board Security Report](agents/board-security-report/workflow/README.md) | assurance | the arrival `quarter-pack-closed`, or by hand | Quarter pack | 11 | yes | 7 |
| [Phishing Simulation Results Summary](agents/phishing-simulation-results-summary/workflow/README.md) | mail | the arrival `simulation-closed`, or by hand | Simulation | 7 | no | 7 |
| [Security Operations Metrics Report](agents/security-operations-metrics-report/workflow/README.md) | monitoring | the arrival `period-closed`, or by hand | Reporting period | 7 | no | 7 |

Things to know:

- **12 workflows have one model step each.** Where a record holds free text, a model picks from a closed list the system gives, with the words each pick rests on; a Code step holds the answer to its shape, and the system measures every pick in a second read before anything is saved. The measure holds a pick to the record; it cannot tell whether the words say what they are picked for. Set the step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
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
| [Security Policy and Playbook Q&A](agents/security-policy-and-playbook-qa/) | balanced | assurance | `search_security_pages`, `get_security_page` | 10 |

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

## What only a person does

- Signs in to the cluster, deploys or redeploys the service, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
