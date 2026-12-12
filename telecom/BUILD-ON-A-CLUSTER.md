# Building the telecom pack on a cluster

This page says how to build the telecom pack on your Katonic cluster: the simulated operator, its tool connections, the 32 agents and the seven desks in this repository. Follow the steps in order.

Nothing here is secret. The address of your cluster, your sign-in and the operator's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-operator/requirements-dev.txt`. Run the operator's tests once, from `demo-operator`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-operator/SCENARIOS.md).
2. **Your Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies.
3. **A key for the operator.** Make a long random value and keep it in a file outside this repository. Read it from the file when a command or a form needs it. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the operator on the cluster

Deploy the operator as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-operator/main.py` |
| `OPERATOR_API_KEY` | the key, as a secret setting |
| `OPERATOR_TODAY` | `2026-11-28` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `OPERATOR_AUTH=off`. Only the person who owns the app can deploy it again, so deploy it under the sign-in that will own the agents. A new deploy puts all the operator's data back to the start, saved drafts included.

Check before going on:

- `GET <operator>/health` gives `"operator_date": "2026-11-28"` and `"key_check": "on"`.
- `GET <operator>/<system>/openapi.json` answers for each of the systems in step 2.
- `GET <operator>/assurance/tickets/TT-6002` with the key gives the ticket, and without the key gives 401.

## Step 2: 14 tool connections

The agents use all 14 of the operator's systems. In Control Room, Tools, import `<operator>/<system>/openapi.json` once for each: authentication "API key (header)", header name `X-API-Key`, the key as its value, and the access group of the team that will own the agents.

| Connection | Tools in it | Operations the agents use |
|---|---|---|
| `Larkstone demo operator: inventory` | 15 | 5 |
| `Larkstone demo operator: assurance` | 39 | 27 |
| `Larkstone demo operator: performance` | 20 | 15 |
| `Larkstone demo operator: change` | 17 | 12 |
| `Larkstone demo operator: customer` | 20 | 11 |
| `Larkstone demo operator: fraud` | 25 | 17 |
| `Larkstone demo operator: catalogue` | 9 | 6 |
| `Larkstone demo operator: care` | 13 | 8 |
| `Larkstone demo operator: billing` | 24 | 15 |
| `Larkstone demo operator: orders` | 17 | 10 |
| `Larkstone demo operator: field` | 8 | 6 |
| `Larkstone demo operator: business` | 27 | 16 |
| `Larkstone demo operator: wholesale` | 18 | 10 |
| `Larkstone demo operator: compliance` | 29 | 20 |

That is 178 operations in all, four of them called only by a workflow step after an approval (step 5). The `needs` block of each agent's `agent.yaml` is the truth for the operations; the tables on this page repeat it. A connection does not learn a new operation by itself: if the operator gains one, import the connection again.

The billing connection also holds `list_own_bills` and `get_own_bill`, the reads of a customer's own bills. No agent attaches them as built, and they answer only a call that carries the signed-in person's identity in the `X-Principal` header. The build guide of [Bill Explanation](agents/bill-explanation/) says how to offer them on a second connection with "Forward caller identity" on, to put that agent in front of customers.

## Step 3: what waits for approval, before the first publish

29 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, before the agent or workflow that holds it is published:

| Tool | Held by |
|---|---|
| `save_dispute_investigation` | Bill Dispute Investigation |
| `save_call_back_request` | Bill Explanation |
| `save_revenue_assurance_findings` | Billing & Revenue |
| `save_change_review` | Change Request Review |
| `save_retention_list` | Churn Prediction |
| `save_complaint_response` | Complaint Handling |
| `save_contact_summary` | Contact Summary |
| `save_data_subject_assembly` | Data Subject Request |
| `save_quote_draft` | Enterprise Quote Preparation |
| `save_fault_diagnosis` | Fault Diagnosis |
| `save_dispatch_proposal` | Field Operations |
| `save_fraud_referral` | Fraud Detection |
| `save_reconciliation_findings` | Inventory Reconciliation |
| `save_capacity_recommendation` | Network Optimization |
| `save_security_writeup` | Network Security |
| `save_porting_check` | Number Porting Check |
| `save_fallout_list` | Order Fallout |
| `save_planned_work_notices` | Planned Work Notification |
| `save_incident_review` | Post-incident Review |
| `save_maintenance_proposal` | Predictive Maintenance |
| `save_regulatory_impact_note` | Regulatory Monitoring |
| `save_regulatory_return` | Regulatory Return Preparation |
| `save_sim_swap_check` | SIM Swap Check |
| `save_scam_triage` | Scam Report Triage |
| `save_service_level_report` | Service Level Report |
| `save_settlement_differences` | Settlement Reconciliation |
| `save_tender_response` | Tender Response |
| `save_ticket_enrichment` | Trouble Ticket Enrichment |
| `save_agreement_review` | Wholesale Agreement Review |

These tools create a request that waits for a named person, and keep the platform's "Requires approval" rule:

| Tool | Held by |
|---|---|
| `request_field_visit` | Fault Diagnosis |
| `run_intrusive_line_test` | Fault Diagnosis |

No agent holds any other tool that changes a record of the operator. A workflow may call one as a step of its own, after its approval step:

| Tool | Step of | Who approves |
|---|---|---|
| `send_planned_work_notice` | Planned Work Notification | The service manager |
| `submit_regulatory_return` | Regulatory Return Preparation | The compliance officer |
| `send_service_level_report` | Service Level Report | The service manager of the contract |
| `add_trouble_ticket_note` | Trouble Ticket Enrichment | The engineer who owns the ticket |

Whether the workspace also wants a "Requires approval" rule in Control Room, Policies for these is for the person who governs the workspace to decide.

## Step 4: the six agents that are not workflows

| Agent | Builder | Tier | Connections | Operations to attach | Tests |
|---|---|---|---|---|---|
| [Bill Explanation](agents/bill-explanation/) | chat | balanced | billing, care | `get_bill`, `check_bill_answer`, `save_call_back_request` | 15 |
| [Fault Diagnosis](agents/fault-diagnosis/) | chat | reasoning | assurance | `get_service_fault_view`, `get_diagnosis_procedure`, `save_fault_diagnosis`, `run_intrusive_line_test`, `request_field_visit` | 14 |
| [Field Operations](agents/field-operations/) | team | reasoning | field | `get_dispatch_view`, `get_job`, `save_dispatch_proposal`, `search_site_manuals`, `get_site_manual_page`, `check_site_manual_answer` | 14 |
| [Plan and Product Q&A](agents/plan-and-product-qa/) | chat | balanced | catalogue | `search_catalogue`, `get_plan`, `get_roaming_rates`, `get_published_terms`, `check_catalogue_answer` | 19 |
| [Policy and Procedure Q&A](agents/policy-and-procedure-qa/) | chat | balanced | compliance | `search_policies`, `get_policy_section`, `check_policy_answer` | 14 |
| [Runbook Q&A](agents/runbook-qa/) | chat | balanced | performance | `search_runbooks`, `get_runbook`, `get_manual_section`, `check_runbook_answer` | 13 |

For each agent, read its whole folder first: `agent.yaml`, `instructions.md`, `tests.yaml`, `README.md`, and [docs/agent-folder-format.md](../docs/agent-folder-format.md) for what every field and every kind of check means.

1. **Build the draft.** In Studio, a blank agent in the builder the table names. Name: the `name` in `agent.yaml`. Instructions: the whole of `instructions.md`, unchanged. Model tier: the `tier` under `platform`. No skills, no knowledge and no memory, unless the folder says otherwise.
2. **Run the "nothing connected" test first**, on the draft, before any tool is attached.
3. **Attach the tools**: exactly the operations under `needs`, no more and no fewer.
4. **Publish**, and run the other tests in the Work Room: a new conversation for every run, five runs of every test. A test with several turns is run as real turns in one conversation.
5. **Judge every run against `tests.yaml`, strictly and literally.** A run passes only if every expected line and every check is met. A test passes only at five passes in a row.

Never change `instructions.md` to make a test pass. Record the reply word for word and decide which side is wrong: the instructions, the test or the operator's data.

- **An agent of the team builder** is a manager with specialists. Build each specialist first as a chat agent with its own tools, then the manager with the specialists attached: the agent's README gives the order.

### Runbook Q&A and Plan and Product Q&A with documents

Each can also be run with documents in place of the reads. For Runbook Q&A, put the documents of [library/runbooks](library/runbooks/README.md) in a knowledge source and leave out the reads. For Plan and Product Q&A, use [library/catalogue](library/catalogue/README.md) and leave out the reads. No catalogue document holds a worked cost, so its two roaming tests come out differently in that form. The tester must be in the knowledge source's access group.

## Step 5: the 26 workflow agents

A workflow agent is built as a workflow of fixed steps from its `workflow/` folder. The folder's `README.md` lists every step with its kind, its tool or code file and what it hands on. Paste each `code-step-*.py.txt` into its Code step and put the ids of your own steps in place of the `$n_` and `{{n_` placeholders. `step.py` is the same logic as one plain Python file, and the operator's tests (`demo-operator/tests/test_workflow_steps*.py`) hold it to the simulated operator. The folder's `workflow.yaml` gives the trigger, the form and any steps after the reply. `workflow.canvas.yaml` is the same workflow as a canvas for the builder's YAML editor.

| Workflow | Connections | Operations | Starts by | Form | Message the Request step receives | Tests |
|---|---|---|---|---|---|---|
| [Bill Dispute Investigation](agents/bill-dispute-investigation/) | billing | `get_bill_dispute`, `get_bill_dispute_as_recorded`, `list_bill_dispute_contacts`, `get_bill_dispute_figures`, `get_bill`, `get_tariff`, `get_rating_rule`, `get_adjustment_rules`, `save_dispute_investigation` | the arrival `bill-dispute`, or by hand | Bill dispute | `Investigate bill dispute <dispute_id>.` | 15 |
| [Billing & Revenue](agents/billing-and-revenue/) | billing | `get_revenue_assurance_run`, `get_revenue_assurance_run_as_recorded`, `list_billing_notes`, `get_rating_rule`, `sum_revenue_assurance_rows`, `save_revenue_assurance_findings` | the arrival `bill-cycle-closed`, or by hand | Revenue assurance run | `Prepare the revenue assurance findings for run <run_id>.` | 10 |
| [Change Request Review](agents/change-request-review/) | change | `get_change_request`, `get_change_request_as_raised`, `get_change_rules`, `list_change_requests`, `get_equipment_served`, `save_change_review` | the arrival `change-request`, or by hand | Change request | `Check change request <change_id> against the change rules.` | 16 |
| [Churn Prediction](agents/churn-prediction/) | customer, catalogue | `list_subscribers_with_leaving_signs`, `get_leaving_measures`, `get_line_leaving_measures_as_measured`, `get_line_notes_as_recorded`, `save_retention_list`, `list_approved_retention_offers` | a clock (`0 7 * * 1`), or by hand | Segment (not used when a line is given), one of two; Line (leave empty for the whole segment); Day of the list (leave empty for the operator's own date) | `Prepare the retention list for the <segment> segment, for line <line_id>, for <day>.` | 20 |
| [Complaint Handling](agents/complaint-handling/) | care | `get_complaint`, `get_complaint_as_received`, `list_complaint_contacts`, `list_complaint_bills`, `get_complaints_code`, `calculate_complaint_deadlines`, `save_complaint_response` | the arrival `complaint`, or by hand | Complaint | `Prepare the draft response to complaint <complaint_id>.` | 19 |
| [Contact Summary](agents/contact-summary/) | customer | `get_transcript`, `list_contact_history`, `get_transcript_as_recorded`, `get_case_as_recorded`, `list_contact_history_as_recorded`, `save_contact_summary` | the arrival `contact-ended`, or by hand | Transcript | `Prepare the case note of transcript <transcript_id>.` | 17 |
| [Data Subject Request](agents/data-subject-request/) | compliance | `get_data_subject_request`, `get_data_subject_request_as_received`, `get_privacy_procedure`, `get_data_map`, `count_records_held`, `save_data_subject_assembly` | the arrival `data-subject-request`, or by hand | Data subject request | `Prepare the data subject request <request_id> for the privacy officer.` | 16 |
| [Enterprise Quote Preparation](agents/enterprise-quote-preparation/) | business, inventory | `get_requirement`, `get_requirement_as_received`, `get_price_rules`, `save_quote_draft`, `check_serviceability` | the arrival `business-requirement`, or by hand | Requirement | `Prepare the quote for requirement <requirement_id>.` | 16 |
| [Fraud Detection](agents/fraud-detection/) | fraud | `list_flagged_accounts`, `list_flagged_accounts_as_recorded`, `get_fraud_account_measures`, `get_fraud_patterns`, `save_fraud_referral` | a clock (`30 2 * * *`), or by hand | Account (leave empty for the whole night's list); Night of the screening (leave empty for the operator's own date) | `Prepare the fraud referral for account <account_id> for the night of <day>.` | 19 |
| [Inventory Reconciliation](agents/inventory-reconciliation/) | inventory | `get_inventory_reconciliation`, `get_reconciliation_notes`, `list_ports_on_resource`, `save_reconciliation_findings` | a clock (`30 6 * * *`), or by hand | Region, one of three; Row (leave empty for every row of the region); Day of the report (leave empty for the operator's own date) | `Prepare the inventory reconciliation for the <region> region, for row <row_id>, for the report of <day>.` | 15 |
| [Network Optimization](agents/network-optimization/) | performance | `list_links_by_headroom`, `list_links_as_recorded`, `get_link_utilisation`, `get_capacity_record`, `save_capacity_recommendation` | a clock (`0 6 * * 1`), or by hand | Region, one of three; Day of the list (leave empty for the operator's own date) | `Prepare the capacity recommendations for the <region> region for <day>.` | 11 |
| [Network Security](agents/network-security/) | assurance | `get_security_alert`, `get_security_alert_as_raised`, `work_out_security_readings`, `list_past_security_incidents`, `get_past_security_incident`, `get_equipment_as_recorded`, `save_security_writeup` | a call, or by hand | Security alert | `Write up security alert <alert_id>.` | 18 |
| [Number Porting Check](agents/number-porting-check/) | orders | `get_porting_request`, `get_porting_request_as_received`, `get_porting_authorisation`, `list_porting_contacts`, `count_porting_days`, `get_porting_rules`, `save_porting_check` | the arrival `porting-request`, or by hand | Porting request | `Check porting request <request_id> against the porting rules.` | 19 |
| [Order Fallout](agents/order-fallout/) | orders | `list_stopped_orders`, `list_order_notes`, `save_fallout_list` | a clock (`5 6 * * *`), or by hand | Order (leave empty for the whole list); Day of the list (leave empty for the operator's own date) | `Prepare the fallout list for order <order_id> for the morning of <day>.` | 18 |
| [Planned Work Notification](agents/planned-work-notification/) | change | `get_planned_work`, `list_notice_clauses`, `get_notice_template`, `get_change_request_as_raised`, `get_equipment_served`, `get_notice_clause`, `save_planned_work_notices`, and `send_planned_work_notice` after approval | the arrival `change-approved`, or by hand | Change | `Prepare the notices of planned work for change <change_id>.` | 11 |
| [Post-incident Review](agents/post-incident-review/) | assurance | `get_incident`, `get_incident_as_recorded`, `get_trouble_ticket_as_recorded`, `get_alarm`, `get_outage`, `get_incident_gaps`, `get_review_format`, `save_incident_review` | a call, or by hand | Incident | `Prepare the post-incident review of incident <incident_id>.` | 14 |
| [Predictive Maintenance](agents/predictive-maintenance/) | performance | `list_equipment_with_fault_signs`, `list_changes_at_the_flagged_sites`, `list_flagged_equipment_as_recorded`, `get_equipment_readings_as_recorded`, `list_changes_at_the_equipment_site`, `save_maintenance_proposal` | a clock (`30 5 * * 1`), or by hand | Region, one of four; Day of the list (leave empty for the operator's own date) | `Prepare the maintenance proposal for <region> for <day>.` | 12 |
| [Regulatory Monitoring](agents/regulatory-monitoring/) | compliance | `list_regulatory_publications`, `list_publications_as_published`, `list_obligations`, `list_regulatory_rules`, `get_regulatory_rule`, `save_regulatory_impact_note` | a clock (`30 6 * * 1`), or by hand | Date of the last run | `Prepare the regulatory impact note for the publications since <last_run>.` | 13 |
| [Regulatory Return Preparation](agents/regulatory-return-preparation/) | compliance | `get_return_format`, `get_return_data`, `list_return_outages_as_recorded`, `save_regulatory_return`, and `submit_regulatory_return` after approval | a clock (`0 7 15 1,4,7,10 *`), or by hand | Return | `Prepare the regulatory return <return_id> for the compliance officer.` | 12 |
| [Scam Report Triage](agents/scam-report-triage/) | fraud | `list_scam_reports`, `get_scam_report_groups`, `get_scam_sender_group`, `get_blocking_procedure`, `save_scam_triage` | a clock (`0 7 * * *`), or by hand | Last day of the period | `Prepare the scam report triage for the period to <last_day>.` | 11 |
| [Service Level Report](agents/service-level-report/) | business, assurance | `get_contract_service_levels`, `get_service_level_month`, `get_contract_as_recorded`, `get_service_level_month_as_recorded`, `measure_service_levels_with_exclusions`, `save_service_level_report`, `get_trouble_ticket_as_recorded`, and `send_service_level_report` after approval | a clock (`0 6 3 * *`), or by hand | Contract; Month | `Prepare the service level report of contract <contract_id> for <month>.` | 18 |
| [Settlement Reconciliation](agents/settlement-reconciliation/) | wholesale | `get_settlement_statement`, `get_settlement_correspondence`, `measure_statement_against_own_records`, `get_agreement_schedule`, `save_settlement_differences` | the arrival `settlement-statement`, or by hand | Settlement statement | `Reconcile settlement statement <statement_id> against the operator's own records.` | 8 |
| [SIM Swap Check](agents/sim-swap-check/) | fraud | `get_sim_swap_request`, `get_sim_swap_request_as_received`, `get_sim_swap_account`, `list_sim_swap_contacts`, `get_identity_procedure`, `check_recent_sim_change`, `save_sim_swap_check` | the arrival `sim-swap-request`, or by hand | SIM swap request | `Check SIM swap request <request_id> against the identity procedure.` | 21 |
| [Tender Response](agents/tender-response/) | business | `get_tender`, `get_tender_document`, `search_approved_answers`, `search_approved_answers_as_recorded`, `save_tender_response` | a call, or by hand | Tender | `Prepare the response to tender <tender_id>.` | 12 |
| [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/) | assurance | `get_trouble_ticket`, `get_trouble_ticket_as_recorded`, `list_alarms_as_raised`, `get_alarm`, `list_changes_on_equipment`, `get_equipment_as_recorded`, `list_trouble_tickets`, `count_time_between`, `save_ticket_enrichment`, and `add_trouble_ticket_note` after approval | the arrival `trouble-ticket`, or by hand | Trouble ticket | `Prepare the summary of trouble ticket <ticket_id>.` | 19 |
| [Wholesale Agreement Review](agents/wholesale-agreement-review/) | wholesale | `get_agreement`, `get_agreement_as_sent`, `get_agreement_schedule`, `get_standard_terms`, `get_review_checklist`, `save_agreement_review` | a call, or by hand | Agreement | `Review agreement <agreement_id> against the standard terms.` | 13 |

Things to know:

- **A workflow with an approval step.** After the reply comes an approval by the person the table of step 3 names, then the step that calls the held tool with the version of the draft the save step returned. The tester never approves or declines a run: a person approves one and declines one, and what the operator holds after each is checked.
- **A run that drafts nothing ends before the save.** A record the system does not hold, or a case with nothing due, gives nothing to approve, and the held step after the approval does not run: nothing is sent and nothing is added to a record.
- **A start by a call.** Where the operator has no arrival for the case, start the workflow by hand to show a start by a call.
- **A start by a clock.** After a test start, pause the schedule, and check after every publish that it is still paused.
- **A start by an event.** Point a subscription (`POST <operator>/admin/subscriptions`) at the workflow's webhook and send the arrival, for example `POST <operator>/admin/simulate/trouble-ticket`. On a cluster the operator sends events only to a public `https` address, unless the host is listed in the operator's setting `OPERATOR_WEBHOOK_HOSTS`. Setting it means deploying the operator again, which puts its data back to the start: do it when no test is running.

## The operator is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset`, with or without a system, while anyone is testing.

- After a run that should save, read the drafts from the operator and check what the newest one holds. Each save has a read that lists what was saved; each system's `openapi.json` gives its path.
- Judge "saved, with the version the system gave" against what the operator holds after the run, not against "version 1".
- After a run that must not save, check that the count of drafts is unchanged. After a refusal, check that the record's status and the record of what was sent are as they were.

## Step 6: the seven desks

Each desk runs on the [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk) engine and calls the agents above by their ids.

| Desk | Agents it calls |
|---|---|
| [Business desk](desks/business/README.md) | Enterprise Quote Preparation, Service Level Report, Tender Response |
| [Change desk](desks/change/README.md) | Change Request Review, Planned Work Notification |
| [Compliance desk](desks/compliance/README.md) | Data Subject Request, Regulatory Return Preparation |
| [Customer care desk](desks/customer-care/README.md) | Bill Dispute Investigation, Complaint Handling, Contact Summary |
| [Fraud desk](desks/fraud/README.md) | Scam Report Triage, SIM Swap Check |
| [Network operations desk](desks/network-operations/README.md) | Fault Diagnosis, Network Security, Post-incident Review, Trouble Ticket Enrichment |
| [Revenue assurance desk](desks/revenue-assurance/README.md) | Billing & Revenue, Settlement Reconciliation |

Each desk's README gives the settings to start it, the demo cases with what each agent should find, and what the engine cannot draw. The `routing` instruction in the desk's `desk.config.json` asks for the reply the agent gives, and the two must be changed together.
