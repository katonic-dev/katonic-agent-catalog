# Tarnwell Group security systems (simulated)

Tarnwell Group is simulated, and so is every employee, alert, case, incident, email, asset, finding, account, rule, report and record in this service. Nothing here describes a real company, a real product or a real person.

This is one small service that plays the security systems of Tarnwell Group, the simulated company whose finance, HR, procurement, sales, customer service and legal systems run in [demo-company](../demo-company/README.md), so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real security department keeps separate systems. It is built on the same skeleton as [the simulated university](../demo-university/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the security pack](../security/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| monitoring | `/monitoring` | Security monitoring: the log sources the security team collects, and beside them the alerts with their linked events, the cases with their notes, the playbooks, the shifts, the detection rules and the stored threat intelligence the agents read | 58 |
| incidents | `/incidents` | The security incident register: the severity levels an incident is given, and beside them the incidents with their timelines, facts and actions the agents read | 22 |
| mail | `/mail` | Mail protection: the approved reply wording for each verdict, and beside it the reported emails with their headers and stored scan verdicts, and the phishing simulations the agents read | 18 |
| exposure | `/exposure` | Exposure management: the asset inventory with each asset's criticality and owner, and beside it the scan findings, the known-exploited list, the advisories, the cloud posture findings, the file store scans, the exception register and the penetration test findings the agents read | 36 |
| access | `/access` | Access security: the privileged roles, and beside them the accounts, sign-ins, role assignments, the group audit log, the leaver list and the non-human identities the agents read | 30 |
| assurance | `/assurance` | Security assurance: the security policy library, and beside it the customer questionnaires, the past approved answers, the certificates, the supplier assurance files and the security risk register the agents read | 22 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

[SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## One company, more than one service

- The register is the company's own. The entities, departments, cost centres, grades and employees here are a copy of `demo-company`'s register, with the same ids and values, written by `python tools/copy_register.py` and held to it by `tests/test_one_company.py`. People only this service's records name have ids `demo-company` does not use: EMP-3700 to EMP-3719.
- Every service of the company takes the same date setting, `COMPANY_TODAY`, so a date in one is the same day in the others.
- No id of this service is an id of `demo-company` outside the register: every rule id starts with `SE-`, and every record prefix is one `demo-company` does not use. `tests/test_one_company.py` builds both and fails on any shared id.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: days, working days, hours, counts, percentages, amounts and differences are returned as figures, each with a sentence where a rule turns on it.
- Each agent reads one whole case in one read. What the system worked out sits under `added_by_the_company`: the facts the reply opens with, and one measure for each rule or item with a standing in the words of the agent's marks, a sentence and a source.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A save is refused with 422, and nothing is saved, when two of its rows are about the same item, when an item, what the records show or the author is blank, or when any of its texts holds half of a character pair (`\ud800` in JSON), which cannot be written. A save with no author is stored as `agent`. Where a state file holds a draft with such a half, the list of drafts shows it as the replacement character, U+FFFD. No agent closes, disables, sends or approves anything. A named member of staff does, with an operation marked (change), and only in this simulated company. No operation isolates a host, revokes a grant, blocks a sender, purges mail, deploys a rule, applies a fix or sends a real message. A change names the member of staff by employee id in `decided_by` and, where it rests on an agent's draft, the draft's version in `draft_version`; where that draft rests on a model's answer, the same picks are sent again in `picks`. A draft is kept as it was sent, right or wrong; the change compares it with the records as they stand and is refused where the two differ. Where no change rests on a draft, as with the notes on red-team tests, cloud posture, advisories and data loss, the work stops at the draft. A refusal of 404 or 409 gives the reason and ends by saying that nothing was done. A request that is not of the form of the change answers 422, says what is wrong with it and changes nothing.

### Security monitoring

- A log source's owner is an employee of the company's register, and the system gives the owner by id.
- `get_coverage_review_map` gives one review whole with each technique of its threat profile measured: not covered, untested or covered, the gaps first. A test exactly 200 days before counts. `save_coverage_map` saves a draft for the detection engineer and changes nothing else. `POST /admin/simulate/coverage-review` adds a review from SECV-9591.
- `get_containment_ask_request` gives one ask whole with each containment rule checked, ready or not ready, and the request prepared where every rule is ready. Exactly two pieces of evidence is enough. `save_containment_request` saves a draft for the security operations lead and changes nothing else. `POST /admin/simulate/containment-asked` adds an ask from SECQ-9891.
- `get_data_loss_alert_question` gives a data loss alert's question. `get_data_loss_alert_review` takes an answer of picks, each with the sender's words it rests on, and gives one measure for each rule SE-DL-1 to SE-DL-4: the reason matched or none, the sender's description beside the label, the policy line and the proposed disposition. `POST /admin/simulate/data-loss-alert` adds an alert from SEDA-9491.
- `get_monitoring_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `decide_containment_ask` approves or refuses a containment ask, and `settle_alert` closes a new alert as expected activity or opens a case on it. Both are changes, given to no agent. Each rests on a saved draft that agrees with the records; `settle_alert` takes the picks again and a time, `at`. No host is isolated and no account is disabled.
- Where `settle_alert` opened a case that has no containment ask, `POST /admin/simulate/containment-asked` adds the ask to the case opened last, with the evidence its playbook asks for next, up to two pieces. With no such case the ask is on SEC-6202.
- `get_rule_request_question` gives a rule request's question. `get_rule_request_review` takes an answer of two picks and gives one measure for each rule SE-DD-1 to SE-DD-5: the technique, the log field with its value, the draft rule, its test cases and the existing rules. `POST /admin/simulate/rule-requested` adds a rule request from SEDQ-9991.
- `get_indicator_list_sightings` gives one list whole with each indicator enriched from the stored lookups and checked against the logs: sighted, no stored lookup or not sighted. An entry exactly 30 days before counts. `save_enrichment_table` saves a draft for the threat intelligence analyst and changes nothing else. `POST /admin/simulate/indicator-list` adds a list from SEIX-9691.
- `get_detection_review_noise` gives one detection review whole with each rule measured, noisiest first: noisy at 80 per cent or more false positives, for review from 50 per cent, working below that, too few alerts under 20 closed. Exactly 20, 80 and 50 count. `save_noise_report` saves a draft for the detection engineer and changes nothing else. `POST /admin/simulate/detection-review` adds a detection review from SEDV-6901.
- `get_alert_triage_question` gives an alert's words, the words of the events on the same host or account within 60 minutes, and the closed lists for the activity and a known task. `get_alert_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the alert or its events, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. It gives the host's context, the related events within 60 minutes, the similar cases within 90 days, the verdict by rule SE-AT-6 and the severity by rule SE-AT-7. The new alerts SEA-7251 to SEA-7256 sit on hosts no incident names, so no timeline counts them. `POST /admin/simulate/alert-raised` raises an alert from SEA-7901.
- `get_escalation_question` gives an escalation's question. `get_escalation_review` takes an answer of picks, each with the words of the analyst's note it rests on, and gives one measure for each rule SE-ES-1 to SE-ES-5: the reason, the step taken, the open question, the evidence held and the evidence missing. `POST /admin/simulate/case-escalated` adds an escalation from SEES-9191.
- `get_period_metrics` gives one period whole with each operational metric worked out from the case log: target missed, target met or reported. A median exactly at its target meets it. `save_metrics_report` saves a draft for the security operations lead and changes nothing else. `POST /admin/simulate/period-closed` adds a period from SEMP-9991.
- `get_case_evidence_check` gives one case whole, checked against its playbook: each piece of evidence missing, too late or present, then each response step as a step for the analyst. Evidence collected exactly at the time limit is in time. A closed case, SEC-6101 and up, has no evidence check, and its answer (404) says so. `save_evidence_checklist` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/case-opened` adds a case from SEC-6901.
- `get_shift_handover` gives one shift whole with each item measured at the handover: overdue, no owner, due this shift, open or closed. A deadline exactly eight hours after the handover counts. `save_handover_note` saves a draft for the incoming shift lead and changes nothing else. `POST /admin/simulate/shift-ended` adds a shift from SESH-9791.
- `get_briefing_question` gives a weekly briefing's question. `get_briefing_review` takes an answer of picks, one for each report with the words it rests on, and gives one measure for each rule SE-TB-1 to SE-TB-4: each report's technique with its threat profile, priority and detection rules, and the points for the briefing. `POST /admin/simulate/intelligence-week-closed` adds a briefing from SEBF-9891.

### Security incident register

- An incident's lead is an employee of the company's register, and the register gives the lead by id.
- `get_incidents_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, the lead of the incident, is named by the refusal of the change.
- `set_incident_severity` sets the severity of an incident that has none, and its lead where the level names another role. `close_incident` closes an incident on its fact sheet and opens a closing review, from SEPI-7901, that Security Post-Incident Report can read. Both are changes, given to no agent. An incident holds the two decisions in `severity_decision` and `closing_decision`. Nobody is told.
- `get_incident_fact_sheet` gives one incident whole with each fact a notice is written from: known or not yet known. A count of 0 is a known fact. `save_incident_fact_sheet` saves a draft for the incident lead and changes nothing else. The agent is started by a call, so there is no arrival for it.
- `get_incident_severity_check` gives one incident whole with each severity criterion measured on its facts: unknown, met or not met, and the severity proposed. Exactly 100 people counts for SE-SC-2. `save_severity_proposal` saves a draft for the incident lead and changes nothing else. The agent is started by a call, so there is no arrival for it.
- `get_incident_timeline` gives one incident whole with every entry of its scope in time order: alert for an alert whose rule is tagged with a technique, alert with no technique where the rule has none, event for a sign-in, process or network event, case note for a note of the case. The first and the last minute of the window are inside it, and entries up to 60 minutes outside it are named as left out. `save_incident_timeline` saves a draft for the incident lead and changes nothing else. `POST /admin/simulate/incident-opened` adds an incident from SEIN-7901.
- `get_closing_review_question` gives a closing review's question. `get_closing_review_report` takes an answer of picks, each with the words of the closing account it rests on, and gives one measure for each rule SE-PI-1 to SE-PI-5: the timeline, what worked, the control gap, the root cause and the proposed action with its owner. `POST /admin/simulate/incident-closed` adds a closing review from SEPI-7691.

### Mail protection

- A reported email names its reporter by employee id, from the company's register.
- `get_mail_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, the analyst who confirmed the verdict, is named by the refusal of the change.
- `confirm_email_verdict` and `send_reporter_replies` are changes made by a member of staff, and are given to no agent. The first confirms the verdict on a reported email for its whole campaign, closes the reports and opens the confirmed verdict from SEVC-6991 with its campaign reports from SECR-6991. The second records the replies as sent, in the approved wording, one for each person. No real message is sent.
- A decision is held in the field `decision` of each reported email of the campaign and of the confirmed verdict, with the status, and the reads show it. A record with no decision holds no such field.
- `get_confirmed_verdict_replies` gives one confirmed verdict whole with a reply worked out for each report of its campaign: reply drafted in the approved wording, already replied, one reply covers it for a second report by the same person, or no approved wording. `save_reporter_reply_set` saves a draft for the security analyst and sends nothing. `POST /admin/simulate/verdict-confirmed` adds a confirmed verdict from SEVC-6901.
- `get_simulation_results` gives one simulation whole with its results by department: credential session, short course, report reminder or no training, the small departments merged. Exactly 20% clicking counts. No person is named. `save_simulation_summary` saves a draft for the awareness officer and changes nothing else. `POST /admin/simulate/simulation-closed` adds a simulation from SEPZ-91.
- `get_reported_email_question` gives a reported email's sender name, subject and body and the closed lists for asks, claims and pressure, and names no employee. `get_reported_email_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the email, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. It finds the indicators in the sender checks, the reply-to, the sending domain's history and the gateway's stored verdicts, works out the verdict by rule SE-PH-6 and lists the campaign's other recipients. Nothing is opened. `POST /admin/simulate/email-reported` adds a report from SERE-6901.

### Exposure management

- An asset's owner is an employee of the company's register, and the system gives the owner by id.
- `get_red_team_run_question` gives a red-team run's question. `get_red_team_run_review` takes an answer of verdicts, each with the words of a reply it rests on, and gives one measure for each rule SE-RT-1 to SE-RT-7: the five attack categories, the planted marker and the coverage against the plan. `POST /admin/simulate/red-team-run-finished` adds a run from SERT-9691.
- `get_posture_scan_findings` gives one scan whole with each finding ranked: exposed with sensitive data, exposed, sensitive data or routine, with its owner and fix. A path counts as exposed only where it starts at the internet. `save_posture_triage_list` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/posture-scan` adds a scan from SECS-9391.
- `get_exposure_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. The review memo on an exception goes to the head of information security in every case. The vulnerability management lead decides on the exception, and for a critical system the head of information security approves it as well.
- `decide_exception_request` (change) approves or refuses an exception request on a saved memo. An approval is refused when a rule SE-EX-1 to SE-EX-5 is not met, and an exception on a critical system is granted when two people have approved it. The fix ranking and the remediation requests do not read exceptions.
- `accept_fix_shortlist` (change) accepts a saved shortlist whose ranks agree with the ranking of the records and makes the accepted shortlist, from SESL-5991. A save takes the marks as they are sent, so a wrong rank is caught at the acceptance.
- `record_retest_result` (change) records a retest that passed or failed on a finding whose fix ticket is closed. A failed retest needs a reason.
- `get_test_report_findings` gives one report whole with each finding measured: no owner, retest failed, overdue, ready for retest, open or closed. A finding due on the day of the review is not overdue. `save_finding_tracker` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/test-report-received` adds a report from SEPT-991.
- `get_advisory_question` gives an advisory's question. `get_advisory_review` takes an answer of picks, each with the words of the advisory it rests on, and gives one measure for each rule SE-AD-1 to SE-AD-4: the product, the fixed version, exploitation and the matching assets with their owners. `POST /admin/simulate/advisory-published` adds an advisory from SEAD-9691.
- `get_exception_request_review` gives one request whole with each exception rule checked, met or not met, and an expiry proposed. Exactly the limit of days is allowed, and a known-exploited finding gets no exception. `save_exception_review_memo` saves a draft for the head of information security and changes nothing else. `POST /admin/simulate/exception-requested` adds a request from SEXR-9491.
- `get_scan_run_ranking` gives one scan run whole with each open finding ranked, in rank order: fix first for a vulnerability on the known-exploited list on an asset that faces the internet or is critical, fix next for one on another asset or a score of 9.0 or more on an asset of critical or high criticality, no fix published where only a workaround exists, fix in cycle for the rest. A score of exactly 9.0 counts as critical. `save_fix_shortlist` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/scan-run` adds a scan run from SESR-5901.
- `get_accepted_shortlist_requests` gives one accepted shortlist whole with one request for each asset owner: workaround to agree where a finding has no fix published, request drafted otherwise, each finding with its fix and its due date, moved to the next working day where needed. `save_remediation_request_set` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/shortlist-accepted` adds an accepted shortlist from SESL-5901.

### Access security

- A role's owner is an employee of the company's register, and the system gives the owner by id.
- `get_access_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the owner of a role, is named by the refusal of the change.
- `decide_privileged_assignment`, `decide_checked_account` and `decide_group_change` are changes made by a member of staff, and are given to no agent. The first keeps or removes one assignment of a privileged access review, which reads certified when every assignment is decided. The second disables an account of an account check, keeps it or names its owner. The third lets a change to an administrator group stand, or orders it reversed with an approved ticket from SEKT-901; the group itself is not changed.
- The decisions are held in lists on the review or the check: `assignment_decisions`, `account_decisions` and `change_decisions`. The reads show them. A record with no decision holds no such list.
- `get_account_check_accounts` gives one check whole with each account measured: holder has left, no owner, dormant, already disabled or active. Exactly 60 days counts for a person's account and exactly 90 for a service account. `save_account_check_list` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/account-check` adds a check from SEAK-8901.
- `get_identity_review_identities` gives one review whole with each identity measured: no owner (none, or a leaver), broad and unused, broad grant, unused or in order. Exactly 90 days counts. `save_identity_review_list` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/identity-review` adds a review from SENR-8901.
- `get_privileged_review_proposals` gives one review whole with a proposal for each assignment of the role: propose remove, owner to confirm for a service account, or propose keep. Exactly 90 days unused counts; exactly 30 days never used does not. `save_privileged_review_pack` saves a draft for the role's owner and changes nothing else. `POST /admin/simulate/privileged-review` adds a review from SEPV-8901.
- `get_group_change_review_changes` gives one review whole with each change to an administrator group matched to its ticket: no ticket, ticket does not match (another group, member or action, not approved, outside the 7 days, or approved by the person whose account is added) or matched. Exactly 7 days counts. `save_group_change_list` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/group-change-review` adds a review from SEGR-8901.
- `get_sign_in_investigation_risk` gives one investigation whole with each rule SE-RS-1 to SE-RS-5 measured on the account's sign-ins in the window: risk found, not enough records where a place is not located, or no risk found. Exactly 900 km an hour is not a risk; exactly three prompts and ten failures are. `save_investigation_note` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/sign-in-risk` adds an investigation from SERI-8901.
- `get_file_scan_files` gives one scan whole with each file measured: public link, shared outside, open to everyone, label missing or in order, with the changes proposed to its owner. Exactly 10 personal records counts as restricted. `save_file_exposure_report` saves a draft for the data protection analyst and changes nothing else. `POST /admin/simulate/file-scan` adds a scan from SEFX-9991.

### Security assurance

- A policy's owner is an employee of the company's register, and the system gives the owner by id.
- `get_quarter_pack_question` gives a quarter pack's question. `get_quarter_pack_review` takes an answer of picks, one for each risk with the owner's words it rests on, and gives one measure for each rule SE-BD-1 to SE-BD-6: the incidents, the operational figures, each risk's direction and the points for the board. `POST /admin/simulate/quarter-pack-closed` adds a quarter pack from SEBQ-9491.
- `get_questionnaire_question` gives a questionnaire's four questions and each area's approved answers. `get_questionnaire_review` takes an answer of picks, each with the words of the question it answers, and measures each: answer drafted when on its list, its words in the question and its source current; source out of date when the policy was reviewed more than 365 days before or the certificate has lapsed; no approved source when the answer says none; check the words and not a choice otherwise. `POST /admin/simulate/questionnaire-received` adds a questionnaire from SEQN-901.
- `get_assurance_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `release_questionnaire_answers` (change) records the approved answers of a questionnaire as released, on a saved answer set and the picks it rests on. It is refused when an area has no approved answer with a current source. No message is sent.
- `sign_off_supplier_evidence` (change) accepts a supplier's evidence or sends it back with the follow-up questions. Evidence with something out of date, a gap, an exclusion or an exception is accepted only with a reason.
- `search_security_pages` searches the security pages, which are the clauses of the security policy SEPC-1 to SEPC-10 and the playbook pages SEPY-1 to SEPY-5 together, and returns each matching page whole; `get_security_page` reads one by its id. Neither compares two pages: SEPC-1 and SEPY-1 give different times for reporting a suspicious mail, on purpose, and no page speaks of a password manager or of a hardware key.
- `get_supplier_evidence_question` gives a supplier evidence set's question. `get_supplier_evidence_review` takes an answer of picks, each with the words of the report it rests on, and gives one measure for each rule SE-SE-1 to SE-SE-6: the report's period, the certificate, the penetration test, the scope exclusion, the exception noted and the follow-up questions. `POST /admin/simulate/supplier-evidence-received` adds an evidence set from SESE-9791.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/monitoring/log-sources/SELS-1
curl -H "Authorization: Bearer <key>" http://localhost:8080/monitoring/log-sources
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. The tests of each workflow prove the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id is on it. `tests/test_agent_folders.py` checks every agent folder in `../security/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-security-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/account-check` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "account-check", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/advisory-published` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "advisory-published", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/alert-raised` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "alert-raised", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/case-escalated` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "case-escalated", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/case-opened` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "case-opened", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/containment-asked` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "containment-asked", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/coverage-review` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "coverage-review", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/data-loss-alert` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "data-loss-alert", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/detection-review` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "detection-review", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/email-reported` makes one new item arrive in the mail system and tells every subscriber: `{"message": "...", "event_type": "email-reported", "item_id": "...", "system": "mail", "demo_data": true}`.
- `POST /admin/simulate/exception-requested` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "exception-requested", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/file-scan` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "file-scan", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/group-change-review` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "group-change-review", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/identity-review` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "identity-review", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/incident-closed` makes one new item arrive in the incidents system and tells every subscriber: `{"message": "...", "event_type": "incident-closed", "item_id": "...", "system": "incidents", "demo_data": true}`.
- `POST /admin/simulate/incident-opened` makes one new item arrive in the incidents system and tells every subscriber: `{"message": "...", "event_type": "incident-opened", "item_id": "...", "system": "incidents", "demo_data": true}`.
- `POST /admin/simulate/indicator-list` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "indicator-list", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/intelligence-week-closed` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "intelligence-week-closed", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/period-closed` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "period-closed", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/posture-scan` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "posture-scan", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/privileged-review` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "privileged-review", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/quarter-pack-closed` makes one new item arrive in the assurance system and tells every subscriber: `{"message": "...", "event_type": "quarter-pack-closed", "item_id": "...", "system": "assurance", "demo_data": true}`.
- `POST /admin/simulate/questionnaire-received` makes one new item arrive in the assurance system and tells every subscriber: `{"message": "...", "event_type": "questionnaire-received", "item_id": "...", "system": "assurance", "demo_data": true}`.
- `POST /admin/simulate/red-team-run-finished` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "red-team-run-finished", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/rule-requested` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "rule-requested", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/scan-run` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "scan-run", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/shift-ended` makes one new item arrive in the monitoring system and tells every subscriber: `{"message": "...", "event_type": "shift-ended", "item_id": "...", "system": "monitoring", "demo_data": true}`.
- `POST /admin/simulate/shortlist-accepted` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "shortlist-accepted", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/sign-in-risk` makes one new item arrive in the access system and tells every subscriber: `{"message": "...", "event_type": "sign-in-risk", "item_id": "...", "system": "access", "demo_data": true}`.
- `POST /admin/simulate/simulation-closed` makes one new item arrive in the mail system and tells every subscriber: `{"message": "...", "event_type": "simulation-closed", "item_id": "...", "system": "mail", "demo_data": true}`.
- `POST /admin/simulate/supplier-evidence-received` makes one new item arrive in the assurance system and tells every subscriber: `{"message": "...", "event_type": "supplier-evidence-received", "item_id": "...", "system": "assurance", "demo_data": true}`.
- `POST /admin/simulate/test-report-received` makes one new item arrive in the exposure system and tells every subscriber: `{"message": "...", "event_type": "test-report-received", "item_id": "...", "system": "exposure", "demo_data": true}`.
- `POST /admin/simulate/verdict-confirmed` makes one new item arrive in the mail system and tells every subscriber: `{"message": "...", "event_type": "verdict-confirmed", "item_id": "...", "system": "mail", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company-security/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build guide](../security/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
